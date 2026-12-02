# -*- coding: utf-8 -*-
"""
在 190 张三方图 BSP 数据上做第三层解析：
A. 实体类型普及率（多少张图用、总数量、单图中位）
B. 高频模型清单（按被多少张图使用排序）
C. 按面数分档看实体/道具/光源特征
D. 玩法元素普及率
E. 我方缺口：三方图高普及率、我方完全没有的实体类
"""

import json
import os
import collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    p = os.path.join(ROOT, "reports", name)
    if not os.path.exists(p):
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def lump_count(rec, name):
    for l in rec.get("lumps", []):
        if l.get("name") == name:
            return l.get("count")
    return None


def quantile(vals, q):
    """线性插值分位数。"""
    if not vals:
        return 0
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] * (1 - (pos - lo)) + s[hi] * (pos - lo)


def main():
    third = load("thirdparty-bsp-probe.json") + load("downloads-bsp-probe.json")
    ours = load("our-bsp-probe.json")
    n_th = len(third)
    n_our = len(ours)
    print("三方图 %d 张，我方 %d 张" % (n_th, n_our))

    # ---------- A. 实体类型普及率 ----------
    # 统计每个 classname：出现在多少张图、总数量
    appear = collections.Counter()
    total = collections.Counter()
    for r in third:
        cc = r.get("classnameCounts", {}) or {}
        for k, v in cc.items():
            appear[k] += 1
            total[k] += (v or 0)

    out = []
    out.append("# 190 张三方图深度解析（第三层）\n")
    out.append("数据来源：reports\\thirdparty-bsp-probe.json（19 张）+ reports\\downloads-bsp-probe.json（171 张）。")
    out.append("我方对照：reports\\our-bsp-probe.json（7 张）。\n")

    out.append("## A. 实体类型普及率（前 45）\n")
    out.append("| 实体类 | 使用图数 | 普及率 | 总数量 | 图均 |")
    out.append("|---|---|---|---|---|")
    rows = sorted(appear.items(), key=lambda x: (-x[1], -total[x[0]]))[:45]
    for k, a in rows:
        out.append("| `%s` | %d | %.0f%% | %d | %.1f |" % (
            k, a, 100.0 * a / n_th, total[k], total[k] / float(n_th)))

    # ---------- B. 高频模型 ----------
    # 统计每个模型路径被多少张图引用（topModels 只是每张图的前几名，这里作为下限）
    m_appear = collections.Counter()
    m_total = collections.Counter()
    for r in third:
        seen = set()
        for item in (r.get("topModels") or []):
            path, cnt = item[0], item[1]
            m_total[path] += cnt
            seen.add(path)
        for p in seen:
            m_appear[p] += 1

    out.append("\n## B. 高频模型清单（前 40，按使用图数排序）\n")
    out.append("> 注意：`topModels` 每张图只保留前几名，因此这里是**下限**，真实使用面更广。\n")
    out.append("| 模型路径 | 使用图数 | 总次数 |")
    out.append("|---|---|---|")
    for p, a in sorted(m_appear.items(), key=lambda x: (-x[1], -m_total[x[0]]))[:40]:
        out.append("| `%s` | %d | %d |" % (p, a, m_total[p]))

    # ---------- C. 按面数分档 ----------
    def faces_of(r):
        return lump_count(r, "FACES") or 0

    bands = [("小图 <4000 面", 1, 4000), ("中图 4000~9000 面", 4000, 9000), ("大图 >9000 面", 9000, 10 ** 9)]
    out.append("\n## C. 按规模分档（每档的实体/道具/光源中位）\n")
    out.append("| 档位 | 图数 | 面数中位 | 实体中位 | 道具中位 | 光源中位 | 唯一模型中位 |")
    out.append("|---|---|---|---|---|---|---|")
    band_info = []
    for label, lo, hi in bands:
        sub = [r for r in third if lo <= faces_of(r) < hi]
        gp = lambda r: sum((r.get("gameplay", {}) or {}).get(k, 0) or 0 for k in ("点光源", "聚光灯"))
        f = quantile([faces_of(r) for r in sub], 0.5)
        e = quantile([r.get("entityCount") or 0 for r in sub], 0.5)
        pr = quantile([r.get("propTotal") or 0 for r in sub], 0.5)
        l = quantile([gp(r) for r in sub], 0.5)
        m = quantile([r.get("uniqueModels") or 0 for r in sub], 0.5)
        band_info.append((label, len(sub), f, e, pr, l, m))
        out.append("| %s | %d | %.0f | %.0f | **%.0f** | %.0f | %.0f |" % (label, len(sub), f, e, pr, l, m))

    # ---------- D. 玩法元素普及率 ----------
    gp_keys = ["玩家起点", "武器补给", "医疗包", "止痛药", "手枪补给", "弹药", "榴弹",
               "AI 导演", "按钮", "旋转门", "可破物", "一次性触发", "多次触发",
               "伤害区", "逻辑中继", "动态道具", "物理道具"]
    out.append("\n## D. 玩法元素普及率（有多少张图带了这一项）\n")
    out.append("| 元素 | 带此项图数 | 普及率 | 图均数量 |")
    out.append("|---|---|---|---|")
    for k in gp_keys:
        a = sum(1 for r in third if (r.get("gameplay", {}) or {}).get(k))
        s = sum((r.get("gameplay", {}) or {}).get(k, 0) or 0 for r in third)
        out.append("| %s | %d | %.0f%% | %.1f |" % (k, a, 100.0 * a / n_th, s / float(n_th)))

    # ---------- E. 我方缺口 ----------
    out.append("\n## E. 我方缺口清单（三方图≥50% 普及率、我方 0 个的实体类）\n")
    missing = []
    for k, a in appear.items():
        rate = 100.0 * a / n_th
        if rate < 50:
            continue
        our_has = sum((r.get("classnameCounts", {}) or {}).get(k, 0) or 0 for r in ours)
        if our_has == 0:
            missing.append((k, rate, total[k] / float(n_th)))
    missing.sort(key=lambda x: -x[1])
    if missing:
        out.append("| 实体类 | 普及率 | 三方图图均 |")
        out.append("|---|---|---|")
        for k, rate, per in missing:
            out.append("| `%s` | %.0f%% | %.1f |" % (k, rate, per))
    else:
        out.append("无（我方已覆盖所有高普及率实体类）。")

    # ---------- F. 我方逐项缺口：关键实体对比 ----------
    out.append("\n## F. 我方 vs 三方图：关键实体单图中位对照\n")
    out.append("| 实体类 | 我方中位 | 三方图中位 | 差距 |")
    out.append("|---|---|---|---|")
    key_list = ["prop_physics", "prop_static", "prop_dynamic", "func_breakable",
                "func_button", "func_door", "func_door_rotating", "trigger_once",
                "trigger_multiple", "light", "light_spot", "env_sprite",
                "weapon_item_spawn", "weapon_first_aid_kit_spawn", "weapon_ammo_spawn",
                "info_zombie_spawn", "logic_relay", "env_shake"]
    for k in key_list:
        o = quantile([(r.get("classnameCounts", {}) or {}).get(k, 0) or 0 for r in ours], 0.5)
        t = quantile([(r.get("classnameCounts", {}) or {}).get(k, 0) or 0 for r in third], 0.5)
        ratio = "%.1fx" % (t / o) if o else ("∞" if t else "-")
        out.append("| `%s` | %.0f | %.0f | %s |" % (k, o, t, ratio))

    path = os.path.join(ROOT, "reports", "deep-analysis-190.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("已写出: " + path)


if __name__ == "__main__":
    main()
