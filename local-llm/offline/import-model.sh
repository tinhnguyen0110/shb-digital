#!/usr/bin/env bash
# Nạp model từ file .tar vào máy KHÔNG có internet.
# Chạy trên máy đích: bash local-llm/offline/import-model.sh /Volumes/USB/ollama-ornith-9b-q8_0.tar
set -euo pipefail
TAR="${1:?Thiếu đường dẫn file .tar}"
ROOT="${OLLAMA_MODELS:-$HOME/.ollama/models}"

if [ -f "$TAR.sha256" ]; then
  echo "▶ Kiểm tra toàn vẹn..."
  (cd "$(dirname "$TAR")" && shasum -a 256 -c "$(basename "$TAR").sha256") || { echo "❌ File hỏng khi copy"; exit 1; }
else
  echo "⚠️  Không có file .sha256 — bỏ qua kiểm tra toàn vẹn"
fi

mkdir -p "$ROOT"
tar -C "$ROOT" -xf "$TAR"
pkill -f "ollama serve" 2>/dev/null || true; sleep 2
echo "✅ Đã nạp. Khởi động lại: bash local-llm/setup.sh <model>  (bỏ bước pull vì đã có sẵn)"
ollama list 2>/dev/null || echo "   (chạy 'ollama serve' rồi 'ollama list' để xác nhận)"
