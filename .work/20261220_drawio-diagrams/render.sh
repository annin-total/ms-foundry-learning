#!/usr/bin/env bash
# docs/diagrams/*.drawio（引数で個別指定可）を PNG に書き出す
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
files=("$@"); [ ${#files[@]} -eq 0 ] && files=("$repo"/docs/diagrams/*.drawio)
for f in "${files[@]}"; do
  out="$here/png/$(basename "${f%.drawio}").png"
  drawio -x -f png -s 1.5 -b 20 -o "$out" "$f" >/dev/null 2>&1
  echo "$out"
done
