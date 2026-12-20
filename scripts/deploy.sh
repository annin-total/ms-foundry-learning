#!/usr/bin/env bash
# 参考実装・デプロイ未検証・確認日 2026-12-20
# 一括作成：前提確認 → 秘密の対話入力 → what-if → 確認 → az deployment sub create → 出力と所要時間の記録
# 使い方: FDYLAB_SUFFIX=<sfx> scripts/deploy.sh [--param-file <path>] [--yes]
set -euo pipefail
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

readonly TEMPLATE_FILE="${REPO_ROOT}/infra/bicep/main.bicep"
readonly LOG_DIR="${REPO_ROOT}/.local/logs"
REQUIRED_PROVIDERS=(
  Microsoft.CognitiveServices Microsoft.KeyVault Microsoft.Network Microsoft.App
  Microsoft.ContainerService Microsoft.MachineLearningServices Microsoft.Compute
  Microsoft.OperationalInsights Microsoft.Insights Microsoft.Consumption
)
readonly SUFFIX_PATTERN='^[a-z0-9]{1,10}$'
readonly EMAIL_PATTERN='^[^@[:space:]"\\]+@[^@[:space:]"\\]+\.[^@[:space:]"\\]+$'

# 未登録のプロバイダーだけ登録して完了を待つ（冪等）
_register_providers() {
  local ns state
  for ns in "${REQUIRED_PROVIDERS[@]}"; do
    state="$(az provider show -n "${ns}" --query registrationState -o tsv)"
    if [[ "${state}" != "Registered" ]]; then
      log "プロバイダー登録: ${ns}（${state}）"
      az provider register -n "${ns}" --wait --only-show-errors
    fi
  done
  log "プロバイダー登録を確認した"
}

# Azure VM の要件：12〜123 文字、小文字・大文字・数字・記号のうち 3 種、ユーザー名を含まない
_password_ok() {
  local pw="$1" user="$2" kinds=0
  (( ${#pw} >= 12 && ${#pw} <= 123 )) || return 1
  [[ "${pw}" =~ [a-z] ]] && kinds=$((kinds + 1))
  [[ "${pw}" =~ [A-Z] ]] && kinds=$((kinds + 1))
  [[ "${pw}" =~ [0-9] ]] && kinds=$((kinds + 1))
  [[ "${pw}" =~ [^a-zA-Z0-9] ]] && kinds=$((kinds + 1))
  (( kinds >= 3 )) || return 1
  local pw_lower user_lower
  pw_lower="$(printf '%s' "${pw}" | tr '[:upper:]' '[:lower:]')"
  user_lower="$(printf '%s' "${user}" | tr '[:upper:]' '[:lower:]')"
  [[ "${pw_lower}" != *"${user_lower}"* ]] || return 1
  [[ ! "${pw}" =~ [[:cntrl:]] ]]
}

_read_password() {
  local user="$1" pw1 pw2
  while true; do
    read -r -s -p "踏み台 VM の管理者パスワード: " pw1; echo >&2
    read -r -s -p "もう一度: " pw2; echo >&2
    if [[ "${pw1}" != "${pw2}" ]]; then log "一致しない。再入力"; continue; fi
    if _password_ok "${pw1}" "${user}"; then printf '%s' "${pw1}"; return 0; fi
    log "12〜123 文字・4 種のうち 3 種・ユーザー名を含まない、を満たさない。再入力"
  done
}

_read_email() {
  local email
  while true; do
    read -r -p "予算の通知先メールアドレス: " email
    if [[ "${email}" =~ ${EMAIL_PATTERN} ]]; then printf '%s' "${email}"; return 0; fi
    log "形式が正しくない。再入力"
  done
}

# 秘密は jq の実行中だけ環境変数で渡し、権限 600 の一時 JSON に書く（コマンドライン引数に残さない）
_write_secret_params() {
  local out="$1"
  ( umask 077
    FDYLAB_VM_PW="$2" FDYLAB_LEARNER_OID="$3" FDYLAB_BUDGET_EMAIL="$4" jq -n '{
      "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
      contentVersion: "1.0.0.0",
      parameters: {
        vmAdminPassword: { value: $ENV.FDYLAB_VM_PW },
        learnerObjectId: { value: $ENV.FDYLAB_LEARNER_OID },
        budgetContactEmails: { value: [$ENV.FDYLAB_BUDGET_EMAIL] }
      }}' > "${out}" )
}

main() {
  parse_common_args "$@"
  require_tools
  init_tmp_dir
  local script_start_sec
  script_start_sec="$(date +%s)"

  confirm_subscription
  _register_providers
  build_params
  local location suffix admin_user
  location="$(param_value location)"
  suffix="$(param_value suffix)"
  admin_user="$(param_value vmAdminUsername)"
  [[ "${suffix}" =~ ${SUFFIX_PATTERN} ]] \
    || die "環境変数 FDYLAB_SUFFIX に英小文字・数字 1〜10 文字を設定する（現在: '${suffix}'）"
  log "接尾辞: ${suffix}、リージョン: ${location}"

  local secrets_json="${TMP_DIR}/secrets.json"
  local vm_pw budget_email learner_oid
  vm_pw="$(_read_password "${admin_user}")"
  budget_email="$(_read_email)"
  learner_oid="$(az ad signed-in-user show --query id -o tsv)"
  _write_secret_params "${secrets_json}" "${vm_pw}" "${learner_oid}" "${budget_email}"
  unset vm_pw

  local -a deploy_args=(-n "${DEPLOYMENT_NAME}" -l "${location}" --template-file "${TEMPLATE_FILE}"
    --parameters "@${PARAMS_JSON}" --parameters "@${secrets_json}" --only-show-errors)
  log "what-if を実行"
  az deployment sub what-if "${deploy_args[@]}"
  confirm "上記の変更でデプロイするか"

  local started_at start_sec
  started_at="$(date '+%Y-%m-%dT%H:%M:%S%z')"
  start_sec="$(date +%s)"
  log "デプロイ開始（${DEPLOYMENT_NAME}）"
  az deployment sub create "${deploy_args[@]}" -o none
  rm -f "${secrets_json}"

  local ended_at elapsed log_file outputs
  ended_at="$(date '+%Y-%m-%dT%H:%M:%S%z')"
  elapsed=$(( $(date +%s) - start_sec ))
  outputs="$(az deployment sub show -n "${DEPLOYMENT_NAME}" --query "properties.outputs" -o json \
    | jq '{natPublicIp, resourceGroupName, aiAccountName, projectName, projectEndpoint, keyVaultName, keyVaultUri, vmName}
          | map_values(.value)')"
  mkdir -p "${LOG_DIR}"
  log_file="${LOG_DIR}/deploy-$(date '+%Y%m%d-%H%M%S').log"
  {
    printf 'deployment: %s\nstarted_at: %s\nended_at: %s\nelapsed_sec: %s\nscript_elapsed_sec: %s\n' \
      "${DEPLOYMENT_NAME}" "${started_at}" "${ended_at}" "${elapsed}" "$(( $(date +%s) - script_start_sec ))"
    printf 'outputs:\n%s\n' "${outputs}"
  } > "${log_file}"
  printf '%s\n' "${outputs}"
  log "完了。デプロイ所要 $((elapsed / 60)) 分 $((elapsed % 60)) 秒。記録: ${log_file}"
  log "次の手順：NAT の PIP（natPublicIp）を Snowflake のネットワークルールに設定する"
}

main "$@"
