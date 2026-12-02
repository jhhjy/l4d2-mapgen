# -*- coding: utf-8 -*-
"""第78轮：15 图增量编译与高画质 vrad。

编译链沿用已验证方案：旧 BSP 上 -onlyprops 更新静态道具，
-onlyents 更新贴花/蒸汽，最后 vrad。vrad 额外打开：
- -StaticPropLighting：烘焙静态道具顶点光照
- -StaticPropPolys：静态道具按多边形精度参与阴影
- -final：高质量光照（等价 -extrasky 16）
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
OUT = ROOT / "reports" / "compile_test" / "r78_all"

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]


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
        for r in json.loads((ROOT / "reports" / "compile_test" / "r78_build.json").read_text(encoding="utf-8"))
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

        # 不能用完整 vbsp：之前实测会把 LIGHTING_HDR 与 VISIBILITY 清零。
        # -onlyprops 只更新静态道具，-onlyents 只更新贴花/蒸汽实体，
        # 两步都保留旧 BSP 的 HDR 与 PVS lump。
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

        # 画质参数在这里；先单图试验，确认不报错再全量。
        vr = run([
            VRAD,
            "-StaticPropLighting",
            "-StaticPropPolys",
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
            "vrad_flags": ["-StaticPropLighting", "-StaticPropPolys", "-final"],
            "vrad_return": vr.returncode,
            "logs": [
                str(work / "vbsp_onlyprops.log"),
                str(work / "vbsp_onlyents.log"),
                str(work / "vrad.log"),
            ],
        })
        print(
            f"{name}: OK props={props} size={temp_bsp.stat().st_size} "
            f"hdr={hdr_len} pvs={vis_len}",
            flush=True,
        )

    out = ROOT / "reports" / "compile_test" / "r78_compile.json"
    out.write_text(json.dumps({
        "round": 78,
        "maps": results,
        "ok": sum(1 for r in results if r["status"] == "ok"),
        "failed": sum(1 for r in results if r["status"] != "ok"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"WROTE {out.relative_to(ROOT)} "
        f"ok={sum(1 for r in results if r['status']=='ok')} "
        f"failed={sum(1 for r in results if r['status']!='ok')}",
        flush=True,
    )


if __name__ == "__main__":
    main()
