"""[BACKEND] T26-4b — ẩn chuỗi nội bộ máy chủ trong tin nhắn LỊCH SỬ khi hiển thị.

T25-8 đã bịt NGUỒN (message lỗi mới chỉ mang câu trung tính), nhưng tin nhắn CŨ sinh trước cú vá
vẫn nằm trong DB và vẫn được trả ra mỗi lần khách mở lại ca. Đo trên `shb` (25/8): 1282 message —
**5 dòng chứa `/home/…`** (đều `sender='system'`), 5 dòng `.env`, 16 dòng có chuỗi dạng TÊN_BIẾN.

Hướng đã chốt: **ẩn KHI HIỂN THỊ, không viết lại data** (xem docstring `app/api/redact.py`).
"""

from __future__ import annotations

import pytest

from app.api.redact import redact_messages, redact_text

LEAKY = (
    "Hệ thống gặp lỗi khi xử lý: provider 'local' thiếu biến LOCAL_KEY trong "
    "/home/watercry/Disk_C/Data/PSA/v3/shb-digital/.env — điền key rồi gọi lại."
)


def test_hides_every_kind_of_server_internal():
    out = redact_text(LEAKY)
    assert "/home/" not in out and ".env" not in out and "LOCAL_KEY" not in out
    assert "[đã ẩn" in out, "xoá trắng thì người đọc không biết có gì đó bị ẩn"


@pytest.mark.parametrize(
    "raw",
    [
        "đường dẫn /var/lib/postgresql/data bị lộ",
        "JWT_SECRET và SMTP_PASSWORD nằm trong .env.production",
        'Traceback (most recent call last):\n  File "x.py", line 3, in <module>\n    boom()',
    ],
)
def test_pattern_based_not_string_based(raw):
    """Quét theo HÌNH DẠNG, không theo chuỗi cụ thể — chặn đúng `LOCAL_KEY` thì mai
    `SMTP_PASSWORD` vẫn lọt. Đây là lý do tái dùng ý scanner T25-8 thay vì liệt kê danh sách đen."""
    out = redact_text(raw)
    for bad in ("/var/", "JWT_SECRET", "SMTP_PASSWORD", ".env.production", "Traceback"):
        assert bad not in out


@pytest.mark.parametrize(
    "keep",
    [
        "Hạn mức của anh/chị là 500 triệu đồng.",
        "Hồ sơ APP08 đã được duyệt, biên nhận RC-2026-100004.",
        "Khoản vay L007 còn dư nợ 1.200.000.000 VND.",
        "Anh Nguyễn Văn A cần bổ sung giấy tờ.",
        "",
        None,
    ],
)
def test_business_content_is_never_touched(keep):
    """**Chiều ngược của phanh — quan trọng ngang chiều ẩn.** Số tiền, mã hồ sơ, mã biên nhận, tên
    khách là thứ khách CẦN đọc. Ẩn nhầm chúng thì đây thành cú vá nuốt nội dung, tệ hơn cái nó sửa.
    (`APP08`/`RC-2026-100004`/`L007` cố tình có mặt: chúng viết HOA và có số, dễ bị một regex tham
    lam bắt nhầm thành 'tên biến môi trường'.)"""
    assert redact_text(keep) == keep


def test_redact_messages_does_not_mutate_input():
    """Trả bản SAO: đây là phép biến đổi ở tầng HIỂN THỊ, không được làm bẩn đối tượng gốc mà chỗ
    khác có thể đang dùng."""
    src = [{"sender": "system", "content": LEAKY}, {"sender": "user", "content": "xin chào"}]
    out = redact_messages(src)
    assert src[0]["content"] == LEAKY, "đã mutate input"
    assert "/home/" not in out[0]["content"]
    assert out[1]["content"] == "xin chào"


def test_message_without_content_key_survives():
    """Message thiếu khoá `content` (shape lạ/đời cũ) → giữ nguyên, không nổ và không tự chế field."""
    assert redact_messages([{"sender": "system"}]) == [{"sender": "system"}]


# ── (2) [FAIL tester T26-5] — NHÃN QUYẾT ĐỊNH NGHIỆP VỤ KHÔNG ĐƯỢC BỊ ẨN ──────────────────────
# Bản đầu ẩn MỌI chuỗi HOA_NỐI_GẠCH → **13/18 lượt khớp live trên `shb` là nhãn nghiệp vụ**, khách
# đọc "[đã ẩn tên cấu hình]" THAY CHO kết luận thẩm định hồ sơ mình. Test cũ của tao không bắt
# được vì mẫu do tao TƯỞNG TƯỢNG (`APP08`/`L007`), không lấy từ data thật. Các mẫu dưới đây lấy
# NGUYÊN VĂN từ `messages` trên `shb`.

# 5 nhãn THẬT tester phân loại được — nguồn: SELECT DISTINCT regexp_matches(content, ...) trên shb
REAL_BUSINESS_LABELS = [
    "AUTO_APPROVE_ELIGIBLE",
    "NEEDS_INFO",
    "REJECT_RECOMMENDED",
    "HUMAN_REVIEW_REQUIRED",
    "HUMAN_APPROVAL_REQUIRED",
]

# Câu THẬT lấy từ DB (rút gọn) — khách đọc đúng những dòng này.
REAL_MESSAGE = (
    "Đã có kết quả thẩm định tín dụng ban đầu từ phòng Credit cho khách **C905**: "
    "**Verdict: NEEDS_INFO** — cần bổ sung thông tin trước khi đi tiếp"
)


@pytest.mark.parametrize("label", REAL_BUSINESS_LABELS)
def test_real_business_labels_are_never_hidden(label):
    """Nhãn quyết định là **kết luận thẩm định của chính hồ sơ khách** — ẩn nó đi thì cú vá rò
    biến thành cú vá nuốt nội dung, tệ hơn hẳn cái nó sửa."""
    text = f"Kết quả thẩm định hồ sơ APP08: {label} — vui lòng xem chi tiết."
    assert redact_text(text) == text, f"nhãn nghiệp vụ {label} bị ẩn"


def test_real_message_from_db_survives_untouched():
    assert redact_text(REAL_MESSAGE) == REAL_MESSAGE


@pytest.mark.parametrize("secret", ["LOCAL_KEY", "SMTP_PASSWORD", "JWT_SECRET", "DATABASE_URL", "API_TOKEN"])
def test_real_secrets_still_hidden(secret):
    """Đối chứng DƯƠNG — nới cho nhãn nghiệp vụ KHÔNG được nới luôn cho bí mật. Nhận diện theo
    HÌNH DẠNG của bí mật (đuôi `_KEY/_SECRET/_PASSWORD/_TOKEN/_URL`), nên bí mật CHƯA AI NGHĨ RA
    vẫn bị bắt — ngược với whitelist, vốn để lọt cái thứ 6."""
    text = f"provider 'local' thiếu biến {secret} — điền rồi gọi lại"
    out = redact_text(text)
    assert secret not in out and "[đã ẩn tên cấu hình]" in out


def test_env_cue_catches_oddly_named_variable():
    """Biến KHÔNG có đuôi bí mật vẫn bị ẩn nếu đứng ngay sau từ báo hiệu cấu hình — hai đường nhận
    diện độc lập, không phụ thuộc một mình cái đuôi."""
    out = redact_text("thiếu biến SHB_RUNTIME_MODE trong cấu hình")
    assert "SHB_RUNTIME_MODE" not in out


def test_mixed_sentence_is_handled_per_token():
    """**Ca khó nhất mà lead yêu cầu:** một câu vừa có lỗi KỸ THUẬT vừa nhắc nhãn NGHIỆP VỤ. Vì
    xét theo TỪNG TOKEN (không gate theo cả câu), nó phải ẩn đúng cái đáng ẩn và giữ đúng cái đáng
    giữ — gate theo câu sẽ nuốt luôn nhãn nghiệp vụ."""
    text = "Lỗi: thiếu biến LOCAL_KEY khi đang xử hồ sơ có kết quả AUTO_APPROVE_ELIGIBLE."
    out = redact_text(text)
    assert "LOCAL_KEY" not in out, "bí mật vẫn lọt"
    assert "AUTO_APPROVE_ELIGIBLE" in out, "nhãn nghiệp vụ bị nuốt trong câu trộn"


def test_default_is_keep_not_hide():
    """Hướng fail đã ĐẢO so với bản đầu: mặc định GIỮ, chỉ ẩn khi CHỨNG MINH được là cấu hình.
    Nhờ vậy nhãn nghiệp vụ thứ 6 đời sau sống sót tự động — whitelist thì không."""
    assert redact_text("Trạng thái mới: PENDING_SECOND_REVIEW") == "Trạng thái mới: PENDING_SECOND_REVIEW"
