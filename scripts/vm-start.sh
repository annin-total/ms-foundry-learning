#!/usr/bin/env bash
# 参考実装・デプロイ未検証・確認日 2026-12-20
# 踏み台 VM の起動と電源状態の確認（起動済みでもそのまま成功する）
# 使い方: scripts/vm-start.sh [--param-file <path>] [--yes]
set -euo pipefail
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

main() {
  parse_common_args "$@"
  require_tools
  resolve_vm
  log "現在の状態: $(vm_power_state)"
  confirm "踏み台 VM ${VM_NAME} を起動するか"
  az vm start -g "${VM_RG}" -n "${VM_NAME}" -o none
  log "起動後の状態: $(vm_power_state)（接続はポータルの Bastion から）"
}

main "$@"
