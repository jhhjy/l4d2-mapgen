# -*- coding: utf-8 -*-
"""R88：找回 maze_alone / maze_c3 丢失的 243 个地面碎石与杂草。

这两张图的 VMF 有 243 个 prop_static，但现有 BSP 的 static prop lump 是 0，
地面上原本铺的碎石和杂草在游戏里完全不存在。这里把 prop_static 改为
prop_dynamic（solid=0，禁用阴影），只跑 -onlyents，不重烘焙 HDR/PVS。
maze_c2 的 BSP 已有 243 个静态道具，不重复添加，避免翻倍。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
BACKUP = MAPS / "r88_maze_before"
OUT = ROOT / "reports" / "compile_test" / "r88_maze_restore"

NAMES = ["maze_alone", "maze_c3"]


def bsp_source(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    results = []
    for name in NAMES:
        vmf_path = CAMPAIGN / f"{name}.vmf"
        bsp_path = bsp_source(name)
        orig_vmf = BACKUP / f"{name}.vmf"
        if orig_vmf.exists():
            shutil.copy2(orig_vmf, vmf_path)
        else:
            shutil.copy2(vmf_path, orig_vmf)
        orig_bsp = BACKUP / f"{name}.bsp"
        if not orig_bsp.exists():
            shutil.copy2(bsp_path, orig_bsp)

        vmf = VMF.parse(vmf_path)
        statics = [e for e in vmf.entities if e["classname"] == "prop_static"]
        for i, ent in enumerate(statics):
            ent["classname"] = "prop_dynamic"
            ent["solid"] = "0"
            ent["disableshadows"] = "1"
            ent["disableselfshadowing"] = "1"
            ent["fademaxdist"] = "2000"
            ent["targetname"] = f"r88_maze_static_{name}_{i:03d}"
        vmf_path.write_text(vmf.export(inc_version=False), encoding="cp1251")

        work = OUT / name
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        tmp_vmf = work / f"{name}.vmf"
        tmp_bsp = work / f"{name}.bsp"
        shutil.copy2(bsp_path, tmp_bsp)

        before = BSP(str(tmp_bsp))
        hdr0 = len(before.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        vis0 = len(before.lumps[BSP_LUMPS.VISIBILITY].data)
        ents0 = len(before.ents.entities)
        props0 = len(before.props)
        # 迷宫 VMF 里有 367 个 func_detail 之类的纯笔刷实体，BSP 本来就不存它们。
        # 全量喂给 -onlyents 会凭空多出一批没有模型的实体，这里只保留 BSP 已有点实体。
        bsp_classes = {e["classname"] for e in before.ents.entities}
        keep = [e for e in vmf.entities
                if e["classname"] in bsp_classes or e["classname"] == "prop_dynamic"]
        vmf.entities[:] = keep
        tmp_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")

        p = subprocess.run(
            [str(VBSP), "-onlyents", "-game", str(GAME), str(tmp_vmf)],
            cwd=str(VBSP.parent), capture_output=True, text=True,
            encoding="utf-8", errors="ignore",
        )
        (work / "vbsp_onlyents.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
        if p.returncode != 0 or not tmp_bsp.exists():
            results.append({"map": name, "status": "vbsp_failed", "return": p.returncode})
            print(name, "FAILED", p.returncode, flush=True)
            continue

        after = BSP(str(tmp_bsp))
        hdr1 = len(after.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        vis1 = len(after.lumps[BSP_LUMPS.VISIBILITY].data)
        ents1 = len(after.ents.entities)
        props1 = len(after.props)
        ok = hdr1 == hdr0 and vis1 == vis0 and hdr1 > 0 and vis1 > 0 and ents1 == ents0 + len(statics)
        if ok:
            shutil.copy2(tmp_bsp, bsp_path)
            shutil.copy2(tmp_bsp, GAME / "maps" / f"{name}.bsp")
        results.append({
            "map": name, "status": "ok" if ok else "verify_failed",
            "converted": len(statics), "ents": [ents0, ents1],
            "static_props": [props0, props1], "hdr": [hdr0, hdr1], "vis": [vis0, vis1],
            "size": tmp_bsp.stat().st_size,
        })
        print(name, "ok" if ok else "VERIFY_FAILED", "converted", len(statics),
              "ents", ents0, "->", ents1, "props", props0, "->", props1, flush=True)

    (ROOT / "reports" / "compile_test" / "r88_maze_restore.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE r88_maze_restore.json", flush=True)


if __name__ == "__main__":
    main()
