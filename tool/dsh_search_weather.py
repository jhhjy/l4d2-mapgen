# -*- coding: utf-8 -*-
"""在 DSH 历史会话里检索用户/助手的天气与雨效讨论。"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import zstandard

ROOT = Path(r"C:\Users\<user>\.dsh\sessions")
KEYS = ["纸片", "卡通", "天气", "下雨", "雨幕", "雨效", "rain", "weather", "降雨", "暴雨"]


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    parts = []
    for c in content or []:
        if isinstance(c, dict):
            if c.get("type") == "text":
                parts.append(c.get("text", ""))
            elif c.get("type") == "tool_result":
                parts.append(str(c.get("content", ""))[:300])
    return "\n".join(parts)


def main() -> None:
    out = []
    for path in sorted(ROOT.rglob("session.v4.jsonl.zstd")):
        try:
            with open(path, "rb") as f:
                raw = zstandard.ZstdDecompressor().stream_reader(f).read()
        except Exception as exc:
            print("ERR", path, exc)
            continue
        lines = raw.decode("utf-8", "replace").splitlines()
        session_id = path.parent.name
        for i, line in enumerate(lines):
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if ev.get("type") not in ("user/message", "assistant/message"):
                continue
            body = text_of(ev.get("data", {}).get("content"))
            if not body:
                continue
            low = body.lower()
            if any(k.lower() in low for k in KEYS):
                role = "U" if ev["type"].startswith("user") else "A"
                t = datetime.fromtimestamp(ev.get("time", 0) / 1000).strftime("%m-%d %H:%M")
                out.append((t, session_id[-12:], i, role, body.strip()))
    out.sort()
    for t, sid, i, role, body in out:
        body = re.sub(r"\s+", " ", body)
        print(f"[{t}] {sid} L{i} {role}: {body[:420]}")
    print("HITS", len(out))


if __name__ == "__main__":
    main()
