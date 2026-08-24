#!/usr/bin/env bash
# Đóng gói model đã pull thành 1 file .tar để bê sang máy KHÔNG có internet.
# Vì sao cần: kịch bản on-prem ngân hàng thường air-gapped — không thể `ollama pull`.
# Chạy trên máy CÓ internet: bash local-llm/offline/export-model.sh ornith:9b-q8_0 /Volumes/USB
set -euo pipefail
MODEL="${1:-ornith:9b-q8_0}"; OUT="${2:-.}"
ROOT="${OLLAMA_MODELS:-$HOME/.ollama/models}"
NAME="${MODEL%%:*}"; TAG="${MODEL##*:}"
MAN="$ROOT/manifests/registry.ollama.ai/library/$NAME/$TAG"
[ -f "$MAN" ] || { echo "❌ Chưa pull model $MODEL (không thấy $MAN)"; exit 1; }

# Lấy đúng các blob mà manifest tham chiếu — KHÔNG copy cả thư mục blobs (30GB nhiều model lẫn lộn)
DIGESTS=$(python3 -c "
import json;m=json.load(open('$MAN'))
print(m['config']['digest']);[print(l['digest']) for l in m['layers']]")

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/manifests/registry.ollama.ai/library/$NAME" "$TMP/blobs"
cp "$MAN" "$TMP/manifests/registry.ollama.ai/library/$NAME/$TAG"
TOTAL=0
for D in $DIGESTS; do
  F="blobs/${D/:/-}"
  [ -f "$ROOT/$F" ] || { echo "❌ Thiếu blob $F"; exit 1; }
  cp "$ROOT/$F" "$TMP/$F"; TOTAL=$((TOTAL + $(stat -f%z "$ROOT/$F" 2>/dev/null || stat -c%s "$ROOT/$F")))
done

TAR="$OUT/ollama-${NAME}-${TAG}.tar"
# KHÔNG nén: GGUF đã lượng tử hoá, gzip gần như không giảm mà tốn hàng chục phút CPU
tar -C "$TMP" -cf "$TAR" .
shasum -a 256 "$TAR" | tee "$TAR.sha256"
echo "✅ $TAR ($(echo "scale=1;$TOTAL/1073741824" | bc) GB) — bê file này + file .sha256 sang máy đích"
