# -*- coding: utf-8 -*-
# r517_light_ratio.py —— 光照第二层：主光/环境光比、冷暖分离、阴影方向、雾深、灯密度
#
# 为什么要做：
#   r517_learn_lighting_baseline.md 只量了太阳俯角与太阳颜色（G-LIGHT）。
#   但玩家说的“平、纸板、没有体积感”，在光照上还有一个更直接的原因：
#   **主光与环境光的比例**。如果环境光（fill）接近主光（key），
#   任何体块都不会有明暗面，几何再对也像贴在墙上的纸。
#   这一层用官方 23 图的 light_environment._light / _ambient 直接算比值，
#   再叠加 S14 的可走面积算“每千平米灯数”，得到可验收的四个字段。
#
# 量的东西（全部来自实体块，不改任何图）：
#   1) key / fill：light_environment 的 _light 与 _ambient
#      相对亮度 = 0.2126R+0.7152G+0.0722B，再乘第 4 位亮度倍率 /255
#   2) 冷暖分离：key 的 R−B 与 fill 的 R−B（正=暖，负=冷）
#   3) 阴影方向：shadow_control 的 angles（pitch yaw roll）与 color / maxdistance
#   4) 雾深：env_fog_controller 的 fogstart / fogend / fogmaxdensity，换算成米，
#      并与 S14 的 route.diameter 比，得到“雾盖住路网的百分比”
#   5) 灯密度：light / light_spot / point_spotlight / beam_spotlight / env_projectedtexture 计数，
#      除以 S14 的可走面积（每 1000 m²）
#
# 用法：
#   py -3 tool\r517_light_ratio.py --bsp-dir <目录> --walk-csv <可走面积.csv> --out-csv <输出.csv>
#   py -3 tool\r517_light_ratio.py --bsp-dir ... --walk-csv ... --out-csv ... --prefix c
#
# 本文件所有函数带中文注释。

import argparse
import csv
import math
import os
import re
import statistics as st
import sys

U_PER_M = 39.37  # Source：1 m = 39.37 u

# 灯类实体：这几种是真正参与照明的，env_sprite 只是贴片光晕，单独统计不入密度
LIGHT_CLASSES = ["light", "light_spot", "light_dynamic", "point_spotlight",
                 "beam_spotlight", "env_projectedtexture"]
GLOW_CLASSES = ["env_sprite", "env_glow"]


def parse_rgba(text):
    """把 "_light" 这类 "R G B 亮度" 字符串解析成 (r,g,b,intensity)；解析失败返回 None。

    官方有些图写的是 "R G B"（没有第 4 位），此时亮度按 200（引擎默认）处理，
    并在结果里标记 inferred_intensity=True，避免把默认值当成实测值。
    """
    if not text:
        return None
    parts = str(text).replace(",", " ").split()
    if len(parts) < 3:
        return None
    try:
        r, g, b = (float(parts[0]), float(parts[1]), float(parts[2]))
        if len(parts) >= 4:
            return (r, g, b, float(parts[3]), False)
        return (r, g, b, 200.0, True)
    except ValueError:
        return None


def rel_luminance(rgba):
    r"""按 vrad 的 LightForString 公式换算强度（源码 utils\vrad\lightmap.cpp:1087-1106）。

    源码口径：
        intensity[c] = pow(c/255, 2.2) * 255        // sRGB → 线性
        intensity   *= scaler / 255                 // 第 4 位的亮度倍率
    这里再取三通道加权亮度，得到单个可比的“强度指数”。
    这是 vrad 写 lightmap 前的量，不是屏幕像素亮度（还受材质 albedo、tonemap、HDR 影响），
    但跨图同口径可比，也正好解释“为什么有的图太阳几乎不出光”（scaler=2 → 强度≈1）。
    """
    if not rgba:
        return None
    r, g, b, s = rgba[0], rgba[1], rgba[2], rgba[3]
    def lin(c):
        c = max(0.0, min(255.0, c))
        return (c / 255.0) ** 2.2 * 255.0
    lr, lg, lb = lin(r), lin(g), lin(b)
    lum = 0.2126 * lr + 0.7152 * lg + 0.0722 * lb
    return lum * (s / 255.0)


def parse_angles(text):
    """解析 angles "pitch yaw roll"；缺失或非法返回 None。"""
    if not text:
        return None
    parts = str(text).replace(",", " ").split()
    if len(parts) < 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def pick_master_fog(fog_list):
    """从多只 env_fog_controller 里挑“室外主控”。

    官方实测命名习惯：fog_master / fog_rooftop / fog_exterior / fog_outdoor。
    挑法：先按名字关键字（master>outdoor>exterior>sky>rooftop>main）命中即取；
    都不命中时退化为“雾终点最远的那只”——室内雾一定比室外近。
    """
    def name_of(e):
        return (e.get("targetname") or "").lower()

    for kw in ("master", "outdoor", "exterior", "sky", "rooftop", "main"):
        for e in fog_list:
            if kw in name_of(e):
                return e
    best, best_end = fog_list[0], -1.0
    for e in fog_list:
        v = _safe_float(e.get("fogend"))
        if v is not None and v > best_end:
            best, best_end = e, v
    return best


def scan_bsp(path):
    """扫描单个 BSP 的实体块，返回光照相关的全部原始量。"""
    import srctools.bsp as bspmod

    bsp = bspmod.BSP(path)
    ents = list(bsp.ents.entities)

    out = {
        "map": os.path.basename(path)[:-4],
        "bsp_bytes": os.path.getsize(path),
        "has_light_environment": False,
        "has_env_sun": False,
        "has_shadow_control": False,
        "has_fog": False,
        "light_count": 0,
        "light_spot_count": 0,
        "point_spotlight_count": 0,
        "beam_spotlight_count": 0,
        "projected_light_count": 0,
        "glow_count": 0,
        "color_correction_count": 0,
    }
    fog_list = []  # 先收集，循环结束后再挑主控

    for e in ents:
        cn = e["classname"]
        if cn == "light_environment":
            out["has_light_environment"] = True
            out["le_pitch"] = e.get("pitch")
            out["le_light"] = e.get("_light")
            out["le_ambient"] = e.get("_ambient")
            out["le_lighthdr"] = e.get("_lightHDR")
            out["le_ambienthdr"] = e.get("_ambientHDR")
            out["le_sunspread"] = e.get("SunSpreadAngle")
        elif cn == "env_sun":
            out["has_env_sun"] = True
            out["sun_pitch"] = e.get("pitch")
            out["sun_angles"] = e.get("angles")
            out["sun_rendercolor"] = e.get("rendercolor")
            out["sun_use_angles"] = e.get("use_angles")
            out["sun_spread"] = e.get("SunSpreadAngle")
        elif cn == "shadow_control":
            out["has_shadow_control"] = True
            out["shadow_angles"] = e.get("angles")
            out["shadow_color"] = e.get("color")
            out["shadow_maxdistance"] = e.get("maxdistance")
            out["shadow_distance"] = e.get("distance")
        elif cn == "env_fog_controller":
            out["has_fog"] = True
            fog_list.append(e)
        elif cn in LIGHT_CLASSES:
            key = cn.replace("env_", "").replace("_spotlight", "_spotlight") + "_count"
            key = {"light_count": "light_count",
                   "light_spot_count": "light_spot_count",
                   "light_dynamic_count": None,
                   "point_spotlight_count": "point_spotlight_count",
                   "beam_spotlight_count": "beam_spotlight_count",
                   "projectedtexture_count": "projected_light_count"}.get(key, None)
            if key:
                out[key] += 1
        elif cn in GLOW_CLASSES:
            out["glow_count"] += 1
        elif cn == "color_correction":
            out["color_correction_count"] += 1

    # ---- 派生量 ----
    # 雾控制器可能有多只：官方一张图常有 2–9 只，按区域/触发切换（室外 master、室内、
    # 火场、天台等）。只取最后一只会把室内雾当成全场雾，必须按“主控/室外”挑一只。
    out["fog_ctl_count"] = len(fog_list)
    if fog_list:
        chosen = pick_master_fog(fog_list)
        out["fog_master_name"] = chosen.get("targetname")
        out["fog_color"] = chosen.get("fogcolor")
        out["fog_start"] = chosen.get("fogstart")
        out["fog_end"] = chosen.get("fogend")
        out["fog_maxdensity"] = chosen.get("fogmaxdensity")
        out["fog_blend"] = chosen.get("fogblend")
        out["fog_farz"] = chosen.get("farz")
        out["fog_dir"] = chosen.get("fogdir")
        # 全场雾终点跨度：最大值即“最远的可见边界”，用于判断有无远景
        ends = [_safe_float(f.get("fogend")) for f in fog_list]
        ends = [v for v in ends if v]
        out["fog_end_max_u"] = max(ends) if ends else None
        out["fog_end_min_u"] = min(ends) if ends else None

    key = parse_rgba(out.get("le_light"))
    fill = parse_rgba(out.get("le_ambient"))
    out["key_rgba"] = out.get("le_light")
    out["fill_rgba"] = out.get("le_ambient")
    out["key_lum"] = round(rel_luminance(key), 2) if key else None
    out["fill_lum"] = round(rel_luminance(fill), 2) if fill else None
    if out["key_lum"] is not None and out["fill_lum"] is not None:
        # 比值：环境光为 0（极夜/纯黑补光）时记 999，不除零
        out["key_fill_ratio"] = round(out["key_lum"] / max(out["fill_lum"], 0.01), 2)
        # 天气档：太阳强度 <20 视为夜/暴雨，20–200 为黄昏/阴，≥200 为白天
        if out["key_lum"] < 20:
            out["regime"] = "night"
        elif out["key_lum"] < 200:
            out["regime"] = "dusk"
        else:
            out["regime"] = "day"
    else:
        out["key_fill_ratio"] = None
        out["regime"] = None
    if key:
        out["key_r_minus_b"] = int(round(key[0] - key[2]))
    else:
        out["key_r_minus_b"] = None
    if fill:
        out["fill_r_minus_b"] = int(round(fill[0] - fill[2]))
    else:
        out["fill_r_minus_b"] = None
    # 暖主光 + 冷补光 才是官方常见的“有体积”的组合
    if out["key_r_minus_b"] is not None and out["fill_r_minus_b"] is not None:
        out["warm_key_cool_fill"] = (out["key_r_minus_b"] > 0) and (out["fill_r_minus_b"] < 0)
    else:
        out["warm_key_cool_fill"] = None

    # 灯密度先给绝对数；除以可走面积在 join 阶段做
    out["lights_total"] = (out["light_count"] + out["light_spot_count"]
                           + out["point_spotlight_count"] + out["beam_spotlight_count"]
                           + out["projected_light_count"])

    # 雾的米制换算（fogstart/fogend 单位是 u）
    def to_m(v):
        try:
            return round(float(v) / U_PER_M, 2)
        except (TypeError, ValueError):
            return None

    out["fog_start_m"] = to_m(out.get("fog_start"))
    out["fog_end_m"] = to_m(out.get("fog_end"))
    out["fog_maxdensity_f"] = _safe_float(out.get("fog_maxdensity"))
    out["shadow_maxdistance_f"] = _safe_float(out.get("shadow_maxdistance"))
    return out


def _safe_float(v):
    """把实体字段安全转 float；空值/非法返回 None。"""
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_walk(path):
    """读 S14 的可走面积 CSV，返回 {map: row}；用于算灯密度与雾覆盖率。"""
    rows = {}
    if not path or not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            rows[r["map"]] = r
    return rows


def attach_density(row, walk):
    """把可走面积挂上来，算每 1000 m² 灯数与雾覆盖路网的比例。"""
    w = walk.get(row["map"])
    if not w:
        row["walkable_m2"] = None
        row["lights_per_1000m2"] = None
        row["fog_cover_ratio"] = None
        return row
    try:
        area = float(w["union_m2"])
    except (TypeError, ValueError):
        area = None
    row["walkable_m2"] = round(area, 0) if area else None
    if area:
        row["lights_per_1000m2"] = round(row["lights_total"] / (area / 1000.0), 2)
    else:
        row["lights_per_1000m2"] = None
    # 雾终点 / 路网直径：>1 说明雾没盖满全程，<0.5 说明远处全糊
    try:
        diam = float(w["diam_m"])
    except (TypeError, ValueError):
        diam = None
    if diam and row.get("fog_end_m"):
        row["fog_cover_ratio"] = round(row["fog_end_m"] / diam, 2)
    else:
        row["fog_cover_ratio"] = None
    return row


def normalize_map_key(name):
    """把文件名主干转成与 S14 可走面积表一致的键。

    官方名为 c2m1_highway；本机名为 all15_highrise_c1。
    本机五类都挂在第 1 章，三关即 m1/m2/m3，故折算成 c1m<关>_<类>，
    与 local_walkable_area.csv 的 map 列（c1m1_highrise … c1m3_wheat）对齐。
    """
    m = re.match(r"^all15_([a-z0-9]+)_c([1-9])$", name)
    if m:
        return "c1m%s_%s" % (m.group(2), m.group(1))
    return name


def quantiles(vals, ps=(0.25, 0.5, 0.75)):
    """给一组数算分位（inclusive 口径，与 S14 一致）；空集返回 None。"""
    v = sorted(x for x in vals if x is not None)
    if not v:
        return [None] * len(ps)
    out = []
    for p in ps:
        k = (len(v) - 1) * p
        lo = int(math.floor(k))
        hi = min(lo + 1, len(v) - 1)
        f = k - lo
        out.append(v[lo] * (1 - f) + v[hi] * f)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bsp-dir", required=True)
    ap.add_argument("--walk-csv", default="")
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--pattern", default=r"^c[1-5]m[1-5]_")
    ap.add_argument("--label", default="")
    args = ap.parse_args()

    pat = re.compile(args.pattern)
    files = []
    for d in args.bsp_dir.split(";"):
        d = d.strip()
        if not d or not os.path.isdir(d):
            continue
        files.extend(os.path.join(d, f) for f in sorted(os.listdir(d))
                     if f.lower().endswith(".bsp") and pat.match(f))
    if not files:
        raise SystemExit("目录里没有匹配的 bsp：" + args.bsp_dir)

    walk = load_walk(args.walk_csv)
    rows = []
    for path in files:
        fn = os.path.basename(path)
        try:
            r = scan_bsp(path)
        except Exception as exc:  # 单张失败不拖垮整批
            print("SKIP %s : %s: %s" % (fn, type(exc).__name__, exc))
            continue
        r["map_raw"] = r["map"]
        r["map"] = normalize_map_key(r["map"])
        r = attach_density(r, walk)
        r["label"] = args.label
        r["chapter"] = r["map"][:2]  # c1/c2/... 章号，用于章级一致性核对
        rows.append(r)
        print("%-24s key=%7s fill=%7s ratio=%7s warm/col=%s lights=%4d  fog=%s~%s m  x%.2f" % (
            r["map"], r["key_lum"], r["fill_lum"], r["key_fill_ratio"],
            r["warm_key_cool_fill"], r["lights_total"],
            r["fog_start_m"], r["fog_end_m"], r["fog_cover_ratio"] or 0))

    # 统一列序：原始量在前，派生量在后，空列也写，方便人工比对
    fields = [
        "label", "map", "map_raw", "chapter", "bsp_bytes",
        "has_light_environment", "has_env_sun", "has_shadow_control", "has_fog",
        "le_pitch", "le_light", "le_ambient", "le_lighthdr", "le_ambienthdr", "le_sunspread",
        "sun_pitch", "sun_angles", "sun_rendercolor", "sun_use_angles", "sun_spread",
        "shadow_angles", "shadow_color", "shadow_maxdistance", "shadow_distance",
        "fog_color", "fog_start", "fog_end", "fog_maxdensity", "fog_blend", "fog_farz",
        "fog_ctl_count", "fog_master_name", "fog_end_max_u", "fog_end_min_u",
        "fog_start_m", "fog_end_m", "fog_maxdensity_f", "shadow_maxdistance_f",
        "key_rgba", "fill_rgba", "key_lum", "fill_lum", "key_fill_ratio", "regime",
        "key_r_minus_b", "fill_r_minus_b", "warm_key_cool_fill",
        "light_count", "light_spot_count", "point_spotlight_count",
        "beam_spotlight_count", "projected_light_count", "glow_count",
        "color_correction_count", "lights_total", "walkable_m2", "lights_per_1000m2",
        "fog_cover_ratio",
    ]
    with open(args.out_csv, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})

    # ---- 终端汇总：直接给可写进笔记的分位数 ----
    def report(name, vals, fmt="%.2f"):
        q = quantiles(vals)
        good = [v for v in vals if v is not None]
        if not good:
            print("  %-22s 无数据" % name)
            return
        print("  %-22s min %s  Q1 %s  med %s  Q3 %s  max %s" % (
            name, fmt % min(good), fmt % q[0], fmt % q[1], fmt % q[2], fmt % max(good)))

    print("\n==== %s 汇总（%d 张） ====" % (args.label or args.out_csv, len(rows)))
    report("key_lum", [r["key_lum"] for r in rows])
    report("fill_lum", [r["fill_lum"] for r in rows])
    report("key_fill_ratio", [r["key_fill_ratio"] for r in rows])
    report("key R-B", [r["key_r_minus_b"] for r in rows], "%.0f")
    report("fill R-B", [r["fill_r_minus_b"] for r in rows], "%.0f")
    report("lights_total", [r["lights_total"] for r in rows], "%.0f")
    report("lights/1000m2", [r["lights_per_1000m2"] for r in rows])
    report("fog_end_m", [r["fog_end_m"] for r in rows])
    report("fog_cover_ratio", [r["fog_cover_ratio"] for r in rows])
    report("fog controller 数", [r.get("fog_ctl_count") for r in rows], "%.0f")
    warm = sum(1 for r in rows if r["warm_key_cool_fill"])
    print("  暖主光+冷补光：%d/%d" % (warm, len(rows)))
    print("  有 env_sun：%d/%d；有 shadow_control：%d/%d；有 fog：%d/%d" % (
        sum(1 for r in rows if r["has_env_sun"]), len(rows),
        sum(1 for r in rows if r["has_shadow_control"]), len(rows),
        sum(1 for r in rows if r["has_fog"]), len(rows)))

    # ---- 按天气档分组：夜/黄昏/白天三档的 key:fill 与灯密度完全不同，不能混算 ----
    print("\n  -- 按 regime 分组 --")
    for reg in ("day", "dusk", "night"):
        sub = [r for r in rows if r["regime"] == reg]
        if not sub:
            continue
        q = quantiles([r["key_fill_ratio"] for r in sub])
        qd = quantiles([r["lights_per_1000m2"] for r in sub])
        print("  %-6s n=%2d  key:fill %s~%s (med %s)  灯密度 %s~%s (med %s)" % (
            reg, len(sub),
            ("%.2f" % q[0]) if q[0] is not None else "-",
            ("%.2f" % q[2]) if q[2] is not None else "-",
            ("%.2f" % q[1]) if q[1] is not None else "-",
            ("%.2f" % qd[0]) if qd[0] is not None else "-",
            ("%.2f" % qd[2]) if qd[2] is not None else "-",
            ("%.2f" % qd[1]) if qd[1] is not None else "-"))

    # ---- 章级一致性：同一章内 _light / _ambient 是否同值（生成器必须做到） ----
    print("\n  -- 章级一致性 --")
    by_ch = {}
    for r in rows:
        by_ch.setdefault(r["chapter"], []).append(r)
    for ch in sorted(by_ch):
        sub = by_ch[ch]
        lights = {r.get("le_light") for r in sub}
        amb = {r.get("le_ambient") for r in sub}
        print("  %s：%d 张  _light %d 种  _ambient %d 种%s" % (
            ch, len(sub), len(lights), len(amb),
            "  ← 完全一致" if (len(lights) == 1 and len(amb) == 1) else ""))
    print("已写出：" + args.out_csv)


if __name__ == "__main__":
    main()
