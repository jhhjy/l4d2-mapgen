# -*- coding: utf-8 -*-
"""
r436_symbol_scan.py —— 机械通读：把源码里的实体类与 ConVar 全量抽成索引

目的：
  FGD 只是 Hammer 的编辑界面定义，不等于引擎实体全集。
  引擎真正认的 classname 来自 LINK_ENTITY_TO_CLASS 宏。
  本脚本扫描 game/server、game/shared、game/client，抽出：
    - 实体类名 -> 首次出现的文件
    - ConVar 名 -> 默认值（用于查任何“这个 cvar 默认多少”）
  输出 JSON，供 VMF 校验与后续检索使用。

用法：
  python r436_symbol_scan.py --root <源码根> --out <json>
"""
import argparse
import json
import os
import re

LINK_RE = re.compile(r'LINK_ENTITY_TO_CLASS\s*\(\s*([A-Za-z0-9_]+)\s*,')
CONVAR_RE = re.compile(r'ConVar\s+\w+\s*\(\s*"([^"]+)"\s*,\s*"([^"]*)"')


def walk(root):
    for dirpath, _, files in os.walk(root):
        for f in files:
            if f.endswith((".cpp", ".h")):
                yield os.path.join(dirpath, f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    subroots = ["game/server", "game/shared", "game/client"]
    ents, convars = {}, {}
    files = 0
    for sr in subroots:
        base = os.path.join(a.root, sr)
        if not os.path.isdir(base):
            continue
        for p in walk(base):
            files += 1
            txt = open(p, "r", encoding="utf-8", errors="replace").read()
            for m in LINK_RE.finditer(txt):
                name = m.group(1)
                if name not in ents:
                    ents[name] = os.path.relpath(p, a.root).replace("\\", "/")
            for m in CONVAR_RE.finditer(txt):
                n, d = m.group(1), m.group(2)
                if n not in convars:
                    convars[n] = {"default": d, "file": os.path.relpath(p, a.root).replace("\\", "/")}

    out = {"source_files_scanned": files, "entity_classes": len(ents),
           "convars": len(convars), "entities": ents, "convar_index": convars}
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("扫描文件 %d，实体类 %d，ConVar %d" % (files, len(ents), len(convars)))
    print("写：", a.out)


if __name__ == "__main__":
    main()
