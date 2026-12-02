# -*- coding: utf-8 -*-
"""R278：把 state/plan 末尾 R278 段统一为 CRLF，保持与原文件一致。"""
from __future__ import annotations

from pathlib import Path

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
FILES = [REPORTS / "r88_autopilot_state.md", REPORTS / "r88_autopilot_plan.md"]


def main() -> int:
    """只改 R278 段内部换行，不动之前的内容。"""
    for path in FILES:
        body = path.read_bytes().decode("utf-8")
        idx = body.find("## R278 ")
        assert idx >= 0, path
        head, block = body[:idx], body[idx:]
        block = block.replace("\r\n", "\n").replace("\n", "\r\n")
        path.write_bytes((head + block).encode("utf-8"))
        print(path.name, path.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
