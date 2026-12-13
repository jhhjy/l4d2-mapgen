# -*- coding: utf-8 -*-
"""
r517_five_families_addendum_scan.py —— 五族口径补查：texdata 材质面数 + 非prop实体计数（只读）

背景：
  前一轮 prop 模型枚举里 sandbag / streetlight 为 0，但 prop=0 不等于官方图没有——
  沙袋/路灯在 L4D2 里可能是笔刷（材质面）或 light 实体。本脚本补两层证据：
    1) 面级：遍历 b.faces，取 face.texinfo._info.mat，按关键词统计每张图命中材质的面数；
    2) 实体级：统计 light / light_spot / light_spot_glow / env_projectedtexture /
       func_brush / func_breakable / prop_door_rotating 每类每图计数。

纪律：只读 BSP；不写 BSP；临时结果落 D 盘。
"""
import collections
import csv
import os
import re
import sys

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOL_DIR)
from r517_five_families_scan import LEVELS, BSP_DIR

from srctools.bsp import BSP

# 材质关键词（任务给定；斜杠归一化后匹配，concrete/wall 也能命中 concrete_wall）
MAT_KEYS = ["sandbag", "barricade", "metal_barricade", "fortif",
            "concrete_wall", "lamp", "light", "fluorescent",
            "streetlight", "pole"]
MAT_RE = re.compile("|".join(re.escape(k) for k in MAT_KEYS), re.IGNORECASE)

# 实体类计数清单（任务给定）
ENT_WANT = ["light", "light_spot", "light_spot_glow", "env_projectedtexture",
            "func_brush", "func_breakable", "prop_door_rotating"]

TEMP_DIR = r"D:\L4D2_Work\_r517\five_families"
MAT_CSV = os.path.join(TEMP_DIR, "addendum_material_faces.csv")
ENT_CSV = os.path.join(TEMP_DIR, "addendum_entity_counts.csv")


def norm_mat(mat: str) -> str:
    """材质名归一化：小写，斜杠/点/空格统一成下划线，便于 concrete/wall 命中 concrete_wall。"""
    return re.sub(r"[/.\s]+", "_", mat.lower())


def main():
    os.makedirs(TEMP_DIR, exist_ok=True)
    mat_rows = []   # map, material, faces
    ent_rows = []  # map, class, count
    failed = []

    for name in LEVELS:
        path = os.path.join(BSP_DIR, name + ".bsp")
        try:
            bsp = BSP(path)
        except Exception as exc:
            failed.append((name, repr(exc)))
            print("FAIL %-28s %s" % (name, exc))
            continue

        # 1) 面级材质统计
        mat_cnt = collections.Counter()
        for fc in bsp.faces:
            ti = getattr(fc, "texinfo", None)
            td = getattr(ti, "_info", None) if ti else None
            mat = getattr(td, "mat", None) if td else None
            if mat:
                mat_cnt[mat] += 1
        hits = {m: n for m, n in mat_cnt.items() if MAT_RE.search(norm_mat(m))}
        for m, n in sorted(hits.items(), key=lambda kv: -kv[1]):
            mat_rows.append({"map": name, "material": m, "faces": n})
        print("OK   %-28s faces=%d mat_hits=%d" %
              (name, sum(mat_cnt.values()), len(hits)))

        # 2) 实体类计数（任务清单 + 全部 light_* 作上下文）
        ent_cnt = collections.Counter(
            e.get("classname", "") for e in bsp.ents.entities)
        for cls in ENT_WANT:
            if ent_cnt.get(cls):
                ent_rows.append({"map": name, "class": cls,
                                 "count": ent_cnt[cls]})
        # 上下文：其余 light_* 类（light_environment 等）一并记录，避免漏看
        for cls, n in ent_cnt.items():
            if cls.startswith("light") and cls not in ENT_WANT:
                ent_rows.append({"map": name, "class": cls, "count": n})

    # 落 D 盘临时明细
    with open(MAT_CSV, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=["map", "material", "faces"])
        w.writeheader()
        w.writerows(mat_rows)
    with open(ENT_CSV, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=["map", "class", "count"])
        w.writeheader()
        w.writerows(ent_rows)

    # 控制台汇总：材质命中
    print("\n===== 材质命中（图 / 材质 / 面数） =====")
    for r in mat_rows:
        print("%-22s %5d  %s" % (r["map"], r["faces"], r["material"]))

    # 控制台汇总：实体类（按类聚合跨图总数）
    agg = collections.Counter()
    for r in ent_rows:
        agg[r["class"]] += r["count"]
    print("\n===== 实体类跨图合计 =====")
    for cls, n in agg.most_common():
        print("%5d  %s" % (n, cls))

    print("\n扫描：成功 %d / 失败 %d" % (len(LEVELS) - len(failed), len(failed)))
    if failed:
        print("失败：", failed)


if __name__ == "__main__":
    main()
