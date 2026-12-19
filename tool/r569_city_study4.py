# -*- coding: utf-8 -*-
"""R569 study4：办公室内模型清单 + 官图室内照明基线（只读，不改游戏文件）。

做两件事：
1. 从 local pak01_dir.vpk 读取候选办公/会议/茶水模型的 studiohdr.flags 与 hull 包围盒，
   对比项目内 PHYSICS_ONLY_MODELS 已知黑名单，输出可用清单（尺寸换算为 u 与米，1u=2.54cm）。
2. 读取官方 DLC 地图 c11m2_offices / c8m4_interior / c11m4_terminal / c8m1_apartment 的
   BSP 实体块与静态道具列表，统计 light/light_spot/light_environment、静态道具模型数量，
   作为室内套件密度与照明量级参照（不是直接照抄参数）。

用法：python tool/r569_city_study4.py
产物：reports/r569_study4_props.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import vpk_model_check as vmc  # noqa: E402

ROOT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK = ROOT / "left4dead2" / "pak01_dir.vpk"

# 与 tool/lib/city_tower.mjs 的 PHYSICS_ONLY_MODELS 保持同一判定口径：
# studiohdr.flags 的第 0x10 位虽是 STATIC_PROP，但历史编译日志里下列模型仍被
# L4D2 vbsp 拒绝（must be used on a dynamic entity），以日志为准。
PHYSICS_ONLY = [
    "props_interiors/chair_office2.mdl",
    "props_office/computer_monitor_01.mdl",
    "props_c17/furnituretable001a.mdl",
    "props_c17/furniturechair001a.mdl",
    "props/cs_office/computer_caseb.mdl",
    "props/cs_office/file_cabinet1.mdl",
    "props_interiors/chair_cafeteria.mdl",
    "props_de_train/lockers001a.mdl",
    "props_unique/generator_switch_01.mdl",
]

# 候选清单：F2 开放办公套件的全部角色（含备选）
CANDIDATES = [
    ("workstation_desk", "models/props_interiors/desk_metal.mdl"),
    ("workstation_desk_alt", "models/props_office/desk_01.mdl"),
    ("desk_chair", "models/props/cs_office/chair_office.mdl"),
    ("desk_chair_alt", "models/props_interiors/chair_office2.mdl"),
    ("monitor", "models/props_office/computer_monitor_01.mdl"),
    ("pedestal_cabinet", "models/props_office/file_cabinet_03.mdl"),
    ("group_cabinet", "models/props_interiors/file_cabinet1_group.mdl"),
    ("metal_shelves", "models/props/cs_office/shelves_metal.mdl"),
    ("metal_shelves_alt", "models/props/cs_office/shelves_metal1.mdl"),
    ("printer", "models/props_interiors/printer.mdl"),
    ("paper_tray", "models/props_interiors/paper_tray.mdl"),
    ("phone", "models/props_interiors/phone.mdl"),
    ("water_cooler", "models/props_interiors/water_cooler.mdl"),
    ("coffee_maker", "models/props_interiors/coffee_maker.mdl"),
    ("microwave", "models/props/cs_office/microwave.mdl"),
    ("mini_fridge", "models/props_interiors/fridge_mini.mdl"),
    ("vending", "models/props_office/vending_machine01.mdl"),
    ("sofa", "models/props_interiors/sofa01.mdl"),
    ("plant", "models/props_foliage/mall_big_plant01.mdl"),
    ("trash_can", "models/props/cs_office/trash_can.mdl"),
    ("recessed_light", "models/props/cs_office/light_inset.mdl"),
    ("exit_sign", "models/props/cs_office/exit_wall.mdl"),
    ("elevator_buttons", "models/props_equipment/elevator_buttons.mdl"),
    ("lobby_desk", "models/props_mall/information_desk.mdl"),
]

# 官方 DLC 室内图（相对游戏根）；c11m2_offices 是 L4D2 官方办公室关，重点参考
OFFICIAL_MAPS = {
    "c11m2_offices": "left4dead2_dlc3/maps/c11m2_offices.bsp",
    "c8m4_interior": "left4dead2_dlc2/maps/c8m4_interior.bsp",
    "c11m4_terminal": "left4dead2_dlc3/maps/c11m4_terminal.bsp",
    "c8m1_apartment": "left4dead2_dlc2/maps/c8m1_apartment.bsp",
}


def parse_light(raw: str | None):
    """解析 light 的 `_light` 四元组 R G B brightness。"""
    if not raw:
        return None
    try:
        parts = [float(x) for x in raw.split()]
    except ValueError:
        return None
    return parts if len(parts) == 4 else None


def build_prop_catalog() -> list[dict]:
    """读 VPK 目录树 + studiohdr，返回候选模型 catalog 列表。"""
    entries, raw, header_size, tree_size = vmc.parse_vpk_tree(VPK)
    out = []
    for role, model in CANDIDATES:
        data, exists = vmc.read_entry(entries, raw, header_size, tree_size, model)
        row = {"role": role, "model": model, "exists": bool(exists), "bytes": None,
               "flags": None, "flag_static_ok": None, "physics_only_log": any(k in model for k in PHYSICS_ONLY),
               "hull_min": None, "hull_max": None, "size_u": None, "size_m": None}
        if exists and data:
            fl = vmc.read_flags(data)
            hull = vmc.read_hull(data)
            row["bytes"] = len(data)
            row["flags"] = fl
            row["flag_static_ok"] = bool(fl is not None and (fl & vmc.FLAG_STATIC_PROP))
            if hull:
                _, hmin, hmax = hull
                size = [round(hmax[i] - hmin[i], 1) for i in range(3)]
                row["hull_min"] = [round(v, 1) for v in hmin]
                row["hull_max"] = [round(v, 1) for v in hmax]
                row["size_u"] = size
                row["size_m"] = [round(v * 0.0254, 2) for v in size]
        out.append(row)
    return out


def build_official_baseline() -> dict:
    """读官方 BSP 实体/静态道具统计；srctools 不可用时返回说明。"""
    try:
        from srctools.bsp import BSP
    except Exception as exc:  # pragma: no cover
        return {"error": f"srctools unavailable: {exc}"}
    out = {}
    for name, rel in OFFICIAL_MAPS.items():
        path = ROOT / rel
        if not path.exists():
            out[name] = {"missing": str(path)}
            continue
        bsp = BSP(path)
        bsp.read()
        ents = list(bsp.ents.entities)
        cnt = Counter(e.get("classname", "?") for e in ents)
        row: dict = {
            "entities": len(ents),
            "class_counts": {k: cnt.get(k, 0) for k in (
                "light", "light_spot", "light_environment", "prop_static", "prop_physics",
                "prop_door_rotating", "func_areaportal", "func_areaportalwindow", "func_detail", "func_brush")},
            "static_props": len(bsp.props),
            "static_unique_models": len(set(str(p.model) for p in bsp.props)),
        }
        for cls in ("light", "light_spot"):
            vals = []
            for e in ents:
                if e.get("classname") != cls:
                    continue
                lv = parse_light(e.get("_light"))
                if lv:
                    vals.append((tuple(round(x) for x in lv[:3]), round(lv[3])))
            row[cls] = {"n": sum(1 for e in ents if e.get("classname") == cls),
                        "top_light_values": [{"rgb": list(k[0]), "bright": k[1], "n": n}
                                             for k, n in Counter(vals).most_common(8)]}
        envs = []
        for e in ents:
            if e.get("classname") == "light_environment":
                envs.append({k: e.get(k) for k in ("_light", "_ambient", "_lightscaleHDR", "_lightHDR", "pitch", "angles")})
        row["light_environment"] = envs[:2]
        models = Counter(str(p.model) for p in bsp.props)
        row["top_office_static_models"] = [
            {"model": m, "n": n} for m, n in models.most_common()
            if any(k in m for k in ("props_office", "cs_office", "props_interiors", "props_mall", "props_foliage"))
        ][:15]
        out[name] = row
    return out


def main() -> None:
    props = build_prop_catalog()
    official = build_official_baseline()
    out_path = HERE.parent / "reports" / "r569_study4_props.json"
    out_path.write_text(json.dumps({"models": props, "official_maps": official}, ensure_ascii=False, indent=1), encoding="utf-8")

    print("== 办公模型清单 ==")
    for r in props:
        if not r["exists"]:
            print(f"  MISSING {r['model']}")
            continue
        cls = "PHYSICS_ONLY(日志)" if r["physics_only_log"] else ("static可用" if r["flag_static_ok"] else "仅动态")
        print(f"  {r['role']:18s} {r['model']:48s} {cls:14s} size_u={r['size_u']} ({r['size_m']} m)")
    print("\n== 官方室内图基线 ==")
    for name, row in official.items():
        if "missing" in row or "error" in row:
            print(name, row)
            continue
        print(name, "ents", row["entities"], "props", row["static_props"], "uniq", row["static_unique_models"], row["class_counts"])
        for cls in ("light", "light_spot"):
            print("  ", cls, row[cls]["n"], row[cls]["top_light_values"][:4])
        if row.get("light_environment"):
            print("   env", row["light_environment"][0])
    print("WROTE", out_path)


if __name__ == "__main__":
    main()