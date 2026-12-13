# -*- coding: utf-8 -*-
"""
r515_classify.py —— R515 线2：基于 view 接口干净标题/简介，对池里「未判定」条目二次归类。

原则（用户硬要求：不编造）：
  - 只「照抄」标题/简介里已经出现的专名，不根据猜测发明地图名；
  - 池里已标图名的沿用，不覆盖；
  - 实在提取不出专名的保留「未判定」，不硬凑。

输入：reports\\r494_assets\\bili_map_pool.json + reports\\r515_meta_cache.json（view 元数据缓存）
输出：reports\\r515_meta_enriched.json（含 std_map / map_key / title / up / duration / view / verified）
"""
import json
import os
import re

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
POOL = os.path.join(WORK, "reports", "r494_assets", "bili_map_pool.json")
CACHE = os.path.join(WORK, "reports", "r515_meta_cache.json")
OUT = os.path.join(WORK, "reports", "r515_meta_enriched.json")

# 官方战役别名 → 标准名（仅归并俗称，不新增图）
OFFICIAL = {
    "毫不留情": "毫不留情 No Mercy", "nomercy": "毫不留情 No Mercy",
    "死亡中心": "死亡中心 Dead Center", "deadcenter": "死亡中心 Dead Center",
    "黑色狂欢节": "黑色狂欢节 Dark Carnival", "darkcarnival": "黑色狂欢节 Dark Carnival",
    "狂欢节": "黑色狂欢节 Dark Carnival",
    "沼泽激战": "沼泽激战 Swamp Fever", "swampfever": "沼泽激战 Swamp Fever",
    "暴风骤雨": "暴风骤雨 Hard Rain", "hardrain": "暴风骤雨 Hard Rain",
    "教区": "教区 The Parish", "parish": "教区 The Parish",
    "牺牲": "牺牲 The Sacrifice", "sacrifice": "牺牲 The Sacrifice",
    "消逝": "消逝 The Passing", "thepassing": "消逝 The Passing",
    "刺骨寒溪": "刺骨寒溪 Cold Stream", "coldstream": "刺骨寒溪 Cold Stream",
    "短暂时刻": "短暂时刻 The Last Stand", "背水一战": "背水一战 The Last Stand",
    "thelaststand": "背水一战 The Last Stand",
    "血腥收获": "血腥收获 Blood Harvest", "bloodharvest": "血腥收获 Blood Harvest",
    "死亡丧钟": "死亡丧钟 Death Toll", "deathtoll": "死亡丧钟 Death Toll",
    "死亡空港": "死亡空港 Dead Air", "deadair": "死亡空港 Dead Air",
    "坠机": "坠机 Crash Course",
}

# 标题里要剔除的游戏/难度/玩法泛词（不是图名）
STOP = ["求生之路", "求生", "l4d2", "l4d", "left4dead", "left 4 dead", "单人", "单通",
        "单人通关", "无伤", "写实", "专家", "普通", "高级", "难度", "速通", "通关",
        "战役", "模式", "mod", "模组", "实况", "解说", "solo", "expert", "realism",
        "speedrun", "无伤单通", "写专", "写专单通", "残酷", "联机", "多人", "合作"]

# 已知中文三方专名模式（照抄，不扩展）
CN_PAT = re.compile(
    r"(军事工厂\s*\d*|广州增城\s*v?\d*\.?\d*|74区|赤潮|档案零|末日天堂|一线生机|"
    r"仁慈医院|地狱城市|血路[：:][^\s，,。、|]+|韵律|幸存者行军|忧郁\s*2|颤栗森林|"
    r"流影沧波|该死的城市|脱轨|雾岛|镜之边缘|零度警告|海啸城市[^\s，,。、|]*|"
    r"防线|圣格勒大学|私人休闲三方[^\s，,。、|]*)")


def norm_key(name):
    """归一化去重键：有中文只留中文，纯英文小写去符号。"""
    if not name:
        return ""
    cjk = re.findall(r"[\u4e00-\u9fff]+", name)
    if cjk:
        return "".join(cjk)
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def pick_bracket(text):
    """从《》「」（）【】里挑第一个不含游戏/难度泛词的中文专名。"""
    for m in re.finditer(r"[《「【（]([^》」】）]{2,24})[》」】）]", text):
        cand = m.group(1).strip()
        if any(s in cand.lower() for s in [x.lower() for x in STOP]):
            continue
        if re.search(r"[\u4e00-\u9fff]", cand):
            return cand
    return ""


def pick_cn_after_kw(text):
    """从「三方图/新图/风景图/神图/地图」后面紧邻的中文短语照抄。"""
    m = re.search(r"(?:三方图|新图|风景图|神图|国产图|自制图|地图)\s*[:：]?\s*([\u4e00-\u9fffA-Za-z0-9·]+)", text)
    if m:
        cand = m.group(1)
        if not any(s in cand.lower() for s in [x.lower() for x in STOP]):
            return cand
    return ""


def pick_en_code(text):
    """取英文战役代号：含数字或长度≥4 的英文词，排除泛词。"""
    for m in re.finditer(r"\b([A-Za-z][A-Za-z'& ]{2,30})\b", text):
        cand = m.group(1).strip()
        low = cand.lower()
        if low in ("l4d2", "l4d", "left", "dead", "the", "life", "devil", "hell",
                   "realism", "expert", "solo", "mod", "map", "new", "version",
                   "co-op", "coop", "game", "pc", "re4", "ai"):
            continue
        # 含数字代号（confusion2 / HellBitch2）或多词专名（Unholy Ground / 25 To Life）
        if re.search(r"\d", cand) or " " in cand or len(cand) >= 5:
            return cand
    return ""


def classify(title, desc, pool_map):
    """返回 (std_map, how)。池名非未判定沿用。"""
    if pool_map and pool_map != "未判定":
        return pool_map, "沿用池标注"
    text = (title or "") + " " + (desc or "")
    low = text.lower()
    for alias, std in OFFICIAL.items():
        if alias.lower() in low:
            return std, "官方别名"
    m = CN_PAT.search(text)
    if m:
        return m.group(1).strip(), "中文专名照抄"
    b = pick_bracket(title)
    if b:
        return b, "书名号照抄"
    c = pick_cn_after_kw(text)
    if c:
        return c, "关键词后照抄"
    e = pick_en_code(title)
    if e:
        return e, "英文代号照抄"
    return "未判定", "无命中"


def main():
    with open(POOL, "r", encoding="utf-8") as fp:
        rows = json.load(fp)
    rows = rows if isinstance(rows, list) else rows.get("rows", [])
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}

    out = []
    for r in rows:
        bv = (r.get("bv") or "").strip()
        if not bv.startswith("BV"):
            continue
        meta = cache.get(bv, {})
        title = meta.get("title") or r.get("title") or ""
        desc = meta.get("desc") or ""
        std, how = classify(title, desc, r.get("map") or "")
        out.append({
            "bv": bv,
            "url": "https://www.bilibili.com/video/" + bv,
            "pool_map": r.get("map") or "",
            "std_map": std,
            "map_key": norm_key(std),
            "title": title,
            "desc": desc,
            "up": meta.get("up") or r.get("up") or "",
            "duration": meta.get("duration") or r.get("duration") or 0,
            "view": meta.get("view", 0),
            "pubdate": meta.get("pubdate", 0),
            "camp": r.get("camp") or "",
            "solo": r.get("solo") or "",
            "verified": meta.get("code") == 0,
            "classify": how,
            "error": meta.get("error", ""),
        })

    with open(OUT, "w", encoding="utf-8") as fp:
        json.dump(out, fp, ensure_ascii=False, indent=1)

    ok = [e for e in out if e["verified"]]
    maps = {e["map_key"] for e in out if e["map_key"] and e["map_key"] != "未判定"}
    und = sum(1 for e in out if e["std_map"] == "未判定")
    print("条目 %d；复核成功 %d；独立已命名图 %d；未判定 %d" % (len(out), len(ok), len(maps), und))


if __name__ == "__main__":
    main()
