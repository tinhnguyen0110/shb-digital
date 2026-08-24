"""Provider registry for the student runtime — DevCrew pattern port (providers.yaml + .env).

One provider = one Anthropic-speaking gateway: the SDK only needs env {ANTHROPIC_BASE_URL,
ANTHROPIC_AUTH_TOKEN, ANTHROPIC_API_KEY} per-session (ClaudeAgentOptions.env — doesn't touch the
process env, so sessions on different providers run in parallel).
A provider kind=subscription (claude-cli) = does NOT set env → the SDK uses the bundled CLI auth as before.

Secret rule: keys live only in this module + options.env. public_view() for API/FE returns only
has_key true/false — NEVER the key.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

_VAR = re.compile(r"\$\{(\w+)\}")


def _load_env_file(path: Path) -> dict[str, str]:
    """Minimal .env parser (KEY=VALUE, # comment) — no dotenv dependency."""
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


class Providers:
    def __init__(self, battle_root: Path):
        self.file = Path(os.environ.get("PROVIDERS_FILE", battle_root / "configs" / "providers.yaml"))
        self.env_file = Path(os.environ.get("ENV_FILE", battle_root / ".env"))
        self._items: dict[str, dict[str, Any]] = {}
        self._missing_keys: dict[str, str] = {}   # provider → tên biến thiếu
        self.reload()

    def reload(self) -> None:
        env = {**_load_env_file(self.env_file), **os.environ}
        self._items, self._missing_keys = {}, {}
        raw = (yaml.safe_load(self.file.read_text()) or {}) if self.file.exists() else {}
        for p in raw.get("providers") or []:
            name = p["name"]
            key_tpl = p.get("api_key") or ""
            missing = [v for v in _VAR.findall(key_tpl) if not env.get(v)]
            if missing:
                self._missing_keys[name] = ", ".join(missing)
            p = {**p, "api_key": _VAR.sub(lambda m: env.get(m.group(1), ""), key_tpl)}
            self._items[name] = p
        if not self._items:   # không có file → tối thiểu vẫn chạy được đường CLI
            self._items = {"claude-cli": {"name": "claude-cli", "kind": "subscription",
                                          "default": True, "models": ["haiku", "sonnet", "opus"]}}

    def default_name(self) -> str:
        for name, p in self._items.items():
            if p.get("default"):
                return name
        return next(iter(self._items))

    def resolve_env(self, name: str | None) -> tuple[str, dict[str, str]]:
        """(resolved provider name, env for ClaudeAgentOptions). subscription/unknown → empty env.
        A named provider missing its key in .env → raise so the caller returns an agent-language error."""
        name = name or self.default_name()
        p = self._items.get(name)
        if not p:
            raise KeyError(f"provider '{name}' không có trong {self.file.name} "
                           f"(hiện có: {', '.join(self._items)})")
        if p.get("kind") == "subscription" or not p.get("base_url"):
            return name, {}
        if name in self._missing_keys:
            raise KeyError(f"provider '{name}' thiếu biến {self._missing_keys[name]} trong "
                           f"{self.env_file} — điền key rồi gọi lại (server tự reload .env mỗi lần spawn)")
        key = p["api_key"]
        return name, {"ANTHROPIC_BASE_URL": p["base_url"],
                      "ANTHROPIC_AUTH_TOKEN": key, "ANTHROPIC_API_KEY": key}

    def public_view(self) -> list[dict[str, Any]]:
        """For the /models API — WITHOUT keys."""
        out = []
        for name, p in self._items.items():
            out.append({"name": name,
                        "kind": p.get("kind", "api"),
                        "base_url": p.get("base_url"),
                        "models": p.get("models", []),
                        "default": bool(p.get("default")),
                        "has_key": (p.get("kind") == "subscription"
                                    or (bool(p.get("api_key")) and name not in self._missing_keys)),
                        "note": p.get("note")})
        return out
