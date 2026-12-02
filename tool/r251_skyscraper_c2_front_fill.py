# -*- coding: utf-8 -*-
"""R251：在检修台正面北侧补一盏暖色洗墙光，照亮台侧/踏步立面。

上一版填充光在台面上方，台面亮但朝北的立面全黑。这里在台前 46 单位、
离地 54 单位处补 600 亮度点光，模拟作业区泛光灯，把踏步与台侧材质照出来。
只追加一个 light，不改几何。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
OUT = ROOT / "reports" / "r251_skyscraper_c2_front_fill.json"

FILL = {
    "classname": "light",
    "targetname": "r251_deck_front_fill",
    "origin": "-3100 -190 430",
    "_light": "255 236 210 600",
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
    """追加正面洗墙光并写审计。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    if '"targetname" "r251_deck_front_fill"' in src:
        raise RuntimeError("VMF 已含 r251_deck_front_fill，拒绝重复追加")
    tail = "" if src.endswith("\n") else "\n"
    tail += entity_block(990261, FILL)
    new_raw = (src + tail).encode("utf-8")
    VMF_PATH.write_bytes(new_raw)
    from srctools.vmf import VMF
    check = VMF.parse(VMF_PATH)
    lights = [e for e in check.entities if str(e.get("targetname", "")) == "r251_deck_front_fill"]
    if len(lights) != 1:
        raise RuntimeError("正面洗墙光数量异常")
    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "change": "front-side warm wash light to reveal deck/steps faces",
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
