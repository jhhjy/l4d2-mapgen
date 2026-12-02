# -*- coding: utf-8 -*-
"""R276：把误插到 R274 与 R275 之间的 R276 段移到 state 文件末尾。

按字节行操作，保留原换行，不重排其它内容。
"""
from __future__ import annotations

from pathlib import Path

STATE = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r88_autopilot_state.md")


def main() -> int:
    """移动 R276 段并打印前后行数。"""
    raw = STATE.read_bytes()
    lines = raw.split(b"\n")
    start = next(i for i, ln in enumerate(lines) if ln.startswith("## R276".encode()))
    if start > 0 and not lines[start - 1].strip():
        start -= 1
    end = next(i for i, ln in enumerate(lines) if i > start and ln.startswith("## R275".encode()))
    if end > 0 and not lines[end - 1].strip():
        end -= 1
    block = lines[start:end]
    before = len(lines)
    del lines[start:end]
    while lines and not lines[-1].strip():
        lines.pop()
    lines.append(b"")
    lines.extend(block)
    lines.append(b"")
    STATE.write_bytes(b"\n".join(lines))
    print(f"lines {before} -> {len(lines)}; moved {len(block)} lines")
    print("first:", block[0].decode("utf-8", "replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
