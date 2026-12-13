# -*- coding: utf-8 -*-
"""
r515_dl.py —— R515 线2：yt-dlp 低清纯视频下载（仅画面，不启游戏、不编译）。

本机无系统 ffmpeg；下载只取 ≤480p 的 avc1 纯视频流（无音轨，体积减半），
抽帧由 r515_frame_grab.py 用 imageio-ffmpeg 完成。
需要登录/大会员的片返回失败标记后跳过，不猜密码、不绕验证。

子命令：
  one  --bv BV            下载单条（已存在则跳过）
  batch --json list.json  批量下载，list.json 为 BV 字符串数组
"""
import argparse
import json
import os
import subprocess

RAW = r"D:\L4D2_Work\bili\raw"
# 本机已装的 yt-dlp 可执行（上一轮实测可用）
YTDLP = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python312\Scripts\yt-dlp.exe")


def already(bv):
    """已有可用视频文件（>200KB）则视为完成，避免重复下载。"""
    for ext in (".mp4", ".webm", ".mkv"):
        p = os.path.join(RAW, bv + ext)
        if os.path.exists(p) and os.path.getsize(p) > 200000:
            return p
    return None


def download(bv):
    """下载单条 ≤480p 纯视频；返回 (路径或None, 错误)。"""
    os.makedirs(RAW, exist_ok=True)
    hit = already(bv)
    if hit:
        return hit, "cached"
    out_tpl = os.path.join(RAW, bv + ".%(ext)s")
    url = "https://www.bilibili.com/video/" + bv
    fmt = "bv*[height<=480][vcodec^=avc1]/bv*[height<=480]/b[height<=480]/bv*"
    cmd = [YTDLP, "--no-playlist", "--no-warnings", "--write-info-json",
           "--retries", "3", "--concurrent-fragments", "4",
           "-o", out_tpl, "-f", fmt, url]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return None, "timeout-900s"
    hit = already(bv)
    if hit:
        return hit, ""
    return None, (proc.stderr or proc.stdout or "")[-300:]


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("one"); o.add_argument("--bv", required=True)
    b = sub.add_parser("batch"); b.add_argument("--json", required=True)
    args = ap.parse_args(argv)

    if args.cmd == "one":
        p, err = download(args.bv)
        print(json.dumps({"bv": args.bv, "ok": bool(p), "file": p or "", "err": err},
                         ensure_ascii=False))
    else:
        bvs = json.load(open(args.json, encoding="utf-8"))
        ok, fail = [], []
        for bv in bvs:
            p, err = download(bv)
            (ok if p else fail).append({"bv": bv, "err": err})
            print(("OK " if p else "FAIL ") + bv + (" " + err if err and not p else ""))
        print("成功 %d / 失败 %d" % (len(ok), len(fail)))
        with open(os.path.join(RAW, "_r515_dl_report.json"), "w", encoding="utf-8") as fp:
            json.dump({"ok": ok, "fail": fail}, fp, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
