"""redact.py (T26-4b) — ẨN chuỗi nội bộ máy chủ KHI HIỂN THỊ tin nhắn lịch sử.

Bối cảnh: T25-8 đã bịt nguồn — từ nay message lỗi chỉ mang câu trung tính. Nhưng **tin nhắn CŨ
sinh trước cú vá vẫn nằm trong DB** và vẫn được trả ra mỗi lần khách mở lại ca. Đo trên `shb`
(25/8): 1282 message, **5 dòng chứa `/home/...`** (đều `sender='system'`), 5 dòng chứa `.env`,
16 dòng có chuỗi dạng TÊN_BIẾN_MÔI_TRƯỜNG.

**Hướng đã chốt (plan §T26-4): ẨN KHI HIỂN THỊ, KHÔNG viết lại data.** Vì sao không UPDATE thẳng
vào `messages`:
· lịch sử hội thoại là **dấu vết**, sửa dấu vết là việc phải cân nhắc rất nặng ở hệ ngân hàng —
  cùng tinh thần "sổ bóng ghi quan sát, không sửa sổ gốc";
· lọc ở đường ĐỌC bảo vệ được cả những dòng **chưa ai lường tới** (kể cả dòng sinh sau, nếu có
  đường rò mới) — vá data chỉ bịt đúng 5 dòng đã biết hôm nay;
· đảo được: gỡ 1 lời gọi là quay lại nguyên trạng, không mất gì.

Bộ pattern tái dùng đúng ý T25-8: **quét theo HÌNH DẠNG, không theo chuỗi cụ thể** — chặn đúng
`LOCAL_KEY` thì mai `SMTP_PASSWORD` vẫn lọt.

⚠️ PHẠM VI HẸP CÓ CHỦ ĐÍCH: chỉ ẩn thứ **chắc chắn là nội bộ máy chủ** (đường dẫn tuyệt đối, tên
file env, tên biến môi trường, traceback). KHÔNG đụng nội dung nghiệp vụ — số tiền, tên khách, mã
hồ sơ là thứ khách **cần đọc**; ẩn nhầm chúng thì đây thành cú vá nuốt nội dung, tệ hơn cái nó sửa.
"""

from __future__ import annotations

import re
from typing import Any

# (pattern, nhãn thay thế) — nhãn nói RÕ có gì đó bị ẩn, không xoá trắng: người đọc thấy "[đã ẩn…]"
# thì biết có thông tin kỹ thuật ở đây, khác hẳn việc câu văn cụt lủn không rõ vì sao.
_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    # đường dẫn tuyệt đối trên máy chủ (kèm phần đuôi file nếu có)
    (re.compile(r"(?<![\w.])/(?:home|root|etc|usr|var|opt|tmp)/[^\s'\"),;]*"), "[đã ẩn đường dẫn máy chủ]"),
    # tên file cấu hình
    (re.compile(r"(?<![\w/])\.env(?:\.[\w-]+)?\b"), "[đã ẩn tệp cấu hình]"),
    # traceback Python
    (re.compile(r"Traceback \(most recent call last\):[\s\S]*"), "[đã ẩn chi tiết kỹ thuật]"),
)


# ── TÊN BIẾN MÔI TRƯỜNG — xử RIÊNG, KHÔNG dùng regex tổng ─────────────────────────────────────
# [FAIL tester T26-5, live trên `shb`]: bản đầu ẩn MỌI chuỗi HOA_NỐI_GẠCH, và **13/18 lượt khớp
# thật ra là NHÃN QUYẾT ĐỊNH NGHIỆP VỤ** — `AUTO_APPROVE_ELIGIBLE ×4`, `NEEDS_INFO ×6`,
# `REJECT_RECOMMENDED`, `HUMAN_REVIEW_REQUIRED`, `HUMAN_APPROVAL_REQUIRED`. Khách đang đọc
# "[đã ẩn tên cấu hình]" **thay cho kết luận thẩm định của chính hồ sơ mình**. Đúng cái cú vá này
# sinh ra để tránh, và test cũ của tao KHÔNG bắt được vì tao chọn mẫu bằng TRÍ TƯỞNG TƯỢNG
# (`APP08`/`L007`) chứ không lấy từ DATA THẬT.
#
# Ba hướng đã cân, chọn hướng 3:
#  ① siết "≥3 đoạn" — KHÔNG đủ: `AUTO_APPROVE_ELIGIBLE` đã 3 đoạn.
#  ② whitelist 5 nhãn — brittle: nhãn thứ 6 đời sau lại bị nuốt IM LẶNG, đúng lớp lỗi này tái sinh.
#  ③ **nhận diện theo HÌNH DẠNG CỦA BÍ MẬT, không theo danh sách thứ an toàn** ← chọn.
#     Mặc định là GIỮ; chỉ ẩn khi token tự mang dấu hiệu bí mật (đuôi `_KEY/_SECRET/_PASSWORD/
#     _TOKEN/_DSN/_URL/…`) HOẶC đứng ngay sau một từ báo hiệu cấu hình ("thiếu biến X", "env X").
#     Nhãn nghiệp vụ sống sót **theo mặc định**, kể cả nhãn chưa ai nghĩ ra — đảo đúng hướng fail
#     của bản cũ (bản cũ mặc định ẩn, phải nhớ chừa; bản này mặc định giữ, phải chứng minh mới ẩn).
_SECRET_SUFFIX = re.compile(r"_(?:KEY|SECRET|PASSWORD|PASSWD|PWD|TOKEN|DSN|URL|URI|CREDENTIAL|CREDENTIALS)$")
_ENV_CUE = re.compile(r"(?:bi[ếe]n|env|ENV|environment|variable|c[ấa]u h[ìi]nh)\s+['\"]?$", re.IGNORECASE)
_UPPER_SNAKE = re.compile(r"\b[A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]+)+\b")
_ENV_LABEL = "[đã ẩn tên cấu hình]"


def _looks_like_secret(token: str, before: str) -> bool:
    """Token HOA_NỐI_GẠCH này là TÊN CẤU HÌNH hay NHÃN NGHIỆP VỤ?

    `True` chỉ khi có bằng chứng: đuôi mang nghĩa bí mật, hoặc ngay trước nó là từ báo hiệu cấu
    hình. Xét theo TỪNG TOKEN (không theo cả câu) nên câu TRỘN — lỗi kỹ thuật có nhắc nhãn nghiệp
    vụ — được xử đúng từng phần: ẩn cái đáng ẩn, giữ cái đáng giữ."""
    return bool(_SECRET_SUFFIX.search(token) or _ENV_CUE.search(before))


def _redact_env_names(text: str) -> str:
    def _sub(m: re.Match[str]) -> str:
        return _ENV_LABEL if _looks_like_secret(m.group(0), text[: m.start()]) else m.group(0)

    return _UPPER_SNAKE.sub(_sub, text)


def redact_text(text: str | None) -> str | None:
    """Thay chuỗi nội bộ bằng nhãn. `None`/rỗng → trả nguyên (không tự chế chuỗi)."""
    if not text:
        return text
    out = text
    for pattern, label in _RULES:
        out = pattern.sub(label, out)
    return _redact_env_names(out)


def redact_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Bản SAO đã ẩn của danh sách message — KHÔNG mutate input, KHÔNG chạm DB.

    Trả dict mới để caller không vô tình làm bẩn đối tượng dùng lại ở chỗ khác (và để rõ ràng rằng
    đây là phép biến đổi ở tầng HIỂN THỊ, không phải sửa dữ liệu)."""
    return [{**m, "content": redact_text(m.get("content"))} if "content" in m else m for m in messages]
