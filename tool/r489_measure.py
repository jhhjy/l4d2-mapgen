# tool/r489_measure.py —— R489 三项指标的量画面脚本（纯 PIL，不依赖 numpy）
#
# 为什么单独写一个：numpy 在本机 Python 里没装，r475 的尺子脚本也跑不起来（traceback），
# 所以这里用 PIL 的 ImageStat / ImageChops 自己算三个数：
#   1) 海天线跳变：逐行平均亮度，取 y 380-560 内相邻行最大差（越接近 0 越「不是刀切」）
#   2) 船壳纹理方向比：|横向差|/|纵向差|，>1 说明主纹理是竖条（水泥/木板观感），<1 是水平钢板列
#   3) ROI 平均亮度：甲板 / 海面
#
# 用法：python -X utf8 tool\r489_measure.py --dir <frames> [--dir <frames> ...]

import sys
import argparse
from PIL import Image, ImageStat, ImageChops


def lum(img):
    """把 RGB 转成亮度图（PIL 的 L 已经按 Rec601 加权，和 0.2126/0.7152 差 2% 内，够用）"""
    return img.convert("L")


def row_mean(l, y, x0=0, x1=None):
    w = l.size[0]
    x1 = w if x1 is None else x1
    band = l.crop((x0, y, x1, y + 1))
    return ImageStat.Stat(band).mean[0]


def horizon_jump(l, y0=380, y1=560):
    means = [row_mean(l, y) for y in range(y0, y1)]
    best, at = 0.0, y0
    for i in range(len(means) - 1):
        d = abs(means[i + 1] - means[i])
        if d > best:
            best, at = d, y0 + i
    return best, at


def grad_ratio(l, box):
    roi = l.crop(box)
    gx = ImageStat.Stat(ImageChops.difference(roi, ImageChops.offset(roi, 1, 0))).mean[0]
    gy = ImageStat.Stat(ImageChops.difference(roi, ImageChops.offset(roi, 0, 1))).mean[0]
    return gx, gy, (gx / gy if gy else 0.0)


def roi_mean(l, box):
    return ImageStat.Stat(l.crop(box)).mean[0]


def band_scan(img, y0=340, y1=620, x0=120, x1=560):
    """【R491f 新增】「远岸带」厚度探测。

    为什么要这个：R491c 的画面里，天空与海之间夹着一条 70 多像素的土黄带，
    人眼读成「远岸」，但旧的 horizon_jump 只取「单次最大跳变」，抓不到这种「夹层」。
    做法：把每行取平均色，找相邻行色差最大的两处跳变；
    若两处相隔 >= 3 行、且各自都 > 6 级，中间那段就是既不像天空也不像海的「夹层」。
    """
    rows = []
    for y in range(y0, y1):
        st = ImageStat.Stat(img.crop((x0, y, x1, y + 1)))
        rows.append(st.mean[:3])
    diffs = []
    for i in range(len(rows) - 1):
        d = sum(abs(rows[i + 1][k] - rows[i][k]) for k in range(3)) / 3.0
        diffs.append((d, y0 + i))
    first = max(diffs, key=lambda t: t[0])
    # 找「第一处大跳变之后最近的一处够大的跳变」，而不是全局第二大——
    # 全局第二大常落在水面纹理噪声上，会把夹层厚度算成 0。
    cand = [t for t in diffs if abs(t[1] - first[1]) >= 2 and t[0] > 0.5 * first[0]]
    if not cand:
        return 0, first[0], 0
    second = min(cand, key=lambda t: abs(t[1] - first[1]))
    sep = abs(first[1] - second[1])
    if sep >= 3 and first[0] > 6 and second[0] > 6:
        return sep, first[0], second[0]
    return 0, first[0], second[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", action="append", required=True)
    a = ap.parse_args()
    for d in a.dir:
        for tag in ("S1_waterline", "S2_open_sea", "S3_aerial"):
            p = f"{d}/frames/{tag}.png" if not d.endswith("frames") else f"{d}/{tag}.png"
            try:
                im = Image.open(p).convert("RGB")
                l = lum(im)
            except FileNotFoundError:
                continue
            hj, hy = horizon_jump(l) if tag == "S2_open_sea" else (0.0, 0)
            gx, gy, r = grad_ratio(l, (200, 300, 1100, 420))
            deck = roi_mean(l, (420, 200, 880, 232))   # 【R492】旧 ROI (400,175,900,215) 有一半落在天上，改成真正的铺板带
            sea = roi_mean(l, (400, 560, 900, 700))
            # 【R491f】只在「海天对接」的机位测夹层：S2 贴水面、S3 航拍
            # S3 是航拍，画面中间是船，所以只看左侧 60–280 这一竖条（那里只有海和天）
            band = 0
            if tag == "S2_open_sea":
                band = band_scan(im, 340, 620, 120, 560)[0]
            elif tag == "S3_aerial":
                band = band_scan(im, 0, 260, 60, 280)[0]
            print(f"{d.split(chr(92))[-1]:>10} {tag:<13} horizon_jump={hj:5.1f}@y{hy:<3} "
                  f"hull_gx={gx:5.2f} hull_gy={gy:5.2f} ratio={r:4.2f} deck={deck:5.1f} sea={sea:5.1f} "
                  f"band={band:3d}px")


if __name__ == "__main__":
    sys.exit(main())
