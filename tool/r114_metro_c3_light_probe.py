# -*- coding: utf-8 -*-
"""R114：只读导出 metro_c3 的灯光实体，供判断“灯光节奏”落点。

流程：
1. 用 srctools 解析 VMF 和 BSP ENTITIES；
2. 导出所有 light_dynamic / light / light_spot / light_environment；
3. 记录位置、颜色、亮度、距离、style 等关键字段；
4. 不写 BSP/VMF，不启动游戏或编译。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "metro_c3.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c3.bsp"
OUT = ROOT / "reports" / "r114_metro_c3_light_probe.json"
LIGHT_CLASSES = {
    "light_dynamic",
    "light",
    "light_spot",
    "light_environment",
    "env_projectedtexture",
}


def sha(data: bytes) -> str:
    """返回大写的 SHA256，便于和既有审计对齐。"""
    return hashlib.sha256(data).hexdigest().upper()


def snapshot(ent) -> dict:
    """抽取灯光实体的可比字段，保留空值避免后续误判。"""
    keys = (
        "id", "classname", "targetname", "origin", "angles", "_light",
        "brightness", "distance", "style", "spawnflags", "lightworld",
        "inner_cone", "outer_cone", "pitch", "rendercolor", "fifty_percent_distance",
    )
    return {key: ent.get(key, "") for key in keys}


def main() -> int:
    vmf = VMF.parse(VMF_PATH)
    bsp = BSP(str(BSP_PATH))

    vmf_lights = [snapshot(e) for e in vmf.entities if e["classname"] in LIGHT_CLASSES]
    bsp_lights = [snapshot(e) for e in bsp.ents.entities if e["classname"] in LIGHT_CLASSES]

    # 按位置排序，便于看出同一条站台/出生区的灯组节奏。
    def origin_key(item: dict) -> tuple:
        try:
            return tuple(float(v) for v in item["origin"].split())
        except Exception:
            return (999999.0, 999999.0, 999999.0)

    vmf_lights.sort(key=origin_key)
    bsp_lights.sort(key=origin_key)

    result = {
        "map": "metro_c3",
        "vmf": {
            "path": str(VMF_PATH),
            "size": VMF_PATH.stat().st_size,
            "sha256": sha(VMF_PATH.read_bytes()),
            "entities": len(vmf.entities),
            "lights": vmf_lights,
        },
        "bsp": {
            "path": str(BSP_PATH),
            "size": BSP_PATH.stat().st_size,
            "sha256": sha(BSP_PATH.read_bytes()),
            "entities": len(bsp.ents.entities),
            "lights": bsp_lights,
        },
        "counts": {
            "vmf_by_class": {name: sum(1 for e in vmf_lights if e["classname"] == name) for name in sorted(LIGHT_CLASSES)},
            "bsp_by_class": {name: sum(1 for e in bsp_lights if e["classname"] == name) for name in sorted(LIGHT_CLASSES)},
        },
        "notes": [
            "本脚本只读，不写 BSP/VMF，不启动游戏/编译。",
            "light_dynamic 是运行期光源，改颜色/亮度不改变烘焙 lightmap。",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "vmf_lights": len(vmf_lights),
        "bsp_lights": len(bsp_lights),
        "counts": result["counts"],
        "out": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
