# -*- coding: utf-8 -*-
"""R123 最终审计：skyscraper_c1/c2/c3 DCT、PAKFILE、游戏 loose 与 15 图盘点。"""
import hashlib
import io
import json
import re
import struct
import zipfile
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r123_skyscraper_dct_backup_20261128-153829"
REPORTS = ROOT / "reports"

MAP_NAMES = [
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
]

EXPECT = {
    "skyscraper_c1": {
        "bytes": 20195577,
        "sha": "9EE16BBF9FB1CB110356A18EC7EF594287092CBD1303AF1B73FD09C590E11ED2",
        "dct_bytes": 1491255,
        "dct_sha": "6E024A5648AECD48D9428780DC7DF831853EAD233236B19FDC2FDA56A960EC23",
        "props": 653,
        "rev": 2,
    },
    "skyscraper_c2": {
        "bytes": 21910864,
        "sha": "0C18DB712DEA702855C365EE3CA72BE5B6F17717277D889152AB0FCB961CB155",
        "dct_bytes": 1491159,
        "dct_sha": "64F1DA7B71C2190D75DA87E9ED27F98F631B5A1D8282BE6C64F44BE1DF1F2E82",
        "props": 666,
        "rev": 3,
    },
    "skyscraper_c3": {
        "bytes": 22927408,
        "sha": "214197CDF3C07509F3A7F16DA6388B3900F05CE35B68060AC21CB1C4131BF431",
        "dct_bytes": 1491138,
        "dct_sha": "4AB35E904E9A51203E03EF280F7FE3041AE44A8ECC1F21EFDF0AB3DF550F0201",
        "props": 737,
        "rev": 3,
    },
}


def sha_bytes(data: bytes) -> str:
    """返回大写 SHA-256。"""
    return hashlib.sha256(data).hexdigest().upper()


def read_raw(path: Path):
    """读取 BSP 的 64 个 lump、revision 和 PAKFILE 位置。"""
    raw = path.read_bytes()
    entries = [struct.unpack_from("<iiii", raw, 8 + i * 16) for i in range(64)]
    blobs = {i: raw[e[1]:e[1] + e[2]] for i, e in enumerate(entries)}
    revision = struct.unpack_from("<i", raw, 8 + 64 * 16)[0]
    return raw, blobs, revision, entries[40][1], entries[40][2]


def dct_info(bsp_path: Path, map_name: str) -> dict:
    """读取 BSP PAKFILE 里的 DCT 信息。"""
    raw, _, _, pak_off, pak_len = read_raw(bsp_path)
    pak = raw[pak_off:pak_off + pak_len]
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        names = z.namelist()
        if "stringtable_dictionary.dct" not in names:
            return {"has_dct": False, "pak_entries": len(names)}
        info = z.getinfo("stringtable_dictionary.dct")
        data = z.read("stringtable_dictionary.dct")
    return {
        "has_dct": True,
        "dct_bytes": info.file_size,
        "dct_sha256": sha_bytes(data),
        "dct_compress_type": info.compress_type,
        "bsp_paths": len(re.findall(("maps/" + map_name + ".bsp").encode(), data)),
        "nav_paths": len(re.findall(("maps/" + map_name + ".nav").encode(), data)),
        "test_residue": bool(re.search(b"r1[12][0-9]_", data)),
        "pak_entries": len(names),
    }


def console_stats(path: Path, map_name: str) -> dict:
    """统计进图日志关键行。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    return {
        "host_new_game": len(re.findall(re.escape(f"Host_NewGame on map {map_name}"), text)),
        "missing_dictionary": len(re.findall(re.escape("missing stringtable dictionary"), text)),
        "not_final": len(re.findall(re.escape("This map is not final"), text)),
        "cmodel_null": len(re.findall(re.escape("CModelLoader::FindModel"), text)),
        "classname_missing": len(re.findall(re.escape("classname missing from entity"), text)),
        "error": len(re.findall(re.escape("ERROR"), text)),
        "leak": len(re.findall(re.escape("Leak"), text)),
    }


def main():
    checks = []

    def add(name: str, ok: bool, value):
        """追加一条审计。"""
        checks.append({"check": name, "pass": bool(ok), "value": value})

    # 备份完整
    for m in EXPECT:
        add(f"{m} 项目备份", (BACKUP / f"{m}.bsp").exists(), str(BACKUP / f"{m}.bsp"))
        add(f"{m} 游戏备份", (BACKUP / f"{m}_game_before.bsp").exists(), str(BACKUP / f"{m}_game_before.bsp"))

    # 三张目标与游戏 loose
    for m, e in EXPECT.items():
        target = ROOT / "maps" / "campaign" / f"{m}.bsp"
        game = GAME / "maps" / f"{m}.bsp"
        raw, blobs, rev, pak_off, pak_len = read_raw(target)
        base_raw, base_blobs, base_rev, _, _ = read_raw(BACKUP / f"{m}.bsp")
        changed = [i for i in range(64) if blobs[i] != base_blobs[i]]
        add(f"{m} 文件大小", len(raw) == e["bytes"], len(raw))
        add(f"{m} SHA-256", sha_bytes(raw) == e["sha"], sha_bytes(raw))
        add(f"{m} 游戏 loose 同哈希", sha_bytes(game.read_bytes()) == sha_bytes(raw), sha_bytes(game.read_bytes()))
        add(f"{m} 只改 PAKFILE", changed == [40], changed)
        add(f"{m} GAME_LUMP 未改", blobs[35] == base_blobs[35], len(blobs[35]))
        add(f"{m} map revision", rev == e["rev"] and rev == base_rev, rev)
        add(f"{m} 新 PAKFILE 在末尾", pak_off + pak_len == len(raw), [pak_off, pak_len, len(raw)])

        info = dct_info(target, m)
        add(f"{m} 有 DCT", info.get("has_dct") is True, info)
        add(f"{m} DCT 大小", info.get("dct_bytes") == e["dct_bytes"], info.get("dct_bytes"))
        add(f"{m} DCT 哈希", info.get("dct_sha256") == e["dct_sha"], info.get("dct_sha256"))
        add(f"{m} DCT ZIP_STORED", info.get("dct_compress_type") == 0, info.get("dct_compress_type"))
        add(f"{m} DCT 2 BSP / 1 NAV", info.get("bsp_paths") == 2 and info.get("nav_paths") == 1, [info.get("bsp_paths"), info.get("nav_paths")])
        add(f"{m} DCT 无测试残留", info.get("test_residue") is False, info.get("test_residue"))

        bsp = BSP(str(target))
        add(f"{m} 静态道具可解析", len(bsp.props) == e["props"], len(bsp.props))

    # 进图日志
    for m in EXPECT:
        before = console_stats(REPORTS / f"r123_{m}_before_console.log", m)
        after = console_stats(REPORTS / f"r123_{m}_after_console.log", m)
        add(f"{m} Before 缺 DCT", before["missing_dictionary"] == 1 and before["host_new_game"] == 1, before)
        add(f"{m} After 进图", after["host_new_game"] == 1, after)
        add(f"{m} After missing=0", after["missing_dictionary"] == 0, after["missing_dictionary"])
        add(f"{m} After not_final=0", after["not_final"] == 0, after["not_final"])
        add(f"{m} After 无模型/实体错误", after["cmodel_null"] == 0 and after["classname_missing"] == 0, after)
        add(f"{m} After 无 ERROR/Leak", after["error"] == 0 and after["leak"] == 0, after)

    # 15 图盘点
    inventory = {"round": "R123", "source": "game loose maps", "maps": []}
    for m in MAP_NAMES:
        p = GAME / "maps" / f"{m}.bsp"
        raw, _, rev, _, _ = read_raw(p)
        inv = {"map": m, "exists": True, "bsp_bytes": len(raw), "bsp_sha256": sha_bytes(raw), "map_revision": rev}
        inv.update(dct_info(p, m))
        inventory["maps"].append(inv)
    inventory["with_dct"] = [x["map"] for x in inventory["maps"] if x.get("has_dct")]
    inventory["missing_dct"] = [x["map"] for x in inventory["maps"] if not x.get("has_dct")]
    (REPORTS / "r123_dct_inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")

    add("15 图均有 BSP", len(inventory["maps"]) == 15, len(inventory["maps"]))
    add("15 图全部有 DCT", len(inventory["with_dct"]) == 15, inventory["with_dct"])
    add("DCT 缺失为 0", inventory["missing_dct"] == [], inventory["missing_dct"])

    # 无 VPK 覆盖、无临时文件
    vpks = list((GAME / "addons").glob("skyscraper*.vpk"))
    add("无 skyscraper VPK 覆盖", len(vpks) == 0, [p.name for p in vpks])
    leftovers = list((ROOT / "maps" / "campaign").glob("_r123_*.bsp"))
    add("无 _r123 临时 BSP", len(leftovers) == 0, [p.name for p in leftovers])
    add("注入审计存在", (REPORTS / "r123_skyscraper_dct_inject_audit.json").exists(), str(REPORTS / "r123_skyscraper_dct_inject_audit.json"))

    audit = {
        "round": "R123",
        "backup": str(BACKUP),
        "changed_maps": list(EXPECT),
        "summary": {
            "checks": len(checks),
            "passed": sum(1 for c in checks if c["pass"]),
            "all_pass": all(c["pass"] for c in checks),
        },
        "checks": checks,
        "dct_inventory": {
            "with_dct": len(inventory["with_dct"]),
            "missing_dct": inventory["missing_dct"],
        },
    }
    (REPORTS / "r123_final_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit["summary"], ensure_ascii=False, indent=2))
    print("with_dct", len(inventory["with_dct"]), "missing", inventory["missing_dct"])
    for c in checks:
        if not c["pass"]:
            print("FAIL", c["check"], c["value"])
    return 0 if audit["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
