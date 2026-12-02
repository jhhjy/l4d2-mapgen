# -*- coding: utf-8 -*-
"""R282 metro NAV 头审计（只读）

用途：在把游戏侧 NAV 复制回工程之前，先核对 NAV 头的
magic / version / subversion / bsp_size 是否与目标 BSP 完全一致。
只读，不写任何文件。
"""
import hashlib
import os
import struct

WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2"

CASES = [
    ("metro_c2", os.path.join(WS, "maps", "campaign", "metro_c2.bsp"),
     os.path.join(GAME, "maps", "metro_c2.bsp"),
     os.path.join(GAME, "maps", "metro_c2.nav")),
    ("metro_c3", os.path.join(WS, "maps", "campaign", "metro_c3.bsp"),
     os.path.join(GAME, "maps", "metro_c3.bsp"),
     os.path.join(GAME, "maps", "metro_c3.nav")),
]


def sha256(path: str) -> str:
    """计算文件的 SHA256，用于确认两侧 BSP 是否同一份。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def nav_header(path: str):
    """解析 NAV 头前 40 字节。

    L4D2 nav 头字段（小端）：magic(4) version(4) subversion(4) bsp_size(4)
    随后 4 字节在 v16 里通常是 analyzed 标志与保留位，这里一并打印原始字节。
    """
    with open(path, "rb") as f:
        raw = f.read(40)
    magic, ver, sub, bsp_size = struct.unpack_from("<IIII", raw, 0)
    return {
        "magic": magic,
        "magic_hex": "0x%08X" % magic,
        "version": ver,
        "subversion": sub,
        "bsp_size": bsp_size,
        "next4_hex": raw[16:20].hex().upper(),
        "next4_uint": struct.unpack_from("<I", raw, 16)[0],
        "bytes": len(raw),
    }


def main():
    for name, proj_bsp, game_bsp, game_nav in CASES:
        print("=" * 78)
        print("图:", name)
        for label, p in (("工程 campaign BSP", proj_bsp), ("游戏 BSP", game_bsp), ("游戏 NAV", game_nav)):
            if os.path.exists(p):
                print("  %-14s %12d B  %s" % (label, os.path.getsize(p), p))
            else:
                print("  %-14s %12s  %s" % (label, "MISSING", p))

        if not (os.path.exists(proj_bsp) and os.path.exists(game_bsp) and os.path.exists(game_nav)):
            print("  >> 有文件缺失，跳过比对")
            continue

        proj_sz = os.path.getsize(proj_bsp)
        game_sz = os.path.getsize(game_bsp)
        print("  BSP 尺寸: 工程 %d / 游戏 %d / 一致=%s" % (proj_sz, game_sz, proj_sz == game_sz))
        h1, h2 = sha256(proj_bsp), sha256(game_bsp)
        print("  BSP SHA256 工程=%s" % h1)
        print("  BSP SHA256 游戏=%s" % h2)
        print("  BSP 同哈希=%s" % (h1 == h2))

        hdr = nav_header(game_nav)
        print("  NAV 头: magic=%s version=%d subversion=%d bsp_size=%d"
              % (hdr["magic_hex"], hdr["version"], hdr["subversion"], hdr["bsp_size"]))
        print("  NAV 头 next4: %s (uint=%d)" % (hdr["next4_hex"], hdr["next4_uint"]))

        ok_magic = hdr["magic"] == 0xFEEDFACE
        ok_ver = hdr["version"] == 16
        ok_bsp = hdr["bsp_size"] == proj_sz
        print("  判定: magic_ok=%s version_ok=%s bsp_size_matches_project=%s"
              % (ok_magic, ok_ver, ok_bsp))
        if ok_magic and ok_ver and ok_bsp and h1 == h2:
            print("  >> 可以字节级复制到工程 maps\\campaign\\%s.nav" % name)
        else:
            print("  >> 不满足复制条件，需人工复核")


if __name__ == "__main__":
    main()
