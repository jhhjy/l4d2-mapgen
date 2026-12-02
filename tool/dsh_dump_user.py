# -*- coding: utf-8 -*-
"""导出 DSH 最近会话中的真实用户消息，过滤运行时上下文与摘要。"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import zstandard

ROOT = Path(r"C:\Users\<user>\.dsh\sessions")
SID = sys.argv[1] if len(sys.argv) > 1 else "session-b26fdcf5bba2"
START = sys.argv[2] if len(sys.argv) > 2 else "2026-11-15"


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    parts = []
    for c in content or []:
        if isinstance(c, dict) and c.get("type") == "text":
            parts.append(c.get("text", ""))
    return "\n".join(parts)


def main() -> None:
    path = next(p for p in ROOT.rglob("session.v4.jsonl.zstd") if SID in str(p))
    with open(path, "rb") as f:
        raw = zstandard.ZstdDecompressor().stream_reader(f).read()
    lines = raw.decode("utf-8", "replace").splitlines()
    start_ts = datetime.fromisoformat(START).timestamp()
    for i, line in enumerate(lines):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") != "user/message":
            continue
        t = ev.get("time", 0) / 1000
        if t < start_ts:
            continue
        body = text_of(ev.get("data", {}).get("content")).strip()
        if not body:
            continue
        if body.startswith(("Current runtime context", "<system-reminder>", "This is an automatically generated checkpoint")):
            continue
        body = re.sub(r"\s+", " ", body)
        print(f"L{i} {datetime.fromtimestamp(t):%m-%d %H:%M} {body[:900]}")


if __name__ == "__main__":
    main()
