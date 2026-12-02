# -*- coding: utf-8 -*-
"""R251：skyscraper_c2 改动前 BSP/VMF 实体差异审计。

目的：
1. 比较 VMF 与旧 BSP 的点实体、静态道具，避免重编译静默丢失旧 BSP 独有细节；
2. 记录旧 BSP 的实体/静态道具/PAK 基线，作为 R251 终审对账依据；
3. 只读，不修改源文件。
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP as BSPFile
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
OUT = ROOT / "reports" / "r251_skyscraper_c2_pre_entity_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def key(ent) -> tuple:
    """点实体对账键：class/model/origin。"""
    def get(k: str) -> str:
        try:
            return str(ent[k])
        except Exception:
            return ""
    origin = get("origin")
    try:
        xyz = tuple(round(float(v), 2) for v in origin.split())
    except Exception:
        xyz = origin
    return (get("classname").lower(), get("model").lower(), xyz, get("targetname"))


def static_key(prop) -> tuple:
    """静态道具对账键：model/origin。兼容 BSP StaticProp 与 VMF Entity。"""
    if hasattr(prop, "origin"):
        origin_raw = prop.origin
    else:
        origin_raw = str(prop.get("origin", "0 0 0")).split()
    model_raw = getattr(prop, "model", None)
    if model_raw is None:
        model_raw = prop.get("model", "")
    try:
        origin = tuple(round(float(v), 2) for v in origin_raw)
    except Exception:
        origin = str(origin_raw)
    return (str(model_raw).lower(), origin)


def main() -> int:
    """解析两边并输出差异。"""
    vmf_src = VMF.parse(VMF_PATH)
    bsp = BSPFile(BSP_PATH)
    vmf_ents = list(vmf_src.entities)
    bsp_ents = list(bsp.ents.entities)
    vmf_counts = Counter(str(e["classname"]) for e in vmf_ents if e.get("classname"))
    bsp_counts = Counter(str(e["classname"]) for e in bsp_ents if e.get("classname"))
    vmf_static = [e for e in vmf_ents if str(e.get("classname", "")) == "prop_static"]
    vmf_dynamic = [e for e in vmf_ents if str(e.get("classname", "")).startswith("prop_dynamic")]
    bsp_dynamic = [e for e in bsp_ents if str(e.get("classname", "")).startswith("prop_dynamic")]
    bsp_props = list(bsp.props) if getattr(bsp, "props", None) else []

    vmf_dyn_keys = {key(e) for e in vmf_dynamic}
    bsp_dyn_keys = {key(e) for e in bsp_dynamic}
    old_dyn_only = [e for e in bsp_dynamic if key(e) not in vmf_dyn_keys]
    new_dyn_only = [e for e in vmf_dynamic if key(e) not in bsp_dyn_keys]

    vmf_static_keys = {static_key(e) for e in vmf_static}
    bsp_prop_keys = {static_key(p) for p in bsp_props}
    old_static_only = [p for p in bsp_props if static_key(p) not in vmf_static_keys]
    new_static_only = [e for e in vmf_static if static_key(e) not in bsp_prop_keys]

    def dyn_row(e):
        return {
            "classname": str(e.get("classname", "")),
            "targetname": str(e.get("targetname", "")),
            "model": str(e.get("model", "")),
            "origin": str(e.get("origin", "")),
            "angles": str(e.get("angles", "")),
        }

    def prop_row(p):
        # BSP StaticProp 用属性；VMF prop_static 是 Entity，用键值访问。
        if hasattr(p, "origin"):
            origin_raw = p.origin
            angles_raw = getattr(p, "angles", [])
            skin_raw = getattr(p, "skin", 0)
            solid_raw = getattr(p, "solid", 0)
        else:
            origin_raw = str(p.get("origin", "0 0 0")).split()
            angles_raw = str(p.get("angles", "0 0 0")).split()
            skin_raw = p.get("skin", 0)
            solid_raw = p.get("solid", 0)
        model_raw = getattr(p, "model", None)
        if model_raw is None:
            model_raw = p.get("model", "")
        return {
            "model": str(model_raw),
            "origin": [round(float(v), 2) for v in origin_raw],
            "angles": [round(float(v), 2) for v in angles_raw],
            "skin": int(skin_raw),
            "solid": int(solid_raw),
        }

    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "vmf": {
            "path": str(VMF_PATH),
            "bytes": VMF_PATH.stat().st_size,
            "sha256": sha(VMF_PATH),
            "entities": len(vmf_ents),
            "brush_entities": sum(1 for e in vmf_ents if getattr(e, "solids", None)),
            "world_solids": len(vmf_src.brushes),
            "static_props": len(vmf_static),
            "dynamic_props": len(vmf_dynamic),
            "class_counts": dict(vmf_counts.most_common()),
        },
        "bsp": {
            "path": str(BSP_PATH),
            "bytes": BSP_PATH.stat().st_size,
            "sha256": sha(BSP_PATH),
            "entities": len(bsp_ents),
            "static_props": len(bsp_props),
            "dynamic_props": len(bsp_dynamic),
            "class_counts": dict(bsp_counts.most_common()),
            "pak_entries": len(bsp.pakfile.namelist()) if getattr(bsp, "pakfile", None) else 0,
            "dct": [x for x in bsp.pakfile.namelist() if x.endswith(".dct")] if getattr(bsp, "pakfile", None) else [],
        },
        "vmf_dynamic": [dyn_row(e) for e in vmf_dynamic],
        "bsp_dynamic": [dyn_row(e) for e in bsp_dynamic],
        "old_bsp_dynamic_only": [dyn_row(e) for e in old_dyn_only],
        "vmf_dynamic_only": [dyn_row(e) for e in new_dyn_only],
        "old_bsp_static_only": [prop_row(p) for p in old_static_only],
        "vmf_static_only": [prop_row(e) for e in new_static_only[:200]],
        "old_bsp_static_only_count": len(old_static_only),
        "vmf_static_only_count": len(new_static_only),
        "verdict": {
            "old_bsp_dynamic_only": len(old_dyn_only),
            "old_bsp_static_only": len(old_static_only),
            "vmf_static_only": len(new_static_only),
            "needs_restore": bool(old_dyn_only or old_static_only),
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "vmf": audit["vmf"], "bsp": audit["bsp"], "verdict": audit["verdict"],
        "old_bsp_dynamic_only": audit["old_bsp_dynamic_only"][:20],
        "old_bsp_static_only": audit["old_bsp_static_only"][:20],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
