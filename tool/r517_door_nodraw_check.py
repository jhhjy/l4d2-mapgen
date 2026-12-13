# -*- coding: utf-8 -*-
# R517 腿I 补证：双样本门实体计数 + 门洞周边 NODRAW 面排查（只读）
# 1) r517_legH_light.vmf：prop_door_rotating* 计数、含门实体、NODRAW 顶棚块；
# 2) c32 VMF：两洞口墙垛/过梁刷子的六个面材质，列 TOOLS/TOOLSNODRAW 面。
import json
from pathlib import Path

from srctools.vmf import VMF

LIGHT_VMF = r"D:\L4D2_Work\_r517\light_test\r517_legH_light.vmf"
C32_VMF = r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf"
OUT = r"D:\L4D2_Work\_r517\observe\saferoom_door\door_nodraw_check.json"

# c32 洞口相关刷子 id（实测：起点 1798/1805/1812；救援 1873/1880/1887；门刷门 8470）
C32_OPENING_SOLIDS = [1798, 1805, 1812, 1873, 1880, 1887]


def mat_of(side):
    """取侧面材质名，兼容 .material / .mat。"""
    return getattr(side, "material", None) or getattr(side, "mat", None) or ""


def main():
    result = {}

    # ---- 样本2：legH_light 测试场 ----
    lv = VMF.parse(LIGHT_VMF)
    door_ents = []
    for e in lv.entities:
        cn = e["classname"] or ""
        if "door" in cn.lower():
            door_ents.append({
                "id": e.get("id"), "classname": cn,
                "origin": e.get("origin"), "angles": e.get("angles"),
                "targetname": e.get("targetname"), "model": e.get("model"),
            })
    # 全图 NODRAW 顶棚块（六面全 TOOLS/TOOLSNODRAW 的世界刷子）
    nodraw_ceiling = []
    for s in lv.spawn.solids:
        mats = [str(mat_of(side)).upper() for side in s.sides]
        if mats and all("TOOLSNODRAW" in m for m in mats):
            mn, mx = s.get_bbox()
            nodraw_ceiling.append({
                "id": s.id,
                "bbox": [[round(v, 1) for v in mn], [round(v, 1) for v in mx]],
                "mats": mats,
            })
    result["legH_light"] = {
        "door_entity_count": len(door_ents),
        "door_entities": door_ents,
        "all_nodraw_solids": nodraw_ceiling,
    }

    # ---- 样本1：c32 洞口周边面材质 ----
    cv = VMF.parse(C32_VMF)
    solids_by_id = {s.id: s for s in cv.spawn.solids}
    opening_report = []
    for sid in C32_OPENING_SOLIDS:
        s = solids_by_id.get(sid)
        if s is None:
            opening_report.append({"id": sid, "missing": True})
            continue
        mn, mx = s.get_bbox()
        rows = []
        for side in s.sides:
            rows.append({"mat": mat_of(side)})
        nodraw = [r for r in rows if "TOOLSNODRAW" in str(r["mat"]).upper()]
        opening_report.append({
            "id": sid,
            "bbox": [[round(v, 1) for v in mn], [round(v, 1) for v in mx]],
            "side_count": len(rows),
            "nodraw_faces": nodraw,
            "all_mats": [r["mat"] for r in rows],
        })
    result["c32_opening_solids"] = opening_report

    Path(OUT).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    print("== legH_light: door_rotating 计数 =", len(door_ents))
    for d in door_ents:
        print("  ", d)
    print("== legH_light 全 NODRAW 世界块 =", len(nodraw_ceiling))
    for n in nodraw_ceiling:
        print("  id", n["id"], n["bbox"])
    print("== c32 洞口刷子 NODRAW 面 ==")
    for r in opening_report:
        if r.get("missing"):
            print("  id", r["id"], "缺失")
            continue
        print(f"  id {r['id']}: 面数={r['side_count']} nodraw={len(r['nodraw_faces'])} mats={set(r['all_mats'])}")


if __name__ == "__main__":
    main()
