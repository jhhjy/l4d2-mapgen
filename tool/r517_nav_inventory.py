# -*- coding: utf-8 -*-
# =============================================================================
# r517_nav_inventory.py —— 裁定39 补刀版：15 图 NAV 多根并列清账清单（只列不动生成）
#
# 口径（写进产物 md 顶部，加粗）：
#   本清单出来之前，任何「这 15 图连通率如何」的旧数字一律标注「基于缺失 nav，不可引用」；
#   已出的 6 张 NAV 图统计只能作「该图自身可达」，不许拿去做 15 图整体连通结论。
#   本清单与 batch15\_batch_index.md 的 6 张可用图必须对得上；对不上就写明差在哪一版。
#
# 搜索根（多根并列，按优先级从高到低；每根都扫，行级 search_root 写清实际命中根）：
#   P0 引擎落盘  D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps  (engine，最高)
#   P1 活跃根    D:\L4D2_Work\_r517                                          (active)
#   P2 重包根    D:\L4D2_Work\repo_heavy                                      (repo)
#   P3 历史归档  D:\L4D2_Work\_r511                                          (history)
#   P4 历史归档  D:\L4D2_Work\_r516                                          (history)
# 同图多版本：每个版本一行（path 带完整路径，备注参与判定的是哪一版）；
#   参与判定版本 = 最高优先级根内 mtime 最新者。
#
# verdict（仅对参与判定版本）：
#   可用      —— 命中 .nav 且 parse_nav 实读区数 > 0
#   空网42B   —— 命中 .nav 但字节 == 42，或实读区数 == 0
#   缺失      —— 所有根都没有该图 .nav（且配套 BSP 在）
#   无BSP     —— 所有根无 .nav 且配套 BSP 也找不到
#
# 只读：不改 BSP/NAV/VMF、不编译、不启游戏、不占实例、不解包 vpk。
# 产出：
#   reports\r517_nav_inventory_15.csv  列固定 map,has_nav,bytes,areas,is_42b,mtime,path,search_root,verdict
#   reports\r517_nav_inventory_15.md   中文说明 + 汇总计数 + 别名 + 对账 + 重生成队列（只排不执行）
# 本文件所有函数带中文注释。
# =============================================================================

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

TOOL_DIR = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
sys.path.insert(0, str(TOOL_DIR))
import nav_parser  # 现成 NAV 解析器（实读区数，不估）

# 权威清单与产物
AUDIT_JSON = Path(r"D:\L4D2_Work\_r517\map_audit_15.json")
BATCH_INDEX = Path(r"D:\L4D2_Work\_r517\observe\batch15\_batch_index.md")
REPORTS_DIR = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
CSV_OUT = REPORTS_DIR / "r517_nav_inventory_15.csv"
MD_OUT = REPORTS_DIR / "r517_nav_inventory_15.md"

# 多搜索根：(根路径, 标签, 优先级 数字越小越高)
ROOTS = [
    (Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps"), "engine", 0),
    (Path(r"D:\L4D2_Work\_r517"), "active", 1),
    (Path(r"D:\L4D2_Work\repo_heavy"), "repo", 2),
    (Path(r"D:\L4D2_Work\_r511"), "history", 3),
    (Path(r"D:\L4D2_Work\_r516"), "history", 4),
]

# 别名目录（c1mX_<theme>.nav，尝试按世界范围映射，不参与判定桶）
ALIAS_DIR = Path(r"D:\L4D2_Work\_r517\nav_local15")

# 配套 BSP 候选（仅用于区分「缺失」与「无BSP」；只读）
BSP_CANDIDATES = [
    r"D:\L4D2_Work\_r517\light\bsp\{theme}\{map}.bsp",
    r"D:\L4D2_Work\_r516\build_fixed\{theme}\{map}.bsp",
    r"D:\L4D2_Work\_r511\build_final\{theme}\{map}.bsp",
]


def list_authoritative_maps():
    """从 map_audit_15.json 读 15 个 vmf 条目名，去后缀，排序稳定。"""
    data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    names = [k[:-4] for k in data.keys() if k.endswith(".vmf")]
    names.sort()
    return names


def find_bsp(mapname: str):
    """按候选优先级找配套 BSP，返回 Path|None。"""
    theme = mapname.split("_")[1]
    for tmpl in BSP_CANDIDATES:
        p = Path(tmpl.format(theme=theme, map=mapname))
        if p.exists():
            return p
    return None


def count_areas(nav_path: Path) -> int:
    """parse_nav 实读区数；异常返回 -1。"""
    try:
        return len(nav_parser.parse_nav(str(nav_path)).get("areas", []))
    except Exception:
        return -1


def scan_versions(mapname: str):
    """在全部 ROOTS 内收集 {mapname}.nav 与 {mapname}.gen.nav 所有版本。
    返回版本列表 [(path, bytes, areas, mtime_dt, tag, priority, is_gen)]。"""
    out = []
    for root, tag, prio in ROOTS:
        if not root.exists():
            continue
        for pat in (f"{mapname}.nav", f"{mapname}.gen.nav"):
            for np in sorted(root.rglob(pat)):
                st = np.stat()
                out.append({
                    "path": np,
                    "bytes": st.st_size,
                    "areas": count_areas(np),
                    "mtime": datetime.fromtimestamp(st.st_mtime),
                    "tag": tag,
                    "prio": prio,
                    "is_gen": np.name.endswith(".gen.nav"),
                })
    return out


def pick_participant(versions):
    """参与判定版本 = 最高优先级(prio 最小)；同优先级取 mtime 最新。"""
    if not versions:
        return None
    return sorted(versions, key=lambda v: (v["prio"], -v["mtime"].timestamp()))[0]


def verdict_of(participant):
    """由参与版本算 verdict。"""
    if participant is None:
        return None
    if participant["areas"] > 0:
        return "可用"
    if participant["bytes"] == 42 or participant["areas"] == 0:
        return "空网42B"
    return "缺失"


def nav_extent(nav_path: Path):
    """读 nav 世界 x/y 包围盒（别名映射用）。"""
    try:
        areas = nav_parser.parse_nav(str(nav_path))["areas"]
    except Exception:
        return None
    xs, ys = [], []
    for a in areas:
        xs += [a["nw"][0], a["se"][0]]
        ys += [a["nw"][1], a["se"][1]]
    if not xs:
        return None
    return (min(xs), max(xs), min(ys), max(ys), len(areas))


def extent_match(alias_ext, audit_ext, tol=260.0):
    """包围盒是否在容差内吻合（x/y 两侧边界差均 < tol u）。"""
    if alias_ext is None or audit_ext is None:
        return False
    ax0, ax1, ay0, ay1, _ = alias_ext
    am = audit_ext
    return (abs(ax0 - am["mins"][0]) < tol and abs(ax1 - am["maxs"][0]) < tol
            and abs(ay0 - am["mins"][1]) < tol and abs(ay1 - am["maxs"][1]) < tol)


def parse_batch15_areas():
    """从 batch15/_batch_index.md 表格读各图 NAV 区数（对账基准）。"""
    base = {}
    if not BATCH_INDEX.exists():
        return base
    for line in BATCH_INDEX.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*(all15_\w+)\s*\|[^|]*\|\s*(\d+)\s*\|", line)
        if m:
            base[m.group(1)] = int(m.group(2))
    return base


def main():
    maps = list_authoritative_maps()
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    batch15 = parse_batch15_areas()

    # 每图：全部版本 + 参与版本 + verdict
    per_map = {}
    csv_rows = []
    buckets = {"可用": [], "空网42B": [], "缺失": [], "无BSP": []}

    for m in maps:
        versions = scan_versions(m)
        participant = pick_participant(versions)
        v = verdict_of(participant)
        # 无 nav 时区分缺失 / 无BSP
        if participant is None:
            v = "无BSP" if find_bsp(m) is None else "缺失"
        per_map[m] = {"versions": versions, "participant": participant, "verdict": v}
        buckets[v].append(m)

        # CSV：每个版本一行；参与版本带 verdict，其余标备选
        for ver in versions:
            csv_rows.append({
                "map": m,
                "has_nav": "是",
                "bytes": ver["bytes"],
                "areas": ver["areas"],
                "is_42b": "是" if ver["bytes"] == 42 else "否",
                "mtime": ver["mtime"].strftime("%Y-%m-%d %H:%M:%S"),
                "path": str(ver["path"]),
                "search_root": f"{ver['tag']}:{ver['prio']}",
                "verdict": v if ver is participant else "备选版本（不参与判定）",
            })
        # 无版本也写一行
        if not versions:
            csv_rows.append({
                "map": m, "has_nav": "否", "bytes": "", "areas": "",
                "is_42b": "否", "mtime": "", "path": "",
                "search_root": "—", "verdict": v,
            })

    # ---- 写 CSV（列固定）----
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(CSV_OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["map", "has_nav", "bytes", "areas",
                                          "is_42b", "mtime", "path",
                                          "search_root", "verdict"])
        w.writeheader()
        w.writerows(csv_rows)

    # ---- 别名映射尝试（c1mX_<theme>.nav）----
    aliases = []
    if ALIAS_DIR.exists():
        for ap in sorted(ALIAS_DIR.glob("c1m*.nav")):
            em = re.match(r"c1m(\d)_(highrise|island|maze|metro|wheat)", ap.stem)
            if not em:
                continue
            vnum, theme = em.group(1), em.group(2)
            cand = f"all15_{theme}_c{vnum}"  # c1m1→c1 位置假设
            ext = nav_extent(ap)
            audit_key = cand + ".vmf"
            matched = False
            audit_ext = None
            if audit_key in audit:
                audit_ext = audit[audit_key]["extents"]
                matched = extent_match(ext, audit_ext)
            aliases.append({
                "file": ap.name, "bytes": ap.stat().st_size, "ext": ext,
                "candidate": cand, "matched": matched, "audit_ext": audit_ext,
                "mtime": datetime.fromtimestamp(ap.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })

    # ---- 写 MD ----
    md = []
    md.append("# r517 15 图 NAV 清单（裁定39 补刀版 · 多根并列 · 只列不动生成）")
    md.append("")
    md.append("**口径声明：本清单出来之前，任何「这 15 图连通率如何」的旧数字一律标注"
              "「基于缺失 nav，不可引用」；已出的 6 张 NAV 图统计只能作「该图自身可达」，"
              "不许拿去做 15 图整体连通结论。**")
    md.append("")
    md.append("**本清单与 `batch15\\_batch_index.md` 的 6 张可用图必须对得上；"
              "对不上就写明差在哪一版。**")
    md.append("")
    md.append("## 搜索根（多根并列，按优先级；行级 search_root 写实际命中根）")
    md.append("")
    md.append("| 优先级 | 标签 | 路径 |")
    md.append("|---|---|---|")
    for root, tag, prio in ROOTS:
        md.append(f"| P{prio} | {tag} | {root} |")
    md.append("")
    md.append("> engine（P0）为引擎落盘地，最高；history（P3/P4）为历史归档，命中即列但不压过高优先级。")
    md.append("> vpk 内 nav 不解包、不计入；addons 下 vpk 仅作存在备注。")

    md.append("")
    md.append("## 汇总计数（仅统计各图参与判定版本）")
    md.append("")
    for k in ("可用", "空网42B", "缺失", "无BSP"):
        md.append(f"- {k}：**{len(buckets[k])}** 张（{', '.join(buckets[k]) or '无'}）")

    md.append("")
    md.append("## 明细表（每版本一行，参与判定版带 verdict）")
    md.append("")
    md.append("| map | has_nav | bytes | areas | is_42b | mtime | search_root | verdict | path |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    for r in csv_rows:
        md.append(f"| {r['map']} | {r['has_nav']} | {r['bytes']} | {r['areas']} | "
                  f"{r['is_42b']} | {r['mtime']} | {r['search_root']} | {r['verdict']} | {r['path'] or '—'} |")

    # 参与版本说明
    md.append("")
    md.append("## 参与判定版本（每图）")
    md.append("")
    for m in maps:
        p = per_map[m]["participant"]
        if p:
            md.append(f"- **{m}** ← {p['path']}（{p['bytes']} B / {p['areas']} 区 / "
                      f"{p['mtime'].strftime('%Y-%m-%d %H:%M:%S')} / {p['tag']}）")
        else:
            md.append(f"- **{m}** ← 无任何版本（{per_map[m]['verdict']}）")

    # 别名
    md.append("")
    md.append("## 别名映射尝试（nav_local15\\c1mX_*，不参与判定桶）")
    md.append("")
    md.append("按 c1mN→cN 位置假设 + 世界包围盒容差(260u)对照 map_audit_15.json extents。")
    for a in aliases:
        status = "范围吻合" if a["matched"] else "范围不吻合/无对应条目"
        ext = a["ext"]
        ext_s = f"x[{ext[0]:.0f},{ext[1]:.0f}] y[{ext[2]:.0f},{ext[3]:.0f}] {ext[4]}区" if ext else "读不出"
        md.append(f"- {a['file']}（{a['bytes']}B / {a['mtime']}）→ 假设 {a['candidate']}：{status}；{ext_s}")
    md.append("")
    md.append("> 同主题 c1m1/c1m2/c1m3 世界脚印相同，范围法无法唯一绑定变体号；"
              "以上为主题级对应，未做坐标级唯一绑定，不计入四桶。")

    # 对账
    md.append("")
    md.append("## 与 batch15 索引对账（6 张可用图）")
    md.append("")
    md.append("| 图名 | batch15 区数 | 本次参与版区数 | 是否一致 |")
    md.append("|---|---|---|---|")
    agree = 0; disagree = []
    for m in maps:
        p = per_map[m]["participant"]
        if m in batch15 and p and p["areas"] > 0:
            b = batch15[m]; cur = p["areas"]
            ok = (b == cur)
            agree += int(ok)
            if not ok:
                disagree.append((m, b, cur, str(p["path"])))
            md.append(f"| {m} | {b} | {cur} | {'一致' if ok else '不一致'} |")
    md.append("")
    md.append(f"- 一致 {agree} 张；不一致 {len(disagree)} 张。")
    for m, b, c, path in disagree:
        md.append(f"- {m}：batch15={b}，本次={c}，版本 {path}")

    # 重生成队列
    queue = buckets["缺失"] + buckets["空网42B"] + buckets["无BSP"]
    md.append("")
    md.append("## 重生成队列（只排序，不执行；生成占游戏实例，归生产线）")
    md.append("")
    if queue:
        md.append("| 序号 | 图名 | 当前判定 |")
        md.append("|---|---|---|")
        for i, m in enumerate(queue, 1):
            md.append(f"| {i} | {m} | {per_map[m]['verdict']} |")
    else:
        md.append("（无待重生成）")
    md.append("")
    md.append("> 本批只做清单，不触发任何 nav_generate；队列排序仅供生产线排期参考。")

    MD_OUT.write_text("\n".join(md), encoding="utf-8")

    # 控制台汇总
    print("=== 汇总 ===")
    for k in ("可用", "空网42B", "缺失", "无BSP"):
        print(k, len(buckets[k]), buckets[k])
    print("对账一致", agree, "不一致", disagree)


if __name__ == "__main__":
    main()
