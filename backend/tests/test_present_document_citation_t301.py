"""[BACKEND] T30-1-FIX — lời dặn về card `document` phải trỏ trích dẫn vào `sources`, KHÔNG vào văn.

## Bug gốc là BUG TRONG LỜI DẶN, không phải chỗ thiếu lời dặn

E2E 25/8: card `document` (thứ ĐẦU TIÊN khách thấy sau thẩm định) ra thẳng mặt khách với
`"Nguồn: credit_assess, credit_cic_get, cust_get"`, `"Lane: YELLOW"`, `"(vehicle_purchase)"`,
`"Assessment ID 250"` — và **không có field `sources`** nào.

Đọc `MAIN_SKILL` thì thấy nó **BẢO agent làm đúng như vậy**:

    - items: danh sách [{section: "<tên mục>", content: "<nội dung, trích số + nguồn>"}]

Agent không "quên dùng `sources`" — nó **tuân lệnh**. (Card lỗi do **MAIN** bắn: `task_id IS NULL`;
đo trên `shb` có **203/213** card document là của MAIN, chỉ 10 của sub — nên sửa SKILL labpack
credit/legal là cần nhưng KHÔNG đủ, phải sửa MAIN_SKILL.)

Cơ chế thì vốn ĐÃ ĐÚNG và đã verify: `present` cho qua field top-level `sources` (N3-hợp-lệ,
`common_tools._VO_OWNED` chỉ chặn id/conv_id/task_id/ts), FE `collectSources()` gom **cả**
`item.source` **lẫn** `card.sources` rồi render `CitationChip` dịch qua glossary. Thiếu duy nhất
là lời dặn — nên fix ở lời dặn, KHÔNG hậu-xử-lý lời văn agent (SPEC §15).

Test này KHÔNG cần LLM: nó khoá đúng phần TẤT ĐỊNH (chữ trong prompt), phần bất định (model có
tuân không) đo bằng repro thật.
"""

from __future__ import annotations

from app.orch.common_tools import present_tool
from app.orch.main_skill import MAIN_SKILL


def _present_description() -> str:
    """`@tool` bọc hàm — lấy description từ chỗ SDK thật đọc, không đọc lại source file."""
    for attr in ("description", "_description"):
        if (d := getattr(present_tool, attr, None)):
            return d
    spec = getattr(present_tool, "spec", None) or getattr(present_tool, "__tool__", None)
    if spec is not None:
        for attr in ("description", "_description"):
            if (d := getattr(spec, attr, None)):
                return d
        if isinstance(spec, dict) and spec.get("description"):
            return spec["description"]
    raise AssertionError(f"không lấy được description của present_tool (attrs: {dir(present_tool)[:25]})")


def test_main_skill_no_longer_tells_agent_to_write_sources_into_content():
    """**Hồi quy đích danh câu gây lỗi.** Nếu ai chép lại "trích số + nguồn" vào mô tả `content`
    thì rò quay lại y hệt — đây là dòng chữ đã sinh ra cả cái FAIL."""
    assert "trích số + nguồn" not in MAIN_SKILL, (
        "MAIN_SKILL lại dặn nhét NGUỒN vào `content` — đúng câu đã gây rò tool-name ra mặt khách"
    )


def test_main_skill_points_document_citations_at_sources_field():
    doc = MAIN_SKILL[MAIN_SKILL.index("## Trình tờ trình lên canvas"):]
    assert "sources" in doc, "phần tờ trình không nhắc field `sources` — agent không có chỗ ghi nguồn"
    assert "Nguồn:" in doc, "thiếu câu CẤM gõ 'Nguồn: <tool>' vào content"


def test_main_skill_forbids_internal_enums_and_ids_in_document_content():
    """Ba thứ đã rò ra mặt khách phải được gọi ĐÍCH DANH kèm cách viết thay thế — dặn chung chung
    ('viết cho người đọc') đã có sẵn từ trước mà vẫn rò."""
    doc = MAIN_SKILL[MAIN_SKILL.index("## Trình tờ trình lên canvas"):]
    for token in ("YELLOW", "vehicle_purchase", "Assessment ID"):
        assert token in doc, f"lời dặn không nêu đích danh ca đã rò: {token}"


def test_main_skill_keeps_domain_terms_untranslated():
    """Ranh giới: dịch enum KỸ THUẬT, nhưng GIỮ thuật ngữ NGHỀ — dịch DSCR/LTV ra là coi thường
    cán bộ và chậm hơn (luật đã có ở SKILL labpack, MAIN phải nói cùng một giọng)."""
    doc = MAIN_SKILL[MAIN_SKILL.index("## Trình tờ trình lên canvas"):]
    assert "DSCR" in doc and "GIỮ NGUYÊN" in doc


def test_present_tool_description_explains_citation_slot_per_card_type():
    """Tầng VỎ: agent nào đọc mô tả tool cũng phải biết chỗ đặt trích dẫn theo TYPE — vì `document`
    (item chỉ {section, content}) không có ô `source` per-item như `metric`."""
    d = _present_description()
    assert "sources" in d, "mô tả tool `present` không nhắc field `sources`"
    assert "document" in d, "mô tả không nói rõ khác biệt theo type"
    assert "content" in d, "mô tả không dặn gì về nội dung `content`"


def test_present_tool_description_does_not_promise_chip_without_sources():
    """D-159 — không hứa quá mức cơ chế làm được. Không truyền `sources` thì card document ra
    KHÔNG có chip; lời dặn phải nói ĐÚNG điều đó, để agent hiểu vì sao phải truyền."""
    d = _present_description()
    assert "KHÔNG có chip" in d or "không có chip" in d, (
        "mô tả nên nói rõ hệ quả khi bỏ trống `sources` — nếu không, agent lại tự bù bằng cách "
        "gõ nguồn vào lời văn (đúng cơ chế đã sinh ra bug)"
    )
