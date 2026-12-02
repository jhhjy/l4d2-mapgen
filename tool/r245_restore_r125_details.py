# -*- coding: utf-8 -*-
"""R245：把旧 BSP 的 4 个 r125_detail_* 实体补回 metro_c1.vmf。

只补实体，不移动、不改位置/角度/模型/碰撞；使用唯一 ID 990200-990203，
避免与 r230 灯实体 990179 冲突。补后解析验证。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c1.vmf"
OUT = ROOT / "reports" / "r245_r125_detail_restore.json"

ENTITIES = [
    ("990200", "r125_detail_paper", "models/props/cs_militia/newspaperstack01.mdl", "-2575 3995 -746.3", "0 -20 0"),
    ("990201", "r125_detail_bucket", "models/props_debris/paintbucket01.mdl", "-2515 4055 -746.5", "0 0 0"),
    ("990202", "r125_detail_cup", "models/props_junk/garbage_coffeecup01a_fullsheet.mdl", "-2535 4000 -741.5", "0 70 0"),
    ("990203", "r125_detail_crate", "models/props_junk/plasticcrate01a.mdl", "-2565 3980 -735.8", "0 10 0"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    raw = VMF.read_bytes()
    text = raw.decode("utf-8")
    nl = "\r\n" if "\r\n" in text[:2000] else "\n"
    for _, target, _, _, _ in ENTITIES:
        if target in text:
            raise RuntimeError(f"VMF 已存在 {target}，拒绝重复补实体")

    blocks = []
    for ent_id, target, model, origin, angles in ENTITIES:
        blocks.append(
            nl.join([
                "entity",
                "{",
                f'"id" "{ent_id}"',
                '"classname" "prop_dynamic_override"',
                f'"targetname" "{target}"',
                f'"model" "{model}"',
                f'"origin" "{origin}"',
                f'"angles" "{angles}"',
                '"solid" "6"',
                '"spawnflags" "0"',
                "}",
            ])
        )
    new_text = text.rstrip() + nl + nl + (nl + nl).join(blocks) + nl
    VMF.write_bytes(new_text.encode("utf-8"))

    doc = vmf.VMF.parse(VMF)
    found = [str(ent["targetname"]) for ent in doc.entities if str(ent["targetname"]).startswith("r125_detail_")]
    if sorted(found) != sorted([row[1] for row in ENTITIES]):
        raise RuntimeError(f"补回后实体不符：{found}")

    audit = {
        "round": "R245",
        "map": "metro_c1",
        "change": "restore 4 old-BSP r125_detail entities into VMF before recompile",
        "vmf_before": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest().upper()},
        "vmf_after": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "restored_targetnames": found,
        "parsed_entities": len(doc.entities),
        "parsed_brushes": len(doc.brushes),
        "note": "旧 BSP 实体只有 classname/targetname/model/origin/angles/solid/spawnflags；未编造额外字段。",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
