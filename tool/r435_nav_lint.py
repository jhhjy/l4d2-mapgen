# -*- coding: utf-8 -*-
"""
r435_nav_lint.py —— 离线导航网格体检器（把引擎 nav_trouble_report 的口径搬到 Python）

依据源码：
  game/server/terror/terrornavchecker.cpp     引擎自检项与阈值
  game/server/nav.h                           StepHeight / JumpHeight / CliffHeight / 属性位
  game/server/nav_generate.cpp                GenerationStepSize=25、nav_area_max_size=50
  game/server/terrornav.h                     SPAWN_* 属性位

本脚本只用 .nav 里的几何与连接数据（不需要 BSP、不需要进游戏），
能查的项与引擎一致；需要 raycast 的三项（浮空、不可走连接、长距离同高连接）
引擎要在 BSP 里打 hull，离线只能按几何近似，因此本脚本不输出这三项，
避免误报——它们的结论仍以游戏内 nav_trouble_report 为准。

检查项（与 terrornavchecker.cpp 一一对应）：
  1 orphan              连通性：从出生/检查点洪泛，未被覆盖的区域
  2 tiny                尺寸 < 1 的区域（引擎 flSideTooShort=1.0）
  3 corner_to_corner    相邻区域共享边宽度 < 1（引擎 halfWidth<1.0）
  4 double_connection   同一邻居出现在两个方向（引擎 Double connections）
  5 long_vertical       边缘 Z 差 > 180（引擎 MAX_CONNECTION_Z_GAP）
  6 short_vertical_one_way  单向连接且 |Δz| <= 32（引擎 ONE_WAY_CONNECTION_RESTRICTED_HEIGHT）
  7 overlap             两块区域 2D 相交且 Z 区间重叠（引擎 Overlap check 的几何口径）
  8 ladder_disconnected 梯子进出不配对（引擎 Disconnected ladder check）
  9 ladder_overlap      两把梯子上下端点距离都 < 50（引擎 tolerance=GenerationStepSize*2）
 10 missing_population 有 Place 但本区 place=0（引擎 Missing population check）

用法：
  python r435_nav_lint.py <a.nav> [<b.nav> ...] [--json out.json] [--top 8]
所有函数带中文注释。
"""
import json
import os
import struct
import sys
from collections import defaultdict, deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser as P

# ---- 引擎常量（nav.h / nav_generate.cpp / terrornavchecker.cpp）----
STEP_HEIGHT = 24.0          # INFESTED_DLL 分支
JUMP_HEIGHT = 41.8          # 只用于"跳连接生成"，不是 BOT 上限
GEN_STEP = 25.0             # GenerationStepSize
ONE_WAY_MAX_DZ = 32.0       # 短距离单向连接阈值
MAX_CONN_Z_GAP = 180.0      # 长垂直连接阈值
LADDER_TOL = GEN_STEP * 2   # 50，梯子重叠判定与"不可爬"包围盒放大
TINY_SIDE = 1.0

SPAWN_PLAYER_START = 0x00000080
SPAWN_CHECKPOINT = 0x00000800
SPAWN_FINALE = 0x00000040
SPAWN_BATTLEFIELD = 0x00000100
SPAWN_RESCUE_VEHICLE = 0x00008000

DIRS = ("north", "east", "south", "west")


def rect(a):
    """取区域的 2D 包围矩形（x0,y0,x1,y1）。nav 区域的四角由 nw/se 与两个隐式高度组成。"""
    x0, x1 = sorted((a["nw"][0], a["se"][0]))
    y0, y1 = sorted((a["nw"][1], a["se"][1]))
    return x0, y0, x1, y1


def edge_z_at(a, other, direction):
    """估算 a 朝向 direction 那条边、在接缝处的高度。
    区域四角高度：NW=nw.z，NE=ne_z，SE=se.z，SW=sw_z；沿边线性插值。
    """
    x0, y0, x1, y1 = rect(a)
    xo0, yo0, xo1, yo1 = rect(other)
    if direction == "north":
        ya = y0
        # 接缝 x 区间中点
        xm = (max(x0, xo0) + min(x1, xo1)) / 2.0
        znw, zne = a["nw"][2], a["ne_z"]
    elif direction == "south":
        ya = y1
        xm = (max(x0, xo0) + min(x1, xo1)) / 2.0
        znw, zne = a["sw_z"], a["se"][2]
    elif direction == "east":
        ya = y1
        xm = x1
        ym = (max(y0, yo0) + min(y1, yo1)) / 2.0
        # east 边的两端是 NE(y0) 与 SE(y1)
        znw, zne = a["ne_z"], a["se"][2]
        t = 0.0 if y1 == y0 else (ym - y0) / (y1 - y0)
        return znw + (zne - znw) * t
    else:  # west
        ya = y1
        xm = x0
        ym = (max(y0, yo0) + min(y1, yo1)) / 2.0
        znw, zne = a["nw"][2], a["sw_z"]
        t = 0.0 if y1 == y0 else (ym - y0) / (y1 - y0)
        return znw + (zne - znw) * t

    # north/south：沿 x 线性插值
    width = x1 - x0
    t = 0.0 if width == 0 else (xm - x0) / width
    return znw + (zne - znw) * t


def edge_overlap(a, b, direction):
    """返回 a 在 direction 方向与 b 共享边的重叠宽度（负值表示错开）。"""
    ax0, ay0, ax1, ay1 = rect(a)
    bx0, by0, bx1, by1 = rect(b)
    if direction in ("north", "south"):
        return min(ax1, bx1) - max(ax0, bx0)
    return min(ay1, by1) - max(ay0, by0)


def z_range(a):
    """区域的三维 Z 区间（四个角的最小/最大）。"""
    zs = [a["nw"][2], a["ne_z"], a["se"][2], a["sw_z"]]
    return min(zs), max(zs)


def check_one(nav):
    """对一份已解析的 nav 做全部离线检查，返回统计与明细。"""
    areas = nav["areas"]
    by_id = {a["id"]: a for a in areas}
    results = defaultdict(list)
    stats = {}

    # ---------- 1. tiny ----------
    for a in areas:
        if a["size_x"] < TINY_SIDE or a["size_y"] < TINY_SIDE:
            results["tiny"].append({"id": a["id"], "size": [a["size_x"], a["size_y"]]})

    # ---------- 2. 连接类检查 ----------
    reverse = defaultdict(set)
    for a in areas:
        for d in DIRS:
            for nid in a["connect"][d]:
                reverse[nid].add(a["id"])

    for a in areas:
        seen_neighbor_dirs = defaultdict(list)
        for d in DIRS:
            for nid in a["connect"][d]:
                b = by_id.get(nid)
                if b is None:
                    results["dangling_connection"].append({"from": a["id"], "to": nid})
                    continue
                seen_neighbor_dirs[nid].append(d)
                ov = edge_overlap(a, b, d)
                if ov < 1.0:
                    results["corner_to_corner"].append(
                        {"a": a["id"], "b": nid, "dir": d, "overlap": round(ov, 2)})
                za = edge_z_at(a, b, d)
                zb = edge_z_at(b, a, {"north": "south", "south": "north",
                                      "east": "west", "west": "east"}[d])
                dz = zb - za
                if abs(dz) > MAX_CONN_Z_GAP:
                    results["long_vertical"].append(
                        {"a": a["id"], "b": nid, "dir": d, "dz": round(dz, 2)})
                # 单向：b 的对面方向里没有 a
                opp = {"north": "south", "south": "north", "east": "west", "west": "east"}[d]
                if a["id"] not in b["connect"][opp] and abs(dz) <= ONE_WAY_MAX_DZ:
                    results["short_vertical_one_way"].append(
                        {"a": a["id"], "b": nid, "dir": d, "dz": round(dz, 2)})
        for nid, ds in seen_neighbor_dirs.items():
            if len(ds) > 1:
                results["double_connection"].append({"a": a["id"], "b": nid, "dirs": ds})

    # ---------- 3. overlap（矩形相交且 Z 重叠） ----------
    # 用按 x 排序的扫描，避免 661 区以上的两两比较退化；这里区域规模不大，直接双循环更直观。
    for i in range(len(areas)):
        a = areas[i]
        ax0, ay0, ax1, ay1 = rect(a)
        az0, az1 = z_range(a)
        for j in range(i + 1, len(areas)):
            b = areas[j]
            bx0, by0, bx1, by1 = rect(b)
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > 1.0 and oy > 1.0:
                bz0, bz1 = z_range(b)
                oz = min(az1, bz1) - max(az0, bz0)
                if oz > 1.0:
                    results["overlap"].append(
                        {"a": a["id"], "b": b["id"], "ox": round(ox, 1), "oy": round(oy, 1)})

    # ---------- 4. 连通性（无向洪泛） ----------
    adj = defaultdict(set)
    for a in areas:
        for d in DIRS:
            for nid in a["connect"][d]:
                if nid in by_id:
                    adj[a["id"]].add(nid)
                    adj[nid].add(a["id"])

    starts = [a["id"] for a in areas
              if a["spawn_attr"] & (SPAWN_PLAYER_START | SPAWN_CHECKPOINT | SPAWN_FINALE
                                    | SPAWN_BATTLEFIELD | SPAWN_RESCUE_VEHICLE)]
    if not starts:
        # 没有出生属性时，用面积最大的区域当种子（引擎也是用 checkpoint 的最大区域）
        biggest = max(areas, key=lambda x: (x["size_x"] * x["size_y"], x["light"][0]))
        starts = [biggest["id"]]

    seen = set(starts)
    dq = deque(starts)
    while dq:
        cur = dq.popleft()
        for nxt in adj[cur]:
            if nxt not in seen:
                seen.add(nxt)
                dq.append(nxt)
    orphans = [a["id"] for a in areas if a["id"] not in seen]
    # 连通块数量（比 orphan 更直观）
    comp = 0
    seen2 = set()
    for a in areas:
        if a["id"] in seen2:
            continue
        comp += 1
        dq = deque([a["id"]])
        seen2.add(a["id"])
        while dq:
            cur = dq.popleft()
            for nxt in adj[cur]:
                if nxt not in seen2:
                    seen2.add(nxt)
                    dq.append(nxt)
    results["orphan"] = [{"id": i} for i in orphans]
    stats["components"] = comp
    stats["seed_areas"] = starts[:4]

    # ---------- 5. 梯子 ----------
    for L in nav["ladders"]:
        conn = L["conn"]
        out_top = any(conn[:4])
        out_bot = bool(conn[4])
        in_top = any(L["id"] in a["ladder_conn"][1] for a in areas)
        in_bot = any(L["id"] in a["ladder_conn"][0] for a in areas)
        if (in_top and not out_bot) or (in_bot and not out_top) or (not out_top and not out_bot):
            results["ladder_disconnected"].append(
                {"id": L["id"], "top": L["top"], "bottom": L["bottom"]})
    for i in range(len(nav["ladders"])):
        for j in range(i + 1, len(nav["ladders"])):
            L1, L2 = nav["ladders"][i], nav["ladders"][j]
            dt = sum((L1["top"][k] - L2["top"][k]) ** 2 for k in range(3)) ** 0.5
            db = sum((L1["bottom"][k] - L2["bottom"][k]) ** 2 for k in range(3)) ** 0.5
            if dt < LADDER_TOL and db < LADDER_TOL:
                results["ladder_overlap"].append({"a": L1["id"], "b": L2["id"]})

    # ---------- 6. missing population ----------
    any_place = any(a["place"] != 0 for a in areas)
    if any_place:
        for a in areas:
            if a["place"] == 0:
                results["missing_population"].append({"id": a["id"]})

    for k in ("tiny", "corner_to_corner", "double_connection", "long_vertical",
              "short_vertical_one_way", "overlap", "orphan", "ladder_disconnected",
              "ladder_overlap", "missing_population", "dangling_connection"):
        stats[k] = len(results.get(k, []))
    return stats, results


def main(argv):
    if len(argv) < 2:
        print("用法：python r435_nav_lint.py <a.nav> [<b.nav> ...] [--json out.json] [--top N]")
        return 2
    # 手工解析参数：--json/--top 后面跟的是值，不能当成文件名
    files = []
    out_json = None
    top = 6
    i = 1
    while i < len(argv):
        tok = argv[i]
        if tok == "--json":
            out_json = argv[i + 1]
            i += 2
        elif tok == "--top":
            top = int(argv[i + 1])
            i += 2
        elif tok.startswith("--"):
            i += 1
        else:
            files.append(tok)
            i += 1

    report = {}
    for path in files:
        try:
            nav = P.parse_nav(path)
            stats, res = check_one(nav)
            report[os.path.basename(path)] = {
                "areas": len(nav["areas"]),
                "ladders": len(nav["ladders"]),
                "bytes": nav["bytes"],
                "stats": stats,
                "detail": {k: v[:top] for k, v in res.items() if v},
            }
            line = "%-26s areas=%4d comps=%2d orphan=%3d corner=%3d double=%3d oneway=%3d longZ=%2d overlap=%3d lad=%d" % (
                os.path.basename(path), len(nav["areas"]), stats["components"],
                stats["orphan"], stats["corner_to_corner"], stats["double_connection"],
                stats["short_vertical_one_way"], stats["long_vertical"], stats["overlap"],
                stats["ladder_disconnected"] + stats["ladder_overlap"])
            print(line)
        except Exception as e:
            print("%-26s 解析失败：%s" % (os.path.basename(path), e))
            report[os.path.basename(path)] = {"error": str(e)}

    if out_json:
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=1)
        print("已写出：" + out_json)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
