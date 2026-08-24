# AUDIT — Memory leak backend (BE-1, 12/7/2026)

**Kết luận 1 dòng:** TÌM RA LEAK THẬT, ĐÃ ĐO. Nguyên nhân 2 server chết cùng lúc =
**mỗi StudentSession spawn 1 subprocess `claude` CLI ~315MB mà KHÔNG BAO GIỜ được disconnect** →
tích tụ tới OOM hệ thống. Các nghi phạm khác: sạch hoặc GC-bounded (chi tiết dưới).

## Đo thật (không chỉ đọc)

Baseline runtime :8960 (pid 10591) idle: 0 subprocess con, tree RSS 88MB, 15 fd, live=0.

Spawn 3 phiên haiku (câu 1-shot rẻ "liệt kê 2 khách hàng"):

| Mốc | runtime children | tree RSS | live_sessions | status phiên |
|---|---|---|---|---|
| baseline | 0 | 88 MB | 0 | — |
| t+5s (đang chạy) | 3 | **1105 MB** | 3 | running |
| t+25s (xong) | 3 | 1067 MB | 3 | **idle** |
| idle +120s | 3 | 1046 MB | 3 | **idle** |
| idle +184s | **3 (còn sống)** | **1046 MB** | **3** | **idle** |

→ **~327 MB/phiên**, subprocess sống mãi sau khi bài XONG (status=idle). 100 SDK session như hệ
hôm nay chạy = ~30GB → thừa sức giết cả máy 32GB. Đúng triệu chứng "cả 2 server chết cùng lúc"
(OOM killer, không phải 1 process phình).

## LEAK #1 — StudentSession không bao giờ disconnect (NGHIÊM TRỌNG — nguyên nhân crash)

**Cơ chế:** `runtime/session.py:67-68` mỗi phiên `ClaudeSDKClient().connect()` → SDK
(`_internal/transport/subprocess_cli.py:371 anyio.open_process`) spawn 1 subprocess `claude` CLI
(node) làm con của runtime. Subprocess CHỈ chết khi gọi `client.disconnect()`.

- `session.py:96-98` `close()`→`disconnect()` là **NƠI DUY NHẤT** disconnect.
- **KHÔNG CHỖ NÀO gọi `sess.close()`** (grep toàn api/ + runtime/ ngoài grader.py — grader.py là
  client RIÊNG, short-lived, có `finally: disconnect()` đúng).
- `api/deps.py:66` `_sessions[sid]=sess` set lúc spawn; **chỉ `.pop` ở NHÁNH LỖI** (`_safe_start`
  line 75). Nhánh thành công (bài xong, ResultMessage → status idle): **KHÔNG pop, KHÔNG close** →
  subprocess + entry dict + client SDK sống mãi.

**3 lỗ hổng con:**
1. **Phiên idle giữ mãi** — không có TTL/reaper. Bài xong rồi vẫn ghim (đo: idle 184s vẫn 3 con).
   Phiên chấm (`/cham`, autograde) nộp phiếu xong = coi như done, cũng không đóng.
2. **Nhánh lỗi cũng leak subprocess** (advisor bắt): `_safe_start` line 74-75 `pop()` nhưng KHÔNG
   `close()`. Nếu `start()` throw SAU `connect()` (line 68) → subprocess mồ côi, mất cả handle
   (pop khỏi dict rồi → không interrupt/kill được qua API nữa).
3. **`interrupt()` KHÔNG reap** (đo thật): `session.py:92-94` gọi `client.interrupt()` (dừng lượt)
   nhưng KHÔNG disconnect, KHÔNG pop `_sessions`. Sau interrupt 3 phiên: vẫn 3 con sống, vẫn live=3.
   → `/sessions/delete` báo "ĐANG_SỐNG" từ chối xoá (sessions.py:118) → phiên kẹt vĩnh viễn.

**Reaper thật sự duy nhất hiện tại = process runtime chết** (kill/restart). Đó là lý do restart
sạch mọi thứ, và tại sao leak vô hình cho tới khi OOM.

## SẠCH / không phải nguyên nhân crash

**#2 Tool server :8950 sqlite conn** (advisor nghi đúng semantics, sai impact — đã đo):
`with sqlite3.connect(...) as conn` KHÔNG close (chỉ commit/rollback). Đo 200→700 call:
db-fд bò 3→22→34→46 **rồi rớt về 3** (GC finalize theo lô). Sawtooth 3↔46, **GC-bounded, KHÔNG
unbounded**. Là nit robustness (nên `conn.close()` tường minh / dùng conn chung), KHÔNG gây crash.
httpx trong bridge (`bridge.py:132 async with AsyncClient`) đóng đúng — sạch.

**#3 asyncio task mồ côi:** `_update_diem` (grading.py:66) có `return` mọi nhánh (nộp xong / phiên
chết) → task tự kết thúc, không giữ ref quá 120×3s. `_safe_start` xong là done. `create_task`
không giữ ref biến nhưng task tự chạy tới hết — không phải leak task. (Leak thật là qua `sess` bên
trong, đã tính ở #1.)

**#5 Trace `self._seq` dict** (nghi phạm sổ tay lead): `store/base.py:138` dict int-per-sid, POP
đúng ở `store/sessions.py:112 delete_sessions`. Vài byte/phiên sống, bounded. **SẠCH.**

**#2b `_traces` + sqlite conn/mission:** mở 1 lần/mission giữ suốt đời — CHẤP NHẬN ĐƯỢC (đúng như
lead phán), số mission cố định, không theo phiên. Xác nhận sạch.

## Đề xuất vá — xếp ưu tiên (CHƯA vá, chờ duyệt)

**P0 — bịt LEAK #1 (bắt buộc trước thi thật 17-19/7):**
- **(a) Đóng client khi phiên tới terminal.** Trong `_consume` (session.py) khi `ResultMessage`
  set status idle/error → nếu phiên KHÔNG interactive (grader/scorer: tag "grader") thì
  `await self.close()` + báo deps pop `_sessions`. Phiên interactive (bài học để `/say` tiếp) thì
  GIỮ nhưng...
- **(b) Reaper idle-TTL.** Task nền quét `_sessions`, phiên status idle/interrupted quá N phút
  (vd 10') không hoạt động → `close()` + pop. (Cần thêm field last_activity.)
- **(c) Nhánh lỗi `_safe_start`:** thêm `try: await sess.close()` TRƯỚC/ngoài `pop` (line 74-75)
  để không mồ côi subprocess khi start throw sau connect.
- **(d) `interrupt()`:** sau `client.interrupt()` cân nhắc `disconnect()` + pop (hoặc để reaper
  TTL lo). Ít nhất `/sessions/delete` nên cho phép force-kill phiên interrupted.

**P1 — robustness tool server (#2):** đổi `with _conn() as conn:` → `conn = _conn(); try: ...;
finally: conn.close()` để fd không sawtooth dưới burst. Nhỏ, an toàn.

**Số đo tham chiếu để verify sau vá:** spawn 3 haiku, sau khi status=idle + đợi TTL → children
phải về 0, live về 0, tree RSS về ~88MB. (Baseline sạch = 0 con / 88MB / 15fd.)

## Dọn dẹp phiên test
3 phiên leak-audit đã kill subprocess (reclaim ~950MB) + archived (ẩn khỏi list, sổ giữ). Chúng
minh hoạ luôn bug (c)/(d): sau kill tay, `live=3` vẫn kẹt trong `_sessions` (client chết, dict còn).

---

# RESOLUTION (12/7 — sếp chốt CLOSE-ON-DONE + kill-resume, đã verify + ship)

Hướng cuối KHÁC đề xuất P0 ban đầu: thay "giữ phiên sống + reaper đóng" bằng **close-on-done là
chính** (sau khi kill-resume PASS → giữ subprocess sống thành vô nghĩa). Kiến trúc **Arch 1**:
mỗi lượt (start/say) tự connect → chạy → `_do_close()` NGAY trong CÙNG task (finally, dưới lock).

**Vì sao dưới-task + dưới-lock (2 án trong lúc vá):**
1. **anyio cancel-scope**: `client.connect()` vào cancel-scope trong task nào thì `disconnect()`
   PHẢI ở chính task đó. Bản TTL đầu gọi disconnect từ task reaper → `RuntimeError: exit cancel
   scope in a different task`, subprocess KHÔNG chết (live=0 nhưng children=3). → close-on-done
   đóng in-task, hết lỗi.
2. **race close-vs-revive**: `start()` close ngoài lock → `/say` revive (dựng CLI mới resume=id)
   trong khi CLI cũ còn giữ transcript → phiên TREO im (status kẹt 'running', 0 event). → đưa
   close-on-done VÀO lock: `/say` đợi close xong mới revive sạch, hoặc thắng lock dùng lại client cũ.

**Cơ chế shipped:**
- `cli_session_id` (cột mới, English key): bắt từ `ResultMessage.session_id` lượt đầu → resume.
- close-on-done: `start()`/`say()` finally `async with lock: _do_close()` — giải phóng ~315MB tức thì.
- revive-on-say: `/say` phiên đã đóng → `revive()` dựng CLI `resume=cli_session_id`. Rehydrate từ
  SỔ nếu phiên đã rời `_sessions` (reaper/restart). Pattern DevCrew retry-fresh: resume chết
  (`ProcessError`) → ghi vết `resume_failed` + fresh connect (không bó tay).
- reaper idle-TTL: HẠ CẤP thành lưới an toàn (pop entry phiên bỏ hẳn quá TTL, default 900s
  `configs/_base_.yaml runtime.idle_ttl_sec`). Gần như không còn phải disconnect gì.
- P1 tool server `try/finally: conn.close()`: đã làm.

**GATE — đã verify thật (không chỉ đọc):**
- close-on-done: spawn haiku → status idle → children 1→0, tree RSS →92MB baseline. PASS.
- revive + CONTEXT: seed "ZX-7734"/"8899" → close → /say hỏi lại → trả ĐÚNG mã. PASS.
- **#555 same-id**: cli_session_id turn1 == turn2 (không lặng lẽ mở phiên mới). PASS.
- **race**: bắn /say lúc children=1 (mid-disconnect) → lock chờ → revive sạch → context OK,
  KHÔNG treo. PASS.
- **kill -9 restart**: seed "PHOENIX-42" → kill -9 cả runtime+con → restart → /say → trả
  "PHOENIX-42" (rehydrate+resume từ đĩa), same-id. PASS — đóng án zombie batch3-l2.
- **peak-RSS (bằng chứng đóng án OOM)**: burst 8 phiên → **peak 2739 MB** → all closed →92MB tại
  t=14s. Cũ: 8 phiên giữ mãi 2.7GB không hồi + tích lũy mỗi lô → ~30GB OOM giết 2 server. Giờ
  RSS về baseline sau vài giây.

Giới hạn đã biết: phiên custom_bridge (grader/teacher) KHÔNG rehydrate-sau-restart được (factory
bridge không lưu sổ) → /say rơi về replay; chấp nhận (phiên chấm one-shot). Tradeoff Arch 1: mỗi
/say tốn ~2-3s spawn+đọc transcript — lab chấp nhận (lead chốt), tối ưu sau nếu đối chất nhiều lượt.
