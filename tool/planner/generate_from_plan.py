#!/usr/bin/env python3
"""按官图/三方图参数表生成 L4D2 VMF 模块。

用法：
  python tool/planner/generate_from_plan.py \
      --params tool/planner/official_params.json \
      --plan tool/planner/town_plan.json \
      --out tool/planner/out

只输出结构化模块，不输出大段 VMF 坐标文本。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import Entity, VMF

WALL_MAT = "concrete/cinderwall02"
FLOOR_MAT = "concrete/concrete_floor_01"
ROOF_MAT = "concrete/roof_flat"
DOOR_MAT = "tools/toolsnodraw"


def vmf_new() -> VMF:
    vmf = VMF()
    vmf.spawn["classname"] = "worldspawn"
    vmf.spawn["skyname"] = "sky_l4d_c2m1_hdr"
    return vmf


def box(vmf: VMF, lo: Vec, hi: Vec, mat: str) -> None:
    face = vmf.make_prism(lo, hi, mat)
    vmf.add_brush(face)


def brush_entity(vmf: VMF, classname: str, solids: list) -> Entity:
    ent = Entity(vmf, {"classname": classname}, solids=solids)
    vmf.add_ent(ent)
    return ent


def solid_box(vmf: VMF, lo: Vec, hi: Vec, mat: str):
    return vmf.make_prism(lo, hi, mat).solid


def wall_with_door(vmf: VMF, x0: float, y0: float, x1: float, y1: float, z0: float, z1: float, door_w: float, door_h: float) -> None:
    """矩形墙，沿长轴中间留门洞。"""
    if x1 - x0 >= y1 - y0:
        cx = (x0 + x1) / 2
        box(vmf, Vec(x0, y0, z0), Vec(cx - door_w / 2, y1, z1), WALL_MAT)
        box(vmf, Vec(cx + door_w / 2, y0, z0), Vec(x1, y1, z1), WALL_MAT)
        box(vmf, Vec(cx - door_w / 2, y0, z0 + door_h), Vec(cx + door_w / 2, y1, z1), WALL_MAT)
    else:
        cy = (y0 + y1) / 2
        box(vmf, Vec(x0, y0, z0), Vec(x1, cy - door_w / 2, z1), WALL_MAT)
        box(vmf, Vec(x0, cy + door_w / 2, z0), Vec(x1, y1, z1), WALL_MAT)
        box(vmf, Vec(x0, cy - door_w / 2, z0 + door_h), Vec(x1, cy + door_w / 2, z1), WALL_MAT)


def add_stairs(
    vmf: VMF, x: float, y: float, z: float, floor_h: float, stair: dict
) -> None:
    width = stair["width"]
    rise = stair["rise"]
    run = stair["run"]
    steps = stair["steps_per_storey"]
    assert abs(steps * rise - floor_h) < 0.01, "楼梯总高必须等于层高"
    solids = []
    for i in range(steps):
        lo = Vec(x + 32, y + i * run, z + i * rise)
        hi = Vec(x + 32 + width, y + (i + 1) * run, z + (i + 1) * rise)
        solids.append(solid_box(vmf, lo, hi, FLOOR_MAT))
    brush_entity(vmf, "func_detail", solids)


def room_floor_with_stair_hole(
    vmf: VMF, x0: float, y0: float, x1: float, y1: float, z: float, stair: dict
) -> None:
    hw, hd = stair["stairwell"]
    hx0, hy0 = x0 + 40, y0 + 40
    hx1, hy1 = hx0 + hw, hy0 + hd
    t = 16
    for lo, hi in [
        ((x0, y0, z), (hx0, y1, z + t)),
        ((hx1, y0, z), (x1, y1, z + t)),
        ((hx0, y0, z), (hx1, hy0, z + t)),
        ((hx0, hy1, z), (hx1, y1, z + t)),
    ]:
        box(vmf, Vec(*lo), Vec(*hi), FLOOR_MAT)


def build_building(vmf: VMF, building: dict, origin: Vec, params: dict) -> None:
    fx, fy = building["footprint"]
    floors = building["floors"]
    stair = params["stair"]
    door = building["door"]
    floor_h = params["storey_height"]["value"]
    for f in range(floors):
        z = origin.z + f * floor_h
        x0, y0 = origin.x, origin.y
        x1, y1 = x0 + fx, y0 + fy
        room_floor_with_stair_hole(vmf, x0, y0, x1, y1, z, stair)
        # 四面外墙
        for lo, hi in [
            ((x0, y0, z + 16), (x1, y0 + 16, z + floor_h)),
            ((x0, y1 - 16, z + 16), (x1, y1, z + floor_h)),
            ((x0, y0, z + 16), (x0 + 16, y1, z + floor_h)),
            ((x1 - 16, y0, z + 16), (x1, y1, z + floor_h)),
        ]:
            box(vmf, Vec(*lo), Vec(*hi), WALL_MAT)
        # 内墙：X/Y 各一道，留门洞
        wall_with_door(vmf, x0, y0 + fy / 2 - 8, x1, y0 + fy / 2 + 8, z + 16, z + floor_h, door[0], door[1])
        wall_with_door(vmf, x0 + fx / 2 - 8, y0, x0 + fx / 2 + 8, y1, z + 16, z + floor_h, door[0], door[1])
        # 家具/掩体
        vmf.create_ent("prop_physics", model="models/props_interiors/desk_metal.mdl", origin=f"{x0 + 80:.0f} {y0 + 80:.0f} {z + 18:.0f}")
        vmf.create_ent("prop_physics", model="models/props_junk/wood_crate001a.mdl", origin=f"{x1 - 80:.0f} {y1 - 80:.0f} {z + 18:.0f}")
        # 灯
        vmf.create_ent(
            "light",
            origin=f"{origin.x + fx / 2:.2f} {origin.y + fy / 2:.2f} {z + floor_h - 40:.2f}",
            _light="230 220 190 120",
            _distance="520",
        )
        # 楼梯
        add_stairs(vmf, origin.x + 40, origin.y + 40, z, floor_h, stair)


def build_subway_module(path: Path, params: dict, kind: str) -> None:
    vmf = vmf_new()
    sub = params["subway"]
    if kind == "station_hall":
        w, d, h = sub["hall"]
        box(vmf, Vec(-w / 2, -d / 2, -16), Vec(w / 2, d / 2, 0), FLOOR_MAT)
        for lo, hi in [
            ((-w / 2, -d / 2, 0), (-w / 2 + 16, d / 2, h)),
            ((w / 2 - 16, -d / 2, 0), (w / 2, d / 2, h)),
            ((-w / 2, -d / 2, 0), (w / 2, -d / 2 + 16, h)),
            ((-w / 2, d / 2 - 16, 0), (w / 2, d / 2, h)),
        ]:
            box(vmf, Vec(*lo), Vec(*hi), WALL_MAT)
    elif kind == "platform":
        w = sub["platform"][0]
        d = sub["platform_width"]
        box(vmf, Vec(-w / 2, -d / 2, -16), Vec(w / 2, d / 2, 0), FLOOR_MAT)
    elif kind == "stair_module":
        w, d, h = sub["stair_module"]
        build_stairs = params["stair"]
        add_stairs(vmf, -w / 2, -d / 2, 0, h, build_stairs)
    vmf.export(path.open("w", encoding="utf8"))


def validate(plan: dict, params: dict) -> None:
    assert plan["buildings"], "至少一栋建筑"
    stair = params["stair"]
    for b in plan["buildings"]:
        fx, fy = b["footprint"]
        sw, sd = stair["stairwell"]
        assert fx >= sw + 80 and fy >= sd + 80, f"{b['id']} 放不下楼梯间"
        assert b["door"] == params["door"]["opening"], f"{b['id']} 门洞必须来自参数表"
        assert b["floors"] * stair["steps_per_storey"] * stair["rise"] == b["floors"] * params["storey_height"]["value"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--params", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    params = json.loads(Path(args.params).read_text(encoding="utf8"))
    plan = json.loads(Path(args.plan).read_text(encoding="utf8"))
    validate(plan, params)
    out = Path(args.out)
    (out / "instance").mkdir(parents=True, exist_ok=True)
    main_vmf = vmf_new()
    # 测试用地面/出生点/环境光，保证 VMF 可交给 VBSP 验证
    box(main_vmf, Vec(-3000, -3000, -16), Vec(3000, 3000, 0), FLOOR_MAT)
    sky = "Tools/toolsskybox"
    box(main_vmf, Vec(-3016, -3016, 2000), Vec(3016, 3016, 2032), sky)
    for lo, hi in [
        ((-3016, -3016, 0), (-3000, 3016, 2000)),
        ((3000, -3016, 0), (3016, 3016, 2000)),
        ((-3000, -3016, 0), (3000, -3000, 2000)),
        ((-3000, 3000, 0), (3000, 3016, 2000)),
    ]:
        box(main_vmf, Vec(*lo), Vec(*hi), sky)
    main_vmf.create_ent("info_player_start", origin="-1200 -1200 32", angles="0 90 0")
    main_vmf.create_ent("light_environment", origin="0 0 400", angles="0 0 0", pitch="-40", _light="255 245 225 300")
    main_vmf.create_ent("env_fog_controller", origin="0 0 0", fogenable="1", fogcolor="80 85 95")
    base = Vec(0, 0, 0)
    origins = []
    for i, b in enumerate(plan["buildings"]):
        o = base + Vec(i * 900, 0, 0)
        origins.append(o)
        build_building(main_vmf, b, o, params)
    # 屋顶桥：相邻建筑，跨度不超过参数上限
    max_span = params["roof_bridge"]["max_span"]
    for i in range(len(origins) - 1):
        a, b = plan["buildings"][i], plan["buildings"][i + 1]
        ax = origins[i].x + a["footprint"][0]
        bx = origins[i + 1].x
        span = bx - ax
        if span <= 0 or span > max_span:
            continue
        z = min(a["floors"], b["floors"]) * params["storey_height"]["value"] + 8
        width = params["roof_bridge"]["width"]
        box(main_vmf, Vec(ax, -width / 2, z), Vec(bx, width / 2, z + 12), FLOOR_MAT)
        for yy in (-width / 2, width / 2 - 8):
            box(main_vmf, Vec(ax, yy, z + 12), Vec(bx, yy + 8, z + 64), WALL_MAT)
    # 地铁模块用 func_instance 拼接
    main_vmf.create_ent("func_instance", file="instance/station_hall.vmf", origin="3000 -1800 0", fixup_style="0", targetname="station_hall")
    main_vmf.create_ent("func_instance", file="instance/platform.vmf", origin="3000 -600 0", fixup_style="0", targetname="platform")
    main_vmf.create_ent("func_instance", file="instance/stair_module.vmf", origin="3000 600 0", fixup_style="0", targetname="subway_stairs")
    main_vmf.export((out / "planner_main.vmf").open("w", encoding="utf8"))
    build_subway_module(out / "instance" / "station_hall.vmf", params, "station_hall")
    build_subway_module(out / "instance" / "platform.vmf", params, "platform")
    build_subway_module(out / "instance" / "stair_module.vmf", params, "stair_module")
    print("OK:", out / "planner_main.vmf")


if __name__ == "__main__":
    main()






