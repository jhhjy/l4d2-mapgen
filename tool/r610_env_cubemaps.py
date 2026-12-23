# -*- coding: utf-8 -*-
"""R610 env_cubemap 工具：向 VMF 注入采样点 / 审计烘焙后 BSP 的 cubemap 与 pakfile。

背景（务必遵守）：
  VMF 实体 env_cubemap 的 cubemapsize 是“幂指数”而不是像素值：
    0=Default(通常32)、1=1x1、2=2x2、3=4x4、4=8x8、5=16、6=32、7=64、8=128、9=256、10=512。
  VBSP 把该值原样写进 BSP cubemap lump 的 size 字节；
  srctools 按 resolution = 1 << (size - 1) 解释。若误写成像素值 128，
  引擎会按 2^127 分配缓冲区，表现为 buildcubemaps 卡死并写出 37B 坏 PFM。
  本项目统一用 8（128x128），HDR/LDR 各一套由引擎烘焙时自动生成。

子命令：
  inject --vmf <源VMF> --points <points.json> --out <输出VMF> [--size 8]
      读取 points.json 的 points[{name,x,y,z}]，在 VMF 末尾追加 env_cubemap 实体。
  audit --bsp <烘焙后BSP>
      统计 cubemap lump 数量/尺寸、pakfile 内 VMT/VTF 数量与 VTF 魔数、被改写的基础材质类别。
"""
import argparse
import collections
import json
import pathlib
import re
import sys
import zipfile


def cmd_inject(args: argparse.Namespace) -> int:
    """把 points.json 中的采样点注入为 env_cubemap 实体，输出新 VMF。"""
    src = pathlib.Path(args.vmf)
    pts_path = pathlib.Path(args.points)
    out = pathlib.Path(args.out)
    text = src.read_text(encoding="utf-8")
    data = json.loads(pts_path.read_text(encoding="utf-8"))
    points = data["points"] if isinstance(data, dict) else data
    # 新实体 id 从全图最大 id 之后顺延，避免与既有实体/笔刷 id 冲突
    ids = [int(m) for m in re.findall(r'"id"\s+"(\d+)"', text)]
    next_id = (max(ids) + 1) if ids else 1
    blocks = []
    for p in points:
        blocks.append(
            "entity\n{\n"
            f'\t"id" "{next_id}"\n'
            '\t"classname" "env_cubemap"\n'
            f'\t"origin" "{p["x"]} {p["y"]} {p["z"]}"\n'
            f'\t"cubemapsize" "{args.size}"\n'
            f'\t"targetname" "{p["name"]}"\n'
            "}\n"
        )
        next_id += 1
    # VMF 以世界块 + 若干 entity 块结尾，必须在末尾花括号前追加而不是覆盖
    if not text.rstrip().endswith("}"):
        raise SystemExit("源 VMF 结尾异常，拒绝注入")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text.rstrip() + "\n" + "".join(blocks), encoding="utf-8")
    cnt = len(re.findall(r'"classname"\s+"env_cubemap"', out.read_text(encoding="utf-8")))
    print(f"INJECTED points={len(points)} size={args.size} env_cubemap_total={cnt} -> {out} ({out.stat().st_size} B)")
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    """审计烘焙后的 BSP：cubemap 采样点、pakfile 内 VMT patch / VTF、基础材质类别。"""
    from srctools import bsp as sb  # 延迟导入，inject 子命令不依赖 srctools

    path = pathlib.Path(args.bsp)
    b = sb.BSP(path)
    print(f"BSP {path} size={path.stat().st_size}")
    cms = list(b.cubemaps)
    sizes = collections.Counter(int(c.size) for c in cms)
    print(f"CUBEMAPS count={len(cms)} sizes={dict(sizes)}")
    for c in cms[:args.show]:
        print(f"  sample origin=({c.origin[0]:.0f},{c.origin[1]:.0f},{c.origin[2]:.0f}) size={c.size} resolution={1 << (int(c.size) - 1)}")
    vmt = vtf = other = 0
    vtf_sizes = collections.Counter()
    bad_magic = 0
    patched_cls = collections.Counter()
    # srctools 的 BSP.pakfile 已是 ZipFile 对象，兼容拿 bytes 的旧接口
    z = b.pakfile if isinstance(b.pakfile, zipfile.ZipFile) else zipfile.ZipFile(b.pakfile)
    for info in z.infolist():
        n = info.filename.lower()
        if n.endswith(".vmt"):
            vmt += 1
            m = re.search(r"maps/[^/]+/(.+?)\.vmt$", info.filename)
            if m:
                base = re.sub(r"_-?\d+_-?\d+_-?\d+$", "", m.group(1))
                patched_cls[base] += 1
        elif n.endswith(".vtf"):
            vtf += 1
            vtf_sizes[info.file_size] += 1
            head = z.read(info)[:4]
            if head != b"VTF\0":
                bad_magic += 1
        else:
            other += 1
    print(f"PAKFILE total={vmt + vtf + other} vmt={vmt} vtf={vtf} other={other} bad_vtf_magic={bad_magic}")
    print(f"VTF_SIZES {dict(vtf_sizes)}")
    print(f"PATCHED_BASE_CLASSES {len(patched_cls)}")
    for k, v in sorted(patched_cls.items()):
        print(f"  {v:3d} {k}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="R610 env_cubemap 注入与烘焙审计工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("inject", help="向 VMF 注入 env_cubemap 采样点")
    pi.add_argument("--vmf", required=True)
    pi.add_argument("--points", required=True)
    pi.add_argument("--out", required=True)
    pi.add_argument("--size", default="8", help="cubemapsize 幂指数，8=128px")
    pi.set_defaults(func=cmd_inject)
    pa = sub.add_parser("audit", help="审计烘焙后的 BSP cubemap/pakfile")
    pa.add_argument("--bsp", required=True)
    pa.add_argument("--show", type=int, default=4)
    pa.set_defaults(func=cmd_audit)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())