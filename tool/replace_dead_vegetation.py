# -*- coding: utf-8 -*-
"""第40轮：把 11 图里的枯木/残根替换成活树/灌木/石头。

只改 VMF 里的 prop_static 的 model / uniformscale，不动 origin、angles、classname。
此脚本默认 dry-run，加 --apply 才写盘。写盘前请确认备份已由调用方完成。
"""
from __future__ import annotations
import argparse
import hashlib
import json
import random
import re
from pathlib import Path

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OTHER = Path(r"C:\Users\<user>\Documents\agent-workspace")

# 旧树 -> 按图分配的活树池；每项 (模型, 目标缩放)
CITY_OLD_TREE = [
    ("models/props_foliage/urban_tree01_medium.mdl", 0.58),
    ("models/props_foliage/urban_streettree01_medium.mdl", 0.60),
    ("models/props_foliage/tree_city01.mdl", 0.60),
    ("models/props_foliage/urban_tree_giant02_medium.mdl", 0.30),
]
ISLAND_OLD_TREE = [
    ("models/props_foliage/urban_palm01_medium.mdl", 0.45),
    ("models/props_foliage/urban_tree01_medium.mdl", 0.55),
    ("models/props_foliage/swamp_cypress_large01.mdl", 0.30),
    ("models/props_foliage/urban_trees_cluster02.mdl", 0.30),
    ("models/props_foliage/tree_city01.mdl", 0.55),
]
FARM_OLD_TREE = [
    ("models/props_foliage/urban_tree_giant01_medium.mdl", 0.30),
    ("models/props_foliage/urban_trees_cluster02.mdl", 0.30),
    ("models/props_foliage/urban_tree01_medium.mdl", 0.60),
    ("models/props_foliage/tree_city01.mdl", 0.60),
]

# 柏树根/残根：城市=石头+灌木，地铁=室内大叶植物，海岛=石头+海滨灌木
CITY_ROOT = [
    ("models/props_foliage/swamp_rock01.mdl", "same"),
    ("models/props_foliage/swamp_rock02.mdl", "same"),
    ("models/props_foliage/urban_bush02.mdl", 0.95),
    ("models/props_foliage/urban_fern01.mdl", 0.95),
    ("models/props_foliage/urban_bigplant01.mdl", 0.90),
]
METRO_ROOT = [
    ("models/props_foliage/mall_bigleaves_plant02.mdl", 0.95),
    ("models/props_foliage/urban_bigplant01.mdl", 0.95),
    ("models/props_foliage/urban_fern01.mdl", 1.00),
    ("models/props_foliage/mall_bigleaves_plant01.mdl", 0.95),
]
ISLAND_ROOT = [
    ("models/props_foliage/swamp_rock01.mdl", "same"),
    ("models/props_foliage/swamp_rock02.mdl", "same"),
    ("models/props_foliage/urban_bush02.mdl", 0.90),
    ("models/props_foliage/urban_fern01.mdl", 0.90),
    ("models/props_foliage/urban_grass_bush01.mdl", 0.90),
]

MAPS = [
    ("skyscraper_c1", WS / "maps/campaign/skyscraper_c1.vmf", "city"),
    ("skyscraper_c2", WS / "maps/campaign/skyscraper_c2.vmf", "city"),
    ("skyscraper_c3", WS / "maps/campaign/skyscraper_c3.vmf", "city"),
    ("metro_c1", WS / "maps/campaign/metro_c1.vmf", "metro"),
    ("metro_c2", WS / "maps/campaign/metro_c2.vmf", "metro"),
    ("metro_c3", WS / "maps/campaign/metro_c3.vmf", "metro"),
    ("maze_alone", WS / "maps/maze_alone.vmf", "none"),
    ("island_c1", WS / "maps/campaign/island_c1.vmf", "island"),
    ("island_c2", WS / "maps/campaign/island_c2.vmf", "island"),
    ("island_c3", WS / "maps/campaign/island_c3.vmf", "island"),
    ("wheat_c1", OTHER / "maps/campaign/wheat_c1.vmf", "farm"),
]

DEAD_TREE_RE = re.compile(r"old_tree01|swamp_cypress_dry|swamp_cypress_broken|swamp_cypress_stump|swamp_rockcypress|swamp_fallentree.*(dry|bare)|tree_trunk|fallentree01", re.I)


def pick_old(pool, rng):
    return pool[rng.randrange(len(pool))]


def pick_root(pool, rng):
    return pool[rng.randrange(len(pool))]


def scale_for(model: str, old_scale: float, target) -> str:
    if target == "same":
        return f"{old_scale:.2f}"
    if isinstance(target, (int, float)):
        return f"{float(target):.2f}"
    return "0.60"


def replace_entity(ent: str, kind: str, map_kind: str, rng: random.Random):
    m = re.search(r'"model"\s+"([^"]+)"', ent)
    if not m:
        return ent, None
    model = m.group(1)
    if not DEAD_TREE_RE.search(model):
        return ent, None

    old_model = model
    is_old_tree = bool(re.search(r"old_tree01", model, re.I))
    if is_old_tree:
        pool = {"city": CITY_OLD_TREE, "island": ISLAND_OLD_TREE, "farm": FARM_OLD_TREE}.get(map_kind, CITY_OLD_TREE)
        new_model, target = pick_old(pool, rng)
    else:
        pool = {"city": CITY_ROOT, "metro": METRO_ROOT, "island": ISLAND_ROOT}.get(map_kind, CITY_ROOT)
        new_model, target = pick_root(pool, rng)

    old_scale_m = re.search(r'"uniformscale"\s+"([0-9.]+)"', ent)
    old_scale = float(old_scale_m.group(1)) if old_scale_m else 1.0
    new_scale = scale_for(new_model, old_scale, target)

    ent = re.sub(r'("model"\s+")([^"]+)(")', lambda mm: mm.group(1) + new_model + mm.group(3), ent, count=1)
    if old_scale_m:
        ent = re.sub(r'("uniformscale"\s+")([0-9.]+)(")', lambda mm: mm.group(1) + new_scale + mm.group(3), ent, count=1)
    else:
        ent = ent.replace(f'"model" "{new_model}"', f'"model" "{new_model}"\n\t\t"uniformscale" "{new_scale}"')
    return ent, (old_model, new_model, old_scale, float(new_scale))


def farm_diversify(ent: str, rng: random.Random, index: int):
    """农场没有枯木，但只有 mall_tree 两种；把一部分轮换成城市阔叶树。"""
    m = re.search(r'"model"\s+"([^"]+)"', ent)
    if not m:
        return ent, None
    model = m.group(1)
    if "mall_tree_large01" not in model and "mall_tree_medium01" not in model:
        return ent, None
    if index % 3 != 0:  # 约 1/3 轮换，保留农场原有主色
        return ent, None
    old_scale_m = re.search(r'"uniformscale"\s+"([0-9.]+)"', ent)
    old_scale = float(old_scale_m.group(1)) if old_scale_m else 1.0
    if "mall_tree_large01" in model:
        new_model, new_scale = pick_old(FARM_OLD_TREE[:2], rng)  # giant/cluster，保大树体量
        new_scale = new_scale if isinstance(new_scale, (int, float)) else 0.30
    else:
        new_model, new_scale = pick_old(FARM_OLD_TREE[2:], rng)
        new_scale = new_scale if isinstance(new_scale, (int, float)) else 0.60
    ent = re.sub(r'("model"\s+")([^"]+)(")', lambda mm: mm.group(1) + new_model + mm.group(3), ent, count=1)
    if old_scale_m:
        ent = re.sub(r'("uniformscale"\s+")([0-9.]+)(")', lambda mm: mm.group(1) + f"{float(new_scale):.2f}" + mm.group(3), ent, count=1)
    else:
        ent = ent.replace(f'"model" "{new_model}"', f'"model" "{new_model}"\n\t\t"uniformscale" "{float(new_scale):.2f}"')
    return ent, (model, new_model, old_scale, float(new_scale))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--out", default=str(WS / "reports" / "all_maps_round40_tree_replace_20261125.json"))
    args = ap.parse_args()

    report = {"generated": "2026-11-25", "apply": args.apply, "maps": []}
    for name, path, kind in MAPS:
        text = path.read_text(encoding="utf-8", errors="ignore")
        # entity 块按空行前的 entity{...} 匹配；VMF 实体内部没有嵌套 entity。
        ent_re = re.compile(r"entity\s*\{[\s\S]*?\n\}")
        rng = random.Random(int(hashlib.sha1((name + "round40").encode()).hexdigest()[:8], 16))
        changes = []
        tree_idx = 0
        def repl(match):
            nonlocal tree_idx
            ent = match.group(0)
            tree_idx += 1
            new_ent, ch = replace_entity(ent, "dead", kind, rng)
            if ch:
                changes.append({"old": ch[0], "new": ch[1], "old_scale": ch[2], "new_scale": ch[3]})
                return new_ent
            if kind == "farm":
                new_ent2, ch2 = farm_diversify(ent, rng, tree_idx)
                if ch2:
                    changes.append({"old": ch2[0], "new": ch2[1], "old_scale": ch2[2], "new_scale": ch2[3], "farm_diversify": True})
                    return new_ent2
            return ent
        new_text = ent_re.sub(repl, text)
        counts = {}
        for c in changes:
            counts[f"{c['old']} -> {c['new']}"] = counts.get(f"{c['old']} -> {c['new']}", 0) + 1
        report["maps"].append({
            "name": name,
            "path": str(path),
            "kind": kind,
            "changes": len(changes),
            "counts": counts,
            "dead_after": len(re.findall(r'"model"\s+"[^"]*(?:old_tree01|swamp_rockcypress|swamp_cypress_dry|swamp_cypress_broken|swamp_cypress_stump)[^"]*"', new_text, re.I)),
        })
        if args.apply and changes:
            path.write_text(new_text, encoding="utf-8")
            print(f"[write] {name}: {len(changes)} changes")
        else:
            print(f"[dry-run] {name}: {len(changes)} changes")
        for k, v in sorted(counts.items()):
            print(f"    {v:3d}  {k}")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nreport: {args.out}")


if __name__ == "__main__":
    main()
