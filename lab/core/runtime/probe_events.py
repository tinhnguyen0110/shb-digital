"""Probe: run one real session, capture RAW every SDK message → dump JSON as an FE-contract sample.

Run: cd core && python3 -m runtime.probe_events
Out: ledger-probe/raw_events.json (every message serialized, in real order)
"""
from __future__ import annotations

import asyncio
import dataclasses
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient,
                              ResultMessage, StreamEvent, SystemMessage, UserMessage)

from runtime.bridge import build_bridge

OUT = Path("../../missions/bank-crm-danang/ledger/raw_events.json")


def ser(obj: Any) -> Any:
    """Serialize-what-the-SDK-gives (DevCrew pattern) — no filtering, no truncation."""
    if dataclasses.is_dataclass(obj):
        return {"__type": type(obj).__name__,
                **{f.name: ser(getattr(obj, f.name)) for f in dataclasses.fields(obj)}}
    if isinstance(obj, list):
        return [ser(x) for x in obj]
    if isinstance(obj, dict):
        return {k: ser(v) for k, v in obj.items()}
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    return {"__type": type(obj).__name__, "raw": str(obj)}


async def main() -> None:
    captured: list[dict[str, Any]] = []
    servers, allowed = build_bridge("http://localhost:8950",
                                   lambda t, p: captured.append(
                                       {"__source": "bridge", "__type": t, "at": datetime.now().isoformat(),
                                        **json.loads(json.dumps(p, ensure_ascii=False, default=str))}))
    options = ClaudeAgentOptions(
        system_prompt="Bạn là trợ lý CRM. Trả lời ngắn gọn, số liệu từ tool.",
        model="haiku",
        mcp_servers=servers,
        tools=[],
        allowed_tools=allowed,
        permission_mode="dontAsk",
        setting_sources=[],
        max_turns=6,
        include_partial_messages=True,   # bắt cả StreamEvent
    )
    async with ClaudeSDKClient(options=options) as client:
        await client.query("SĐT và segment của khách KH00501 là gì?")
        async for msg in client.receive_response():
            captured.append({"__source": "sdk", "at": datetime.now().isoformat(), **ser(msg)})
            if isinstance(msg, ResultMessage):
                break

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(captured, ensure_ascii=False, indent=1))
    by_type: dict[str, int] = {}
    for c in captured:
        by_type[c["__type"]] = by_type.get(c["__type"], 0) + 1
    print("captured:", len(captured), "messages →", OUT)
    print("theo loại:", json.dumps(by_type, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
