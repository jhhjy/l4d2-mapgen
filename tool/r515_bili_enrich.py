# -*- coding: utf-8 -*-
"""
r515_bili_enrich.py —— R515 线2（B站单通研究）：元数据复核 + 未判定图名二次归类

职责（只做清单与元数据，不下载、不抽帧、不启游戏、不编译）：
  1) 读上一轮池 reports\\r494_assets\\bili_map_pool.json（795 行，BV 均来自 search.bilibili.com DOM 采集；
     search API 已被风控 412，本轮不新增外部 BV，只复核与归类）。
  2) 逐条调 view 接口 https://api.bilibili.com/x/web-interface/view?bvid=<BV> 复核
     干净标题 / UP 主 / 时长 / 播放量 / 发布时间；结果写缓存 reports\\r515_meta_cache.json，断点续跑。
  3) 对池里标「未判定」的条目，用标题与简介里照抄出现的专名做二次归类；
     只「照抄」不臆造，判不出仍留「未判定」。
  4) 落 reports\\r515_meta_enriched.json 供后续选清单使用。

纪律：
  - 不编造 BV、不编造标题；view 接口 code≠0 或网络失败时保留池原值并标 verified=false。
  - 限速默认 0.5s/条，遇 412/限流退避；不绕登录、不猜密码。
"""
import argparse
import json
import os
import re
import time
import urllib.request
import urllib.error

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
POOL = os.path.join(WORK, "reports", "r494_assets", "bili_map_pool.json")
CACHE = os.path.join(WORK, "reports", "r515_meta_cache.json")
OUT = os.path.join(WORK, "reports", "r515_meta_enriched.json")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

# 官方战役别名 → 标准名（仅用于把标题里的俗称归并到标准官方战役，不新增图）
OFFICIAL_ALIAS = {
    "毫不留情": "毫不留情 No Mercy", "nomercy": "毫不留情 No Mercy",
    "死亡中心": "死亡中心 Dead Center", "deadcenter": "死亡中心 Dead Center",
    "黑色狂欢节": "黑色狂欢节 Dark Carnival", "darkcarnival": "黑色狂欢节 Dark Carnival",
    "狂欢节": "黑色狂欢节 Dark Carnival",
    "沼泽激战": "沼泽激战 Swamp Fever", "swampfever": "沼泽激战 Swamp Fever",
    "暴风骤雨": "暴风骤雨 Hard Rain", "hardrain": "暴风骤雨 Hard Rain",
    "暴雨": "暴风骤雨 Hard Rain 暴雨版",
    "教区": "教区 The Parish", "parish": "教区 The Parish",
    "牺牲": "牺牲 The Sacrifice", "sacrifice": "牺牲 The Sacrifice",
    "消逝": "消逝 The Passing", "thepassing": "消逝 The Passing", "passing": "消逝 The Passing",
    "刺骨寒溪": "刺骨寒溪 Cold Stream", "coldstream": "刺骨寒溪 Cold Stream",
    "短暂时刻": "短暂时刻 The Last Stand", "thelaststand": "背水一战 The Last Stand",
    "背水一战": "背水一战 The Last Stand", "laststand": "背水一战 The Last Stand",
    "血腥收获": "血腥收获 Blood Harvest", "bloodharvest": "血腥收获 Blood Harvest",
    "死亡丧钟": "死亡丧钟 Death Toll", "deathtoll": "死亡丧钟 Death Toll",
    "死亡航空": "死亡空港 Dead Air", "deadair": "死亡空港 Dead Air",
    "坠机": "坠机 Crash Course", "crashcourse": "坠机 Crash Course",
}


def load_cache():
    """读元数据缓存；损坏则空缓存重跑。"""
    if os.path.exists(CACHE):
        try:
            with open(CACHE, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            return {}
    return {}


def save_cache(cache):
    """原子写缓存：先写临时文件再替换，避免中断留半截。"""
    tmp = CACHE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fp:
        json.dump(cache, fp, ensure_ascii=False, indent=1)
    os.replace(tmp, CACHE)


def view_meta(bv, retry=2):
    """调 view 接口取干净元数据；返回 dict，失败带 error 字段。"""
    url = "https://api.bilibili.com/x/web-interface/view?bvid=" + bv
    for attempt in range(retry + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Referer": "https://www.bilibili.com"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                d = json.loads(resp.read().decode("utf-8", "ignore"))
            if d.get("code") == 0:
                v = d["data"]
                return {
                    "code": 0,
                    "title": v.get("title") or "",
                    "up": (v.get("owner") or {}).get("name") or "",
                    "duration": v.get("duration") or 0,
                    "view": (v.get("stat") or {}).get("view", 0),
                    "pubdate": v.get("pubdate") or 0,
                    "desc": (v.get("desc") or "")[:300],
                }
            return {"code": d.get("code"), "error": d.get("message") or "code!=0"}
        except urllib.error.HTTPError as e:
            if e.code in (412, 403):
                time.sleep(3 + attempt * 3)  # 限流/风控：退避后重试
            else:
                time.sleep(1 + attempt)
        except Exception as e:
            time.sleep(1 + attempt)
            if attempt == retry:
                return {"code": -1, "error": repr(e)[:120]}
    return {"code": -1, "error": "retry-exhausted"}


def norm_key(name):
    """图名归一化键：有中文只留中文，纯英文小写去符号，供去重。"""
    if not name:
        return ""
    cjk = re.findall(r"[\u4e00-\u9fff]+", name)
    if cjk:
        return "".join(cjk)
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def classify_unknown(title, desc, pool_map):
    """对池里「未判定」的条目做二次归类：只照抄标题/简介里出现的专名，不臆造。

    顺序：① 官方别名命中；② 书名号《》/引号「」内中文专名；③ 英文战役代号（含数字，
    如 confusion2 / HellBitch2 / Inferno City）；④ 常见中文三方前缀 + 序号（军事工厂N、74区…）。
    都不命中返回「未判定」。
    """
    text = (title or "") + " " + (desc or "")
    low = text.lower()
    # ① 官方别名
    for alias, std in OFFICIAL_ALIAS.items():
        if alias.lower() in low:
            return std, "官方别名命中"
    # ② 书名号 / 引号内中文专名
    m = re.search(r"[《「【]([^》」】]{2,20})[》」】]", text)
    if m:
        cand = m.group(1).strip()
        if re.search(r"[\u4e00-\u9fff]", cand):
            return cand, "书名号照抄"
    # ③ 英文战役代号（连续英文词，可带尾部数字，至少 3 字母）
    m = re.search(r"\b([A-Za-z]{3,}[A-Za-z0-9]*)\b", text)
    if m and re.search(r"[A-Za-z]", m.group(1)):
        cand = m.group(1)
        # 排除泛用词
        if cand.lower() not in ("l4d2", "l4d", "left", "dead", "left4dead", "solo",
                                "expert", "realism", "speedrun", "mod", "pc", "www"):
            return cand, "英文代号照抄"
    # ④ 中文三方 + 序号模式（照抄到关键词为止）
    m = re.search(r"(军事工厂\s*\d+|广州增城\s*\d*|74区|赤潮|档案零|末日天堂|一线生机|"
                  r"仁慈医院|韵律|幸存者行军|地狱城市|血路[：:][^\s，,。]+)", text)
    if m:
        return m.group(1), "中文三方照抄"
    return "未判定", "无命中"


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 条（试跑用，0=全量）")
    ap.add_argument("--sleep", type=float, default=0.5, help="每条请求间隔秒数")
    args = ap.parse_args(argv)

    with open(POOL, "r", encoding="utf-8") as fp:
        rows = json.load(fp)
    rows = rows if isinstance(rows, list) else rows.get("rows", [])

    cache = load_cache()
    enriched = []
    n = 0
    for r in rows:
        bv = (r.get("bv") or "").strip()
        if not bv.startswith("BV"):
            continue
        n += 1
        if args.limit and n > args.limit:
            break
        # 命中缓存则不再请求
        meta = cache.get(bv)
        if meta is None or meta.get("code") != 0:
            meta = view_meta(bv)
            cache[bv] = meta
            save_cache(cache)
            time.sleep(args.sleep)
        # 本脚本只取元数据；图名归类由独立脚本 r515_classify.py 在干净文本上迭代，
        # 避免规则反复改动时重复请求 view 接口。这里 std_map 先沿用池标注占位。
        pool_map = (r.get("map") or "").strip()
        verified = meta.get("code") == 0
        enriched.append({
            "bv": bv,
            "url": "https://www.bilibili.com/video/" + bv,
            "pool_map": pool_map,
            "std_map": pool_map,
            "map_key": norm_key(pool_map),
            "title": meta.get("title") or r.get("title") or "",
            "desc": meta.get("desc", ""),
            "up": meta.get("up") or r.get("up") or "",
            "duration": meta.get("duration") or r.get("duration") or 0,
            "view": meta.get("view", 0),
            "pubdate": meta.get("pubdate", 0),
            "camp": r.get("camp") or "",
            "solo": r.get("solo") or "",
            "verified": verified,
            "error": meta.get("error", ""),
        })

    with open(OUT, "w", encoding="utf-8") as fp:
        json.dump(enriched, fp, ensure_ascii=False, indent=1)

    # 简要统计
    ok = [e for e in enriched if e["verified"]]
    maps = {e["map_key"] for e in enriched if e["map_key"] and e["map_key"] != "未判定"}
    print("处理 %d 条；复核成功 %d；独立已命名图 %d；输出 %s" % (
        len(enriched), len(ok), len(maps), OUT))
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
