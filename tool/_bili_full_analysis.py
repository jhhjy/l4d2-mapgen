# -*- coding: utf-8 -*-
"""对 110 条三方图实况做全量语义统计，产出可指导生成器的结论。
统计项：
  1) 时长分布与"每关平均时长"（用简介里的关卡数估算）
  2) 机关类型词频（简介 + 评论）
  3) 玩家负面评价词频（踩雷信号）
  4) 玩家正面评价词频（叫好信号）
  5) 年份演进（2021→2026 的关注点变化）
"""
import json
import os
import re
import collections

WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
F = os.path.join(WS, "reports", "bili-all-detail.jsonl")

rows = []
with open(F, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            rows.append(json.loads(line))

# 只分析近五年（2021 起），并剔除明显的教程/非实况
rows = [r for r in rows if r.get("pubY") and int(r["pubY"]) >= 2021]
TEACH = ("制作教程", "地图制作", "教你制作", "制作基础", "MOD推荐", "模组推荐")
rows = [r for r in rows if not any(k in r["title"] for k in TEACH)]
# 剔除合集/多图/全战役通刷，否则时长统计被合集拉爆（有一个 10780 分钟的合集）
COLL = ("合集", "大合集", "第季", "全战役", "全官图", "剧情合集", "精品三方图", "百分百成就")
rows = [r for r in rows if not any(k in r["title"] for k in COLL)]
print("分析样本：%d 条（2021 起，已剔除教程类）\n" % len(rows))

# ---------- 1) 时长分布 ----------
dur_min = [(r.get("duration") or 0) / 60.0 for r in rows]
print("== 时长 ==")
print("  中位数 %.0f 分钟，平均 %.0f 分钟" % (sorted(dur_min)[len(dur_min)//2], sum(dur_min)/len(dur_min)))
for lo, hi, name in [(0,20,"<20分"),(20,40,"20-40分"),(40,60,"40-60分"),(60,90,"60-90分"),(90,120,"90-120分"),(120,9999,">2小时")]:
    c = sum(1 for m in dur_min if lo <= m < hi)
    print("  %-9s %2d 条  %5.1f%%" % (name, c, c*100.0/len(rows)))

# 简体时长与关卡数的关系（简介里"共N关/章""N个章节"）
print("\n== 简介里的关卡数 ==")
pat_ch = re.compile(r"(?:共|计)?\s*(\d{1,2})\s*(?:个)?\s*(?:关|章|章节|关卡)")
cnt = collections.Counter()
pairs = []
for r in rows:
    d = r.get("desc") or ""
    m = pat_ch.search(d)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 20:
            cnt[n] += 1
            pairs.append((n, (r.get("duration") or 0)/60.0, r["title"][:30]))
print("  提到关卡数的 %d 条，分布：%s" % (len(pairs), dict(sorted(cnt.items()))))
if pairs:
    print("  每关平均时长（按提到关卡数的样本）：%.1f 分钟" % (sum(m for _, m, _ in pairs)/sum(n for n, _, _ in pairs)))

# ---------- 2) 机关类型词频 ----------
print("\n== 机关/玩法要素词频（简介 + 评论）==")
MECH = {
    "机关/按钮": ["机关", "按钮", "按下", "开关"],
    "警报": ["警报", "alarm", "警铃"],
    "闸门/铁门": ["闸门", "铁门", "大门", "门开", "开门"],
    "发电/灌油": ["发电", "灌油", "油桶", "汽油"],
    "升降/电梯": ["电梯", "升降"],
    "吊桥/桥": ["吊桥", "放桥", "断桥", "过桥"],
    "路障": ["路障", "障碍"],
    "钥匙/找物": ["钥匙", "找钥匙", "收集", "必需物品"],
    "防守/守点": ["防守", "守点", "守住", "守尸潮"],
    "Tank": ["Tank", "坦克", "tank"],
    "Witch": ["Witch", "女巫", "witch"],
    "尸潮": ["尸潮", "潮水", "一波"],
    "开阔/风景": ["风景", "开阔", "外景", "城市", "街道"],
    "封闭/管道": ["管道", "狭窄", "地下", "隧道", "室内"],
}
def scan(texts):
    out = {}
    for name, kws in MECH.items():
        n = sum(1 for t in texts if any(k.lower() in t.lower() for k in kws))
        if n:
            out[name] = n
    return out
descs = [r.get("desc") or "" for r in rows]
reps = [" ".join(x["msg"] for x in (r.get("topReplies") or [])) for r in rows]
ds = scan(descs)
rs = scan(reps)
print("  %-14s %8s %8s" % ("要素", "简介命中", "评论命中"))
for name in sorted(MECH, key=lambda k: -(ds.get(k,0)+rs.get(k,0))):
    if ds.get(name) or rs.get(name):
        print("  %-14s %6d   %6d" % (name, ds.get(name,0), rs.get(name,0)))

# ---------- 3) 负面评价词 ----------
print("\n== 负面信号词频（评论为主）==")
NEG = ["坐牢", "折磨", "恶心", "坑", "没提示", "找不到", "迷路", "太黑", "太暗", "卡", "掉帧", "优化差",
       "无聊", "重复", "单调", "太长", "太短", "bug", "闪退", "报错", "难看", "粗糙", "缝合", "堆怪",
       "无限尸潮", "无解", "智障", "劝退", "晕", "晃"]
neg = {k: sum(1 for t in reps if k.lower() in t.lower()) for k in NEG}
for k, v in sorted(neg.items(), key=lambda x: -x[1]):
    if v:
        print("  %-10s %3d" % (k, v))

# ---------- 4) 正面评价词 ----------
print("\n== 正面信号词频（评论为主）==")
POS = ["神图", "神作", "顶级", "艺术品", "细节", "氛围", "美术", "风景", "好玩", "爽", "带感",
       "创意", "巧思", "设计", "记忆点", "经典", "推荐", "必玩", "完美", "震撼", "还原"]
pos = {k: sum(1 for t in reps if k.lower() in t.lower()) for k in POS}
for k, v in sorted(pos.items(), key=lambda x: -x[1]):
    if v:
        print("  %-10s %3d" % (k, v))

# ---------- 5) 年份演进 ----------
print("\n== 年份演进（标题关键词）==")
for y in ["2021", "2022", "2023", "2024", "2025", "2026"]:
    sub = [r for r in rows if r.get("pubY") == y]
    if not sub:
        continue
    n = len(sub)
    med = sorted([(r.get("duration") or 0)/60.0 for r in sub])
    print("  %s：%2d 条，时长中位 %.0f 分钟" % (y, n, med[len(med)//2]))
    # 该年出现最多的标题描述词
    words = collections.Counter()
    for r in sub:
        for w in ["神图", "高难", "难图", "坐牢", "折磨", "风景", "城市", "国产", "创意", "神作", "艺术品", "优化"]:
            if w in r["title"]:
                words[w] += 1
    if words:
        print("     标题高频：%s" % dict(words.most_common(6)))

# ---------- 6) 结论抽取：有效的"长图"样本 ----------
print("\n== 超过 60 分钟的样本（我们体量的天花板参考）==")
longs = [r for r in rows if (r.get("duration") or 0) >= 3600]
longs.sort(key=lambda r: -(r.get("duration") or 0))
for r in longs[:12]:
    print("  %3.0f分 | %s | %s" % ((r["duration"] or 0)/60.0, r["pubY"], r["title"][:44]))
print("  共 %d 条超过 60 分钟，占 %.1f%%" % (len(longs), len(longs)*100.0/len(rows)))
