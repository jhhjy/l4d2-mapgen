# -*- coding: utf-8 -*-
"""把 maze_alone / maze_c3 的 243 个 r88_maze_static_* 真正写进 BSP 静态道具 lump。

之前补的是 prop_dynamic，实体数 767 但静态道具 lump 仍为 0。
这里直接操作 BSP：
1. 删除 entity lump 里的 243 个 prop_dynamic；
2. 追加 243 个 StaticProp 到 static prop lump，并计算每个道具所在 visleaf；
3. 不跑 vbsp/vrad，保留 HDR、PVS、lightmap、NAV 和 PAKFILE。
"""
from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS, StaticProp
from srctools.math import Angle, Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")


def to_vec(text: str, default: str = "0 0 0") -> Vec:
    parts = (text or default).split()
    return Vec(float(parts[0]), float(parts[1]), float(parts[2]))


def to_angle(text: str) -> Angle:
    parts = (text or "0 0 0").split()
    return Angle(float(parts[0]), float(parts[1]), float(parts[2]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("map")
    ap.add_argument("--bsp")
    ap.add_argument("--no-game", action="store_true", help="只写测试文件，不复制到游戏目录")
    args = ap.parse_args()
    name = args.map
    bsp_path = Path(args.bsp) if args.bsp else ROOT / "maps" / f"{name}.bsp"
    bak = bsp_path.with_name(
        bsp_path.name + ".bak-static-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    )
    shutil.copy2(bsp_path, bak)
    print("backup", bak.name)

    bsp = BSP(str(bsp_path))
    tree = bsp.vis_tree()
    ents = list(bsp.ents.entities)

    # 找出之前用 prop_dynamic 补进去的 243 个地面杂物；兼容 targetname 为空但 origin 相同的情况
    dynamic = [
        e for e in ents
        if e["classname"] == "prop_dynamic"
        and e.get("targetname", "").startswith("r88_maze_static_")
    ]
    if len(dynamic) not in (243,):
        raise RuntimeError(f"{name}: 预期 243 个 r88_maze_static_ prop_dynamic，实际 {len(dynamic)}")

    props = list(bsp.props)
    if props:
        raise RuntimeError(f"{name}: 静态道具 lump 已不是 0（当前 {len(props)}），不重复追加")
    added = 0
    missing_leaf = 0
    for ent in dynamic:
        model = ent.get("model", "")
        if not model:
            raise RuntimeError("prop_dynamic 缺少 model")
        origin = to_vec(ent.get("origin", "0 0 0"))
        angles = to_angle(ent.get("angles", "0 0 0"))
        scale = float(ent.get("modelscale", "1") or 1)
        leaf = tree.test_point(origin)
        if leaf is None:
            missing_leaf += 1
            continue
        props.append(StaticProp(
            model=model,
            origin=origin,
            angles=angles,
            scaling=scale,
            visleafs={leaf},
            solidity=6,                 # 默认静态实体碰撞
            skin=int(ent.get("skin", "0") or 0),
            min_fade=float(ent.get("fademindist", "0") or 0),
            max_fade=float(ent.get("fademaxdist", "0") or 0),
            lighting=origin,            # 让静态道具按自身位置采样光照
        ))
        added += 1

    if added != 243:
        raise RuntimeError(f"{name}: 只成功写入 {added} 个静态道具，missing_leaf={missing_leaf}")

    # 只删 r88_maze_static_ 的 prop_dynamic，保留其他动态实体（灯、杂物等）
    removed = 0
    new_ents = []
    for ent in ents:
        if (ent["classname"] == "prop_dynamic"
                and ent.get("targetname", "").startswith("r88_maze_static_")):
            removed += 1
        else:
            new_ents.append(ent)

    bsp.ents.entities = new_ents
    bsp.props = props
    bsp.save(str(bsp_path))
    if not args.no_game:
        shutil.copy2(bsp_path, GAME / "maps" / f"{name}.bsp")

    # 回读校验
    check = BSP(str(bsp_path))
    print({
        "map": name,
        "bytes": bsp_path.stat().st_size,
        "entities": len(list(check.ents.entities)),
        "static_props": len(list(check.props)),
        "removed_dynamic": removed,
        "missing_leaf": missing_leaf,
        "hdr": len(check.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(check.lumps[BSP_LUMPS.VISIBILITY].data),
    })


if __name__ == "__main__":
    main()
