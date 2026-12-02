# -*- coding: utf-8 -*-
"""按时间窗口导出某个 DSH 会话的用户/助手文本。"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import zstandard

ROOT = Path(r"C:\Users\<user>\.dsh\sessions")


def txt(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(x.get("text", "") for x in (content or [])
                     if isinstance(x, dict) and x.get("type") == "text")


def main() -> None:
    sid, start, end = sys.argv[1], sys.argv[2], sys.argv[3]
    path = next(p for p in ROOT.rglob("session.v4.jsonl.zstd") if sid in str(p))
    with open(path, "rb") as f:
        lines = zstandard.ZstdDecompressor().stream_reader(f).read().decode("utf-8", "replace").splitlines()
    t0 = datetime.fromisoformat(start).timestamp()
    t1 = datetime.fromisoformat(end).timestamp()
    print("lines", len(lines))
    for i, line in enumerate(lines):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") not in ("user/message", "assistant/message"):
            continue
        ts = ev.get("time", 0) / 1000
        if not (t0 <= ts <= t1):
            continue
        body = txt(ev.get("data", {}).get("content")).strip()
        if not body:
            continue
        if body.startswith(("Current runtime context", "This is an automatically generated checkpoint", "Time sampled")):
            continue
        role = "U" if ev["type"].startswith("user") else "A"
        print(f"--- L{i} {datetime.fromtimestamp(ts):%m-%d %H:%M} {role}")
        print(re.sub(r"\s+", " ", body)[:1800])


if __name__ == "__main__":
    main()
