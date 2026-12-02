# -*- coding: utf-8 -*-
"""抓取 B 站三方图实况视频的简介与热门评论，用于提炼玩家视角的地图评价维度。
用法：改 BVIDS 列表后直接运行。输出到 reports/bili-thirdmap-voices.json。
"""
import json
import os
import urllib.request

# 需要抓取的视频 BV 号（都是 L4D2 三方图实况，非制作教程）
BVIDS = [
    "BV1m68d67ERi",  # 户外坟墓 The Grave Outdoors（七关+救援，逐关说明最详细）
    "BV1oYj16NEUF",  # 白迷雾 whitemist（国产图，章节结构描述）
    "BV1LgDSB4EMS",  # 失落城镇 Lost Town（负面评价样本，说明哪些设计会被骂）
]

HEAD = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
}


def get_json(url):
    """带 UA 和 Referer 请求 B 站接口，返回解析后的 JSON。"""
    req = urllib.request.Request(url, headers=HEAD)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


out = []
for bv in BVIDS:
    # 1) 视频基础信息：拿到 aid、标题、简介、播放量、时长
    v = get_json("https://api.bilibili.com/x/web-interface/view?bvid=%s" % bv)
    if v.get("code") != 0:
        print("跳过 %s：接口返回 code=%s" % (bv, v.get("code")))
        continue
    d = v["data"]
    item = {
        "bvid": bv,
        "aid": d["aid"],
        "title": d["title"],
        "desc": d["desc"],
        "durationSec": d["duration"],
        "owner": d["owner"]["name"],
        "stat": d["stat"],
        "topReplies": [],
    }

    # 2) 热门评论（sort=2 按热度），只留前 12 条，去掉纯表情和过短的
    try:
        c = get_json("https://api.bilibili.com/x/v2/reply?type=1&oid=%d&sort=2&ps=20" % d["aid"])
        if c.get("code") == 0 and c.get("data") and c["data"].get("replies"):
            for rp in c["data"]["replies"]:
                msg = (rp.get("content", {}).get("message") or "").strip()
                if len(msg) >= 8:
                    item["topReplies"].append({
                        "like": rp.get("like", 0),
                        "msg": msg[:260],
                    })
                if len(item["topReplies"]) >= 12:
                    break
    except Exception as e:
        print("%s 评论抓取失败：%s" % (bv, e))

    out.append(item)
    print("=" * 70)
    print("【%s】%s" % (bv, item["title"]))
    print("时长 %d 秒 / 播放 %d / 弹幕 %d" % (item["durationSec"], item["stat"]["view"], item["stat"]["danmaku"]))
    print("-- 简介 --")
    print(item["desc"][:1200])
    print("-- 热门评论 %d 条 --" % len(item["topReplies"]))
    for i, rp in enumerate(item["topReplies"], 1):
        print("  [%d](赞%d) %s" % (i, rp["like"], rp["msg"]))

# 3) 落盘，供后续分析引用
p = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\bili-thirdmap-voices.json"
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("\n已写入 %s（%d 个视频）" % (p, len(out)))
