# -*- coding: utf-8 -*-
"""
r517_bili_grab.py —— 按清单批量抓取 B 站单通/走图视频（只要画面，不要音轨）

为什么单独写：
  现有 r494 管线固定抓 ≤480p 纯视频流，用来认路线够用，但看不清路缘小物件。
  本脚本按清单抓 ≤720p 纯视频流，文件仍比带音轨小，且能看清护栏/花箱/招牌。

用法：
  py -3 r517_bili_grab.py --manifest reports\r517_bili_batch_a.json

清单字段：
  type  六类之一（maze/highrise/island/bridge/wheat/metro）
  map   图名（用于归档与后续台账）
  bv    B 站 BV 号
  note  选片理由/是否单通

输出：
  D:\\L4D2_Work\\bili\\raw\\<BV>.mp4
  D:\\L4D2_Work\\bili\\_r517_dl.jsonl  每行一条下载结果（断点续跑依据）

纪律：
  - 已存在且 >20MB 的跳过，不重复下载；
  - 失败只记日志，不猜 cookies、不绕验证；
  - 只抓画面，后续抽帧不需要音轨。
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime

BILI = r"D:\L4D2_Work\bili"
RAW = os.path.join(BILI, "raw")
LOG = os.path.join(BILI, "_r517_dl.jsonl")
YTDLP = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python312\Scripts\yt-dlp.exe")


def log(rec):
    """追加一行 JSONL；打开即写，进程被杀也不丢已完成记录。"""
    with open(LOG, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    args = ap.parse_args()

    items = json.load(open(args.manifest, encoding="utf-8"))
    os.makedirs(RAW, exist_ok=True)

    for i, it in enumerate(items, 1):
        bv = it["bv"].strip()
        dst = os.path.join(RAW, bv + ".mp4")
        if os.path.exists(dst) and os.path.getsize(dst) > 20 * 1024 * 1024:
            print("[%d/%d] skip %s (已有 %.0fMB)" % (i, len(items), bv, os.path.getsize(dst) / 1e6))
            continue

        url = "https://www.bilibili.com/video/" + bv
        # bv* 优先纯视频流；拿不到再退回 best，避免整条失败
        cmd = [
            YTDLP, "--no-playlist", "--no-warnings", "--retries", "5",
            "--concurrent-fragments", "4", "-o", dst,
            "-f", "bv*[height<=720]/b[height<=720]/b", url,
        ]
        print("[%d/%d] %s %s" % (i, len(items), bv, it.get("map", "")))
        t0 = datetime.now()
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        except subprocess.TimeoutExpired:
            log({"bv": bv, "map": it.get("map"), "type": it.get("type"),
                 "status": "timeout", "ts": t0.isoformat(timespec="seconds")})
            print("  timeout")
            continue

        ok = p.returncode == 0 and os.path.exists(dst) and os.path.getsize(dst) > 1024 * 1024
        rec = {
            "bv": bv, "map": it.get("map"), "type": it.get("type"),
            "status": "ok" if ok else "fail",
            "mb": round(os.path.getsize(dst) / 1e6, 1) if os.path.exists(dst) else 0,
            "ts": t0.isoformat(timespec="seconds"),
            "err": "" if ok else (p.stderr or p.stdout or "")[-300:],
        }
        log(rec)
        print("  %s %.0fMB" % (rec["status"], rec["mb"]))
        if not ok:
            print("  ", rec["err"][:200])

    print("done")


if __name__ == "__main__":
    main()
