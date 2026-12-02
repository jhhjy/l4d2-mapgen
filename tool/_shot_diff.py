# -*- coding: utf-8 -*-
# 用途：判断两张截图之间"角色有没有真的移动"，而不是"引擎动画在动"
# 背景：L4D2 静止站立时，丧尸在走、粒子在飘、血液在变，每帧都不同，md5 必然不同。
#      单看 md5 或文件体积，证明不了角色移动。
# 判据：角色移动时，镜头前方的墙面/地面会发生整体视差位移——变化像素会大范围、
#      成片出现，且集中在画面中下部（地面 + 墙面交界）。
#      纯引擎动画的变化则是零散小块（丧尸轮廓、粒子）。
# 输出：变化像素占比、变化区域分布（上/中/下部）、是否判定为"整体位移"
import sys
from PIL import Image, ImageChops

def analyze(path_a, path_b, threshold=18):
    """对比两张图，返回变化统计"""
    a = Image.open(path_a).convert("RGB")
    b = Image.open(path_b).convert("RGB")
    if a.size != b.size:
        return {"error": "两张图尺寸不同：%s vs %s" % (a.size, b.size)}
    w, h = a.size

    # 逐像素绝对差，再转灰度
    diff = ImageChops.difference(a, b).convert("L")

    # 统计超过阈值的像素（阈值用来滤掉压缩噪点）
    hist = diff.histogram()
    total = w * h
    changed = 0
    for i in range(threshold, 256):
        changed += hist[i]
    ratio = changed / total * 100.0

    # 把画面横切三段，看变化集中在哪里
    bands = []
    for name, y0, y1 in [("上", 0, h // 3), ("中", h // 3, 2 * h // 3), ("下", 2 * h // 3, h)]:
        crop = diff.crop((0, y0, w, y1))
        ch = crop.histogram()
        cnt = sum(ch[threshold:])
        bands.append((name, cnt / ((y1 - y0) * w) * 100.0))

    # 找变化的边界框，判断是"整片"还是"零散"
    bbox = diff.point(lambda v: 255 if v >= threshold else 0).getbbox()

    return {
        "size": (w, h),
        "changed_pct": ratio,
        "bands": bands,
        "bbox": bbox,
        "verdict": judge(ratio, bands, bbox, w, h),
    }

def judge(ratio, bands, bbox, w, h):
    """按经验阈值给结论"""
    if ratio < 2.0:
        return "几乎没变（<2%）：两张图基本是同一静态画面"
    if bbox is None:
        return "没有超过阈值的变化"
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    coverage_w = bw / w * 100.0
    lower = bands[2][1]
    if ratio > 12.0 and coverage_w > 70.0 and lower > 10.0:
        return "判定：画面发生整体位移（墙面/地面成片变化，横向覆盖 >70%）——角色很可能真的在移动"
    if ratio > 6.0 and coverage_w > 45.0:
        return "倾向：中等范围变化，可能移动也可能只是镜头抖动，需再看第三张"
    return "判定：局部零散变化（丧尸/粒子/光照闪烁）——不能证明角色移动"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python _shot_diff.py 图A 图B [阈值=18]")
        sys.exit(1)
    thr = int(sys.argv[3]) if len(sys.argv) > 3 else 18
    r = analyze(sys.argv[1], sys.argv[2], thr)
    if "error" in r:
        print(r["error"])
        sys.exit(1)
    print("尺寸:", r["size"])
    print("变化像素占比: %.2f%%" % r["changed_pct"])
    print("分段变化率: " + " / ".join("%s部 %.2f%%" % (b[0], b[1]) for b in r["bands"]))
    print("变化区域边界框:", r["bbox"])
    print("结论:", r["verdict"])
