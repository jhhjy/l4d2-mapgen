# -*- coding: utf-8 -*-
"""
r517_bsp_props_probe.py —— 官方 BSP 实体/模型盘点（只读）

用途：
  B 站视频只能看到「摆了什么」，量不出「隔多远、离路缘几米」。
  本脚本从官方 BSP 的实体块直接读 prop_static / prop_physics 的模型名与坐标，
  用来给视频观察补上可核对的数值（例如同一条街上路灯泡位间距）。

用法：
  py -3 r517_bsp_props_probe.py --bsp <path> [--top 30] [--models]

输出：
  1) classname 计数；
  2) 静态/物理 prop 模型族计数（按出现次数降序）；
  3) --models 时逐条打印 origin + model，供后续按坐标算间距。
"""
import argparse
import collections
import os
import sys

from srctools.bsp import BSP


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bsp", required=True)
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--models", action="store_true", help="逐条打印 prop 坐标与模型")
    args = ap.parse_args()

    if not os.path.exists(args.bsp):
        raise SystemExit("找不到 BSP：%s" % args.bsp)

    bsp = BSP(args.bsp)
    ents = list(bsp.ents.entities)

    # 1) 实体类计数
    cls = collections.Counter(e["classname"] for e in ents if "classname" in e)
    print("== classname 计数（前 %d） ==" % args.top)
    for name, n in cls.most_common(args.top):
        print("%-24s %5d" % (name, n))

    # 2) 道具模型族计数；prop_static 与 prop_physics 分开统计，便于判断哪些是纯装饰
    model_counter = collections.Counter()
    rows = []
    for e in ents:
        cn = e.get("classname", "")
        if cn not in ("prop_static", "prop_physics", "prop_dynamic"):
            continue
        model = e.get("model", "")
        if not model:
            continue
        key = "%s | %s" % (cn, model)
        model_counter[key] += 1
        rows.append((cn, model, e.get("origin", ""), e.get("angles", "")))

    print("\n== prop 模型族计数（前 %d） ==" % args.top)
    for name, n in model_counter.most_common(args.top):
        print("%5d  %s" % (n, name))

    if args.models:
        print("\n== 逐条 prop（class / model / origin / angles） ==")
        for cn, model, origin, angles in rows:
            print("%s\t%s\t%s\t%s" % (cn, model, origin, angles))


if __name__ == "__main__":
    main()
