#!/usr/bin/env bash
# 参考実装・デプロイ未検証・確認日 2026-12-20
# deploy／destroy／vm-start／vm-stop の共通処理（source して使う）

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly REPO_ROOT
readonly DEFAULT_PARAM_FILE="${REPO_ROOT}/infra/bicep/params/main.bicepparam"
readonly DEPLOYMENT_NAME="deploy-fdylab-jpe"

PARAM_FILE="${DEFAULT_PARAM_FILE}"
YES=false
TMP_DIR=""
PARAMS_JSON=""
VM_RG=""
VM_NAME=""

log() { printf '[%s] %s\n' "$(date '+%H:%M:%S')" "$*" >&2; }
die() { log "エラー: $*"; exit 1; }

# 共通引数（--param-file、--yes）を解釈する
parse_common_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --param-file) [[ $# -ge 2 ]] || die "--param-file に値がない"; PARAM_FILE="$2"; shift 2 ;;
      --yes) YES=true; shift ;;
      -h|--help) printf '使い方: %s [--param-file <path>] [--yes]\n' "$0"; exit 0 ;;
      *) die "不明な引数: $1" ;;
    esac
  done
  [[ -f "${PARAM_FILE}" ]] || die "パラメータファイルがない: ${PARAM_FILE}"
}

# 確認プロンプト。--yes 指定時は省略。y 以外は中止
confirm() {
  local answer
  if [[ "${YES}" == true ]]; then log "確認を省略（--yes）: $1"; return 0; fi
  read -r -p "$1 [y/N]: " answer
  [[ "${answer}" == "y" || "${answer}" == "Y" ]] || die "中止した"
}

# スクリプト管理の一時ディレクトリ（終了時に削除）
init_tmp_dir() {
  TMP_DIR="$(mktemp -d)"
  chmod 700 "${TMP_DIR}"
  trap 'rm -rf "${TMP_DIR}"' EXIT
}

require_tools() {
  local cmd
  for cmd in az jq; do
    command -v "${cmd}" >/dev/null 2>&1 || die "${cmd} が見つからない"
  done
  az bicep version >/dev/null 2>&1 || die "Bicep CLI がない（az bicep install）"
}

# ログイン中のサブスクリプションを表示して確認する
confirm_subscription() {
  local name id
  name="$(az account show --query name -o tsv 2>/dev/null)" || die "az login が必要"
  id="$(az account show --query id -o tsv)"
  log "サブスクリプション: ${name}（${id}）"
  confirm "このサブスクリプションで続行するか"
}

# bicepparam を JSON に変換し PARAMS_JSON に置く
build_params() {
  PARAMS_JSON="${TMP_DIR}/params.json"
  az bicep build-params --file "${PARAM_FILE}" --outfile "${PARAMS_JSON}" --only-show-errors \
    || die "bicepparam の変換に失敗"
}

param_value() { jq -er --arg k "$1" '.parameters[$k].value' "${PARAMS_JSON}"; }

# デプロイ出力の値。デプロイ記録がなければ空文字
deployment_output() {
  az deployment sub show -n "${DEPLOYMENT_NAME}" \
    --query "properties.outputs.$1.value" -o tsv 2>/dev/null || true
}

# RG 名：デプロイ出力を優先し、なければ main.bicep と同じ規則で導出（デプロイ途中失敗時も削除できるように）
resolve_rg_name() {
  local rg
  rg="$(deployment_output resourceGroupName)"
  if [[ -z "${rg}" ]]; then
    rg="rg-$(param_value prefix)-$(param_value regionAbbr)"
  fi
  printf '%s' "${rg}"
}

# 踏み台 VM の RG・VM 名。デプロイ出力を優先し、なければ main.bicep と同じ規則で導出（再デプロイ失敗で出力が消えた場合用）
resolve_vm() {
  VM_RG="$(deployment_output resourceGroupName)"
  VM_NAME="$(deployment_output vmName)"
  if [[ -z "${VM_RG}" || -z "${VM_NAME}" ]]; then
    init_tmp_dir
    build_params
    VM_RG="$(resolve_rg_name)"
    VM_NAME="vm-$(param_value prefix)-jump-$(param_value regionAbbr)"
  fi
}

vm_power_state() {
  az vm get-instance-view -g "${VM_RG}" -n "${VM_NAME}" \
    --query "instanceView.statuses[?starts_with(code, 'PowerState/')].displayStatus | [0]" -o tsv
}
