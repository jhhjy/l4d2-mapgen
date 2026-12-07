# -*- coding: utf-8 -*-
"""
r443_align_nav.py —— 把 maze / cruise / skyisle 共 9 张现役图的 .nav 头
bsp_size 对齐到本轮新编 BSP。

复用 r438_align_nav.align_one：只写 offset 12 的 4 字节，其余字节不动，
改前自动备份到 D:\\L4D2_Work\\R438_nav_backup（同名只备份一次）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from r438_align_nav import align_one  # noqa: E402

GEN = Path(r"D:\L4D2_Work\ALL15_gen")
OUT = Path(r"D:\L4D2_Work\R443_stage\r443_nav_align.json")

# 三类现役图：目录名 + 基名
BASES = [
    ("maze", "all15_maze_r392full"),
    ("cruise", "all15_cruise_r354full"),
    ("skyisle", "all15_skyisle_r354full"),
]


def main() -> int:
    rows = []
    for t, base in BASES:
        for i in (1, 2, 3):
            bsp = GEN / t / f"{base}_c{i}.bsp"
            nav = GEN / t / f"{base}_c{i}.nav"
            if not bsp.exists():
                rows.append({"map": bsp.stem, "reason": "BSP 缺失", "changed": False})
                continue
            rows.append(align_one(bsp, nav))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"round": "R443", "items": rows}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    changed = sum(1 for r in rows if r.get("changed"))
    # 只有「缺失 / 头校验失败」才算异常；『已一致』与『bsp_size 已对齐』都是正常结果
    ok_reasons = ("已一致", "bsp_size 已对齐")
    bad = [r for r in rows if r.get("reason") and r.get("reason") not in ok_reasons]
    for r in rows:
        print("%-28s bsp=%-10s old=%-10s changed=%s %s" % (
            r.get("map"), r.get("bsp"), r.get("old_bsp_size"), r.get("changed"), r.get("reason", "")))
    print(f"##ALIGN|total={len(rows)} changed={changed} abnormal={len(bad)}")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
