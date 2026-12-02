# -*- coding: utf-8 -*-
"""批量收集 B 站 L4D2 三方图实况视频（近五年），按年份分桶，供后续抽样抓简介。
过滤规则：时长 >= 10 分钟（排除切片/短剪）、标题须含求生/L4D2/三方。
"""
import json
import os
import time
import urllib.parse
import urllib.request

HEAD = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
}

# 多角度关键词，覆盖"实况 / 推荐 / 评测 / 通关"四类内容
KWS = [
    "求生之路2 三方图 实况",
    "求生之路2 三方图 推荐",
    "求生之路2 三方战役 通关",
    "L4D2 三方图 评测",
    "求生之路2 自定义地图 实况",
]

def dur_to_sec(s):
    """把 '12:34' 或 '1:02:03' 转成秒数。"""
    if not s:
        return 0
    parts = [int(x) for x in s.split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return 0

rows = {}
for kw in KWS:
    q = urllib.parse.quote(kw)
    for page in (1, 2, 3):
        u = ("https://api.bilibili.com/x/web-interface/search/type?search_type=video"
             "&keyword=%s&page=%d" % (q, page))
        try:
            resp = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=HEAD), timeout=20).read())
        except Exception as e:
            print("跳过 %s p%d：%s" % (kw, page, e))
            continue
        res = (resp.get("data") or {}).get("result") or []
        for it in res:
            bv = it.get("bvid")
            title = it.get("title", "").replace('<em class="keyword">', "").replace("</em>", "")
            if not bv or it.get("type") == "ketang":
                continue
            # 只要实况类：时长 10 分钟以上
            if dur_to_sec(it.get("duration")) < 600:
                continue
            # 标题必须与求生之路相关，排除纯教程/无关
            if not any(k in title for k in ("求生", "L4D2", "l4d2", "三方")):
                continue
            rows[bv] = {
                "bvid": bv,
                "title": title,
                "duration": it.get("duration"),
                "pubdate": it.get("pubdate"),
                "author": it.get("author"),
                "play": it.get("play"),
                "kw": kw,
            }
        time.sleep(0.4)

# 按年份分桶输出
by_year = {}
for r in rows.values():
    y = time.strftime("%Y", time.localtime(r["pubdate"])) if r["pubdate"] else "未知"
    by_year.setdefault(y, []).append(r)

print("共收集 %d 个视频" % len(rows))
for y in sorted(by_year, reverse=True):
    lst = sorted(by_year[y], key=lambda x: -(x["play"] or 0))
    print("\n===== %s 年（%d 个）=====" % (y, len(lst)))
    for it in lst[:12]:
        print("  %-13s %7s %6s播放 | %s" % (it["bvid"], it["duration"], it["play"], it["title"][:62]))

p = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\bili-thirdmap-index.json"
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w", encoding="utf-8") as f:
    json.dump(sorted(rows.values(), key=lambda x: -(x["pubdate"] or 0)), f, ensure_ascii=False, indent=2)
print("\n索引已写入 %s" % p)
