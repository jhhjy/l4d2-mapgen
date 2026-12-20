# -*- coding: utf-8 -*-
"""r575_recenter_plan216.py —— 把 R564 的 36 站 × 6 向（216 机位）plan 平移到当前塔心。

背景：R564 的 plan_r564_b1.json 以旧塔心 x=-3904、groundZ=447 生成；R572 起主塔
cityTowerPlaced = (-3404.409, -3370, gz=483)。直接拍会让塔内所有机位错位 500u 贴墙，
因此统一平移 (dx, dz)，yaw/pitch/fov 不变（相机相对塔的姿态不变）。

用法：
  python tool/r575_recenter_plan216.py --base-plan <旧 plan> --stats <当前 .gen.stats.json>
      --map city_c3 --out <新 plan.json>
"""
from __future__ import annotations

import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-plan", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--map", default="city_c3")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    base = json.load(open(a.base_plan, encoding="utf-8"))
    meta = base.get("meta") or {}
    old_cx, old_cy = meta.get("center", [-3904.0, -3370.0])
    old_gz = float(meta.get("groundZ", 447.0))

    st = json.load(open(a.stats, encoding="utf-8"))
    placed = st.get("cityTowerPlaced") or {}
    new_cx, new_cy = float(placed["x"]), float(placed["y"])
    new_gz = float(placed["gz"])
    dx = new_cx - float(old_cx)
    dy = new_cy - float(old_cy)
    dz = new_gz - old_gz
    print("旧中心=(%.1f, %.1f, %.1f) 新中心=(%.1f, %.1f, %.1f) 平移=(%.2f, %.2f, %.2f)" % (
        old_cx, old_cy, old_gz, new_cx, new_cy, new_gz, dx, dy, dz))

    out = {"meta": dict(meta), "cameras": []}
    out["meta"].update({
        "map": a.map,
        "points": meta.get("points", 36),
        "dirs": meta.get("dirs", 6),
        "center": [round(new_cx, 1), round(new_cy, 1)],
        "groundZ": new_gz,
        "recenter_from": {"center": [old_cx, old_cy], "groundZ": old_gz, "dx": round(dx, 2), "dy": round(dy, 2), "dz": round(dz, 2)},
        "note": "R575 216 机位：按当前塔心平移后的 36 站×6 向计划（yaw/pitch/fov 不变）",
    })
    for c in base["cameras"]:
        o = c["origin"]
        nc = dict(c)
        nc["origin"] = [round(o[0] + dx, 1), round(o[1] + dy, 1), round(o[2] + dz, 1)]
        out["cameras"].append(nc)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("写出 %s：%d 机位" % (a.out, len(out["cameras"])))


if __name__ == "__main__":
    main()