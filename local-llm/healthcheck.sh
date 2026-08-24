#!/usr/bin/env bash
# Kiểm tra model local có ĐỦ TIÊU CHUẨN chạy hệ multi-agent chưa.
# Vì sao 3 bài này: hệ #132 cần (1) endpoint giọng Anthropic, (2) tool-call — không có
# tool-call thì agent không truy vấn được dữ liệu thật, mọi con số thành "bịa" (§15),
# (3) tiếng Việt — toàn bộ hội thoại khách hàng là tiếng Việt.
set -uo pipefail
M="${1:-ornith:9b-q8_0}"; H="${OLLAMA_ENDPOINT:-http://127.0.0.1:11434}"
PASS=0; FAIL=0
ok(){ echo "  ✅ $1"; PASS=$((PASS+1)); }; no(){ echo "  ❌ $1"; FAIL=$((FAIL+1)); }

echo "=== Healthcheck model local: $M ==="

echo "[1/3] Endpoint giọng Anthropic (/v1/messages)"
R=$(curl -s -m 300 "$H/v1/messages" -H "anthropic-version: 2023-06-01" -H "Content-Type: application/json" \
  -d "{\"model\":\"$M\",\"max_tokens\":300,\"messages\":[{\"role\":\"user\",\"content\":\"Trả lời đúng 2 chữ: XIN CHAO\"}]}")
echo "$R" | grep -q '"type":"message"' && ok "trả đúng envelope Anthropic" || no "sai shape: $(echo "$R" | head -c 120)"

echo "[2/3] Tool-call (BẮT BUỘC — không có thì mọi số là bịa, §15)"
R=$(curl -s -m 300 "$H/api/chat" -d "{\"model\":\"$M\",\"stream\":false,\"think\":false,
 \"messages\":[{\"role\":\"user\",\"content\":\"Lãi suất khoản vay LN-001 là bao nhiêu?\"}],
 \"tools\":[{\"type\":\"function\",\"function\":{\"name\":\"get_loan\",\"description\":\"Tra cứu khoản vay theo mã\",
   \"parameters\":{\"type\":\"object\",\"properties\":{\"loan_id\":{\"type\":\"string\"}},\"required\":[\"loan_id\"]}}}],
 \"options\":{\"temperature\":0,\"num_predict\":300}}")
echo "$R" | grep -q '"tool_calls"' && ok "gọi được tool: $(echo "$R" | grep -oE '"name":"[a-z_]+"' | head -1)" \
  || no "KHÔNG gọi tool — model này chỉ dùng để chat, không chạy được agent"

echo "[3/3] Tiếng Việt"
R=$(curl -s -m 300 "$H/api/chat" -d "{\"model\":\"$M\",\"stream\":false,\"think\":false,
 \"messages\":[{\"role\":\"user\",\"content\":\"Giải thích 'dư nợ' trong 1 câu tiếng Việt.\"}],
 \"options\":{\"temperature\":0,\"num_predict\":200}}")
C=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('message',{}).get('content','')[:100])" 2>/dev/null)
echo "$C" | grep -qE "[àáâãèéêìíòóôõùúýăđĩũơư]" && ok "tiếng Việt có dấu: ${C:0:60}..." || no "không ra tiếng Việt: ${C:0:60}"

echo "=== KẾT QUẢ: $PASS pass / $FAIL fail ==="
[ "$FAIL" = "0" ] || exit 1
