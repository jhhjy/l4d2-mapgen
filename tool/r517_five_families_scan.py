# -*- coding: utf-8 -*-
"""
r517_five_families_scan.py —— 23 张官方关卡 BSP 枚举 + 五族候选匹配（只读 BSP）

任务背景：
  R517 给官方 BSP 语料补五族（沙袋 sandbag / 路灯 streetlight / 招牌 sign /
  花箱 planter / 栏杆 railing）。本脚本第一阶段只做「枚举 + 候选打印」，
  人工复核关键词误杀/漏杀后，再由 --emit 落盘 CSV。

口径（与 r517_bsp_corpus.py 保持一致）：
  - classname 白名单：prop_static / prop_physics / prop_dynamic；
  - 坐标取 origin 的 x/y（2D 平面），缺 origin 的实体跳过；
  - 1 Source unit = 1 英寸 = 0.0254 m（本阶段不换算，只枚举计数）。

扫描范围（5 战役 23 关，逐张可核）：
  c1  Dead Center  4 关；c2 Dark Carnival 5 关；c3 Swamp Fever 4 关；
  c4  Hard Rain     5 关；c5 The Parish  5 关。
  说明：c5m1_waterfront_sndscape.bsp 是音效占位图（非关卡），
  chengdu_cam / chengdu_min / curling_stadium 是自制图，均不扫。

用法：
  py -3 r517_five_families_scan.py            # 枚举并打印五族候选，不落盘
  py -3 r517_five_families_scan.py --emit     # 复核通过后落盘 family_models.csv
"""
import argparse
import collections
import csv
import glob
import os
import re
import sys

from srctools.bsp import BSP

# 官方 BSP 所在目录（只读，不写回）
BSP_DIR = r"D:\L4D2_Work\loose_archive\20261210-2214"

# 23 个官方关卡文件名（不含扩展名），顺序即战役顺序
LEVELS = [
    # c1 Dead Center（4）
    "c1m1_hotel", "c1m2_streets", "c1m3_mall", "c1m4_atrium",
    # c2 Dark Carnival（5）
    "c2m1_highway", "c2m2_fairgrounds", "c2m3_coaster",
    "c2m4_barns", "c2m5_concert",
    # c3 Swamp Fever（4）
    "c3m1_plankcountry", "c3m2_swamp", "c3m3_shantytown", "c3m4_plantation",
    # c4 Hard Rain（5）
    "c4m1_milltown_a", "c4m2_sugarmill_a", "c4m3_sugarmill_b",
    "c4m4_milltown_b", "c4m5_milltown_escape",
    # c5 The Parish（5；sndscape 音效占位不计关）
    "c5m1_waterfront", "c5m2_park", "c5m3_cemetery",
    "c5m4_quarter", "c5m5_bridge",
]

# 与既有语料脚本相同的实体类白名单
CLASSES = ("prop_static", "prop_physics", "prop_dynamic")


def tokenize(model_path: str):
    """把模型路径拆成小写 token，用于词边界匹配，避免 design/signal 这类子串误杀。"""
    return re.split(r"[/._\- ]+", model_path.lower())


def norm(model_path: str) -> str:
    """路径归一化：小写 + 去扩展名，供子串匹配。"""
    return model_path.lower().replace(".mdl", "")


# ---------------------------------------------------------------------------
# 五族匹配规则：返回 family 名或 None。
# 规则保守：宁多打印候选，也不在第一阶段硬分类；人工复核后再定。
# ---------------------------------------------------------------------------
def match_family(model_path: str):
    """按关键词把模型路径分到五族；命中多族时返回最具体的一个，未命中返回 None。"""
    n = norm(model_path)
    toks = tokenize(model_path)

    # 沙袋：真正的沙袋模型（sandbag / sand_bag / bag_wall）。
    # 注意：prop_fortifications/barricade001 是玩家可建木板路障，不是沙袋，不自动归入。
    if ("sandbag" in n) or ("sand_bag" in n) or ("bag_wall" in n):
        return "sandbag"

    # 路灯：街灯/灯柱（street light / lamp post / light pole）。
    street_kw = ("street_light", "streetlight", "street_lamp", "streetlamp",
                 "lamp_post", "lamppost", "lamp_pole",
                 "light_pole", "lightpole", "light_street",
                 "road_light", "pole_light", "street_pole")
    if any(k in n for k in street_kw):
        return "streetlight"

    # 招牌：sign / billboard / signage / neon / store_sign / signboard。
    # 用 token 边界，避免 design、signal、resign、assign 误杀。
    sign_kw = ("billboard", "signage", "neon", "store_sign", "signboard")
    if any(k in n for k in sign_kw):
        return "sign"
    if any(t == "sign" or t.startswith("sign") or t.endswith("sign") for t in toks):
        return "sign"

    # 花箱：悬挂花篮/陶土花盆（planthanging / urban_pot_clay / claypot）。
    # 普通陶罐(pottery)、水桶、茶壶不纳入，避免硬塞。
    planter_kw = ("planthanging", "urban_pot_clay", "claypot",
                  "planter", "flower_pot", "flowerpot", "flowerbox",
                  "flower_box", "flower_bed", "planterbox", "plant_pot")
    if any(k in n for k in planter_kw):
        return "planter"

    # 栏杆：railing / rail / fence / guardrail / balustrade / banister。
    # token 边界匹配 rail，避免 trail、railway 误杀。
    rail_kw = ("railing", "guardrail", "balustrade", "banister")
    if any(k in n for k in rail_kw):
        return "railing"
    if any(t.startswith("fence") or t == "fence" for t in toks):
        return "railing"
    if any(t == "rail" for t in toks):
        return "railing"

    return None


def scan_level(path: str):
    """扫一张 BSP，返回 {model: [(x, y), ...]}；失败抛异常由上层兜底。"""
    bsp = BSP(path)
    by_model = collections.defaultdict(list)
    for e in bsp.ents.entities:
        cn = e.get("classname", "")
        if cn not in CLASSES:
            continue
        model = e.get("model", "")
        if not model:
            continue
        origin = e.get("origin", "")
        try:
            x, y, _z = [float(v) for v in origin.split()]
        except Exception:
            continue
        by_model[model].append((x, y))
    return by_model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit", action="store_true",
                    help="复核通过后落盘 r517_bsp_family_models.csv")
    ap.add_argument("--dump-all",
                    default=r"D:\L4D2_Work\_r517\five_families\all_models_dump.txt",
                    help="全量模型去重清单落盘位置（D 盘临时）")
    args = ap.parse_args()

    # 1) 逐张扫描 23 关，记录成功/失败
    per_level = {}          # map -> {model: [(x,y),...]}
    failed = []             # 扫描失败的文件
    missing = []            # 文件不存在的关卡
    for name in LEVELS:
        path = os.path.join(BSP_DIR, name + ".bsp")
        if not os.path.exists(path):
            missing.append(name)
            print("MISSING %s.bsp" % name)
            continue
        try:
            per_level[name] = scan_level(path)
            print("OK   %-28s models=%d" % (name, len(per_level[name])))
        except Exception as exc:  # 单图失败不拖垮全量，逐张可核
            failed.append((name, repr(exc)))
            print("FAIL %-28s %s" % (name, exc))

    # 2) 全量去重：count_total = 全部图累计实例数；maps_count = 出现图数
    agg = collections.defaultdict(lambda: {"total": 0, "maps": set(), "cls": ""})
    for mname, models in per_level.items():
        for model, pts in models.items():
            agg[model]["total"] += len(pts)
            agg[model]["maps"].add(mname)
    print("\n全量去重模型数：%d（23 关累计实体已合并）" % len(agg))

    # 3) 全量清单落 D 盘临时（供人工复核漏杀，不进正式产物）
    os.makedirs(os.path.dirname(args.dump_all), exist_ok=True)
    with open(args.dump_all, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["model_path", "count_total", "maps_count"])
        for model in sorted(agg):
            w.writerow([model, agg[model]["total"], len(agg[model]["maps"])])

    # 4) 五族候选分组打印（不落盘，供复核）
    groups = collections.defaultdict(list)
    for model, info in agg.items():
        fam = match_family(model)
        if fam:
            groups[fam].append((model, info["total"], len(info["maps"])))

    print("\n===== 五族候选（复核用，未确认前不写 CSV） =====")
    for fam in ("sandbag", "streetlight", "sign", "planter", "railing"):
        rows = sorted(groups.get(fam, []), key=lambda r: -r[1])
        print("\n--- %s（候选 %d 条）---" % (fam, len(rows)))
        for model, total, mc in rows:
            print("  %4d件/%2d图  %s" % (total, mc, model))

    # 5) 复核通过后落盘 family_models.csv
    if args.emit:
        out = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_bsp_family_models.csv"
        fields = ["family", "model_path", "count_total", "maps_count"]
        with open(out, "w", encoding="utf-8-sig", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=fields)
            w.writeheader()
            for fam in ("sandbag", "streetlight", "sign", "planter", "railing"):
                for model, total, mc in sorted(groups.get(fam, []),
                                               key=lambda r: (r[0])):
                    w.writerow({"family": fam, "model_path": model,
                                "count_total": total, "maps_count": mc})
        print("\n写出 %s（候选行 %d）" % (out, sum(len(v) for v in groups.values())))

    # 6) 扫描健康度汇报
    print("\n扫描汇总：成功 %d / 失败 %d / 缺失 %d" %
          (len(per_level), len(failed), len(missing)))
    if failed:
        print("失败清单：", failed)


if __name__ == "__main__":
    main()
