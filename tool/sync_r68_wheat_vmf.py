# -*- coding: utf-8 -*-
"""第68轮：把麦田三图 BSP 中缺失的 prop_static 全量补回 VMF。

之前的 sync 脚本只补“相对 r64 基线新增”的道具，而麦田 VMF
从未参与回写，所以 BSP 里的 662 条变体麦子/杂草一直是缺的。
本脚本按 BSP 当前全部静态道具与 VMF 现有道具逐条比对，缺则补。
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
BACKUP_VMF = ROOT / "maps" / "r68_wheat_vmf_backup"
MAPS = ["wheat_c1", "wheat_c2", "wheat_c3"]


def entity_blocks(text: str):
    for m in re.finditer(r"(?m)^[ \t]*entity[ \t]*\n[ \t]*\{", text):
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
                        yield m.start(), i + 1, text[m.start():i + 1]
                        break
            i += 1


def get_val(block: str, key: str):
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    BACKUP_VMF.mkdir(parents=True, exist_ok=True)

    for name in MAPS:
        bsp = BSP(CAMPAIGN / f"{name}.bsp")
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

        new_props = []
        for p in bsp.props:
            x, y, z = round(p.origin.x, 2), round(p.origin.y, 2), round(p.origin.z, 2)
            key = (p.model, x, y, z)
            if key in existing:
                continue
            existing.add(key)
            new_props.append(p)

        ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
        nid = max(ids) + 1 if ids else 1
        blocks = []
        for p in new_props:
            blocks.append(
                "entity\n{\n"
                f'\t"id" "{nid}"\n'
                '\t"classname" "prop_static"\n'
                f'\t"model" "{p.model}"\n'
                f'\t"origin" "{p.origin.x:.2f} {p.origin.y:.2f} {p.origin.z:.2f}"\n'
                f'\t"angles" "{p.angles.pitch:.2f} {p.angles.yaw:.2f} {p.angles.roll:.2f}"\n'
                f'\t"skin" "{int(p.skin)}"\n'
                '\t"solid" "0"\n'
                '\t"disableshadows" "1"\n'
                '\t"fadescale" "1"\n'
                '\t"fademindist" "0"\n'
                '\t"fademaxdist" "0"\n'
                "}\n"
            )
            nid += 1

        if not args.dry_run and blocks:
            shutil.copy2(vmf_path, BACKUP_VMF / f"{name}.vmf")
            insert_at = text.find("\ncameras\n")
            if insert_at < 0:
                insert_at = len(text)
            text = text[:insert_at] + "\n" + "".join(blocks) + "\n" + text[insert_at:]
            vmf_path.write_text(text, encoding="utf-8")
        print(f"{name}: bsp_props={len(bsp.props)} new={len(new_props)} written={len(blocks)}")


if __name__ == "__main__":
    main()
