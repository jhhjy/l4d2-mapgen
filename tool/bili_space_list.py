"""拉取 B 站 UP 主「野鹤穿竹林_」的完整视频列表（WBI 签名版）。

用途：用户要求参考主视频以及该 UP 的其他视频，逐帧扫描。
B 站旧 space/arc/search 接口会 412，需要 wbi_img 的两个 key 做签名。
只读公开数据，不登录、不下载。
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

MID = 345199074
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
MIXIN_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": UA, "Referer": f"https://space.bilibili.com/{MID}/video"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_mixin_key() -> str:
    nav = fetch_json("https://api.bilibili.com/x/web-interface/nav")
    wbi = nav["data"]["wbi_img"]
    img_key = wbi["img_url"].rsplit("/", 1)[-1].split(".", 1)[0]
    sub_key = wbi["sub_url"].rsplit("/", 1)[-1].split(".", 1)[0]
    raw = img_key + sub_key
    return "".join(raw[i] for i in MIXIN_TAB)[:32]


def signed_url(params: dict, mixin: str) -> str:
    params = {**params, "wts": int(time.time())}
    query = urllib.parse.urlencode(sorted(params.items()))
    w_rid = hashlib.md5((query + mixin).encode("utf-8")).hexdigest()
    return "https://api.bilibili.com/x/space/wbi/arc/search?" + query + "&w_rid=" + w_rid


def main() -> int:
    mixin = get_mixin_key()
    all_videos = []
    page = 1
    total = None
    while True:
        params = {
            "mid": MID,
            "ps": 30,
            "pn": page,
            "order": "pubdate",
            "platform": "web",
            "web_location": 1550101,
        }
        data = fetch_json(signed_url(params, mixin))
        if data.get("code") != 0:
            raise SystemExit(f"API code={data.get('code')} msg={data.get('message')}")
        payload = data["data"]
        total = payload["page"]["count"]
        vlist = payload["list"]["vlist"]
        all_videos.extend(vlist)
        print(f"page {page}: +{len(vlist)} / total {total}")
        if len(all_videos) >= total or not vlist:
            break
        page += 1
        time.sleep(0.8)

    out = Path(__file__).resolve().parent.parent / "references" / "bili" / "up_videos.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(all_videos, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", out, "videos", len(all_videos), "total", total)
    for v in all_videos:
        print(v.get("bvid"), v.get("length"), v.get("title"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
