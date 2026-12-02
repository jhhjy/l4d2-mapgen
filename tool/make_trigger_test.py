# -*- coding: utf-8 -*-
"""第74轮：真实 trigger_changelevel 验证。

复制已经补好 wheat_c2_start landmark 的 wheat_c1，把玩家和四个
survivor position 临时挪进换关触发器内部，再只编实体启动。
若真实触发器生效，进入 wheat_trigger 后会换到 wheat_c2。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")
TMP = ROOT / "reports" / "compile_test" / "r74_trigger"
MAP_NAME = "wheat_trigger"

START_OLD = '"angles" "0 34.2 0"\n\t"classname" "info_player_start"\n\t"origin" "-7146.49 -7061.85 551"'
START_NEW = '"angles" "0 90 0"\n\t"classname" "info_player_start"\n\t"origin" "3340.00 1600.00 600"'

SURVIVOR_REPLACEMENTS = {
    '"origin" "-7236.49 -7121.85 551"': '"origin" "3340.00 1600.00 600"',
    '"origin" "-7056.49 -7121.85 551"': '"origin" "3340.00 1650.00 600"',
    '"origin" "-7236.49 -6991.85 551"': '"origin" "3300.00 1600.00 600"',
    '"origin" "-7056.49 -6991.85 551"': '"origin" "3300.00 1650.00 600"',
}


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    probe_vmf = TMP / f"{MAP_NAME}.vmf"
    probe_bsp = TMP / f"{MAP_NAME}.bsp"
    shutil.copy2(ROOT / "maps" / "campaign" / "wheat_c1.vmf", probe_vmf)
    shutil.copy2(ROOT / "maps" / "campaign" / "wheat_c1.bsp", probe_bsp)

    text = probe_vmf.read_text(encoding="utf-8", errors="ignore")
    if START_OLD not in text:
        raise RuntimeError("找不到 c1 info_player_start 原始块")
    text = text.replace(START_OLD, START_NEW, 1)
    for old, new in SURVIVOR_REPLACEMENTS.items():
        if old not in text:
            raise RuntimeError(f"找不到 survivor position: {old}")
        text = text.replace(old, new, 1)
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
        raise RuntimeError("vbsp 没有输出临时 BSP")

    shutil.copy2(probe_bsp, GAME / "maps" / f"{MAP_NAME}.bsp")
    print(f"temp_map={GAME / 'maps' / f'{MAP_NAME}.bsp'} size={probe_bsp.stat().st_size}")


if __name__ == "__main__":
    main()
