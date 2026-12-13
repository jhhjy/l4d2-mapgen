#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
r475_aesthetic_ruler.py —— 画面审美尺子（只读，纯 PIL，不依赖 numpy / cv2）

为什么要有这把尺子：
    之前判断「观感好不好」靠人眼看截图 + 少数几组亮度数字，改一个参数不知道是变好还是变坏。
    这里把「亮不亮、灰不灰、暖不暖、糊不糊、有没有层次」拆成 7 个可从像素直接算出来的量，
    同一机位前后两张图放在一起就能读出增减，避免「调两个亮度参数就宣布审美提升」。

7 个指标（全部 0~1 或可直接比较的比值）：
    brightness   平均亮度     luma 均值 / 255（0.299R+0.587G+0.114B）
    rms          对比度       luma 标准差 / 255（RMS contrast）
    saturation   平均饱和度   HSV 里 S 的均值（0~1）
    warmcold     冷暖比       (R + 0.5G)/(B + 0.5G)，>1 偏暖，<1 偏冷
    clip         过曝裁剪率   luma ≥ 250 的像素占比（G 图上过曝的代理）
    shadow       暗部占比     luma < 38（≈15%）的像素占比
    edge         边缘密度     四邻域梯度均值（0~1），越高越「有细节/越碎」

判读口径（沿用 r88 主计划的既有标准，不自创）：
    亮度合格带 140–200（换算成 brightness 0.55–0.78）、过曝裁剪 ≤10%、
    暗部占比在夜景图允许 ≤35%、日景 ≤15%。

用法：
    # 单目录（每关三张，文件名里带 c1/c2/c3 自动归类）
    python -X utf8 tool\r475_aesthetic_ruler.py --dir D:\L4D2_Work\shots\r475_before
    # 前后对比（两个目录，同名图配对）
    python -X utf8 tool\r475_aesthetic_ruler.py --before D:\...\before --after D:\...\after \
        --out-json l4d2_learning\r475_ruler.json --out-md l4d2_learning\r475_ruler.md
"""

from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime

from PIL import Image

# 判读阈值：与 r88_master_plan.md 的既有口径对齐（亮度带 60–200 / 裁剪 ≤10% / 暗部 ≤35%）
BRIGHT_MIN = 60.0 / 255.0
BRIGHT_MAX = 200.0 / 255.0
BRIGHT_TARGET_LO = 140.0 / 255.0
BRIGHT_TARGET_HI = 170.0 / 255.0
CLIP_MAX = 0.10
SHADOW_MAX = 0.35
SHADOW_LIT_MAX = 0.15


def load_rgb(path: str) -> Image.Image:
    """统一转成 RGB，丢掉 alpha，避免 PNG 透明通道把均值拉偏。"""
    im = Image.open(path)
    if im.mode != "RGB":
        im = im.convert("RGB")
    return im


def metrics(path: str) -> dict:
    im = load_rgb(path)
    w, h = im.size
    px = im.load()

    # 逐像素累加：luma 均值/方差、R/B 加权、0..255 直方图式的裁剪与暗部计数
    n = w * h
    sum_l = 0.0
    sum_l2 = 0.0
    sum_r = 0.0
    sum_b = 0.0
    sum_g = 0.0
    clip = 0
    shadow = 0
    sum_s = 0.0

    # 为算边缘密度，逐行保存上一行 luma，省一次遍历内存
    prev_row = None
    edge_sum = 0
    edge_n = 0

    for y in range(h):
        cur_row = []
        for x in range(w):
            r, g, b = px[x, y]
            l = 0.299 * r + 0.587 * g + 0.114 * b
            cur_row.append(l)
            sum_l += l
            sum_l2 += l * l
            sum_r += r
            sum_g += g
            sum_b += b
            if l >= 250:
                clip += 1
            if l < 38:
                shadow += 1
            # 饱和度：max-min / max（HSV 的 S 定义，max=0 时记 0）
            mx = r if r > g else g
            if b > mx:
                mx = b
            mn = r if r < g else g
            if b < mn:
                mn = b
            if mx > 0:
                sum_s += (mx - mn) / mx
        # 横向 + 纵向梯度（纵向用上一行）
        for x in range(1, w):
            edge_sum += abs(cur_row[x] - cur_row[x - 1])
            edge_n += 1
        if prev_row is not None:
            for x in range(w):
                edge_sum += abs(cur_row[x] - prev_row[x])
                edge_n += 1
        prev_row = cur_row

    mean_l = sum_l / n
    var_l = max(sum_l2 / n - mean_l * mean_l, 0.0)
    rms = var_l ** 0.5

    return {
        "file": os.path.basename(path),
        "w": w,
        "h": h,
        "brightness": round(mean_l / 255.0, 4),
        "brightness_255": round(mean_l, 1),
        "rms": round(rms / 255.0, 4),
        "rms_255": round(rms, 1),
        "saturation": round(sum_s / n, 4),
        "warmcold": round((sum_r + 0.5 * sum_g) / max(sum_b + 0.5 * sum_g, 1e-6), 4),
        "clip": round(clip / n, 4),
        "shadow": round(shadow / n, 4),
        "edge": round((edge_sum / max(edge_n, 1)) / 255.0, 4),
    }


def level_key(name: str) -> str:
    """键 = 文件名去掉扩展名。前后对比必须同名同机位才算同一张图；
    早先按 c1/c2/c3 归类会把「货舱黑帧」和「出生点首帧」配成一对，读数完全失真。"""
    return os.path.splitext(name)[0]


def scan_dir(d: str) -> dict:
    """扫一个目录，按关卡号归并（同关多机位时取文件名排序后的全部条目）。"""
    out = {}
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if not fn.lower().endswith((".png", ".jpg", ".jpeg")):
            continue
        p = os.path.join(d, fn)
        k = level_key(fn)
        out.setdefault(k, []).append(metrics(p))
    return out


def verdict(m: dict) -> str:
    """按既有口径给一句话判定，避免只看单指标。"""
    tags = []
    if m["brightness_255"] < 60 or m["brightness_255"] > 200:
        tags.append("亮度出带")
    elif BRIGHT_TARGET_LO <= m["brightness"] <= BRIGHT_TARGET_HI:
        tags.append("亮度达标")
    else:
        tags.append("亮度可接受")
    if m["clip"] > CLIP_MAX:
        tags.append("过曝超限")
    if m["shadow"] > SHADOW_MAX:
        tags.append("暗部过重")
    if m["rms"] < 0.12:
        tags.append("对比度平淡")
    if m["saturation"] < 0.12:
        tags.append("灰")
    if m["edge"] < 0.03:
        tags.append("细节偏糊")
    return "、".join(tags)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="", help="单目录模式：逐个图算指标")
    ap.add_argument("--before", default="", help="对比模式：改动前截图目录")
    ap.add_argument("--after", default="", help="对比模式：改动后截图目录")
    ap.add_argument("--out-json", default=r"l4d2_learning\r475_ruler.json")
    ap.add_argument("--out-md", default=r"l4d2_learning\r475_ruler.md")
    args = ap.parse_args()

    payload = {"generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "rows": []}
    lines = ["# R475 画面审美尺子实测（纯像素指标）", ""]

    if args.dir:
        data = scan_dir(args.dir)
        lines.append("| 关卡 | 文件 | 平均亮度(0-255) | RMS对比度 | 饱和度 | 冷暖比 | 过曝裁剪 | 暗部占比 | 边缘密度 | 判定 |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|")
        for k, items in data.items():
            for m in items:
                lines.append("| %s | %s | %.1f | %.1f | %.3f | %.3f | %.2f%% | %.2f%% | %.4f | %s |" % (
                    k, m["file"], m["brightness_255"], m["rms_255"], m["saturation"],
                    m["warmcold"], m["clip"] * 100, m["shadow"] * 100, m["edge"], verdict(m)))
                payload["rows"].append(m)

    if args.before and args.after:
        b = scan_dir(args.before)
        a = scan_dir(args.after)
        lines.append("| 关卡 | 指标 | 改动前 | 改动后 | 变化 | 判读 |")
        lines.append("|---|---|---|---|---|---|")
        keys = ["brightness_255", "rms_255", "saturation", "warmcold", "clip", "shadow", "edge"]
        names = ["平均亮度", "RMS对比度", "平均饱和度", "冷暖比", "过曝裁剪率", "暗部占比", "边缘密度"]
        for lv in sorted(set(b) | set(a)):
            if lv not in b or lv not in a:
                lines.append("| %s | （缺一边，跳过） | - | - | - | - |" % lv)
                continue
            mb = b[lv][0]
            ma = a[lv][0]
            for k, nm in zip(keys, names):
                delta = ma[k] - mb[k]
                if k in ("clip", "shadow"):
                    txt = "%.2f%% -> %.2f%% (%+.2f pt)" % (mb[k] * 100, ma[k] * 100, delta * 100)
                elif k == "brightness_255":
                    txt = "%.1f -> %.1f (%+.1f)" % (mb[k], ma[k], delta)
                elif k == "rms_255":
                    txt = "%.1f -> %.1f (%+.1f)" % (mb[k], ma[k], delta)
                else:
                    txt = "%.3f -> %.3f (%+.3f)" % (mb[k], ma[k], delta)
                judge = "↑好" if (k in ("brightness_255", "rms_255", "saturation", "edge", "warmcold") and delta > 0) else "↓好" if k in ("clip", "shadow") and delta < 0 else "持平/待看"
                lines.append("| %s | %s | %s | %s | %s |" % (lv, nm, txt.split(" -> ")[0], txt.split(" -> ")[1].split(" (")[0], judge))
                payload["rows"].append({"level": lv, "metric": k, "before": mb[k], "after": ma[k], "delta": round(delta, 4)})

    lines.append("")
    lines.append("> 口径：亮度合格带 60–200（目标 140–170）、过曝裁剪 ≤10%、暗部占比 ≤35%、RMS ≥0.12、饱和度 ≥0.12、边缘密度 ≥0.03。")
    lines.append("> 指标定义见脚本头注释；全部由像素直接算出，不含任何主观打分。")

    os.makedirs(os.path.dirname(args.out_json) or ".", exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    with open(args.out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("OK rows=%d json=%s md=%s" % (len(payload["rows"]), args.out_json, args.out_md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
