# -*- coding: utf-8 -*-
"""第72轮：用临时相机地图拍麦田 c1 田面。

不修改正式 wheat_c1.vmf / wheat_c1.bsp：
1. 复制正式 VMF 和 vrad 后的 BSP 到 reports/compile_test/r72_wheat_view；
2. 在 VMF 的 cameras 块之前插入 point_viewcontrol_multiplayer + logic_auto；
3. 用 vbsp -onlyents 把相机实体写进临时 BSP，几何和光照沿用正式 BSP；
4. 把临时 BSP 复制到游戏 maps/wheat_view.bsp，直接启动拍摄。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")
TMP = ROOT / "reports" / "compile_test" / "r72_wheat_view"
SRC_VMF = ROOT / "maps" / "campaign" / "wheat_c1.vmf"
SRC_BSP = ROOT / "maps" / "campaign" / "wheat_c1.bsp"
MAP_NAME = "wheat_view"

# point_viewcontrol_multiplayer 的 origin 用旧麦田机位 (2872,4100,620)，
# angles 12 90 0 是之前记录过的田面朝向。
CAM_ORIGIN = "2872 4100 620"
CAM_ANGLES = "12 90 0"
CAM_TARGET = "wheat_view_cam"
CAM_FOCUS = "wheat_view_focus"
CAM_FOCUS_ORIGIN = "2872 4200 600"
# 同时把唯一 info_player_start 挪到田面上方，避免相机不生效时仍从旧安全屋出生。
PLAYER_ORIGIN = "2872 4100 620"
PLAYER_ANGLES = "0 90 0"

ENTITIES = f'''
entity
{{
	"classname" "info_target"
	"targetname" "{CAM_FOCUS}"
	"origin" "{CAM_FOCUS_ORIGIN}"
	"angles" "{CAM_ANGLES}"
}}
entity
{{
	"classname" "point_viewcontrol_multiplayer"
	"targetname" "{CAM_TARGET}"
	"target_entity" "{CAM_FOCUS}"
	"origin" "{CAM_ORIGIN}"
	"angles" "{CAM_ANGLES}"
	"fov" "90"
}}
entity
{{
	"classname" "logic_auto"
	"targetname" "wheat_view_logic"
	"origin" "0 0 0"
	connections
	{{
		"OnMapSpawn" "{CAM_TARGET},Enable,,0,-1"
	}}
}}
'''


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    probe_vmf = TMP / f"{MAP_NAME}.vmf"
    probe_bsp = TMP / f"{MAP_NAME}.bsp"
    shutil.copy2(SRC_VMF, probe_vmf)
    shutil.copy2(SRC_BSP, probe_bsp)

    text = probe_vmf.read_text(encoding="utf-8", errors="ignore")
    start_old_angle = '"angles" "0 34.2 0"\n\t"classname" "info_player_start"'
    start_old_origin = '"classname" "info_player_start"\n\t"origin" "-7146.49 -7061.85 551"'
    if start_old_angle not in text or start_old_origin not in text:
        raise RuntimeError("找不到麦田 info_player_start 的原始角度/原点，不能安全挪出生点")
    text = text.replace(
        start_old_angle,
        f'"angles" "{PLAYER_ANGLES}"\n\t"classname" "info_player_start"',
        1,
    )
    text = text.replace(
        start_old_origin,
        f'"classname" "info_player_start"\n\t"origin" "{PLAYER_ORIGIN}"',
        1,
    )
    marker = "\ncameras\n{"
    if marker not in text:
        raise RuntimeError("VMF 中找不到 cameras 块，不能安全插入实体")
    text = text.replace(marker, "\n" + ENTITIES + marker, 1)
    probe_vmf.write_text(text, encoding="utf-8")

    proc = subprocess.run(
        [str(VBSP), "-onlyents", "-game", str(GAME), str(probe_vmf)],
        cwd=str(VBSP.parent), capture_output=True, text=True,
        encoding="utf-8", errors="ignore",
    )
    log = TMP / "vbsp_onlyents.log"
    log.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    print(f"vbsp return={proc.returncode}")
    for line in (proc.stdout + proc.stderr).splitlines():
        if "Error" in line or "error" in line:
            print(line)

    if not probe_bsp.exists():
        raise RuntimeError("vbsp -onlyents 没有输出临时 BSP")

    # 只把临时相机地图放进游戏 maps，不碰 addon 包和正式地图。
    shutil.copy2(probe_bsp, GAME / "maps" / f"{MAP_NAME}.bsp")
    print(f"temp_map={GAME / 'maps' / f'{MAP_NAME}.bsp'} size={probe_bsp.stat().st_size}")
    print(f"log={log}")


if __name__ == "__main__":
    main()
