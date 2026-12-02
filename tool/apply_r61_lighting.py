# -*- coding: utf-8 -*-
"""第61轮：保留第60轮高精度光照，做去橙/提亮重映射，并替换天空/雾/太阳实体。

为什么不用新编译的 BSP：
- vbsp + vrad 重编后 lightmap 大量为 0（黑），且光照采样数只有旧 BSP 的 1/3；
- 第60轮 BSP 的 lightmap 更细，直接改颜色比重新烘焙更稳。

处理：
1. 从 maps/wheat_cN.bsp.bak-r60 恢复；
2. LIGHTING / LIGHTING_HDR 每个 luxel 的 RGB 做通道增益：
   R*0.99+10, G*1.16+10, B*1.50+14，保留 style 字节；
3. 改 light_environment / env_fog_controller / env_sun / worldspawn；
4. 护栏 rendercolor 从 118 94 76 提到 235 225 210。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
BLACK = MAPS / "r61_compiled_black"
OUT = MAPS / "r61_apply.json"

NAMES = ("wheat_c1", "wheat_c2", "wheat_c3")
SKY = "sky_r61_pale2_hdr"
LIGHT = "255 242 214 180"
AMBIENT = "82 84 77 30"
FOG = {
    "fogcolor": "226 219 199",
    "fogcolor2": "226 219 199",
    "fogstart": "1200",
    "fogend": "6500",
    "fogmaxdensity": "0.90",
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def remap_lighting(data: bytes) -> bytes:
    arr = np.frombuffer(data, dtype=np.uint8).reshape(-1, 4).astype(np.float32)
    rgb = arr[:, :3]
    rgb[:, 0] = rgb[:, 0] * 0.99 + 10.0
    rgb[:, 1] = rgb[:, 1] * 1.16 + 10.0
    rgb[:, 2] = rgb[:, 2] * 1.50 + 14.0
    arr[:, :3] = np.clip(rgb, 0, 255)
    return arr.astype(np.uint8).tobytes()


def patch_entities(bsp: BSP) -> dict:
    bsp.ents.spawn["skyname"] = SKY
    counts = {
        "light_environment": 0,
        "env_fog_controller": 0,
        "env_sun": 0,
        "guardrail": 0,
        "tonemap": 0,
        "logic_auto": 0,
    }

    for e in bsp.ents.entities:
        cls = str(e.get("classname", ""))
        if cls == "light_environment":
            e["_ambient"] = AMBIENT
            e["_ambientHDR"] = AMBIENT
            e["_light"] = LIGHT
            e["_lightHDR"] = LIGHT
            e["pitch"] = "-24"
            counts["light_environment"] += 1
        elif cls == "env_fog_controller":
            for k, v in FOG.items():
                e[k] = v
            counts["env_fog_controller"] += 1
        elif cls == "env_sun":
            e["suncolor"] = "245 236 214"
            e["overlaysize"] = "32"
            e["size"] = "16"
            e["pitch"] = "-24"
            counts["env_sun"] += 1
        elif str(e.get("model", "")).endswith("guardrail001_256.mdl"):
            e["rendercolor"] = "235 225 210"
            counts["guardrail"] += 1
        elif cls == "env_tonemap_controller":
            # 统一给自动曝光一个名称，供 logic_auto 在地图载入时抬曝光。
            e["targetname"] = "tonemap_global"
            counts["tonemap"] += 1
        elif cls == "logic_auto":
            # 第61b：抬自动曝光下限/上限，抵消苍白天空导致的整体压暗。
            # 数值 1.15/1.9 来自实机 F11 的 ent_fire 对比：1.0 偏暗，1.3 过曝。
            e["OnMapSpawn"] = "tonemap_global,SetAutoExposureMin,1.15,0,-1"
            e["OnMapSpawn#1"] = "tonemap_global,SetAutoExposureMax,1.9,0,-1"
            counts["logic_auto"] += 1

    return counts


def main() -> int:
    BLACK.mkdir(parents=True, exist_ok=True)
    result = {}
    for name in NAMES:
        src = MAPS / f"{name}.bsp"
        bak = MAPS / "r60_final_extracted" / f"{name}.bsp"
        if not bak.exists():
            raise FileNotFoundError(bak)

        # 把编译出的黑光照 BSP 留一份证据；已经存过就不再覆盖。
        black_copy = BLACK / f"{name}.bsp"
        if src.exists() and not black_copy.exists() and sha(src) != sha(bak):
            shutil.copy2(src, black_copy)
        shutil.copy2(bak, src)

        bsp = BSP(src)
        light_before = len(bsp.lumps[BSP_LUMPS.LIGHTING].data)
        for lump_name in (BSP_LUMPS.LIGHTING, BSP_LUMPS.LIGHTING_HDR):
            lump = bsp.lumps[lump_name]
            lump.data = remap_lighting(lump.data)
        counts = patch_entities(bsp)
        bsp.save(str(src))
        shutil.copy2(src, CAMPAIGN / f"{name}.bsp")

        b2 = BSP(CAMPAIGN / f"{name}.bsp")
        result[name] = {
            "path": str(CAMPAIGN / f"{name}.bsp"),
            "size": (CAMPAIGN / f"{name}.bsp").stat().st_size,
            "sha256": sha(CAMPAIGN / f"{name}.bsp"),
            "lighting_samples": light_before // 4,
            "entities": len(b2.ents.entities),
            "patched": counts,
        }
        print(name, result[name])

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
