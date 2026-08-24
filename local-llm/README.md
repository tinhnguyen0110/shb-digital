# LLM on-prem cho provider `local`

Dựng model chạy **ngay trên hạ tầng ngân hàng** để phục vụ luận điểm chủ quyền dữ liệu:
hội thoại khách hàng, dư nợ, hồ sơ tín dụng **không rời máy** — không gọi ra API bên ngoài.
Đây là đường demo phụ bên cạnh các provider cloud (D-45), không phải đường chính.

---

## 🚨 SAU KHI REBOOT MÁY M1 — CHẠY ĐÚNG LỆNH NÀY

**Triệu chứng hỏng câm:** Ollama vẫn chạy, healthcheck vẫn xanh, model vẫn trả lời — nhưng
context rơi về mặc định 4096, prompt dài bị **cắt lặng không báo lỗi**. Agent nhận tool schema
rỗng, trả lời rỗng hoặc lan man. **Model trả rỗng / agent nói thiếu thông tin → nghi ctx TRƯỚC,
đừng nghi model.** Đây không phải giả thuyết — đã gây fail thật 3/3 smoke SDK ngày 24/08/2026
(input_tokens báo 2050 dù prompt 34KB), mất nửa buổi mới root-cause ra (D-112).

### 1. Lệnh dựng lại (copy nguyên văn)

```bash
pkill -f "ollama serve" 2>/dev/null; sleep 2
OLLAMA_HOST=0.0.0.0:11434 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 OLLAMA_CONTEXT_LENGTH=65536 OLLAMA_KEEP_ALIVE=30m nohup ollama serve > /tmp/ollama-shb.log 2>&1 &
```

### 2. Kiểm tra 5 giây — ctx đã ăn chưa

```bash
# Xem model đã ghim per-model chưa (num_ctx phải xuất hiện trong "parameters")
curl -s localhost:11434/api/show -d '{"model":"ornith-9b-shb"}' | grep -A2 parameters
curl -s localhost:11434/api/show -d '{"model":"qwen3.8-27b-shb"}' | grep -A2 parameters

# Bắn prompt lớn thật, đọc prompt_eval_count ngược lại — PHẢI khớp độ dài prompt thật,
# KHÔNG được là một con số nhỏ cố định (dấu hiệu cắt lặng). Dùng Python cho chắc quote:
python3 -c '
import json, subprocess
prompt = ("x " * 5000) + "nhắc lại: OK"
payload = json.dumps({"model":"ornith-9b-shb","stream":False,"think":False,
                       "messages":[{"role":"user","content":prompt}]})
r = subprocess.run(["curl","-s","localhost:11434/api/chat","-d",payload],capture_output=True,text=True,timeout=120)
d = json.loads(r.stdout)
print("prompt_eval_count:", d.get("prompt_eval_count"))
'
# ĐÃ VERIFY 24/08/2026: máy đúng cấu hình trả prompt_eval_count=5074 (khớp ~5000 từ gửi vào).
# Nếu chỉ vài trăm/vài nghìn bất thường thấp → context ĐANG bị cắt, quay lại bước 1.
```

⚠️ Lệnh trên KHÔNG sống qua reboot tiếp theo — đây là vá tạm bằng tay. LaunchAgent tự khởi động
đúng cấu hình đang chờ duyệt (xem mục cuối README) — khi có rồi, mục này chỉ còn giá trị dạy
cách nhận diện triệu chứng, không cần chạy lệnh tay nữa.

---

## Vì sao KHÔNG cần gateway dịch

SDK của hệ nói giọng Anthropic. Ollama (≥0.12) phục vụ sẵn `/v1/messages` **đúng giọng
Anthropic**, nên provider `local` chỉ cần đổi `base_url` — không thêm tầng LiteLLM/proxy nào.

Verify lại 24/08/2026 trên Ollama 0.32.15:

```
POST http://localhost:11434/v1/messages  → HTTP 200
{"type":"message","content":[{"type":"thinking",...},{"type":"text","text":"OK"}], ...}
```

Bớt được một tầng = bớt một điểm hỏng. Chỉ dựng gateway nếu sau này cần API key hoặc gộp
nhiều backend dưới một URL — Ollama không có hai thứ đó.

## Chọn model theo RAM máy

| Model | Dung lượng | RAM tối thiểu | Ghi chú |
|---|---:|---:|---|
| `qwen3:8b` | 5,2 GB | 8 GB | mặc định cũ, nhẹ nhất — vẫn qua đủ 3 bài healthcheck |
| `ornith:9b-q8_0` | 9,5 GB | 16 GB | **khuyến nghị** — quant Q8 gần như không mất chất lượng; model reasoning |
| `qwen3.8:27b` | 17 GB | **32 GB** | mạnh nhất nhưng **tràn CPU trên máy 24 GB** (đo thực: 20–22% lớp chạy CPU → chậm ~4×) |

Nguyên tắc chọn: model phải nằm **trọn trong phần RAM mà GPU được giữ** (macOS mặc định
cấp cho Metal ~⅔ RAM). Tràn ra CPU dù chỉ 20% cũng làm tốc độ sập nhiều lần.

## Dựng

```bash
bash local-llm/setup.sh ornith:9b-q8_0     # kéo model + khởi động ollama đúng cấu hình
echo "LOCAL_KEY=local-onprem" >> .env             # Ollama không kiểm key, registry chỉ đòi biến tồn tại
```

Rồi dán block trong `providers.local.yaml` đè lên block `local` của `configs/providers.yaml`,
và chọn provider bằng `SHB_PROVIDER=local` (hoặc để trống dùng default).

## Dùng GGUF tải tay (khi bản registry không vừa RAM)

Bản trên registry Ollama không phải lúc nào cũng là bản đóng gói tốt nhất. Ví dụ thật:
`qwen3.8:27b` trên registry nặng **17 GB** → vượt phần RAM macOS cấp cho GPU trên máy 24 GB,
tràn ~20% lớp ra CPU, tốc độ sập ~4×. Bản **Unsloth Dynamic v3 `UD-IQ4_XS` chỉ 13,3 GB**,
vẫn hạng 4-bit, vừa trọn GPU và còn dư chỗ cho context dài.

Nguyên tắc chọn file GGUF: **lấy bản lớn nhất mà vẫn nhỏ hơn ~⅔ RAM máy**, đừng mặc định
tin bản registry.

```bash
# 1. Tải GGUF (+ mmproj nếu cần đọc ảnh) từ HuggingFace về máy có internet
curl -L -C - -o Qwen3.8-27B-UD-IQ4_XS.gguf \
  https://huggingface.co/unsloth/Qwen3.8-27B-GGUF/resolve/main/Qwen3.8-27B-UD-IQ4_XS.gguf

# 2. Đăng ký vào Ollama (sửa đường dẫn FROM trong Modelfile cho khớp máy)
ollama create qwen3.8-27b-shb -f local-llm/Modelfile.qwen27b

# 3. Kiểm tra
bash local-llm/healthcheck.sh qwen3.8-27b-shb
```

Xem `Modelfile.qwen27b` — đã ghi sẵn `num_ctx`, `temperature` và dòng nạp bộ chiếu ảnh.

## Docker: dùng khi nào, KHÔNG dùng khi nào

| Môi trường | Cách chạy | Vì sao |
|---|---|---|
| **Mac (máy demo)** | native — `bash local-llm/setup.sh` | Docker trên macOS **không truy cập được GPU Metal** → container chạy CPU thuần, chậm ~10× |
| **Server Linux có GPU NVIDIA** | `docker compose -f local-llm/docker-compose.yml up -d` | GPU passthrough chuẩn, có restart/healthcheck, hợp bàn giao vận hành |

```bash
# Server Linux — dựng + kéo model
docker compose -f local-llm/docker-compose.yml up -d
LOCAL_MODEL=ornith:9b-q8_0 docker compose -f local-llm/docker-compose.yml --profile init up model-init
```

Hai quyết định trong compose đáng nói:

- **Model nằm trên volume, không nướng vào image.** Image 14 GB rất khó chuyển và mỗi lần đổi
  model phải build lại; luồng air-gap bên dưới đã lo việc bê model qua máy khác rồi.
- **Tách khỏi `docker-compose.yml` gốc.** Để `docker compose up -d db` của luồng dev thường
  không vô tình kéo theo container model.

## Máy không có internet (air-gapped)

Kịch bản on-prem ngân hàng thật thường **không cho máy chủ ra internet** — lúc đó `ollama pull`
vô dụng. Đường đi: pull ở máy có mạng → đóng gói → bê qua USB → nạp.

```bash
# Trên máy CÓ internet
bash local-llm/offline/export-model.sh ornith:9b-q8_0 /Volumes/USB

# Trên máy đích (air-gapped)
bash local-llm/offline/import-model.sh /Volumes/USB/ollama-ornith-9b-q8_0.tar
```

`export-model.sh` chỉ đóng gói đúng các blob mà manifest tham chiếu (không copy cả thư mục
blobs vốn lẫn lộn nhiều model), kèm file `.sha256` để máy đích kiểm toàn vẹn sau khi copy —
file 10 GB copy qua USB hỏng vài byte là model nạp vào lỗi câm, rất khó truy.

## Tham số sampling (đừng tự chế)

Qwen3.8 có bộ tham số khuyến nghị riêng cho từng chế độ — dùng sai thì model lặp hoặc lan man:

| Chế độ | temperature | top_p | top_k | presence_penalty |
|---|---:|---:|---:|---:|
| Instruct (non-thinking) | 0.7 | 0.80 | 20 | **1.5** |
| Thinking | 1.0 | 0.95 | 20 | 0.0 |

Hai điều đáng lưu ý:

- **`presence_penalty 1.5` là phanh chống lặp.** Chạy greedy (`temperature 0`) trên model
  lượng tử hoá rất dễ rơi vào vòng lặp sinh vô hạn — đã gặp thật ở model khác. Chỉ hạ temp
  về 0 khi cần tái lập tuyệt đối (benchmark), và khi đó phải canh dấu hiệu lặp.
- **Qwen3.8 mặc định `reasoning_effort = xhigh`** — nghĩ rất sâu, đốt nhiều token và thời gian.
  Với ca nghiệp vụ thường nên hạ xuống `low`/`none` (Ollama: `"think": false`), chỉ bật cao
  cho ca cần suy luận nhiều bước.

## Kiểm tra trước khi demo

```bash
bash local-llm/healthcheck.sh ornith:9b-q8_0
```

Ba bài, **fail bài 2 là loại**:

1. **Endpoint giọng Anthropic** — sai shape thì SDK không nói chuyện được.
2. **Tool-call** — hệ multi-agent phải gọi tool để lấy số thật. Model không gọi được tool thì
   mọi con số nó nói ra là bịa, vi phạm luật "số không nguồn" (SPEC §15) — chỉ dùng để chat.
3. **Tiếng Việt** — toàn bộ hội thoại khách hàng là tiếng Việt có dấu.

### Kết quả đo 24/08/2026

| Model | Giọng Anthropic | Tool-call | Tiếng Việt | Tốc độ đo |
|---|---|---|---|---|
| `qwen3.8-27b-shb` (IQ4_XS, tải tay) | ✅ | ✅ `get_loan` | ✅ | **7,45 tok/s** @ctx 24k, 100% GPU · trần đo được 57k (49k = mức đang set, có biên an toàn) |
| `qwen3.8:27b` (registry, 17 GB) | ✅ | ✅ `get_loan` | ✅ | 3,7 tok/s @ctx 16k — tràn 20% CPU |
| `ornith:9b-q8_0` | ✅ | ✅ `get_loan` | ✅ | (đo lại khi máy sạch) |
| `qwen3:8b` | ✅ | ✅ `get_loan` | ✅ | — |

Con số đáng chú ý: **cùng hạng 4-bit, chỉ đổi cách đóng gói → nhanh gần 4× ở ctx 24k**
(bản registry tràn CPU, bản Unsloth vừa trọn GPU). Máy đo còn chạy app khác nên số thật có
thể nhỉnh hơn.

**Đọc kết quả này cho đúng:** đây là bài kiểm tra **sàn** — "model có chạy được hệ hay không",
không phải bài chấm chất lượng. Cả hai đều qua, nên healthcheck KHÔNG phải là căn cứ để chọn
model. Khác biệt thật giữa các model nằm ở chuỗi tool nhiều bước, suy luận dài và độ ổn định —
những thứ bài này không đo. Muốn chọn model có căn cứ thì phải chạy bench thật trên ca nghiệp vụ
(xem `bench/`).

## Cạm bẫy đã gặp thật

1. **Ornith là model reasoning.** Nó nghĩ trước rồi mới trả lời.
   - Qua `/v1/messages` và `/v1/chat/completions`: **không tắt được phần nghĩ** → phải để
     `max_tokens` dư dả. Cho 20 token thì phần nghĩ ăn hết, `content` trả về **rỗng** —
     nhìn như model hỏng nhưng thực ra là thiếu ngân sách token.
   - Qua `/api/chat` (native): `"think": false` tắt được hoàn toàn.
2. **Ollama cũ không kéo được model mới** — lỗi `412: requires a newer version`. Bản tối thiểu
   đã verify: 0.32.15.
3. **Context mặc định của Ollama là 4096 — bẫy nguy hiểm nhất trong danh sách này.**
   Prompt dài hơn bị **cắt âm thầm**: không lỗi, không cảnh báo, model chỉ đơn giản không thấy
   phần đầu. Triệu chứng là "model tự dưng quên" — cực khó truy. Gọi qua `/v1/chat/completions`
   hay `/v1/messages` thì client **không có cách nào** đặt `num_ctx` (hai chuẩn API đó không có
   tham số này), nên phải sửa ở phía server.
   `setup.sh` đặt `OLLAMA_CONTEXT_LENGTH=262144`. Đo thực trên Ornith 9B: 4k → 256k (gấp 64 lần)
   chỉ tốn thêm **3,3 GB**, vẫn 100% GPU — rẻ nhờ flash-attention + KV cache nén q8 + GQA.
   Model nặng tự giới hạn lại bằng `num_ctx` trong Modelfile: **Modelfile đè được global**
   (đã verify: global 262144 nhưng `qwen3.8-27b-shb` vẫn giữ 24576 như ghim).

4. **Máy 24 GB chỉ giữ 1 model tại một thời điểm.** Gọi model khác → unload/reload, trễ 10–30 giây.
   Đặt `OLLAMA_MAX_LOADED_MODELS=1` và `OLLAMA_NUM_PARALLEL=1` để tránh 2 model cùng nạp gây tràn swap.
   Nhiều người dùng cùng lúc = **xếp hàng**, không phải chạy song song.
5. **Nguồn điện ảnh hưởng tốc độ nghiêm trọng** (máy demo xách tay): chạy pin hoặc bật
   Low Power Mode làm decode sập nhiều lần. Trước khi demo/đo: cắm sạc, `pmset -a lowpowermode 0`.

## Cho máy khác trong mạng nội bộ gọi

`setup.sh` đã bind `0.0.0.0:11434`. Máy khác trong LAN/tailnet gọi:

```bash
curl http://<ip-máy-chạy-model>:11434/v1/messages \
  -H "anthropic-version: 2023-06-01" -H "Content-Type: application/json" \
  -d '{"model":"ornith:9b-q8_0","max_tokens":1000,"messages":[{"role":"user","content":"..."}]}'
```

**Không có xác thực ở tầng Ollama** — chỉ mở trong mạng tin cậy (tailnet/VPN nội bộ),
đừng phơi ra internet. Cần key thì phải thêm reverse proxy hoặc gateway phía trước.

## Giới hạn trung thực

- Model local **yếu hơn rõ rệt** Claude/GLM ở tool-call nhiều bước và suy luận dài — đây là
  demo chủ quyền dữ liệu, không phải đường chạy chính cho ca phức tạp.
- `cost_usd` mà SDK báo **không đúng** với provider ngoài Anthropic (kể cả local, dù thực tế
  chi phí bằng 0) — đọc số đó là sai.
- Tốc độ token/s chưa đo trong điều kiện chuẩn (số đo thử nghiệm đầu tiên bị nhiễu do máy
  chạy pin) — sẽ bổ sung khi có phép đo sạch.


## Context tối đa đo được (máy sạch, không app khác, 24/08/2026)

Mỗi model set context RIÊNG — độc lập nhau, vì máy chỉ giữ 1 model/lần
(`OLLAMA_MAX_LOADED_MODELS=1`) nên không có chuyện 2 context cộng dồn RAM.

| Model | Trần 100% GPU đo được | Đang set | Cách set |
|---|---:|---:|---|
| `ornith-9b-shb` | **262.144** (= trần thiết kế của chính model, chưa chạm giới hạn máy) | **262.144** | ghim trong `Modelfile.ornith` — 100% GPU xác nhận |
| `qwen3.8-27b-shb` | 57.344 (tràn CPU từ 59.392) | **49.152** | ghim riêng trong `Modelfile.qwen27b` (`PARAMETER num_ctx`) — đè mặc định server |

Set riêng từng model bằng `PARAMETER num_ctx` trong Modelfile của model đó; model nào không
ghim thì dùng mặc định server. Đổi context: sửa Modelfile → `ollama create <tên> -f <file>`.

**Tên model dùng trong provider (đã ghim context riêng):**
```
ollama create ornith-9b-shb    -f local-llm/Modelfile.ornith
ollama create qwen3.8-27b-shb  -f local-llm/Modelfile.qwen27b
```
