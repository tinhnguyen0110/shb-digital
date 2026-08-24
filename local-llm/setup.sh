#!/usr/bin/env bash
# Dựng LLM on-prem cho provider `local`. Chạy: bash local-llm/setup.sh [model]
# Vì sao script riêng thay vì docker: Ollama cần truy cập GPU Metal/CUDA trực tiếp —
# chạy trong container trên macOS mất GPU, tốc độ sập ~10x.
set -euo pipefail
MODEL="${1:-ornith:9b-q8_0}"

command -v ollama >/dev/null || { echo "❌ Chưa có ollama → https://ollama.com/download"; exit 1; }

# Ollama cũ không đọc được manifest model mới (lỗi 412). Bản tối thiểu đã verify: 0.32.15
echo "▶ ollama $(ollama --version 2>&1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | tail -1)"

echo "▶ Kéo model: $MODEL"
ollama pull "$MODEL"

# Vì sao đặt các biến này:
#   FLASH_ATTENTION + KV_CACHE_TYPE=q8_0 → KV cache còn ~½, đủ chỗ cho ctx dài trên máy RAM hẹp
#   MAX_LOADED_MODELS=1 + NUM_PARALLEL=1 → máy 24GB chỉ đủ 1 model; 2 model cùng nạp = tràn swap
#   HOST=0.0.0.0 → cho máy khác trong mạng nội bộ/tailnet gọi (bỏ nếu chỉ chạy 1 máy)
pkill -f "ollama serve" 2>/dev/null || true
sleep 2
#   CONTEXT_LENGTH=262144 → mặc định cho model KHÔNG ghim num_ctx. Đo thực trên Ornith 9B:
#     4k→256k (gấp 64 lần) chỉ tốn thêm 3.3GB nhờ flash-attn + KV nén q8 + GQA. Để mặc định
#     4096 là bẫy chết người: prompt dài bị CẮT ÂM THẦM, model "tự dưng quên", không báo lỗi.
#     Model nặng (27B) tự bảo vệ bằng num_ctx ghim trong Modelfile — Modelfile ĐÈ được global.
#   KEEP_ALIVE=30m → giữ model trong RAM giữa các câu hỏi; nạp lại tốn 4-9s.
OLLAMA_HOST="${OLLAMA_HOST:-0.0.0.0:11434}" \
OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 \
OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 \
OLLAMA_CONTEXT_LENGTH="${OLLAMA_CONTEXT_LENGTH:-262144}" \
OLLAMA_KEEP_ALIVE="${OLLAMA_KEEP_ALIVE:-30m}" \
nohup ollama serve > /tmp/ollama-shb.log 2>&1 &
sleep 4

echo "▶ Nhắc: thêm LOCAL_KEY=bất-kỳ vào .env (registry đòi biến tồn tại, Ollama không kiểm)"
echo "▶ Kiểm tra: bash local-llm/healthcheck.sh $MODEL"
