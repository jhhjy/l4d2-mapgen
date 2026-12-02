# -*- coding: utf-8 -*-
"""把 2025 补抓的样本并入总索引，并对其中尚未抓取详情的视频补抓简介与评论。
说明：插件安装教程这类非实况内容会被排除（标题含"插件""安装"）。
"""
import json
import os
import random
import time
import urllib.request

WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
IDX = os.path.join(WS, "reports", "bili-thirdmap-index.json")
SUP = os.path.join(WS, "reports", "bili-2025-supplement.json")
OUT = os.path.join(WS, "reports", "bili-all-detail.jsonl")

HEAD = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
}

# 明显不是实况的标题关键词，直接排除
EXCLUDE = ("插件", "安装教程", "教学", "整合包下载")


def get_json(url):
    req = urllib.request.Request(url, headers=HEAD)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


# ---------- 1) 合并索引 ----------
idx = json.load(open(IDX, encoding="utf-8"))
sup = json.load(open(SUP, encoding="utf-8"))
have = {x["bvid"] for x in idx}
added = 0
for r in sup:
    if r["bvid"] in have:
        continue
    if any(k in r["title"] for k in EXCLUDE):
        print("排除非实况：%s" % r["title"][:40])
        continue
    idx.append({
        "bvid": r["bvid"], "title": r["title"], "duration": r["duration"],
        "pubdate": r["pubdate"], "author": r["author"], "play": r["play"],
        "kw": r["kw"],
    })
    have.add(r["bvid"])
    added += 1
idx.sort(key=lambda x: -(x["pubdate"] or 0))
json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("索引新增 %d 条，总数 %d 条" % (added, len(idx)))

# ---------- 2) 补抓详情 ----------
done = set()
if os.path.exists(OUT):
    with open(OUT, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    done.add(json.loads(line)["bvid"])
                except Exception:
                    pass

todo = [x for x in idx if x["bvid"] not in done]
print("\n待补抓详情 %d 条" % len(todo))

for n, x in enumerate(todo, 1):
    bv = x["bvid"]
    v = get_json("https://api.bilibili.com/x/web-interface/view?bvid=%s" % bv)
    if v.get("code") != 0:
        print("[%d/%d] %s 失败 code=%s" % (n, len(todo), bv, v.get("code")))
        continue
    d = v["data"]
    rec = {
        "bvid": bv, "aid": d["aid"], "title": d["title"], "pubdate": d["pubdate"],
        "pubY": time.strftime("%Y", time.localtime(d["pubdate"])),
        "duration": d["duration"], "author": d["owner"]["name"], "desc": d.get("desc", ""),
        "stat": {k: d["stat"].get(k) for k in ("view", "danmaku", "reply", "favorite", "coin", "like", "share")},
        "videos": d.get("videos", 1), "tname": d.get("tname", ""), "kw": x.get("kw", ""),
        "topReplies": [],
    }
    try:
        c = get_json("https://api.bilibili.com/x/v2/reply?type=1&oid=%d&sort=2&ps=20" % d["aid"])
        if c.get("code") == 0 and c.get("data") and c["data"].get("replies"):
            for rp in c["data"]["replies"]:
                msg = (rp.get("content", {}).get("message") or "").strip()
                if len(msg) >= 6:
                    rec["topReplies"].append({"like": rp.get("like", 0), "msg": msg[:300]})
                if len(rec["topReplies"]) >= 15:
                    break
    except Exception as e:
        print("  评论异常：%s" % e)

    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("[%d/%d] %s %s | %d秒 | 简介%d字 | 评论%d条"
          % (n, len(todo), bv, rec["title"][:24], rec["duration"], len(rec["desc"]), len(rec["topReplies"])))
    time.sleep(random.uniform(0.9, 1.5))

print("\n完成")
