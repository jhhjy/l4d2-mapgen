# -*- coding: utf-8 -*-
"""补抓 2025 年的三方图实况样本。
原因：首轮索引 2025 年只有 4 条，明显覆盖不足，需要单独针对 2025 年做多关键词检索。
过滤：时长 >= 600 秒、标题含求生/L4D2/三方、发布时间落在 2025 年内、去重。
"""
import json
import os
import time
import urllib.parse
import urllib.request

WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
HEAD = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
}

# 多条针对性关键词，尽量把 2025 年的三方图实况都捞出来
KWS = [
    "2025 求生之路2 三方图",
    "求生之路2 2025 新图 实况",
    "L4D2 2025 三方 通关",
    "求生之路2 三方图 年度 2025",
    "求生之路2 神图 2025",
    "求生之路2 国产三方图 2025",
    "求生之路2 新三方图 试玩",
]

# 2025 年的时间窗（本地时区）
T0 = int(time.mktime(time.strptime("2025-01-01", "%Y-%m-%d")))
T1 = int(time.mktime(time.strptime("2026-01-01", "%Y-%m-%d")))


def dur_to_sec(s):
    """'12:34' / '1:02:03' → 秒。"""
    if not s:
        return 0
    p = [int(x) for x in s.split(":")]
    if len(p) == 2:
        return p[0] * 60 + p[1]
    if len(p) == 3:
        return p[0] * 3600 + p[1] * 60 + p[2]
    return 0


def get_json(url):
    req = urllib.request.Request(url, headers=HEAD)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


# 读已有索引，用于去重与统计
old = json.load(open(os.path.join(WS, "reports", "bili-thirdmap-index.json"), encoding="utf-8"))
have = {x["bvid"] for x in old}

rows = {}
for kw in KWS:
    q = urllib.parse.quote(kw)
    for page in (1, 2, 3):
        u = ("https://api.bilibili.com/x/web-interface/search/type?search_type=video"
             "&keyword=%s&page=%d" % (q, page))
        try:
            resp = get_json(u)
        except Exception as e:
            print("跳过 %s p%d：%s" % (kw, page, e))
            continue
        if resp.get("code") != 0:
            print("  %s p%d code=%s" % (kw, page, resp.get("code")))
            continue
        for it in (resp.get("data") or {}).get("result") or []:
            bv = it.get("bvid")
            title = (it.get("title") or "").replace('<em class="keyword">', "").replace("</em>", "")
            if not bv or it.get("type") == "ketang":
                continue
            if dur_to_sec(it.get("duration")) < 600:
                continue
            if not any(k in title for k in ("求生", "L4D2", "l4d2", "三方", "僵尸")):
                continue
            pd = it.get("pubdate") or 0
            if not (T0 <= pd < T1):
                continue
            rows[bv] = {
                "bvid": bv,
                "title": title,
                "duration": it.get("duration"),
                "pubdate": pd,
                "author": it.get("author"),
                "play": it.get("play"),
                "kw": kw,
                "isNew": bv not in have,
            }
        time.sleep(0.5)

new_only = [r for r in rows.values() if r["isNew"]]
print("2025 年内命中 %d 条，其中索引里没有的新样本 %d 条" % (len(rows), len(new_only)))
print("\n新样本（按播放量）：")
for r in sorted(new_only, key=lambda x: -(x.get("play") or 0)):
    print("  %-14s %7s %7s播放 | %s" % (r["bvid"], r["duration"], r["play"], r["title"][:56]))

p = os.path.join(WS, "reports", "bili-2025-supplement.json")
json.dump(sorted(rows.values(), key=lambda x: -(x.get("play") or 0)), open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\n已写入 %s" % p)
