#!/usr/bin/env bash
# 参考実装・デプロイ未検証・確認日 2026-12-20
# hosted agent（app/workflow）を踏み台 VM から azd でデプロイし、実行 ID に Key Vault Secrets User を付与する
# 流れ：前提確認 → 確認 → 用語集のコピー → azd の環境値 → azd deploy → 実行 ID の取得 → ロール付与（冪等）→ 反映待ち（diag）
# 事前に export SNOWFLAKE_ACCOUNT_URL=<orgname>-<account_name>.snowflakecomputing.com（初回のみ必須。azd 環境に保存）
# 使い方: scripts/deploy-agent.sh [--mode diag|sql|cortex_analyst] [--build remote|bundled] [--param-file <path>] [--yes]
set -euo pipefail
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

readonly AZD_ENV_NAME="fdylab"
readonly AGENT_SERVICE="agent-fdylab-sql"
readonly KV_SECRETS_USER_ROLE="4633458b-17de-408a-b874-0445c86b69e6"
readonly RBAC_WAIT_MAX_SEC=600
readonly RBAC_WAIT_INTERVAL_SEC=30
readonly FOUNDRY_RESOURCE="https://ai.azure.com"
readonly DIAG_OK_MARKER="status: pat=ok"
readonly PAT_SECRET_NAME="snowflake-pat"
readonly FAILURE_PREVIEW_CHARS=300
readonly APP_DIR="${REPO_ROOT}/app/workflow"
readonly GLOSSARY_SRC="${REPO_ROOT}/data/glossary"
readonly GLOSSARY_DST="${APP_DIR}/glossary"

MODE="sql"
BUILD="remote"
LOCATION=""
MODEL_DEPLOYMENT_NAME=""
SUBSCRIPTION_ID=""
PROJECT_ENDPOINT=""
KEY_VAULT_NAME=""
KEY_VAULT_URI=""
KEY_VAULT_ID=""
AGENT_PRINCIPAL_ID=""

_parse_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --mode) [[ $# -ge 2 ]] || die "--mode に値がない"; MODE="$2"; shift 2 ;;
      --build) [[ $# -ge 2 ]] || die "--build に値がない"; BUILD="$2"; shift 2 ;;
      --param-file) [[ $# -ge 2 ]] || die "--param-file に値がない"; PARAM_FILE="$2"; shift 2 ;;
      --yes) YES=true; shift ;;
      -h|--help) sed -n '5,6p' "$0"; exit 0 ;;
      *) die "不明な引数: $1" ;;
    esac
  done
  [[ "${MODE}" =~ ^(diag|sql|cortex_analyst)$ ]] || die "--mode は diag|sql|cortex_analyst"
  [[ "${BUILD}" =~ ^(remote|bundled)$ ]] || die "--build は remote|bundled"
  [[ -f "${PARAM_FILE}" ]] || die "パラメータファイルがない: ${PARAM_FILE}"
}

_require_agent_tools() {
  require_tools
  command -v azd >/dev/null 2>&1 || die "azd が見つからない（構築手順書 B-10-08）"
  if [[ "${BUILD}" == "bundled" ]]; then
    command -v python3 >/dev/null 2>&1 || die "python3 が見つからない（--build bundled に必要）"
  fi
  azd auth login --check-status >/dev/null 2>&1 || die "azd auth login が必要"
  azd ext list 2>/dev/null | grep -q "azure\.ai\.agents" || die "azd 拡張 azure.ai.agents が未導入（azd ext install microsoft.foundry）"
}

# パラメータファイル（location）とデプロイ出力から、デプロイに必要な値を集める
_read_inputs() {
  build_params
  LOCATION="$(param_value location)"
  # モデルデプロイ名はモデル名と同値（foundry.bicep）
  MODEL_DEPLOYMENT_NAME="$(param_value modelName)"
  SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
  PROJECT_ENDPOINT="$(deployment_output projectEndpoint)"
  KEY_VAULT_NAME="$(deployment_output keyVaultName)"
  KEY_VAULT_URI="$(deployment_output keyVaultUri)"
  KEY_VAULT_ID="$(deployment_output keyVaultId)"
  [[ -n "${LOCATION}" && -n "${MODEL_DEPLOYMENT_NAME}" && -n "${PROJECT_ENDPOINT}" && -n "${KEY_VAULT_NAME}" && -n "${KEY_VAULT_URI}" && -n "${KEY_VAULT_ID}" ]] \
    || die "パラメータまたはデプロイ ${DEPLOYMENT_NAME} の出力が不足（scripts/deploy を先に実行）"
}

_copy_glossary() {
  log "用語集をコピー：data/glossary → app/workflow/glossary"
  compgen -G "${GLOSSARY_SRC}/*.md" >/dev/null || die "用語集がない: ${GLOSSARY_SRC}"
  rm -rf "${GLOSSARY_DST}"
  mkdir -p "${GLOSSARY_DST}"
  cp "${GLOSSARY_SRC}"/*.md "${GLOSSARY_DST}"/
}

_prepare_bundled() {
  rm -rf "${APP_DIR}/packages"
  [[ "${BUILD}" == "bundled" ]] || return 0
  log "依存パッケージを packages/ に同梱（Linux 用 wheel）"
  python3 -m pip install -r "${APP_DIR}/requirements.txt" --target "${APP_DIR}/packages" \
    --platform manylinux2014_x86_64 --python-version 3.13 --implementation cp --only-binary=:all:
}

# azd 環境を選択（なければ作成）し、azure.yaml が参照する環境値を設定する
_configure_azd_env() {
  local account_url="${SNOWFLAKE_ACCOUNT_URL:-}"
  log "azd 環境 ${AZD_ENV_NAME} を設定"
  if azd env select "${AZD_ENV_NAME}" >/dev/null 2>&1; then
    [[ -n "${account_url}" ]] || account_url="$(azd env get-value SNOWFLAKE_ACCOUNT_URL 2>/dev/null || true)"
  else
    azd env new "${AZD_ENV_NAME}" --subscription "${SUBSCRIPTION_ID}" --location "${LOCATION}" --no-prompt
  fi
  [[ -n "${account_url}" ]] \
    || die "SNOWFLAKE_ACCOUNT_URL が未設定（export SNOWFLAKE_ACCOUNT_URL=<orgname>-<account_name>.snowflakecomputing.com を設定して再実行）"
  azd env set AZURE_SUBSCRIPTION_ID "${SUBSCRIPTION_ID}"
  azd env set AZURE_LOCATION "${LOCATION}"
  azd env set AZURE_AI_PROJECT_ENDPOINT "${PROJECT_ENDPOINT}"
  azd env set AZURE_AI_MODEL_DEPLOYMENT_NAME "${MODEL_DEPLOYMENT_NAME}"
  azd env set KEY_VAULT_URI "${KEY_VAULT_URI}"
  azd env set SNOWFLAKE_ACCOUNT_URL "${account_url}"
  azd env set WORKFLOW_MODE "${MODE}"
  azd env set DEPENDENCY_RESOLUTION "$([[ "${BUILD}" == "bundled" ]] && echo bundled || echo remote_build)"
}

# 実行 ID（Entra Agent ID）。azd で取れなければ REST で取得
_agent_principal_id() {
  local principal
  principal="$(azd ai agent show -o json 2>/dev/null | jq -r '.instance_identity.principal_id // empty' 2>/dev/null || true)"
  if [[ -z "${principal}" ]]; then
    principal="$(az rest --method get --resource "${FOUNDRY_RESOURCE}" \
      --url "${PROJECT_ENDPOINT}/agents/${AGENT_SERVICE}?api-version=v1" \
      --query instance_identity.principal_id -o tsv)"
  fi
  [[ -n "${principal}" ]] || die "実行 ID（instance_identity.principal_id）を取得できない"
  AGENT_PRINCIPAL_ID="${principal}"
}

# スコープは PAT のシークレット単位（B-20-06 で投入済みが前提）
_grant_key_vault_role() {
  local existing scope="${KEY_VAULT_ID}/secrets/${PAT_SECRET_NAME}"
  existing="$(az role assignment list --scope "${scope}" \
    --query "[?principalId=='${AGENT_PRINCIPAL_ID}' && ends_with(roleDefinitionId, '${KV_SECRETS_USER_ROLE}')] | length(@)" -o tsv)"
  if [[ "${existing}" != "0" ]]; then
    log "Key Vault Secrets User（${PAT_SECRET_NAME}）は付与済み（skip）"
    return 0
  fi
  log "実行 ID に Key Vault Secrets User を付与（スコープ：シークレット ${PAT_SECRET_NAME}）"
  az role assignment create --assignee-object-id "${AGENT_PRINCIPAL_ID}" --assignee-principal-type ServicePrincipal \
    --role "${KV_SECRETS_USER_ROLE}" --scope "${scope}" --only-show-errors -o none
}

# diag を呼び出し、Key Vault から PAT を取得できるまで待つ（ロールの反映待ち）
_wait_for_diag() {
  local endpoint response status last="" elapsed=0
  endpoint="$(azd env get-values | sed -n 's/^AGENT_.*_RESPONSES_ENDPOINT="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' | head -n 1)"
  [[ -n "${endpoint}" ]] || die "azd 環境に Responses のエンドポイントがない（azd ai agent show で確認）"
  log "ロールの反映待ち（最大 ${RBAC_WAIT_MAX_SEC} 秒、${RBAC_WAIT_INTERVAL_SEC} 秒間隔で diag を呼び出し）"
  while ((elapsed < RBAC_WAIT_MAX_SEC)); do
    status=0
    response="$(az rest --method post --resource "${FOUNDRY_RESOURCE}" --url "${endpoint}" \
      --body '{"input": "diag"}' -o json 2>&1)" || status=$?
    if [[ "${status}" -eq 0 && "${response}" == *"${DIAG_OK_MARKER}"* ]]; then
      log "diag：Key Vault から PAT を取得できた。応答の CLIENT_IP を NAT の PIP と照合（B-50-04）"
      printf '%s\n' "${response}"
      return 0
    fi
    # diag の応答と az のエラーには PAT が含まれない
    last="exit=${status} ${response:0:${FAILURE_PREVIEW_CHARS}}"
    sleep "${RBAC_WAIT_INTERVAL_SEC}"
    elapsed=$((elapsed + RBAC_WAIT_INTERVAL_SEC))
  done
  log "最後の応答（先頭 ${FAILURE_PREVIEW_CHARS} 文字）: ${last}"
  die "${RBAC_WAIT_MAX_SEC} 秒以内に PAT を取得できない（構築手順書のトラブルシューティング：RBAC・PE・DNS）"
}

main() {
  _parse_args "$@"
  _require_agent_tools
  init_tmp_dir
  confirm_subscription
  _read_inputs
  log "モード：${MODE}、ビルド：${BUILD}、エージェント：${AGENT_SERVICE}、Key Vault：${KEY_VAULT_NAME}"
  confirm "hosted agent をデプロイするか"
  _copy_glossary
  _prepare_bundled
  cd "${APP_DIR}"
  _configure_azd_env
  log "azd deploy ${AGENT_SERVICE}"
  azd deploy "${AGENT_SERVICE}" --no-prompt
  _agent_principal_id
  _grant_key_vault_role
  if [[ "${MODE}" == "diag" ]]; then
    _wait_for_diag
  else
    log "完了。初回付与の直後は反映に 5〜10 分かかる。プレイグラウンドで確認（B-50-06）"
  fi
}

main "$@"
