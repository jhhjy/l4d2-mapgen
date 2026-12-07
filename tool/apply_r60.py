# -*- coding: utf-8 -*-
"""第60轮：把麦田三章从“整齐麦墙”继续推向参考片的荒废农田。

本轮的三个明确动作：
1. 删除第59轮的干草垛和轮胎堆。实拍已确认 b_sedge 底部的粉色大片就是
   hay_bail_stack 的透明贴图/过曝，不是地图本身出错；
2. 用混凝土碎块、断头混凝土挡墙、锈色护栏替换，补参考片里的“硬废墟”；
3. 保留第59轮验证有效的枯树、电线杆、谷架、拖拉机，并统一改为 r60 前缀。

全部是 prop_dynamic + solid=0：只改 ENTITIES lump，不重烘 lightmap，
不挡路、不改 nav，三章的位置保持一致。
"""
from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
NAMES = ["wheat_c1", "wheat_c2", "wheat_c3"]
SKY = "sky_l4d_c1_1_hdr"
FOG = {
    "fogcolor": "205 190 164",
    "fogcolor2": "205 190 164",
    "fogstart": "1800",
    "fogend": "8000",
    "fogmaxdensity": "0.85",
}

# 字段：模型, x, y, z, yaw, scale, rendercolor
# z 已按模型 hull_min.z 抬高，保证模型底部贴地而不是陷进地面。
PROPS = [
    # ---- 保留的竖向剪影 ----
    ("models/props_foliage/old_tree01.mdl", 2350, 5200, 524, 25, 1.10, ""),
    ("models/props_foliage/old_tree01.mdl", 4920, 4560, 524, 300, 1.05, ""),
    ("models/props_foliage/old_tree01.mdl", -6100, -2350, 524, 120, 1.08, ""),
    ("models/props_urban/telephone_pole001.mdl", 1650, 4280, 524, 8, 1.00, ""),
    ("models/props_urban/telephone_pole001.mdl", 4820, 6300, 524, 172, 0.95, ""),
    ("models/props_urban/telephone_pole001.mdl", -6080, -3480, 524, 92, 0.98, ""),
    ("models/props_fairgrounds/barn_truss_01.mdl", 2150, 5850, 526, 2, 0.92, ""),
    ("models/props_vehicles/tractor01.mdl", 1980, 5950, 529, 160, 0.95, "115 98 82"),

    # ---- 北田南缘（c_nedge 机位正前方）----
    ("models/props_debris/concrete_debris256barricade001a.mdl", 2590, 4310, 547, 18, 1.00, "198 193 183"),
    ("models/props_debris/concrete_debris256pile001a.mdl", 3160, 4385, 545, 35, 1.00, "198 193 183"),
    ("models/props_debris/concrete_chunk01c.mdl", 2900, 4280, 534, 80, 1.55, "205 200 190"),
    ("models/props_urban/guardrail001_256.mdl", 2850, 4235, 543, 4, 1.00, "118 94 76"),

    # ---- 西田南缘（b_sedge 机位正前方，替换原来的干草垛）----
    ("models/props_debris/concrete_debris256pile001a.mdl", -5920, -3950, 545, 15, 1.00, "198 193 183"),
    ("models/props_debris/concrete_debris256barricade001a.mdl", -5410, -3990, 547, -20, 1.00, "198 193 183"),
    ("models/props_debris/concrete_chunk07a.mdl", -5660, -3880, 543, 45, 1.75, "208 203 193"),
    ("models/props_urban/guardrail001_256.mdl", -5580, -4070, 543, 2, 1.00, "118 94 76"),

    # ---- 西田北缘（c_fieldW 机位正前方）----
    ("models/props_debris/concrete_debris128pile001a.mdl", -5850, -2030, 540, 30, 1.30, "198 193 183"),
    ("models/props_debris/concrete_chunk01c.mdl", -5320, -1980, 533, 10, 1.45, "205 200 190"),
    ("models/props_urban/guardrail001_256.mdl", -5570, -1930, 543, 0, 1.00, "118 94 76"),

    # ---- 东侧远处田块（a_road 方向）----
    ("models/props_vehicles/cara_95sedan_wrecked.mdl", 2350, -1350, 531, 32, 1.00, "125 108 96"),
    ("models/props_debris/concrete_debris128pile001b.mdl", 2100, -1450, 533, 70, 1.00, "198 193 183"),
    ("models/props_debris/concrete_debris256barricade001a.mdl", 2900, -1500, 547, 85, 1.00, "198 193 183"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def strip_vmf_blocks(text: str, prefix: str) -> str:
    """删除 VMF 顶层 entity 块中含指定 targetname 前缀的块。"""
    out = []
    pos = 0
    pat = re.compile(r"(?m)^entity\s*\{")
    while True:
        m = pat.search(text, pos)
        if not m:
            out.append(text[pos:])
            break
        start = m.start()
        brace = text.find("{", m.start())
        depth = 0
        i = brace
        while i < len(text):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
        end = i
        block = text[start:end]
        if f'"targetname" "{prefix}' not in block:
            out.append(text[pos:end])
        pos = end
    return "".join(out)


def vmf_block(e: dict) -> str:
    lines = ["entity", "{"]
    for key in ("id", "classname", "targetname", "model", "origin", "angles",
                "modelscale", "solid", "skin", "rendercolor", "fademaxdist"):
        if key in e and e[key] != "":
            lines.append(f'\t"{key}" "{e[key]}"')
    lines.append("}")
    return "\n".join(lines)


def edit_vmf(path: Path, blocks: list[dict]) -> None:
    text = path.read_text(encoding="utf-8", errors="ignore")
    text = re.sub(r'("skyname"\s*")[^"]+(")', r'\g<1>' + SKY + r'\g<2>', text)
    for key, val in FOG.items():
        text = re.sub(r'("' + re.escape(key) + r'"\s*")[^"]*(")', r'\g<1>' + val + r'\g<2>', text)
    text = strip_vmf_blocks(text, "og_r59_clutter_").rstrip() + "\n\n"
    text = strip_vmf_blocks(text, "og_r60_clutter_").rstrip() + "\n\n"
    text += "\n\n".join(vmf_block(b) for b in blocks) + "\n"
    if text.count("{") != text.count("}"):
        raise RuntimeError(f"{path.name}: VMF braces unbalanced")
    path.write_text(text, encoding="utf-8")
    for b in blocks:
        if f'"targetname" "{b["targetname"]}"' not in text:
            raise RuntimeError(f"{path.name}: missing {b['targetname']}")


def edit_bsp(name: str) -> list[dict]:
    path = MAPS / f"{name}.bsp"
    bak = path.with_suffix(".bsp.bak-r60")
    if not bak.exists():
        shutil.copy2(path, bak)
    bsp = BSP(path)
    bsp.ents.spawn["skyname"] = SKY
    # 删掉上一轮所有 r59 杂物，避免重复叠加
    bsp.ents.entities = [e for e in bsp.ents.entities
                         if not str(e.get("targetname", "")).startswith(("og_r59_clutter_", "og_r60_clutter_"))]
    ids = [int(e["id"]) for e in bsp.ents.entities if str(e.get("id", "")).isdigit()]
    base = max(ids) + 100 if ids else 900000
    blocks = []
    for i, (model, x, y, z, yaw, scale, tint) in enumerate(PROPS):
        data = {
            "id": str(base + i),
            "classname": "prop_dynamic",
            "targetname": f"og_r60_clutter_{name}_{i:03d}",
            "model": model,
            "origin": f"{x} {y} {z}",
            "angles": f"0 {yaw} 0",
            "modelscale": f"{scale:.2f}",
            "solid": "0",
            "skin": "0",
            "fademaxdist": "3200",
        }
        if tint:
            data["rendercolor"] = tint
        bsp.ents.entities.append(Entity(bsp.ents, data))
        blocks.append(data)
    for e in bsp.ents.entities:
        if e["classname"] == "env_fog_controller":
            for k, v in FOG.items():
                e[k] = v
    bsp.save(str(path))
    shutil.copy2(path, CAMPAIGN / f"{name}.bsp")
    print(f"{name}: props={len(PROPS)}, BSP={path.stat().st_size} B, sha={sha(path)[:16]}")
    return blocks


def main() -> int:
    for name in NAMES:
        vmf = CAMPAIGN / f"{name}.vmf"
        bak = vmf.with_suffix(".vmf.bak-r60")
        if not bak.exists():
            shutil.copy2(vmf, bak)
        blocks = edit_bsp(name)
        edit_vmf(vmf, blocks)
        bsp = BSP(MAPS / f"{name}.bsp")
        bn = sum(1 for e in bsp.ents.entities if str(e.get("targetname", "")).startswith("og_r60_clutter_"))
        vn = (CAMPAIGN / f"{name}.vmf").read_text(encoding="utf-8", errors="ignore").count('"targetname" "og_r60_clutter_')
        old = sum(1 for e in bsp.ents.entities if str(e.get("targetname", "")).startswith(("og_r59_clutter_",)))
        print(f"{name}: VMF={vn} BSP={bn} old_r59={old}")
        if bn != vn or old != 0:
            raise RuntimeError(f"{name}: clutter mismatch {vn}/{bn}, old={old}")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
