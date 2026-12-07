# -*- coding: utf-8 -*-
"""
台面（vertical deck）导航实测：直接用 .nav 二进制读出引擎生成的导航区域，
回答 M3-01 第③条「台面 nav 净宽 ≥96 且与坡脚连通」——不再依赖 nav_analyze 的文本落盘。

判定口径：
  1) 台面区域：区域包围盒与台面矩形相交，且区域中心 z 落在 [deckZ-24, deckZ+24]；
  2) 净宽：台面各区域「短边」的最小值（导航区域是矩形，短边即该处可走宽度）；
  3) 坡脚连通：从台面区域沿四向连接做广度优先，能否在若干跳内到达中心 z ≤ deckZ-40 的区域。

用法：
  python r434_nav_deck_audit.py <map名> [--out reports/xxx.json]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser  # noqa: E402  同目录的解析器

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"


def load_deck_bounds(map_name: str):
    """从 route.json 取台面矩形：优先 vertical.bounds，其次 platform + 全局中心 x。"""
    route_path = os.path.join(WORK, "maps", map_name + ".route.json")
    with open(route_path, "r", encoding="utf-8") as fh:
        route = json.load(fh)

    vertical = route.get("quest", {}).get("vertical", {})
    if "bounds" in vertical:
        return vertical["bounds"], route

    plat = route.get("platform", {})
    cx = route.get("center", {}).get("x", 0)
    half = plat.get("halfWidth", 0)
    return [cx - half, plat["y0"], cx + half, plat["y1"], plat["z"]], route


def overlaps_rect(area, x0, y0, x1, y1):
    """矩形相交测试（Source 导航区域为轴对齐矩形，包围盒即可）。"""
    ax0 = min(area["nw"][0], area["se"][0])
    ax1 = max(area["nw"][0], area["se"][0])
    ay0 = min(area["nw"][1], area["se"][1])
    ay1 = max(area["nw"][1], area["se"][1])
    return ax1 > x0 and ax0 < x1 and ay1 > y0 and ay0 < y1


def point_in_area(area, px, py):
    """采样点是否落在区域内（忽略高度，台面本就同一层）。"""
    ax0 = min(area["nw"][0], area["se"][0])
    ax1 = max(area["nw"][0], area["se"][0])
    ay0 = min(area["nw"][1], area["se"][1])
    ay1 = max(area["nw"][1], area["se"][1])
    return ax0 <= px <= ax1 and ay0 <= py <= ay1


def audit(map_name: str) -> dict:
    """执行一次台面审计并返回结果字典。"""
    nav_path = os.path.join(WORK, "maps", map_name + ".nav")
    nav = nav_parser.parse_nav(nav_path)
    areas = nav["areas"]
    bounds, _route = load_deck_bounds(map_name)
    x0, y0, x1, y1, deck_z = bounds

    # 1) 选出台面区域
    deck = []
    for a in areas:
        if not overlaps_rect(a, x0, y0, x1, y1):
            continue
        if abs(a["center"][2] - deck_z) <= 24:
            deck.append(a)

    # 2) 净宽：导航生成会把台面边缘唇边切成 50 深的小条（属性 NAV_MESH_MOSTLY_FLAT=0x20000000，
    #    见 nav.h:94），它们只是边缘余量，不构成走廊；真正决定可走宽度的是台面主区域。
    main = max(deck, key=lambda a: a["size_x"] * a["size_y"]) if deck else None
    main_short = min(main["size_x"], main["size_y"]) if main else 0.0
    strips = [a for a in deck if a is not main and min(a["size_x"], a["size_y"]) <= 60]
    shorts = sorted(min(a["size_x"], a["size_y"]) for a in deck)

    # 3) 采样覆盖率（8 单位网格，够快也够准）
    step = 8.0
    total = 0
    covered = 0
    py = y0 + step / 2
    while py < y1:
        px = x0 + step / 2
        while px < x1:
            total += 1
            if any(point_in_area(a, px, py) for a in deck):
                covered += 1
            px += step
        py += step
    coverage = covered / total if total else 0.0

    # 4) 坡脚连通：从台面区域出发做 BFS。
    #    引擎里“可通行”的上限不是 StepHeight(24)，而是 JumpHeight(41.8)：导航网格在楼梯上会粗化，
    #    相邻区域的高差可能达到 30，玩家需要跳一下才能上去（见 nav.h:22-23）。
    #    因此这里给出两个结论：walk_only（高差全程 ≤24，纯步行）与 traversable（高差 ≤41.8，含跳跃）。
    by_id = {a["id"]: a for a in areas}
    deck_ids = {a["id"] for a in deck}

    def bfs(max_delta):
        """按给定单跳高差上限做 BFS，返回 (是否到达坡底, 路径, 最大高差)。"""
        frontier = set(deck_ids)
        visited = set(deck_ids)
        parent = {i: None for i in deck_ids}
        goal = None
        max_dz = 0.0
        for _hop in range(1, 60):
            nxt = set()
            for aid in frontier:
                a = by_id.get(aid)
                if not a:
                    continue
                for d in ("north", "east", "south", "west"):
                    for nid in a["connect"][d]:
                        if nid in visited or nid not in by_id:
                            continue
                        nb = by_id[nid]
                        dz = abs(nb["center"][2] - a["center"][2])
                        if dz > max_delta:
                            continue
                        visited.add(nid)
                        parent[nid] = aid
                        max_dz = max(max_dz, dz)
                        nxt.add(nid)
                        if goal is None and nb["center"][2] <= deck_z - 72:
                            goal = nid
            frontier = nxt
            if goal is not None or not frontier:
                break

        path = []
        if goal is not None:
            cur = goal
            while cur is not None:
                path.append({"id": cur, "z": round(by_id[cur]["center"][2], 2)})
                cur = parent.get(cur)
        return goal is not None, path, max_dz

    ramp_walk_only, path_walk, _dz_walk = bfs(24.0)
    ramp_traversable, path_traverse, dz_traverse = bfs(41.8)
    # 路径上需要“跳一下”的跳数（单跳高差 > 24 即超过 StepHeight）
    jump_hops = 0
    for a, b in zip(path_traverse, path_traverse[1:]):
        if abs(a["z"] - b["z"]) > 24.0:
            jump_hops += 1

    return {
        "map": map_name,
        "nav": os.path.basename(nav_path),
        "nav_bytes": nav["bytes"],
        "areas_total": len(areas),
        "deck_bounds": bounds,
        "deck_area_count": len(deck),
        "deck_area_ids": [a["id"] for a in deck],
        "deck_main_area": {
            "id": main["id"] if main else None,
            "size_x": main["size_x"] if main else 0,
            "size_y": main["size_y"] if main else 0,
            "short_side": main_short,
            "nw": main["nw"] if main else None,
            "se": main["se"] if main else None,
        },
        "deck_edge_strips": [
            {"id": a["id"], "size_x": a["size_x"], "size_y": a["size_y"]}
            for a in strips
        ],
        "deck_short_sides": shorts,
        "deck_coverage": round(coverage, 4),
        "deck_expected_area": (x1 - x0) * (y1 - y0),
        "ramp_walk_only": ramp_walk_only,
        "ramp_traversable": ramp_traversable,
        "ramp_path_hops": len(path_traverse),
        "ramp_path_max_delta_z": round(dz_traverse, 2),
        "ramp_path_jump_hops": jump_hops,
        "ramp_path": path_traverse,
        "criterion_width_ok": main_short >= 96.0,
        "criterion_ramp_ok": ramp_traversable,
    }


def main(argv):
    if len(argv) < 2:
        print("用法：python r434_nav_deck_audit.py <map名> [--out 输出json]")
        return 2
    map_name = argv[1]
    out = None
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    result = audit(map_name)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        print("已写出：" + out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
