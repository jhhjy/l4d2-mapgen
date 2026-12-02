# -*- coding: utf-8 -*-
"""R232 只读勘察：island_c2 出生点、道具分布、沙滩/地面几何。

只读 BSP，不改任何文件；输出候选海岸落点与地面高度。
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))

from r92_island_c3_groundfix import floor_at, model_hull  # noqa: E402
from srctools import Vec  # noqa: E402
from srctools.bsp import BSP  # noqa: E402

BSP_PATH = ROOT / "maps" / "campaign" / "island_c2.bsp"
OUT = ROOT / "reports" / "r232_probe_island_c2.json"


def face_verts(face):
    """去重后的面顶点。"""
    out = []
    for edge in face.edges:
        for v in (edge.a, edge.b):
            if all((v - old).len() > 1e-3 for old in out):
                out.append(v)
    return out


def main() -> None:
    """打印出生点、关键实体、道具模型与沙面分布。"""
    bsp = BSP(str(BSP_PATH))
    ents = list(bsp.ents.entities)
    print(f"BSP={BSP_PATH.stat().st_size} ents={len(ents)} props={len(bsp.props)} faces={len(bsp.faces)}")

    print("--- key entities ---")
    keys = ("info_player_start", "info_player_start_aw", "env_fog_controller", "env_sun",
            "shadow_control", "point_script", "logic_auto", "func_precipitation")
    for e in ents:
        cn = e["classname"]
        if cn in keys or cn.startswith("info_player"):
            print(f"{cn:26s} origin={e['origin']:28s} ang={e['angles'] if 'angles' in e else ''} t={e['targetname'] if 'targetname' in e else ''}")

    print("--- model counter (top 25) ---")
    for model, n in Counter(str(p.model).split("#")[0] for p in bsp.props).most_common(25):
        print(f"{n:4d} {model}")

    # 世界范围
    mins = Vec(1e9, 1e9, 1e9)
    maxs = Vec(-1e9, -1e9, -1e9)
    for face in bsp.faces:
        for v in face_verts(face):
            for i in range(3):
                mins[i] = min(mins[i], v[i])
                maxs[i] = max(maxs[i], v[i])
    print(f"--- world bounds min={mins} max={maxs} ---")

    print("--- sand/beach faces ---")
    rows = []
    for f in bsp.faces:
        mat = str(f.texinfo.mat).lower()
        if not any(k in mat for k in ("sand", "beach")):
            continue
        vs = face_verts(f)
        if len(vs) < 3:
            continue
        n = f.plane.normal
        center = sum(vs, Vec()) / len(vs)
        # 面积近似：扇形三角剖分
        area = 0.0
        for i in range(1, len(vs) - 1):
            area += (vs[i] - vs[0]).cross(vs[i + 1] - vs[0]).len() / 2
        rows.append({
            "mat": mat,
            "n": [round(n.x, 3), round(n.y, 3), round(n.z, 3)],
            "c": [round(center.x, 1), round(center.y, 1), round(center.z, 1)],
            "area": round(area),
            "verts": len(vs),
        })
    rows.sort(key=lambda r: -r["area"])
    for r in rows[:25]:
        print(f"{r['mat']:34s} n={r['n']} c={r['c']} area={r['area']} verts={r['verts']}")
    print(f"SAND_FACES={len(rows)}")

    # 出生点与近邻静态道具
    spawn = next(e for e in ents if e["classname"].startswith("info_player") and e["origin"])
    sp = Vec(*[float(v) for v in str(spawn["origin"]).split()])
    print(f"--- props within 900 of spawn {sp} ---")
    near = []
    for i, p in enumerate(bsp.props):
        d = (Vec(p.origin) - sp).len()
        if d <= 900:
            near.append({
                "i": i,
                "model": str(p.model).split("#")[0],
                "o": [round(p.origin.x, 1), round(p.origin.y, 1), round(p.origin.z, 1)],
                "d": round(d, 1),
                "angles": [round(p.angles[0], 1), round(p.angles[1], 1), round(p.angles[2], 1)],
            })
    near.sort(key=lambda r: r["d"])
    for r in near:
        print(f"i={r['i']:4d} d={r['d']:7.1f} {r['model']:52s} {r['o']} ang={r['angles']}")

    # 出生点附近地面：正下方/前方网格
    print("--- floor probe around spawn ---")
    probes = []
    for dx in (-400, -200, 0, 200, 400, 700, 1000):
        for dy in (-400, -200, 0, 200, 400, 700, 1000):
            x, y = sp.x + dx, sp.y + dy
            hit = floor_at(bsp, x, y, sp.z + 300, sp.z - 1200)
            if hit:
                probes.append({"xy": [round(x, 1), round(y, 1)], "z": round(hit[0], 1), "mat": hit[1]})
                print(f"x={x:9.1f} y={y:9.1f} z={hit[0]:9.1f} {hit[1]}")
    print(f"PROBES={len(probes)}")

    result = {
        "bsp_bytes": BSP_PATH.stat().st_size,
        "ents": len(ents),
        "props": len(bsp.props),
        "faces": len(bsp.faces),
        "world_bounds": {"min": [round(v, 1) for v in mins], "max": [round(v, 1) for v in maxs]},
        "spawn": {"origin": spawn["origin"], "angles": spawn["angles"] if "angles" in spawn else ""},
        "sand_faces": rows,
        "near_props": near,
        "floor_probes": probes,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
