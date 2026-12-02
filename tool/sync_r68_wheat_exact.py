# -*- coding: utf-8 -*-
"""第68轮：麦田三图 prop_static 按 BSP 精确重建。

VMF 里有 427 条 BSP 已经不存在的旧道具，同时缺少 1089 条
v2/v3/v4 麦子和杂草。直接清空 VMF 的 prop_static，再按当前 BSP
逐条生成，保证编译后与 BSP 完全一致。
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r68_wheat_vmf_backup"
MAPS = ["wheat_c1", "wheat_c2", "wheat_c3"]


def entity_spans(text: str):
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
    BACKUP.mkdir(parents=True, exist_ok=True)

    for name in MAPS:
        bsp = BSP(CAMPAIGN / f"{name}.bsp")
        vmf_path = CAMPAIGN / f"{name}.vmf"
        text = vmf_path.read_text(encoding="utf-8", errors="ignore")

        static_spans = []
        for start, end, block in entity_spans(text):
            if get_val(block, "classname") == "prop_static":
                static_spans.append((start, end))
        for start, end in reversed(static_spans):
            text = text[:start] + text[end:]

        ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
        nid = max(ids) + 1 if ids else 1
        blocks = []
        for p in bsp.props:
            scale = p.scaling.x if hasattr(p.scaling, "x") else float(p.scaling)
            block = (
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
            )
            if abs(scale - 1.0) > 0.001:
                block += f'\t"uniformscale" "{scale:.3f}"\n'
            block += "}\n"
            blocks.append(block)
            nid += 1

        if not args.dry_run:
            shutil.copy2(vmf_path, BACKUP / f"{name}.vmf")
            insert_at = text.find("\ncameras\n")
            if insert_at < 0:
                insert_at = len(text)
            text = text[:insert_at] + "\n" + "".join(blocks) + "\n" + text[insert_at:]
            vmf_path.write_text(text, encoding="utf-8")
        print(f"{name}: removed_static={len(static_spans)} added={len(blocks)} bsp_props={len(bsp.props)}")


if __name__ == "__main__":
    main()
