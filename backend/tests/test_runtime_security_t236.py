"""[BACKEND] T23-6 món 2 — `app/runtime_security.py`: boot-check cấu hình nguy hiểm (khuôn D-100).

Lý do thiết kế đầy đủ ở docstring module (không lặp ở đây). File này test 2 CHIỀU cho từng cửa:
config SẠCH → boot bình thường; config BẨN → raise + message NÓI RÕ thiếu gì.

KHÔNG cần DB, KHÔNG cần server — `enforce(env=...)` nhận env tiêm vào, nên test không đụng
`os.environ` thật (chạy song song an toàn, không phá môi trường ai).

MỘT LUẬT RIÊNG CỦA FILE NÀY: message lỗi TUYỆT ĐỐI không được chứa giá trị bí mật (secret thật,
password thật). Có test riêng canh — vì thông báo lỗi đi thẳng ra log/console vận hành, rò ở đó
thì đúng bằng rò trong response.
"""

from __future__ import annotations

import pytest

from app.runtime_security import RuntimeSecurityError, enforce, runtime_mode

_GOOD_SECRET = "a" * 40
_GOOD_DB = "postgresql://bankuser:S3cr3tRe4lPass@db.internal:5432/shb"


def _bank_env(**over: str) -> dict[str, str]:
    """env mode=bank ĐÃ SẠCH mọi cửa; test bẩn đúng 1 cửa bằng `over` (cô lập nguyên nhân —
    bẩn nhiều cửa cùng lúc thì không biết cửa nào thật sự bắt).

    Allowlist dựng ĐỘNG từ registry THẬT (`_enabled_provider_names()`), KHÔNG gõ tay danh sách:
    gõ tay thì thêm/bớt provider trong `configs/providers.yaml` là fixture "sạch" hoá bẩn và cả
    file test đỏ vì lý do chẳng liên quan. Test cần provider-ngoài-allowlist thì monkeypatch
    tường minh (xem `test_provider_outside_allowlist_is_named`)."""
    from app.runtime_security import _enabled_provider_names

    env = {
        "SHB_RUNTIME_MODE": "bank",
        "JWT_SECRET": _GOOD_SECRET,
        "DATABASE_URL": _GOOD_DB,
        "SHB_BANK_PROVIDER_ALLOWLIST": ",".join(_enabled_provider_names()),
    }
    env.update(over)
    return env


# ── mode ────────────────────────────────────────────────────────────────────────────────────────


def test_default_mode_is_dev_and_checks_are_noop():
    """KHÔNG khai env → `dev` → enforce KHÔNG check gì (dev/demo/CI chạy y như trước). Env dưới đây
    BẨN TOÀN TẬP mà vẫn phải qua — đó chính là điều kiện để boot-check này không cản đội."""
    dirty = {"JWT_SECRET": "x", "DATABASE_URL": "postgresql://shb:shb@localhost:5432/shb"}
    assert enforce(dirty) == "dev"
    assert runtime_mode({}) == "dev"


def test_mode_typo_raises_not_silently_dev():
    """Gõ sai mode → RAISE, KHÔNG âm thầm về dev. Chạy chế độ dev ở môi trường thật vì gõ nhầm 1
    chữ là đúng lớp lỗi module này sinh ra để chặn."""
    with pytest.raises(RuntimeSecurityError) as e:
        runtime_mode({"SHB_RUNTIME_MODE": "bnak"})
    assert "bnak" in str(e.value) and "dev | bank" in str(e.value)


def test_clean_bank_config_boots():
    """CHIỀU SẠCH — mode bank + 3 cửa đạt → trả 'bank', không raise."""
    assert enforce(_bank_env()) == "bank"


# ── cửa ① JWT secret ────────────────────────────────────────────────────────────────────────────


def test_bank_rejects_default_jwt_secret():
    """Secret = default của repo → chặn. Ai đọc source cũng ký được token admin giả."""
    from app.config import _DEFAULT_JWT_SECRET

    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(JWT_SECRET=_DEFAULT_JWT_SECRET))
    msg = str(e.value)
    assert "JWT_SECRET" in msg and "MẶC ĐỊNH" in msg
    assert "openssl rand" in msg, "message phải nói CÁCH SỬA, không chỉ nói sai"


def test_bank_rejects_short_jwt_secret():
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(JWT_SECRET="short-but-not-default"))
    assert "quá ngắn" in str(e.value)


# ── cửa ② DB creds ──────────────────────────────────────────────────────────────────────────────


def test_bank_rejects_default_db_creds():
    """`shb/shb` (creds dev trong CLAUDE.md §1) ở mode bank → chặn."""
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(DATABASE_URL="postgresql://shb:shb@localhost:5432/shb"))
    assert "DATABASE_URL" in str(e.value) and "MẶC ĐỊNH" in str(e.value)


def test_bank_accepts_non_default_db_user_even_on_localhost():
    """Chỉ cấm CREDS mặc định, KHÔNG cấm localhost — on-premise ngân hàng chạy DB cùng máy là hợp
    lệ. Siết nhầm chiều này sẽ chặn đúng kiến trúc deploy của hệ (SPEC: on-premise)."""
    assert enforce(_bank_env(DATABASE_URL="postgresql://bankuser:RealPass123456@localhost:5432/shb")) == "bank"


def test_malformed_database_url_is_reported_not_crashed():
    """DATABASE_URL mà `urlsplit` NÉM ValueError (vd IPv6 hỏng) → báo bằng RuntimeSecurityError có
    message rõ, KHÔNG để ValueError thô nổ ra ngoài boot-check.

    LƯU Ý (đo thật, không suy đoán): `urlsplit` RẤT dễ tính — `'::://rác:::'` vẫn parse OK
    (username=None), nên chuỗi rác thường KHÔNG chạm nhánh này. Phải dùng input thật sự làm nó
    raise ('http://[invalid' — Invalid IPv6 URL) thì mới test đúng nhánh phòng thủ đó."""
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(DATABASE_URL="postgresql://[invalid"))
    assert "DATABASE_URL" in str(e.value)


def test_garbage_database_url_that_parses_is_not_flagged_here():
    """Ngược lại: URL rác mà `urlsplit` parse được (username=None ≠ creds mặc định) thì cửa ② KHÔNG
    bắt — CỐ Ý. Cửa này canh CREDS MẶC ĐỊNH, không phải validator URL; URL sai sẽ chết ở lần connect
    đầu với lỗi rõ ràng hơn nhiều. Ghi lại để sau không ai tưởng đây là lỗ."""
    assert enforce(_bank_env(DATABASE_URL="::://không-phải-url:::")) == "bank"


# ── cửa ③ provider allowlist ────────────────────────────────────────────────────────────────────


def test_bank_requires_explicit_provider_allowlist():
    """Allowlist RỖNG ở mode bank → chặn (fail-closed). Không ai khai được phép chạy provider nào
    thì KHÔNG chạy provider nào — chứ không phải 'không khai = cho hết'."""
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(SHB_BANK_PROVIDER_ALLOWLIST=""))
    assert "SHB_BANK_PROVIDER_ALLOWLIST" in str(e.value)


def test_provider_outside_allowlist_is_named(monkeypatch):
    """Provider đang BẬT mà ngoài allowlist → chặn, và message GỌI TÊN provider đó (người vận hành
    phải biết tắt/duyệt cái nào, không phải tự đi dò)."""
    import app.runtime_security as rs

    monkeypatch.setattr(rs, "_enabled_provider_names", lambda: ["m1", "provider_la"])
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(SHB_BANK_PROVIDER_ALLOWLIST="m1"))
    msg = str(e.value)
    assert "provider_la" in msg
    assert "SHB_PROVIDERS_DISABLED" in msg, "phải chỉ ra đường TẮT, không chỉ đường nới allowlist"


def test_provider_registry_broken_does_not_crash_bootcheck(monkeypatch):
    """Registry provider lỗi → boot-check KHÔNG được sập vì lý do ngoài cửa nó canh (coi như 0
    provider bật), allowlist vẫn được kiểm bình thường.

    Patch ĐÚNG TẦNG: `PROVIDERS.public_view` (nguồn lỗi THẬT), KHÔNG patch đè
    `_enabled_provider_names` — hàm đó CHÍNH LÀ chỗ chứa try/except, thay nó bằng lambda-raise thì
    test đang đo cái lambda của mình chứ không đo lớp phòng thủ (bản đầu tao viết sai đúng kiểu này,
    test đỏ mới lộ)."""
    from app.orch import providers as prov

    class _Boom:
        def public_view(self):
            raise RuntimeError("providers.yaml hỏng")

    monkeypatch.setattr(prov, "providers", _Boom())
    # allowlist CÓ khai + registry hỏng → coi như 0 provider bật → không có provider ngoài danh sách
    assert enforce(_bank_env(SHB_BANK_PROVIDER_ALLOWLIST="m1")) == "bank"
    # và allowlist rỗng vẫn fail-closed đúng hướng (không phải vì RuntimeError thô)
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(SHB_BANK_PROVIDER_ALLOWLIST=""))
    assert "SHB_BANK_PROVIDER_ALLOWLIST" in str(e.value)


# ── cửa ④ embed CORS (T24-5) ───────────────────────────────────────────────────────────────────


def test_bank_accepts_empty_embed_origins():
    """RỖNG (default — embed chưa dùng ở deploy này) vẫn đạt, không phải 1 cửa cần khai tường minh
    như allowlist provider (③) — khác NHAU CÓ CHỦ Ý: provider rỗng = fail-closed (không ai được
    chạy gì), embed rỗng = tính năng tắt (không middleware nào gắn), không có gì để canh."""
    assert enforce(_bank_env(SHB_EMBED_ORIGINS="")) == "bank"


def test_bank_rejects_star_embed_origin():
    """'*' bị chặn tuyệt đối — allow_credentials=True (cookie auth) + '*' là lỗ hổng CORS kinh điển."""
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(SHB_EMBED_ORIGINS="*"))
    msg = str(e.value)
    assert "SHB_EMBED_ORIGINS" in msg and "*" in msg


def test_bank_rejects_star_mixed_with_real_origin():
    """'*' lẫn trong danh sách nhiều origin cũng bị bắt — không chỉ ca '*' đứng một mình."""
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(SHB_EMBED_ORIGINS="https://partner.example.com,*"))
    assert "SHB_EMBED_ORIGINS" in str(e.value)


def test_bank_rejects_non_localhost_http_origin():
    """http:// không phải localhost/127.0.0.1 → chặn (sản xuất phải https, http trần rò cookie)."""
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(_bank_env(SHB_EMBED_ORIGINS="http://partner.example.com"))
    msg = str(e.value)
    assert "SHB_EMBED_ORIGINS" in msg and "partner.example.com" in msg and "https" in msg


def test_bank_accepts_localhost_http_origin():
    """http://localhost và http://127.0.0.1 vẫn được — dev-tunnel/staging nội bộ hợp lệ, cửa này
    canh 'production qua mạng trần', không canh scheme tuyệt đối."""
    assert enforce(_bank_env(SHB_EMBED_ORIGINS="http://localhost:5555")) == "bank"
    assert enforce(_bank_env(SHB_EMBED_ORIGINS="http://127.0.0.1:5555")) == "bank"


def test_bank_accepts_https_embed_origins():
    """https:// bất kỳ domain nào → đạt (ca THẬT: host app mobile/partner nhúng widget)."""
    assert enforce(_bank_env(SHB_EMBED_ORIGINS="https://partner-a.example.com,https://partner-b.example.vn")) == "bank"


# ── gom lỗi + KHÔNG rò bí mật ───────────────────────────────────────────────────────────────────


def test_all_problems_reported_in_one_message():
    """Bẩn cả 3 cửa → 1 message liệt kê ĐỦ 3, đánh số. Ở boot-check mỗi vòng thử là 1 lần deploy —
    bắt sửa từng lỗi một là bắt deploy 3 lần."""
    from app.config import _DEFAULT_JWT_SECRET

    with pytest.raises(RuntimeSecurityError) as e:
        enforce(
            _bank_env(
                JWT_SECRET=_DEFAULT_JWT_SECRET,
                DATABASE_URL="postgresql://shb:shb@localhost:5432/shb",
                SHB_BANK_PROVIDER_ALLOWLIST="",
            )
        )
    msg = str(e.value)
    assert "1." in msg and "2." in msg and "3." in msg
    assert "JWT_SECRET" in msg and "DATABASE_URL" in msg and "SHB_BANK_PROVIDER_ALLOWLIST" in msg
    assert "SHB_RUNTIME_MODE" in msg, "phải nhắc đường lùi về dev cho người đang chạy lab"


def test_error_message_never_leaks_secret_values():
    """**KHÔNG RÒ BÍ MẬT** — message đi thẳng ra log/console vận hành; rò ở đó bằng rò trong
    response. Secret/password THẬT (dù đang bị chê ngắn/sai) KHÔNG được xuất hiện nguyên văn."""
    secret = "sup3r-s3cret-value-do-not-print"
    password = "P4ssw0rd-do-not-print"
    with pytest.raises(RuntimeSecurityError) as e:
        enforce(
            _bank_env(
                JWT_SECRET=secret,  # ngắn hơn 32 → bị chê, nhưng không được in ra
                DATABASE_URL=f"postgresql://shb:{password}@localhost:5432/shb",
                SHB_BANK_PROVIDER_ALLOWLIST="",
            )
        )
    msg = str(e.value)
    assert secret not in msg
    assert password not in msg


def test_enabled_provider_names_reads_real_registry():
    """**CHỐNG FAIL-CLOSED-ĐỘI-LỐT-BÌNH-THƯỜNG** — `_enabled_provider_names()` phải ĐỌC ĐƯỢC registry
    thật, trả ≥1 tên. Bản đầu tao import sai tên singleton (`PROVIDERS` thay vì `providers`); vì
    `except Exception` bọc cả import nên nó nuốt `ImportError` và trả `[]` VĨNH VIỄN → cửa ③ không
    bao giờ bắt được provider lạ, mà mọi test "chặn đúng" vẫn xanh (chúng đều monkeypatch hàm này).
    Test này là cái DUY NHẤT đo hàm đó chạm nguồn thật — đừng xoá, đừng monkeypatch."""
    from app.runtime_security import _enabled_provider_names

    names = _enabled_provider_names()
    assert isinstance(names, list) and names, (
        "_enabled_provider_names() trả rỗng — registry provider không đọc được. Nếu đây là do đổi "
        "tên singleton/API của app.orch.providers thì SỬA app/runtime_security.py, đừng nới test: "
        "hàm trả [] nghĩa là cửa ③ đã chết âm thầm."
    )
    assert all(isinstance(n, str) and n for n in names)
