# -*- coding: utf-8 -*-
"""
L4D2 .nav（导航网格）二进制解析器 —— 依据引擎源码的实际写盘顺序实现。

依据（源码根 D:\\L4D2_Work\\l4d2_src\\l4d2_src-main）：
  game\\server\\nav_file.cpp        CNavMesh::Save / CNavArea::Save（基础格式）
  game\\server\\terrornavfile.cpp  TerrorNavMesh::SaveCustomDataPreArea、TerrorNavArea::Save（L4D 专有段）
  game\\server\\nav_ladder.cpp      CNavLadder::Save
  game\\server\\nav_mesh.cpp        HidingSpot::Save
文件头：magic=0xFEEDFACE、version=16（NavCurrentVersion）、subVersion=14（Terror）
写盘顺序（与源码一一对应）：
  magic(u32) version(u32) subVersion(u32) bspSize(u32) isAnalyzed(u8)
  PlaceDirectory(u16 数量 + 每项 u16 长度 + 字符串 + u8 hasUnnamed)
  [subVersion>=8] ZombiePopulation（CUtlBuffer::PutString，即以 0 结尾的裸字符串）
  [subVersion>=8] FogPlaceDirectory（u16 数量 + 每项 u16 长度 + 字符串，无尾部布尔）
  areaCount(u32) + 每个区域（CNavArea::Save + TerrorNavArea::Save）
  ladderCount(u32) + 每把梯子（CNavLadder::Save）
  [subVersion>=7] 视野最大距离(f32)
用法：
  python nav_parser.py <x.nav>               # 打印摘要
  python nav_parser.py <x.nav> --json out.json
本文件所有函数均带中文注释，便于后续接进 M4 工程化。
"""
import json
import struct
import sys
from typing import Any, Dict, List

NAV_MAGIC = 0xFEEDFACE   # 源码 nav.h：NAV_MAGIC_NUMBER
NAV_VERSION = 16         # 源码 nav_file.cpp：NavCurrentVersion = 16
TERROR_SUBVER = 14       # 源码 terrornavfile.cpp：TerrorNavMesh::GetSubVersionNumber() 返回 14


class BinReader:
    """按字节游标读取的小端序读取器；任何越界都会抛异常，避免静默错位。"""

    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0

    def _take(self, n: int) -> bytes:
        if self.pos + n > len(self.data):
            raise ValueError("越界读取：pos=%d 需要 %d 字节，文件仅 %d 字节" % (self.pos, n, len(self.data)))
        chunk = self.data[self.pos:self.pos + n]
        self.pos += n
        return chunk

    def u8(self) -> int:
        return struct.unpack("<B", self._take(1))[0]

    def u16(self) -> int:
        return struct.unpack("<H", self._take(2))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self._take(4))[0]

    def i32(self) -> int:
        return struct.unpack("<i", self._take(4))[0]

    def f32(self) -> float:
        return struct.unpack("<f", self._take(4))[0]

    def vec3(self) -> List[float]:
        return [self.f32(), self.f32(), self.f32()]

    def cstring(self) -> str:
        """CUtlBuffer::PutString 在二进制模式下写入“字符串 + 结尾 0”，这里读到 0 为止。"""
        end = self.data.index(b"\x00", self.pos)
        text = self.data[self.pos:end].decode("latin1")
        self.pos = end + 1
        return text


def read_place_directory(r: BinReader) -> List[str]:
    """读取 Place 目录：u16 数量，之后每项 u16 长度 + 字符串。"""
    count = r.u16()
    names: List[str] = []
    for _ in range(count):
        length = r.u16()
        names.append(r._take(length).decode("latin1"))
    return names


def parse_area(r: BinReader) -> Dict[str, Any]:
    """解析单个导航区域：先 CNavArea::Save，再 TerrorNavArea::Save。"""
    area: Dict[str, Any] = {}
    # ---- CNavArea::Save（nav_file.cpp:224 起）----
    area["id"] = r.u32()                 # 区域 ID
    area["attr"] = r.i32()               # 属性位（NAV_MESH_SAVED_ATTRIBUTES 掩码后的值）
    area["nw"] = r.vec3()                # 西北角
    area["se"] = r.vec3()                # 东南角
    area["ne_z"] = r.f32()               # 东北角高度（隐式角）
    area["sw_z"] = r.f32()               # 西南角高度（隐式角）

    # 四个方向（NORTH/EAST/SOUTH/WEST）的连接列表
    dirs = ["north", "east", "south", "west"]
    conn: Dict[str, List[int]] = {}
    for name in dirs:
        n = r.u32()
        conn[name] = [r.u32() for _ in range(n)]
    area["connect"] = conn

    # 掩体点：u8 数量 + 每个 (u32 id, 3*float 坐标, u8 标志)
    hiding_count = r.u8()
    hiding: List[Dict[str, Any]] = []
    for _ in range(hiding_count):
        hiding.append({"id": r.u32(), "pos": r.vec3(), "flags": r.u8()})
    area["hiding"] = hiding

    # 遭遇路径：u32 数量 + 每条 (u32 起点区, u8 方向, u32 终点区, u8 方向, u8 点数量, 每点 u32+u8)
    encounter_count = r.u32()
    for _ in range(encounter_count):
        r.u32(); r.u8(); r.u32(); r.u8()
        spot_count = r.u8()
        for _ in range(spot_count):
            r.u32(); r.u8()

    area["place"] = r.u16()              # Place 目录索引

    # 梯子连接：只有两个方向（LADDER_UP / LADDER_DOWN，见 nav_ladder.h 的 NUM_LADDER_DIRECTIONS=2），
    # 每个方向 u32 数量 + 数量个梯子 ID。这里若误按 4 个方向读，会把后面的字节当成巨大计数而冲出文件末。
    ladder_conn: List[List[int]] = []
    for _ in range(2):
        n = r.u32()
        ladder_conn.append([r.u32() for _ in range(n)])
    area["ladder_conn"] = ladder_conn

    area["earliest"] = [r.f32(), r.f32()]  # 两队最早占领时间（MAX_NAV_TEAMS=2）
    area["light"] = [r.f32(), r.f32(), r.f32(), r.f32()]  # 四角光照强度

    # ---- TerrorNavArea::Save（terrornavfile.cpp:146 起）----
    area["spawn_attr"] = r.u32()         # 生成属性位
    area["fog_place"] = r.u16()          # 雾天气 Place 索引
    vis_count = r.u32()                  # 可见区域集合
    visible = []
    for _ in range(vis_count):
        visible.append({"index": r.u32(), "type": r.u8()})
    area["visible"] = visible
    area["inherit_vis"] = r.u32()        # 继承可见性的来源区域 ID

    # 派生字段：包围盒尺寸与中心（台账与审计用）
    area["size_x"] = abs(area["se"][0] - area["nw"][0])
    area["size_y"] = abs(area["se"][1] - area["nw"][1])
    area["center"] = [
        (area["nw"][0] + area["se"][0]) / 2.0,
        (area["nw"][1] + area["se"][1]) / 2.0,
        (area["nw"][2] + area["se"][2]) / 2.0,
    ]
    return area


def parse_ladder(r: BinReader) -> Dict[str, Any]:
    """解析单把导航梯子（CNavLadder::Save，nav_ladder.cpp:469 起）。"""
    return {
        "id": r.u32(),
        "width": r.f32(),
        "top": r.vec3(),
        "bottom": r.vec3(),
        "length": r.f32(),
        "dir": r.u32(),
        "conn": [r.u32() for _ in range(5)],  # 上-前/上-左/上-右/上-后/下
    }


def parse_nav(path: str) -> Dict[str, Any]:
    """解析整份 .nav，返回可 JSON 序列化的字典；末尾必须刚好读到文件末。"""
    with open(path, "rb") as fh:
        data = fh.read()

    r = BinReader(data)
    header: Dict[str, Any] = {}
    header["magic"] = r.u32()
    header["version"] = r.u32()
    header["sub_version"] = r.u32()
    header["bsp_size"] = r.u32()
    header["analyzed"] = r.u8()

    if header["magic"] != NAV_MAGIC:
        raise ValueError("magic 不是 0xFEEDFACE：0x%08X" % header["magic"])
    if header["version"] != NAV_VERSION:
        raise ValueError("版本不是 16：%d" % header["version"])

    header["places"] = read_place_directory(r)
    header["has_unnamed_places"] = r.u8()

    # subVersion>=8 才有 L4D 专有段（terrornavfile.cpp:508）
    if header["sub_version"] >= 8:
        if header["sub_version"] >= 12:
            header["zombie_population"] = r.cstring()
        header["fog_places"] = read_place_directory(r)

    area_count = r.u32()
    areas = [parse_area(r) for _ in range(area_count)]

    ladder_count = r.u32()
    ladders = [parse_ladder(r) for _ in range(ladder_count)]

    # subVersion>=7 的尾部：视野最大距离
    if header["sub_version"] >= 7:
        header["nav_max_view_distance"] = r.f32()

    if r.pos != len(data):
        raise ValueError("解析结束位置 %d 与文件长度 %d 不一致（结构可能错位）" % (r.pos, len(data)))

    return {
        "file": path,
        "bytes": len(data),
        "header": header,
        "areas": areas,
        "ladders": ladders,
    }


def summarize(nav: Dict[str, Any]) -> str:
    """生成一行摘要，便于批量巡检。"""
    h = nav["header"]
    return "magic=0x%08X ver=%d sub=%d bsp=%d areas=%d ladders=%d bytes=%d" % (
        h["magic"], h["version"], h["sub_version"], h["bsp_size"],
        len(nav["areas"]), len(nav["ladders"]), nav["bytes"],
    )


def main(argv: List[str]) -> int:
    if len(argv) < 2:
        print("用法：python nav_parser.py <x.nav> [--json 输出路径] [--limit N]")
        return 2

    path = argv[1]
    out_json = None
    limit = 3
    if "--json" in argv:
        out_json = argv[argv.index("--json") + 1]
    if "--limit" in argv:
        limit = int(argv[argv.index("--limit") + 1])

    nav = parse_nav(path)
    print(summarize(nav))
    for a in nav["areas"][:limit]:
        print("  area %d attr=0x%08X nw=%s se=%s size=%.1f x %.1f z=%.2f" % (
            a["id"], a["attr"] & 0xFFFFFFFF, a["nw"], a["se"], a["size_x"], a["size_y"], a["center"][2]))

    if out_json:
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(nav, fh, ensure_ascii=False)
        print("已写出：" + out_json)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
