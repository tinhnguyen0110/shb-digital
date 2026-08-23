"""[BACKEND] D-85 — đo system_prompt MỌI lượt spawn (adapt fulfill-app/backend-v3: prompt phình
tới 282KB mới phát hiện vì KHÔNG đo). log_prompt_size() log INFO mỗi lần (bytes thật, UTF-8) +
WARNING khi vượt ngưỡng PROMPT_WARN_BYTES — không chặn lượt (S1 chỉ đo, chưa có cơ chế tràn)."""

from __future__ import annotations

import logging

from app.orch.instrument import PROMPT_WARN_BYTES, log_prompt_size


def test_logs_info_with_byte_count_every_call(caplog):
    caplog.set_level(logging.INFO, logger="orch.promptsize")
    skill = "abc" * 100  # 300 byte, ASCII 1-byte/char
    log_prompt_size(actor="sub", role="credit", conv_id="conv-1", skill=skill)
    infos = [r for r in caplog.records if r.name == "orch.promptsize" and r.levelno == logging.INFO]
    assert len(infos) == 1
    msg = infos[0].getMessage()
    assert "actor=sub" in msg and "role=credit" in msg and "conv=conv-1" in msg and "bytes=300" in msg


def test_no_warning_under_threshold(caplog):
    caplog.set_level(logging.INFO, logger="orch.promptsize")
    log_prompt_size(actor="main", role=None, conv_id="conv-2", skill="x" * 1000)
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert not warnings


def test_warning_when_over_threshold(caplog):
    caplog.set_level(logging.INFO, logger="orch.promptsize")
    big = "x" * (PROMPT_WARN_BYTES + 1)
    log_prompt_size(actor="main", role=None, conv_id="conv-3", skill=big)
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING and r.name == "orch.promptsize"]
    assert len(warnings) == 1
    assert "VƯỢT NGƯỠNG" in warnings[0].getMessage()
    assert "actor=main" in warnings[0].getMessage()


def test_utf8_multibyte_counted_correctly_not_char_count(caplog):
    """VN dấu (UTF-8 multi-byte) — bytes PHẢI khác len(str) (char count) nếu có dấu, chứng minh
    dùng .encode('utf-8') đúng như dispatch yêu cầu, không phải len() ký tự."""
    caplog.set_level(logging.INFO, logger="orch.promptsize")
    skill = "ă" * 50  # mỗi 'ă' = 2 byte UTF-8, 1 ký tự Python
    assert len(skill) == 50
    assert len(skill.encode("utf-8")) == 100
    log_prompt_size(actor="sub", role="legal", conv_id="conv-4", skill=skill)
    infos = [r for r in caplog.records if r.name == "orch.promptsize" and r.levelno == logging.INFO]
    assert "bytes=100" in infos[0].getMessage()


def test_never_raises_on_bad_skill_input():
    """Đo không bao giờ vỡ turn — kể cả input không phải str."""
    log_prompt_size(actor="main", role=None, conv_id="conv-5", skill=None)  # type: ignore[arg-type]
