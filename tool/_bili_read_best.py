# -*- coding: utf-8 -*-
"""挑出简介最长（信息量最大）的样本，原文输出，用于人工提炼设计智慧。
不看标题，只看 UP 主自己怎么描述关卡结构、机关、难度曲线。
"""
import json
import os

WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
F = os.path.join(WS, "reports", "bili-all-detail.jsonl")

rows = []
with open(F, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            rows.append(json.loads(line))

# 只要近五年、非教程、非合集
rows = [r for r in rows if r.get("pubY") and int(r["pubY"]) >= 2021]
EX = ("制作教程", "地图制作", "教你制作", "MOD推荐", "合集", "全战役")
rows = [r for r in rows if not any(k in r["title"] for k in EX)]

# 按简介长度排序，取前 10
rows.sort(key=lambda r: -len(r.get("desc") or ""))
for r in rows[:10]:
    print("=" * 74)
    print("【%s】%s（%s，%d秒）" % (r["bvid"], r["title"][:46], r["pubY"], r["duration"]))
    print("作者：%s ｜ 播放 %s ｜ 评论 %s"
          % (r["author"], r["stat"].get("view"), r["stat"].get("reply")))
    print("-" * 74)
    print((r.get("desc") or "")[:1500])
    reps = r.get("topReplies") or []
    if reps:
        print("-- 热评 --")
        for x in reps[:4]:
            print("  [赞%d] %s" % (x["like"], x["msg"][:150]))
    print()
