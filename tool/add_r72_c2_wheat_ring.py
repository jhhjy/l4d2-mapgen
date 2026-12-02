# -*- coding: utf-8 -*-
"""第72轮：给 wheat_c2 出生点外围补一圈麦子和干草。

只改 wheat_c2.vmf，不动 c1/c3；新增静态道具全部落在 z=523 的田面，
中央 420 单位出生净空保留，避免挡住玩家第一步。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")
VRAD = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vrad.exe")
MAP_NAME = "wheat_c2"
TMP = ROOT / "reports" / "compile_test" / "r72_c2_wheat_ring"

# 模型变体沿用 c2 已有的麦子模型，避免引入新资产。
WHEAT_MODELS = [
    "models/props_foliage/wheat_field_s01.mdl",
    "models/props_foliage/wheat_field_s01_v2.mdl",
    "models/props_foliage/wheat_field_s01_v3.mdl",
    "models/props_foliage/wheat_field_s01_v4.mdl",
]
HAY_MODEL = "models/props_unique/haybails_single.mdl"

# (x, y, yaw, 模型下标)；z 统一 523，和 c2 现有麦子/干草一致。
WHEAT_POINTS = [
    (6500, 5850, 18, 1),
    (6600, 5800, 72, 2),
    (6700, 5700, 135, 3),
    (6750, 5550, 210, 0),
    (6600, 5400, 285, 1),
    (6450, 5300, 342, 2),
    (6800, 6000, 96, 3),
    (6900, 5900, 165, 0),
    (7000, 5800, 228, 1),
    (5700, 5700, 12, 2),
    (5750, 5550, 63, 3),
    (5900, 5400, 122, 0),
    (6000, 5300, 187, 1),
    (5600, 5900, 248, 2),
    (5500, 5800, 306, 3),
    (5400, 5700, 355, 0),
    (5900, 6500, 24, 1),
    (6050, 6600, 79, 2),
    (6350, 6600, 141, 3),
    (6500, 6450, 203, 0),
]
HAY_POINTS = [
    (5800, 6000, 15),
    (6800, 6000, 80),
    (6100, 5550, 145),
]


def static_entity(ent_id: int, model: str, x: int, y: int, z: int, yaw: int) -> str:
    """生成一个完整 prop_static 实体块；字段顺序沿用 c2 现有麦子。"""
    return f'''entity
{{
	"id" "{ent_id}"
	"classname" "prop_static"
	"model" "{model}"
	"origin" "{x:.2f} {y:.2f} {z:.2f}"
	"angles" "0.00 {yaw:.2f} 0.00"
	"skin" "0"
	"solid" "0"
	"disableshadows" "1"
	"fadescale" "1"
	"fademindist" "0"
	"fademaxdist" "0"
}}
'''


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    src_vmf = CAMPAIGN / f"{MAP_NAME}.vmf"
    src_bsp = CAMPAIGN / f"{MAP_NAME}.bsp"
    backup = MAPS / "r72_c2_before"
    backup.mkdir(exist_ok=True)
    shutil.copy2(src_vmf, backup / "wheat_c2.vmf")
    shutil.copy2(src_bsp, backup / "wheat_c2.bsp")
    pack = MAPS / "wheat_campaign.vpk"
    if pack.exists():
        shutil.copy2(pack, backup / "wheat_campaign.vpk")

    text = src_vmf.read_text(encoding="utf-8", errors="ignore")
    marker = "\ncameras\n{"
    if marker not in text:
        raise RuntimeError("找不到 cameras 块，不能安全插入新增道具")

    blocks = []
    next_id = 930000
    for x, y, yaw, idx in WHEAT_POINTS:
        blocks.append(static_entity(next_id, WHEAT_MODELS[idx], x, y, 523, yaw))
        next_id += 1
    for x, y, yaw in HAY_POINTS:
        blocks.append(static_entity(next_id, HAY_MODEL, x, y, 523, yaw))
        next_id += 1

    text = text.replace(marker, "\n" + "".join(blocks) + marker, 1)
    src_vmf.write_text(text, encoding="utf-8")
    print(f"added {len(blocks)} static props, ids {930000}-{next_id - 1}")

    # 复制到临时目录后只重编静态道具，避免整图几何重算。
    temp_vmf = TMP / f"{MAP_NAME}.vmf"
    temp_bsp = TMP / f"{MAP_NAME}.bsp"
    shutil.copy2(src_vmf, temp_vmf)
    shutil.copy2(backup / "wheat_c2.bsp", temp_bsp)

    p = subprocess.run(
        [str(VBSP), "-onlyprops", "-game", str(GAME), str(temp_vmf)],
        cwd=str(VBSP.parent), capture_output=True, text=True,
        encoding="utf-8", errors="ignore",
    )
    (TMP / "vbsp_onlyprops.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    print("vbsp return", p.returncode)
    for line in (p.stdout + p.stderr).splitlines():
        if "Error" in line or "error" in line or "Warning" in line:
            print(line)

    p = subprocess.run(
        [str(VRAD), "-game", str(GAME), str(temp_bsp)],
        cwd=str(VRAD.parent), capture_output=True, text=True,
        encoding="utf-8", errors="ignore",
    )
    (TMP / "vrad.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    print("vrad return", p.returncode)
    for line in (p.stdout + p.stderr).splitlines():
        if "Error" in line or "error" in line or "Warning" in line:
            print(line)

    if not temp_bsp.exists():
        raise RuntimeError("vbsp/vrad 没有输出临时 BSP")
    shutil.copy2(temp_bsp, src_bsp)
    shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP_NAME}.bsp")
    print(f"installed {MAP_NAME}.bsp {temp_bsp.stat().st_size} B")


if __name__ == "__main__":
    main()
