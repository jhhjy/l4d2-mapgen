"""下载与麦田/荒野/黄沙直接相关的 18 条视频（360p AVC），供全帧率/关键帧扫描。

只下载 360p，控制体积；主视频已有本地 1080p 文件，不重复下载。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "references" / "bili"
LIST = REF / "up_collection.json"
OUT = REF / "deep"
YTDLP = r"C:\Users\<user>\AppData\Local\Programs\Python\Python312\Scripts\yt-dlp.exe"
KEYWORDS = [
    "28年", "死亡中心", "黑色狂欢节", "教区", "农场", "乡村", "麦", "沼泽",
    "荒野", "沙漠", "黄沙", "田野", "field", "farm", "country", "rural",
    "overgrown", "wild", "drought", "dust", "dead center", "dark carnival", "parish",
]


def main() -> int:
    videos = json.loads(LIST.read_text(encoding="utf-8"))
    jobs = [v for v in videos if any(k.lower() in v["title"].lower() for k in KEYWORDS)]
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"relevant={len(jobs)}")
    for i, v in enumerate(jobs, 1):
        bvid = v["bvid"]
        dest = OUT / f"{bvid}.mp4"
        if dest.exists() and dest.stat().st_size > 1_000_000:
            print(f"[{i}/{len(jobs)}] skip {bvid}")
            continue
        print(f"[{i}/{len(jobs)}] {bvid} {v['title']} {v['duration']}s")
        cmd = [
            YTDLP, "--no-warnings", "--no-playlist", "--retries", "5",
            "-f", "30016", "-o", str(OUT / "%(id)s.%(ext)s"),
            f"https://www.bilibili.com/video/{bvid}",
        ]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            print(f"  FAIL {p.stdout[-500:]} {p.stderr[-500:]}")
        else:
            print(f"  ok {dest.stat().st_size/1e6:.1f}MB" if dest.exists() else "  ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
