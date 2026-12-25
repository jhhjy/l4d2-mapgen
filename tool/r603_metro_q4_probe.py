# -*- coding: utf-8 -*-
# =============================================================================
# tool/r603_metro_q4_probe.py —— R603-Q4 metro B 段（W4 M23–M26 + W5 M27–M32）量化探针
# 只读：解析 VMF 文本、gen.stats.json、gen JSON 与 nav_polys.json，
# 输出 M24/M25/M26/M27/M28/M31 的可复核数字到 JSON + Markdown。
# 用法：
#   python tool/r603_metro_q4_probe.py --vmf gen/metro_c1.vmf \
#       --stats gen/metro_c1.gen.stats.json --gen gen/metro_c1.json \
#       --nav-polys nav_polys.json --overview gen/metro_c1_overview.json \
#       --map metro_c1 --out-json probe.json --out-md probe.md
# =============================================================================
import argparse
import collections
import hashlib
import json
import os
import re
import sys

# 【R603-Q5-M24】复用既有 NAV 二进制解析器，直接读取 area.connect 计算无向图 cycle rank
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nav_parser import parse_nav  # noqa: E402

# 【工具】容错读取 JSON（兼容 UTF-8 BOM）
def load_json(path, default=None):
    try:
        return json.load(open(path, encoding="utf-8-sig"))
    except Exception:
        return default

# 【工具】按花括号深度切出顶层 entity 块（实体内部含 connections 嵌套花括号，不能用 [^{}]* 正则）
def _entity_bodies(vmf):
    out = []
    for m in re.finditer(r"(?m)^\s*entity\s*\{", vmf):
        i = vmf.find("{", m.start())
        depth = 0
        j = i
        while j < len(vmf):
            ch = vmf[j]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    out.append(vmf[i + 1:j])
                    break
            j += 1
    return out

# 【工具】统计 VMF 中某 classname 的实体块数量
def entity_kvs(vmf, cls=None):
    out = []
    for body in _entity_bodies(vmf):
        # 只取实体头部的键值（connections 等子块里也可能出现字符串，正则取第一处 classname 即实体自身）
        m = re.search(r'"classname"\s+"([^"]+)"', body)
        if not m:
            continue
        if cls is not None and m.group(1) != cls:
            continue
        head = body.split("connections", 1)[0]
        kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', head))
        kv["classname"] = m.group(1)
        out.append(kv)
    return out

# 【工具】Nav 区域按中心 z 分类到三层与两段楼梯坡面
def nav_layer(z):
    if z < -700: return "B3"
    if z < -560: return "B3_B2_STAIR"
    if z < -520: return "B2"
    if z < -400: return "B2_B1_STAIR"
    if z < -330: return "B1"
    return "ABOVE_B1"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vmf", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--gen", required=True)
    ap.add_argument("--nav-polys", required=True)
    ap.add_argument("--nav", default="", help="原始 .nav 二进制路径（用于计算 M24 无向图 cycle rank）")
    ap.add_argument("--overview", default="")
    ap.add_argument("--map", default="")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md", required=True)
    a = ap.parse_args()

    vmf = open(a.vmf, encoding="utf-8", errors="ignore").read()
    stats = load_json(a.stats, {}) or {}
    gen = load_json(a.gen, {}) or {}
    nav = load_json(a.nav_polys, {}) or {}
    ov = load_json(a.overview, {}) if a.overview else {}

    # 【M24/M25/M26 实体与材质计数】全部直接来自 VMF 文本，可复核
    cls_counts = {}
    for cls in ["func_elevator", "info_elevator_floor", "func_button", "func_door",
                "func_door_rotating", "prop_static", "prop_dynamic", "trigger_once",
                "logic_relay", "point_servercommand", "light", "ambient_generic"]:
        cls_counts[cls] = len(entity_kvs(vmf, cls))
    mat_counts = {}
    for mat in ["coord2map/metro_car_body", "coord2map/metro_car_seat", "coord2map/metro_car_floor",
                "coord2map/window_glass", "coord2map/metro_light_tube", "coord2map/metro_sign_direction",
                "coord2map/metro_map", "coord2map/metro_poster_a", "coord2map/metro_poster_b"]:
        mat_counts[mat] = vmf.count(mat)

    # 【M28 开放层顶灯】取 z=-248 的 light 实体，核对 _light 末位亮度与 _distance
    grid = []
    for kv in entity_kvs(vmf, "light"):
        o = kv.get("origin", "").split()
        if len(o) == 3 and abs(float(o[2]) + 248) <= 2:
            parts = kv.get("_light", "0 0 0 0").split()
            grid.append({"light": kv.get("_light", ""), "intensity": int(parts[-1]) if parts else 0,
                         "distance": int(kv.get("_distance", "0") or 0)})
    grid_bad = [g for g in grid if g["intensity"] > 120 or g["distance"] > 1100]
    # 【R603-Q5-M28 修正】复核 VMF：旧开放层施工围挡实现为 func_brush（targetname=metro_hoarding_N, solid=0）。
    # 【R630-M28 口径对齐 R620 并集地下壳】R620 已将开放层替换为紧贴站厅外墙的并集密封壳，原围挡随开放层退场；
    #   因此验收改为二选一：① 旧开放层 ≥4 个 metro_hoarding_* func_brush；
    #   或 ② 新并集壳下围挡为 0（无悬空遗留）且 gen.stats 的 metro.shell 给出有效封边证据
    #   （savedPercent≥30、rects 非空、perimeterBoxes>0）。该分支不放宽既有阈值，仅对齐已验收的 R620 架构。
    hoarding_brushes = [kv for kv in entity_kvs(vmf, "func_brush")
                        if str(kv.get("targetname", "")).startswith("metro_hoarding_")]
    metro_shell = ((stats.get("metro") or {}).get("shell") or {})
    shell_rects = metro_shell.get("rects") or []
    shell_retires_hoarding = (
        len(hoarding_brushes) == 0
        and float(metro_shell.get("savedPercent") or 0) >= 30.0
        and len(shell_rects) > 0
        and int(metro_shell.get("perimeterBoxes") or 0) > 0
    )
    hoarding_ok = len(hoarding_brushes) >= 4 or shell_retires_hoarding

    # 【R603-Q5-M24】cycle rank = E − V + 1：取无向图最大连通块（与 nav_polys 主分量一致），
    #   边来自 area.connect 各方向连接并去重；需同时提供原始 .nav 才计算，未提供则记 null。
    cycle_rank = None
    cycle_V = cycle_E = 0
    if a.nav and os.path.exists(a.nav):
        raw_nav = parse_nav(a.nav)
        raw_areas = raw_nav.get("areas", [])
        ids = {x.get("id") for x in raw_areas}
        adj = {x.get("id"): set() for x in raw_areas}
        for x in raw_areas:
            for lst in (x.get("connect") or {}).values():
                for nb in lst:
                    if nb in ids and nb != x.get("id"):
                        adj[x.get("id")].add(nb)
                        adj[nb].add(x.get("id"))
        seen = set()
        best = []
        for start in ids:
            if start in seen:
                continue
            stack = [start]
            seen.add(start)
            comp = []
            while stack:
                u = stack.pop()
                comp.append(u)
                for v in adj[u]:
                    if v not in seen:
                        seen.add(v)
                        stack.append(v)
            if len(comp) > len(best):
                best = comp
        cycle_V = len(best)
        main_set = set(best)
        cycle_E = sum(len([v for v in adj[u] if v in main_set]) for u in best) // 2
        cycle_rank = cycle_E - cycle_V + 1

    # 【M24 三层 NAV】逐层区域数 + 主分量逐层区域数（comp_rank==1 即最大连通块）
    areas = nav.get("areas", []) or []
    lay = collections.Counter()
    lay_main = collections.Counter()
    for x in areas:
        c = x.get("center", [0, 0, 0])
        k = nav_layer(c[2])
        lay[k] += 1
        if x.get("comp_rank") == 1:
            lay_main[k] += 1
    comp_sizes = collections.Counter()
    for x in areas:
        comp_sizes[(x.get("comp_rank"), x.get("comp_areas"))] += 1
    main_areas = lay_main.total() if hasattr(lay_main, "total") else sum(lay_main.values())
    total_areas = len(areas)

    mhub = ((stats.get("metro") or {}).get("hub") or {})
    route = ((stats.get("metro") or {}).get("route") or [])
    route_digest = hashlib.sha1(json.dumps(route, separators=(",", ":")).encode("utf-8")).hexdigest()[:12] if route else ""

    checks = {}
    # M24：三层 nav 均有区域并入主分量；两座独立梯井的折返梯统计
    checks["M24_three_layers_nav_main"] = ("PASS" if lay_main.get("B2", 0) > 0 and lay_main.get("B1", 0) > 0
                                           and lay_main.get("B3", 0) > 0 and mhub.get("built") == 1 else "FAIL")
    checks["M24_two_stair_flights"] = ("PASS" if mhub.get("flights") == 2 and mhub.get("stairs") == 24 else "FAIL")
    # 【R603-Q5-M24】补算 cycle rank 并纳入检查（原始 .nav 未提供时记 UNKNOWN，不虚报 PASS）
    checks["M24_cycle_rank_ge3"] = ("UNKNOWN" if cycle_rank is None else ("PASS" if cycle_rank >= 3 else "FAIL"))
    # M25：电梯静态实体齐备（实机 noclip 另行验证）
    checks["M25_elevator_static"] = ("PASS" if cls_counts["func_elevator"] >= 1 and cls_counts["info_elevator_floor"] == 3
                                     and cls_counts["func_button"] >= 3 and cls_counts["func_door"] >= 2 else "FAIL")
    # M26：废车厢材质已进 VMF + 侧巷/锁门统计（保留旧口径）
    checks["M26_wreck_car_geo"] = ("PASS" if mat_counts["coord2map/metro_car_body"] > 0
                                   and mat_counts["coord2map/metro_car_seat"] > 0
                                   and mat_counts["coord2map/metro_car_floor"] > 0
                                   and mhub.get("wreckCar", 0) >= 1 else "FAIL")
    # 【R629-M26】由静态占位升级为可复核的真双车双锁钥：2 节车厢 + 2 扇 func_door 锁钥门 +
    #   2 张 func_brush 门禁卡 + 2 个 trigger_once + 2 个 logic_relay，并且不再保留装饰 prop_door_rotating。
    wreck_targets = [kv.get("targetname", "") for kv in entity_kvs(vmf, "info_target")
                     if str(kv.get("targetname", "")).startswith("metro_wreck_car")]
    keydoors = [kv for kv in entity_kvs(vmf, "func_door")
                if str(kv.get("targetname", "")).startswith("metro_keydoor_")]
    keycards = [kv for kv in entity_kvs(vmf, "func_brush")
                if str(kv.get("targetname", "")).startswith("metro_keycard_")]
    keytrigs = [kv for kv in entity_kvs(vmf, "trigger_once")
                if str(kv.get("targetname", "")).startswith("metro_keytrig_")]
    keyrelays = [kv for kv in entity_kvs(vmf, "logic_relay")
                 if str(kv.get("targetname", "")).startswith("metro_keyrelay_")]
    # 仅统计本轮移除的旧装饰锁门名，不误伤末站 P3 功能房既有 prop_door_rotating
    deco_locks = len([kv for kv in entity_kvs(vmf, "prop_door_rotating")
                      if str(kv.get("targetname", "")).startswith("metro_locked_door_")])
    checks["M26_wreck_cars_ge2"] = ("PASS" if mhub.get("wreckCar", 0) >= 2 and len(wreck_targets) >= 2 else "FAIL")
    checks["M26_key_locks_ge2"] = ("PASS" if len(keydoors) == 2 and len(keycards) == 2
                                   and len(keytrigs) == 2 and len(keyrelays) == 2
                                   and mhub.get("keyDoors", 0) == 2 and mhub.get("keyCards", 0) == 2
                                   and deco_locks == 0 else "FAIL")
    checks["M26_control_room"] = ("PASS" if mhub.get("controlRoom", 0) == 1 else "FAIL")
    # 兼容旧检查名：要求侧巷与至少两扇锁钥门同时成立
    checks["M26_side_alley_locked_doors"] = ("PASS" if mhub.get("sideAlley", 0) >= 1 and len(keydoors) >= 2 else "FAIL")
    # M28：开放层网格灯全部 ≤120 亮度且 ≤1100 距离；旧围挡 func_brush 或 R620 并集壳退场二选一（见上）
    checks["M28_open_grid_lights_dimmed"] = ("PASS" if len(grid) > 0 and len(grid_bad) == 0 else "FAIL")
    checks["M28_hoarding_func_brush"] = ("PASS" if hoarding_ok else "FAIL")
    # M27：route 四点摘要（三图互异由报告横向对照）
    checks["M27_route_rendered"] = ("PASS" if len(route) == 4 else "FAIL")
    # M31：overview JSON 四站厅/四段路线/两竖井
    if a.overview:
        # overview JSON 同时有顶层计数（halls/shafts/route_points）与 overview 明细，两者都校验
        od = ov.get("overview") or {}
        oh = len(od.get("hubs") or []); os_ = len(od.get("shafts") or []); orr = len(od.get("route") or [])
        checks["M31_overview_4halls_2shafts"] = ("PASS" if oh == 4 and os_ == 2 and orr >= 2
                                                 and ov.get("halls") == 4 and ov.get("shafts") == 2 else "FAIL")
    # M24 主连通率（最高分量面积/总面积）
    main_ratio = (main_areas / total_areas) if total_areas else 0.0

    out = {
        "map": a.map or stats.get("name") or "",
        "entities": cls_counts,
        "materials": mat_counts,
        "hub": mhub,
        "m26_key_locks": {
            "wreck_targets": wreck_targets,
            "keydoors": [kv.get("targetname", "") for kv in keydoors],
            "keycards": [kv.get("targetname", "") for kv in keycards],
            "keytriggers": [kv.get("targetname", "") for kv in keytrigs],
            "keyrelays": [kv.get("targetname", "") for kv in keyrelays],
            "decorative_prop_door_rotating": deco_locks,
        },
        "route": route, "route_digest": route_digest,
        "open_grid_lights": {"count": len(grid), "bad": len(grid_bad), "sample": grid[:3]},
        "hoarding_func_brush": len(hoarding_brushes),
        "hoarding_shell_retires": shell_retires_hoarding,
        "metro_shell": {
            "savedPercent": metro_shell.get("savedPercent"),
            "rects": len(shell_rects),
            "perimeterBoxes": metro_shell.get("perimeterBoxes"),
        },
        "cycle_rank": cycle_rank, "cycle_rank_V": cycle_V, "cycle_rank_E": cycle_E,
        "nav_layers": dict(lay), "nav_layers_main": dict(lay_main),
        "nav_total": total_areas, "nav_main_areas": main_areas,
        "nav_main_ratio": round(main_ratio, 4),
        "nav_components": len(comp_sizes),
        "component_sizes": [{"rank": k[0], "comp_areas": k[1]} for k in sorted(comp_sizes, key=lambda x: -x[1])],
        "checks": checks,
    }
    json.dump(out, open(a.out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lines = ["# R603-Q4 metro 探针报告（%s）" % (out["map"] or "-"), "",
             "| 检查 | 结果 |", "|---|---|"]
    for k, v in checks.items():
        lines.append("| `%s` | **%s** |" % (k, v))
    lines += ["", "- 实体：`%s`" % json.dumps(cls_counts, ensure_ascii=False),
              "- 材质引用：`%s`" % json.dumps(mat_counts, ensure_ascii=False),
              "- 枢纽统计：`%s`" % json.dumps(mhub, ensure_ascii=False),
              "- NAV：总 %d / 主 %d（%.2f%%）/ 连通块 %d；逐层总 `%s`；主分量逐层 `%s`" % (
                  total_areas, main_areas, main_ratio * 100, len(comp_sizes),
                  json.dumps(dict(lay), ensure_ascii=False), json.dumps(dict(lay_main), ensure_ascii=False)),
              "- 开放层顶灯 z=-248：%d 盏（超标 %d）；样例 `%s`" % (
                  len(grid), len(grid_bad), json.dumps(grid[:2], ensure_ascii=False)),
              "- M28 围挡 func_brush：`%d` 个；并集壳退场分支：`%s`（savedPercent=%s rects=%d perimeterBoxes=%s）；M24 主分量无向图：V=%d E=%d cycle_rank=%s" % (
                  len(hoarding_brushes), shell_retires_hoarding, metro_shell.get("savedPercent"),
                  len(shell_rects), metro_shell.get("perimeterBoxes"), cycle_V, cycle_E, cycle_rank),
              "- route 摘要：`%s`；坐标 `%s`" % (route_digest, json.dumps(route, ensure_ascii=False)),
              ""]
    open(a.out_md, "w", encoding="utf-8").write("\n".join(lines))
    print("PROBE_Q4", out["map"], json.dumps(checks, ensure_ascii=False))
    print("NAV_LAYERS", json.dumps(dict(lay), ensure_ascii=False), "MAIN", json.dumps(dict(lay_main), ensure_ascii=False))

if __name__ == "__main__":
    main()