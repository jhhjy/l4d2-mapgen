# -*- coding: utf-8 -*-
"""调试用：移动第二十四批已写入的单个实体，不改 targetname/model。"""
from __future__ import annotations

import argparse
import json
import re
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
DEFAULT_PLAN = ROOT / "reports" / "all_maps_detail_plan_round24_20261123.json"


def replace_yaw(text: str, target: str, yaw: str, bsp: bool = False) -> tuple[str, bool]:
    """按 targetname 精确替换实体块内的 angles。"""
    changed = False
    block_re = re.compile(r"\{[^{}]*\}", re.S)

    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if f'"targetname" "{target}"' not in block:
            return block
        new_block, n = re.subn(r'("angles"\s+")[^"]*(")', lambda m: m.group(1) + f"0 {yaw} 0" + m.group(2), block, count=1)
        if n:
            changed = True
        return new_block

    return block_re.sub(repl, text), changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("map")
    ap.add_argument("x", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("z", type=float)
    ap.add_argument("--yaw", type=float, default=None)
    ap.add_argument("--plan", default=str(DEFAULT_PLAN))
    args = ap.parse_args()

    import json

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    cfg = plan["maps"][args.map]
    item = cfg["add"][0]
    target = item["target"]
    vmf_path = Path(cfg["vmf"])
    bsp_path = Path(cfg["bsp"])
    origin = f"{args.x:g} {args.y:g} {args.z:g}"

    old_vmf = read_text(vmf_path)
    new_vmf, ok_v = replace_origin_in_entity(old_vmf, target, origin)
    if not ok_v:
        raise RuntimeError(f"VMF 找不到 {target}")
    old_bsp = bsp_path.read_bytes()
    _h, lumps = parse_lumps(old_bsp)
    ent_off, ent_len, _v, _f = lumps[0]
    ent = old_bsp[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
    new_ent, ok_b = replace_origin_in_bsp(ent, target, origin)
    if not ok_b:
        raise RuntimeError(f"BSP 找不到 {target}")
    if args.yaw is not None:
        yaw_s = f"{args.yaw:g}"
        new_vmf, ok_yv = replace_yaw(new_vmf, target, yaw_s)
        new_ent, ok_yb = replace_yaw(new_ent, target, yaw_s)
        if not (ok_yv and ok_yb):
            raise RuntimeError(f"角度替换失败 VMF={ok_yv} BSP={ok_yb}")
    new_bsp, _meta = rebuild_bsp(old_bsp, (new_ent + "\x00").encode("latin-1"))
    write_text(vmf_path, new_vmf)
    bsp_path.write_bytes(new_bsp)
    print(f"{args.map} {target} -> {origin} yaw={args.yaw if args.yaw is not None else 'keep'} BSP {len(old_bsp):,}->{len(new_bsp):,} sha1={sha1(new_bsp)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
