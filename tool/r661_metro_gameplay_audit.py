# -*- coding: utf-8 -*-
"""R661 metro 可玩性/物资平衡静态审计（全中文注释）。

功能：
  1) 解析 metro 三图 VMF，盘点确定性武器/医疗/弹药/投掷物与随机物资；
  2) 校验所有生成器补给是否 Must Exist，统计 2D 聚集度与分区分布；
  3) 盘点 R661 风险回报机关实体（B2 应急供电守点、B1 毒气侧巷、双钥匙房）；
  4) baseline 模式只记录 R660 基线，strict 模式按 R661 验收口径判 passed。

用法示例：
  python r661_metro_gameplay_audit.py --mode baseline --label r660 \\
      --vmf-dir D:\\...\\out_metro_build_r660 --stats-dir D:\\...\\_r660_work\\metro \\
      --out _r661_work\\logs\\gameplay_audit_r660_baseline.json
  python r661_metro_gameplay_audit.py --mode strict --label r661 \\
      --vmf-dir D:\\...\\out_metro_build_r661 --stats-dir D:\\...\\_r661_work\\metro \\
      --out _r661_work\\logs\\gameplay_audit_r661.json
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from srctools.vmf import VMF

# 真实枪械基名（含 _spawn 后缀的生成器去掉后缀后归入此表）
FIREARMS = {
    "weapon_pistol", "weapon_pistol_magnum",
    "weapon_smg", "weapon_smg_silenced", "weapon_smg_mp5",
    "weapon_pumpshotgun", "weapon_shotgun_chrome", "weapon_autoshotgun",
    "weapon_shotgun_spas",
    "weapon_rifle", "weapon_rifle_ak47", "weapon_rifle_desert", "weapon_rifle_sg552",
    "weapon_hunting_rifle", "weapon_sniper_scout", "weapon_sniper_military", "weapon_sniper_awp",
    "weapon_rifle_m60",
}
TIER1 = {"weapon_smg", "weapon_smg_silenced", "weapon_smg_mp5", "weapon_pumpshotgun", "weapon_shotgun_chrome"}
TIER2 = {
    "weapon_autoshotgun", "weapon_shotgun_spas", "weapon_rifle", "weapon_rifle_ak47",
    "weapon_rifle_desert", "weapon_rifle_sg552", "weapon_hunting_rifle",
    "weapon_sniper_scout", "weapon_sniper_military", "weapon_sniper_awp", "weapon_rifle_m60",
}
SECONDARY = {"weapon_pistol", "weapon_pistol_magnum"}

# 其它确定性物资（含 _spawn 生成器与实际实体）
OTHER_SUPPLY = {
    "weapon_ammo_spawn": "ammo",
    "weapon_ammo": "ammo",
    "weapon_first_aid_kit_spawn": "first_aid",
    "weapon_first_aid_kit": "first_aid",
    "weapon_pain_pills_spawn": "pills_adrenaline",
    "weapon_pain_pills": "pills_adrenaline",
    "weapon_adrenaline_spawn": "pills_adrenaline",
    "weapon_adrenaline": "pills_adrenaline",
    "weapon_defibrillator_spawn": "defib",
    "weapon_molotov_spawn": "throwables",
    "weapon_molotov": "throwables",
    "weapon_pipe_bomb_spawn": "throwables",
    "weapon_pipe_bomb": "throwables",
    "weapon_pipebomb_spawn": "throwables",
    "weapon_vomitjar_spawn": "throwables",
    "weapon_vomitjar": "throwables",
}

# R661 必要的机关实体（targetname）
REQUIRED_MECH_TARGETS = {
    "metro_mech_script": "logic_script",
    "metro_mech_zone": "info_target",
    "metro_mech_beacon": "env_sprite",
    "metro_mech_cmd": "point_servercommand",
    "metro_mech_alarm": "ambient_generic",
    "metro_mech_bell": "ambient_generic",
    "metro_mech_shake": "env_shake",
    "metro_mech_reward_tpl": "point_template",
    "metro_mech_maker": "env_entity_maker",
    "metro_alley_hazard": "trigger_hurt",
    "metro_keycmd": "point_servercommand",
    "metro_keydoor_alley": "func_door",
    "metro_keydoor_control": "func_door",
}

# R661 机制奖励模板（Template01..04）
REQUIRED_TEMPLATES = {
    "metro_mech_reward_1": "weapon_rifle",
    "metro_mech_reward_2": "weapon_ammo_spawn",
    "metro_mech_reward_3": "weapon_first_aid_kit_spawn",
    "metro_mech_reward_4": "weapon_molotov_spawn",
}


def parse_vec(raw) -> tuple[float, float, float] | None:
    """解析 VMF 的 'x y z' 向量文本，失败返回 None。"""
    if raw is None:
        return None
    try:
        vals = [float(v) for v in str(raw).replace(",", " ").split()]
        return (vals[0], vals[1], vals[2]) if len(vals) >= 3 else None
    except (ValueError, IndexError):
        return None


def class_info(cls: str):
    """返回 (物资大类, 枪械基名)。非物资返回 (None, None)。"""
    if cls == "weapon_item_spawn":
        return "generic_item", None
    if cls in OTHER_SUPPLY:
        return OTHER_SUPPLY[cls], None
    if cls.startswith("weapon_") and cls.endswith("_spawn"):
        base = cls[:-6]
        return ("firearms_spawn", base) if base in FIREARMS else ("other_spawn", base)
    if cls in FIREARMS:
        return "firearms_actual", cls
    return None, None


def cluster_max(points: list[tuple[float, float]], radius: float = 512.0) -> int:
    """网格加速计算任意半径内最大物资实体数（XY 平面）。"""
    if not points:
        return 0
    buckets: dict[tuple[int, int], list[tuple[float, float]]] = defaultdict(list)
    for x, y in points:
        buckets[(math.floor(x / radius), math.floor(y / radius))].append((x, y))
    best = 0
    for (bx, by), pts in buckets.items():
        near: list[tuple[float, float]] = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                near.extend(buckets.get((bx + dx, by + dy), []))
        for x, y in pts:
            cnt = sum(1 for ax, ay in near if (ax - x) ** 2 + (ay - y) ** 2 <= radius * radius)
            best = max(best, cnt)
    return best


def nearest_median(points: list[tuple[float, float]]) -> float | None:
    """计算最近邻距离中位数，用于判断物资是均匀铺开还是过度成团。"""
    if len(points) < 2:
        return None
    vals = []
    for i, (x, y) in enumerate(points):
        dmin = min((ax - x) ** 2 + (ay - y) ** 2 for j, (ax, ay) in enumerate(points) if i != j)
        vals.append(math.sqrt(dmin))
    return round(statistics.median(vals), 1)


def load_zone_meta(stats_path: Path | None) -> dict:
    """从 gen.stats.json 读取三图路线、枢纽包围盒与尺度；缺失时返回空元数据。"""
    if not stats_path or not stats_path.exists():
        return {}
    data = json.loads(stats_path.read_text(encoding="utf-8"))
    metro = data.get("metro", {})
    halls = metro.get("halls", [])
    route = metro.get("route", [])
    if len(halls) < 3 or len(route) < 3:
        return {}
    hub_hall = halls[2]
    return {
        "route": route,
        "hub_center": [round((hub_hall[0] + hub_hall[2]) / 2, 2), round((hub_hall[1] + hub_hall[3]) / 2, 2)],
        "hub_bbox": [round(v, 2) for v in hub_hall],
        "station_scale": metro.get("stationScale", 1),
        "variant": metro.get("variant", -1),
    }


def audit_map(vmf_path: Path, stats_path: Path | None, mode: str, label: str) -> dict:
    """审计单张 metro VMF，返回物资、分区、机关与验收检查。"""
    vmf = VMF.parse(vmf_path)
    classes = Counter()
    supply_pts: list[tuple[float, float]] = []
    firearm_pts: list[tuple[float, float]] = []
    supply_rows: list[dict] = []
    player_starts: list[tuple[float, float, float]] = []
    rescue_pts: list[tuple[float, float, float]] = []
    mechanism: dict[str, dict] = {}
    mech_targets: dict[str, str] = {}
    counts = Counter()
    gun_tiers = Counter()
    generic_slots: list[int] = []
    spawner_flags = Counter()

    for ent in vmf.iter_ents():
        cls = str(ent["classname"]).strip().lower()
        classes[cls] += 1
        target = str(ent.get("targetname", "")).strip().lower()
        origin = parse_vec(ent.get("origin"))
        if cls == "info_player_start" and origin:
            player_starts.append(origin)
        if cls == "info_landmark" and target == "rescue_room" and origin:
            rescue_pts.append(origin)

        # 记录机关/交互实体关键属性
        if target in REQUIRED_MECH_TARGETS or target.startswith("metro_mech") or target.startswith("metro_key") or target.startswith("metro_alley"):
            mech_targets[target] = cls
            mechanism[target] = {
                "classname": cls,
                "origin": list(origin) if origin else None,
                "vscripts": str(ent.get("vscripts", "")) or None,
                "rendermode": str(ent.get("rendermode", "")) or None,
                "renderamt": str(ent.get("renderamt", "")) or None,
                "damage": str(ent.get("damage", "")) or None,
                "damagetype": str(ent.get("damagetype", "")) or None,
                "EntityTemplate": str(ent.get("EntityTemplate", "")) or None,
                "Template01": str(ent.get("Template01", "")) or None,
                "Template02": str(ent.get("Template02", "")) or None,
                "Template03": str(ent.get("Template03", "")) or None,
                "Template04": str(ent.get("Template04", "")) or None,
                "spawnflags": str(ent.get("spawnflags", "")) or None,
                "wait": str(ent.get("wait", "")) or None,
            }

        cat, base = class_info(cls)
        if not cat:
            continue
        counts[cat] += 1
        flags = str(ent.get("spawnflags", "0")).strip() or "0"
        try:
            flags_int = int(flags)
        except ValueError:
            flags_int = 0
        must_exist = (cls in FIREARMS) or bool(flags_int & 2)
        if cls.endswith("_spawn") and cat != "generic_item":
            spawner_flags["must_exist" if must_exist else "not_must_exist"] += 1
        if cls == "weapon_item_spawn":
            slots = sum(1 for k in range(1, 18) if str(ent.get(f"item{k}", "0")).strip() == "1")
            generic_slots.append(slots)
        if cat.startswith("firearms"):
            if base in TIER1:
                gun_tiers["tier1"] += 1
            elif base in TIER2:
                gun_tiers["tier2"] += 1
            elif base in SECONDARY:
                gun_tiers["secondary"] += 1
            else:
                gun_tiers["other"] += 1
        if origin:
            supply_pts.append((origin[0], origin[1]))
            if cat.startswith("firearms"):
                firearm_pts.append((origin[0], origin[1]))
            supply_rows.append({
                "classname": cls, "category": cat, "base": base,
                "targetname": target or None,
                "origin": [round(v, 2) for v in origin],
                "spawnflags": flags,
                "must_exist": must_exist,
            })

    zone_meta = load_zone_meta(stats_path)
    # 分区：出生安全屋中心取玩家出生点质心，终点安全屋取 rescue_room landmark
    spawn_xy = None
    if player_starts:
        spawn_xy = (
            sum(p[0] for p in player_starts) / len(player_starts),
            sum(p[1] for p in player_starts) / len(player_starts),
        )
    end_xy = None
    if rescue_pts:
        end_xy = (rescue_pts[0][0], rescue_pts[0][1])
    hub_bbox = zone_meta.get("hub_bbox")
    hub_center = zone_meta.get("hub_center")

    def zone_of(x: float, y: float) -> str:
        """返回物资所在区域：start/hub/end/other。"""
        if spawn_xy and math.hypot(x - spawn_xy[0], y - spawn_xy[1]) <= 430.0:
            return "start"
        if end_xy and math.hypot(x - end_xy[0], y - end_xy[1]) <= 430.0:
            return "end"
        if hub_bbox and (hub_bbox[0] - 60 <= x <= hub_bbox[2] + 60 and hub_bbox[1] - 60 <= y <= hub_bbox[3] + 60):
            return "hub"
        return "other"

    zones = Counter()
    for row in supply_rows:
        row["zone"] = zone_of(row["origin"][0], row["origin"][1])
        zones[row["zone"]] += 1

    # 出生 600u 内补给与最近邻/聚集度指标
    near600 = 0
    near600_fire = 0
    if spawn_xy:
        near600 = sum(1 for x, y in supply_pts if math.hypot(x - spawn_xy[0], y - spawn_xy[1]) <= 600.0)
        near600_fire = sum(1 for x, y in firearm_pts if math.hypot(x - spawn_xy[0], y - spawn_xy[1]) <= 600.0)

    total = len(supply_rows)
    deterministic = total - counts.get("generic_item", 0)
    checks: dict[str, bool] = {
        "player_start_present": len(player_starts) == 1,
        "generic_item_zero": counts.get("generic_item", 0) == 0,
        "all_spawners_must_exist": spawner_flags.get("not_must_exist", 0) == 0,
    }
    missing_mech: list[str] = []
    wrong_mech: list[str] = []
    for name, expected_cls in REQUIRED_MECH_TARGETS.items():
        got = mech_targets.get(name)
        if got is None:
            missing_mech.append(name)
        elif got != expected_cls:
            wrong_mech.append(f"{name}:{got}!={expected_cls}")
    checks["all_required_mechanism_entities"] = not missing_mech and not wrong_mech

    # 细查关键机关属性
    mech = mechanism
    checks["script_references_metro_gameplay"] = "metro_gameplay" in str((mech.get("metro_mech_script") or {}).get("vscripts", ""))
    beacon = mech.get("metro_mech_beacon") or {}
    checks["beacon_sprite_visible_attrs"] = beacon.get("rendermode") == "5" and beacon.get("renderamt") == "255"
    tpl = mech.get("metro_mech_reward_tpl") or {}
    checks["reward_template_has_four_slots"] = all(tpl.get(f"Template0{i}") for i in range(1, 5))
    maker = mech.get("metro_mech_maker") or {}
    checks["maker_uses_reward_template"] = maker.get("EntityTemplate") == "metro_mech_reward_tpl"
    hazard = mech.get("metro_alley_hazard") or {}
    checks["hazard_damage_and_chemical_type"] = hazard.get("damage") == "4" and hazard.get("damagetype") == "1048576"
    checks["key_doors_have_wait_forever"] = all((mech.get(f"metro_keydoor_{k}") or {}).get("wait") == "-1" for k in ("alley", "control"))

    # 奖励模板实体类别核对
    template_ok = True
    for tname, tcls in REQUIRED_TEMPLATES.items():
        if mech_targets.get(tname) != tcls:
            template_ok = False
    # 模板实体不在 REQUIRED_MECH_TARGETS 内，因为名字以 metro_mech_reward_ 开头，仍会被上面记录
    checks["reward_template_entities_correct"] = template_ok

    # 物资类别门槛（R661 规则表：T1 起步、T2 只在可选风险支路、确定性投掷物≥2、医疗保底）
    checks["supply_count_23"] = total == 23
    checks["firearms_actual_7_with_4_tier2"] = counts.get("firearms_actual", 0) == 7 and gun_tiers.get("tier2", 0) == 4
    checks["ammo_eq_6"] = counts.get("ammo", 0) == 6
    checks["first_aid_eq_4"] = counts.get("first_aid", 0) == 4
    checks["heals_eq_7"] = counts.get("first_aid", 0) + counts.get("pills_adrenaline", 0) == 7
    checks["throwables_eq_3"] = counts.get("throwables", 0) == 3
    checks["cluster_512_le_6"] = cluster_max(supply_pts, 512.0) <= 6
    checks["spawn_600_share_le_0.25"] = (near600 / total) <= 0.25 if total else False

    strict_errors = [k for k, ok in checks.items() if not ok]
    return {
        "label": label,
        "mode": mode,
        "file": vmf_path.name,
        "vmf_bytes": vmf_path.stat().st_size,
        "player_start_count": len(player_starts),
        "spawn_xy": [round(spawn_xy[0], 1), round(spawn_xy[1], 1)] if spawn_xy else None,
        "end_safe_xy": [round(end_xy[0], 1), round(end_xy[1], 1)] if end_xy else None,
        "hub_center": hub_center,
        "total_supply_entities": total,
        "deterministic_supply_count": deterministic,
        "counts": dict(sorted(counts.items())),
        "gun_tiers": dict(sorted(gun_tiers.items())),
        "generic_item_enabled_slots": {
            "count": len(generic_slots),
            "mean": round(statistics.mean(generic_slots), 2) if generic_slots else 0,
            "min": min(generic_slots) if generic_slots else 0,
            "max": max(generic_slots) if generic_slots else 0,
        },
        "spawner_flags": dict(sorted(spawner_flags.items())),
        "zone_counts": dict(sorted(zones.items())),
        "spawn_600_all_supplies": near600,
        "spawn_600_all_share": round(near600 / total, 3) if total else 0,
        "spawn_600_firearms": near600_fire,
        "cluster_512_max_supplies": cluster_max(supply_pts, 512.0),
        "nearest_neighbor_median_xy": nearest_median(supply_pts),
        "supplies": sorted(supply_rows, key=lambda r: (r["zone"], r["category"], r["origin"][0], r["origin"][1])),
        "mechanism_targets": dict(sorted(mech_targets.items())),
        "mechanism_details": dict(sorted(mechanism.items())),
        "checks": checks,
        "missing_mechanism_entities": missing_mech,
        "wrong_mechanism_entities": wrong_mech,
        "passed": (not strict_errors) if mode == "strict" else True,
        "strict_errors": strict_errors,
    }


def main() -> int:
    """命令行入口：审计三图并写出 JSON。"""
    ap = argparse.ArgumentParser(description="R661 metro 可玩性/物资平衡审计")
    ap.add_argument("--mode", choices=("baseline", "strict"), default="strict")
    ap.add_argument("--label", default="r661")
    ap.add_argument("--vmf-dir", required=True)
    ap.add_argument("--stats-dir", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    vmf_dir = Path(args.vmf_dir)
    stats_dir = Path(args.stats_dir) if args.stats_dir else None
    maps = {}
    for c in (1, 2, 3):
        name = f"metro_c{c}"
        vmf_path = vmf_dir / f"{name}.vmf"
        if not vmf_path.exists():
            raise FileNotFoundError(vmf_path)
        stats_path = (stats_dir / f"{name}.gen.stats.json") if stats_dir else None
        a = audit_map(vmf_path, stats_path, args.mode, args.label)
        maps[name] = a
        print(f"[{args.label}] {name}: total={a['total_supply_entities']} det={a['deterministic_supply_count']} "
              f"generic={a['counts'].get('generic_item', 0)} tiers={a['gun_tiers']} zones={a['zone_counts']} "
              f"cluster512={a['cluster_512_max_supplies']} passed={a['passed']} errors={a['strict_errors']}")

    out = {
        "round": "R661",
        "label": args.label,
        "mode": args.mode,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "maps": maps,
        "summary": {
            "map_count": len(maps),
            "all_passed": all(m["passed"] for m in maps.values()),
            "total_supplies": sum(m["total_supply_entities"] for m in maps.values()),
            "total_generic_items": sum(m["counts"].get("generic_item", 0) for m in maps.values()),
        },
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {out_path} all_passed={out['summary']['all_passed']}")
    if args.mode == "strict" and not out["summary"]["all_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())