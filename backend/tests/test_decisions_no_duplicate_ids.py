"""[BACKEND] Chặn tái phát trùng số hiệu quyết định trong DECISIONS.md (team-lead yêu cầu 23/8).

Bối cảnh: rà soát 23/8 phát hiện DECISIONS.md có nhiều entry dùng CHUNG một số hiệu `D-NN` cho
2 quyết định KHÁC NHAU (vd D-70 "T-cite" trùng với D-70 "S16 spark shape" cũ) — sổ này là chỗ
USER đọc lại và LẬT quyết định (human-wins, CLAUDE.md §1); nói "lật D-70" mà D-70 trỏ vào 2 thứ
là hỏng đúng cái quyền đó. Gốc: nhiều agent tự đọc file rồi tự chọn "số kế tiếp" — đua số.

Luật mới (ghi ở đầu DECISIONS.md): số hiệu D-NN là DUY NHẤT, cấp bởi NGƯỜI COMMIT (architect),
không phải người viết nội dung. Quyết định liên quan/độc lập dùng hậu tố chữ (`D-28b`, `D-68c`)
— vẫn là id RIÊNG, không phải trùng. Ghi chú/đóng-lại của CHÍNH decision cũ → viết vào entry gốc,
KHÔNG mở bullet mới cùng số (test này sẽ fail nếu ai làm vậy — D-33/D-36 từng mắc lỗi này, đã
sửa thành D-33b/D-36b).

Test đơn giản: mọi header `- **D-NN[chữ]` phải là CHUỖI ID DUY NHẤT toàn file (so khớp CẢ số lẫn
hậu tố chữ — "D-28" và "D-28b" là 2 id khác nhau, KHÔNG bị coi là trùng)."""

from __future__ import annotations

import re
from pathlib import Path

DECISIONS_PATH = Path(__file__).resolve().parents[2] / "DECISIONS.md"

# Header thật: "- **D-71 · ..." hoặc "- **D-28b THI HÀNH · ..." — id ngay sau "D-", chữ số rồi
# tối đa 1 chữ cái thường (b/c...), kết thúc bằng khoảng trắng (trước "·"/tên) hoặc chính "·".
_ID_RE = re.compile(r"^- \*\*(D-\d+[a-z]?)(?:[ ·])")


def _extract_ids(text: str) -> list[str]:
    ids = []
    for line in text.splitlines():
        m = _ID_RE.match(line)
        if m:
            ids.append(m.group(1))
    return ids


def test_decisions_file_exists():
    assert DECISIONS_PATH.exists(), f"Không thấy {DECISIONS_PATH} — path tính từ backend/tests/ sai?"


def test_no_duplicate_decision_ids():
    """Mọi id `D-NN`/`D-NNx` chỉ được xuất hiện làm HEADER bullet đúng 1 lần trong toàn file."""
    text = DECISIONS_PATH.read_text(encoding="utf-8")
    ids = _extract_ids(text)
    assert ids, "Không trích được id nào — regex lệch format thật của DECISIONS.md?"

    seen: dict[str, int] = {}
    for i in ids:
        seen[i] = seen.get(i, 0) + 1
    dupes = {k: v for k, v in seen.items() if v > 1}

    assert not dupes, (
        f"Trùng số hiệu quyết định: {dupes} — mỗi id CHỈ được 1 entry. "
        "Quyết định mới liên quan → hậu tố chữ (D-NNb/D-NNc); ghi chú/đóng-lại của "
        "CHÍNH decision cũ → viết vào entry gốc, đừng mở bullet D-NN mới trùng số."
    )


def test_ids_are_reasonably_sequential():
    """Cảnh báo mềm (không fail): id cách xa dải liên tục thường nghĩa là gõ nhầm số. Test này
    CHỈ log qua assert message khi thấy khoảng hở lớn bất thường (>5) — sổ vốn có vài số bị xoá
    khi 'tiêu hóa vào kit' (header dòng 5) nên hở nhỏ là bình thường, không chặn."""
    text = DECISIONS_PATH.read_text(encoding="utf-8")
    nums = sorted({int(re.match(r"D-(\d+)", i).group(1)) for i in _extract_ids(text)})
    assert nums, "Không có id nào để kiểm tính liên tục"
    gaps = [(a, b) for a, b in zip(nums, nums[1:], strict=False) if b - a > 5]  # pairwise: nums[1:] ngắn hơn 1 CÓ CHỦ Ý
    assert not gaps, (
        f"Khoảng hở lớn bất thường giữa các số hiệu: {gaps} — có thể một khối entry bị xoá nhầm "
        "hoặc số bị gõ nhảy cóc. Không tự chặn (hở nhỏ do 'tiêu hóa vào kit' là bình thường) — "
        "chỉ log cảnh báo, xem lại git log nếu bất ngờ."
    )
