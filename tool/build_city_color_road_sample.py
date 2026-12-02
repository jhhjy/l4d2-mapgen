"""城市 c1 样板：补侧街网格 + 冷灰城市调色。
- 侧街只走 VMF 实测的建筑空隙，避免穿楼。
- 颜色只改大气/曝光/阴影，不碰已有光照贴图，随后统一重烘 vrad。
"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF, Keyvalues, Vec
from srctools.vmf import Side, Solid, UVAxis

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
BACKUP = ROOT / "maps" / "r80_colorroad_before"
ROAD_TOP = 596.5
ROAD_BOT = 573.5
CURB_TOP = 603.0
ROAD_W = 360.0
CURB_W = 16.0


def box(vmf: VMF, x0, y0, z0, x1, y1, z1, top_mat, side_mat, bottom_mat="TOOLS/TOOLSNODRAW", lm=32):
    """轴对齐长方体笔刷；顶/侧/底可分别给材质。

    注意：Source 的 brush side 三点顺序要求“从外侧看顺时针”，
    这里统一用 (p1, p3, p2) 反向绕序，否则 vbsp 会报
    “no visible sides on brush”并把世界包围盒写成 ±99999。
    """
    def side(p1, p2, p3, mat, ua, va):
        # 每个面显式指定 UV 轴；默认 vaxis=(0,0,-1) 对水平面与法线平行，
        # vrad 会报 “face vectors parallel to face normal”并烤出纯红/坏光照。
        return Side(vmf, [p1, p3, p2], mat=mat, lightmap=lm,
                    uaxis=UVAxis(*ua), vaxis=UVAxis(*va))

    sides = [
        side(Vec(x0, y0, z1), Vec(x1, y0, z1), Vec(x0, y1, z1), top_mat,
             (1, 0, 0), (0, -1, 0)),
        side(Vec(x0, y0, z0), Vec(x0, y1, z0), Vec(x1, y0, z0), bottom_mat,
             (1, 0, 0), (0, 1, 0)),
        side(Vec(x0, y0, z0), Vec(x0, y0, z1), Vec(x0, y1, z0), side_mat,
             (0, 1, 0), (0, 0, -1)),
        side(Vec(x1, y0, z0), Vec(x1, y1, z0), Vec(x1, y0, z1), side_mat,
             (0, -1, 0), (0, 0, -1)),
        side(Vec(x0, y0, z0), Vec(x1, y0, z0), Vec(x0, y0, z1), side_mat,
             (1, 0, 0), (0, 0, -1)),
        side(Vec(x0, y1, z0), Vec(x0, y1, z1), Vec(x1, y1, z0), side_mat,
             (-1, 0, 0), (0, 0, -1)),
    ]
    return Solid(vmf, sides=sides)


def add_street(vmf, vertical: bool, center: float, a: float, b: float, name: str):
    """vertical=True：沿 y 的南北街；否则沿 x 的东西街。"""
    # 原图世界包围盒到 ±4714；道路端点收进 ±4600，避免伸出地面边界掉进虚空。
    a, b = max(min(a, b), -4600), min(max(a, b), 4600)
    lo, hi = sorted((a, b))
    if vertical:
        x0, x1 = center - ROAD_W / 2, center + ROAD_W / 2
        y0, y1 = lo, hi
    else:
        x0, x1 = lo, hi
        y0, y1 = center - ROAD_W / 2, center + ROAD_W / 2
    vmf.add_brush(box(vmf, x0, y0, ROAD_BOT, x1, y1, ROAD_TOP, "coord2map/city_asphalt_plain", "concrete/blend_sidewalk_01"))
    # 两侧路缘
    if vertical:
        for cx in (x0 - CURB_W, x1):
            vmf.add_brush(box(vmf, cx, y0, ROAD_BOT, cx + CURB_W, y1, CURB_TOP, "concrete/blend_sidewalk_01", "concrete/blend_sidewalk_01", lm=16))
        # 中线虚线
        yy = y0 + 80
        while yy + 100 < y1:
            vmf.add_brush(box(vmf, center - 4, yy, ROAD_TOP + 0.1, center + 4, yy + 100, ROAD_TOP + 1.1,
                              "coord2map/lane_mark", "coord2map/lane_mark", lm=16))
            yy += 420
    else:
        for cy in (y0 - CURB_W, y1):
            vmf.add_brush(box(vmf, x0, cy, ROAD_BOT, x1, cy + CURB_W, CURB_TOP, "concrete/blend_sidewalk_01", "concrete/blend_sidewalk_01", lm=16))
        xx = x0 + 80
        while xx + 100 < x1:
            vmf.add_brush(box(vmf, xx, center - 4, ROAD_TOP + 0.1, xx + 100, center + 4, ROAD_TOP + 1.1,
                              "coord2map/lane_mark", "coord2map/lane_mark", lm=16))
            xx += 420
    print(f"street {name}: {'V' if vertical else 'H'} center={center} {lo:.0f}..{hi:.0f}")


def add_crosswalk(vmf, x, y, vertical: bool):
    """交叉口横道：沿侧街横向铺一块带白条的 overlay 材质。"""
    if vertical:
        vmf.add_brush(box(vmf, x - ROAD_W / 2, y - 70, ROAD_TOP + 0.1, x + ROAD_W / 2, y + 70, ROAD_TOP + 1.1,
                          "concrete/roadcrosswalk_overlay", "concrete/roadcrosswalk_overlay", lm=16))
    else:
        vmf.add_brush(box(vmf, x - 70, y - ROAD_W / 2, ROAD_TOP + 1.1, x + 70, y + ROAD_W / 2, ROAD_TOP + 4,
                          "concrete/roadcrosswalk_overlay", "concrete/roadcrosswalk_overlay", lm=16))


def main():
    BACKUP.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(MAP, BACKUP / f"skyscraper_c1_before_colorroad_{stamp}.vmf")
    bsp = MAP.with_suffix(".bsp")
    if bsp.exists():
        shutil.copy2(bsp, BACKUP / f"skyscraper_c1_before_colorroad_{stamp}.bsp")

    vmf = VMF.parse(Keyvalues.parse(MAP.read_text()))
    # 侧街来自俯视图空隙分析：避开建筑 bbox 后仍有三条长南北街和两条东西街。
    add_street(vmf, True, -3000, -4500, -800, "west_N")
    add_street(vmf, True, -500, -450, 2600, "mid_N")
    add_street(vmf, True, 2000, 900, 5000, "east_N")
    add_street(vmf, False, -3000, -4000, -1500, "west_E")
    add_street(vmf, False, 2500, -550, 5000, "north_E")

    # 主干斜路与侧街的主要交叉口加横道
    for x, y, vert in [(-3000, -3000, True), (-500, -500, True), (2000, 2000, True),
                       (2500, 2500, False)]:
        add_crosswalk(vmf, x, y, vert)

    # 冷灰城市调色：降天空/环境光、压高光、雾从褐灰改蓝灰。
    for ent in vmf.entities:
        cls = ent["classname"]
        if cls == "light_environment":
            ent["_light"] = "158 175 196 520"
            ent["_lightHDR"] = "158 175 196 520"
            ent["_ambient"] = "62 72 88 210"
            ent["_ambientHDR"] = "62 72 88 210"
        elif cls == "env_sun":
            ent["suncolor"] = "255 206 156"
            ent["size"] = "18"
        elif cls == "env_fog_controller":
            ent["fogcolor"] = "92 104 120"
            ent["fogcolor2"] = "92 104 120"
            ent["fogend"] = "4200"
            ent["fogstart"] = "450"
        elif cls == "shadow_control":
            ent["color"] = "104 110 122"
        elif cls == "logic_auto":
            for out in ent.outputs:
                if out.input == "SetAutoExposureMax":
                    out.params = "1.12"
                elif out.input == "SetAutoExposureMin":
                    out.params = "0.38"

    MAP.write_text(str(vmf.export()))
    print("written", MAP, "brushes", len(vmf.brushes))


if __name__ == "__main__":
    main()













