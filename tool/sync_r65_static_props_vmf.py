# -*- coding: utf-8 -*-
"""第65b轮：把第64轮新增的 BSP 静态植被回写成 VMF prop_static。

以 maps/r64_bsp_backup 的静态 prop 为基线，当前 BSP 比基线多出来的
（模型+原点+角度）才写入 VMF，避免重复。只处理城市/地铁/迷宫/海岛。
"""
from __future__ import annotations

import argparse
import re
import shutil
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS = ROOT / "maps"
BACKUP_BSP = MAPS / "r64_bsp_backup"
BACKUP_VMF = MAPS / "r66_vmf_backup"

CITY = {"skyscraper_c1", "skyscraper_c2", "skyscraper_c3"}
METRO = {"metro_c1", "metro_c2", "metro_c3"}
MAZE = {"maze_alone", "maze_c2", "maze_c3"}
ISLAND = {"island_c1", "island_c2", "island_c3"}
WHEAT = {"wheat_c1", "wheat_c2", "wheat_c3"}
TARGETS = sorted(CITY | METRO | MAZE | ISLAND | WHEAT)


def bsp_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def prop_key(p):
    a = p.angles
    s = p.scaling
    sx = s.x if hasattr(s, "x") else float(s)
    return (
        p.model,
        round(p.origin.x, 2), round(p.origin.y, 2), round(p.origin.z, 2),
        round(a.pitch, 2), round(a.yaw, 2), round(a.roll, 2),
        round(sx, 3), int(p.skin),
    )


def entity_blocks(text: str):
    for m in re.finditer(r"(?m)^[ \t]*entity[ \t]*\n[ \t]*\{", text):
        start = m.start()
        brace = text.find("{", m.start(), m.end())
        depth = 0
        i = brace
        in_string = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_string = not in_string
            elif not in_string:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        yield start, i + 1, text[start:i + 1]
                        break
            i += 1


def get_val(block, key):
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    names = [args.only] if args.only else TARGETS
    BACKUP_VMF.mkdir(parents=True, exist_ok=True)

    for name in names:
        if name not in TARGETS:
            raise SystemExit(f"unsupported {name}")
        cur = BSP(bsp_path(name))
        bak = BSP(BACKUP_BSP / f"{name}.bsp")
        bak_keys = Counter(prop_key(p) for p in bak.props)
        cur_keys = Counter(prop_key(p) for p in cur.props)
        new_keys = list((cur_keys - bak_keys).elements())

        vmf_path = CAMPAIGN / f"{name}.vmf"
        text = vmf_path.read_text(encoding="utf-8", errors="ignore")
        existing = set()
        for _, _, block in entity_blocks(text):
            if get_val(block, "classname") != "prop_static":
                continue
            model = get_val(block, "model") or ""
            origin = get_val(block, "origin") or ""
            try:
                x, y, z = map(float, origin.split())
            except Exception:
                continue
            existing.add((model, round(x, 2), round(y, 2), round(z, 2)))

        ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
        nid = max(ids) + 1 if ids else 1
        blocks = []
        skipped = 0
        for key in new_keys:
            model, x, y, z, pitch, yaw, roll, scale, skin = key
            if (model, x, y, z) in existing:
                skipped += 1
                continue
            blocks.append(
                "entity\n{\n"
                f'\t"id" "{nid}"\n'
                '\t"classname" "prop_static"\n'
                f'\t"model" "{model}"\n'
                f'\t"origin" "{x:.2f} {y:.2f} {z:.2f}"\n'
                f'\t"angles" "{pitch:.2f} {yaw:.2f} {roll:.2f}"\n'
                f'\t"skin" "{skin}"\n'
                '\t"solid" "0"\n'
                '\t"disableshadows" "1"\n'
                '\t"fadescale" "1"\n'
                '\t"fademindist" "0"\n'
                '\t"fademaxdist" "0"\n'
                "}\n"
            )
            existing.add((model, x, y, z))
            nid += 1

        if not args.dry_run and blocks:
            bak_path = BACKUP_VMF / f"{name}.vmf"
            if not bak_path.exists():
                shutil.copy2(vmf_path, bak_path)
            insert_at = text.find("\ncameras\n")
            if insert_at < 0:
                insert_at = len(text)
            text = text[:insert_at] + "\n" + "".join(blocks) + "\n" + text[insert_at:]
            vmf_path.write_text(text, encoding="utf-8")
        print(f"{name}: new={len(new_keys)} written={len(blocks)} "
              f"duplicate_in_vmf={skipped} total_props={len(cur.props)}")


if __name__ == "__main__":
    main()
