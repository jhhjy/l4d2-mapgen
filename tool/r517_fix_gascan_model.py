"""R517：给 maze 三关的 weapon_gascan 补 model 键（修 CModelLoader::FindModel: NULL name）。

背景：`bsp_ent_model_audit.py` 实测 maze c1/c2/c3 各 3 个 weapon_gascan 没有 model 键
（c1 412/482/522 实体里 missing_model=3）。L4D2 加载时对其调用 SetModel(空) →
engine 走 FindModel(NULL name) → 直接弹 Engine Error 退图，这正是之前 maze_c2 进图崩的形态。

时间线备注：这类空 model 在"冒烟 PASS"的那几次没必现（武器实体的模型解析时机与
是否被玩家触及有关），所以不能因为冒烟过了就当没病。

用法：
  py -3 tool\r517_fix_gascan_model.py --apply           # 默认修 maze 三关
  py -3 tool\r517_fix_gascan_model.py --dry
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

VMF_DIR = Path(r"D:\L4D2_Work\_r511\build_final\maze")
MODEL = "models/props_junk/gascan001a.mdl"   # 已在 pak01_dir.vpk 内核实存在
BAK = ".r517bak_beforegascan"


def patch(text):
    """在每个没有 model 键的 weapon_gascan 实体块里插入 model 行。"""
    fixed = 0
    out = []
    pos = 0
    for m in re.finditer(r"entity\s*\{[^}]*\}", text):
        blk = m.group(0)
        if '"classname" "weapon_gascan"' in blk and '"model"' not in blk:
            new_blk = blk.replace(
                '"classname" "weapon_gascan"',
                '"classname" "weapon_gascan"\n\t"model" "%s"' % MODEL,
                1,
            )
            out.append(text[pos:m.start()])
            out.append(new_blk)
            pos = m.end()
            fixed += 1
    out.append(text[pos:])
    return "".join(out), fixed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    apply = a.apply and not a.dry
    total = 0
    for p in sorted(VMF_DIR.glob("*.vmf")):
        t = p.read_text(encoding="utf-8", errors="replace")
        new_t, n = patch(t)
        print(f"{'改' if n else '  '} {p.name:28s} 补 model {n} 处")
        if n and apply:
            bak = p.with_suffix(p.suffix + BAK)
            if not bak.exists():
                shutil.copy2(p, bak)
            p.write_text(new_t, encoding="utf-8")
        total += n
    print(f"\n合计 {'已落盘' if apply else '预演'} {total} 处")
    return 0


if __name__ == "__main__":
    sys.exit(main())
