# -*- coding: utf-8 -*-
"""
R564-city 取景计划生成器（look-at 体系，非固定六向盲拍）。

输入：gen.stats.json（cityTower：center / groundZ / floors / elevatorStops）。
输出：216 相机计划 json（36 锚点 × 6 向），字段与 mk_chain36 注入器兼容。

设计要点：
  · 每个机位 = 视点 eye + 注视目标 look + 水平 FOV；由 eye/look 几何换算 yaw/pitch，
    不再用固定 f/l/b/r/u/d 盲拍；pvc 实体注入仍只接受 yaw/pitch，本脚本负责换算。
  · 覆盖类别：door 门 / window 窗 / interior 室内 / eave 楼檐 / exterior 外景 / roof 天台 / elevator 电梯。
  · 锚点全部用塔内相对坐标（rel，塔心为 0,0），世界坐标 = center + rel、groundZ + relZ。
  · 主向 f 为 look-at 注视方向；l/b/r 绕视点水平旋转；u/d 为俯仰。
  · 自动预筛在实拍后由 shot_score 像素口径执行（墙面/空洞/纯天空阈值见 gate.ps1）；
    本脚本只保证机位与注视方向合理，纯墙/纯天空帧由目检标注 FAIL 后重拍。

用法：
  python tool/lightprobe/make_plan_lookat.py --stats build/city_c1.gen.stats.json --out build/plan_lookat.json
"""
import argparse
import json
import math
import os

EYE_H = 64.0          # 室内视高（楼面 +64u）
F_MAIN = 95.0         # 主向水平 FOV
F_SIDE = 85.0         # 侧向 FOV


def yaw_pitch(eye, look):
    """由视点/注视点算引擎 yaw（度，0=+x，+y=90）与 pitch（度，抬头为正）。"""
    dx = look[0] - eye[0]
    dy = look[1] - eye[1]
    dz = look[2] - eye[2]
    yaw = math.degrees(math.atan2(dy, dx))
    horiz = math.hypot(dx, dy)
    pitch = math.degrees(math.atan2(dz, horiz))
    return yaw, pitch


def build_anchors(stats):
    """按楼层表/电梯停靠表生成 36 个锚点（rel 坐标）。
    每项：cat, tag, eye=[rx,ry,rz], look=[lx,ly,lz], fov, note。
    rz 为楼面 rel 标高；视高在落世界坐标时 +EYE_H。
    """
    tower = stats["cityTower"]
    floors = tower["floors"]
    fz = {f["id"]: f["z0"] for f in floors}
    anchors = []

    # ── 室内：F1–F8 各 1 机位，视点落外围象限，注视楼层中心/主题区 ──
    interior_quad = [
        ("int_f1", -300, -500, 0), ("int_f2", 579, 282, 288), ("int_f3", 579, 132, 432),
        ("int_f4", 579, -567, 576), ("int_f5", 579, 195, 720), ("int_f6", -171, 570, 864),
        ("int_f7", 179, 570, 1008), ("int_f8", 566, -255, 1152),
    ]
    for tag, qx, qy, qz in interior_quad:
        anchors.append({
            "cat": "interior", "tag": tag,
            "eye": [qx, qy, qz], "look": [0, 0, qz + 70], "fov": F_MAIN,
            "note": "楼层主题室内，注视中心家具/隔断区",
        })

    # ── 门：主入口外 / 大堂内看入口 / 候梯厅(8F) / 电梯厅门(3F) / 轿厢内门 ──
    anchors += [
        {"cat": "door", "tag": "door_entry_out", "eye": [0, -880, 0], "look": [0, -800, 140], "fov": F_MAIN, "note": "主入口外景"},
        {"cat": "door", "tag": "door_lobby_in", "eye": [0, -520, 0], "look": [0, -800, 120], "fov": F_MAIN, "note": "大堂内看主入口"},
        {"cat": "door", "tag": "door_hall_f8", "eye": [0, 240, 1152], "look": [0, 0, 1152], "fov": F_MAIN, "note": "8F 候梯厅看厅门"},
        {"cat": "door", "tag": "door_hall_f3", "eye": [0, 240, 432], "look": [0, 0, 432], "fov": F_MAIN, "note": "3F 候梯厅看厅门"},
        {"cat": "door", "tag": "door_cab", "eye": [0, -30, 0], "look": [0, 96, 0], "fov": F_MAIN, "note": "轿厢内看轿厢门"},
    ]

    # ── 窗：7F 空中大堂幕墙 + 8F 观景四向落地窗 ──
    anchors += [
        {"cat": "window", "tag": "win_f7_w", "eye": [-520, 0, 1008], "look": [-860, 0, 1008], "fov": F_MAIN, "note": "7F 西翼幕墙向外看城市"},
        {"cat": "window", "tag": "win_f8_w", "eye": [-520, 0, 1152], "look": [-860, 0, 1152], "fov": F_MAIN, "note": "8F 西观景窗向外"},
        {"cat": "window", "tag": "win_f8_e", "eye": [520, 0, 1152], "look": [860, 0, 1152], "fov": F_MAIN, "note": "8F 东观景窗向外"},
        {"cat": "window", "tag": "win_f8_s", "eye": [0, -520, 1152], "look": [0, -860, 1152], "fov": F_MAIN, "note": "8F 南观景窗向外"},
        {"cat": "window", "tag": "win_f8_n", "eye": [0, 520, 1152], "look": [0, 860, 1152], "fov": F_MAIN, "note": "8F 北观景窗向外"},
    ]

    # ── 楼檐：标准层腰线 / 裙楼檐口 / 塔冠女儿墙 ──
    anchors += [
        {"cat": "eave", "tag": "eave_belt_f4", "eye": [600, 0, 576], "look": [800, 0, 600], "fov": F_SIDE, "note": "标准层腰线/窗楣"},
        {"cat": "eave", "tag": "eave_plinth", "eye": [0, -760, 0], "look": [0, -800, 180], "fov": F_SIDE, "note": "裙楼雨棚/檐口"},
        {"cat": "eave", "tag": "eave_parapet", "eye": [600, 600, 2220], "look": [760, 760, 2220], "fov": F_SIDE, "note": "塔冠女儿墙压顶"},
    ]

    # ── 外景：街道峡谷四向朝塔 + 天台 360 两向 + 远景塔间 ──
    anchors += [
        {"cat": "exterior", "tag": "ext_e", "eye": [1000, 0, 0], "look": [0, 0, 700], "fov": F_MAIN, "note": "街道东侧仰视 T1"},
        {"cat": "exterior", "tag": "ext_w", "eye": [-1000, 0, 0], "look": [0, 0, 700], "fov": F_MAIN, "note": "街道西侧仰视 T1"},
        {"cat": "exterior", "tag": "ext_s", "eye": [0, -1000, 0], "look": [0, 0, 700], "fov": F_MAIN, "note": "街道南侧仰视 T1"},
        {"cat": "exterior", "tag": "ext_n", "eye": [0, 1000, 0], "look": [0, 0, 700], "fov": F_MAIN, "note": "街道北侧仰视 T1"},
        {"cat": "exterior", "tag": "ext_roof_se", "eye": [1000, 1000, 0], "look": [0, 0, 600], "fov": F_MAIN, "note": "远景塔间轮廓"},
        {"cat": "exterior", "tag": "ext_roof_ne", "eye": [-1000, 1000, 0], "look": [0, 0, 600], "fov": F_MAIN, "note": "远景塔间轮廓"},
        {"cat": "exterior", "tag": "ext_street", "eye": [400, -1000, 0], "look": [-400, 0, 400], "fov": F_MAIN, "note": "街道纵深"},
    ]

    # ── 天台：设备 + 城市背景两向 / 边缘朝城市两向 ──
    anchors += [
        {"cat": "roof", "tag": "roof_mach", "eye": [0, 260, 2220], "look": [0, 600, 2220], "fov": F_SIDE, "note": "天台设备区 + 城市背景"},
        {"cat": "roof", "tag": "roof_tank", "eye": [-480, 360, 2220], "look": [-700, 600, 2220], "fov": F_SIDE, "note": "水箱区 + 城市背景"},
        {"cat": "roof", "tag": "roof_edge_e", "eye": [700, 0, 2220], "look": [1000, 0, 2100], "fov": F_MAIN, "note": "天台东缘看城市天际线"},
        {"cat": "roof", "tag": "roof_edge_s", "eye": [0, -700, 2220], "look": [0, -1000, 2100], "fov": F_MAIN, "note": "天台南缘看城市天际线"},
    ]

    # ── 电梯：轿厢内 / 候梯厅 / 井道仰视 / 轿厢侧 ──
    anchors += [
        {"cat": "elevator", "tag": "elev_cab", "eye": [0, 0, 0], "look": [0, 96, 0], "fov": F_MAIN, "note": "轿厢内"},
        {"cat": "elevator", "tag": "elev_hall", "eye": [0, 180, 1152], "look": [0, 0, 1152], "fov": F_MAIN, "note": "候梯厅"},
        {"cat": "elevator", "tag": "elev_shaft", "eye": [0, 200, 0], "look": [0, 0, 1100], "fov": F_SIDE, "note": "井道仰视"},
        {"cat": "elevator", "tag": "elev_cab_side", "eye": [-30, 0, 0], "look": [-96, 0, 0], "fov": F_MAIN, "note": "轿厢侧壁扶手/面板"},
    ]
    return anchors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    stats = json.load(open(args.stats, encoding="utf-8-sig"))
    tower = stats["cityTower"]
    cx, cy = tower["center"]
    gz = tower["groundZ"]
    anchors = build_anchors(stats)

    DIRS = [("前", "f", 0.0, 0.0), ("左", "l", 90.0, 0.0), ("后", "b", 180.0, 0.0),
            ("右", "r", 270.0, 0.0), ("上", "u", 0.0, -30.0), ("下", "d", 0.0, 40.0)]

    cams = []
    no = 1
    for a in anchors:
        ex, ey, ez = a["eye"]
        lx, ly, lz = a["look"]
        eye_world = [cx + ex, cy + ey, gz + ez + EYE_H]
        look_world = [cx + lx, cy + ly, gz + lz]
        base_yaw, base_pitch = yaw_pitch(eye_world, look_world)
        for dname, dcode, yoff, poff in DIRS:
            if dcode == "f":
                yaw, pitch = base_yaw, base_pitch
            elif dcode == "u":
                yaw, pitch = base_yaw, base_pitch - 30.0
            elif dcode == "d":
                yaw, pitch = base_yaw, base_pitch + 40.0
            else:
                yaw, pitch = base_yaw + yoff, 0.0
            yaw = yaw % 360.0
            pvc = f"pvc_lk_{a['tag']}_{dcode}"
            cams.append({
                "pvc": pvc, "dim": "R564", "tag": a["tag"], "cat": a["cat"], "dir": dname,
                "origin": [round(eye_world[0], 1), round(eye_world[1], 1), round(eye_world[2], 1)],
                "look": [round(look_world[0], 1), round(look_world[1], 1), round(look_world[2], 1)],
                "fov": a["fov"], "pitch": round(pitch, 1), "yaw": round(yaw, 1),
                "angles": [round(pitch, 1), round(yaw, 1), 0.0], "global_no": no,
            })
            no += 1

    plan = {"meta": {"map": os.path.basename(args.stats).replace(".gen.stats.json", ""),
                     "points": len(anchors), "dirs": 6, "eye": EYE_H, "scheme": "look-at",
                     "center": [cx, cy], "groundZ": gz}, "cameras": cams}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    json.dump(plan, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 类别统计
    from collections import Counter
    cc = Counter(a["cat"] for a in anchors)
    print(f"生成 {len(anchors)} 锚点 × 6 向 = {len(cams)} 相机；类别 {dict(cc)} -> {args.out}")


if __name__ == "__main__":
    main()
