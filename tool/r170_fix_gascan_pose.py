# -*- coding: utf-8 -*-
"""R170：把 island_c1 汽油桶从物理倒伏姿态改成直立 Start Asleep。

上一版 prop_physics 在载入后被地面接触推成斜靠，没有支撑物；本脚本只改
spawnflags=1（Start Asleep）、angles 归零，落点和贴地高度保持不变。
BSP 与 VMF 同步更新，随后重新打包 VPK。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "island_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "island_c1.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
OUT = ROOT / "reports" / "r170_island_c1_gascan_pose.json"
TARGET = "r170_island_c1_gascan"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """改 BSP/VMF 中的姿态字段并同步游戏 loose。"""
    bsp = BSP(str(BSP_PATH))
    ents = [e for e in bsp.ents.entities if e.get("targetname") == TARGET]
    if len(ents) != 1:
        raise SystemExit(f"目标实体数量异常 {len(ents)}")
    ent = ents[0]
    ent["angles"] = "0.00 0.00 0.00"
    ent["spawnflags"] = "1"
    if any(e.get("targetname") == TARGET and e.get("angles") != "0.00 0.00 0.00" for e in bsp.ents.entities):
        raise SystemExit("BSP 姿态未生效")
    bsp.save(str(BSP_PATH))
    shutil.copyfile(BSP_PATH, GAME_BSP)

    vmf = VMF.parse(str(VMF_PATH))
    vmf_ents = [e for e in vmf.entities if e.get("targetname") == TARGET]
    if len(vmf_ents) != 1:
        raise SystemExit(f"VMF 目标实体数量异常 {len(vmf_ents)}")
    vmf_ents[0]["angles"] = "0.00 0.00 0.00"
    vmf_ents[0]["spawnflags"] = "1"
    with open(VMF_PATH, "w", encoding="utf-8", newline="\n") as fp:
        vmf.export(fp, inc_version=False)

    result = {
        "round": "R170",
        "map": "island_c1",
        "target": TARGET,
        "angles": ent.get("angles"),
        "spawnflags": ent.get("spawnflags"),
        "origin": ent.get("origin"),
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
        "game_loose_sha256": sha(GAME_BSP),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
