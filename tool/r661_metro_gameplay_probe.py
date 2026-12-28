# -*- coding: utf-8 -*-
"""R661 metro 机关/物资几何落位静态探针（全中文注释，只读）。

与 r661_metro_gameplay_audit.py（物资/机关实体口径）互补，本探针直接解析 VMF 世界笔刷：
  1) 每件补给与守点区中心正下方 0..20u 内必须有世界笔刷顶面承托（不悬空、不埋地）；
  2) 补给点上空 8..60u 与守点区内部不得被世界笔刷穿入（不埋墙/不卡家具）；
  3) 毒气 trigger_hurt 体积收缩 2u 后不得与世界笔刷相交（全在侧巷净空内）；
  4) 守点奖励模板 + 机关点实体齐全、三图 metro_gameplay.nut 逐字节一致；
  5) 汇总每图支撑间隙、净空冲突数，严格模式全部通过才退出 0。
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

from srctools.vmf import VMF

# 物资生成器/真实武器/机关模板的判定：沿用审计脚本的类别名，避免口径漂移
SUPPLY_SUFFIXES = ("_spawn",)
REAL_WEAPON_PREFIX = "weapon_"
REAL_WEAPONS = {
    "weapon_pistol", "weapon_smg", "weapon_pumpshotgun", "weapon_autoshotgun",
    "weapon_hunting_rifle", "weapon_rifle", "weapon_rifle_desert",
}
MECH_POINT_TARGETS = {
    "metro_mech_script", "metro_mech_zone", "metro_mech_beacon", "metro_mech_cmd",
    "metro_mech_alarm", "metro_mech_bell", "metro_mech_shake",
    "metro_mech_reward_tpl", "metro_mech_maker",
    "metro_mech_reward_1", "metro_mech_reward_2", "metro_mech_reward_3", "metro_mech_reward_4",
}


def parse_vec(raw: str | None):
    """解析 VMF 向量文本，缺省返回 None。"""
    if not raw:
        return None
    try:
        v = [float(t) for t in str(raw).replace(",", " ").split()]
        return tuple(v[:3]) if len(v) >= 3 else None
    except ValueError:
        return None


def solid_bbox(solid):
    """返回轴对齐世界笔刷的 (mn, mx) 浮点元组；非轴对齐时仍用 srctools 包围盒。"""
    mn, mx = solid.get_bbox()
    return (float(mn.x), float(mn.y), float(mn.z)), (float(mx.x), float(mx.y), float(mx.z))


def main() -> int:
    """命令行入口：逐图检查并写出 JSON。"""
    ap = argparse.ArgumentParser(description="R661 metro 机关/物资几何落位静态探针")
    ap.add_argument("--work", required=True, help="R661 工作目录（含 metro/*.vmf 与 *.assets）")
    ap.add_argument("--out", required=True, help="输出探针 JSON")
    args = ap.parse_args()
    work = Path(args.work)
    maps_out = {}
    all_err = 0
    nut_hashes = {}
    for name in ("metro_c1", "metro_c2", "metro_c3"):
        vmf_path = work / "metro" / f"{name}.vmf"
        nut_path = work / "metro" / f"{name}.assets" / "scripts" / "vscripts" / "metro_gameplay.nut"
        errors: list[str] = []
        if not vmf_path.exists():
            all_err += 1
            maps_out[name] = {"passed": False, "errors": ["缺少 VMF: " + str(vmf_path)]}
            continue
        vmf = VMF.parse(vmf_path)
        # 世界笔刷包围盒预计算（地铁全部为轴对齐 box）
        boxes = [solid_bbox(b) for b in vmf.brushes]
        # 实体索引
        ents = {}
        supply_rows = []
        for ent in vmf.iter_ents():
            cls = str(ent["classname"]).strip().lower()
            tgt = str(ent.get("targetname", "")).strip()
            if tgt:
                ents[tgt] = ent
            if cls == "weapon_item_spawn":
                errors.append("发现未清除的 weapon_item_spawn @ " + str(ent.get("origin")))
            if cls in REAL_WEAPONS or (cls.startswith(REAL_WEAPON_PREFIX) and cls.endswith(SUPPLY_SUFFIXES)):
                o = parse_vec(ent.get("origin"))
                if o:
                    supply_rows.append((cls, tgt, o))
            elif cls in {
                "weapon_ammo_spawn", "weapon_first_aid_kit_spawn", "weapon_pain_pills_spawn",
                "weapon_adrenaline_spawn", "weapon_pipe_bomb_spawn", "weapon_molotov_spawn",
            }:
                o = parse_vec(ent.get("origin"))
                if o:
                    supply_rows.append((cls, tgt, o))

        def support_gap(x: float, y: float, z: float):
            """返回点正下方最近世界笔刷顶面到 z 的间隙（正值=顶面低于点，负值=点已埋进笔刷顶面）。"""
            best = None
            for mn, mx in boxes:
                if mn[0] - 0.75 <= x <= mx[0] + 0.75 and mn[1] - 0.75 <= y <= mx[1] + 0.75:
                    top = mx[2]
                    if top <= z + 0.5 and (best is None or top > best):
                        best = top
            return None if best is None else round(z - best, 2)

        def clearance_hits(x: float, y: float, z: float, half_xy: float = 9.0):
            """检测补给点上方 8..60u 是否被世界笔刷穿入。"""
            hits = []
            for mn, mx in boxes:
                if mx[0] <= x - half_xy or mn[0] >= x + half_xy:
                    continue
                if mx[1] <= y - half_xy or mn[1] >= y + half_xy:
                    continue
                if mx[2] <= z + 8.0 or mn[2] >= z + 60.0:
                    continue
                hits.append([[round(v, 1) for v in mn], [round(v, 1) for v in mx]])
            return hits

        supply_report = []
        bad_support = 0
        bad_clear = 0
        for cls, tgt, (x, y, z) in supply_rows:
            gap = support_gap(x, y, z)
            hits = clearance_hits(x, y, z)
            ok_support = gap is not None and 0.0 <= gap <= 20.0
            if not ok_support:
                bad_support += 1
                errors.append(f"{cls} {tgt or ''} @({x:.1f},{y:.1f},{z:.1f}) 地面支撑异常 gap={gap}")
            if hits:
                bad_clear += 1
                errors.append(f"{cls} {tgt or ''} @({x:.1f},{y:.1f},{z:.1f}) 上方被世界笔刷遮挡 {hits[:1]}")
            supply_report.append({"class": cls, "target": tgt or None, "origin": [round(x, 2), round(y, 2), round(z, 2)],
                                  "support_gap_u": gap, "clearance_hits": len(hits)})
        if len(supply_rows) != 23:
            errors.append(f"补给实体数 {len(supply_rows)} != 23")

        # 机关点实体与关键属性
        missing = sorted(t for t in MECH_POINT_TARGETS if t not in ents)
        if missing:
            errors.append("缺机关点实体: " + ",".join(missing))
        script = ents.get("metro_mech_script")
        vscripts_ok = bool(script is not None and str(script.get("vscripts", "")) == "metro_gameplay")
        if not vscripts_ok:
            errors.append("metro_mech_script.vscripts != metro_gameplay")
        tpl_ok = bool(ents.get("metro_mech_reward_tpl") is not None and all(
            str(ents["metro_mech_reward_tpl"].get(f"Template0{i}", "")).strip() for i in range(1, 5)))
        if not tpl_ok:
            errors.append("point_template 缺少 Template01..04")
        maker_ok = bool(ents.get("metro_mech_maker") is not None and
                        str(ents["metro_mech_maker"].get("EntityTemplate", "")) == "metro_mech_reward_tpl")
        if not maker_ok:
            errors.append("env_entity_maker.EntityTemplate 未指向 metro_mech_reward_tpl")

        # 守点区中心与四角：落在 B2 楼板上、区内无世界笔刷阻挡
        zone = ents.get("metro_mech_zone")
        zone_o = parse_vec(zone.get("origin")) if zone is not None else None
        zone_gap = support_gap(zone_o[0], zone_o[1], zone_o[2] - 36.0) if zone_o else None
        zone_hits = 0
        if zone_o:
            zx, zy = zone_o[0], zone_o[1]
            zfloor = zone_o[2] - 36.0
            for ox, oy in ((0, 0), (-110, -100), (110, -100), (-110, 100), (110, 100)):
                for mn, mx in boxes:
                    if mn[0] < zx + ox < mx[0] and mn[1] < zy + oy < mx[1] and mn[2] < zfloor + 70 and mx[2] > zfloor + 4:
                        zone_hits += 1
            if zone_gap is None or abs(zone_gap) > 4.0:
                errors.append(f"守点区中心地板间隙异常 gap={zone_gap}")
            if zone_hits:
                errors.append(f"守点区内疑似笔刷阻挡点 {zone_hits}")
        else:
            errors.append("metro_mech_zone 缺少 origin")

        # 毒气 trigger_hurt 净空：收缩 2u 后不得与世界笔刷相交
        hazard_ent = ents.get("metro_alley_hazard")
        hazard_vol = None
        hazard_hits = 0
        if hazard_ent is None:
            errors.append("缺少 metro_alley_hazard")
        else:
            hb = list(hazard_ent.solids) if hasattr(hazard_ent, "solids") else []
            if not hb:
                errors.append("metro_alley_hazard 无笔刷")
            else:
                hmn, hmx = solid_bbox(hb[0])
                hazard_vol = [[round(v, 2) for v in hmn], [round(v, 2) for v in hmx]]
                # 仅检查体积内部（收缩 2u）是否撞世界笔刷
                for mn, mx in boxes:
                    if mx[0] <= hmn[0] + 2 or mn[0] >= hmx[0] - 2:
                        continue
                    if mx[1] <= hmn[1] + 2 or mn[1] >= hmx[1] - 2:
                        continue
                    if mx[2] <= hmn[2] + 2 or mn[2] >= hmx[2] - 2:
                        continue
                    hazard_hits += 1
                if hazard_hits:
                    errors.append(f"毒气 trigger_hurt 与世界笔刷相交 {hazard_hits} 处")
                # 危险带尺寸与伤害参数
                if hazard_ent.get("damage") != "4" or hazard_ent.get("damagetype") != "1048576":
                    errors.append("毒气伤害参数不符")
                if hazard_ent.get("nodmgforce") != "1" or hazard_ent.get("damagemodel") != "0":
                    errors.append("毒气击退/伤害模型参数不符")

        # 奖励模板坐标单列核对（隐藏模板也参与支撑/净空检查，已含在 supply_rows）
        reward_pts = []
        for i in range(1, 5):
            e = ents.get(f"metro_mech_reward_{i}")
            o = parse_vec(e.get("origin")) if e is not None else None
            reward_pts.append([round(v, 2) for v in o] if o else None)

        # VScript 文件存在 + 三图哈希
        if not nut_path.exists():
            errors.append("缺少 VScript: " + str(nut_path))
            nut_hash = None
        else:
            nut_bytes = nut_path.read_bytes()
            nut_hash = hashlib.sha256(nut_bytes).hexdigest()
            nut_hashes[name] = nut_hash
            for kw in (b"R661_MetroThink", b"ForcePanicEvent", b"ForceSpawn", b"metro_mech_zone"):
                if kw not in nut_bytes:
                    errors.append("metro_gameplay.nut 缺少关键字 " + kw.decode())

        maps_out[name] = {
            "passed": not errors,
            "errors": errors,
            "supply_count": len(supply_rows),
            "supply_support_bad": bad_support,
            "supply_clearance_bad": bad_clear,
            "supply_details": supply_report,
            "zone_origin": [round(v, 2) for v in zone_o] if zone_o else None,
            "zone_support_gap_u": zone_gap,
            "zone_blocking_hits": zone_hits,
            "hazard_volume": hazard_vol,
            "hazard_solid_overlaps": hazard_hits,
            "reward_template_points": reward_pts,
            "vscripts_ok": vscripts_ok,
            "template_ok": tpl_ok,
            "maker_ok": maker_ok,
            "nut_sha256": nut_hash,
        }
        all_err += len(errors)
        print(f"[R661-PROBE] {name}: supplies={len(supply_rows)} bad_support={bad_support} bad_clear={bad_clear} "
              f"zone_gap={zone_gap} zone_hits={zone_hits} hazard_hits={hazard_hits} errors={len(errors)} passed={not errors}")
        for e in errors[:8]:
            print("  -", e)
    # 三图 VScript 必须逐字节一致（staging 同名资产冲突校验前提）
    if len(nut_hashes) == 3 and len(set(nut_hashes.values())) != 1:
        all_err += 1
        maps_out["_cross"] = {"passed": False, "errors": ["三图 metro_gameplay.nut 哈希不一致"]}
        print("❌ 三图 metro_gameplay.nut 哈希不一致")
    out = {
        "round": "R661",
        "probe": "r661_metro_gameplay_probe",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "passed": all_err == 0,
        "totalErrors": all_err,
        "maps": maps_out,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {args.out} passed={out['passed']} totalErrors={all_err}")
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())