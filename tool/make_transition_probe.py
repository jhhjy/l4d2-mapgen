# -*- coding: utf-8 -*-
"""第73轮：麦田 c1->c2 换关探针。

复制正式 wheat_c1.vmf 和 BSP 到临时目录，在临时 VMF 里插入：
- point_servercommand：接收 Command 输入；
- logic_auto：OnMapSpawn 执行 changelevel wheat_c2。

vbsp -onlyents 只更新实体，不改正式地图；进入临时地图观察是否能换到 c2。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")
TMP = ROOT / "reports" / "compile_test" / "r73_transition"
SRC_VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
SRC_BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
MAP_NAME = "wheat_transition2"

ENTITIES = '''
entity
{
	"classname" "point_servercommand"
	"targetname" "r73_transition_cmd"
	"origin" "0 0 0"
}
entity
{
	"classname" "logic_auto"
	"targetname" "r73_transition_logic"
	"origin" "0 0 0"
	connections
	{
		"OnMapSpawn" "r73_transition_cmd,Command,changelevel wheat_c3,0,-1"
	}
}
'''


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    probe_vmf = TMP / f"{MAP_NAME}.vmf"
    probe_bsp = TMP / f"{MAP_NAME}.bsp"
    shutil.copy2(SRC_VMF, probe_vmf)
    shutil.copy2(SRC_BSP, probe_bsp)

    text = probe_vmf.read_text(encoding="utf-8", errors="ignore")
    marker = "\ncameras\n{"
    if marker not in text:
        raise RuntimeError("找不到 cameras 块，不能安全插入换关探针")
    text = text.replace(marker, "\n" + ENTITIES + marker, 1)
    probe_vmf.write_text(text, encoding="utf-8")

    proc = subprocess.run(
        [str(VBSP), "-onlyents", "-game", str(GAME), str(probe_vmf.resolve())],
        cwd=str(VBSP.parent), capture_output=True, text=True,
        encoding="utf-8", errors="ignore",
    )
    (TMP / "vbsp_onlyents.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    print("vbsp return", proc.returncode)
    for line in (proc.stdout + proc.stderr).splitlines():
        if "Error" in line or "error" in line:
            print(line)

    if not probe_bsp.exists():
        raise RuntimeError("vbsp -onlyents 没有输出临时 BSP")
    shutil.copy2(probe_bsp, GAME / "maps" / f"{MAP_NAME}.bsp")
    print(f"temp_map={GAME / 'maps' / f'{MAP_NAME}.bsp'} size={probe_bsp.stat().st_size}")


if __name__ == "__main__":
    main()
