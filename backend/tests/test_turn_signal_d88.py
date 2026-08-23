"""[BACKEND] D-88 — "hỏi nhỏ giọt" (eval nhiều-lượt MT01, khách c906): biến SỐ LƯỢT ĐÃ HỎI thành
DỮ KIỆN đếm được trong `<runtime_context>` (turn + "đã hỏi ngược khách: N lần"), không phải lời
dặn SKILL — cùng loại đòn bẩy N2 đã cho ~100% ở incomeSource/credit_assess. Không có tool nào
track việc này (khác 5 chiều PASS khác đều có hàm tất định đứng sau) nên phải đếm trực tiếp từ
`messages` mỗi lượt (không cache — owner_id/lịch sử đổi trong phiên, đúng nguyên tắc §0)."""

from __future__ import annotations

import psycopg2
import pytest

from app.db.config import DATABASE_URL
from app.orch.main_prompts import _runtime_context_block, _turn_signal

from .conftest import requires_db


def _mk_conv(user_id: str, title: str = "t") -> str:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO conversations (user_id, title, status, created_at) "
                "VALUES (%s,%s,'idle',now()) RETURNING id::text",
                (user_id, title),
            )
            return cur.fetchone()[0]
    finally:
        conn.close()


def _rm_conv(cid: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM messages WHERE conv_id=%s", (cid,))
        cur.execute("DELETE FROM conversations WHERE id::text=%s", (cid,))
    conn.close()


def _msg(conv_id: str, sender: str, content: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO messages (conv_id, ts, sender, content) VALUES (%s, now(), %s, %s)",
            (conv_id, sender, content),
        )
    conn.close()


@pytest.fixture
def conv():
    cid = _mk_conv("admin")
    yield cid
    _rm_conv(cid)


@requires_db
def test_turn_1_no_prior_assistant_reply(conv):
    """Lượt 1: đúng 1 message user (đã persist TRƯỚC khi build prompt), chưa có assistant nào
    → turn=1, đã hỏi ngược=0, KHÔNG có câu nhắc GỘP (chưa có gì để nhắc)."""
    _msg(conv, "user", "Tôi muốn vay mua nhà.")
    turn, asked = _turn_signal(conv)
    assert turn == 1
    assert asked == 0
    block = _runtime_context_block(conv, resume=None)
    assert "turn: 1" in block
    assert "đã hỏi ngược khách: 0 lần" in block
    assert "hỏi GỘP" not in block  # asked_back=0 → không nhắc


@requires_db
def test_turn_3_matches_mt01_repro_two_asked_back(conv):
    """Tái hiện đúng repro MT01 (dispatch): 3 lượt user, agent hỏi ngược (có '?') sau lượt 1 và 2
    → khi build prompt cho lượt 3 (message user thứ 3 ĐÃ persist), turn=3, đã hỏi ngược=2."""
    _msg(conv, "user", "Tôi muốn vay mua nhà.")
    _msg(conv, "assistant", "Anh/chị cho em biết số tiền vay, giá trị căn nhà và đã có hồ sơ chưa?")
    _msg(conv, "user", "Khoảng 800 triệu.")
    _msg(conv, "assistant", "Dạ cho em biết thêm giá trị căn nhà được không ạ?")
    _msg(conv, "user", "Tôi làm freelancer, thu nhập 32 triệu.")
    turn, asked = _turn_signal(conv)
    assert turn == 3
    assert asked == 2
    block = _runtime_context_block(conv, resume="fake-resume")
    assert "turn: 3" in block
    assert "đã hỏi ngược khách: 2 lần" in block
    assert "hỏi GỘP" in block  # asked_back>0 → PHẢI có câu nhắc gộp


@requires_db
def test_nudge_targets_dont_reask_same_field_not_ask_fewer_questions(conv):
    """team-lead sửa 23/8 (đo nhiều-lượt nhánh A): tiêu chí SAI là "hỏi ít câu hơn" (mẫu r2 hỏi
    ngược ít lần hơn r1 nhưng đòi CÙNG 1 trường 4 LẦN — nặng hơn — vẫn lọt tiêu chí đếm-câu cũ).
    Tiêu chí ĐÚNG: đừng hỏi LẠI đúng thứ đã hỏi. Câu nhắc PHẢI nhắm đúng hành vi này — khoá lại
    bằng test để không hồi quy về khung "hỏi ít" sai."""
    _msg(conv, "user", "Tôi muốn vay mua nhà.")
    _msg(conv, "assistant", "Anh/chị cho biết giá trị căn nhà được không ạ?")
    _msg(conv, "user", "Khoảng 3 tỷ.")
    block = _runtime_context_block(conv, resume="fake-resume")
    assert "hỏi lại" in block.lower()  # nhắm đúng hành vi "đừng hỏi LẠI"
    assert "soát lại" in block.lower()  # dặn soát lịch sử trước khi hỏi tiếp
    # KHÔNG được còn khung "hỏi ít câu/hỏi bao nhiêu" — đã bị team-lead bác bỏ là tiêu chí sai
    assert "hỏi ít" not in block.lower()


@requires_db
def test_assistant_message_without_question_mark_not_counted(conv):
    """Assistant trả lời/tổng hợp (không có '?') KHÔNG tính là 'đã hỏi ngược' — chỉ đếm câu hỏi
    thật (có dấu ?), tránh đếm nhầm mọi lượt assistant thành 'đang hỏi'."""
    _msg(conv, "user", "Hồ sơ tôi tới đâu rồi?")
    _msg(conv, "assistant", "Hồ sơ của anh/chị đang chờ Legal duyệt.")  # không có '?'
    _msg(conv, "user", "Cảm ơn.")
    turn, asked = _turn_signal(conv)
    assert turn == 2
    assert asked == 0


@requires_db
def test_current_turn_user_message_counted_prior_assistant_replies_only(conv):
    """turn ĐẾM CẢ lượt hiện tại (user message persist TRƯỚC khi build prompt — api/conversations.py
    'persist TRƯỚC (§5)'); asked_back CHỈ đếm assistant CÁC LƯỢT TRƯỚC (lượt hiện tại chưa có
    reply — assistant message add SAU khi run_main_turn trả về, xem main_session.py _turn_runner)."""
    _msg(conv, "user", "Câu hỏi 1?")
    turn, asked = _turn_signal(conv)
    assert turn == 1 and asked == 0  # chưa có assistant nào — dù user tự hỏi (chỉ đếm sender=assistant)


@requires_db
def test_empty_conv_returns_zero_zero(conv):
    """Conv rỗng (chưa có message nào, kể cả trước khi user gửi lượt đầu) → (0, 0), không lỗi."""
    turn, asked = _turn_signal(conv)
    assert (turn, asked) == (0, 0)


def test_turn_signal_never_raises_on_bad_conv_id():
    """conv_id không tồn tại/không phải UUID hợp lệ → best-effort (0,0), KHÔNG raise (fail-open,
    giống _customer_prompt_block — MAIN không được vỡ vì lỗi đo tín hiệu phụ)."""
    turn, asked = _turn_signal("khong-ton-tai-va-khong-phai-uuid")
    assert (turn, asked) == (0, 0)
