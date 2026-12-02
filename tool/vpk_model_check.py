# -*- coding: utf-8 -*-
"""
vpk_model_check.py —— 直接解析 L4D2 的 pak01_dir.vpk，查模型是否真的存在。

为什么需要它：L4D2 的模型全部打包进 VPK，磁盘上没有散落的 .mdl，
`Test-Path` 永远返回假，所以「这个模型在不在游戏里」只能靠读 VPK 目录树回答。
coord2map.mjs 里长期挂着 `models/props_de_prodigy/concretebags*.mdl` 这类
少一级目录的错路径，vbsp 只会打一行 `Error loading studio model`，
道具进游戏就静默消失——这个工具就是用来提前抓住这种错的。

【VPK 目录树的真实结构（实测 L4D2 pak01_dir.vpk，v1，22,273 条）】
它不是「每条记录都写扩展名/路径/文件名」，而是分三层嵌套、同层内省略重复字段：

    <扩展名>\0            ← 换扩展名时写一次
      <路径>\0            ← 换目录时写一次（可空，表示根目录）
        <文件名>\0 crc(4) preload(2) archive_index(2) offset(4) length(4) FFFF [preload 数据]
        <文件名>\0 ...
        \0               ← 空文件名 = 本目录结束
      <路径>\0 ...
      \0                 ← 空路径 = 本扩展名结束
    <扩展名>\0 ...
    \0                   ← 空扩展名 = 整棵树结束

按这个结构走完，指针必须刚好落在「12 字节头 + tree_size」处；
本工具会断言这一点，走不满或超出就报错，避免解析错位后给出假结论。

用法：
  python vpk_model_check.py --find sandbag            # 按关键词找 .mdl
  python vpk_model_check.py --find pallet --max 40
  python vpk_model_check.py --hull models/props/de_prodigy/wood_pallet_01.mdl
  python vpk_model_check.py --hull a.mdl b.mdl        # 可一次查多个
  python vpk_model_check.py --flags a.mdl b.mdl       # 读 studiohdr.flags，看能不能当 prop_static

--flags 读 studiohdr_t 偏移 152 的 flags。第 0x0010 位是 STUDIOHDR_FLAGS_STATIC_PROP：
没有这一位的模型只能当 prop_physics，硬塞给 prop_static 会被 vbsp 逐条
`must be used on a dynamic entity (i.e. prop_physics). Deleted.` 静默删掉。
挑替代模型时先看这一位，能省掉一轮编译试错。

--hull 除了查存在性，还读 studiohdr 的 hull_min/hull_max（偏移 104/116，各 3 个 float）。
hull_min.z 接近 0 说明模型底面就压在原点上，此时 prop_static 的 origin 应该贴地；
若代码写成 origin = 地面 +26，那就是悬空 26 单位（约 0.66 m）——用户反复说过
「道具别浮着」，这个数值就是判断依据。
"""

import argparse
import struct
import sys
from pathlib import Path

GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
DIR_VPK = GAME_DIR / "pak01_dir.vpk"
VPK_SIGNATURE = 0x55AA1234

# studiohdr_t 偏移 152 = flags；第 0x0010 位 = STUDIOHDR_FLAGS_STATIC_PROP
FLAGS_OFFSET = 152
FLAG_STATIC_PROP = 0x0010


def read_flags(mdl_bytes: bytes):
    """读 studiohdr_t.flags（偏移 152），返回整数值；字节不够返回 None。"""
    if len(mdl_bytes) < FLAGS_OFFSET + 4:
        return None
    return struct.unpack_from("<i", mdl_bytes, FLAGS_OFFSET)[0]


def parse_vpk_tree(vpk_path: Path):
    """解析 VPK 目录树，返回 {内部路径小写: (archive_index, offset, length)}。

    只处理 v1/v2 的 12/28 字节头；结构见文件头注释。
    """
    raw = vpk_path.read_bytes()
    sig, version, tree_size = struct.unpack_from("<III", raw, 0)
    if sig != VPK_SIGNATURE:
        raise SystemExit(f"不是 VPK 文件：{vpk_path}")
    header_size = 12 if version == 1 else 28
    pos, end = header_size, header_size + tree_size

    def cstr(p):
        """读一个 \\0 结尾字符串，返回 (bytes, 下一位置)。"""
        e = raw.index(b"\0", p)
        return raw[p:e], e + 1

    entries = {}
    while pos < end:
        ext, pos = cstr(pos)
        if ext == b"":
            break                        # 整棵树结束
        while pos < end:
            path, pos = cstr(pos)
            if path == b"":
                break                    # 本扩展名结束
            while pos < end:
                name, pos = cstr(pos)
                if name == b"":
                    break                # 本目录结束
                crc, preload, archive_index, offset, length = struct.unpack_from("<IHHII", raw, pos)
                pos += 16
                term = struct.unpack_from("<H", raw, pos)[0]
                pos += 2
                if term != 0xFFFF:
                    raise SystemExit(f"目录树结构异常：文件名 {name!r} 的终止符不是 0xFFFF")
                pos += preload
                full = (path + b"/" + name if path else name) + b"." + ext
                entries[full.decode("utf-8", "replace").lower()] = (archive_index, offset, length)
    if pos != end:
        raise SystemExit(f"目录树没有刚好走满：pos={pos} end={end} 差 {end - pos} 字节")
    return entries, raw, header_size, tree_size


def read_entry(entries, raw, header_size, tree_size, internal: str):
    """取出文件字节。

    返回 (bytes 或 None, 是否存在)。L4D2 的模型基本都在分卷包 pak01_000.vpk / pak01_001.vpk ……
    里（archive_index != 0x7FFF），此时按 index 去对应分卷包按偏移读；
    只有 archive_index == 0x7FFF 的才在本 _dir.vpk 内。
    """
    key = internal.lower()
    if key not in entries:
        return None, False
    archive_index, offset, length = entries[key]
    if archive_index == 0x7FFF:
        start = header_size + tree_size + offset
        return raw[start:start + length], True
    # 分卷包：pak01_009.vpk 这种三位编号
    vol = DIR_VPK.with_name(f"pak01_{archive_index:03d}.vpk")
    if not vol.exists():
        return None, True
    with open(vol, "rb") as f:
        f.seek(offset)
        return f.read(length), True


def read_hull(mdl_bytes: bytes):
    """读 studiohdr_t 的 hull_min / hull_max 与第一个 texture 名。"""
    if len(mdl_bytes) < 128:
        return None
    name = mdl_bytes[12:76].split(b"\0")[0].decode("ascii", "replace")
    hmin = struct.unpack_from("<3f", mdl_bytes, 104)
    hmax = struct.unpack_from("<3f", mdl_bytes, 116)
    return name, hmin, hmax


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--find", help="按关键词搜索 .mdl 路径（不区分大小写）")
    ap.add_argument("--max", type=int, default=60, help="--find 最多输出条数")
    ap.add_argument("--hull", nargs="+", help="查这些模型是否存在并读包围盒")
    ap.add_argument("--scan", nargs="+", help="扫描源码文件里出现的所有 models/*.mdl，逐个核对")
    ap.add_argument("--flags", nargs="+", help="查这些模型能否作 prop_static（读 studiohdr.flags 的 0x0010 位）")
    args = ap.parse_args()
    if not args.find and not args.hull and not args.scan and not args.flags:
        ap.print_help()
        return 1
    if not DIR_VPK.exists():
        raise SystemExit(f"找不到 {DIR_VPK}")

    entries, raw, header_size, tree_size = parse_vpk_tree(DIR_VPK)
    mdl = sorted(k for k in entries if k.endswith(".mdl"))
    print(f"VPK: {DIR_VPK.name}  {DIR_VPK.stat().st_size:,} B  条目 {len(entries):,}  其中 .mdl {len(mdl):,}  （目录树已走满）")

    if args.scan:
        import re
        pat = re.compile(r"models/[A-Za-z0-9_./\-]+\.mdl")
        for f in args.scan:
            txt = Path(f).read_text(encoding="utf-8", errors="replace")
            found = sorted(set(pat.findall(txt)))          # 去重后逐个核对
            miss = [p for p in found if p.lower() not in entries]
            print(f"\n[scan] {Path(f).name}：出现 {len(found)} 个不同模型路径，缺失 {len(miss)} 个")
            for p in miss:
                fixed = p.replace("models/props_", "models/props/", 1)
                tip = "  → 正确写法：" + fixed if fixed.lower() in entries else ""
                print(f"  ❌ {p}{tip}")
            if not miss:
                print("  ✅ 全部存在")

    if args.find:
        kw = args.find.lower()
        hits = [k for k in mdl if kw in k]
        print(f"\n[find] '{args.find}' 命中 {len(hits)} 条")
        for k in hits[: args.max]:
            print("  " + k)
        if len(hits) > args.max:
            print(f"  …… 还有 {len(hits) - args.max} 条未显示")

    if args.hull:
        print("\n[hull] 逐个核对")
        for m in args.hull:
            key = m if m.lower().endswith(".mdl") else m + ".mdl"
            data, exists = read_entry(entries, raw, header_size, tree_size, key)
            if not exists:
                # 再试一次：把 models/props_xxx/ 还原成 models/props/xxx/（历史上最常见的错法）
                fixed = key.replace("models/props_", "models/props/", 1)
                alt, alt_exists = read_entry(entries, raw, header_size, tree_size, fixed)
                tip = f"  ！同名的正确路径存在：{fixed}" if alt_exists else ""
                print(f"  ❌ 不存在  {key}{tip}")
                continue
            if data is None:
                print(f"  ✅ 存在（分卷包未找到，未读 bbox）  {key}")
                continue
            h = read_hull(data)
            print(f"  ✅ 存在 {len(data):>9,} B  {key}")
            if h:
                name, hmin, hmax = h
                print(f"       name={name}")
                print(f"       hull_min=({hmin[0]:.1f}, {hmin[1]:.1f}, {hmin[2]:.1f})"
                      f"  hull_max=({hmax[0]:.1f}, {hmax[1]:.1f}, {hmax[2]:.1f})"
                      f"  高={hmax[2] - hmin[2]:.1f}")

    if args.flags:
        print("\n[flags] prop_static 可用性（0x0010 = STUDIOHDR_FLAGS_STATIC_PROP）")
        for m in args.flags:
            key = m if m.lower().endswith(".mdl") else m + ".mdl"
            data, exists = read_entry(entries, raw, header_size, tree_size, key)
            if not exists:
                print(f"  ❌ 不存在  {key}")
                continue
            if data is None:
                print(f"  ⚠️  分卷包未找到，读不到 flags  {key}")
                continue
            fl = read_flags(data)
            if fl is None:
                print(f"  ⚠️  文件太短，读不到 flags  {key}")
            elif fl & FLAG_STATIC_PROP:
                print(f"  ✅ 可作 prop_static  flags=0x{fl:08x}  {key}")
            else:
                print(f"  ⛔ 只能 prop_physics  flags=0x{fl:08x}  {key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
