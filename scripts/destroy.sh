#!/usr/bin/env bash
# 参考実装・デプロイ未検証・確認日 2026-12-20
# 全削除（設計書 §12.4）：タグ検証 → モデル → プロジェクト → アカウント → パージ → SAL 解放待ち → Key Vault 削除・パージ
#   → Log Analytics 完全削除 → RG 削除 → 残存確認
# 存在しないものはスキップするため、途中で失敗しても再実行できる。予算（サブスクリプションスコープ）は残す
# 使い方: scripts/destroy.sh [--param-file <path>] [--yes]
set -euo pipefail
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

readonly SAL_WAIT_MAX_MIN=30
readonly SAL_RETRY_INTERVAL_SEC=60
readonly AGENT_SUBNET_DELEGATION="Microsoft.App/environments"
readonly SAL_ERROR_PATTERN='InUseSubnetCannotBeDeleted|ServiceAssociationLink|legionservicelink'
readonly RG_TAG_KEY="managedBy"

RG=""
LOCATION=""

# ソフトデリート済みのうち、この RG・リージョンのもの（ID とリージョン表記の大文字小文字・空白に依存しない）
_jq_filter_deleted() {
  jq -r --arg rg "${RG}" --arg loc "${LOCATION}" --arg idpath "$1" --arg locpath "$2" '
    def norm: ascii_downcase | gsub(" "; "");
    .[] | select((getpath($idpath | split(".")) // "" | ascii_downcase | contains("/resourcegroups/" + ($rg | ascii_downcase) + "/"))
      and ((getpath($locpath | split(".")) // "" | norm) == ($loc | norm))) | .name'
}

_deleted_foundry_accounts() {
  az cognitiveservices account list-deleted -o json | _jq_filter_deleted id location
}

_deleted_key_vaults() {
  az keyvault list-deleted --resource-type vault -o json | _jq_filter_deleted properties.vaultId properties.location
}

# RG の所有タグを検証し、削除対象を表示する（タグ不一致の RG は消さない）
_show_target_rg() {
  local tag expected
  expected="$(param_value prefix)"
  tag="$(az group show -n "${RG}" --query "tags.${RG_TAG_KEY}" -o tsv)"
  [[ "${tag}" == "${expected}" ]] \
    || die "RG ${RG} のタグ ${RG_TAG_KEY} が '${expected}' でない（現在: '${tag}'）。このスクリプトで作った RG ではないため中止"
  log "削除対象（RG ${RG} 内のリソース）:"
  az resource list -g "${RG}" --query "[].{name:name,type:type}" -o table >&2
}

_delete_foundry_accounts() {
  local accounts account deps dep projs proj
  accounts="$(az cognitiveservices account list -g "${RG}" --query "[].name" -o tsv)"
  for account in ${accounts}; do
    deps="$(az cognitiveservices account deployment list -g "${RG}" -n "${account}" --query "[].name" -o tsv)"
    for dep in ${deps}; do
      log "モデルデプロイ削除: ${dep}"
      az cognitiveservices account deployment delete -g "${RG}" -n "${account}" --deployment-name "${dep}"
    done
    projs="$(az cognitiveservices account project list -g "${RG}" -n "${account}" --query "[].name" -o tsv)"
    for proj in ${projs}; do
      log "プロジェクト削除: ${proj##*/}"
      az cognitiveservices account project delete -g "${RG}" -n "${account}" --project-name "${proj##*/}"
    done
    log "Foundry アカウント削除: ${account}"
    az cognitiveservices account delete -g "${RG}" -n "${account}"
  done
}

# 今回削除した分と、以前の実行で削除済み・未パージの分をまとめてパージする
_purge_foundry_accounts() {
  local accounts account
  accounts="$(_deleted_foundry_accounts)"
  for account in ${accounts}; do
    log "Foundry アカウントのパージ: ${account}"
    az cognitiveservices account purge -g "${RG}" -n "${account}" -l "${LOCATION}"
  done
}

# 委任サブネットの SAL が解放されるまでサブネット削除をリトライする
_wait_sal_release() {
  local vnets vnet subnets subnet deadline
  deadline=$(( $(date +%s) + SAL_WAIT_MAX_MIN * 60 ))
  vnets="$(az network vnet list -g "${RG}" --query "[].name" -o tsv)"
  for vnet in ${vnets}; do
    subnets="$(az network vnet subnet list -g "${RG}" --vnet-name "${vnet}" \
      --query "[?delegations[?serviceName=='${AGENT_SUBNET_DELEGATION}']].name" -o tsv)"
    for subnet in ${subnets}; do
      local err
      until err="$(az network vnet subnet delete -g "${RG}" --vnet-name "${vnet}" -n "${subnet}" --only-show-errors 2>&1)"; do
        printf '%s' "${err}" | grep -Eqi "${SAL_ERROR_PATTERN}" || die "サブネット削除に失敗（SAL 以外の原因）: ${err}"
        (( $(date +%s) < deadline )) || die "SAL が ${SAL_WAIT_MAX_MIN} 分で解放されない。時間をおいて再実行する"
        log "SAL の解放待ち（${subnet}）。${SAL_RETRY_INTERVAL_SEC} 秒後に再試行"
        sleep "${SAL_RETRY_INTERVAL_SEC}"
      done
      log "委任サブネットを削除: ${subnet}"
    done
  done
}

_delete_key_vaults() {
  local kvs kv
  kvs="$(az keyvault list -g "${RG}" --query "[].name" -o tsv)"
  for kv in ${kvs}; do
    log "Key Vault 削除: ${kv}"
    az keyvault delete -n "${kv}" -o none
  done
}

# ソフトデリートで同名の再作成が詰まらないよう、ワークスペースは完全削除する
_delete_log_analytics() {
  local workspaces ws
  workspaces="$(az monitor log-analytics workspace list -g "${RG}" --query "[].name" -o tsv)"
  for ws in ${workspaces}; do
    log "Log Analytics ワークスペースを完全削除: ${ws}"
    az monitor log-analytics workspace delete -g "${RG}" -n "${ws}" --force --yes
  done
}

_purge_key_vaults() {
  local kvs kv
  kvs="$(_deleted_key_vaults)"
  for kv in ${kvs}; do
    log "Key Vault のパージ: ${kv}"
    az keyvault purge -n "${kv}" -l "${LOCATION}"
  done
}

# 残存があれば一覧を表示して異常終了する
_check_leftovers() {
  local left=0 out rg_exists
  rg_exists="$(az group exists -n "${RG}")"
  if [[ "${rg_exists}" == "true" ]]; then
    log "RG が残っている: ${RG}"; az resource list -g "${RG}" --query "[].{name:name,type:type}" -o table; left=1
  fi
  out="$(_deleted_foundry_accounts)"
  [[ -z "${out}" ]] || { log "未パージの Foundry アカウント: ${out}"; left=1; }
  out="$(_deleted_key_vaults)"
  [[ -z "${out}" ]] || { log "未パージの Key Vault: ${out}"; left=1; }
  (( left == 0 )) || die "残存がある。内容を確認して再実行する"
}

main() {
  parse_common_args "$@"
  require_tools
  init_tmp_dir
  confirm_subscription
  build_params
  RG="$(resolve_rg_name)"
  LOCATION="$(param_value location)"

  local rg_exists
  rg_exists="$(az group exists -n "${RG}")"
  if [[ "${rg_exists}" == "true" ]]; then _show_target_rg; fi
  confirm "RG ${RG} の全リソースを削除し、Foundry アカウントと Key Vault をパージする。元に戻せない。続行するか"
  confirm "hosted agent を踏み台で削除済みか（azd ai agent delete。データプレーンのオブジェクトで、PNA 無効のため VNet 内から削除する）"

  if [[ "${rg_exists}" == "true" ]]; then
    _delete_foundry_accounts
    _purge_foundry_accounts
    _wait_sal_release
    _delete_key_vaults
    _purge_key_vaults
    _delete_log_analytics
    log "RG 削除: ${RG}（VM・Bastion・PE・DNS・NAT・VNet ほか）"
    az group delete -n "${RG}" --yes
  else
    log "RG ${RG} はない。パージ漏れだけ確認する"
    _purge_foundry_accounts
    _purge_key_vaults
  fi

  _check_leftovers
  log "全削除が完了。予算（サブスクリプションスコープ）は残している"
  log "Snowflake の後片付け：Snowsight で snowflake/sql/90_teardown.sql を実行する（PAT 失効・ルールをダミー IP に戻す）"
}

main "$@"
