# -*- coding: utf-8 -*-
"""R88：彻底拆除迷宫 c2 的屏幕贴图雨。

只改实体 lump，不重新编译 BSP，避免把 367 个笔刷实体误写进去：
- 删 env_screenoverlay（rain_screen）；
- 删 logic_auto 里所有 StartOverlays / rain_screen 输出；
- 删雨声 ambient_generic；
- VMF 同步删掉，防止以后重新编译又回来。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
MAPS = ("maze_c2",)


def clean_vmf(path: Path) -> dict:
    vmf = VMF.parse(path)
    removed = {"screen": 0, "sound": 0, "outputs": 0}
    for ent in list(vmf.entities):
        if ent["classname"] == "env_screenoverlay":
            vmf.entities.remove(ent)
            removed["screen"] += 1
        elif ent["classname"] == "ambient_generic" and "rain" in ent.get("message", "").lower():
            vmf.entities.remove(ent)
            removed["sound"] += 1
        elif ent["classname"] == "logic_auto":
            for out in list(ent.outputs):
                if out.output == "StartOverlays" or out.target == "rain_screen":
                    ent.outputs.remove(out)
                    removed["outputs"] += 1
    path.write_text(vmf.export(inc_version=False), encoding="cp1251")
    return removed


def clean_bsp(path: Path) -> dict:
    bsp = BSP(str(path))
    removed = {"screen": 0, "sound": 0, "outputs": 0}
    for ent in list(bsp.ents.entities):
        if ent["classname"] == "env_screenoverlay":
            bsp.ents.entities.remove(ent)
            removed["screen"] += 1
        elif ent["classname"] == "ambient_generic" and "rain" in ent.get("message", "").lower():
            bsp.ents.entities.remove(ent)
            removed["sound"] += 1
        elif ent["classname"] == "logic_auto":
            for out in list(ent.outputs):
                if out.output == "StartOverlays" or out.target == "rain_screen":
                    ent.outputs.remove(out)
                    removed["outputs"] += 1
    bsp.save()
    return removed


def main() -> None:
    backup = ROOT / "maps" / "r88_weather_before" / "maze"
    backup.mkdir(parents=True, exist_ok=True)
    report = {}
    for name in MAPS:
        vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
        bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
        for suffix, src in ((".vmf", vmf_path), (".bsp", bsp_path)):
            dst = backup / f"{name}{suffix}"
            if not dst.exists():
                shutil.copy2(src, dst)
        vmf_removed = clean_vmf(vmf_path)
        bsp_removed = clean_bsp(bsp_path)
        shutil.copy2(bsp_path, GAME / "maps" / f"{name}.bsp")
        report[name] = {"vmf": vmf_removed, "bsp": bsp_removed,
                        "size": bsp_path.stat().st_size}
        print(name, report[name], flush=True)
    (ROOT / "reports" / "compile_test" / "r88_no_screen_rain.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
