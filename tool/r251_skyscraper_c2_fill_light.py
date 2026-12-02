# -*- coding: utf-8 -*-
"""R251：在检修台上方补一盏暖色填充光，解决西侧窄区 lightmap 过暗。

上一版灯头 220 亮度只让台面勉强可读；这里在台面东侧上方再加 800 亮度
点光，模拟屋顶作业区顶灯，保证踏步、台面、AC 与排风管都能看清。
只追加一个 light，不改几何。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
OUT = ROOT / "reports" / "r251_skyscraper_c2_fill_light.json"

FILL = {
    "classname": "light",
    "targetname": "r251_deck_fill",
    "origin": "-3088 -300 455",
    "_light": "255 242 220 800",
    "_lightHDR": "-1 -1 -1 1",
    "spawnflags": "0",
    "style": "0",
}


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block(ent_id: int, values: dict) -> str:
    """生成 entity 文本。"""
    lines = ["entity", "{", f'\t"id" "{ent_id}"']
    for k, v in values.items():
        lines.append(f'\t"{k}" "{v}"')
    lines += ["}", ""]
    return "\n".join(lines)


def main() -> int:
    """追加填充光并写审计。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    if '"targetname" "r251_deck_fill"' in src:
        raise RuntimeError("VMF 已含 r251_deck_fill，拒绝重复追加")
    tail = "" if src.endswith("\n") else "\n"
    tail += entity_block(990260, FILL)
    new_raw = (src + tail).encode("utf-8")
    VMF_PATH.write_bytes(new_raw)
    from srctools.vmf import VMF
    check = VMF.parse(VMF_PATH)
    fills = [e for e in check.entities if str(e.get("targetname", "")) == "r251_deck_fill"]
    if len(fills) != 1:
        raise RuntimeError("填充光数量异常")
    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "change": "additional warm fill light above deck east side",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": sha(raw),
        "new_sha256": sha(new_raw),
        "entities": len(list(check.entities)),
        "world_solids": len(check.brushes),
        "fill": FILL,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
