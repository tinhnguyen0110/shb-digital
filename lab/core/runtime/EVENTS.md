# EVENT CONTRACT — SDK → trace DB → FE (probe bằng payload THẬT 11/7/2026)

> Nguồn: `probe_events.py` → `missions/bank-crm-danang/ledger/raw_events.json`
> (78 messages, session haiku 1 câu 1 tool call). Pattern serialize: DevCrew
> `event_serializer.py` — "serialize what SDK gives", redact secrets trước khi ra FE.

## 1. SDK trả gì (đã bắt tận tay, không phải đọc docs)

| Message | Field đáng tiền | Ghi chú từ payload thật |
|---|---|---|
| `SystemMessage(init)` | session_id, model THẬT, tools[], mcp_servers[].status, apiKeySource:"none" | ⚠ xem finding F1 |
| `StreamEvent` | event.type: `message_start`(+usage input) / `content_block_start` / `content_block_delta`(×44 — text từng mẩu) / `content_block_stop` / `message_delta` / `message_stop` | nguồn TYPING thật cho FE — poll 2s hiện tại chỉ là tạm |
| `AssistantMessage` | content[Thinking/Text/ToolUse], **usage PER-MESSAGE** (input/output/cache tokens), error(enum: rate_limit, billing…) | ThinkingBlock có `signature` dài — CẮT trước khi ra FE |
| `ToolUseBlock` | **id** (toolu_xxx), name, input | |
| `UserMessage` | content[ToolResultBlock: **tool_use_id**, content, is_error], tool_use_result | link call↔result CHÍNH XÁC qua id |
| `RateLimitEvent` | status, **resets_at**, rate_limit_type:"five_hour", utilization | = QUOTA SUBSCRIPTION realtime — hiển thị lên UI được (rủi ro session-limit của trận!) |
| `ResultMessage` | subtype, stop_reason, total_cost_usd, usage (gồm **cache_read/creation tokens**), num_turns, duration | cost thật phải tính cả cache |
| `TaskStarted/Progress/NotificationMessage` | (chưa gặp trong probe — của subagent Task) | serialize fallback `{__type, raw}` |

## 2. FINDINGS từ probe — việc phải sửa

**F1 (config theo cỡ bộ tool — KHÔNG phải bug, lead đính chính 11/7):** mặc định harness
nạp builtin + DEFER MCP tools (con ToolSearch khi cần) — đó là THIẾT KẾ cho scale
(progressive disclosure, Trụ 10: trăm tool thì tìm-khi-cần thay vì nạp hết context).
Với bộ tool NHỎ (≤~10 như CRM): `tools=[]` nạp thẳng lợi hơn — đo được: turns 3→2,
messages 78→45, cost −7%. LUẬT: bộ tool nhỏ → nạp thẳng; bộ tool lớn (adapter D-Day
nhiều endpoint, mission sau) → giữ defer+search, và đó là hành vi đúng.

**F2: link tool call↔result phải theo `tool_use_id`**, không pop-theo-tên như bridge hiện
tại (2 call cùng tool song song sẽ lẫn). Trace v2: event `tool_call` ghi kèm id từ
ToolUseBlock; bridge map qua thứ tự trong cùng handler là đủ khi chưa parallel — nhưng
schema PHẢI có cột id từ giờ.

**F3: cost/token hiển thị phải gồm cache** (cache_read_input_tokens riêng dòng — liên quan
trực tiếp túi tiền subscription trong trận).

## 3. FE EVENT CONTRACT v2 (đề xuất — FE nhận đúng bộ này, không nhận raw SDK)

```jsonc
// GET /sessions/{id} → events[]  (giữ 8 type cũ, nâng payload)
{"seq": 1, "type": "user",           "payload": {"text": "..."}, "ts": "..."}
{"seq": 2, "type": "assistant_text", "payload": {"text": "...", "usage": {"in": 1964, "out": 496, "cache_read": 0}}}
{"seq": 3, "type": "thinking",       "payload": {"text": "cắt 500 ký tự"}}          // bỏ signature
{"seq": 4, "type": "tool_call",      "payload": {"id": "toolu_xx", "tool": "...", "args": {...}}}
{"seq": 5, "type": "tool_result",    "payload": {"id": "toolu_xx", "tool": "...", "latency_ms": 5,
                                                  "result": {...}, "size_tokens_est": 123, "rows": 4}}
{"seq": 6, "type": "lead_note",      "payload": {"text": "...", "author": null}}
{"seq": 7, "type": "result",         "payload": {"subtype": "success", "stop_reason": "end_turn",
                                                  "cost_usd": 0.0102, "num_turns": 3, "duration_ms": 8327,
                                                  "usage": {"in":..., "out":..., "cache_read":...}}}
{"seq": 8, "type": "rate_limit",     "payload": {"status": "allowed", "type": "five_hour", "resets_at": 1783713600}}  // MỚI
// (sau, khi làm streaming SSE): {"type": "delta", "payload": {"text": "mẩu"}} từ content_block_delta
```

Luật ra FE: redact secret patterns (bê `_SECRET_PATTERNS` DevCrew — thêm pattern PII bank
sau) · thinking cắt · signature bỏ · size_tokens_est = len/4 server tính sẵn.

## 4. Đường nâng cấp streaming (chưa làm — chờ design lead)

Poll 2s hiện tại đủ cho trận. Khi cần typing thật: SSE endpoint đọc StreamEvent
`content_block_delta` → FE nhận `delta`; DevCrew đã có mẫu publisher (Redis seq —
mình 1 process thì seq in-memory đủ).
