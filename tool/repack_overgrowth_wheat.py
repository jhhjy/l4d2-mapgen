# -*- coding: utf-8 -*-
"""R87：把压暗后的麦田 VMT/VTF 写回 overgrowth_assets.vpk。

实测小麦包/天空包里的同名材质会被 overgrowth_assets.vpk 盖掉，
所以直接在模型所属资源包里替换，保证麦田模型真正读到新贴图。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")


def main() -> None:
    source = MAPS / "overgrowth_assets.vpk"
    work = MAPS / "_repack_overgrowth_assets"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    pack = VPK(source)
    old_entries = list(pack.filenames())
    pack.extract_all(str(work))

    dst = work / "materials" / "models" / "props_foliage"
    dst.mkdir(parents=True, exist_ok=True)
    src = GAME / "materials" / "models" / "props_foliage"
    for name in ("wheatfield01.vmt", "wheatfield01.vtf"):
        shutil.copy2(src / name, dst / name)
        print("overgrowth wheat:", name)

    p = subprocess.run([str(VPK_EXE), "."], cwd=str(work), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk failed: {p.stdout[-800:]} {p.stderr[-800:]}")
    packed = work / "..vpk"
    shutil.copy2(packed, source)
    print(f"overgrowth vpk={source.stat().st_size} entries={len(old_entries)}")


if __name__ == "__main__":
    main()
