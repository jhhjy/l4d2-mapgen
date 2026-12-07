# -*- coding: utf-8 -*-
"""
r444_vpk_verify.py —— 校验三类新装 VPK 内的 BSP/NAV 与工程侧文件是否字节一致。

口径：M1 第 14 条要求的「双端同哈希」，这里先覆盖「工程侧 ↔ 安装包」一段；
游戏侧加载验证仍需 smoke。
"""
import hashlib
import json
import sys
from pathlib import Path

from srctools.vpk import VPK

GEN = Path(r"D:\L4D2_Work\ALL15_gen")
OUT = Path(r"D:\L4D2_Work\R443_stage\r444_vpk_verify.json")
ADDONS = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons")

BASES = [
    ("maze", "all15_maze_r392full"),
    ("cruise", "all15_cruise_r354full"),
    ("skyisle", "all15_skyisle_r354full"),
    # R442 已重装的四类 ALL15，一并复核
    ("island", "all15_island_r429i"),
    ("wheat", "all15_wheat_r425w"),
    ("metro", "all15_metro_r426m"),
    ("highrise", "all15_highrise_r423h"),
]


def sha(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


def read_entry(vpk: VPK, name: str):
    """按完整内部路径读取 VPK 条目字节；找不到返回 None。"""
    try:
        obj = vpk[name]
    except Exception:
        return None
    # srctools 返回的是 FileR（文件对象），需要 read() 取字节
    if hasattr(obj, "read"):
        try:
            return obj.read()
        except Exception:
            return None
    if isinstance(obj, (bytes, bytearray)):
        return bytes(obj)
    return None


def main() -> int:
    rows = []
    for t, base in BASES:
        vpk_path = GEN / t / f"{base}_campaign.vpk"
        inst = ADDONS / vpk_path.name
        rec = {"type": t, "vpk": vpk_path.name, "vpk_size": vpk_path.stat().st_size,
               "addon_size": inst.stat().st_size if inst.exists() else 0, "items": []}
        v = VPK(vpk_path)
        for i in (1, 2, 3):
            for ext in ("bsp", "nav"):
                inner = f"maps/{base}_c{i}.{ext}"
                want = GEN / t / f"{base}_c{i}.{ext}"
                data = read_entry(v, inner)
                got = sha(data) if data is not None else None
                exp = sha(want.read_bytes()) if want.exists() else None
                rec["items"].append({"entry": inner, "vpk_sha1": got, "disk_sha1": exp,
                                     "match": bool(got and exp and got == exp),
                                     "size": len(data) if data is not None else 0})
        rec["all_match"] = all(x["match"] for x in rec["items"]) and rec["addon_size"] == rec["vpk_size"]
        rows.append(rec)
        for x in rec["items"]:
            print(f'{t:8s} {x["entry"]:38s} match={x["match"]} vpk={str(x["vpk_sha1"])[:10]} disk={str(x["disk_sha1"])[:10]} size={x["size"]}')
        print(f'   -> {t} vpk={rec["vpk_size"]:,} addon={rec["addon_size"]:,} all_match={rec["all_match"]}')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"round": "R444", "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = all(r["all_match"] for r in rows)
    print("ALL_MATCH", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
