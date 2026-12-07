# -*- coding: utf-8 -*-
"""r450_button_pos.py —— 打印 elevator_0 各按钮/控制器的坐标与所用输出。

用途：护栏要留登乘口，必须先确认呼叫按钮在哪一侧。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from r450_car_audit import blocks  # noqa: E402

ORIGIN_RE = re.compile(r'"origin" "([^"]+)"')
NAME_RE = re.compile(r'"targetname" "([^"]+)"')
OUT_RE = re.compile(r'"On\w+" "([^"]+)"')


def main() -> int:
    """列出 elevator_0 相关按钮实体的名字、origin 与输出。"""
    text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="ignore")
    for a, b in blocks(text, "entity"):
        chunk = text[a:b]
        m = NAME_RE.search(chunk)
        if not m or not m.group(1).startswith("elevator_0"):
            continue
        o = ORIGIN_RE.search(chunk)
        outs = OUT_RE.findall(chunk)
        print(f"{m.group(1):28s} origin={o.group(1) if o else '-':30s} outputs={outs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
