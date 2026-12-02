"""拉取 UP 主「野鹤穿竹林_」合集 sid=3428022 的全部视频元数据。

合集共 526 条，先拿全量标题、BV、时长，统计总时长，
再决定逐帧扫描的分批策略；这一步不下载视频。
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

MID = 345199074
SID = 3428022
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
OUT = Path(__file__).resolve().parent.parent / "references" / "bili" / "up_collection.json"


def fetch(page: int) -> dict:
    u = (
        "https://api.bilibili.com/x/polymer/web-space/seasons_archives_list"
        f"?mid={MID}&season_id={SID}&sort_reverse=false&page_num={page}&page_size=30"
    )
    cookie = f"buvid3={str(uuid.uuid4()).upper()}infoc; b_nut={int(time.time())}"
    req = urllib.request.Request(
        u,
        headers={
            "User-Agent": UA,
            "Referer": f"https://space.bilibili.com/{MID}/channel/collectiondetail?sid={SID}",
            "Cookie": cookie,
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    first = fetch(1)
    if first.get("code") != 0:
        raise SystemExit(f"code={first.get('code')} msg={first.get('message')}")
    total = first["data"]["page"]["total"]
    archives = list(first["data"]["archives"])
    pages = (total + 29) // 30
    print(f"total={total} pages={pages}")
    for page in range(2, pages + 1):
        data = fetch(page)
        if data.get("code") != 0:
            print(f"page {page} failed: {data.get('code')} {data.get('message')}")
            time.sleep(3)
            continue
        archives.extend(data["data"]["archives"])
        print(f"page {page}/{pages}: {len(archives)}")
        time.sleep(1.0)

    # 去重，按发布时间倒序
    seen = {}
    for a in archives:
        seen[a["bvid"]] = a
    items = sorted(seen.values(), key=lambda x: x.get("pubdate", 0), reverse=True)
    total_sec = sum(int(a.get("duration") or 0) for a in items)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT} videos={len(items)} total={total_sec}s ({total_sec/3600:.1f}h)")
    print("top 20:")
    for a in items[:20]:
        print(a["bvid"], f'{a["duration"]//60:02d}:{a["duration"]%60:02d}', a["title"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
