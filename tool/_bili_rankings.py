# -*- coding: utf-8 -*-
"""抓取 B 站"年度TOP10 / 必玩榜单"类视频的完整简介与评论。
这类视频是玩家共识的集中表达，比单张图的评价更能反映行业标准。
"""
import json
import os
import urllib.request

HEAD = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
}

# 榜单类视频：年度 TOP10、必玩神作、地图类型盘点
BVIDS = [
    ("BV187XKYgEMe", "2024年度三方新图TOP10"),
    ("BV1MAtteXEaT", "2023年度三方新图TOP10"),
    ("BV1mT4y1m7jB", "生存三方地图Top10"),
    ("BV137411v7Bj", "入坑必玩三方图盘点"),
    ("BV1eq4y1A7cy", "8张官图改三方一览"),
]


def get_json(url):
    """带 UA 请求接口。"""
    req = urllib.request.Request(url, headers=HEAD)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


out = []
for bv, label in BVIDS:
    v = get_json("https://api.bilibili.com/x/web-interface/view?bvid=%s" % bv)
    if v.get("code") != 0:
        print("跳过 %s（%s）：code=%s" % (bv, label, v.get("code")))
        continue
    d = v["data"]
    print("=" * 74)
    print("【%s】%s" % (label, d["title"]))
    print("时长 %d 秒 / 播放 %d / UP: %s" % (d["duration"], d["stat"]["view"], d["owner"]["name"]))
    print("-" * 74)
    print(d["desc"][:2600])
    print()

    # 热门评论
    replies = []
    try:
        c = get_json("https://api.bilibili.com/x/v2/reply?type=1&oid=%d&sort=2&ps=20" % d["aid"])
        if c.get("code") == 0 and c.get("data") and c["data"].get("replies"):
            for rp in c["data"]["replies"]:
                msg = (rp.get("content", {}).get("message") or "").strip()
                if len(msg) >= 6:
                    replies.append({"like": rp.get("like", 0), "msg": msg[:240]})
                if len(replies) >= 10:
                    break
    except Exception as e:
        print("评论失败：%s" % e)

    if replies:
        print("-- 热门评论 --")
        for i, rp in enumerate(replies, 1):
            print("  [%d](赞%d) %s" % (i, rp["like"], rp["msg"]))
        print()

    out.append({"bvid": bv, "label": label, "title": d["title"], "desc": d["desc"],
                "duration": d["duration"], "view": d["stat"]["view"], "replies": replies})

p = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\bili-rankings.json"
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("已写入 %s（%d 个）" % (p, len(out)))
