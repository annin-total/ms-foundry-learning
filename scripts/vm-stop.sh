#!/usr/bin/env bash
# 参考実装・デプロイ未検証・確認日 2026-12-20
# 踏み台 VM の割り当て解除と電源状態の確認（OS の停止だけでは課金が続くため deallocate する）
# 使い方: scripts/vm-stop.sh [--param-file <path>] [--yes]
set -euo pipefail
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

main() {
  parse_common_args "$@"
  require_tools
  resolve_vm
  log "現在の状態: $(vm_power_state)"
  confirm "踏み台 VM ${VM_NAME} を割り当て解除するか"
  az vm deallocate -g "${VM_RG}" -n "${VM_NAME}" -o none
  local state
  state="$(vm_power_state)"
  log "停止後の状態: ${state}"
  [[ "${state}" == "VM deallocated" ]] || die "割り当て解除になっていない（${state}）"
}

main "$@"
