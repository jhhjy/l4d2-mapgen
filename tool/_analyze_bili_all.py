# -*- coding: utf-8 -*-
"""对 bili-all-detail.jsonl 做体检统计：确认抓到的字段是否够用，
   并统计年份、时长、简介长度、评论条数的分布。"""
import json
import collections
import os

WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
F = os.path.join(WS, "reports", "bili-all-detail.jsonl")

rows = []
with open(F, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            rows.append(json.loads(line))

print("总条数：%d" % len(rows))
print("失败条数：%d" % sum(1 for r in rows if r.get("failed")))

# 年份分布
yc = collections.Counter(r.get("pubY") for r in rows)
print("\n年份分布：%s" % sorted(yc.items()))

# 时长分布（秒 → 分钟）
buckets = collections.Counter()
for r in rows:
    m = (r.get("duration") or 0) / 60.0
    if m < 20:
        buckets["<20分"] += 1
    elif m < 40:
        buckets["20-40分"] += 1
    elif m < 60:
        buckets["40-60分"] += 1
    elif m < 90:
        buckets["60-90分"] += 1
    elif m < 120:
        buckets["90-120分"] += 1
    else:
        buckets[">2小时"] += 1
print("\n时长分布：%s" % dict(buckets))

# 简介长度 / 评论条数
desc_n = [len(r.get("desc") or "") for r in rows]
rep_n = [len(r.get("topReplies") or []) for r in rows]
print("\n简介字数：平均 %.0f，中位 %d，最长 %d" % (sum(desc_n)/len(desc_n), sorted(desc_n)[len(desc_n)//2], max(desc_n)))
print("评论条数：平均 %.1f，为 0 的有 %d 条" % (sum(rep_n)/len(rep_n), sum(1 for x in rep_n if x == 0)))
print("简介为空的有 %d 条" % sum(1 for x in desc_n if x == 0))

# 简介里出现"关/章/节"等结构词的比例
kw_struct = ["关", "章", "节", "救援", "最终"]
hit = sum(1 for r in rows if any(k in (r.get("desc") or "") for k in kw_struct))
print("\n简介提到关卡/章节结构的：%d / %d" % (hit, len(rows)))

# 播放量最高的 5 条
top = sorted(rows, key=lambda r: (r.get("stat") or {}).get("view") or 0, reverse=True)[:5]
print("\n播放量 TOP5：")
for r in top:
    print("  %8d  %s  %s" % ((r["stat"].get("view") or 0), r["pubY"], r["title"][:40]))
