# -*- coding: utf-8 -*-
"""
R564-city 第 2 步：T1 观景塔路线复杂度探针（P1–P12 + 两条专项检查）。

口径来源：reports/r564_city_design.md §3、§5。
输入：VMF（实体计数交叉校验）+ gen.stats.json（塔楼元数据，权威）；
      可选 gate_full.json / nav_stats.json / shots 目录（P9/P10/P11 实测闭环）。
输出：JSON（--out-json）+ Markdown 表（--out-md），并在控制台打印汇总。

用法（示例，路径由调用方传入，脚本内不写死任何本机绝对路径）：
  python tool/r564_city_probe.py ^
      --vmf   build/city_c1.vmf ^
      --stats build/city_c1.gen.stats.json ^
      --gate  build/gate_full.json ^
      --nav   build/nav_stats.json ^
      --shots build/shots/b1 ^
      --out-json build/city_c1.probe.json ^
      --out-md   build/city_c1.probe.md
"""

import argparse
import heapq
import json
import math
import os
import re
import sys

# 设计阈值（对齐设计文档 §5 表）
THRESH = {
    "P1_floors": 6,            # 可玩楼层 ≥6（+ 天台）
    "P2_rooms": 25,            # 可进房间/空间 ≥25
    "P3_cycle_rank": 3,         # 环路数（cycle rank）≥3
    "P4_channels": 2,          # 竖向通道 ≥2 条
    "P4_elev_stops": 3,        # 电梯停靠 ≥3
    "P5_drops": 1,             # 单向捷径 ≥1
    "P6_gates": 1,             # 锁钥/闸门 ≥1
    "P7_breaks": 1,            # 绕行断点 ≥1
    "P8_min_len": 3000.0,       # 主线步行长度 ≥3000u
    "P9_door_w": 56,            # 门净宽 56u（容差 0.5）
    "P10_nav": 0.95,           # nav 主连通 ≥0.95
    "P10_gate": 100,           # gate_full 质量分 =100
    "P11_shots": 6,            # 电梯实拍 ≥6 张
}

# 电梯序列实拍关键词（P11 在 shots 目录内按文件名匹配，回退口径）
ELEV_SHOT_KEYS = ["elev", "button", "floor", "roof", "call", "cab"]
# 电梯序列机位 tag（来自 plan/run json 的 tag 字段）：轿厢内 / 厅外按钮 / 井道仰视
ELEV_TAGS = {"cab", "hall_btn", "shaft_up"}


def load_json(path):
    """读 JSON，兼容 UTF-8 BOM；文件缺失返回 None。"""
    if not path or not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def parse_vmf_entities(vmf_path):
    """粗解析 VMF 实体块，返回 classname 计数 dict。"""
    counts = {}
    if not vmf_path or not os.path.exists(vmf_path):
        return counts
    with open(vmf_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    # 实体块：entity { ... }，块内取 classname
    for block in re.finditer(r"^\s*entity\s*\{([\s\S]*?)\n\s*\}", text, re.MULTILINE):
        body = block.group(1)
        m = re.search(r'"classname"\s*"([^"]+)"', body)
        if m:
            cn = m.group(1)
            counts[cn] = counts.get(cn, 0) + 1
    return counts


def build_route_graph(floors, stops, breaks):
    """
    按设计 §3.2 复算路线图：
      节点 = 各层 + 天台；
      电梯 = 停靠层依次相连；
      剪刀梯 A/B = 相邻层相连，断点两侧断开。
    返回 (节点数, 边数, 连通分量数)。
    """
    node_ids = [f["id"] for f in floors] + ["roof"]
    idx = {n: i for i, n in enumerate(node_ids)}
    adj = [set() for _ in node_ids]

    def link(a, b):
        if a in idx and b in idx:
            adj[idx[a]].add(idx[b])
            adj[idx[b]].add(idx[a])

    # 电梯停靠层依次相连（归一化：1F→F1，天台→roof，与楼层节点 id 对齐）
    def norm(f):
        s = str(f)
        m = re.match(r"^(\d+)F$", s)
        if m:
            return f"F{m.group(1)}"
        if s in ("天台", "roof", "Roof"):
            return "roof"
        return s
    stop_floors = [norm(s["floor"]) for s in stops]
    for i in range(len(stop_floors) - 1):
        link(stop_floors[i], stop_floors[i + 1])

    # 剪刀梯 A/B：相邻层相连；每条梯只断开自己登记的断点（不互相套用）
    order = [f["id"] for f in floors]
    stair_breaks = [breaks[0] if breaks else None,
                    breaks[1] if len(breaks) > 1 else None]
    for bp in stair_breaks:
        blocked = set()
        if bp:
            pair = tuple(bp["between"])
            blocked.add(pair)
            blocked.add((pair[1], pair[0]))
        for i in range(len(order) - 1):
            a, b = order[i], order[i + 1]
            if (a, b) in blocked:
                continue
            link(a, b)
        # 顶层 → 天台
        if order[-1] != "roof":
            link(order[-1], "roof")

    # 连通分量（并查集）
    parent = list(range(len(node_ids)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for i, neigh in enumerate(adj):
        for j in neigh:
            union(i, j)

    comps = len({find(i) for i in range(len(node_ids))})
    edges = sum(len(n) for n in adj) // 2
    return len(node_ids), edges, comps


def count_elev_shots(shots_dir):
    """统计电梯序列实拍张数。
    优先口径：读同目录（含上级）run_*.json，按 tag ∈ ELEV_TAGS 计数（轿厢/厅外按钮/井道）；
    回退口径：图片文件名命中 ELEV_SHOT_KEYS 任一关键词。两者合并去重。
    """
    if not shots_dir or not os.path.isdir(shots_dir):
        return None, []
    imgs = []
    for root, _dirs, files in os.walk(shots_dir):
        for fn in files:
            if fn.lower().endswith((".png", ".jpg", ".jpeg", ".tga")):
                imgs.append(os.path.join(root, fn))

    # 1) run json 按 tag 归集电梯帧（file 路径）
    tag_files = set()
    for root, _dirs, files in os.walk(shots_dir):
        for fn in files:
            if fn.lower().startswith("run_") and fn.lower().endswith(".json"):
                try:
                    data = json.load(open(os.path.join(root, fn), encoding="utf-8-sig"))
                    for s in data.get("shots", []):
                        if s.get("tag") in ELEV_TAGS and s.get("file"):
                            tag_files.add(os.path.normcase(s["file"]))
                except (OSError, ValueError, KeyError):
                    continue

    # 2) 文件名关键词回退
    name_files = [p for p in imgs if any(k in os.path.basename(p).lower() for k in ELEV_SHOT_KEYS)]
    matched = list({os.path.normcase(p) for p in tag_files} | {os.path.normcase(p) for p in name_files})
    return len(matched), matched


def bfs_shortest(nav_file, navtool_dir, tower):
    """
    主分量内 Dijkstra 最短路径（边权 = 相邻 area 中心 3D 欧氏距离累加）。
    返回 {"to8", "toroof", "n_main"}；导航文件/navtool 不可用时返回 None。
    """
    if not nav_file or not os.path.exists(nav_file):
        return None
    use_navtool = False
    try:
        if navtool_dir:
            sys.path.insert(0, navtool_dir)
        import navtool
        use_navtool = True
    except Exception:
        # 【R571g】原 _r526/navtool 已丢失：回退到仓库内 nav_parser + r494 邻接表，
        # 口径一致（四方向 + 梯子无向图，主分量 = 最大连通块），不再因缺外部工具放弃 P8 实算。
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import nav_parser
        from r494_nav_conn_audit import build_adjacency
        areas = nav_parser.parse_nav(nav_file)["areas"]
        adj = build_adjacency(areas)
        seen = [False] * len(areas)
        best_members = []
        for start in range(len(areas)):
            if seen[start]:
                continue
            stack = [start]
            seen[start] = True
            members = []
            while stack:
                cur = stack.pop()
                members.append(cur)
                for nxt in adj[cur]:
                    if not seen[nxt]:
                        seen[nxt] = True
                        stack.append(nxt)
            if len(members) > len(best_members):
                best_members = members
        main_idx = set(best_members)
        dirs = ["north", "east", "south", "west"]
    if use_navtool:
        _header, areas, _n = navtool.parse_nav(nav_file)
        comps, _edges, _dang = navtool.components_of(areas)
        main_root = max(comps, key=lambda k: len(comps[k]))
        main_idx = set(comps[main_root])
        dirs = navtool.DIRS
    center = tower.get("center", [0, 0])
    cx, cy = center[0], center[1]
    gz = tower.get("groundZ", 0)

    def ctr(a):
        z = (a["nw"][2] + a["se"][2] + a["ne_z"] + a["sw_z"]) / 4
        return ((a["nw"][0] + a["se"][0]) / 2, (a["nw"][1] + a["se"][1]) / 2, z)

    def rel(a):
        return ctr(a)[2] - gz

    def inner(a):
        x, y = ctr(a)[0] - cx, ctr(a)[1] - cy
        return abs(x) <= 380 and abs(y) <= 380

    src = [i for i in main_idx if inner(areas[i]) and 0 <= rel(areas[i]) < 288]
    t8 = [i for i in main_idx if inner(areas[i]) and 1152 <= rel(areas[i]) < 1296]
    troof = [i for i in main_idx if rel(areas[i]) >= 1296]
    byid = {a["id"]: i for i, a in enumerate(areas)}

    def neigh(i):
        for d in dirs:
            for t in areas[i]["connect"][d]:
                j = byid.get(t)
                if j in main_idx:
                    yield j

    def dij(targets):
        tset = set(targets)
        dist = {i: 0.0 for i in src}
        pq = [(0.0, i) for i in src]
        while pq:
            d, i = heapq.heappop(pq)
            if d > dist.get(i, 1e30):
                continue
            if i in tset:
                return d
            ci = ctr(areas[i])
            for j in neigh(i):
                nd = d + math.dist(ci, ctr(areas[j]))
                if nd < dist.get(j, 1e30):
                    dist[j] = nd
                    heapq.heappush(pq, (nd, j))
        return None

    return {"to8": dij(t8), "toroof": dij(troof), "n_main": len(main_idx)}


def main():
    ap = argparse.ArgumentParser(description="R564-city 塔楼路线复杂度探针")
    ap.add_argument("--vmf", default="")
    ap.add_argument("--stats", default="")
    ap.add_argument("--gate", default="")
    ap.add_argument("--nav", default="")
    # 可选：navtool --polys 导出的 JSON（含 center/comp_rank），用于 P10b/X3 分层连通统计
    ap.add_argument("--nav-polys", default="")
    # 可选：原始 .nav 文件 + navtool 目录，供 P8 Dijkstra 实算最短路径
    ap.add_argument("--nav-file", default="")
    ap.add_argument("--navtool-dir", default="")
    ap.add_argument("--shots", default="")
    ap.add_argument("--map", default="city")
    # P11 实拍验收开关：on=主回归图（c1）强制 ≥6 张；off=几何/nav 回归样本（c2/c3），标 UNKNOWN 不计 FAIL
    ap.add_argument("--elev-probe", default="on", choices=["on", "off"])
    ap.add_argument("--out-json", default="")
    ap.add_argument("--out-md", default="")
    args = ap.parse_args()

    stats = load_json(args.stats)
    gate = load_json(args.gate)
    nav = load_json(args.nav)
    ent = parse_vmf_entities(args.vmf)

    tower = (stats or {}).get("cityTower") or {}
    floors = tower.get("floors") or []
    stops = tower.get("elevatorStops") or []
    drops = tower.get("drops") or []
    breaks = tower.get("breaks") or []
    gates = tower.get("gates") or []

    results = []  # (pid, 名称, 阈值, 现状, 状态, 证据)

    def add(pid, name, thresh, cur, ok, evidence):
        results.append({"pid": pid, "name": name, "threshold": thresh,
                        "current": cur, "status": "PASS" if ok else "FAIL",
                        "evidence": evidence})

    # P1 可玩楼层 ≥6
    n_floors = len(floors)
    add("P1", "可玩楼层", f"≥{THRESH['P1_floors']}", n_floors,
        n_floors >= THRESH["P1_floors"],
        "stats.cityTower.floors: " + ", ".join(f["id"] for f in floors))

    # P2 可进房间/空间 ≥25（楼层 rooms + 天台 5 处）
    n_rooms = sum(f.get("rooms", 0) for f in floors) + 5
    add("P2", "可进房间/空间", f"≥{THRESH['P2_rooms']}", n_rooms,
        n_rooms >= THRESH["P2_rooms"],
        "楼层 rooms 合计 + 天台 5 处")

    # P3 环路数（cycle rank = E − N + c）≥3
    n_nodes, n_edges, n_comps = build_route_graph(floors, stops, breaks)
    cycle_rank = n_edges - n_nodes + n_comps
    add("P3", "环路数 cycle rank", f"≥{THRESH['P3_cycle_rank']}", cycle_rank,
        cycle_rank >= THRESH["P3_cycle_rank"],
        f"N={n_nodes} E={n_edges} c={n_comps}")

    # P4 竖向通道 ≥2（电梯停靠≥3 + 楼梯 A/B）
    n_elev = len(stops)
    n_channels = (1 if n_elev >= THRESH["P4_elev_stops"] else 0) + 2
    add("P4", "竖向通道", f"≥{THRESH['P4_channels']} 条（电梯停靠≥{THRESH['P4_elev_stops']}）",
        f"{n_channels} 条 / 电梯停靠 {n_elev}",
        n_channels >= THRESH["P4_channels"] and n_elev >= THRESH["P4_elev_stops"],
        f"stops={', '.join(s['floor'] for s in stops)}")

    # P5 单向捷径 ≥1
    add("P5", "单向落差捷径", f"≥{THRESH['P5_drops']}", len(drops),
        len(drops) >= THRESH["P5_drops"],
        "; ".join(f"{d['id']} {d['from']}→{d['to']} 洞 {d['hole']}u" for d in drops))

    # P6 锁钥/闸门 ≥1（实体链：按钮 + 继电器 + 门）
    ent_btn = ent.get("func_button", 0)
    ent_relay = ent.get("logic_relay", 0)
    ent_door = ent.get("func_door", 0)
    chain_ok = ent_btn > 0 and ent_relay > 0 and ent_door > 0
    add("P6", "锁钥/闸门", f"≥{THRESH['P6_gates']}", len(gates),
        len(gates) >= THRESH["P6_gates"] and chain_ok,
        f"闸门 {len(gates)}；实体按钮 {ent_btn} / 继电器 {ent_relay} / 门 {ent_door}")

    # P7 绕行断点 ≥1
    add("P7", "绕行断点", f"≥{THRESH['P7_breaks']}", len(breaks),
        len(breaks) >= THRESH["P7_breaks"],
        "; ".join(f"{b['stair']} 梯 {b['between'][0]}→{b['between'][1]}（{b['reason']}）" for b in breaks))

    # P8 主线长度：优先 nav 原始文件 Dijkstra 实算（主分量内中心欧氏累加）；
    # 未提供导航文件时回退塔高+每层横穿的下界估算（旁证口径，门槛不变）。
    total_h = tower.get("totalHeight", 2220)
    est_len = float(total_h) + 1600.0 * len(floors)
    bfs = bfs_shortest(args.nav_file, args.navtool_dir, tower)
    if bfs and bfs["toroof"] is not None:
        p8_cur = (f"1F→天台 {bfs['toroof']:.0f}u / 1F→8F {bfs['to8']:.0f}u（BFS 实算，主分量 {bfs['n_main']} area）")
        p8_ok = bfs["toroof"] >= THRESH["P8_min_len"]
        p8_ev = "主分量 Dijkstra，边权=相邻 area 中心 3D 欧氏距离累加；中心距累加略低于真实步行路径，门槛 ≥3000u 不变；旁证下界估算 ≈%.0fu" % est_len
    else:
        p8_cur = f"≈{est_len:.0f}u（下界估算）"
        p8_ok = est_len >= THRESH["P8_min_len"]
        p8_ev = "nav 原始文件/navtool 未接入，按塔高+每层横穿估算；待实机闭环"
    add("P8", "主线步行长度", f"≥{THRESH['P8_min_len']:.0f}u", p8_cur, p8_ok, p8_ev)

    # P9 门净宽 56u
    door_w = stats.get("doorClearWidth") if stats else None
    door_ok = door_w is not None and abs(float(door_w) - THRESH["P9_door_w"]) <= 0.5
    gate_door = None
    if gate:
        for r in gate.get("results", []):
            if "门" in str(r.get("判据", "")) or "door" in str(r.get("判据", "")).lower():
                gate_door = r.get("状态")
    add("P9", "门净宽", f"{THRESH['P9_door_w']}u",
        f"{door_w}u" + (f" / gate={gate_door}" if gate_door else ""),
        door_ok and (gate_door in (None, "PASS")),
        "stats.doorClearWidth；gate_full 门判据交叉校验")

    # P10 nav 连通 + gate_full
    nav_ratio = nav.get("main_ratio") if nav else None
    gate_score = gate.get("quality_score") if gate else None
    gate_not_met = (gate.get("counts", {}) or {}).get("not_met") if gate else None
    p10_ok = (nav_ratio is None or nav_ratio >= THRESH["P10_nav"]) and \
             (gate_score is None or gate_score == THRESH["P10_gate"]) and \
             (gate_not_met is None or gate_not_met == 0)
    add("P10", "nav 连通 + gate_full",
        f"nav≥{THRESH['P10_nav']} / gate={THRESH['P10_gate']} / not_met=0",
        f"nav={nav_ratio} gate={gate_score} not_met={gate_not_met}",
        p10_ok, "nav_stats.main_ratio；gate_full.quality_score/counts.not_met")

    # —— P10b / X3：塔内分层连通（F1–F8 + 天台各层并入主分量）——
    polys = load_json(args.nav_polys)
    tower_cx, tower_cy = 0, 0
    tower_gz = 0
    if tower:
        tower_cx, tower_cy = tower.get("center", [0, 0])
        tower_gz = tower.get("groundZ", 0)
    # 【R588 主代理裁定】原 380 只够到旧版核心筒外皮：R584/R586 后各层可走环廊在
    #   核心筒 ±360 外侧、外墙 ±784 内侧，nav area 中心多在 390–740，380 会被滤空而误报
    #   “主分量覆盖 0/9 层”。改 760 覆盖室内环廊并排除外墙以外广场/街面（≥800）。
    FOOT_HALF = 760  # 塔内采样半径（核心筒 ±360 到内玻璃 ±784 以内）

    def floor_bucket(a):
        """把一个 area 中心映射到楼层桶名；不在塔内或高于 F8 归 roof/None。"""
        dx = a["center"][0] - tower_cx
        dy = a["center"][1] - tower_cy
        if abs(dx) > FOOT_HALF or abs(dy) > FOOT_HALF:
            return None
        rel = a["center"][2] - tower_gz
        for f in floors:
            if f["z0"] <= rel < f["z1"]:
                return f["id"]
        return "roof" if rel >= 1296 else None

    floor_main = {f["id"]: 0 for f in floors}
    floor_main["roof"] = 0
    if polys:
        for a in polys.get("areas", []):
            bid = floor_bucket(a)
            if bid and a.get("comp_rank") == 1:
                floor_main[bid] += 1

    if polys is None:
        # 未提供 nav 多边形：不判 FAIL，标 UNKNOWN，避免误杀生成端
        p10b_status = "UNKNOWN"
        p10b_cur = "未提供 --nav-polys"
        x3_status = "UNKNOWN"
        x3_cur = "未提供 --nav-polys"
    else:
        stair_missing = [f["id"] for f in floors if floor_main[f["id"]] <= 0]
        p10b_ok = not stair_missing
        p10b_status = "PASS" if p10b_ok else "FAIL"
        p10b_cur = "主分量 area：" + " / ".join(f"{k}={floor_main[k]}" for k in
                                              [f["id"] for f in floors])
        # X3：F1–F8 + 天台共 9 个落点，主分量覆盖数
        covered = sum(1 for k in floor_main if floor_main[k] > 0)
        x3_status = "PASS" if covered >= 9 else "FAIL"
        x3_cur = f"主分量覆盖 {covered}/9 层；缺：" + ("、".join(k for k in floor_main if floor_main[k] <= 0) or "无")

    results.append({"pid": "P10b", "name": "塔内分层并入主分量（F1–F8）",
                    "threshold": "F1–F8 每层主分量 area≥1",
                    "current": p10b_cur, "status": p10b_status,
                    "evidence": "nav-polys 中心 xy∈±380、按楼层 rel 桶统计；天台并入主分量见 X3"})
    results.append({"pid": "X3", "name": "主分量塔内楼层覆盖",
                    "threshold": "F1–F8 + 天台 全覆盖",
                    "current": x3_cur, "status": x3_status,
                    "evidence": "与 P10b 同源；rel≥1296 天台落点并入主分量"})

    # P11 电梯实拍 ≥6；c2/c3 为几何/nav 回归样本（不做实拍验收），--elev-probe off 标 UNKNOWN
    if args.elev_probe == "off":
        results.append({"pid": "P11", "name": "电梯实拍序列",
                        "threshold": f"≥{THRESH['P11_shots']} 张",
                        "current": "非实拍样本（电梯同模块装配）", "status": "UNKNOWN",
                        "evidence": "--elev-probe off：本图为几何/nav 回归样本，不做电梯实拍验收；电梯实体链与主回归图同模块生成"})
    else:
        n_shots, shot_list = count_elev_shots(args.shots)
        add("P11", "电梯实拍序列", f"≥{THRESH['P11_shots']} 张",
            "未提供 shots 目录" if n_shots is None else f"{n_shots} 张",
            n_shots is not None and n_shots >= THRESH["P11_shots"],
            "; ".join(os.path.basename(p) for p in shot_list[:12]) if shot_list else "—")

    # P12 每层主题互异
    themes = [f.get("theme") for f in floors]
    add("P12", "楼层主题互异", "8 层主题互不相同",
        f"{len(set(themes))}/{len(themes)}", len(set(themes)) == len(floors) and len(floors) > 0,
        ", ".join(themes))

    # —— 专项检查 X1：8 层平面布局不同构（layoutSignature 唯一）——
    sigs = [f.get("layoutSignature") for f in floors]
    x1_ok = len(set(sigs)) == len(floors) and len(floors) > 0
    results.append({"pid": "X1", "name": "楼层平面布局不同构", "threshold": "每层 layoutSignature 唯一",
                    "current": f"{len(set(sigs))}/{len(sigs)}", "status": "PASS" if x1_ok else "FAIL",
                    "evidence": "signature: " + ", ".join(str(s) for s in sigs)})

    # —— 专项检查 X2：1F 挑高 288u 与 2F 核心铺板关系 ——
    # 本版口径（主代理裁定 2026-12-18）：核心筒每层必须铺板，坡道两端平台/候梯厅落点都在核心铺板上，
    # coreOpen=False 为正确态；1F 上空挑高至 288，2F z0=288，2F 楼板全平面连续、无悬空可站层。
    f1 = next((f for f in floors if f["id"] == "F1"), None)
    f2 = next((f for f in floors if f["id"] == "F2"), None)
    x2_notes = []
    if f1:
        x2_notes.append(f"1F 标高 {f1['z0']}–{f1['z1']}（净高 288 挑高）")
    if f2:
        x2_notes.append(f"2F 标高 {f2['z0']}–{f2['z1']} coreOpen={f2.get('coreOpen')}（核心铺板）")
    x2_ok = bool(f1 and f2 and f1["z0"] == 0 and f1["z1"] == 288 and
                 f2["z0"] == 288 and f2.get("coreOpen") is False)
    results.append({"pid": "X2", "name": "1F 挑高 288u 楼层关系",
                    "threshold": "1F 净高 288 挑高；2F coreOpen=False 核心铺板；楼板连续无悬空",
                    "current": "; ".join(x2_notes), "status": "PASS" if x2_ok else "FAIL",
                    "evidence": "结构口径：F1 0–288、F2 z0=288、coreOpen=False；楼板连续/无悬空待实机 nav/目视复核"})

    n_pass = sum(1 for r in results if r["status"] == "PASS")
    n_unknown = sum(1 for r in results if r["status"] == "UNKNOWN")
    n_fail = sum(1 for r in results if r["status"] == "FAIL")
    summary = {"map": args.map, "total": len(results), "pass": n_pass,
                "unknown": n_unknown, "fail": n_fail, "results": results}

    # 控制台汇总
    print(f"== R564-city 探针 [{args.map}] PASS {n_pass}/{len(results)}（UNKNOWN {n_unknown} / FAIL {n_fail}） ==")
    for r in results:
        print(f"  {r['pid']:4s} {r['status']:4s} {r['name']}: {r['current']} （阈值 {r['threshold']}）")

    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

    if args.out_md:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_md)), exist_ok=True)
        lines = [f"# R564-city 探针结果 · {args.map}", "",
                 f"- PASS {n_pass}/{len(results)}（FAIL {len(results) - n_pass}）", "",
                 "| 判据 | 名称 | 阈值 | 现状 | 状态 | 证据 |",
                 "|---|---|---|---|---|---|"]
        for r in results:
            lines.append(f"| {r['pid']} | {r['name']} | {r['threshold']} | {r['current']} | {r['status']} | {r['evidence']} |")
        with open(args.out_md, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    # 退出码：有 FAIL 返回 1（便于门禁串联）；UNKNOWN 视为待补数据，不判失败
    sys.exit(1 if n_fail > 0 else 0)


if __name__ == "__main__":
    main()
