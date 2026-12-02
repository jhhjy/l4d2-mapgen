# -*- coding: utf-8 -*-
"""第78轮剩余 6 图：海岛/麦田增量编译。

海岛和麦田的植被量太大：-StaticPropLighting 在海岛 c1 上超过 25 分钟
仍未结束，麦田 1,600 个道具只会更慢。因此这两套改用：
- -final：高质量天空/最终光照
- 不再打开 -StaticPropLighting / -StaticPropPolys
这样仍会保留高画质天空与已有 HDR/PVS，同时不让编译时间失控。

城市/地铁/迷宫仍使用完整三参数，已单独完成。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")
VRAD = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vrad.exe")
OUT = ROOT / "reports" / "compile_test" / "r78_rest"

NAMES = [
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]
EXPECTED_FILE = ROOT / "reports" / "compile_test" / "r78_build.json"


def vmf_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.vmf"
    return p if p.exists() else MAPS / f"{name}.vmf"


def bsp_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def run(args, cwd):
    return subprocess.run(
        [str(args[0]), *map(str, args[1:])],
        cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="ignore",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    names = [args.only] if args.only else NAMES
    expected = {
        r["map"]: r["new_props"]
        for r in json.loads(EXPECTED_FILE.read_text(encoding="utf-8"))
    }
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    for name in names:
        if name not in NAMES:
            raise SystemExit(f"unknown map {name}")
        work = OUT / name
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        temp_vmf = work / f"{name}.vmf"
        temp_bsp = work / f"{name}.bsp"
        shutil.copy2(vmf_path(name), temp_vmf)
        shutil.copy2(bsp_path(name), temp_bsp)

        vb_props = run([VBSP, "-onlyprops", "-game", GAME, temp_vmf], VBSP.parent)
        vb_ents = run([VBSP, "-onlyents", "-game", GAME, temp_vmf], VBSP.parent)
        (work / "vbsp_onlyprops.log").write_text(vb_props.stdout + "\n" + vb_props.stderr, encoding="utf-8")
        (work / "vbsp_onlyents.log").write_text(vb_ents.stdout + "\n" + vb_ents.stderr, encoding="utf-8")
        if vb_props.returncode != 0 or vb_ents.returncode != 0 or not temp_bsp.exists():
            results.append({
                "map": name, "status": "vbsp_failed",
                "props_return": vb_props.returncode,
                "ents_return": vb_ents.returncode,
                "logs": [str(work / "vbsp_onlyprops.log"), str(work / "vbsp_onlyents.log")],
            })
            print(f"{name}: VBSP FAILED props={vb_props.returncode} ents={vb_ents.returncode}", flush=True)
            continue

        vr = run([
            VRAD,
            "-final",
            "-game", GAME,
            temp_bsp,
        ], VRAD.parent)
        (work / "vrad.log").write_text(vr.stdout + "\n" + vr.stderr, encoding="utf-8")
        vrad_errs = [
            ln.strip() for ln in (vr.stdout + vr.stderr).splitlines()
            if "Error!" in ln or ln.strip().startswith("Error")
        ]
        if vr.returncode != 0 or vrad_errs:
            results.append({
                "map": name, "status": "vrad_failed",
                "return": vr.returncode, "errors": vrad_errs[:8],
                "log": str(work / "vrad.log"),
            })
            print(f"{name}: VRAD FAILED ret={vr.returncode} err={vrad_errs[:3]}", flush=True)
            continue

        bsp = BSP(temp_bsp)
        props = len(bsp.props)
        hdr_len = len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        vis_len = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)
        if props != expected[name]:
            results.append({
                "map": name, "status": "prop_mismatch",
                "expected": expected[name], "got": props,
                "logs": [str(work / "vbsp_onlyprops.log"), str(work / "vbsp_onlyents.log")],
            })
            print(f"{name}: PROP_MISMATCH {expected[name]} -> {props}", flush=True)
            continue
        if hdr_len == 0 or vis_len == 0:
            results.append({
                "map": name, "status": "lump_missing",
                "props": props, "hdr_len": hdr_len, "vis_len": vis_len,
            })
            print(f"{name}: LUMP MISSING hdr={hdr_len} pvs={vis_len}", flush=True)
            continue

        shutil.copy2(temp_bsp, bsp_path(name))
        shutil.copy2(temp_bsp, GAME / "maps" / f"{name}.bsp")
        results.append({
            "map": name, "status": "ok",
            "props": props,
            "size": temp_bsp.stat().st_size,
            "hdr_len": hdr_len,
            "vis_len": vis_len,
            "vrad_flags": ["-final"],
            "vrad_return": vr.returncode,
            "logs": [
                str(work / "vbsp_onlyprops.log"),
                str(work / "vbsp_onlyents.log"),
                str(work / "vrad.log"),
            ],
        })
        print(f"{name}: OK props={props} size={temp_bsp.stat().st_size} hdr={hdr_len} pvs={vis_len}", flush=True)

    out = ROOT / "reports" / "compile_test" / "r78_rest.json"
    out.write_text(json.dumps({
        "round": 78,
        "maps": results,
        "ok": sum(1 for r in results if r["status"] == "ok"),
        "failed": sum(1 for r in results if r["status"] != "ok"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE {out.relative_to(ROOT)} ok={sum(1 for r in results if r['status']=='ok')} failed={sum(1 for r in results if r['status']!='ok')}", flush=True)


if __name__ == "__main__":
    main()
