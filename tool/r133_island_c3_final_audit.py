# -*- coding: utf-8 -*-
"""R133 final audit: wet sand + beached skiff, ENT/PAK layout and VPK."""
import hashlib
import json
import struct
from pathlib import Path

from srctools.bsp import BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD = ROOT / "maps" / "r133_island_c3_wetsand_20261128-2022" / "island_c3.bsp"
NEW = ROOT / "maps" / "campaign" / "island_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c3.bsp")
BAK = ROOT / "maps" / "r133_island_c3_wet_skiff_final.bsp"
PACK = ROOT / "maps" / "island_campaign.vpk"
PACK_GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\island_campaign.vpk")
PACK_OLD = ROOT / "maps" / "r133_island_c3_wetsand_20261128-2022" / "island_campaign.vpk"
VMT = ROOT / "maps" / "r133_vmt" / "island_damp.vmt"
LOOSE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\island_damp.vmt")
CONSOLE = ROOT / "reports" / "r133_island_c3_final_console.log"
OUT = ROOT / "reports" / "r133_island_c3_final_audit.json"
LH, ENT, PAK = 12, 0, 40
STRING_DATA = BSP_LUMPS.TEXDATA_STRING_DATA.value


def sha(p):
    """计算文件 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lumps(raw):
    """读取 64 个 lump 头。"""
    return [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def main():
    """执行完整审计并写 JSON。"""
    old, new = OLD.read_bytes(), NEW.read_bytes()
    ho, hn = lumps(old), lumps(new)
    checks = []

    def add(name, ok, detail):
        """记录一条审计。"""
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("old_size", len(old) == 20_977_188, len(old))
    add("new_size", len(new) == NEW.stat().st_size == GAME.stat().st_size == BAK.stat().st_size == 21_105_732,
        [len(new), NEW.stat().st_size, GAME.stat().st_size, BAK.stat().st_size])
    add("grew_by_entity", len(new) - len(old) == 128_544, len(new) - len(old))
    add("old_entity", ho[ENT][:2] == (1_036, 128_308), ho[ENT])
    add("new_entity", hn[ENT][:2] == (10_508_908, 128_544), hn[ENT])
    add("old_pak", ho[PAK][:2] == (10_508_908, 1_580_447), ho[PAK])
    add("new_pak", hn[PAK][:2] == (10_637_452, 1_580_447), hn[PAK])

    old_ent = old[ho[ENT][0]:ho[ENT][0] + ho[ENT][1]]
    new_ent = new[hn[ENT][0]:hn[ENT][0] + hn[ENT][1]]
    trim_old = old_ent.rstrip(b"\x00 \t\r\n")
    add("entity_old_prefix", new_ent.startswith(trim_old), [len(trim_old), len(new_ent)])
    add("boat_once", new_ent.count(b"r133_beached_skiff") == 1, new_ent.count(b"r133_beached_skiff"))
    add("boat_model", b"models/props_urban/boat001.mdl" in new_ent, "boat001")
    add("boat_solid", b'"solid" "0"' in new_ent, "visual only")

    old_pak = old[ho[PAK][0]:ho[PAK][0] + ho[PAK][1]]
    new_pak = new[hn[PAK][0]:hn[PAK][0] + hn[PAK][1]]
    add("pak_payload_same", old_pak == new_pak, [len(old_pak), len(new_pak)])

    # 64 lump：ENT 增大；PAK 后移；字符串换名；其它数据逐字节一致。
    for i in range(64):
        a, b = ho[i], hn[i]
        if i == ENT:
            ok = a != b
        elif i == PAK:
            ok = a[1] == b[1]
        elif i == STRING_DATA:
            ok = a[1] == b[1] and old[a[0]:a[0] + a[1]] != new[b[0]:b[0] + b[1]]
        else:
            ok = old[a[0]:a[0] + a[1]] == new[b[0]:b[0] + b[1]]
        add(f"lump{i}_data", ok, {"old": a, "new": b})

    old_sd = old[ho[STRING_DATA][0]:ho[STRING_DATA][0] + ho[STRING_DATA][1]]
    new_sd = new[hn[STRING_DATA][0]:hn[STRING_DATA][0] + hn[STRING_DATA][1]]
    add("old_sand_name", old_sd.count(b"coord2map/island_sand\x00") == 1, old_sd.count(b"coord2map/island_sand\x00"))
    add("new_damp_name", new_sd.count(b"coord2map/island_damp\x00") == 1, new_sd.count(b"coord2map/island_damp\x00"))
    add("no_old_sand_name", new_sd.count(b"coord2map/island_sand\x00") == 0, new_sd.count(b"coord2map/island_sand\x00"))

    hashes = [sha(NEW), sha(GAME), sha(BAK)]
    add("bsp_hashes_match", hashes[0] == hashes[1] == hashes[2], hashes)
    add("bsp_hash_recorded", hashes[0] == "C1FF30092F260AD5BE6593162AD6E9E895FD07185870C748E789E3EFC6D4220B", hashes[0])

    vpk = VPK(PACK)
    vpk_old = VPK(PACK_OLD)
    entries = sorted(vpk.filenames())
    old_entries = sorted(vpk_old.filenames())
    changed = [n for n in entries if n not in old_entries or vpk[n].read() != vpk_old[n].read()]
    add("vpk_entries", len(entries) == 191 and len(old_entries) == 190, [len(old_entries), len(entries)])
    add("vpk_expected_changes",
        changed == ["maps/island_c3.bsp", "materials/coord2map/island_damp.vmt"], changed)
    add("vpk_inner_bsp", vpk["maps/island_c3.bsp"].read() == new, len(vpk["maps/island_c3.bsp"].read()))
    add("vpk_inner_vmt", vpk["materials/coord2map/island_damp.vmt"].read() == VMT.read_bytes(), len(VMT.read_bytes()))
    pack_hash = sha(PACK)
    add("vpk_game_same", pack_hash == sha(PACK_GAME), [pack_hash, sha(PACK_GAME)])
    add("vpk_hash_recorded", pack_hash == "F31ABB6B433395CA4BBBBB8BAFBD5EC0089A98EFC8DC2B3196A368F6179D0A8C", pack_hash)
    add("loose_vmt_absent", not LOOSE.exists(), str(LOOSE))

    vmt = VMT.read_text(encoding="utf-8", errors="replace")
    add("vmt_phong", '"$phong" "1"' in vmt, "phong")
    add("vmt_color2", '"$color2" "[0.40 0.40 0.40]"' in vmt, "wet dark")
    add("vmt_basetexture", '"$basetexture" "coord2map/island_sand"' in vmt, "base")
    add("vmt_bumpmap", '"$bumpmap" "coord2map/island_sand_n"' in vmt, "normal")

    log_text = CONSOLE.read_text(encoding="utf-8", errors="replace") if CONSOLE.exists() else ""
    bad = [line for line in log_text.splitlines()
           if any(k in line for k in ("Engine Error", "CModelLoader", "NULL model", "not precached", "MapEntity", "panic", "material not found"))]
    add("console_clean", not bad, bad[-5:])

    passed = sum(1 for c in checks if c["ok"])
    audit = {
        "all_pass": passed == len(checks),
        "passed": passed,
        "total": len(checks),
        "new_sha256": hashes[0],
        "game_sha256": hashes[1],
        "backup_sha256": hashes[2],
        "new_size": len(new),
        "entity": {"offset": hn[ENT][0], "length": hn[ENT][1]},
        "pak": {"offset": hn[PAK][0], "length": hn[PAK][1]},
        "vpk": {"sha256": pack_hash, "entries": len(entries), "changed": changed},
        "checks": checks,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": audit["all_pass"], "passed": passed, "total": len(checks),
                      "sha": hashes[0], "vpk": pack_hash}, ensure_ascii=False))


if __name__ == "__main__":
    main()
