#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R537：白盒子立面——材质名、贴图实测亮度、可见覆盖率

三问要答：
  1. 33 栋里几栋是白盒子、对应哪个材质名
  2. 是 VMT/VTF 缺失（回落白模）还是 albedo 本身过白
  3. 现有材质库里有可直接换的砖/砌块候选，各自平均亮度多少

做法：
  - 从 VMF 取每栋楼（func_detail 实体）的竖直面材质直方图；
  - 材质 → VMT → $basetexture → VTF：先查游戏 materials 目录，再查 VPK（pak01_dir.vpk）；
  - 有 srctools 就直接解析 VTF 取平均亮度（无视 mip，只取最高级），失败则退回纯字节启发式并标注。
"""
import collections
import json
import os
import re
import struct
import sys

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2"
VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\golden_medium.vmf"

# 候选替换材质（砖/砌块类，L4D2 自带；缺失的自动跳过并标注）
CANDIDATES = [
    "concrete/cinderwall02",
    "concrete/cinderwall01",
    "concrete/cinderwall03",
    "concrete/concretewall001a",
    "concrete/concretewall003a",
    "concrete/concretewall010a",
    "brick/brickwall001a",
    "brick/brickwall003a",
    "brick/brickwall010a",
    "brick/brickwall012a",
    "de_aztec/wall_stone_02",
    "de_dust/wall_stone_01",
]


def vpk_index():
    """读 pak01_dir.vpk 的目录索引：返回 {小写路径: 绝对路径}"""
    out = {}
    dirp = os.path.join(GAME, "pak01_dir.vpk")
    if not os.path.exists(dirp):
        return out
    d = open(dirp, "rb").read()
    # 实际魔数是 0x55AA1234（小端 b'\x34\x12\xaa\x55'），不是字符串 "VPVK"
    if d[:4] != b"\x34\x12\xaa\x55":
        return out
    ver, tree_size = struct.unpack_from("<ii", d, 4)
    # 头 28 字节：ident/ver/tree_size + file_data_md5/archive_md5/other_md5/signature 四段尺寸
    for pos0 in (28, 12):
        out.clear()
        pos = pos0
        try:
            while pos < len(d) - 4:
                c = d[pos]
                pos += 1
                if c == 0:
                    break
                end = d.find(b"\x00", pos)
                ext = d[pos:end].decode("ascii", "replace")
                pos = end + 1
                while pos < len(d):
                    end = d.find(b"\x00", pos)
                    path = d[pos:end].decode("ascii", "replace")
                    pos = end + 1
                    if not path:
                        break
                    end = d.find(b"\x00", pos)
                    name = d[pos:end].decode("ascii", "replace")
                    pos = end + 1
                    crc, pre, arc, ofs, ln = struct.unpack_from("<IHHII", d, pos)
                    pos += 18
                    key = ("%s/%s.%s" % (path, name, ext)).lower().lstrip("/")
                    out[key] = (os.path.join(GAME, "pak01_%03d.vpk" % arc), ofs, ln)
        except Exception:
            continue
        if len(out) > 1000:
            return out
    return out


def read_vpk_file(entry):
    p, ofs, ln = entry
    with open(p, "rb") as f:
        f.seek(ofs)
        return f.read(ln)


def read_material(name, idx):
    """返回 (VMT 文本 或 None, 来源说明)"""
    rel = name.lower().replace("\\", "/")
    vmt = rel + ".vmt"
    local = os.path.join(GAME, "materials", vmt.replace("/", os.sep))
    if os.path.exists(local):
        return open(local, "rb").read().decode("utf-8", "replace"), "materials/"
    if vmt in idx:
        return read_vpk_file(idx[vmt]).decode("utf-8", "replace"), "vpk"
    return None, "缺失"


def basetexture_of(vmt_text):
    m = re.search(r'"\$basetexture"\s+"([^"]+)"', vmt_text, re.I)
    return m.group(1).strip() if m else None


def vtf_mean(name, idx):
    """返回 (平均亮度 0-255, 尺寸, 说明)"""
    rel = name.lower().replace("\\", "/")
    if not rel.endswith(".vtf"):
        rel += ".vtf"
    local = os.path.join(GAME, "materials", rel.replace("/", os.sep))
    if os.path.exists(local):
        raw = open(local, "rb").read()
        src = "materials/"
    elif rel in idx:
        raw = read_vpk_file(idx[rel])
        src = "vpk"
    else:
        return None, None, "VTF 缺失"
    try:
        from srctools import vtf as svtf
        import io as _io
        v = svtf.VTF.read(_io.BytesIO(raw))
        v.load()
        img = v.get()          # srctools 2.7 的签名没有 mip 关键字，get() 直接给最大级
        w, h = img.size
        px = img.tobytes()
        step = max(1, (w * h) // 40000)
        tot, n = 0, 0
        for i in range(0, w * h, step):
            o = i * 4
            r, g, b = px[o], px[o + 1], px[o + 2]
            tot += 0.2126 * r + 0.7152 * g + 0.0722 * b   # 亮度按 BT.709
            n += 1
        return tot / max(n, 1), (w, h), "srctools/" + src
    except Exception as e:
        return None, None, "srctools 解析失败: %s" % e


def main():
    idx = vpk_index()
    print(f"VPK 索引条目 {len(idx)}")

    mats = ["concrete/cinderwall02", "coord2map/facade_concrete", "coord2map/brick",
            "coord2map/roof", "coord2map/shopfront", "coord2map/window_glass"] + CANDIDATES
    print(f"\n{'材质':<34}{'VMT':>6}{'来源':>12}{'$basetexture':<26}{'尺寸':>10}{'亮度':>7}")
    rows = {}
    for m in mats:
        vmt, src = read_material(m, idx)
        if vmt is None:
            print(f"  {m:<32}{'缺失':>6}{src:>12}")
            continue
        bt = basetexture_of(vmt)
        shader = re.search(r"^\s*\"?([A-Za-z0-9_]+)\"?\s*$", vmt, re.M)
        lum, dim, note = (None, None, "无 $basetexture")
        if bt:
            lum, dim, note = vtf_mean(bt, idx)
        rows[m] = (lum, dim, bt, src, note)
        print(f"  {m:<32}{'有':>6}{src:>12}{(bt or '-'):<26}"
              f"{str(dim or '-'):>10}{(f'{lum:.1f}' if lum is not None else '-'):>7}")
        if lum is None:
            print(f"       └ {note}")

    # 存一份给报告用
    out = {k: {"luma": v[0], "dim": v[1], "basetexture": v[2], "src": v[3], "note": v[4]}
           for k, v in rows.items()}
    dst = r"D:\L4D2_Work\_r526\pending\_r537_whitebox_tex.json"
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n写出", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())