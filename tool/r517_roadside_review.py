# -*- coding: utf-8 -*-
"""
r517_roadside_review.py —— 单通视频「路侧断面」抽帧 / 拼板 / 标注表工具

为什么单独写这个：
  用户要求看 B 站单通视频学地图设计，重点不是剧情推进，而是「道路两边怎么摆放」。
  既有 r494 管线是整片均匀抽帧（12~48 帧），用来认路线骨架够用，但路侧物件
  （护栏、路灯、车辆、花箱、招牌、轮胎堆、围挡）在 20 秒间隔里会整段漏掉。
  所以本工具只做三件事：按时间窗密抽、按时标拼板、生成固定字段的标注表。
  不做自动识别：看不清就写 unknown，宁可空着也不猜。

子命令：
  grab  --bv BVxxx --start 290 --end 370 --step 4 --width 960
  sheet --bv BVxxx --per 4 --cols 2
  table --bv BVxxx [--map 死亡中心]

输出目录：
  D:\\L4D2_Work\\bili\\roadside\\<BV>\\
    f_0290.0.jpg       帧文件，文件名即秒数
    sheet_01.jpg       拼板，每格左上角烧时间
    roadside_<BV>.csv  标注表骨架（只有表头）

纪律：
  1) 只抽指定时间窗，不整片逐帧；
  2) 帧名带秒数，标注表直接引用，避免「第几张」这种对不上的写法；
  3) 拼板保留原始帧宽，不做二次压缩以外的锐化/调色，防止误判材质与光照。
"""
import argparse
import csv
import glob
import json
import os
import subprocess
import sys

BILI = r"D:\L4D2_Work\bili"
RAW = os.path.join(BILI, "raw")
OUT_ROOT = os.path.join(BILI, "roadside")

# 标注表固定字段：先定字段再拉片，避免边看边改口径
FIELDS = [
    "map", "bv", "t_sec", "segment", "side", "band",
    "obj_class", "obj_type", "setback_m", "spacing_m",
    "height_class", "function", "confidence", "note",
]


def ffmpeg_exe():
    """返回可用的 ffmpeg；优先用 imageio-ffmpeg 自带二进制。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def out_dir(bv):
    """每个 BV 一个独立目录，便于整段回看与删改。"""
    d = os.path.join(OUT_ROOT, bv)
    os.makedirs(d, exist_ok=True)
    return d


def raw_path(bv):
    """校验原始视频存在，不存在直接报错，不静默跳过。"""
    p = os.path.join(RAW, bv + ".mp4")
    if not os.path.exists(p):
        raise SystemExit("找不到原始视频：%s" % p)
    return p


def cmd_grab(args):
    """按固定步长抽帧：一次 ffmpeg 调用完成，文件名回填真实秒数。"""
    src = raw_path(args.bv)
    d = out_dir(args.bv)
    dur = max(0.0, args.end - args.start)
    # fps=1/step 表示每 step 秒一帧；-ss 放在 -i 前是快速定位
    vf = "fps=1/%s,scale=%s:-2" % (args.step, args.width)
    cmd = [
        ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-ss", str(args.start), "-t", str(dur), "-i", src,
        "-vf", vf, "-q:v", "3",
        os.path.join(d, "tmp_%04d.jpg"),
    ]
    subprocess.run(cmd, check=True)
    # 重命名：tmp_0001.jpg 对应 start + 0*step，依次类推
    made = sorted(glob.glob(os.path.join(d, "tmp_*.jpg")))
    for i, p in enumerate(made):
        t = args.start + i * args.step
        dst = os.path.join(d, "f_%06.1f.jpg" % t)
        os.replace(p, dst)
    print("grab: %d 帧 -> %s" % (len(made), d))


def _font(size):
    """优先用微软雅黑，找不到退回默认字体（只影响标签美观）。"""
    from PIL import ImageFont
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def cmd_sheet(args):
    """把帧拼成 cols×rows 的拼板，每格左上角烧时间；格数少是为了看得清路侧物件。"""
    from PIL import Image, ImageDraw
    d = out_dir(args.bv)
    frames = sorted(glob.glob(os.path.join(d, "f_*.jpg")))
    if not frames:
        raise SystemExit("没有帧可拼：先跑 grab")
    per = args.per
    cols = args.cols
    rows = (per + cols - 1) // cols
    group = 1
    for s in range(0, len(frames), per):
        batch = frames[s:s + per]
        ims = [Image.open(p).convert("RGB") for p in batch]
        w, h = ims[0].size
        canvas = Image.new("RGB", (w * cols, h * rows), (20, 20, 20))
        draw = ImageDraw.Draw(canvas)
        fnt = _font(max(16, w // 40))
        for i, im in enumerate(ims):
            r, c = divmod(i, cols)
            canvas.paste(im, (c * w, r * h))
            label = os.path.basename(batch[i]).replace("f_", "").replace(".jpg", "s")
            # 黑底标签条，保证在亮画面上也读得清
            draw.rectangle([c * w, r * h, c * w + fnt.getlength(label) + 12, r * h + fnt.size + 8],
                           fill=(0, 0, 0))
            draw.text((c * w + 6, r * h + 4), label, fill=(255, 220, 80), font=fnt)
        out = os.path.join(d, "sheet_%02d.jpg" % group)
        canvas.save(out, quality=88)
        print("sheet:", out)
        group += 1


def cmd_table(args):
    """生成空标注表；已存在则不覆盖，防止误清手工标注。"""
    d = out_dir(args.bv)
    p = os.path.join(d, "roadside_%s.csv" % args.bv)
    if os.path.exists(p):
        print("已存在，不覆盖：", p)
        return
    with open(p, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(FIELDS)
    print("table:", p)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("grab")
    g.add_argument("--bv", required=True)
    g.add_argument("--start", type=float, required=True)
    g.add_argument("--end", type=float, required=True)
    g.add_argument("--step", type=float, default=4.0)
    g.add_argument("--width", type=int, default=960)

    s = sub.add_parser("sheet")
    s.add_argument("--bv", required=True)
    s.add_argument("--per", type=int, default=4)
    s.add_argument("--cols", type=int, default=2)

    t = sub.add_parser("table")
    t.add_argument("--bv", required=True)

    args = ap.parse_args()
    if args.cmd == "grab":
        cmd_grab(args)
    elif args.cmd == "sheet":
        cmd_sheet(args)
    elif args.cmd == "table":
        cmd_table(args)


if __name__ == "__main__":
    main()
