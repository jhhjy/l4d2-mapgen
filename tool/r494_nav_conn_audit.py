# -*- coding: utf-8 -*-
"""
r494_nav_conn_audit.py —— NAV 连通性审计（比 r435_nav_lint 的 orphan 更直白）

为什么另写一个：
  r435_nav_lint.py 的 orphan 有种子口径问题——它先找带 SPAWN_PLAYER_START /
  CHECKPOINT / FINALE 属性的区域做洪泛起点，找不到就退化成「最大连通块」。
  我们生成器直出的图 attr 与 spawn_attr 恒为 0（引擎的 nav_generate 没有把
  info_player_start 转成 nav 属性），所以 orphan 数其实等于「除最大块以外的
  全部区域」，数值能看但没有解释力。
  本脚本换一个不可争辩的口径：直接数连通块，并给出每块的规模与高度范围。
  块数 = 玩家（和 BOT）在物理上能走到的互不相通区域数量。

依据源码（D:\\L4D2_Work\\l4d2_src\\l4d2_src-main）：
  game/server/nav.h            CNavArea::m_connect 四个方向 + ladder 连接
  game/server/terror/terrornavchecker.cpp   引擎自检里 orphan / 连通的口径
  game/server/nav_generate.cpp GenerationStepSize=25、nav_area_max_size=50
  game/server/nav_area.cpp:678 电梯层匹配告警（本脚本不查，属另一类）

用法：
  python tool/r494_nav_conn_audit.py <a.nav> [<b.nav> ...] [--json out.json] [--top 6]
输出：
  每个文件一行摘要 + 最大 N 个连通块明细（区域数、z 范围、包围盒）
本文件所有函数带中文注释。
"""
import json
import sys
from collections import deque
from typing import Any, Dict, List, Tuple

# 把同目录的解析器引进来（同工程内复用，避免再造一个二进制读取器）
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser  # noqa: E402


def build_adjacency(areas: List[Dict[str, Any]]) -> Dict[int, set]:
    """把 .nav 的四方向连接 + 梯子连接建成无向邻接表。

    注意：源码里连接是「有方向」的（north/east/south/west 各存一份），
    但连通性判断要按无向处理——A 的 north 里有 B，等价于 A、B 相接。
    """
    count = len(areas)
    index_of = {}  # 区域 id → 数组下标（.nav 的 id 是 1 起连续编号，仍做一次映射防错）
    for i, a in enumerate(areas):
        index_of[a["id"]] = i

    adj: Dict[int, set] = {i: set() for i in range(count)}

    def link(a_id: int, b_id: int) -> None:
        """双向连一条边；任一端不存在就忽略（脏数据不该让整轮审计崩掉）。"""
        if a_id not in index_of or b_id not in index_of:
            return
        i, j = index_of[a_id], index_of[b_id]
        if i == j:
            return
        adj[i].add(j)
        adj[j].add(i)

    for a in areas:
        conn = a.get("connect") or {}
        for direction in ("north", "east", "south", "west"):
            for other in conn.get(direction, []) or []:
                link(a["id"], other)
        # 梯子连接：[[上/下区域...], [...]]，两类都算连通
        for group in (a.get("ladder_conn") or []):
            for other in group or []:
                link(a["id"], other)
    return adj


def components(areas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """BFS 求连通块，返回每块的区域数、z 范围、包围盒与代表区域坐标。"""
    adj = build_adjacency(areas)
    seen = [False] * len(areas)
    comps: List[Dict[str, Any]] = []

    for start in range(len(areas)):
        if seen[start]:
            continue
        queue = deque([start])
        seen[start] = True
        members = []
        while queue:
            cur = queue.popleft()
            members.append(cur)
            for nxt in adj[cur]:
                if not seen[nxt]:
                    seen[nxt] = True
                    queue.append(nxt)

        zs = [areas[m]["center"][2] for m in members]
        xs = [areas[m]["center"][0] for m in members]
        ys = [areas[m]["center"][1] for m in members]
        comps.append({
            "areas": len(members),
            # z 跨度用来判断「是不是一层甲板/一层站台自成一岛」
            "z_min": round(min(zs), 2),
            "z_max": round(max(zs), 2),
            "z_span": round(max(zs) - min(zs), 2),
            "x_min": round(min(xs), 2),
            "x_max": round(max(xs), 2),
            "y_min": round(min(ys), 2),
            "y_max": round(max(ys), 2),
            # 代表点取该块里面积最大的区域，便于人工在 Hammer 里定位
            "seed_area_id": areas[_largest(areas, members)]["id"],
        })

    comps.sort(key=lambda c: c["areas"], reverse=True)
    return comps


def _largest(areas: List[Dict[str, Any]], members: List[int]) -> int:
    """在一组下标里挑面积最大的那个区域的数组下标。"""
    best = members[0]
    best_area = 0.0
    for m in members:
        a = areas[m]
        area = float(a.get("size_x") or 0) * float(a.get("size_y") or 0)
        if area > best_area:
            best_area, best = area, m
    return best


def audit_one(path: str) -> Dict[str, Any]:
    """读一个 .nav 并返回审计结果；解析失败时写 error 而不是抛给上层。"""
    try:
        # 解析器入口名为 parse_nav（见 tool/nav_parser.py 第 165 行）
        parsed = nav_parser.parse_nav(path)
        areas = parsed["areas"]
    except Exception as exc:  # 解析器越界会抛 ValueError，这里兜住以便批量跑
        return {"file": path, "error": "%s: %s" % (type(exc).__name__, exc)}

    comps = components(areas)
    total = len(areas)
    biggest = comps[0]["areas"] if comps else 0
    return {
        "file": path,
        "areas": total,
        "components": len(comps),
        # 最大块占比：越接近 1 说明越像一张「一整块可走」的图
        "main_share": round(biggest / total, 4) if total else 0.0,
        "outside_main": total - biggest,
        "ladders": len(parsed.get("ladders") or []),
        "detail": comps,
    }


def main(argv: List[str]) -> int:
    """命令行入口：批量跑并打印摘要，--json 时另存明细。"""
    files: List[str] = []
    out_json = None
    top = 6
    i = 1
    while i < len(argv):
        tok = argv[i]
        if tok == "--json" and i + 1 < len(argv):
            out_json = argv[i + 1]
            i += 2
        elif tok == "--top" and i + 1 < len(argv):
            top = int(argv[i + 1])
            i += 2
        else:
            files.append(tok)
            i += 1

    if not files:
        print("用法：python tool/r494_nav_conn_audit.py <a.nav> [<b.nav> ...] [--json out.json] [--top 6]")
        return 2

    results = [audit_one(f) for f in files]

    print("%-46s %6s %5s %8s %8s %6s" % ("file", "areas", "comps", "main%", "outside", "ladder"))
    for r in results:
        name = os.path.basename(r["file"])
        if "error" in r:
            print("%-46s  解析失败：%s" % (name, r["error"]))
            continue
        print("%-46s %6d %5d %8.1f %8d %6d" % (
            name, r["areas"], r["components"], r["main_share"] * 100, r["outside_main"], r["ladders"]))

    for r in results:
        if "error" in r:
            continue
        print("\n== %s ：%d 块，前 %d 块明细 ==" % (os.path.basename(r["file"]), r["components"], min(top, len(r["detail"]))))
        for idx, c in enumerate(r["detail"][:top], 1):
            print("  #%d 区域 %4d  z %.1f~%.1f (跨度 %.1f)  x %.0f~%.0f y %.0f~%.0f  代表区域 id=%d" % (
                idx, c["areas"], c["z_min"], c["z_max"], c["z_span"],
                c["x_min"], c["x_max"], c["y_min"], c["y_max"], c["seed_area_id"]))

    if out_json:
        with open(out_json, "w", encoding="utf-8") as fp:
            json.dump(results, fp, ensure_ascii=False, indent=1)
        print("\n已写出：%s" % out_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
