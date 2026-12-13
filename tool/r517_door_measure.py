# -*- coding: utf-8 -*-
# R517 腿I：门洞/墙体尺寸锁定与单位换算（只读 VMF 几何，结果写 JSON）
import json
from pathlib import Path

U2M = 0.0254  # 1 u = 1 inch = 0.0254 m
PLAYER_H = 72.0  # 玩家站高 u

# 起点安全室南墙洞口（VMF 世界刷子实测 bbox）
start = {
    "gap_x0": 2269.17, "gap_x1": 2381.17,
    "gap_y0": -738.71, "gap_y1": -722.71,
    "floor_z": 1276.0, "lintel_z": 1404.0, "ceiling_z": 1484.0,
}
# 救援室南墙洞口（VMF 世界刷子实测 bbox）
rescue = {
    "gap_x0": -2634.75, "gap_x1": -2522.75,
    "gap_y0": -764.14, "gap_y1": -748.14,
    "floor_z": 1276.0, "lintel_z": 1404.0, "ceiling_z": 1484.0,
}


def measure(box):
    width_u = round(box["gap_x1"] - box["gap_x0"], 2)
    height_u = round(box["lintel_z"] - box["floor_z"], 2)
    wall_t_u = 16.0  # 四面墙实测均为 16 u
    return {
        "净宽_u": width_u, "净宽_m": round(width_u * U2M, 4),
        "净高_u": height_u, "净高_m": round(height_u * U2M, 4),
        "墙厚_u": wall_t_u, "墙厚_m": round(wall_t_u * U2M, 4),
        "净宽_比站高": round(width_u / PLAYER_H, 4),
        "净高_比站高": round(height_u / PLAYER_H, 4),
        "墙厚_比站高": round(wall_t_u / PLAYER_H, 4),
        # 门槛：室内地坪 z1276；门外南填块 1840 顶面 z1300（brush 推算，待实机复核）
        "门槛抬升_u(brush推算)": 24.0,
        "门槛抬升_m(brush推算)": round(24.0 * U2M, 4),
    }


result = {
    "unit": "1 u = 0.0254 m; 玩家站高 72 u; StepHeight 24 u",
    "start_safe_room": measure(start),
    "rescue_room": measure(rescue),
    "note": "门槛抬升由世界刷子 bbox 推算（填块1840顶面z1300 vs 室内z1276），未做实机/NAV 复核；"
            "两洞均无独立门套/门框刷，仅墙垛+过梁。",
}
P = Path(r"D:\L4D2_Work\_r517\observe\saferoom_door\door_measure.json")
P.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
