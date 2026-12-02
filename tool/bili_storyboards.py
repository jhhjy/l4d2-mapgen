"""批量拉取 UP 主 526 个视频的 B 站故事板帧。

B 站 videoshot 接口每个视频返回若干张 10x10 拼图，每格是一帧；
主视频 58 分钟约 5 张 ≈ 500 帧，采样间隔约 7 秒。
这一步只下载拼图，不下载正片；后续再对重点视频做全帧率扫描。
"""

from __future__ import annotations

import json
import time
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "references" / "bili"
LIST = REF / "up_collection.json"
OUT = REF / "storyboards"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
COOKIE = f"buvid3={str(uuid.uuid4()).upper()}infoc; b_nut={int(time.time())}"


def get_json(url: str, referer: str) -> dict:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Referer": referer, "Cookie": COOKIE,
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download(url: str, path: Path, referer: str) -> int:
    if url.startswith("//"):
        url = "https:" + url
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer})
    with urllib.request.urlopen(req, timeout=40) as resp:
        data = resp.read()
    path.write_bytes(data)
    return len(data)


def main() -> int:
    videos = json.loads(LIST.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    index_path = OUT / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}
    total_bytes = 0
    for i, v in enumerate(videos, 1):
        bvid = v["bvid"]
        cache = OUT / bvid
        meta_path = cache / "meta.json"
        if meta_path.exists():
            continue
        try:
            data = get_json(
                f"https://api.bilibili.com/x/player/videoshot?bvid={bvid}&index=1",
                f"https://www.bilibili.com/video/{bvid}",
            )
            if data.get("code") != 0:
                print(f"[{i}/{len(videos)}] {bvid} API {data.get('code')} {data.get('message')}")
                time.sleep(8)
                continue
            payload = data["data"]
            images = payload.get("image") or []
            if not images:
                print(f"[{i}/{len(videos)}] {bvid} no storyboard")
                continue
            cache.mkdir(parents=True, exist_ok=True)
            saved = []
            for j, url in enumerate(images, 1):
                p = cache / f"sheet_{j:04d}.jpg"
                if not p.exists():
                    total_bytes += download(url, p, f"https://www.bilibili.com/video/{bvid}")
                saved.append(str(p.relative_to(REF)))
            meta = {
                "bvid": bvid,
                "title": v.get("title"),
                "duration": v.get("duration"),
                "img_x_len": payload.get("img_x_len"),
                "img_y_len": payload.get("img_y_len"),
                "img_x_size": payload.get("img_x_size"),
                "img_y_size": payload.get("img_y_size"),
                "sheets": saved,
            }
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            index[bvid] = meta
            index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{i}/{len(videos)}] {bvid} sheets={len(saved)} bytes={total_bytes/1e6:.1f}MB")
            time.sleep(0.25)
        except Exception as exc:                 # 单条失败不阻断全量
            print(f"[{i}/{len(videos)}] {bvid} FAIL {type(exc).__name__}: {exc}")
            time.sleep(5)
    print(f"done index={len(index)} bytes={total_bytes/1e6:.1f}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
