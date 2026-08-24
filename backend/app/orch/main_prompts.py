"""Prompt-building cho MAIN turn (S8 — tách khỏi main_session.py để <400 LOC). Chỉ dựng text
prompt từ event/conv, không logic điều phối. _build_event_prompt (event→prompt) + customer
identity block (D-56)."""

from __future__ import annotations

import json
import logging
from typing import Any

log = logging.getLogger("orch.prompts")


def _customer_prompt_block(conv_id: str) -> str:
    """D-56: nếu ca creator = KHÁCH (users.role='customer'), trả block identity khách để prepend MAIN
    prompt. creator = ngân hàng (admin/user) HOẶC ca cũ → trả "" (không inject). owner_id của
    CREATOR (JOIN users by conversations.user_id — KHÁC /api/me lấy requester). Tên từ customers/
    businesses; không tìm thấy → fallback chỉ owner_id + log (không crash MAIN). Best-effort (lỗi DB → "")."""
    import psycopg2

    from app.db.config import DATABASE_URL

    try:
        conn = psycopg2.connect(DATABASE_URL)
        try:
            with conn.cursor() as cur:
                # creator: conversations.user_id = username (create dùng claims.username). JOIN role+owner_id.
                cur.execute(
                    "SELECT u.role, u.owner_id FROM conversations c JOIN users u ON c.user_id=u.username "
                    "WHERE c.id::text=%s",
                    (conv_id,),
                )
                row = cur.fetchone()
                if not row or row[0] != "customer":
                    return ""  # ngân hàng / ca cũ → không inject
                owner_id = row[1]
                if not owner_id:
                    # T9-1 (D-57): KHÁCH role=customer CHƯA có hồ sơ (owner_id NULL) → block đổi ý:
                    # thu hồ sơ bằng present_form, KHÔNG hỏi vặt từng câu. KHÁC 'set-but-missing'
                    # (owner_id có nhưng không trong customers → fallback block dưới) — 3 trạng thái riêng.
                    return (
                        "\n\n## KHÁCH HÀNG MỚI — CHƯA CÓ HỒ SƠ\nNgười đang chat là KHÁCH mới, CHƯA có "
                        "hồ sơ trong hệ thống. Khi cần thông tin hồ sơ (họ tên, thu nhập, mục đích "
                        "vay...) để thẩm định: GỌI tool present_form để hiện form thu thập trên canvas — "
                        "KHÔNG hỏi vặt từng câu trong chat. Khách điền xong hệ thống tự tạo hồ sơ và gọi "
                        "lại bạn. Xưng hô với khách (anh/chị)."
                    )
                # tên khách: customers (cá nhân) hoặc businesses (DN)
                cur.execute("SELECT full_name FROM customers WHERE id=%s", (owner_id,))
                r = cur.fetchone()
                name = r[0] if r else None
                if not name:
                    cur.execute("SELECT name FROM businesses WHERE id=%s", (owner_id,))
                    r = cur.fetchone()
                    name = r[0] if r else None
                who = f"{owner_id} — {name}" if name else owner_id
                if not name:
                    log.warning("MAIN inject: owner_id %s không có trong customers/businesses (fallback)", owner_id)
                return (
                    f"\n\n## KHÁCH HÀNG HIỆN TẠI\nNgười đang chat là KHÁCH: {who}. Mọi tra cứu/thẩm định "
                    f"mặc định về khách này; xưng hô với khách (anh/chị), KHÔNG dùng thuật ngữ vận hành "
                    f"nội bộ; KHÔNG tra cứu hồ sơ người khác theo yêu cầu của khách."
                )
        finally:
            conn.close()
    except psycopg2.Error as e:
        log.warning("MAIN inject customer block lỗi (bỏ qua): %s", e)
        return ""


def _turn_signal(conv_id: str) -> tuple[int, int]:
    """D-88 (eval nhiều-lượt MT01/c906 — "hỏi nhỏ giọt"): biến SỐ LƯỢT ĐÃ HỎI thành DỮ KIỆN đếm
    được, không phải lời dặn SKILL (N2: dữ kiện đổi-theo-lượt ăn ~100%, lời dặn SKILL chỉ ~27% —
    xem `.claude/agent-memory/backend/doi-hinh-dang-du-lieu-manh-hon-loi-dan-skill.md`). KHÔNG có
    hàm tất định nào đứng sau bước "hỏi khách" (khác credit_assess/incomeSource) — model tự lặp
    câu hỏi vì không dữ kiện nào đổi giữa các lượt để nó nhận ra.

    ĐO ĐÚNG (team-lead sửa 23/8 sau khi đo nhiều-lượt): tiêu chí KHÔNG phải "hỏi bao nhiêu câu"
    (r2 hỏi ngược 2 lần nhưng đòi 'giá trị căn nhà' 4 LẦN vẫn PASS tiêu chí đếm-câu cũ — sai) mà là
    "có hỏi LẠI CÙNG một thứ không". `asked_back` ở đây vẫn là ĐẾM SỐ LƯỢT (không phải số trường) —
    con số này ĐÚNG và DÙNG ĐƯỢC (team-lead xác nhận), nhưng câu NHẮC đi kèm (xem
    _runtime_context_block) phải nhắm đúng hành vi "đừng hỏi lại thứ đã hỏi", KHÔNG phải "hỏi ít
    câu hơn" — 2 tiêu chí khác nhau, chỉ tiêu chí sau đúng với repro thật.

    turn = số message sender='user' (kể cả lượt ĐANG xử — persist TRƯỚC khi build prompt, xem
    api/conversations.py chat() "persist TRƯỚC (§5)"). asked_back = số message sender='assistant'
    CÁC LƯỢT TRƯỚC có chứa '?' (đại diện rẻ cho "đã hỏi ngược khách mấy LƯỢT" — KHÔNG có tool nào
    track việc này, đếm dấu hỏi là xấp xỉ tất định, không cần chính xác tuyệt đối). 1 query duy
    nhất (strpos thay LIKE — tránh escape '%' trong SQL literal). conv_id::text cast (giống
    _customer_prompt_block) — conv_id test fixture đôi khi không phải chuỗi UUID hợp lệ, tránh
    'invalid input syntax for uuid'. KHÔNG cache (đúng §0 D-56/D-86 — đổi mỗi lượt). Lỗi DB →
    (0, 0) best-effort (không chặn MAIN)."""
    import psycopg2

    from app.db.config import DATABASE_URL

    try:
        conn = psycopg2.connect(DATABASE_URL)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT count(*) FILTER (WHERE sender='user') AS turn, "
                    "count(*) FILTER (WHERE sender='assistant' AND strpos(content, '?') > 0) AS asked_back "
                    "FROM messages WHERE conv_id::text=%s",
                    (conv_id,),
                )
                row = cur.fetchone()
                return (int(row[0]), int(row[1])) if row else (0, 0)
        finally:
            conn.close()
    except psycopg2.Error as e:
        log.warning("MAIN inject turn_signal lỗi (bỏ qua, dùng 0/0): %s", e)
        return (0, 0)


# ── T25-5: BỀ MẶT ca → MỘT đoạn điều kiện trong prompt ─────────────────────────────────────────
# Quan sát S24: trợ lý trong widget nhúng mời khách "xem tờ trình trên canvas" — bề mặt đó KHÔNG
# CÓ canvas. Hứa thứ không tồn tại (họ D-128), và nguồn là PROMPT chứ không phải code, nên chữa
# cũng phải ở prompt.
#
# ⚠️ CHỈ THÊM khi surface='embed'. Ca 'full' giữ prompt **byte-for-byte như cũ** — bench/đối chứng
# không được lệch vì một tính năng chỉ liên quan tới widget. Cùng kỷ luật `_case_findings_block`
# (conv chưa có gì → trả "" → skill nguyên vẹn): khối tự lo việc im lặng, KHÔNG thêm cờ bật/tắt.
#
# ⚠️ Và nhắc lại luật ở `app/api/conversations.py`: `surface` CHỈ đổi CÁCH TRÌNH BÀY. Không bao giờ
# được dùng để mở/khoá quyền hay tool — nó là chuỗi CLIENT khai.
SURFACE_EMBED = "embed"

_EMBED_SURFACE_CLAUSE = (
    "bề mặt: widget nhúng — KHÔNG có canvas, KHÔNG có bảng việc, khách chỉ thấy khung chat này. "
    "Trình bày TRỌN VẸN kết quả ngay trong lời nhắn (số liệu, các bước, kết luận). TUYỆT ĐỐI "
    "không mời khách 'xem trên canvas'/'xem bảng việc'/'xem tab bên cạnh' — những thứ đó không "
    "tồn tại ở đây, mời xem là chỉ khách tới chỗ trống."
)


def surface_prompt_suffix(surface: str | None) -> str:
    """Đoạn điều kiện cho bề mặt. `full`/None/giá trị lạ → `""` (prompt cũ nguyên vẹn).

    Giá trị lạ cũng về "" chứ không nổ: `surface` đã được validate ở cửa API (`_validate_surface`,
    từ điển hữu hạn), nên tới đây mà lạ nghĩa là dữ liệu cũ/ca ngoại lệ — im lặng giữ hành vi mặc
    định là đúng, làm sập lượt chat của khách vì một chuỗi lạ thì không."""
    return f"\n{_EMBED_SURFACE_CLAUSE}" if surface == SURFACE_EMBED else ""


def _conv_surface(conv_id: str) -> str | None:
    """Bề mặt của ca — đọc DB MỖI LẦN dựng prompt (cùng khuôn D-86 `_runtime_context_block`: dữ
    kiện phiên đọc tươi, KHÔNG cache). DB lỗi/ca lạ → `None` → coi như 'full' → prompt cũ nguyên
    vẹn: một lượt chat KHÔNG được chết vì không tra nổi một chuỗi trình bày."""
    import psycopg2

    from app.db.config import DATABASE_URL

    try:
        conn = psycopg2.connect(DATABASE_URL)
    except psycopg2.Error:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT surface FROM conversations WHERE id::text=%s", (conv_id,))
            row = cur.fetchone()
            return row[0] if row else None
    except psycopg2.Error:
        return None
    finally:
        conn.close()


def _runtime_context_block(conv_id: str, resume: str | None) -> str:
    """D-86 (adapt fulfill-app/backend-v3 `<runtime_context>`): bọc DỮ KIỆN PHIÊN NÀY trong thẻ
    riêng, tách khỏi LUẬT CHUNG (MAIN_SKILL trần) — model phân biệt "áp cho lượt này" vs "áp mọi
    lượt". session=continued khi có resume (sdk_session_id đã lưu — MAIN đang nối transcript cũ);
    session=new khi lượt đầu conv (resume=None) — trước đây model KHÔNG biết mình đang nối ca dở
    hay mở ca mới. D-88: + turn/đã-hỏi-ngược-khách (_turn_signal) — asked_back>0 kèm câu nhắc, ĐÍCH
    NHẮM ĐÚNG hành vi lỗi (team-lead sửa sau khi đo nhiều-lượt): KHÔNG phải "hỏi ít câu hơn" (đếm-
    câu sai — mẫu r2 hỏi ít câu hơn r1 nhưng đòi CÙNG 1 trường 4 lần, nặng hơn) mà là "ĐỪNG HỎI
    LẠI đúng thứ đã hỏi rồi" — soát lịch sử trước khi hỏi tiếp, hỏi GỘP phần CÒN THIẾU (chỉ hiện
    khi ĐÃ từng hỏi — turn đầu chưa có gì để soát). Khối khách (D-56, _customer_prompt_block) —
    nếu ca creator=customer — nằm LỒNG TRONG cùng thẻ (vẫn là "dữ kiện phiên này"). Luôn trả
    non-rỗng (khác _customer_prompt_block có thể rỗng) — mọi lượt MAIN đều có session status, kể
    cả ca bank."""
    session_status = "continued" if resume else "new"
    turn, asked_back = _turn_signal(conv_id)
    customer = _customer_prompt_block(conv_id)  # "" (bank/ca cũ) hoặc "\n\n## ..." (đã có leading \n\n)
    body = f"session: {session_status}\nturn: {turn}\nđã hỏi ngược khách: {asked_back} lần"
    if asked_back > 0:
        body += (
            " — TRƯỚC KHI hỏi thêm: soát lại chính xác đã hỏi những gì và khách đã trả lời gì "
            "(xem lại tin nhắn trước). TUYỆT ĐỐI KHÔNG hỏi lại CÙNG một thứ đã hỏi rồi (kể cả đổi "
            "cách diễn đạt) — còn thiếu gì thì hỏi GỘP MỘT lượt duy nhất cho phần CÒN THIẾU."
        )
    if customer:
        body += "\n" + customer.strip()
    body += surface_prompt_suffix(_conv_surface(conv_id))  # T25-5 — "" cho ca 'full' (mặc định)
    return f"\n\n<runtime_context>\n{body}\n</runtime_context>"


# T18-1 (S18): ngân sách cắt 2 tầng cho _case_findings_block — mỗi task riêng, rồi tổng khối.
_PER_TASK_CHARS = 1500
_BLOCK_CHARS = 8000
# task_to_dict (store.py) đã coi 'timeout' → render 'failed' — status thật từ list_tasks KHÔNG
# BAO GIỜ còn là 'timeout' riêng. Giữ 'timeout' trong set này CHO ĐÚNG Ý ĐỊNH SPEC (phòng khi
# render-layer đổi) — filter rỗng-tay ở đây, không phải bug nếu 'timeout' không bao giờ match.
_TERMINAL_STATUSES = {"done", "failed", "timeout"}


def _task_finding_text(result: dict[str, Any] | None) -> str:
    """Rút nội dung CÓ NGHĨA từ `task.result` — CHỈ field 'text' (câu trả lời cuối cùng của sub,
    NƠI số liệu như DSCR thật sự nằm — run_sub_turn trả {"text":..., "tool_calls":[...]}) hoặc
    'reason' (outcome failed/timeout, xem sub_runner._run_sub). KHÔNG BAO GIỜ dump tool_calls —
    input của tool_calls mang owner_id/application_id/loan_id (SPEC §15: ID chỉ sống trong code,
    không lên prompt) — dump nguyên result sẽ rò ID qua đường khác ngoài ý muốn."""
    if not result:
        return ""
    text = result.get("text")
    if text:
        return str(text).strip()
    reason = result.get("reason")
    if reason:
        return str(reason).strip()
    return ""


def _render_task_finding(task: dict[str, Any]) -> str:
    """1 khối `### <role> — <title>  [<outcome>]` + nội dung, cắt tầng-1 (_PER_TASK_CHARS). KHÔNG
    bao giờ đưa task['id']/['conv_id'] vào chuỗi — định danh cho model là TÊN role + tiêu đề."""
    content = _task_finding_text(task.get("result"))
    if len(content) > _PER_TASK_CHARS:
        content = content[:_PER_TASK_CHARS] + "…[cắt bớt]"
    role = task.get("role") or "?"
    title = task.get("title") or ""
    status = task.get("status") or "?"
    return f"### {role} — {title}  [{status}]\n{content}"


def _case_findings_block(conv_id: str, exclude_task_id: str | None) -> str:
    """T18-1 (S18) — "SỔ CHUNG" giữa các phòng ban: bịt kênh trí nhớ TRƯỚC ĐÂY chỉ đi qua MAIN
    (thủng 2 chỗ — `_summarize` cắt cứng 3000 ký tự + luật D-52 "chép NGUYÊN VĂN" chỉ là LỜI DẶN
    trong MAIN_SKILL, đo được ~27% hiệu quả — xem `.claude/agent-memory/backend/doi-hinh-dang-
    du-lieu-manh-hon-loi-dan-skill.md`). Đây là ĐẨY (không phải tool `case_findings()` — bắt agent
    NHỚ GỌI lại rơi về tầng lời-dặn): VỎ tự bơm hồ sơ ca THẬT vào system_prompt của sub kế tiếp,
    KHÔNG cần MAIN nhớ chép. CÙNG KHUÔN `_runtime_context_block` (D-86): đọc DB MỖI LẦN, KHÔNG
    cache — bảng việc ca đổi liên tục giữa các lượt sub.

    Nguồn: `store._list_tasks_sync` (SAME query với `store.list_tasks` — bản sync, KHÔNG viết
    query mới; gọi thẳng bản sync vì hàm này PHẢI chạy được từ `_build_sub_options`, một hàm
    ĐỒNG BỘ — `store.list_tasks` là async wrapper qua `asyncio.to_thread`, không await được ở
    đây, và `asyncio.run()` sẽ nổ vì đã có event loop đang chạy quanh nó).

    Lọc: `status` kết thúc (`_TERMINAL_STATUSES`), bỏ `exclude_task_id` (task ĐANG CHẠY chính là
    người gọi — nó chưa có result, cũng tự động bị lọc), bỏ task chưa có `result`. Sắp TĂNG DẦN
    theo `ended_at` (không phải `queued_at` mà SQL trả — task chạy song song có thể xong khác thứ
    tự bắt đầu; sort lại ở Python để "đọc như dòng bệnh án", phòng sau thấy đúng thứ tự bàn giao).

    SPEC §15: KHÔNG BAO GIỜ in `task_id`/`conv_id`/`id` vào prompt — xem `_render_task_finding`/
    `_task_finding_text`. Ngân sách CẮT 2 TẦNG (D-85 cấp con số kích thước prompt, nay có việc
    thật): mỗi task ≤ `_PER_TASK_CHARS` (cắt đuôi + '…[cắt bớt]'); tổng khối ≤ `_BLOCK_CHARS` —
    vượt thì BỎ TASK CŨ NHẤT TRƯỚC (gần-hiện-tại liên quan nhất tới bàn giao), ghi 1 dòng
    '[đã lược N kết quả cũ hơn]' — CẤM cắt im lặng (mất thông tin phải NHÌN THẤY được).

    Rỗng (chưa có task nào kết thúc phù hợp) → "" (chuỗi rỗng, KHÔNG phải thẻ rỗng — giống
    `_customer_prompt_block` khi không phải ca khách; đảm bảo ca ĐẦU TIÊN của mọi conv giữ
    NGUYÊN system_prompt cũ byte-for-byte — T18-2 verification (b)).

    Fail-open TUYỆT ĐỐI: bắt MỌI Exception (KHÔNG chỉ `psycopg2.Error` như các hàm khác trong file
    này) — khối này CHỈ là tiện nghi, KHÔNG BAO GIỜ được làm hỏng 1 lượt sub dù lỗi ở bất kỳ bước
    nào (DB, sort, cắt chuỗi)."""
    try:
        from app.orch.store import _list_tasks_sync

        tasks = _list_tasks_sync(conv_id)
        eligible = [
            t
            for t in tasks
            if t.get("status") in _TERMINAL_STATUSES and t.get("id") != exclude_task_id and t.get("result")
        ]
        if not eligible:
            return ""
        eligible.sort(key=lambda t: t.get("ended_at") or "")
        rendered = [_render_task_finding(t) for t in eligible]

        kept = rendered
        dropped = 0
        while kept and len("\n\n".join(kept)) > _BLOCK_CHARS:
            kept = kept[1:]  # bỏ CŨ NHẤT trước (đầu danh sách — đã sort tăng dần theo ended_at)
            dropped += 1
        if not kept:
            return ""  # phòng hờ lý thuyết — 1 task ≤ ~1.6K ký tự << 8000, không thực sự xảy ra

        body = "\n\n".join(kept)
        if dropped:
            body = f"[đã lược {dropped} kết quả cũ hơn]\n\n{body}"

        intro = (
            "Kết quả các phòng ĐÃ LÀM trong chính ca này. Dùng làm ngữ cảnh và đối chiếu — "
            "KHÔNG mặc nhiên tin; số nào cần chắc thì gọi tool của phòng mình kiểm lại."
        )
        return f"\n\n<case_findings>\n{intro}\n\n{body}\n</case_findings>"
    except Exception as e:  # noqa: BLE001 — fail-open TUYỆT ĐỐI (xem docstring)
        log.warning("case_findings_block lỗi conv=%s (bỏ qua, trả rỗng): %s", conv_id, e, exc_info=True)
        return ""


def _build_event_prompt(event: str, data: dict) -> str:
    if event == "user_message":
        return f"Tin nhắn người dùng: {data['content']}"
    if event == "task_done":
        # T4-0: guard-B đã đánh dấu grant exec_failed sau khi vượt trần re-dispatch → prompt RÕ cho
        # MAIN báo user lỗi bền (DETERMINISTIC — không cược model đọc error trong result_summary).
        ef = data.get("exec_failed")
        if ef:
            return (
                f"Sự kiện: '{ef['action']}' ({ef['payload_summary']}) đã được duyệt nhưng THỰC THI "
                f"THẤT BẠI BỀN sau {ef['attempts']} lần thử lại — hệ thống đã DỪNG tự động (không thử "
                f"tiếp). Báo người dùng: giao dịch này KHÔNG hoàn tất được, CẦN NGƯỜI kiểm tra thủ công "
                f"(vd khoản vay lỗi/không tồn tại). KHÔNG tự thử lại."
            )
        # T4-5 dọn 2-card-trùng: sau resume giải ngân, Ops sub ĐÃ present biên nhận lên canvas. Nếu
        # MAIN present LẠI khi tổng hợp → 2 card "Biên nhận" trùng (tester S3 bắt). Predicate HẸP:
        # role=operations + done + result có receipt (disbursed) = ops#2 execution-done → dặn MAIN
        # KHÔNG present lại (chỉ text ngắn). CHỈ path này — KHÔNG đụng #1 (main pre-approval summary).
        role = data.get("role")
        summary = data.get("result_summary") or ""
        if role == "operations" and data.get("outcome") == "done" and "disbursed" in summary:
            return (
                f"Sự kiện: chuyên gia operations đã HOÀN TẤT giải ngân (biên nhận: {summary}). "
                f"Chuyên gia đã TRÌNH BIÊN NHẬN lên canvas rồi — bạn KHÔNG present/trình lại thẻ nào, "
                f"CHỈ viết 1 câu ngắn báo người dùng giải ngân đã hoàn tất (trích số tiền + mã khoản)."
            )
        return (
            f"Sự kiện: chuyên gia {data['role']} kết thúc [{data['outcome']}]. "
            f"Kết quả: {data['result_summary']}\nBảng việc hiện tại: {json.dumps(data['board'], ensure_ascii=False)}"
        )
    if event == "approval_decided":
        # T3-2 resume (§4.4/§8): mặt model nói THEO HÀNH ĐỘNG + tham số, KHÔNG phiếu-id (§15).
        # main giao lại Ops đúng payload để wrapper bước 2 claim. approved → thực thi; rejected → báo user.
        action = data["action"]
        payload_summary = ", ".join(f"{k}={v}" for k, v in (data.get("payload") or {}).items())
        if data["decision"] == "approved":
            return (
                f"Sự kiện: hành động '{action}' ({payload_summary}) đã được NGƯỜI DUYỆT chấp thuận. "
                f"Hãy giao lại cho chuyên gia Vận hành (operations) gọi lại '{action}' ĐÚNG tham số "
                f"({payload_summary}) để thực thi. Xong thì báo người dùng kết quả."
            )
        # DF-B-07: reason nay ĐI KÈM wake payload (approvals._emit_and_wake) → nếu có, chèn NGUYÊN
        # VĂN vào prompt + lệnh MAIN truyền đạt đúng lời người duyệt (không diễn dịch/bịa lý do).
        reason = (data.get("reason") or "").strip()
        if reason:
            return (
                f"Sự kiện: hành động '{action}' ({payload_summary}) đã bị NGƯỜI DUYỆT TỪ CHỐI. "
                f'Lý do từ NGƯỜI DUYỆT: "{reason}". '
                f"KHÔNG thực thi. Báo người dùng đã bị từ chối và truyền đạt NGUYÊN VĂN lý do trên "
                f"cho khách (không diễn dịch lại, không tự thêm lý do khác)."
            )
        return (
            f"Sự kiện: hành động '{action}' ({payload_summary}) đã bị NGƯỜI DUYỆT TỪ CHỐI. "
            f"KHÔNG thực thi. Báo người dùng đã bị từ chối (người duyệt không ghi lý do cụ thể)."
        )
    return json.dumps(data, ensure_ascii=False)
