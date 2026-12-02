# -*- coding: utf-8 -*-
"""把更新后的麦田模型重新打进 overgrowth_assets.vpk。

只替换 models/props_foliage/wheat_field_s01.{mdl,vvd,dx90.vtx}，
贴图和杂草模型保持原样；先完整解包再重建，避免 vpk 追加导致体积膨胀。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
VPK_EXE = GAME / "bin" / "vpk.exe"
SRC = L4D / "models" / "props_foliage"
MAT = L4D / "materials" / "models" / "props_foliage"
WORK = MAPS / "_repack_overgrowth_assets"
OUT = MAPS / "overgrowth_assets.vpk"


def run(args, cwd):
    p = subprocess.run([str(VPK_EXE), *args], cwd=str(cwd), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk {' '.join(args)}: {p.stdout[-1200:]} {p.stderr[-1200:]}")
    return p.stdout


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    listing = run(["l", str(OUT)], ROOT)
    entries = [ln.strip() for ln in listing.splitlines()
               if "/" in ln and not ln.startswith("CDynamic") and ln.strip()]
    for entry in entries:
        (WORK / entry).parent.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(entries), 80):
        run(["x", str(OUT), *entries[i:i + 80]], WORK)
    for base in ("wheat_field_s01", "wheat_field_s01_v2", "wheat_field_s01_v3", "wheat_field_s01_v4"):
        for ext in (".mdl", ".vvd", ".dx90.vtx"):
            src = SRC / f"{base}{ext}"
            if not src.exists():
                raise RuntimeError(f"缺少 {src}")
            shutil.copy2(src, WORK / "models" / "props_foliage" / f"{base}{ext}")
    vmt = MAT / "wheatfield01.vmt"
    if not vmt.exists():
        raise RuntimeError(f"缺少 {vmt}")
    shutil.copy2(vmt, WORK / "materials" / "models" / "props_foliage" / "wheatfield01.vmt")
    # 第60轮：如果存在苍白麦秆覆盖材质，优先用覆盖版 VMT + VTF
    override = ROOT / "tool" / "generated" / "r60" / "assets" / "materials" / "models" / "props_foliage"
    if (override / "wheatfield01.vmt").exists():
        for fn in ("wheatfield01.vmt", "wheatfield01.vtf"):
            src_over = override / fn
            if not src_over.exists():
                raise RuntimeError(f"缺少覆盖材质 {src_over}")
            shutil.copy2(src_over, WORK / "materials" / "models" / "props_foliage" / fn)
        print("使用第60轮苍白麦秆覆盖材质")
    # 第61轮：自定义苍白尘霾天空盒六面
    sky = ROOT / "tool" / "generated" / "r61_sky" / "materials" / "skybox"
    if sky.exists():
        dst_sky = WORK / "materials" / "skybox"
        dst_sky.mkdir(parents=True, exist_ok=True)
        sky_files = [p for p in sky.iterdir() if p.suffix.lower() in {".vmt", ".vtf"}]
        for item in sky_files:
            shutil.copy2(item, dst_sky / item.name)
        print(f"使用第61轮自定义天空盒：{len(sky_files)} 个文件")
    run(["."], WORK)
    packed = WORK / "..vpk"
    if not packed.exists():
        packed = WORK.parent / f"{WORK.name}.vpk"
    if not packed.exists():
        raise RuntimeError("vpk 未生成")
    shutil.copy2(packed, OUT)
    print(f"overgrowth_assets.vpk: {OUT.stat().st_size} B, entries={len(entries)}")


if __name__ == "__main__":
    main()
