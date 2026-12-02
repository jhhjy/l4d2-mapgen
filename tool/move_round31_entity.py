# -*- coding: utf-8 -*-
"""调试用：移动第三十一批已写入的单个实体，只改 origin，不改 targetname/model/yaw。

用法：
  python tool/move_round31_entity.py metro_c2 -3110 320 -669.5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from install_all_details import (  # noqa: E402
    parse_lumps,
    read_text,
    rebuild_bsp,
    replace_origin_in_bsp,
    replace_origin_in_entity,
    sha1,
    write_text,
)

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DEFAULT_PLAN = ROOT / "reports" / "all_maps_detail_plan_round31_20261123.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("map")
    ap.add_argument("x", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("z", type=float)
    ap.add_argument("--plan", default=str(DEFAULT_PLAN))
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    cfg = plan["maps"][args.map]
    item = cfg["add"][0]
    target = item["target"]
    vmf_path = Path(cfg["vmf"])
    bsp_path = Path(cfg["bsp"])
    origin = f"{args.x:g} {args.y:g} {args.z:g}"

    # 1) VMF 内按 targetname 精确替换 origin
    old_vmf = read_text(vmf_path)
    new_vmf, ok_v = replace_origin_in_entity(old_vmf, target, origin)
    if not ok_v:
        raise RuntimeError(f"VMF 找不到 {target}")

    # 2) BSP ENTITIES lump 内做同样的 origin 替换
    old_bsp = bsp_path.read_bytes()
    _h, lumps = parse_lumps(old_bsp)
    ent_off, ent_len, _v, _f = lumps[0]
    ent = old_bsp[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
    new_ent, ok_b = replace_origin_in_bsp(ent, target, origin)
    if not ok_b:
        raise RuntimeError(f"BSP 找不到 {target}")

    # 3) 只重建 ENTITIES lump，几何/PVS 原样保留
    new_bsp, _meta = rebuild_bsp(old_bsp, (new_ent + "\x00").encode("latin-1"))
    write_text(vmf_path, new_vmf)
    bsp_path.write_bytes(new_bsp)
    print(
        f"{args.map} {target} -> {origin} "
        f"BSP {len(old_bsp):,}->{len(new_bsp):,} sha1={sha1(new_bsp)}"
    )

    # 4) plan 同步改成最终坐标，后续终检和总表都以它为准
    item["x"], item["y"], item["z"] = args.x, args.y, args.z
    Path(args.plan).write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[PLAN] {args.plan} 已同步 {target} 终态坐标")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
