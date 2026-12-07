# -*- coding: utf-8 -*-
"""第59轮：麦田三章参考片视觉对齐（天空/近雾/荒废剪影）。

改动：
1. 天空盒 predawn02 -> c1_1（Dead Center 白昼），去掉粉橙黄昏感；
2. 雾色改为更中性的 205 190 164，fogstart/end 1800/8000，保留远景空气感；
3. 田块外围加 10 个荒废剪影：枯树、电线杆、废弃谷架、拖拉机、草垛、轮胎堆。
   全部 prop_dynamic、solid=0，不挡路、不改 nav。

流程：只改 BSP 实体 lump + VMF 文本，不重烘 lightmap；改完后由 repack 脚本重打 VPK。
"""
from __future__ import annotations

import hashlib
import re
import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
NAMES = ["wheat_c1", "wheat_c2", "wheat_c3"]
Z = 523.0
SKY = "sky_l4d_c1_1_hdr"
FOG = {
    "fogcolor": "205 190 164",
    "fogcolor2": "205 190 164",
    "fogstart": "1800",
    "fogend": "8000",
    "fogmaxdensity": "0.85",
}
PROPS = [
    # 北田：左侧近景枯树 + 右侧远树 + 电线杆
    ("models/props_foliage/old_tree01.mdl", 2350, 5200, Z, 25, 1.10),
    ("models/props_foliage/old_tree01.mdl", 4920, 4560, Z, 300, 1.05),
    ("models/props_urban/telephone_pole001.mdl", 1650, 4280, Z, 8, 1.00),
    ("models/props_urban/telephone_pole001.mdl", 4820, 6300, Z, 172, 0.95),
    # 西田：北侧枯树 + 电线杆 + 草垛
    ("models/props_foliage/old_tree01.mdl", -6100, -2350, Z, 120, 1.08),
    ("models/props_urban/telephone_pole001.mdl", -6080, -3480, Z, 92, 0.98),
    ("models/props/de_inferno/hay_bail_stack.mdl", -5350, -3880, Z, 100, 1.00),
    # 中田/远景：废弃谷架、拖拉机、轮胎堆
    ("models/props_fairgrounds/barn_truss_01.mdl", 2150, 5850, Z, 2, 0.92),
    ("models/props_vehicles/tractor01.mdl", 1980, 5950, Z, 160, 0.95),
    ("models/props_de_prodigy/tirestack3.mdl", 1180, -3350, Z, 20, 0.95),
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
                "modelscale", "solid", "skin", "fademaxdist"):
        if key in e:
            lines.append(f'\t"{key}" "{e[key]}"')
    lines.append("}")
    return "\n".join(lines)


def edit_vmf(path: Path, blocks: list[dict]) -> None:
    text = path.read_text(encoding="utf-8", errors="ignore")
    text = re.sub(r'("skyname"\s*")[^"]+(")', r'\g<1>' + SKY + r'\g<2>', text)
    for key, val in FOG.items():
        text = re.sub(r'("' + re.escape(key) + r'"\s*")[^"]*(")', r'\g<1>' + val + r'\g<2>', text)
    text = strip_vmf_blocks(text, "og_r59_clutter_").rstrip() + "\n\n"
    text += "\n\n".join(vmf_block(b) for b in blocks) + "\n"
    if text.count("{") != text.count("}"):
        raise RuntimeError(f"{path.name}: VMF braces unbalanced")
    path.write_text(text, encoding="utf-8")
    for b in blocks:
        if f'"targetname" "{b["targetname"]}"' not in text:
            raise RuntimeError(f"{path.name}: missing {b['targetname']}")


def edit_bsp(name: str) -> list[dict]:
    path = MAPS / f"{name}.bsp"
    bak = path.with_suffix(".bsp.bak-r59")
    if not bak.exists():
        shutil.copy2(path, bak)
    bsp = BSP(path)
    old_sky = bsp.ents.spawn.get("skyname", "")
    bsp.ents.spawn["skyname"] = SKY
    # 删旧 r59，保证重复运行不叠加
    bsp.ents.entities = [e for e in bsp.ents.entities
                         if not str(e.get("targetname", "")).startswith("og_r59_clutter_")]
    ids = [int(e["id"]) for e in bsp.ents.entities if str(e.get("id", "")).isdigit()]
    base = max(ids) + 100 if ids else 900000
    blocks = []
    for i, (model, x, y, z, yaw, scale) in enumerate(PROPS):
        data = {
            "id": str(base + i),
            "classname": "prop_dynamic",
            "targetname": f"og_r59_clutter_{name}_{i:03d}",
            "model": model,
            "origin": f"{x} {y} {z}",
            "angles": f"0 {yaw} 0",
            "modelscale": f"{scale:.2f}",
            "solid": "0",
            "skin": "0",
            "fademaxdist": "2800",
        }
        bsp.ents.entities.append(Entity(bsp.ents, data))
        blocks.append(data)
    for e in bsp.ents.entities:
        if e["classname"] == "env_fog_controller":
            for k, v in FOG.items():
                e[k] = v
    bsp.save(str(path))
    shutil.copy2(path, CAMPAIGN / f"{name}.bsp")
    print(f"{name}: sky {old_sky} -> {SKY}, props={len(PROPS)}, BSP={path.stat().st_size} B")
    return blocks


def main() -> int:
    for name in NAMES:
        vmf = CAMPAIGN / f"{name}.vmf"
        bak = vmf.with_suffix(".vmf.bak-r59")
        if not bak.exists():
            shutil.copy2(vmf, bak)
        blocks = edit_bsp(name)
        edit_vmf(vmf, blocks)
        # 校验 VMF / BSP targetname 数一致
        bsp = BSP(MAPS / f"{name}.bsp")
        bn = sum(1 for e in bsp.ents.entities if str(e.get("targetname", "")).startswith("og_r59_clutter_"))
        vn = (CAMPAIGN / f"{name}.vmf").read_text(encoding="utf-8", errors="ignore").count('"targetname" "og_r59_clutter_')
        print(f"{name}: VMF={vn} BSP={bn} targetnames")
        if bn != vn:
            raise RuntimeError(f"{name}: VMF/BSP mismatch {vn}/{bn}")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
