# -*- coding: utf-8 -*-
"""R92：island_c3 静态植被/岩石贴回支撑面。

只处理 prop_static / props_foliage：
- 以 BSP 静态道具为源，向下射线找可承接面；
- 同时检查原位下方是否有花盆等静态模型可支撑；
- 底部离支撑面 >8 单位的，按模型 hull_min 把底部贴回支撑面；
- 不删除实体，不改天气/光照/换关。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

from srctools import VMF, Vec
from srctools.bsp import BSP, BSP_LUMPS
from srctools.const import BSPContents
from srctools.filesys import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
MAP = "island_c1"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
VPK_PATH = ROOT / "maps" / "island_campaign.vpk"
OUT = ROOT / "reports" / "r115_island_c1_ground_audit.json"
VPK = VPK(str(GAME / "pak01_dir.vpk"))


def face_verts(face):
    out = []
    for edge in face.edges:
        for v in (edge.a, edge.b):
            if all((v - old).len() > 1e-3 for old in out):
                out.append(v)
    return out


def point_in_face(face, point: Vec) -> bool:
    verts = face_verts(face)
    if len(verts) < 3:
        return False
    normal = face.plane.normal
    axis = max(range(3), key=lambda i: abs(normal[i]))
    keep = [i for i in range(3) if i != axis]
    poly = [(v[keep[0]], v[keep[1]]) for v in verts]
    x, y = point[keep[0]], point[keep[1]]
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def floor_at(bsp: BSP, x: float, y: float, z_start: float, z_min: float = -1000.0):
    """最接近的向上可承接面；只排除工具/触发/天空/水材质。"""
    origin = Vec(x, y, z_start)
    down = Vec(0, 0, -1)
    best = None
    for face in bsp.faces:
        n = face.plane.normal
        if n.z < 0.5:
            continue
        mat = str(face.texinfo.mat).lower()
        if mat.startswith("tools/") or "trigger" in mat or "skybox" in mat or "water" in mat:
            continue
        denom = n.dot(down)
        if abs(denom) < 1e-6:
            continue
        t = (face.plane.dist - n.dot(origin)) / denom
        if t <= 0:
            continue
        p = origin + down * t
        if p.z < z_min:
            continue
        if not point_in_face(face, p):
            continue
        if best is None or p.z > best[0]:
            best = (p.z, str(face.texinfo.mat))
    return best


def mdl_hull(data: bytes):
    if len(data) < 128 or data[:4] != b"IDST":
        return None
    return struct.unpack_from("<3f", data, 104), struct.unpack_from("<3f", data, 116)


def model_hull(model: str):
    key = model.split("#")[0]
    try:
        data = VPK[key].read()
    except Exception:
        loose = GAME / key
        if not loose.exists():
            return None
        data = loose.read_bytes()
    return mdl_hull(data)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    vmf = VMF.parse(VMF_PATH)
    bsp = BSP(str(BSP_PATH))
    static_ents = [e for e in vmf.entities if e["classname"] == "prop_static"]
    if len(static_ents) != len(bsp.props):
        raise SystemExit(f"VMF/BSP 静态道具数量不一致: {len(static_ents)} vs {len(bsp.props)}")

    before_lumps = {
        "LIGHTING": hashlib.sha256(bsp.lumps[BSP_LUMPS.LIGHTING].data).hexdigest(),
        "LIGHTING_HDR": hashlib.sha256(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data).hexdigest(),
        "VISIBILITY": hashlib.sha256(bsp.lumps[BSP_LUMPS.VISIBILITY].data).hexdigest(),
    }

    plan = []
    for i, (ent, prop) in enumerate(zip(static_ents, bsp.props)):
        model = prop.model
        if "props_foliage" not in model.lower():
            continue
        hull = model_hull(model)
        if hull is None:
            continue
        hmin, _hmax = hull
        o = Vec(prop.origin)
        scale = prop.scaling
        base = o.z + hmin[2] * scale.z
        floor = floor_at(bsp, o.x, o.y, o.z + 800, o.z - 2500)
        floor_z = floor[0] if floor else None

        # 找原点正下方、能覆盖其 XY 的静态支撑模型（花盆/岩石等）。
        support_top = None
        support_model = None
        for j, other in enumerate(bsp.props):
            if j == i:
                continue
            other_hull = model_hull(other.model)
            if other_hull is None:
                continue
            ohmin, ohmax = other_hull
            os = other.scaling
            rx = max(abs(ohmin[0]), abs(ohmax[0])) * os.x
            ry = max(abs(ohmin[1]), abs(ohmax[1])) * os.y
            if abs(other.origin.x - o.x) > rx * 0.75:
                continue
            if abs(other.origin.y - o.y) > ry * 0.75:
                continue
            top = other.origin.z + ohmax[2] * os.z
            if floor_z is not None and top < floor_z - 2:
                continue
            if top <= base + 8 and (support_top is None or top > support_top):
                support_top = top
                support_model = other.model.split("#")[0]

        support_z = floor_z if floor_z is not None else None
        if support_top is not None and (support_z is None or support_top > support_z):
            support_z = support_top
        if support_z is None:
            continue
        drop = o.z - (support_z - hmin[2] * scale.z + 0.5)
        if drop <= 8:
            continue
        new_z = round(support_z - hmin[2] * scale.z + 0.5, 3)
        if new_z < -2000 or new_z > 3000:
            continue
        plan.append({
            "index": i,
            "model": model.split("#")[0],
            "old": [round(o.x, 3), round(o.y, 3), round(o.z, 3)],
            "new_z": new_z,
            "drop": round(drop, 3),
            "support_z": round(support_z, 3),
            "support_mat": floor[1] if floor else None,
            "support_model": support_model,
        })

    # 只处理能明确说明支撑面的对象：花盆/岩石支撑，或高差 >=25 的明确悬空。
    # 8–24 且无模型支撑的小高差，可能是斜坡上的正常埋深，本轮不碰。
    selected = [row for row in plan if row["support_model"] or row["drop"] >= 25]
    print("PLAN", len(plan), "SELECTED", len(selected))
    for row in selected:
        print(f"  i={row['index']:3d} drop={row['drop']:6.2f} new_z={row['new_z']:9.2f} "
              f"support={row['support_model'] or row['support_mat']} {row['model']}")
    OUT.write_text(json.dumps({"all": plan, "selected": selected}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)

    if not args.apply:
        return 0
    if not selected:
        return 0

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r115_island_c1_before_groundfix_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME / "maps" / f"{MAP}.bsp", VPK_PATH):
        if src.exists():
            shutil.copy2(src, backup / src.name)
    print("BACKUP", backup)

    for row in selected:
        i = row["index"]
        p = bsp.props[i]
        e = static_ents[i]
        p.origin = Vec(row["old"][0], row["old"][1], row["new_z"])
        e["origin"] = f"{row['old'][0]:.3f} {row['old'][1]:.3f} {row['new_z']:.3f}"

    # 写回 VMF 与 BSP；不重编译，保留 HDR/PVS/PAKFILE。
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")
    bsp.save(str(BSP_PATH))
    shutil.copy2(BSP_PATH, GAME / "maps" / f"{MAP}.bsp")

    after_lumps = {
        "LIGHTING": hashlib.sha256(bsp.lumps[BSP_LUMPS.LIGHTING].data).hexdigest(),
        "LIGHTING_HDR": hashlib.sha256(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data).hexdigest(),
        "VISIBILITY": hashlib.sha256(bsp.lumps[BSP_LUMPS.VISIBILITY].data).hexdigest(),
    }
    result = {
        "map": MAP,
        "backup": str(backup),
        "changed": len(selected),
        "bsp": BSP_PATH.stat().st_size,
        "vmf": VMF_PATH.stat().st_size,
        "ents": len(bsp.ents.entities),
        "props": len(bsp.props),
        "lump_hash_before": before_lumps,
        "lump_hash_after": after_lumps,
        "lump_hash_equal": before_lumps == after_lumps,
        "bsp_sha256": sha(BSP_PATH.read_bytes()),
        "items": selected,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("changed", "bsp", "vmf", "ents", "props", "lump_hash_equal", "bsp_sha256")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

