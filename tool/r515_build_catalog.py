# -*- coding: utf-8 -*-
"""
r515_build_catalog.py —— R515 线2：从复核后的元数据选 ≥200 条清单，≥180 张不同地图。

选片口径（可复算、不编造）：
  - verified=True（view 接口 code=0 复核通过）；
  - duration >= 300s（完整战役单通，排除几分钟片段/MOD展示/盘点）；
  - 剔除噪音：战地1、手机版、MOD 展示、解说盘点、AI 测试、皮肤替换等非地图通关；
  - std_map 非「未判定」；
  - 第一遍每个 map_key 只取 1 条（优先 solo=是、播放量高、时长在战役区间），
    先铺满独立地图；第二遍再补同图第 2 条把总数补到 200。

输出：
  - reports\\r515_solo_catalog.csv（交付清单：BV/链接/UP/地图名/阵营/时长/播放量/单通/复核）
  - reports\\r515_catalog_selected.json（供抽帧选片复用，含完整字段）
"""
import csv
import json
import os
import re
from collections import defaultdict
from datetime import datetime

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
ENRICHED = os.path.join(WORK, "reports", "r515_meta_enriched.json")
CSV_OUT = os.path.join(WORK, "reports", "r515_solo_catalog.csv")
JSON_OUT = os.path.join(WORK, "reports", "r515_catalog_selected.json")

# 噪音：非 L4D2 地图通关的视频（解说/盘点/MOD/平台移植/AI 测试/搬运纪录/团队速通等）
NOISE = re.compile(
    r"战地|手机版|MOD展示|mod展示|环境mod|环境MOD|盘点|推荐|解说|凭什么|长盛不衰|"
    r"超级AI|AI模组|砍刀|替换成|皮肤|试玩|二十年|十年前|排名|TOP|榜单|知识|科普|"
    r"发展史|背景故事|三分钟|一分钟|手机|移植版|上线了|双语机翻|搬运|世界纪录|"
    r"世界记录|团队速通|最快团队|vogeltech|机翻中字")

TARGET_N = 200          # 清单目标条数
TARGET_MAPS = 180       # 独立地图目标
MIN_DUR = 360           # 最短完整战役秒数（6 分钟，剔除短风景速通/MOD 短片）
MAX_DUR = 14400         # 超过 4 小时的合集/多 P 暂不选


def mmss(sec):
    """秒数转 mm:ss（超 1 小时转 h:mm:ss）。"""
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return ("%d:%02d:%02d" % (h, m, s)) if h else ("%d:%02d" % (m, s))


def good(e):
    """合格判据，返回 (是否合格, 原因)。"""
    if not e.get("verified"):
        return False, "未复核"
    dur = e.get("duration") or 0
    if dur < MIN_DUR:
        return False, "时长过短"
    if dur > MAX_DUR:
        return False, "超长合集"
    if NOISE.search(e.get("title") or ""):
        return False, "噪音非通关"
    if e.get("std_map") == "未判定":
        return False, "未判定图名"
    return True, ""


def rank_key(e):
    """同图内排序键：单通优先 → 播放量高 → 时长落在 600–3600 区间优先。"""
    solo = 0 if e.get("solo") == "是" else 1
    dur = e.get("duration") or 0
    band = 0 if 600 <= dur <= 3600 else 1
    return (solo, band, -(e.get("view") or 0))


def main():
    data = json.load(open(ENRICHED, encoding="utf-8"))
    pool = [e for e in data if good(e)[0]]

    # 按 map_key 分组，组内按 rank_key 排序
    groups = defaultdict(list)
    for e in pool:
        groups[e["map_key"]].append(e)
    for k in groups:
        groups[k].sort(key=rank_key)

    selected, seen_maps = [], set()
    # 第一遍：每个独立图取第 1 条，凑满 TARGET_MAPS 个不同图
    for k, lst in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        if len(seen_maps) >= TARGET_MAPS:
            break
        if k not in seen_maps:
            selected.append(lst[0])
            seen_maps.add(k)

    # 第二遍：从所有剩余条里按 rank_key（单通优先→时长区间→播放量）补到 TARGET_N
    used_bv = {e["bv"] for e in selected}
    rest = [e for e in pool if e["bv"] not in used_bv]
    rest.sort(key=rank_key)
    for e in rest:
        if len(selected) >= TARGET_N:
            break
        selected.append(e)
        used_bv.add(e["bv"])

    # 落 JSON 与 CSV
    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    with open(JSON_OUT, "w", encoding="utf-8") as fp:
        json.dump(selected, fp, ensure_ascii=False, indent=1)

    with open(CSV_OUT, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["序号", "BV号", "链接", "UP主", "地图名", "阵营",
                    "时长(秒)", "时长", "播放量", "发布日期", "是否单通", "归类方式", "复核"])
        for i, e in enumerate(selected, 1):
            pd = e.get("pubdate") or 0
            date = datetime.fromtimestamp(pd).strftime("%Y-%m-%d") if pd else ""
            w.writerow([i, e["bv"], e["url"], e.get("up", ""), e.get("std_map", ""),
                        e.get("camp", ""), e.get("duration", 0), mmss(e.get("duration", 0)),
                        e.get("view", 0), date, e.get("solo", ""),
                        e.get("classify", ""), "OK" if e.get("verified") else "—"])

    maps = {e["map_key"] for e in selected}
    solo_n = sum(1 for e in selected if e.get("solo") == "是")
    print("选中 N=%d；独立地图 M=%d；其中标单通=%d；CSV=%s" % (
        len(selected), len(maps), solo_n, CSV_OUT))


if __name__ == "__main__":
    main()
