# -*- coding: utf-8 -*-
"""第74轮：补齐麦田 campaign 缺失的换关 landmark。

FGD 明确要求 trigger_changelevel 的 landmark 在两张地图里都要有
同名 info_landmark。当前 c1 缺 wheat_c2_start，c2 缺 wheat_c3_start；
本轮只补实体，不改几何、不重烘焙光照。

换关小触发器中心：3146.41 1441.52 519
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
TMP = ROOT / "reports" / "compile_test" / "r74_landmarks"
BACKUP = MAPS / "r74_landmark_before"

JOBS = {
    "wheat_c1": ("wheat_c2_start", "3146.41 1441.52 519"),
    "wheat_c2": ("wheat_c3_start", "3146.41 1441.52 519"),
}


def entity(name: str, origin: str, ent_id: int) -> str:
    """生成 info_landmark 实体块。"""
    return f'''entity
{{
	"id" "{ent_id}"
	"classname" "info_landmark"
	"targetname" "{name}"
	"origin" "{origin}"
}}
'''


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    for map_name, (target, origin) in JOBS.items():
        src_vmf = CAMPAIGN / f"{map_name}.vmf"
        src_bsp = CAMPAIGN / f"{map_name}.bsp"
        backup_vmf = BACKUP / f"{map_name}.vmf"
        backup_bsp = BACKUP / f"{map_name}.bsp"
        if not backup_vmf.exists():
            shutil.copy2(src_vmf, backup_vmf)
        if not backup_bsp.exists():
            shutil.copy2(src_bsp, backup_bsp)

        text = src_vmf.read_text(encoding="utf-8", errors="ignore")
        if f'"targetname" "{target}"' in text:
            print(f"{map_name}: {target} already exists, skip")
            continue
        marker = "\ncameras\n{"
        if marker not in text:
            raise RuntimeError(f"{map_name}: 找不到 cameras 块")
        block = entity(target, origin, 940000 + len(text) % 1000)
        text = text.replace(marker, "\n" + block + marker, 1)
        src_vmf.write_text(text, encoding="utf-8")

        temp_vmf = TMP / f"{map_name}.vmf"
        temp_bsp = TMP / f"{map_name}.bsp"
        shutil.copy2(src_vmf, temp_vmf)
        shutil.copy2(src_bsp, temp_bsp)
        proc = subprocess.run(
            [str(VBSP), "-onlyents", "-game", str(GAME), str(temp_vmf.resolve())],
            cwd=str(VBSP.parent), capture_output=True, text=True,
            encoding="utf-8", errors="ignore",
        )
        (TMP / f"{map_name}_onlyents.log").write_text(
            proc.stdout + "\n" + proc.stderr, encoding="utf-8"
        )
        print(f"{map_name}: vbsp={proc.returncode} target={target}")
        for line in (proc.stdout + proc.stderr).splitlines():
            if "Error" in line or "error" in line:
                print(line)
        if not temp_bsp.exists():
            raise RuntimeError(f"{map_name}: vbsp 没有输出 BSP")
        shutil.copy2(temp_bsp, src_bsp)
        shutil.copy2(temp_bsp, GAME / "maps" / f"{map_name}.bsp")
        print(f"{map_name}: installed {temp_bsp.stat().st_size} B")


if __name__ == "__main__":
    main()
