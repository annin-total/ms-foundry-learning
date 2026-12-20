#!/bin/zsh
# Claude Code の headersHelper 用。macOS キーチェーンの PAT から認証ヘッダーの JSON を出力する
set -euo pipefail

readonly KEYCHAIN_SERVICE="fdylab-snowflake-pat"

pat="$(security find-generic-password -a "$USER" -s "$KEYCHAIN_SERVICE" -w)"
printf '{"Authorization":"Bearer %s","X-Snowflake-Authorization-Token-Type":"PROGRAMMATIC_ACCESS_TOKEN"}\n' "$pat"
