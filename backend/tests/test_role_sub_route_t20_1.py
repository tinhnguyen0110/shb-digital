"""[BACKEND] Test T20-1 — `role_sub_route(role, conv_provider)`: chuỗi ưu tiên per-ROLE.

Provider: env `SHB_ROLE_PROVIDER_<R>` > yaml `role_models.<R>.provider` > conv_provider >
server default. Model (SAU KHI provider đã chốt): env `SHB_ROLE_MODEL_<R>` > yaml
`role_models.<R>.model` > `sub_model` của PROVIDER VỪA CHỐT (luật CẶP chống 502-wrap) > None.
role_models validate LÚC reload() (= boot, `Providers()` gọi reload() trong `__init__`): provider
sai tên → raise (boot-refuse D-100); role tên lạ → warning + bỏ qua entry (KHÔNG raise).

Isolation: swap module-level singleton `providers` → instance MỚI đọc yaml tạm qua
`monkeypatch.setattr` (auto-revert cuối test — KHÔNG rò state sang test khác/file khác).
"""

from __future__ import annotations

import pytest

from app.orch import providers as providers_mod
from app.orch.providers import Providers, conv_provider_env, conv_sub_model, role_sub_route

# claude-cli: subscription (env rỗng, không cần key) — baseline "default"/"conv không khai".
# wrap/other: base_url PHÂN BIỆT, KHÔNG có api_key template (${...}) → resolve_env không đòi key
# (chỉ raise khi template thiếu biến — ở đây template rỗng nên "missing" luôn rỗng), ANTHROPIC_
# BASE_URL trả về đủ để test NHẬN DIỆN provider nào thực sự được chọn (không cần secret thật).
_YAML_BASE = """
providers:
  - name: claude-cli
    kind: subscription
    default: true
    models: [haiku, sonnet]
  - name: wrap
    base_url: http://wrap.test
    models: [gpt-5.4, gpt-5.4-mini]
    sub_model: gpt-5.4-mini
  - name: other
    base_url: http://other.test
    models: [foo]
    sub_model: foo-sub
"""


def _swap(tmp_path, monkeypatch, role_models_yaml: str = "") -> Providers:
    """Trỏ PROVIDERS_FILE/ENV_FILE → yaml tạm (role_models tuỳ chọn) rồi swap singleton module."""
    yf = tmp_path / "providers.yaml"
    yf.write_text(_YAML_BASE + role_models_yaml)
    monkeypatch.setenv("PROVIDERS_FILE", str(yf))
    monkeypatch.setenv("ENV_FILE", str(tmp_path / ".env"))  # không tồn tại — rỗng, không key nào cần
    fresh = Providers(tmp_path)
    monkeypatch.setattr(providers_mod, "providers", fresh)
    return fresh


def _base_url(env: dict) -> str | None:
    return env.get("ANTHROPIC_BASE_URL")


# ── env đè yaml (provider LẪN model) ──────────────────────────────────────


def test_env_overrides_yaml_both_provider_and_model(tmp_path, monkeypatch):
    _swap(tmp_path, monkeypatch, "role_models:\n  credit: {provider: wrap, model: yaml-model}\n")
    monkeypatch.setenv("SHB_ROLE_PROVIDER_CREDIT", "other")
    monkeypatch.setenv("SHB_ROLE_MODEL_CREDIT", "env-model")
    env, model, source = role_sub_route("credit", "claude-cli")
    assert _base_url(env) == "http://other.test"  # env thắng yaml (wrap)
    assert model == "env-model"
    assert source == "env-role"


# ── yaml đè conv ───────────────────────────────────────────────────────────


def test_yaml_overrides_conv(tmp_path, monkeypatch):
    _swap(tmp_path, monkeypatch, "role_models:\n  credit: {provider: wrap, model: yaml-model}\n")
    env, model, source = role_sub_route("credit", "claude-cli")  # conv muốn claude-cli, yaml đè
    assert _base_url(env) == "http://wrap.test"
    assert model == "yaml-model"
    assert source == "yaml-role"


# ── conv đè default ─────────────────────────────────────────────────────────


def test_conv_overrides_default(tmp_path, monkeypatch):
    _swap(tmp_path, monkeypatch)  # role_models rỗng — credit không khai gì
    env, model, source = role_sub_route("credit", "wrap")  # conv=wrap, KHÔNG phải default claude-cli
    assert _base_url(env) == "http://wrap.test"
    assert source == "conv"


# ── cặp-không-lệch: role khai provider TRẦN (không model) → model = sub_model CỦA PROVIDER ĐÓ ──


def test_pair_not_split_bare_provider_uses_that_providers_sub_model(tmp_path, monkeypatch):
    """Ví dụ ĐÍCH của dispatch: role khai provider=wrap trần → model PHẢI = gpt-5.4-mini (sub_model
    của wrap), TUYỆT ĐỐI KHÔNG phải haiku/sub_model của conv_provider gốc (luật CẶP chống 502)."""
    _swap(tmp_path, monkeypatch, "role_models:\n  credit: {provider: wrap}\n")
    env, model, source = role_sub_route("credit", "other")  # conv=other CỐ Ý khác wrap
    assert _base_url(env) == "http://wrap.test"
    assert model == "gpt-5.4-mini"  # sub_model CỦA WRAP — không phải 'foo-sub' (other) hay None
    assert source == "yaml-role"


# ── validate boot: provider sai tên trong yaml → raise (KHÔNG boot) ────────


def test_yaml_bad_provider_name_raises_on_construct_boot_refuse(tmp_path, monkeypatch):
    yf = tmp_path / "providers.yaml"
    yf.write_text(_YAML_BASE + "role_models:\n  credit: {provider: ghost-provider}\n")
    monkeypatch.setenv("PROVIDERS_FILE", str(yf))
    monkeypatch.setenv("ENV_FILE", str(tmp_path / ".env"))
    with pytest.raises(KeyError, match="ghost-provider"):
        Providers(tmp_path)  # __init__ gọi reload() → raise NGAY, mô phỏng server KHÔNG BOOT


# ── role tên lạ (gõ nhầm) → warning + BỎ QUA, KHÔNG raise ──────────────────


def test_unknown_role_name_warns_and_skipped_not_raise(tmp_path, monkeypatch, caplog):
    with caplog.at_level("WARNING", logger="orch.providers"):
        fresh = _swap(tmp_path, monkeypatch, "role_models:\n  credti: {provider: wrap}\n")  # typo 'credit'
    assert "credti" not in fresh._role_models
    assert any("credti" in r.message for r in caplog.records)
    # role thật ('credit') KHÔNG bị entry sai tên ảnh hưởng — vẫn đi chain cũ
    env, model, source = role_sub_route("credit", "claude-cli")
    assert source == "conv" and env == {}


# ── env provider sai → fail-loud LẦN RESOLVE ĐẦU (KHÔNG phải lúc reload/boot) ──


def test_env_provider_bad_name_raises_fail_loud_first_resolve(tmp_path, monkeypatch):
    _swap(tmp_path, monkeypatch)  # yaml SẠCH — reload() không raise
    monkeypatch.setenv("SHB_ROLE_PROVIDER_CREDIT", "ghost-env-provider")
    with pytest.raises(KeyError, match="ghost-env-provider"):
        role_sub_route("credit", "claude-cli")


# ── không khai gì → BYTE-FOR-BYTE chain cũ (conv_provider_env + conv_sub_model) ────


def test_role_declares_nothing_matches_old_chain_byte_for_byte(tmp_path, monkeypatch):
    _swap(tmp_path, monkeypatch)  # role_models rỗng hoàn toàn
    env, model, source = role_sub_route("credit", "wrap")
    assert env == conv_provider_env("wrap")
    assert model == conv_sub_model("wrap")
    assert source == "conv"


# ── default tier: role không khai + conv KHÔNG có provider → effective_default ─


def test_default_tier_when_no_role_and_no_conv_provider(tmp_path, monkeypatch):
    _swap(tmp_path, monkeypatch)
    env, model, source = role_sub_route("legal", None)
    assert env == {}  # claude-cli (default) = subscription → env rỗng
    assert model is None  # claude-cli không khai sub_model
    assert source == "default"


# ── sanity: _known_role_names() thấy đủ 4 role thật, không hardcode ────────


def test_known_role_names_reads_real_roles_dir():
    from app.orch.providers import _known_role_names

    names = _known_role_names()
    assert {"credit", "legal", "operations", "products"} <= names
    assert "_retrieval" not in names  # internal toolpack, không phải role dispatch
