"""[BACKEND] T25-8 — message lỗi lượt KHÔNG được rò nội bộ máy chủ ra client.

FINDING (tester, trong lúc nghiệm thu đồ nghề T25-1): ca `local/qwen3:8b` làm `providers.py`
raise một chuỗi **viết cho NGƯỜI VẬN HÀNH**, và `_turn_runner` bọc NGUYÊN XI chuỗi đó vào message
`sender='system'` trả qua API cho **khách** đọc — rò đường dẫn tuyệt đối trên máy chủ, tên biến
môi trường, và cả hướng dẫn vận hành ("server reload .env mỗi lần spawn").

File này KHÔNG cần DB: `_turn_runner` được chạy thật với `store`/`emit` bị chặn bằng monkeypatch,
nên nó đo đúng đường dây thật mà không ghi gì.

**Quét theo PATTERN, không quét theo chuỗi cụ thể** — bắt được cả những rò chưa từng thấy, thay vì
chỉ bắt lại đúng ca tester đã tìm ra (nếu chỉ chặn đúng câu `LOCAL_KEY` thì provider kế tiếp rò
kiểu khác vẫn lọt).
"""

from __future__ import annotations

import re

import pytest

from app.orch import main_session

# Chuỗi THẬT `providers.py` ném ra (rút gọn path cho khỏi lộ máy ai) — ca tester đã đo.
LEAKY_DETAIL = (
    "provider 'local' thiếu biến LOCAL_KEY trong /home/watercry/Disk_C/Data/PSA/v3/shb-digital/.env "
    "— điền key rồi gọi lại (server reload .env mỗi lần spawn)"
)

# Dấu hiệu NỘI BỘ tuyệt đối không được xuất hiện ở bề mặt khách.
FORBIDDEN = [
    (r"(?<![\w.])/(?:home|root|etc|usr|var|opt|tmp)/", "đường dẫn tuyệt đối trên máy chủ"),
    (r"\.env\b", "tên/nội dung file .env"),
    (r"\b[A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]+)+\b", "tên biến môi trường (VD LOCAL_KEY, JWT_SECRET)"),
    (r"Traceback|File \"|line \d+, in ", "traceback Python"),
    (r"psycopg2|sqlite3|claude_agent_sdk|anthropic", "tên thư viện/hạ tầng nội bộ"),
    (r"base_url|api_key|ANTHROPIC_", "cấu hình provider"),
]


def assert_no_internal_leak(text: str, label: str) -> None:
    for pattern, what in FORBIDDEN:
        m = re.search(pattern, text or "")
        assert not m, f"{label} rò {what}: {m.group(0)!r} — trong {text!r}"


# ── (1) chuỗi rò của chính ca tester phải bị chặn ──────────────────────────────────────────────


def test_scanner_actually_catches_the_real_leak():
    """Kiểm PHÉP ĐO trước khi tin nó (bài học §6b): bộ pattern phải bắt được chuỗi rò THẬT. Nếu
    test này pass mà không có assert ngược thì bộ quét có thể rỗng nghĩa mà không ai biết."""
    with pytest.raises(AssertionError):
        assert_no_internal_leak(LEAKY_DETAIL, "chuỗi rò thật")


def test_safe_turn_error_returns_neutral_sentence():
    out = main_session._safe_turn_error(LEAKY_DETAIL, conv_id="c1", where="test")
    assert out == main_session._TURN_ERROR_USER_MESSAGE
    assert_no_internal_leak(out, "message người dùng")


@pytest.mark.parametrize("detail", [None, "", "lỗi ngắn", LEAKY_DETAIL, "x" * 5000])
def test_safe_turn_error_is_constant_regardless_of_input(detail):
    """Câu trả khách KHÔNG phụ thuộc nội dung lỗi — không có đường nào để chuỗi tầng dưới rỉ ra,
    kể cả khi nó rỗng, dài bất thường, hay chứa thứ chưa ai lường."""
    out = main_session._safe_turn_error(detail, conv_id="c1", where="test")
    assert out == main_session._TURN_ERROR_USER_MESSAGE


def test_technical_detail_still_reaches_server_log(caplog):
    """Che khách KHÔNG được đồng nghĩa với mất dấu vết: chuỗi kỹ thuật vẫn phải vào log server,
    nếu không thì lần sau không ai chẩn được lỗi provider."""
    with caplog.at_level("ERROR", logger="orch.session"):
        main_session._safe_turn_error(LEAKY_DETAIL, conv_id="conv-x", where="exception")
    joined = " ".join(r.getMessage() for r in caplog.records)
    assert "LOCAL_KEY" in joined and "conv-x" in joined, "chi tiết kỹ thuật KHÔNG vào log server"


# ── (2) đường dây THẬT — chạy `_turn_runner`, không chỉ test helper ────────────────────────────


class _Captured:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []
        self.done: list[str] = []


@pytest.fixture
def wired(monkeypatch) -> _Captured:
    """Chặn store/emit để chạy `_turn_runner` thật mà không đụng DB/SSE."""
    cap = _Captured()

    async def fake_add_message(conv_id, sender, text, meta=None):
        cap.messages.append((sender, text))

    async def fake_set_status(conv_id, status):
        return None

    async def fake_guard(conv_id, event, data):
        return False

    monkeypatch.setattr(main_session.store, "add_message", fake_add_message)
    monkeypatch.setattr(main_session.store, "set_conv_status", fake_set_status)
    monkeypatch.setattr(main_session, "_resume_dispatch_guard", fake_guard)
    monkeypatch.setattr("app.sse.emit.emit_chat_delta", lambda *a, **k: None)
    monkeypatch.setattr("app.sse.emit.emit_conversation_status", lambda *a, **k: None)
    monkeypatch.setattr("app.sse.emit.emit_chat_done", lambda c, t, text: cap.done.append(text))
    return cap


@pytest.mark.asyncio
async def test_exception_branch_never_leaks_to_client(wired, monkeypatch):
    """Nhánh `except` — đúng đường ca `local/qwen3:8b` đi (provider raise TRƯỚC khi chạm mạng)."""

    async def boom(conv_id, prompt, on_text=None):
        raise KeyError(LEAKY_DETAIL)

    monkeypatch.setattr(main_session, "run_main_turn", boom)
    await main_session._turn_runner("c1", "user_message", {"content": "hi"})

    assert wired.messages, "lượt hỏng mà KHÔNG có message system — khách không thấy gì cả"
    for sender, text in wired.messages:
        assert sender == "system"
        assert_no_internal_leak(text, "message system (nhánh except)")
    for text in wired.done:
        assert_no_internal_leak(text, "chat.done (nhánh except)")


@pytest.mark.asyncio
async def test_is_error_branch_never_leaks_to_client(wired, monkeypatch):
    """Nhánh `is_error` — anh em sinh đôi của nhánh trên. Tester đo được nhánh `except`; nhánh này
    CHƯA ai đo nhưng cùng một lỗi thiết kế (bọc chuỗi tầng dưới), nên vá và khoá cả hai — không đợi
    nó nổ lần nữa mới sửa."""

    async def errored(conv_id, prompt, on_text=None):
        return {"text": LEAKY_DETAIL, "session_id": None, "is_error": True, "metrics": {}}

    monkeypatch.setattr(main_session, "run_main_turn", errored)
    await main_session._turn_runner("c1", "user_message", {"content": "hi"})

    assert wired.messages
    for sender, text in wired.messages:
        assert sender == "system"
        assert_no_internal_leak(text, "message system (nhánh is_error)")
    for text in wired.done:
        assert_no_internal_leak(text, "chat.done (nhánh is_error)")


@pytest.mark.asyncio
async def test_successful_turn_text_is_untouched(wired, monkeypatch):
    """Chiều ngược của phanh: chỉ lượt HỎNG mới bị thay chữ. Lượt THÀNH CÔNG phải giữ nguyên câu
    trả lời của trợ lý — nếu không, cú vá rò lại thành cú vá nuốt nội dung."""
    answer = "Hạn mức của anh/chị là 500 triệu đồng."

    async def ok(conv_id, prompt, on_text=None):
        return {"text": answer, "session_id": "s1", "is_error": False, "metrics": {}}

    monkeypatch.setattr(main_session, "run_main_turn", ok)
    await main_session._turn_runner("c1", "user_message", {"content": "hi"})

    assert ("assistant", answer) in wired.messages
    assert answer in wired.done
