# -*- coding: utf-8 -*-
"""R116：把 island_c1 四个花盆灌木从盆口上方 13.491 单位贴回盆口。

原则：
- 只改 4 个 `prop_static` 的 Z，不动几何/光照/PVS/其他实体；
- 先写临时 VMF/BSP 并逐项校验，再覆盖工程与游戏 loose BSP；
- 改前完整备份 VMF/BSP/游戏 BSP/VPK；不编译，保留原 BSP 光照与可见性。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF, Vec
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "island_c1"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_BSP = GAME / "maps" / f"{MAP}.bsp"
VPK_PATH = ROOT / "maps" / "island_campaign.vpk"

# 这些值来自 R115 的射线审计；support_z 是花盆模型顶面，new_z 让灌木基座离盆口 0.5。
TARGETS = [
    {"index": 20, "x": 1434.740, "y": 1246.290, "old_z": 564.600, "new_z": 551.109, "support_index": 19, "support_model": "models/props_urban/planter001_192.mdl", "support_z": 549.600},
    {"index": 30, "x": 985.680, "y": 2042.770, "old_z": 382.330, "new_z": 368.839, "support_index": 29, "support_model": "models/props_urban/planter001_320.mdl", "support_z": 367.330},
    {"index": 48, "x": -228.590, "y": 1814.790, "old_z": 300.480, "new_z": 286.989, "support_index": 47, "support_model": "models/props_urban/planter001_192.mdl", "support_z": 285.480},
    {"index": 78, "x": -2099.810, "y": 868.600, "old_z": 666.200, "new_z": 652.709, "support_index": 77, "support_model": "models/props_urban/planter001_192.mdl", "support_z": 651.200},
]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def model_name(value: str) -> str:
    return value.split("#")[0]


def snap(p) -> tuple:
    """静态道具的可比对字段；只允许 origin 变化。"""
    return (
        model_name(p.model),
        round(p.origin.x, 3), round(p.origin.y, 3), round(p.origin.z, 3),
        round(p.angles.pitch, 3), round(p.angles.yaw, 3), round(p.angles.roll, 3),
        p.skin, p.flags, round(p.scaling.x, 3), round(p.scaling.y, 3), round(p.scaling.z, 3),
    )


def main() -> int:
    if not VMF_PATH.exists() or not BSP_PATH.exists():
        raise SystemExit("缺少 island_c1 VMF/BSP")
    if not GAME_BSP.exists():
        raise SystemExit("缺少游戏 loose BSP")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r116_island_c1_planterfix_{stamp}"
    backup.mkdir(parents=True, exist_ok=False)
    for src, name in [
        (VMF_PATH, f"{MAP}.vmf"),
        (BSP_PATH, f"{MAP}.bsp"),
        (GAME_BSP, f"{MAP}_game.bsp"),
        (VPK_PATH, "island_campaign.vpk"),
    ]:
        shutil.copy2(src, backup / name)
    print("BACKUP", backup)

    vmf = VMF.parse(VMF_PATH)
    bsp = BSP(str(BSP_PATH))
    static_ents = [e for e in vmf.entities if e["classname"] == "prop_static"]
    if len(static_ents) != 606 or len(bsp.props) != 606:
        raise SystemExit(f"静态道具数量异常: VMF {len(static_ents)} / BSP {len(bsp.props)}")
    if len(bsp.ents.entities) != 1160:
        raise SystemExit(f"点实体数量异常: {len(bsp.ents.entities)}")

    old_bsp_bytes = BSP_PATH.stat().st_size
    old_bsp_sha = sha(BSP_PATH)
    old_lumps = {lump.name: hashlib.sha256(bsp.lumps[lump].data).hexdigest() for lump in BSP_LUMPS}
    before = [snap(p) for p in bsp.props]

    # 逐项确认目标实体和支撑花盆，避免索引漂移误改别的模型。
    for t in TARGETS:
        e = static_ents[t["index"]]
        p = bsp.props[t["index"]]
        pot = bsp.props[t["support_index"]]
        if model_name(e.get("model", "")) != "models/props_foliage/mall_grass_bush01.mdl":
            raise SystemExit(f"目标 {t['index']} 模型不是 mall_grass_bush01")
        if model_name(p.model) != "models/props_foliage/mall_grass_bush01.mdl":
            raise SystemExit(f"BSP 目标 {t['index']} 模型异常")
        if abs(p.origin.x - t["x"]) > 0.01 or abs(p.origin.y - t["y"]) > 0.01 or abs(p.origin.z - t["old_z"]) > 0.01:
            raise SystemExit(f"目标 {t['index']} 原点与审计不一致: {p.origin}")
        if model_name(pot.model) != t["support_model"]:
            raise SystemExit(f"目标 {t['index']} 支撑花盆模型异常: {pot.model}")
        if abs(pot.origin.x - t["x"]) > 0.01 or abs(pot.origin.y - t["y"]) > 0.01:
            raise SystemExit(f"目标 {t['index']} 支撑花盆 XY 不一致")
        delta = t["new_z"] - t["support_z"]
        if abs(delta - 1.509) > 0.01:
            raise SystemExit(f"目标 {t['index']} 新 Z 与盆口高度异常: {delta}")

    # 只改目标 VMF/BSP 的 Z；其他字段原样保留。
    for t in TARGETS:
        e = static_ents[t["index"]]
        p = bsp.props[t["index"]]
        p.origin = Vec(t["x"], t["y"], t["new_z"])
        e["origin"] = f"{t['x']:.3f} {t['y']:.3f} {t['new_z']:.3f}"

    tmp_dir = ROOT / "reports" / "compile_test" / f"r116_{MAP}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)
    tmp_vmf = tmp_dir / f"{MAP}.vmf"
    tmp_bsp = tmp_dir / f"{MAP}.bsp"
    with tmp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)
    # 先复制原 BSP 再保存，确保只改动 GAME_LUMP 中的静态道具位置。
    shutil.copy2(BSP_PATH, tmp_bsp)
    bsp.filename = str(tmp_bsp)
    bsp.save()

    # 从磁盘重新读取，做完整静态道具逐项比对。
    check_bsp = BSP(str(tmp_bsp))
    check_lumps = {lump.name: hashlib.sha256(check_bsp.lumps[lump].data).hexdigest() for lump in BSP_LUMPS}
    check_props = list(check_bsp.props)
    if len(check_props) != 606 or len(check_bsp.ents.entities) != 1160:
        raise SystemExit("临时 BSP 计数异常")
    after = [snap(p) for p in check_props]
    changed_indices = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
    if changed_indices != [t["index"] for t in TARGETS]:
        raise SystemExit(f"变化索引异常: {changed_indices}")
    for t in TARGETS:
        p = check_props[t["index"]]
        if abs(p.origin.x - t["x"]) > 0.01 or abs(p.origin.y - t["y"]) > 0.01 or abs(p.origin.z - t["new_z"]) > 0.01:
            raise SystemExit(f"临时 BSP 目标 {t['index']} 原点异常")
    # 几何、光照、PVS、实体表都必须保持；静态道具位置在 GAME_LUMP。
    changed_lumps = [name for name, h in old_lumps.items() if check_lumps[name] != h]
    allowed = {"GAME_LUMP"}
    if set(changed_lumps) - allowed:
        raise SystemExit(f"意外改动了非 GAME_LUMP lump: {changed_lumps}")

    # 临时文件校验通过后才写回工程与游戏。
    shutil.copy2(tmp_vmf, VMF_PATH)
    shutil.copy2(tmp_bsp, BSP_PATH)
    shutil.copy2(tmp_bsp, GAME_BSP)

    result = {
        "round": "R116",
        "map": MAP,
        "title": "四个花盆灌木贴回盆口",
        "backup": str(backup),
        "targets": TARGETS,
        "props_before": 606,
        "props_after": 606,
        "ents": 1160,
        "changed_indices": changed_indices,
        "changed_lumps": changed_lumps,
        "bsp": {
            "bytes_before": old_bsp_bytes,
            "bytes_after": BSP_PATH.stat().st_size,
            "sha256_before": old_bsp_sha,
            "sha256_after": sha(BSP_PATH),
            "game_sha256": sha(GAME_BSP),
        },
        "vmf": {
            "bytes": VMF_PATH.stat().st_size,
            "sha256": sha(VMF_PATH),
        },
        "compile": "none (direct static prop Z fix; preserved lighting/PVS/pakfile)",
        "runtime": {"game_processes": "closed_before_and_after", "compile_processes": "none"},
    }
    out = ROOT / "reports" / "r116_island_c1_planter_fix.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())