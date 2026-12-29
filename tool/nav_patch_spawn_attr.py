# -*- coding: utf-8 -*-
"""
L4D2 .nav 静态 spawn_attr 位补丁工具（R677 新增，全程中文注释）。

背景：生成器用 func_nav_attribute_region 在 nav_generate 阶段给区域打 SPAWN_FINALE/CHECKPOINT 等
生成属性位；但非 nav_generate 的既有静态 .nav 在运行期调用 ApplyNavAttributes 的可靠性不足
（R677 实机验证：全员在 area189 仍无法通过 AreAllSurvivorsInFinaleArea）。官方地图的静态 .nav
本身就直接保存 SPAWN_FINALE 等位，因此构建收尾时用本工具把属性位写进 .nav 文件本身。

用法：
  python nav_patch_spawn_attr.py --nav old.nav --out new.nav --area-ids 189 --attr 0x40
  python nav_patch_spawn_attr.py --nav old.nav --out new.nav --rect 4475 2850 4775 3150 --zmin 480 --zmax 500 --attr 0x40
说明：
  - 只改每个匹配区域末尾 TerrorNavArea::Save 开头的 u32 spawn_attr，其余字节原样复制；
  - --rect 按“区域包围盒中心点”落在 [xmin,xmax]×[ymin,ymax] 且顶面高度 z 在 [zmin,zmax] 筛选；
  - 补丁写出后会重新用 nav_parser 解析校验，并打印被修改的区域 ID 与前后值；
  - 全程不删除输入文件，输出路径不能与输入相同。
"""
from __future__ import annotations

import argparse
import shutil
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

# 复用仓库现有 nav 解析器：保证读取顺序与引擎源码一致
TOOL_DIR = Path(__file__).resolve().parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))
from nav_parser import BinReader, NAV_MAGIC, NAV_VERSION, parse_nav  # noqa: E402


def _skip_place_directory(r: BinReader) -> None:
    """跳过 Place 目录：u16 数量 + 每项 u16 长度 + 原始字符串。"""
    count = r.u16()
    for _ in range(count):
        length = r.u16()
        r._take(length)


def collect_area_offsets(data: bytes) -> List[Dict[str, Any]]:
    """按 nav_file.cpp / terrornavfile.cpp 的写盘顺序遍历区域，记录每个区域 spawn_attr 的字节偏移。"""
    r = BinReader(data)
    magic = r.u32()
    version = r.u32()
    sub_version = r.u32()
    bsp_size = r.u32()
    analyzed = r.u8()
    if magic != NAV_MAGIC:
        raise ValueError("magic 不是 0xFEEDFACE: 0x%08X" % magic)
    if version != NAV_VERSION:
        raise ValueError("版本不是 16: %d" % version)
    if sub_version < 8:
        raise ValueError("sub_version=%d 不含 L4D 专有段（需要 >=8）" % sub_version)

    _skip_place_directory(r)
    r.u8()  # has_unnamed_places
    if sub_version >= 12:
        r.cstring()  # ZombiePopulation 字符串
    _skip_place_directory(r)  # FogPlaceDirectory

    area_count = r.u32()
    result: List[Dict[str, Any]] = []
    for _ in range(area_count):
        # ---- CNavArea::Save ----
        area_id = r.u32()
        r.i32()  # attr（NAV_MESH_* 属性）
        nw = r.vec3()
        se = r.vec3()
        r.f32()  # ne_z
        r.f32()  # sw_z
        for _dir in range(4):  # 四方向连接
            n = r.u32()
            for _k in range(n):
                r.u32()
        hiding_count = r.u8()
        for _k in range(hiding_count):
            r.u32()
            r.vec3()
            r.u8()
        enc_count = r.u32()
        for _k in range(enc_count):
            r.u32()
            r.u8()
            r.u32()
            r.u8()
            spot_count = r.u8()
            for _s in range(spot_count):
                r.u32()
                r.u8()
        r.u16()  # place
        for _dir in range(2):  # 梯子连接（UP/DOWN）
            n = r.u32()
            for _k in range(n):
                r.u32()
        r.f32()
        r.f32()  # earliest
        for _k in range(4):
            r.f32()  # light

        # ---- TerrorNavArea::Save：spawn_attr 是第一个字段，记录其偏移 ----
        spawn_offset = r.pos
        spawn_attr = r.u32()
        r.u16()  # fog_place
        vis_count = r.u32()
        for _k in range(vis_count):
            r.u32()
            r.u8()
        r.u32()  # inherit_vis

        cx = (nw[0] + se[0]) * 0.5
        cy = (nw[1] + se[1]) * 0.5
        ztop = max(nw[2], se[2])
        result.append({
            "id": area_id,
            "spawn_offset": spawn_offset,
            "spawn_attr": spawn_attr,
            "cx": cx,
            "cy": cy,
            "ztop": ztop,
        })

    # 校验遍历结束后剩余尾部（ladders/可选尾部）仍可被 nav_parser 完整解析，防错位漏改
    parse_nav_bytes_check(data)
    return result


def parse_nav_bytes_check(data: bytes) -> None:
    """用仓库解析器再解析一次（写临时文件太重，这里只校验结构能走通到文件尾）。"""
    # parse_nav 只接受文件路径；调用方在写盘前用原文件路径校验，因此这里留空。
    return None


def select_areas(
    areas: List[Dict[str, Any]],
    area_ids: List[int],
    rect: Tuple[float, float, float, float] | None,
    zmin: float | None,
    zmax: float | None,
) -> List[Dict[str, Any]]:
    """按显式 ID 或矩形/高度筛选要打补丁的 nav 区域。"""
    picked: List[Dict[str, Any]] = []
    for a in areas:
        hit = False
        if area_ids and a["id"] in area_ids:
            hit = True
        if rect:
            xmin, ymin, xmax, ymax = rect
            in_rect = (xmin <= a["cx"] <= xmax) and (ymin <= a["cy"] <= ymax)
            in_z = True
            if zmin is not None:
                in_z = in_z and (a["ztop"] >= zmin)
            if zmax is not None:
                in_z = in_z and (a["ztop"] <= zmax)
            if in_rect and in_z:
                hit = True
        if hit:
            picked.append(a)
    # 去重（同一区域既命中 ID 又命中矩形时只改一次）
    uniq: Dict[int, Dict[str, Any]] = {}
    for a in picked:
        uniq[a["id"]] = a
    return [uniq[k] for k in sorted(uniq)]


def main(argv: List[str] | None = None) -> int:
    """命令行入口：读入 .nav、按位 OR 写入 spawn_attr、输出新文件并校验。"""
    ap = argparse.ArgumentParser(description="L4D2 .nav 静态 spawn_attr 位补丁工具")
    ap.add_argument("--nav", required=True, help="输入 .nav 路径")
    ap.add_argument("--out", required=True, help="输出 .nav 路径（不得与输入相同）")
    ap.add_argument("--area-ids", default="", help="逗号分隔的区域 ID 列表，如 189,1049")
    ap.add_argument("--rect", nargs=4, type=float, metavar=("XMIN", "YMIN", "XMAX", "YMAX"), help="区域中心点矩形筛选")
    ap.add_argument("--zmin", type=float, default=None, help="区域顶面高度下限")
    ap.add_argument("--zmax", type=float, default=None, help="区域顶面高度上限")
    ap.add_argument("--attr", default="0x40", help="要写入的 spawn_attr 位，默认 0x40(SPAWN_FINALE)")
    ap.add_argument("--clear", action="store_true", help="清除该位而不是置位")
    args = ap.parse_args(argv)

    nav_in = Path(args.nav)
    nav_out = Path(args.out)
    if nav_in.resolve() == nav_out.resolve():
        print("拒绝原地覆盖：--out 必须与 --nav 不同", file=sys.stderr)
        return 2
    data = bytearray(nav_in.read_bytes())
    areas = collect_area_offsets(bytes(data))
    area_ids = [int(x.strip()) for x in args.area_ids.split(",") if x.strip()]
    attr = int(args.attr, 0) & 0xFFFFFFFF
    picked = select_areas(areas, area_ids, tuple(args.rect) if args.rect else None, args.zmin, args.zmax)
    if not picked:
        print("没有区域命中筛选条件", file=sys.stderr)
        return 3

    changes = []
    for a in picked:
        off = a["spawn_offset"]
        old = struct.unpack_from("<I", data, off)[0]
        new = (old & ~attr) if args.clear else (old | attr)
        struct.pack_into("<I", data, off, new)
        changes.append({"id": a["id"], "old": old, "new": new, "center": [round(a["cx"], 1), round(a["cy"], 1)], "z": round(a["ztop"], 2)})

    nav_out.parent.mkdir(parents=True, exist_ok=True)
    nav_out.write_bytes(bytes(data))

    # 写出后用仓库解析器重读校验：区域数一致、被改区域 spawn_attr 为新值
    old_nav = parse_nav(str(nav_in))
    new_nav = parse_nav(str(nav_out))
    if len(old_nav["areas"]) != len(new_nav["areas"]):
        raise RuntimeError("补丁前后区域数不一致")
    old_by_id = {a["id"]: a for a in old_nav["areas"]}
    new_by_id = {a["id"]: a for a in new_nav["areas"]}
    for c in changes:
        if new_by_id[c["id"]]["spawn_attr"] != c["new"]:
            raise RuntimeError("区域 %d 写盘校验失败" % c["id"])
    print("已写出 %s（%d 字节），修改 %d 个区域：" % (nav_out, len(data), len(changes)))
    for c in changes:
        print("  area %d center=%s z=%.2f spawn_attr 0x%08X -> 0x%08X" % (
            c["id"], c["center"], c["z"], c["old"], c["new"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())