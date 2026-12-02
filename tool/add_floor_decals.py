# -*- coding: utf-8 -*-
"""给地铁站台地面加一组 `infodecal` 细节贴花（纸屑、污渍、垃圾）。

直接写 BSP 的 entity lump，不跑 vbsp/vrad，保留 lightmap/cubemap/nav；
也可以写 VMF，方便以后重编时不丢。

用法：
  python add_floor_decals.py <bsp|vmf> [--x-offset 0]
  python add_floor_decals.py <bsp> --vmf <vmf>   # 同时写两边
"""
import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP
from srctools import vmf

# 默认贴花：材质名, x, y, z（z 比地面高 1 单位，让贴花向下投影）
DEFAULT_DECALS = [
    ("decals/decalpapers01", -3020, 300, -671),
    ("decals/offpapers02", -2820, 400, -671),
    ("decals/trashdecal01a", -2520, 300, -671),
    ("decals/dirtfloor012a", -2700, 360, -671),
    ("decals/torn_paper02", -2300, 380, -671),
    ("decals/decalstain001a", -2200, 300, -671),
]


def add(vmf_obj, decals, base_id):
    """往 VMF 对象里加 infodecal，返回新增数量。"""
    made = 0
    for i, (tex, x, y, z) in enumerate(decals):
        ent = vmf.Entity(vmf_obj, {
            "classname": "infodecal",
            "targetname": "platform_floor_decal",
            "texture": tex,
            "origin": f"{x:.1f} {y:.1f} {z:.1f}",
        })
        ent["id"] = str(base_id + i)
        vmf_obj.entities.append(ent)
        made += 1
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--vmf", help="同时写这个 VMF（target 是 BSP 时用）")
    ap.add_argument("--x-offset", type=float, default=0.0)
    ap.add_argument("--spec", help="JSON 文件：[[material,x,y,z], ...]")
    args = ap.parse_args()

    decals = DEFAULT_DECALS
    if args.spec:
        decals = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    decals = [(t, x + args.x_offset, y, z) for t, x, y, z in decals]

    path = Path(args.target)
    if path.suffix.lower() == ".bsp":
        bsp = BSP(path)
        vmf_obj = bsp.ents
        if any(e["classname"] == "infodecal" and e["targetname"] == "platform_floor_decal" for e in vmf_obj.entities):
            print(f"SKIP {path.name}: already has floor decals")
        else:
            ids = [int(e["id"]) for e in vmf_obj.entities if e["id"].isdigit()]
            base = max(ids) + 10 if ids else 9000
            n = add(vmf_obj, decals, base)
            bak = path.with_suffix(path.suffix + ".bak-decal-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
            shutil.copy2(path, bak)
            bsp.save(path)
            print(f"OK {path.name}: {n} decals, backup {bak.name}, {path.stat().st_size} bytes")
    else:
        vmf_obj = vmf.VMF.parse(path)
        if any(e["classname"] == "infodecal" and e["targetname"] == "platform_floor_decal" for e in vmf_obj.entities):
            print(f"SKIP {path.name}: already has floor decals")
        else:
            ids = [int(e["id"]) for e in vmf_obj.entities if e["id"].isdigit()]
            base = max(ids) + 10 if ids else 9000
            n = add(vmf_obj, decals, base)
            bak = path.with_suffix(path.suffix + ".bak-decal-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
            shutil.copy2(path, bak)
            with path.open("w", encoding="utf-8") as fh:
                vmf_obj.export(fh)
            print(f"OK {path.name}: {n} decals, backup {bak.name}")

    if args.vmf and path.suffix.lower() == ".bsp":
        vpath = Path(args.vmf)
        vmf_obj = vmf.VMF.parse(vpath)
        if any(e["classname"] == "infodecal" and e["targetname"] == "platform_floor_decal" for e in vmf_obj.entities):
            print(f"SKIP {vpath.name}: already has floor decals")
        else:
            ids = [int(e["id"]) for e in vmf_obj.entities if e["id"].isdigit()]
            base = max(ids) + 10 if ids else 9000
            n = add(vmf_obj, decals, base)
            bak = vpath.with_suffix(vpath.suffix + ".bak-decal-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
            shutil.copy2(vpath, bak)
            with vpath.open("w", encoding="utf-8") as fh:
                vmf_obj.export(fh)
            print(f"OK {vpath.name}: {n} decals, backup {bak.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
