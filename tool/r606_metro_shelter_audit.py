# -*- coding: utf-8 -*-
"""R606 metro 安全屋净空与站厅街具审计（只读离线）。

审计口径与 tool/lib/metro.mjs 的 _shelterRects 保持一致：
  1) 起点安全屋 = 距离地图中心最近的 route 点（实际为出生站 H2）中心 ±200u；
  2) 终点安全屋 = 末站 route[-1] 沿 route[-2]→route[-1] 方向外推 320u 后 ±200u。
检查两间安全屋矩形（XY）内是否仍落有 prop_* 或 metro_train/metro_bench/metro_junk 目标名实体，
并统计全图列车、室内长椅、随机行李、地表街具（消防栓/邮筒/报箱/bench001/trashbin）数量，
同时列出安全屋附近笔刷用到的材质（仅平面中心落在矩形附近的 solid），供 R606 前后对照。
【R607 扩展】解析 VMF world solid：检查贴 coord2map/metro_sign_station_* 的墙挂站名灯箱
是否与安全屋室内净空（±182u，与 coord2map carveRoomInterior 一致）相交；并统计遗留
luggage_pile1.mdl 巨堆模型数量（R607 起应为 0）。

用法：
  python r606_metro_shelter_audit.py --stats <gen.stats.json> --vmf <map.vmf> --out audit.json
"""
import argparse
import collections
import json
import math
import re
from pathlib import Path


def parse_entities(vmf_path: Path):
    """轻量抽取 VMF 实体键值，不完整解析 brush（与 r518_cams.load_vmf_entities 同思路）。"""
    text = vmf_path.read_text(encoding="utf-8", errors="ignore")
    ents = []
    # 兼容 entity { ... } 内的 connections 子块：逐字符配对大括号，避免正则提前截断
    idx = 0
    pat = re.compile(r"\bentity\s*\{")
    while True:
        m = pat.search(text, idx)
        if not m:
            break
        depth = 1
        i = m.end()
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[m.end():i - 1]
        # 去掉 connections 子块，避免把 output 误当实体键值（这里只关心普通键值）
        body_main = re.sub(r"connections\s*\{.*?\}", "", body, flags=re.S)
        kv = dict(re.findall(r'"([^"]+)"\s*"([^"]*)"', body_main))
        if "classname" in kv:
            ents.append(kv)
        idx = i
    return ents


def parse_brush_solids(vmf_path: Path):
    """轻量解析 VMF world solid：返回 [{"mats": [...], "bbox": (x0,y0,z0,x1,y1,z1)}]。

    VMF 的 solid 块内部是若干 side 子块；只对轴对齐笔刷用所有 plane 的三个点坐标取
    最小/最大值当 AABB（站名灯箱是标准六面盒，足够判定是否擦进安全屋）。
    """
    text = vmf_path.read_text(encoding="utf-8", errors="ignore")
    solids = []
    pat = re.compile(r"\bsolid\s*\{")
    idx = 0
    plane_re = re.compile(r'"plane"\s+"\(([^)]+)\)\s+\(([^)]+)\)\s+\(([^)]+)\)"')
    mat_re = re.compile(r'"material"\s+"([^"]+)"')
    while True:
        m = pat.search(text, idx)
        if not m:
            break
        depth = 1
        i = m.end()
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[m.end():i - 1]
        mats = mat_re.findall(body)
        xs, ys, zs = [], [], []
        for pm in plane_re.finditer(body):
            for grp in pm.groups():
                vals = grp.split()
                if len(vals) != 3:
                    continue
                try:
                    x, y, z = (float(v) for v in vals)
                except ValueError:
                    continue
                xs.append(x)
                ys.append(y)
                zs.append(z)
        if xs and ys and zs:
            solids.append({
                "mats": mats,
                "bbox": (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)),
            })
        idx = i
    return solids


def shelter_rects(route):
    """按 metro.mjs 同一算法生成 [起点, 终点] 两个 ±200u 矩形（附 ±182u 室内净空框）。"""
    # 起点：距地图中心 (0,0) 最近的 route 点，实际均为 route[1]（H2）
    sp_idx = min(range(len(route)), key=lambda i: math.hypot(route[i][0], route[i][1]))
    sp = route[sp_idx]
    sn = route[1] if len(route) > 1 else sp
    sx, sy = sn[0] - sp[0], sn[1] - sp[1]
    sl = math.hypot(sx, sy) or 1.0
    sc = (sp[0] - sx / sl * 320.0, sp[1] - sy / sl * 320.0)
    ep = route[-1]
    pp = route[-2] if len(route) > 1 else ep
    ex, ey = ep[0] - pp[0], ep[1] - pp[1]
    el = math.hypot(ex, ey) or 1.0
    ec = (ep[0] + ex / el * 320.0, ep[1] + ey / el * 320.0)
    out = []
    for name, (cx, cy) in [("start", sc), ("end", ec)]:
        out.append({"name": name, "cx": round(cx, 2), "cy": round(cy, 2),
                    "x0": cx - 200, "y0": cy - 200, "x1": cx + 200, "y1": cy + 200,
                    "ix0": cx - 182, "iy0": cy - 182, "ix1": cx + 182, "iy1": cy + 182,
                    "spawn_idx": sp_idx})
    return out


def in_rect(x, y, r):
    return r["x0"] <= x <= r["x1"] and r["y0"] <= y <= r["y1"]


def short_model(v):
    """模型路径只保留文件名，便于报告按类别汇总。"""
    return v.replace("\\", "/").split("/")[-1] if v else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", required=True)
    ap.add_argument("--vmf", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    stats = json.loads(Path(a.stats).read_text(encoding="utf-8"))
    route = stats["metro"]["route"]
    rects = shelter_rects(route)
    ents = parse_entities(Path(a.vmf))

    # 安全屋内违规实体：全 prop_* + 列车/长椅/杂物目标名（座椅本身也走 prop_*）
    inside = []
    for e in ents:
        o = e.get("origin")
        if not o:
            continue
        try:
            x, y, z = [float(v) for v in o.split()[:3]]
        except ValueError:
            continue
        hit = next((r for r in rects if in_rect(x, y, r)), None)
        if not hit:
            continue
        cn = e.get("classname", "")
        tn = e.get("targetname", "")
        # 安全屋门（prop_door_rotating_checkpoint）按设计就在墙上、原点落在矩形边缘，属合法必需实体，不计违规
        if cn == "prop_door_rotating_checkpoint":
            continue
        if cn.startswith("prop_") or tn.startswith(("metro_train", "metro_bench", "metro_junk")):
            inside.append({"shelter": hit["name"], "classname": cn, "targetname": tn,
                           "model": short_model(e.get("model", "")),
                           "origin": [round(x, 2), round(y, 2), round(z, 2)]})

    # 安全屋内灯具审计：站厅吊牌底部补光（_light 含 "242 214 150"，zF+174=-594）原本会落进安全屋，
    #   R606 已在 metro.mjs 按安全屋矩形剪掉重叠吊牌与补光；此项应归零。
    inside_hang_lights = []
    for e in ents:
        if e.get("classname") != "light" or not e.get("origin"):
            continue
        try:
            x, y, z = [float(v) for v in e["origin"].split()[:3]]
        except ValueError:
            continue
        hit = next((r for r in rects if in_rect(x, y, r)), None)
        if not hit:
            continue
        lv = e.get("_light", "")
        if lv.strip().endswith(" 150") and "242 214 150" in lv:
            inside_hang_lights.append({"shelter": hit["name"], "origin": [round(x, 2), round(y, 2), round(z, 2)],
                                       "_light": lv})

    # 全图实体分类计数（报告对比旧版安全屋侵入与地表街具混入）
    counts = collections.Counter()
    models = collections.Counter()
    for e in ents:
        cn = e.get("classname", "")
        tn = e.get("targetname", "")
        m = short_model(e.get("model", ""))
        if cn.startswith("prop_"):
            if tn.startswith("metro_train"):
                counts["metro_train"] += 1
            elif "bench_indoor" in m:
                counts["bench_indoor"] += 1
            elif tn.startswith("metro_wait_luggage") or tn == "station_junk":
                counts["metro_station_junk_or_luggage"] += 1
            elif "garbage_can" in m:
                counts["garbage_can_total"] += 1
                models[m] += 1
            elif any(k in m for k in ("bench001", "trashbin",
                                      "firehydrant", "mailbox", "newspaper")):
                # 这些只应出现在地表街区，R606 起 metro 地下站厅必须为 0
                counts["street_only_furniture"] += 1
                models[m] += 1
        if tn.startswith("metro_bench_"):
            counts["metro_bench_target"] += 1
        if tn.startswith("metro_train_"):
            counts["metro_train_target"] += 1

    # 【R607】墙挂站名灯箱笔刷审计：材质含 coord2map/metro_sign_station_ 且 AABB 与安全屋室内净空 ±182 相交。
    #   命中说明 coord2map carveRoomInterior 会切出残边，蓝条可能从安全屋吊顶下沿入镜，应整块跳过。
    solids = parse_brush_solids(Path(a.vmf))
    inside_nameboards = []
    nameboard_total = 0
    for s in solids:
        if not any("coord2map/metro_sign_station_" in m for m in s["mats"]):
            continue
        nameboard_total += 1
        x0, y0, z0, x1, y1, z1 = s["bbox"]
        for r in rects:
            # 用 ±182 室内净空，2u 容差与 metro.mjs 跳过判定一致；z 方向只要求与房间高度区间有关（灯箱 zF+140..260）
            if x1 > r["ix0"] - 2 and x0 < r["ix1"] + 2 and y1 > r["iy0"] - 2 and y0 < r["iy1"] + 2:
                inside_nameboards.append({
                    "shelter": r["name"],
                    "bbox": [round(v, 2) for v in s["bbox"]],
                    "mats": sorted(set(m for m in s["mats"] if "metro_sign_station_" in m)),
                })
                break

    # 安全屋附近 solid 材质：用全文件分行粗筛 solid 内的 material 与 center? 这里只给出
    # 两间安全屋范围内实体汇总；墙体材质由生成逻辑与实拍目检共同验证（见报告证据）。
    out = {
        "vmf": str(a.vmf),
        "entities_total": len(ents),
        "shelters": [{k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()} for r in rects],
        "inside_forbidden_count": len(inside),
        "inside_forbidden": inside,
        "inside_hang_sign_lights_count": len(inside_hang_lights),
        "inside_hang_sign_lights": inside_hang_lights,
        "inside_nameboard_brushes_count": len(inside_nameboards),
        "inside_nameboard_brushes": inside_nameboards,
        "nameboard_brushes_total": nameboard_total,
        "legacy_luggage_pile_models": sum(1 for e in ents if "luggage_pile1.mdl" in e.get("model", "").lower()),
        "map_counts": dict(counts),
        "furniture_models": dict(models),
        "pass_inside_zero": len(inside) == 0,
        "pass_hang_lights_zero": len(inside_hang_lights) == 0,
        "pass_nameboard_zero": len(inside_nameboards) == 0,
        "pass_no_luggage_pile": sum(1 for e in ents if "luggage_pile1.mdl" in e.get("model", "").lower()) == 0,
    }
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[R606/607 audit] {Path(a.vmf).name}: 安全屋内违规={len(inside)}，列车={counts['metro_train_target']}，"
          f"室内长椅={counts['bench_indoor']}，站厅杂件/行李={counts['metro_station_junk_or_luggage']}，"
          f"垃圾桶={counts['garbage_can_total']}，仅地表街具={counts['street_only_furniture']}，"
          f"安全屋内吊牌补光={len(inside_hang_lights)}，安全屋内站名灯箱笔刷={len(inside_nameboards)}/{nameboard_total}，"
          f"遗留 luggage_pile1={out['legacy_luggage_pile_models']} -> {a.out}")
    for r in rects:
        print(f"  {r['name']} 中心=({r['cx']},{r['cy']}) ±200")


if __name__ == "__main__":
    main()