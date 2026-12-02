# -*- coding: utf-8 -*-
"""R93：回补 island_c1 被 R91-5 误删的两个花盆灌木。

要点：
- 只回补两个 mall_grass_bush01，不碰其他 10 个已判定悬空的植被。
- 第一个保留原高度（花盆顶 706.5，原基座 704.5，属于正常埋深）。
- 第二个原高度 761.67 比花盆顶 746.7 高约 14，落位到 748.2（基座比顶面高 0.5）。
- 只编译 island_c1；编译后从当前 BSP 复制 LIGHTING / LIGHTING_HDR /
  VISIBILITY / PAKFILE，避免没有 vrad/vvis 时丢光照和可见性。
"""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")

MAP = "island_c1"
MODEL = "models/props_foliage/mall_grass_bush01.mdl"
# 两个目标灌木在旧 VMF 中的原点；第二个的新 Z 由花盆顶面计算。
TARGETS = [
    {"x": 1883.81, "y": 449.81, "z_old": 705.52, "z_new": 705.52, "name": "A"},
    {"x": -2532.52, "y": 63.15, "z_old": 761.67, "z_new": 748.20, "name": "B"},
]
COPY_LUMPS = (
    BSP_LUMPS.LIGHTING,
    BSP_LUMPS.LIGHTING_HDR,
    BSP_LUMPS.VISIBILITY,
    BSP_LUMPS.PAKFILE,
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def find_old_entities(vmf: VMF) -> list:
    """从旧 VMF 里按模型与 XY 找两个目标实体，返回深拷贝。"""
    out = []
    for target in TARGETS:
        found = None
        for ent in vmf.entities:
            if ent["classname"] != "prop_static":
                continue
            if ent.get("model", "").split("#")[0] != MODEL:
                continue
            try:
                ox, oy, oz = (float(v) for v in ent["origin"].split()[:3])
            except (KeyError, ValueError):
                continue
            if abs(ox - target["x"]) <= 0.5 and abs(oy - target["y"]) <= 0.5:
                found = ent
                break
        if found is None:
            raise RuntimeError(f"旧 VMF 找不到目标 {target['name']}")
        ent = copy.deepcopy(found)
        ent["origin"] = f"{target['x']:.2f} {target['y']:.2f} {target['z_new']:.2f}"
        out.append((target, ent))
    return out


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = MAPS / f"r93_island_c1_before_planter_restore_{stamp}"
    backup.mkdir(parents=True, exist_ok=False)

    current_vmf_path = CAMPAIGN / f"{MAP}.vmf"
    current_bsp_path = CAMPAIGN / f"{MAP}.bsp"
    game_bsp_path = GAME / "maps" / f"{MAP}.bsp"
    vpk_path = MAPS / "island_campaign.vpk"

    # 先完整备份当前版本；包括 VPK，便于整包回滚。
    for src, name in [
        (current_vmf_path, f"{MAP}.vmf"),
        (current_bsp_path, f"{MAP}.bsp"),
        (game_bsp_path, f"{MAP}_game.bsp"),
        (vpk_path, "island_campaign.vpk"),
    ]:
        if src.exists():
            shutil.copy2(src, backup / name)
    print(f"BACKUP {backup}")

    old_vmf = VMF.parse(MAPS / "r91_island_c1_before_floating" / f"{MAP}.vmf")
    current_vmf = VMF.parse(current_vmf_path)
    current_bsp = BSP(str(current_bsp_path))
    old_size = current_bsp_path.stat().st_size
    old_sha = sha256(current_bsp_path)

    # 从旧备份取出两个 prop_static 的完整字段，仅修改第二个的 Z。
    targets = find_old_entities(old_vmf)
    # 当前 VMF 没有显式 id，使用高位编号避免与 Hammer 自动编号冲突。
    next_id = 990000
    for target, ent in targets:
        ent["id"] = str(next_id)
        next_id += 1
        current_vmf.entities.append(ent)
        print(f"ADD {target['name']} id={ent['id']} origin={ent['origin']}")

    # 先导出临时 VMF，避免编译失败时覆盖当前 VMF。
    tmp_dir = ROOT / "reports" / "compile_test" / f"r93_{MAP}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)
    temp_vmf = tmp_dir / f"{MAP}.vmf"
    with temp_vmf.open("w", encoding="utf-8", newline="\n") as f:
        current_vmf.export(f, inc_version=False)

    # 单图编译；本轮只允许一个 vbsp 实例。
    proc = subprocess.run(
        [str(VBSP), "-game", str(GAME), str(temp_vmf.resolve())],
        cwd=str(VBSP.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    log = proc.stdout + "\n" + proc.stderr
    (tmp_dir / "vbsp.log").write_text(log, encoding="utf-8")
    print(f"VBSP return={proc.returncode}")
    for line in log.splitlines():
        if any(word in line.lower() for word in ("error", "warning", "leak")):
            print("LOG:", line)

    temp_bsp = temp_vmf.with_suffix(".bsp")
    if proc.returncode != 0 or not temp_bsp.exists():
        raise RuntimeError(f"vbsp 失败或没有输出 BSP: {temp_bsp}")

    new_bsp = BSP(str(temp_bsp))
    # 用当前 BSP 的已烘焙光照、可见性和材质包覆盖裸 vbsp 输出。
    for lump in COPY_LUMPS:
        new_bsp.lumps[lump].data = current_bsp.lumps[lump].data
    new_bsp.save()
    new_bsp = BSP(str(temp_bsp))

    # 校验目标是否真的进入静态道具清单。
    found = []
    for target in TARGETS:
        hits = [
            p for p in new_bsp.props
            if p.model.split("#")[0] == MODEL
            and abs(p.origin.x - target["x"]) < 1
            and abs(p.origin.y - target["y"]) < 1
            and abs(p.origin.z - target["z_new"]) < 1
        ]
        if not hits:
            raise RuntimeError(f"新 BSP 缺少目标 {target['name']}")
        found.append({"name": target["name"], "origin": [round(v, 2) for v in hits[0].origin]})

    # 记录关键哈希；几何 lump 与旧版一致时更可信。
    def lump_hash(bsp: BSP, lump: BSP_LUMPS) -> str:
        return hashlib.sha256(bsp.lumps[lump].data).hexdigest().upper()[:16]

    geom = {}
    for lump in (BSP_LUMPS.PLANES, BSP_LUMPS.VERTEXES, BSP_LUMPS.NODES,
                 BSP_LUMPS.LEAFS, BSP_LUMPS.FACES, BSP_LUMPS.EDGES,
                 BSP_LUMPS.SURFEDGES, BSP_LUMPS.TEXINFO, BSP_LUMPS.MODELS):
        geom[lump.name] = [lump_hash(current_bsp, lump), lump_hash(new_bsp, lump)]

    # 只在全部校验通过后覆盖当前工程与游戏副本。
    shutil.copy2(temp_vmf, current_vmf_path)
    shutil.copy2(temp_bsp, current_bsp_path)
    shutil.copy2(temp_bsp, game_bsp_path)

    result = {
        "round": "R93",
        "map": MAP,
        "backup": str(backup),
        "old_props": len(current_bsp.props),
        "new_props": len(new_bsp.props),
        "old_ents": len(current_bsp.ents.entities),
        "new_ents": len(new_bsp.ents.entities),
        "old_size": old_size,
        "new_size": current_bsp_path.stat().st_size,
        "old_sha256": old_sha,
        "new_sha256": sha256(current_bsp_path),
        "targets": found,
        "geom_lumps": geom,
        "vbsp_return": proc.returncode,
        "vbsp_log": str(tmp_dir / "vbsp.log"),
    }
    (ROOT / "reports" / "r93_island_c1_restore_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
