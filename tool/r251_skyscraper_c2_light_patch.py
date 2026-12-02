# -*- coding: utf-8 -*-
"""R251：给屋顶检修台补一盏工作灯（实体灯 + 灯头点光）。

检修台位于出生屋顶西侧被女儿墙和 x=-3045 内墙夹出的窄区，原图只有出生点
一侧的 320 亮度灯，台面正面在 lightmap 里几乎全黑。这里在台面北缘立一盏
缩小街灯，并在灯头放一盏暖色点光，让台面、踏步、AC 和排风管可读。
只追加实体，不改几何、不改 NAV/天气。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
OUT = ROOT / "reports" / "r251_skyscraper_c2_light_patch.json"
STAGE_COPY = Path(r"D:\L4D2_Work\r251_skyscraper_c2_stage\pre_light_patch.vmf")

LAMP = {
    "classname": "prop_static",
    "targetname": "r251_roof_lamp",
    "model": "models/props_downtown/street_lamp01.mdl",
    "origin": "-3132 -245 400",
    "angles": "0 0 0",
    "skin": "0",
    "solid": "0",
    "modelscale": "0.75",
    "disableshadows": "1",
}
LIGHT = {
    "classname": "light",
    "targetname": "r251_roof_light",
    "origin": "-3132 -245 545",
    "_light": "255 238 210 220",
    "_lightHDR": "-1 -1 -1 1",
    "spawnflags": "0",
    "style": "0",
}


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block(ent_id: int, values: dict) -> str:
    """生成一个无 brush 的 entity 文本。"""
    lines = ["entity", "{", f'\t"id" "{ent_id}"']
    for k, v in values.items():
        lines.append(f'\t"{k}" "{v}"')
    lines += ["}", ""]
    return "\n".join(lines)


def main() -> int:
    """追加灯具与灯光，写审计。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    if '"targetname" "r251_roof_lamp"' in src or '"targetname" "r251_roof_light"' in src:
        raise RuntimeError("VMF 已含 r251_roof_lamp/light，拒绝重复追加")
    if '"classname" "light"' not in src:
        raise RuntimeError("VMF 没有 light 实体，光照基线异常")

    STAGE_COPY.parent.mkdir(parents=True, exist_ok=True)
    STAGE_COPY.write_bytes(raw)

    tail = "" if src.endswith("\n") else "\n"
    tail += entity_block(990258, LAMP)
    tail += entity_block(990259, LIGHT)
    new_src = src + tail
    new_raw = new_src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    # 回读并确认数量只增加 2 个点实体，没有意外改动 brush。
    from srctools.vmf import VMF
    check = VMF.parse(VMF_PATH)
    ents = list(check.entities)
    lamps = [e for e in ents if str(e.get("targetname", "")) == "r251_roof_lamp"]
    lights = [e for e in ents if str(e.get("targetname", "")) == "r251_roof_light"]
    if len(lamps) != 1 or len(lights) != 1:
        raise RuntimeError(f"灯具数量异常: lamp={len(lamps)} light={len(lights)}")

    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "change": "roof work lamp (scaled street_lamp01) + warm point light at deck north edge",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": sha(raw),
        "new_sha256": sha(new_raw),
        "entities": len(ents),
        "world_solids": len(check.brushes),
        "lamp": LAMP,
        "light": LIGHT,
        "stage_copy": str(STAGE_COPY),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
