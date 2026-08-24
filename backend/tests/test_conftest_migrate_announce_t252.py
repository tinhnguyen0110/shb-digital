"""[BACKEND] T25-2 — conftest auto-migrate KHÔNG còn im lặng (thi hành D-141).

Vì sao task này tồn tại (ca THẬT, 24/8): `tests/conftest.py` tự chạy `alembic upgrade head` lên
test-db mỗi lần có `TEST_DATABASE_URL`, với `capture_output=True, check=False` — tức một thao tác
**DDL trên DB dùng chung** không để lại dấu vết nào. Backend-2 chạy một bài test thuần-đọc-markdown,
conftest lặng lẽ migrate `shb_test`, rồi khai với lead "tao chưa chạy DDL nào" — **khai sai ngay
tình**, phải dựng thí nghiệm 4 bước mới truy ra thủ phạm là chính conftest.

Kết luận vào D-141: *"cái im lặng mới là thứ làm khai sai, không phải cái tự động."* Nên sửa là
**bỏ im lặng**, KHÔNG phải bỏ tự-động (tự-động đúng và cần — xem docstring `_ensure_test_db`).

Test ở đây gọi thẳng `_announce_migrate` với 3 trạng thái: rev đổi · rev không đổi · migrate hỏng.
Không thể test bằng cách "chạy pytest rồi xem output" trong chính pytest — conftest đã chạy xong
trước khi test được thu thập.
"""

from __future__ import annotations

import warnings

from .conftest import _announce_migrate

REV_OLD = "c7d1e93a54f2"
REV_NEW = "d8e4b17c2f93"


class _Proc:
    """Đủ giống `subprocess.CompletedProcess` cho `_announce_migrate`."""

    def __init__(self, returncode: int = 0, stderr: str = "") -> None:
        self.returncode = returncode
        self.stderr = stderr


def _warnings_from(before, after, proc) -> list[str]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _announce_migrate(before, after, proc)
    return [str(w.message) for w in caught]


def test_announces_when_revision_actually_changes():
    """Đúng ca đã gây khai sai: DDL xảy ra → PHẢI có một dòng nói ra, kèm cả rev cũ lẫn rev mới để
    người đọc đối chiếu được, không phải chỉ 'đã migrate'."""
    msgs = _warnings_from(REV_OLD, REV_NEW, _Proc())
    assert len(msgs) == 1, msgs
    assert REV_OLD in msgs[0] and REV_NEW in msgs[0]
    assert "D-141" in msgs[0], "thiếu con trỏ tới luật — người đọc không tra được vì sao nó kêu"


def test_stays_quiet_when_nothing_changed():
    """Im khi KHÔNG có gì xảy ra — nếu kêu mọi lần chạy thì thành nhiễu, mà nhiễu thì người ta học
    cách bỏ qua, và lúc đó nó im lặng trở lại về mặt thực tế."""
    assert _warnings_from(REV_NEW, REV_NEW, _Proc()) == []


def test_stays_quiet_on_fresh_db_that_is_already_current():
    assert _warnings_from(None, None, _Proc()) == []


def test_announces_first_migration_on_brand_new_db():
    """DB mới tinh (chưa có bảng `alembic_version`) → `None` → rev thật: vẫn là một thay đổi, vẫn
    phải nói."""
    msgs = _warnings_from(None, REV_NEW, _Proc())
    assert len(msgs) == 1 and REV_NEW in msgs[0]


def test_shouts_when_migrate_fails_even_though_revision_did_not_change():
    """**Lỗ im lặng THỨ HAI, nặng hơn cái đầu:** `check=False` khiến migrate HỎNG trông y hệt
    migrate không-cần-làm-gì (cả hai đều để rev nguyên). Test sau đó chạy trên lược đồ CŨ và đỏ vì
    'lý do chẳng liên quan' — thứ tốn hàng giờ để truy. Hỏng thì phải KÊU, kèm stderr."""
    msgs = _warnings_from(REV_OLD, REV_OLD, _Proc(returncode=1, stderr="FATAL: relation does not exist"))
    assert len(msgs) == 1
    assert "THẤT BẠI" in msgs[0]
    assert "relation does not exist" in msgs[0], "nuốt stderr = vẫn im lặng ở chỗ quan trọng nhất"
    assert "lược đồ CŨ" in msgs[0], "phải nói rõ HỆ QUẢ, không chỉ báo 'lỗi'"


def test_failure_takes_priority_over_revision_change():
    """Hỏng NHƯNG rev vẫn đổi (migrate nhiều bước, chết giữa chừng) → báo HỎNG, không báo thành
    công. Trạng thái nửa vời là thứ nguy nhất, không được nhìn như thành công."""
    msgs = _warnings_from(REV_OLD, REV_NEW, _Proc(returncode=1, stderr="boom"))
    assert len(msgs) == 1 and "THẤT BẠI" in msgs[0]
