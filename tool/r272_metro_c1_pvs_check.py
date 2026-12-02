# -*- coding: utf-8 -*-
"""R272：metro_c1 PVS 解压核验（只读）。

目的：
1. 读取工程与游戏 BSP，确认两者同哈希；
2. 解析 VISIBILITY lump 的 cluster_count、压缩字节数；
3. 交给 srctools 解压，统计 PVS/PAS 的非零字节、非零 bit、全零行与自可见 bit；
4. 明确回答“2,358,668 B 的 PVS 解压后是否全零”。

本脚本不写 BSP、不编译、不启动游戏，只输出 JSON 审计。
"""
from __future__ import annotations

import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
MAP = "metro_c1"
PROJ_BSP = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
GAME_BSP = GAME / "left4dead2" / "maps" / f"{MAP}.bsp"
PROJ_NAV = ROOT / "maps" / "campaign" / f"{MAP}.nav"
GAME_NAV = GAME / "left4dead2" / "maps" / f"{MAP}.nav"
OUT = ROOT / "reports" / "r272_metro_c1_pvs_check.json"


def sha256(path: Path) -> str:
    """按块计算 SHA256，避免大 BSP 一次性读入额外内存。"""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def file_meta(path: Path) -> dict:
    """返回文件大小、mtime、哈希；缺失时明确标记。"""
    if not path.exists():
        return {"path": str(path), "exists": False}
    st = path.stat()
    return {
        "path": str(path),
        "exists": True,
        "bytes": st.st_size,
        "mtime": st.st_mtime_ns,
        "sha256": sha256(path),
    }


def bitmap_stats(rows: list[bytearray], cluster_count: int) -> dict:
    """统计解压后的位图，不把“压缩块存在”误当成“PVS 可用”。"""
    if not rows:
        return {
            "rows": 0,
            "bytes_per_row": 0,
            "decoded_bytes": 0,
            "set_bits": 0,
            "zero_bytes": 0,
            "zero_rows": 0,
            "full_rows": 0,
            "self_visible_bits": 0,
            "all_zero": True,
        }

    bytes_per_row = len(rows[0])
    total_bytes = sum(len(row) for row in rows)
    total_bits = total_bytes * 8
    set_bits = 0
    zero_bytes = 0
    zero_rows = 0
    full_rows = 0
    self_bits = 0

    for row in rows:
        row_bits = sum(byte.bit_count() for byte in row)
        set_bits += row_bits
        if row_bits == 0:
            zero_rows += 1
        if row_bits == len(row) * 8:
            full_rows += 1
        zero_bytes += sum(1 for byte in row if byte == 0)

    # 自可见位：第 i 个 cluster 的位图里，第 i 位是否为 1。
    for i in range(min(cluster_count, len(rows))):
        byte_index = i // 8
        bit_index = i % 8
        if byte_index < len(rows[i]) and (rows[i][byte_index] & (1 << bit_index)):
            self_bits += 1

    return {
        "rows": len(rows),
        "bytes_per_row": bytes_per_row,
        "decoded_bytes": total_bytes,
        "total_bits": total_bits,
        "set_bits": set_bits,
        "set_bit_ratio": round(set_bits / total_bits, 6) if total_bits else 0.0,
        "zero_bytes": zero_bytes,
        "zero_rows": zero_rows,
        "full_rows": full_rows,
        "self_visible_bits": self_bits,
        "all_zero": set_bits == 0,
    }


def inspect_bsp(path: Path) -> dict:
    """读取一张 BSP，输出 PVS/PAS 解压统计与实体/道具/叶子计数。"""
    bsp = BSPFile(path)
    raw_vis = bsp.get_lump(BSP_LUMPS.VISIBILITY)
    cluster_count = struct.unpack_from("<i", raw_vis, 0)[0] if raw_vis else 0
    vis = bsp.visibility
    pvs_rows = vis.potentially_visible if vis else []
    pas_rows = vis.potentially_audible if vis else []
    ents = bsp.ents.entities
    props = list(bsp.props)
    classes = Counter(str(ent["classname"]) for ent in ents)

    result = {
        "path": str(path),
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
        "vis_lump_bytes": len(raw_vis),
        "vis_header_cluster_count": cluster_count,
        "vis_parsed": vis is not None,
        "pvs": bitmap_stats(pvs_rows, cluster_count),
        "pas": bitmap_stats(pas_rows, cluster_count),
        "leaves": len(bsp.visleafs),
        "entities": len(ents),
        "static_props": len(props),
        "classes_sample": dict(sorted(classes.items())[:12]),
    }
    return result


def main() -> int:
    proj_meta = file_meta(PROJ_BSP)
    game_meta = file_meta(GAME_BSP)
    nav_proj = file_meta(PROJ_NAV)
    nav_game = file_meta(GAME_NAV)
    result = {
        "round": "R272",
        "map": MAP,
        "project_bsp": proj_meta,
        "game_bsp": game_meta,
        "project_nav": nav_proj,
        "game_nav": nav_game,
        "same_bsp_hash": proj_meta.get("sha256") == game_meta.get("sha256"),
        "same_nav_hash": nav_proj.get("sha256") == nav_game.get("sha256"),
    }

    if proj_meta.get("exists"):
        result["project_parsed"] = inspect_bsp(PROJ_BSP)
    if game_meta.get("exists"):
        result["game_parsed"] = inspect_bsp(GAME_BSP)

    # 验收口径：解压后 PVS 至少存在一个非零字节/位，且自可见位不能全为 0。
    proj_pvs = result.get("project_parsed", {}).get("pvs", {})
    result["verdict"] = {
        "pvs_lump_nonempty": bool(result.get("project_parsed", {}).get("vis_lump_bytes", 0)),
        "pvs_decoded_all_zero": bool(proj_pvs.get("all_zero", True)),
        "pvs_has_self_visibility": int(proj_pvs.get("self_visible_bits", 0)) > 0,
        "pvs_pass": bool(
            result.get("project_parsed", {}).get("vis_lump_bytes", 0)
            and not proj_pvs.get("all_zero", True)
            and int(proj_pvs.get("self_visible_bits", 0)) > 0
        ),
    }

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"WROTE {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
