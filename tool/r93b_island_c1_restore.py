# -*- coding: utf-8 -*-
"""R93-2：直接向 island_c1 现有 BSP 追加两个静态花盆灌木。

为什么不用全图 vbsp：
- 全图 vbsp 会重写 LEAFS；虽然几何面一致，但旧 VISIBILITY 与 leaf 顺序
  的对应关系无法百分百保证。这里只追加 static prop，保留原几何、leaf、
 光照与 VIS。

要点：
- 两个对象来自 r91 备份的旧 BSP，字段（angles/skin/flags/scaling）原样保留。
- 第二个的 Z 改为 748.20，底部贴花盆顶 746.7。
- 旧 visleafs 按 cluster_id + bounds 映射到当前 BSP 的 leaf，避免把旧
  leaf 对象塞进当前 leaf 表。
"""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF, Vec
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
MAP = "island_c1"
MODEL = "models/props_foliage/mall_grass_bush01.mdl"
TARGETS = [
    {"name": "A", "x": 1883.81, "y": 449.81, "z_old": 705.52, "z_new": 705.52},
    {"name": "B", "x": -2532.52, "y": 63.15, "z_old": 761.67, "z_new": 748.20},
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def find_old_ents(vmf: VMF):
    """按模型和 XY 从旧 VMF 取完整 prop_static 实体。"""
    out = []
    for target in TARGETS:
        found = None
        for ent in vmf.entities:
            if ent["classname"] != "prop_static":
                continue
            if ent.get("model", "").split("#")[0] != MODEL:
                continue
            try:
                ox, oy = (float(v) for v in ent["origin"].split()[:2])
            except (KeyError, ValueError):
                continue
            if abs(ox - target["x"]) <= 0.5 and abs(oy - target["y"]) <= 0.5:
                found = ent
                break
        if found is None:
            raise RuntimeError(f"旧 VMF 找不到 {target['name']}")
        ent = copy.deepcopy(found)
        ent["origin"] = f"{target['x']:.2f} {target['y']:.2f} {target['z_new']:.2f}"
        out.append((target, ent))
    return out


def find_old_props(bsp: BSP):
    """按模型和 XY 从旧 BSP 取两个静态道具。"""
    out = []
    for target in TARGETS:
        found = None
        for prop in bsp.props:
            if prop.model.split("#")[0] != MODEL:
                continue
            if abs(prop.origin.x - target["x"]) <= 1 and abs(prop.origin.y - target["y"]) <= 1:
                found = prop
                break
        if found is None:
            raise RuntimeError(f"旧 BSP 找不到 {target['name']}")
        out.append((target, found))
    return out


def map_leafs(old_prop, current_bsp: BSP):
    """把旧 visleafs 按 cluster_id 映射到当前 leaf。

    优先选 cluster_id 相同且 bounds 包含新原点的 leaf；找不到则用当前
    树遍历到原点所在 leaf。返回 set，避免重复。
    """
    old_leafs = list(old_prop.visleafs)
    current = list(current_bsp.visleafs)
    matched = []
    for old_leaf in old_leafs:
        same = [leaf for leaf in current if leaf.cluster_id == old_leaf.cluster_id]
        if not same:
            continue
        # 先找 bounds 包含目标原点的，再退回第一个同 cluster
        target = old_prop.origin
        inside = [
            leaf for leaf in same
            if leaf.mins.x <= target.x <= leaf.maxes.x
            and leaf.mins.y <= target.y <= leaf.maxes.y
            and leaf.mins.z <= target.z <= leaf.maxes.z
        ]
        matched.append((inside or same)[0])
    if matched:
        return set(matched)
    # 兜底：树遍历原点所在 leaf
    node = current_bsp.vis_tree()
    while hasattr(node, "plane"):
        n = node.plane.normal
        d = n.x * old_prop.origin.x + n.y * old_prop.origin.y + n.z * old_prop.origin.z - node.plane.dist
        node = node.child_pos if d < 0 else node.child_neg
    return {node}


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = MAPS / f"r93b_island_c1_before_planter_restore_{stamp}"
    backup.mkdir(parents=True, exist_ok=False)
    src_vmf = CAMPAIGN / f"{MAP}.vmf"
    src_bsp = CAMPAIGN / f"{MAP}.bsp"
    game_bsp = GAME / "maps" / f"{MAP}.bsp"
    for src, name in [(src_vmf, f"{MAP}.vmf"), (src_bsp, f"{MAP}.bsp"), (game_bsp, f"{MAP}_game.bsp")]:
        if src.exists():
            shutil.copy2(src, backup / name)
    print(f"BACKUP {backup}")

    old_vmf = VMF.parse(MAPS / "r91_island_c1_before_floating" / f"{MAP}.vmf")
    old_bsp = BSP(str(MAPS / "r91_island_c1_before_floating" / f"{MAP}.bsp"))
    current_vmf = VMF.parse(src_vmf)
    current_bsp = BSP(str(src_bsp))
    # 几何/光照要在访问 props 之前取，当前 BSP 对象的 lump 内存副本会被消费。
    old_geom_bsp = BSP(str(src_bsp))
    old_geom = {name: old_geom_bsp.lumps[getattr(BSP_LUMPS, name)].data for name in
                ["PLANES", "VERTEXES", "LEAFS", "FACES", "EDGES", "SURFEDGES",
                 "TEXINFO", "MODELS", "LIGHTING", "LIGHTING_HDR", "VISIBILITY"]}

    # 1) VMF：追加两个实体，仅用于后续 Hammer 再编辑；不改现有实体。
    next_id = 990000
    for target, ent in find_old_ents(old_vmf):
        ent["id"] = str(next_id)
        next_id += 1
        current_vmf.entities.append(ent)
    tmp_dir = ROOT / "reports" / "compile_test" / f"r93b_{MAP}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)
    temp_vmf = tmp_dir / f"{MAP}.vmf"
    with temp_vmf.open("w", encoding="utf-8", newline="\n") as f:
        current_vmf.export(f, inc_version=False)

    # 2) BSP：复制旧道具，改第二个 Z，映射 leaf，追加。
    props_before = len(current_bsp.props)
    old_props = find_old_props(old_bsp)
    for target, old_prop in old_props:
        prop = copy.deepcopy(old_prop)
        prop.origin = Vec(target["x"], target["y"], target["z_new"])
        prop.visleafs = map_leafs(prop, current_bsp)
        current_bsp.props.append(prop)
        print(f"ADD {target['name']} {prop.origin} leafs={len(prop.visleafs)}")

    # 3) 保存到临时文件，先验证再覆盖。
    temp_bsp = tmp_dir / f"{MAP}.bsp"
    shutil.copy2(src_bsp, temp_bsp)
    # save() 默认写自己的文件名；先换成 temp 再保存。
    current_bsp.filename = str(temp_bsp)
    current_bsp.save()

    new_bsp = BSP(str(temp_bsp))
    # 先取几何/光照原始 data，再碰 props，避免内存 lump 被消费。
    raw = {name: new_bsp.lumps[getattr(BSP_LUMPS, name)].data for name in
           ["PLANES", "VERTEXES", "LEAFS", "FACES", "EDGES", "SURFEDGES",
            "TEXINFO", "MODELS", "LIGHTING", "LIGHTING_HDR", "VISIBILITY"]}
    if len(new_bsp.props) != props_before + 2:
        raise RuntimeError(f"道具数量异常 {len(new_bsp.props)} != {props_before + 2}")
    for target in TARGETS:
        if not any(p.model.split("#")[0] == MODEL and abs(p.origin.x - target["x"]) < 1
                   and abs(p.origin.y - target["y"]) < 1 and abs(p.origin.z - target["z_new"]) < 1
                   for p in new_bsp.props):
            raise RuntimeError(f"缺目标 {target['name']}")

    changed = {name: (len(old_geom[name]), len(raw[name]),
                     hashlib.sha256(old_geom[name]).hexdigest()[:16],
                     hashlib.sha256(raw[name]).hexdigest()[:16])
               for name in raw if old_geom[name] != raw[name]}
    print("CHANGED", changed)

    result = {
        "round": "R93b",
        "map": MAP,
        "backup": str(backup),
        "props_before": props_before,
        "props_after": len(new_bsp.props),
        "ents_after": len(new_bsp.ents.entities),
        "size_before": src_bsp.stat().st_size,
        "size_after": temp_bsp.stat().st_size,
        "sha256_before": sha256(src_bsp),
        "sha256_temp": sha256(temp_bsp),
        "changed_lumps": changed,
        "vbsp": "none (direct static prop append)",
    }
    (ROOT / "reports" / "r93b_island_c1_restore_dryrun.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
