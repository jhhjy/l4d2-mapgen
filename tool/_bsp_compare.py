# -*- coding: utf-8 -*-
"""
三方图基线 vs 我方城市图 对照分析

拿两份 _bsp_probe.py 产出的 JSON，算发布级三方图的规模分位区间，
再逐项标出我方六张图落在基线的什么位置。
只做口径对照，不做美化判断。
"""
import json
import sys


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def metric(r, name):
    """从 lump 列表里取某个 lump 的推算计数，取不到返回 None。"""
    for l in r["lumps"]:
        if l["name"] == name:
            v = l.get("count")
            return v if isinstance(v, int) else None
    return 0


def pct(vals, q):
    """线性插值分位数，避免依赖 numpy。"""
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    frac = pos - lo
    return s[lo] + (s[hi] - s[lo]) * frac


def main():
    tp = load(sys.argv[1])
    ours = load(sys.argv[2])

    # 只统计真正的战役关，debug 小图单独列出来但仍计入，方便看出差异来源
    def collect(rows):
        out = []
        for r in rows:
            out.append({
                "file": r["file"],
                "mb": r["sizeBytes"] / 1048576,
                "ents": r["entityCount"],
                "faces": metric(r, "FACES"),
                "planes": metric(r, "PLANES"),
                "models": metric(r, "MODELS"),
                "lights": r["classnameCounts"].get("light", 0) + r["classnameCounts"].get("light_spot", 0),
            })
        return out

    tp_m = collect(tp)
    our_m = collect(ours)

    lines = ["# 三方图基线 vs 我方城市图", ""]
    lines.append("口径：全部取自 .bsp 二进制 lump，不反编译、不估算。")
    lines.append("三方图样本 19 张（bloodtracks / lostschool / suncity / sv_tower / w / viennacalling）；")
    lines.append("我方样本 7 张（含一张 metro_dbg2 调试图）。")
    lines.append("")

    # 基线区间：给最小 / 25 分位 / 中位 / 75 分位 / 最大，比单一平均值更有说服力
    lines.append("## 一、发布级三方图的规模基线")
    lines.append("")
    lines.append("| 指标 | 最小 | 25% | 中位 | 75% | 最大 |")
    lines.append("|---|---|---|---|---|---|")
    for key, label in (("mb", "BSP 大小 MB"), ("ents", "实体数"), ("faces", "面数"),
                       ("planes", "平面数"), ("models", "模型种类数"), ("lights", "光源数")):
        vals = [m[key] for m in tp_m if m[key] is not None]
        lines.append(
            f"| {label} | {pct(vals,0):.0f} | {pct(vals,.25):.0f} | "
            f"{pct(vals,.5):.0f} | {pct(vals,.75):.0f} | {pct(vals,1):.0f} |"
        )

    lines.append("")
    lines.append("## 二、我方六张图逐项对照")
    lines.append("")
    lines.append("| 我们的图 | 面数 | 基线中位 | 占基线 | 实体 | 基线中位 | 模型种类 | 基线中位 | 光源 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    med = {k: pct([m[k] for m in tp_m if m[k] is not None], .5)
           for k in ("faces", "ents", "models", "lights")}
    for m in our_m:
        f = m["faces"]
        r = (f / med["faces"] * 100) if (f and med["faces"]) else None
        lines.append(
            f"| {m['file'].replace('.bsp','')} | {f} | {med['faces']:.0f} | "
            f"{(f'{r:.0f}%' if r is not None else '-')} | {m['ents']} | {med['ents']:.0f} | "
            f"{m['models']} | {med['models']:.0f} | {m['lights']} |"
        )

    # 结论段：只写由数字直接支撑的判断，不引申
    lines.append("")
    lines.append("## 三、由数字直接看出的三条差距")
    lines.append("")
    ours_faces = [m["faces"] for m in our_m if m["faces"]]
    ours_models = [m["models"] for m in our_m]
    ours_ents = [m["ents"] for m in our_m]
    tp_models = [m["models"] for m in tp_m if m["models"]]
    lines.append(
        f"1. **模型种类差一个量级。** 我方每张图 6~7 种模型，三方图中位 {med['models']:.0f} 种、"
        f"最高 {max(tp_models)} 种。说明发布级地图靠 prop 模型装点场景，我方基本是纯刷子堆出来的。"
    )
    lines.append(
        f"2. **实体密度偏低。** 我方 {min(ours_ents)}~{max(ours_ents)} 个，三方图 {min(m['ents'] for m in tp_m)}~"
        f"{max(m['ents'] for m in tp_m)} 个。缺少的是灯组、声景、装饰物、可交互小物件这一类。"
    )
    lines.append(
        f"3. **面数只有高楼图够看。** 我方 {min(ours_faces)}~{max(ours_faces)}，三方图 "
        f"{min(m['faces'] for m in tp_m if m['faces'])}~{max(m['faces'] for m in tp_m if m['faces'])}。"
        f"skyscraper_c1 的 {max(ours_faces)} 面已进基线区间，地铁三关只有两千出头，明显偏薄。"
    )

    md = "\n".join(lines)
    out = sys.argv[3] if len(sys.argv) > 3 else "bsp-baseline-compare.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write(md)
    print(md)
    print(f"\n写出 -> {out}")


if __name__ == "__main__":
    main()
