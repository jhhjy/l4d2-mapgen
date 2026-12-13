# -*- coding: utf-8 -*-
"""
r515_frame_grab.py —— R515 线2：定点抽帧工具（本地解码，不启游戏、不编译）

用途：为 ≥30 条「带 BV + 精确时间戳」的抽帧观察落盘关键帧图，
帧图存入 reports\\r515_frame_shots\\，文件名含 BV 与 mmss 时间戳，便于报告引用。

抽帧通路（本机无系统 ffmpeg，按任务允许用 pip 包自带二进制）：
  - 解码后端优先 imageio-ffmpeg 自带 ffmpeg-win 二进制；
  - 仅抽画面（纯视频流即可），-ss 放在 -i 之前做关键帧快速 seek，再 -frames:v 1。

子命令：
  local  --bv BV --t 90 --outdir ...      从本地 D:\\L4D2_Work\\bili\\raw\\<BV>.mp4 抽一帧
  batch  --json shots.json                 批量抽帧，shots.json 项：{bv, t(秒), note}

本文件全部函数带中文注释。
"""
import argparse
import json
import os
import subprocess

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
RAW = r"D:\L4D2_Work\bili\raw"
OUTDIR = os.path.join(WORK, "reports", "r515_frame_shots")


def ffmpeg_exe():
    """返回可用 ffmpeg 路径：优先 imageio-ffmpeg 自带，退回系统 ffmpeg。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def fmt_ts(sec):
    """秒数转 mmss（不足两位补零），用于文件名。"""
    sec = int(round(sec))
    return "%02d%02d" % (sec // 60, sec % 60)


def grab_one(bv, t_sec, outdir, label=""):
    """从本地 mp4 在 t_sec 抽一帧，返回落盘路径；失败返回 None 与原因。"""
    os.makedirs(outdir, exist_ok=True)
    # 兼容 .mp4 / .webm / .mkv 等扩展名兜底
    src = None
    for ext in (".mp4", ".webm", ".mkv", ".flv"):
        cand = os.path.join(RAW, bv + ext)
        if os.path.exists(cand):
            src = cand
            break
    if src is None:
        return None, "本地无视频文件：%s" % bv
    tag = ("_" + label) if label else ""
    dst = os.path.join(outdir, "%s_%s%s.jpg" % (bv, fmt_ts(t_sec), tag))
    exe = ffmpeg_exe()
    cmd = [exe, "-y", "-loglevel", "error", "-ss", str(max(0, t_sec)),
           "-i", src, "-frames:v", "1", "-q:v", "3",
           "-vf", "scale=960:-2", dst]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if os.path.exists(dst) and os.path.getsize(dst) > 5000:
        return dst, ""
    return None, (proc.stderr or proc.stdout or "")[-200:]


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("local")
    l.add_argument("--bv", required=True)
    l.add_argument("--t", type=float, required=True, help="抽帧秒数")
    l.add_argument("--label", default="")
    l.add_argument("--outdir", default=OUTDIR)
    b = sub.add_parser("batch")
    b.add_argument("--json", required=True, help="批量抽帧清单 json")
    b.add_argument("--outdir", default=OUTDIR)
    args = ap.parse_args(argv)

    if args.cmd == "local":
        dst, err = grab_one(args.bv, args.t, args.outdir, args.label)
        print(json.dumps({"bv": args.bv, "t": args.t, "frame": dst, "err": err},
                         ensure_ascii=False))
    elif args.cmd == "batch":
        items = json.load(open(args.json, encoding="utf-8"))
        ok, fail = [], []
        for it in items:
            dst, err = grab_one(it["bv"], it["t"], args.outdir, it.get("note", ""))
            (ok if dst else fail).append(
                {"bv": it["bv"], "t": it["t"], "frame": dst or "", "err": err})
        print("成功 %d / 失败 %d" % (len(ok), len(fail)))
        for f in fail:
            print("FAIL", f["bv"], f["err"])
        with open(os.path.join(args.outdir, "_grab_report.json"), "w", encoding="utf-8") as fp:
            json.dump({"ok": ok, "fail": fail}, fp, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
