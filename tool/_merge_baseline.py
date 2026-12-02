# -*- coding: utf-8 -*-
"""
把两批三方图 BSP 解析结果合并，算出 190 张样本的分位基线，
再和我方六关逐项对比，输出 Markdown 报告。
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path):
    """读一份 probe JSON，返回记录列表。"""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_lump_count(rec, name):
    """从 lumps 里取指定 lump 的 count，取不到返回 None。"""
    for l in rec.get("lumps", []):
        if l.get("name") == name:
            return l.get("count")
    return None


def extract(rec):
    """把一条记录压成一行指标。"""
    gp = rec.get("gameplay", {})
    lights = (gp.get("点光源") or 0) + (gp.get("聚光灯") or 0) + (gp.get("光源") or 0)
    return {
        "name": rec.get("file"),
        "mb": (rec.get("sizeBytes") or 0) / 1048576.0,
        "entities": rec.get("entityCount") or 0,
        "faces": get_lump_count(rec, "FACES") or 0,
        "planes": get_lump_count(rec, "PLANES") or 0,
        "models": rec.get("uniqueModels") or 0,
        "props": rec.get("propTotal") or 0,
        "lights": lights,
    }


def quantile(vals, q):
    """线性插值分位数，不依赖 numpy。"""
    if not vals:
        return 0
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    frac = pos - lo
    return s[lo] * (1 - frac) + s[hi] * frac


def stats(rows, field):
    """对某个字段算 p25/p50/p75/max。"""
    v = [r[field] for r in rows if r[field]]
    return {
        "p25": quantile(v, 0.25),
        "p50": quantile(v, 0.50),
        "p75": quantile(v, 0.75),
        "max": max(v) if v else 0,
        "n": len(v),
    }


def main():
    files = [
        os.path.join(ROOT, "reports", "thirdparty-bsp-probe.json"),
        os.path.join(ROOT, "reports", "downloads-bsp-probe.json"),
    ]
    all_rows = []
    for p in files:
        if not os.path.exists(p):
            print("缺文件: " + p)
            continue
        for rec in load(p):
            all_rows.append(extract(rec))

    ours_path = os.path.join(ROOT, "reports", "our-bsp-probe.json")
    ours = [extract(r) for r in load(ours_path)] if os.path.exists(ours_path) else []

    print("样本总数: %d（三方图）；我方: %d" % (len(all_rows), len(ours)))

    out = []
    out.append("# 190 张三方图基线 vs 我方六关\n")
    out.append("样本：DSH 精解析 19 张 + 本次批量解析 171 张 = %d 张。\n" % len(all_rows))
    out.append("## 一、三方图分位基线\n")
    out.append("| 指标 | P25 | 中位 P50 | P75 | 最大 | 有效样本 |")
    out.append("|---|---|---|---|---|---|")
    labels = [
        ("faces", "面数"),
        ("planes", "平面数"),
        ("entities", "实体数"),
        ("models", "唯一模型"),
        ("props", "道具总数"),
        ("lights", "光源数"),
        ("mb", "BSP 大小 MB"),
    ]
    base = {}
    for f, lab in labels:
        s = stats(all_rows, f)
        base[f] = s
        fmt = "{:.0f}" if f != "mb" else "{:.1f}"
        out.append("| %s | %s | **%s** | %s | %s | %d |" % (
            lab, fmt.format(s["p25"]), fmt.format(s["p50"]),
            fmt.format(s["p75"]), fmt.format(s["max"]), s["n"]))

    out.append("\n## 二、我方六关逐项对照\n")
    out.append("| 地图 | 面数 | 占中位 | 实体 | 占中位 | 道具 | 占中位 | 光源 | 占中位 |")
    out.append("|---|---|---|---|---|---|---|---|---|")

    def pct(v, base_v):
        return "%.0f%%" % (100.0 * v / base_v) if base_v else "-"

    for r in ours:
        out.append("| %s | %d | %s | %d | %s | %d | %s | %d | %s |" % (
            r["name"].replace(".bsp", ""),
            r["faces"], pct(r["faces"], base["faces"]["p50"]),
            r["entities"], pct(r["entities"], base["entities"]["p50"]),
            r["props"], pct(r["props"], base["props"]["p50"]),
            r["lights"], pct(r["lights"], base["lights"]["p50"]),
        ))

    # 结论段：只写能由数据直接推出来的
    out.append("\n## 三、结论\n")
    f_med = base["faces"]["p50"]
    p_med = base["props"]["p50"]
    l_med = base["lights"]["p50"]
    our_face_med = quantile([r["faces"] for r in ours], 0.5) if ours else 0
    our_prop_med = quantile([r["props"] for r in ours], 0.5) if ours else 0
    our_light_med = quantile([r["lights"] for r in ours], 0.5) if ours else 0
    out.append("- 面数：三方图中位 %.0f，我方中位 %.0f，为基线的 %.0f%%。" % (
        f_med, our_face_med, 100.0 * our_face_med / f_med if f_med else 0))
    out.append("- 道具：三方图中位 %.0f，我方中位 %.0f，为基线的 %.0f%%。" % (
        p_med, our_prop_med, 100.0 * our_prop_med / p_med if p_med else 0))
    out.append("- 光源：三方图中位 %.0f，我方中位 %.0f，为基线的 %.0f%%。" % (
        l_med, our_light_med, 100.0 * our_light_med / l_med if l_med else 0))

    md_path = os.path.join(ROOT, "reports", "baseline-190.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("已写出: " + md_path)


if __name__ == "__main__":
    main()
