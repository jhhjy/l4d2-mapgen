# -*- coding: utf-8 -*-
# R517 腿I 安全门审计：VMF 实体盘点脚本（离线，只读，不改原载体）
# 用途：
#   1) 全图 classname 直方图；
#   2) 门相关实体（prop_door_rotating* / func_door_rotating / 含 door 的 model / info_changelevel）逐字段导出；
#   3) 世界刷子在起点安全屋区域附近的覆盖情况（判断有没有门框刷/墙/门洞）；
#   4) 零键控链（logic_auto / point_servercommand / connections）导出。
# 运行：py -3 r517_door_audit.py
import json
import sys
from pathlib import Path

from srctools.vmf import VMF

VMF_PATH = Path(r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf")
OUT_DIR = Path(r"D:\L4D2_Work\_r517\observe\saferoom_door")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 需要原样导出的字段（裁定47 八字段 + 补充渲染/碰撞字段）
FIELDS = [
    "classname", "origin", "angles", "targetname", "model",
    "spawnflags", "distance", "hardware", "skin", "speed", "wait",
    "rendermode", "rendercolor", "solidbsp", "disableshadows",
    "solid", "renderamt", "dmg", "blockLOS", "fademindist", "fadeoutdist",
]


def ent_bbox(ent):
    """返回实体自带刷子（solids）的整体 bbox：[minxyz, maxxyz]，无刷子返回 None。"""
    mins = [1e18, 1e18, 1e18]
    maxs = [-1e18, -1e18, -1e18]
    found = False
    for solid in getattr(ent, "solids", []) or []:
        lo, hi = solid.get_bbox()  # srctools: 返回 (mins, maxs) 两个 Vector
        for k in range(3):
            mins[k] = min(mins[k], lo[k])
            maxs[k] = max(maxs[k], hi[k])
        found = True
    if not found:
        return None
    return [[round(v, 3) for v in mins], [round(v, 3) for v in maxs]]


def export_ent(ent):
    """按 FIELDS 原样导出实体字典，缺失字段记 None；另附刷子 bbox 与 connections。"""
    row = {"id": ent.get("id")}
    for f in FIELDS:
        row[f] = ent.get(f)  # 缺键即 None，不编造
    row["brush_bbox"] = ent_bbox(ent)
    conns = {}
    for out in ent.outputs:
        conns.setdefault(out.output, []).append(
            {"target": out.target, "input": out.input,
             "param": out.params, "delay": out.delay, "once": out.only_once}
        )
    row["connections"] = conns
    return row


def main():
    vmf = VMF.parse(str(VMF_PATH))

    # 1) classname 直方图
    hist = {}
    for ent in vmf.entities:
        cn = ent["classname"]
        hist[cn] = hist.get(cn, 0) + 1

    # 2) 门相关实体：classname 含 door，或 model 含 door，或 info_changelevel
    door_rows = []
    changelevel_rows = []
    for ent in vmf.entities:
        cn = ent["classname"] or ""
        model = ent.get("model") or ""
        if "door" in cn.lower() or "door" in model.lower():
            door_rows.append(export_ent(ent))
        if cn == "info_changelevel":
            changelevel_rows.append(export_ent(ent))

    # 3) 零键控链相关实体
    chain_rows = []
    for ent in vmf.entities:
        cn = ent["classname"] or ""
        if cn in ("logic_auto", "point_servercommand", "logic_relay",
                  "point_viewcontrol", "info_player_start"):
            chain_rows.append(export_ent(ent))

    # 4) 世界刷子在起点安全屋 paint 盒附近的覆盖统计
    #    paint 盒（attr_checkpoint_room 实测）：x 2125.17..2525.17, y -738.71..-338.71, z 1276..1300
    room = {"xmin": 2125.17, "xmax": 2525.17, "ymin": -738.71, "ymax": -338.71,
            "zmin": 1276.0, "zmax": 1300.0}
    world = vmf.spawn
    near_solids = []
    for solid in getattr(world, "solids", []) or []:
        mn, mx = solid.get_bbox()  # srctools: (mins, maxs)
        # 与房间盒在 XY 上有交叠（Z 方向放宽到 ±256 u 看墙/门）
        if (mx[0] >= room["xmin"] - 64 and mn[0] <= room["xmax"] + 64 and
                mx[1] >= room["ymin"] - 64 and mn[1] <= room["ymax"] + 64 and
                mx[2] >= room["zmin"] - 256 and mn[2] <= room["zmax"] + 256):
            # 取首个面的材质（srctools Side.material），取不到留空
            try:
                mat0 = solid.sides[0].material
            except Exception:
                mat0 = None
            near_solids.append({
                "id": solid.id,
                "bbox": [[round(v, 2) for v in mn], [round(v, 2) for v in mx]],
                "mat": mat0,
            })

    result = {
        "vmf": str(VMF_PATH),
        "classname_histogram": dict(sorted(hist.items())),
        "door_entities": door_rows,
        "info_changelevel_entities": changelevel_rows,
        "keychain_entities": chain_rows,
        "world_solids_near_startroom": near_solids,
        "world_solid_near_count": len(near_solids),
    }

    out = OUT_DIR / "door_inventory.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # 控制台摘要
    print("== classname 直方图（门相关） ==")
    for cn, c in sorted(hist.items()):
        if "door" in cn.lower() or "changelevel" in cn.lower():
            print(f"  {cn}: {c}")
    print(f"\n门相关实体数: {len(door_rows)}; info_changelevel: {len(changelevel_rows)}")
    print(f"起点安全屋附近世界刷子数(±64xy/±256z): {len(near_solids)}")
    print(f"\n写出: {out}")


if __name__ == "__main__":
    sys.exit(main())
