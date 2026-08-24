"""[BACKEND] T23-8 — `GET /api/audit/story/{key}`: audit dạng câu chuyện (unit + integration).

Lý do thiết kế + LUẬT KỂ ở docstring `app/audit_story.py` (không lặp).

**KHÔNG đụng `shb_test`** (tester đang giữ cửa sổ): các test dựng chuyện đều tiêm dữ liệu bằng
monkeypatch `build_story` / các `_step_*` thuần hàm — 0 ghi DB, 0 fixture DB. Test integration
dùng TestClient in-process (không mở port). Test đọc DB dev chỉ có 1 cái và là READ-ONLY, đánh
dấu rõ.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.audit_story import _NOT_RECORDED, _sort_key, _step_assessment, _step_decision, build_story
from app.main import app

client = TestClient(app)


def _admin():
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert r.status_code == 200, r.text
    return r.cookies


# ── unit: sắp xếp thời gian chịu được 3 định dạng ts cùng tồn tại ───────────────────────────────


def test_sort_key_handles_space_and_T_separator():
    """Bẫy THẬT trong DB này: `timestamptz` của PG in ra dấu CÁCH, chuỗi ISO của LAB dùng chữ T.
    Sort lexical thô thì `' '`(0x20) < `'T'`(0x54) → mọi mốc dấu-cách luôn đứng trước, dòng thời
    gian SAI mà trông vẫn có thứ tự (cùng bẫy đã ghi ở `test_verdict_brake_t73::_now_iso`)."""
    earlier = "2026-08-23 23:01:31+00:00"  # dấu cách, SỚM hơn
    later = "2026-08-23T23:01:46+00:00"  # chữ T, MUỘN hơn
    assert _sort_key(earlier) < _sort_key(later)
    # None (không rõ thời điểm) luôn xuống cuối, không giả vờ xếp được vào dòng thời gian
    assert _sort_key(later) < _sort_key(None)


# ── unit: LUẬT KỂ — thiếu thì nói thiếu, không lấp ──────────────────────────────────────────────


def test_missing_assessment_says_missing_not_invented():
    step = _step_assessment(None, "C022")
    assert _NOT_RECORDED in step["text"]
    assert step["refs"] == [], "không có bằng chứng thì KHÔNG được kèm ref"


def test_assessment_text_never_claims_it_belongs_to_this_application():
    """**ĐIỂM TRUNG THỰC** — `assessments` khớp theo OWNER, KHÔNG theo hồ sơ. Câu chữ phải nói rõ
    điều đó; viết "thẩm định của hồ sơ này" là nói dối với thanh tra (họ sẽ hiểu là đã thẩm định
    đúng hồ sơ đang giải ngân). Test khoá đúng câu này để sau không ai "làm cho gọn"."""
    step = _step_assessment(
        {
            "id": 42,
            "lane": "green",
            "loan_amount_vnd": 300_000_000,
            "loan_type": "consumer",
            "created_at": "2026-08-01",
        },
        "C022",
    )
    assert "theo KHÁCH" in step["text"] and "KHÔNG neo nó vào" in step["text"]
    assert "C022" in step["text"]


def test_decision_uses_recorded_reason_not_current_config():
    """Chính sách tại thời điểm quyết định CHỈ lấy từ `approvals.reason` (thứ duy nhất ghi lại
    được). Có reason → trích NGUYÊN VĂN."""
    step = _step_decision(
        {
            "id": "ap-1",
            "action": "ops_disburse",
            "status": "used",
            "decided_by": "auto-rule",
            "reason": "Tự động duyệt theo rule: số tiền dưới ngưỡng 500,000,000 VND",
            "decided_at": "2026-08-23 23:01:31+00:00",
        }
    )
    assert "500,000,000 VND" in step["text"], "ngưỡng LÚC ĐÓ phải hiện nguyên văn"
    assert "không có người ký" in step["text"], "auto-rule phải nói rõ là máy quyết"


def test_decision_without_reason_says_not_recorded_not_guessed():
    """reason rỗng → nói thẳng 'không ghi nhận'. CẤM đọc cấu hình HIỆN TẠI rồi kể như thể đó là
    cấu hình lúc đó — nút có thể đã bị đổi sau, và đó đúng là thứ thanh tra đi tìm."""
    step = _step_decision(
        {"id": "ap-2", "action": "disburse", "status": "used", "decided_by": "", "reason": "", "decided_at": None}
    )
    assert _NOT_RECORDED in step["text"]
    assert "500" not in step["text"], "không được bịa ngưỡng từ cấu hình hiện tại"


# ── integration: endpoint (in-process, không mở port) ───────────────────────────────────────────


def test_story_requires_admin_auth():
    assert client.get("/api/audit/story/APP08").status_code == 401


def test_unknown_key_returns_404_four_field():
    r = client.get("/api/audit/story/KHONG_CO_MA_NAY", cookies=_admin())
    assert r.status_code == 404
    body = r.json()
    assert set(body) >= {"code", "message", "hint", "retryable"}
    assert body["code"] == "not_found" and body["retryable"] is False


def test_story_shape_and_every_step_has_refs(monkeypatch):
    """Shape ổn định + **mỗi bước CÓ bằng chứng phải kèm ref**. Bước duy nhất được phép refs rỗng
    là bước 'thiếu dữ liệu' (nó đang kể về sự VẮNG MẶT, không có gì để tra)."""
    fake = {
        "found": True,
        "key": "APP_X",
        "application_id": "APP_X",
        "subject": {
            "application_id": "APP_X",
            "owner_id": "C001",
            "text": "Hồ sơ APP_X…",
            "refs": [{"kind": "applications", "id": "APP_X"}],
        },
        "steps": [
            {
                "ts": "2026-08-01T00:00:00+00:00",
                "title": "Ca làm việc",
                "text": "…",
                "refs": [{"kind": "conversations", "id": "c1"}],
            },
            {"ts": None, "title": "Căn cứ thẩm định", "text": f"… {_NOT_RECORDED}.", "refs": []},
        ],
        "gaps": ["Không có bản thẩm định nào của khách C001."],
    }
    monkeypatch.setattr("app.api.audit_story.build_story", lambda key: fake)
    body = client.get("/api/audit/story/APP_X", cookies=_admin()).json()
    assert set(body) == {"found", "key", "application_id", "subject", "steps", "gaps"}
    for s in body["steps"]:
        assert set(s) == {"ts", "title", "text", "refs"}
        if _NOT_RECORDED not in s["text"]:
            assert s["refs"], f"bước '{s['title']}' kể chuyện mà không có ref để đối chiếu"


def test_story_never_leaks_internals(monkeypatch):
    """Bề mặt admin nhưng vẫn cấm lộ nội bộ: prompt, key, creds, base_url, traceback."""
    body = client.get("/api/audit/story/APP08", cookies=_admin())
    if body.status_code == 404:
        pytest.skip("APP08 không có trên DB dev của máy này")
    payload = json.dumps(body.json(), ensure_ascii=False)
    for bad in ("JWT_SECRET", "password", "api_key", "sk-", "base_url", "Traceback", "psycopg2", "MAIN_SKILL"):
        assert bad not in payload, f"story rò nội bộ: {bad!r}"


def test_build_story_missing_data_does_not_crash(monkeypatch):
    """Dữ liệu KHUYẾT (assessment NULL, reason rỗng, chưa có biên nhận) → câu chuyện phải NÓI THIẾU
    chứ KHÔNG nổ. Tiêm bằng cách chặn ở tầng SQL helper — 0 ghi DB, không đụng shb_test."""
    import app.audit_story as story_mod

    app_row = {
        "id": "APP_GAP",
        "owner_id": "C999",
        "loan_amount_vnd": 700_000_000,
        "loan_type": "consumer",
        "status": "pending",
        "human_approval": None,
        "created_at": "2026-08-01",
    }

    def fake_one(cur, sql, args):
        return app_row if "FROM applications" in sql else None

    monkeypatch.setattr(story_mod, "_one", fake_one)
    monkeypatch.setattr(story_mod, "_rows", lambda cur, sql, args: [])

    s = build_story("APP_GAP")
    assert s["found"] is True and s["application_id"] == "APP_GAP"
    joined = " ".join(st["text"] for st in s["steps"])
    assert _NOT_RECORDED in joined
    # mọi thứ thiếu phải được LIỆT KÊ ra gaps, không im lặng
    assert len(s["gaps"]) >= 4, s["gaps"]
    assert any("thẩm định" in g for g in s["gaps"])
    assert any("phiếu duyệt" in g for g in s["gaps"])
    assert any("biên nhận" in g for g in s["gaps"])


@pytest.mark.parametrize("key", ["APP08", "RC-2026-100004"])
def test_lookup_by_application_id_and_by_receipt_code(key):
    """READ-ONLY trên DB dev — tra được bằng CẢ mã hồ sơ LẪN mã biên nhận, ra cùng 1 hồ sơ.
    Skip sạch nếu máy chưa có dữ liệu demo (không fail giả)."""
    s = build_story(key)
    if not s["found"]:
        pytest.skip(f"DB dev máy này không có {key}")
    assert s["application_id"] == "APP08"
    assert s["subject"]["owner_id"]
    assert any(st["title"] == "Biên nhận giải ngân" for st in s["steps"])
