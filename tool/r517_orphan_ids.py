# -*- coding: utf-8 -*-
"""裁定29 第5步：离线分析 NAV 的连通分量，挑出主分量之外的孤立分量（orphan），
导出供引擎 nav_add_to_selected_set_by_id 批量选中的 ID 清单 + 可 exec 的 cfg。
主分量 = 最大连通分量（2903 区）；其余分量即待清理孤立区。
用法：python r517_orphan_ids.py <nav> [--cfg out.cfg] [--ids out.txt]
不改任何几何；只做连通性分析。
"""
import sys, os, json
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser

nav = nav_parser.parse_nav(sys.argv[1])
areas = nav["areas"]
by_id = {a["id"]: a for a in areas}

# 建无向邻接（四方向连接表）
adj = {a["id"]: set() for a in areas}
for a in areas:
    for d in ("north", "east", "south", "west"):
        for t in a["connect"].get(d, []):
            if t in adj:
                adj[a["id"]].add(t)
                adj[t].add(a["id"])

# BFS 分分量
seen = set()
comps = []
for start in adj:
    if start in seen:
        continue
    q = deque([start]); seen.add(start); comp = []
    while q:
        cur = q.popleft(); comp.append(cur)
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb); q.append(nb)
    comps.append(sorted(comp))

comps.sort(key=len, reverse=True)
main = set(comps[0])
orphan_ids = [i for c in comps[1:] for i in c]

print("总区数=%d 主分量=%d 孤立分量数=%d 孤立区数=%d" % (
    len(areas), len(comps[0]), len(comps) - 1, len(orphan_ids)))
print("各小分量大小:", [len(c) for c in comps[1:]])

# 导出 cfg：清选中集 → 逐个 by_id 加入 → nav_delete → nav_analyze → nav_save
if "--cfg" in sys.argv:
    cfg = sys.argv[sys.argv.index("--cfg") + 1]
    lines = ["// 裁定29 第5步：孤立区批量清理（nav_add_to_selected_set_by_id 批量 + nav_delete）",
             "sv_cheats 1", "nav_edit 1", "nav_clear_selected_set"]
    for i in orphan_ids:
        lines.append("nav_add_to_selected_set_by_id %d" % i)
    lines += ["echo ORPHAN_SELECTED_COUNT_%d" % len(orphan_ids),
              "nav_delete", "nav_analyze", "nav_save", "echo ORPHAN_CLEAN_DONE"]
    open(cfg, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("cfg written:", cfg)

if "--ids" in sys.argv:
    ids = sys.argv[sys.argv.index("--ids") + 1]
    open(ids, "w").write("\n".join(str(i) for i in orphan_ids))
    print("ids written:", ids)
