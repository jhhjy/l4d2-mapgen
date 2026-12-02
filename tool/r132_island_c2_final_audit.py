# -*- coding: utf-8 -*-
"""R132 final audit: wet wood material, 64 lumps, VPK entry + VMT integrity."""
import hashlib
import json
import struct
from pathlib import Path

from srctools.bsp import BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD = ROOT / "maps" / "r132_island_c2_supplies_backup_20261128-2003" / "island_c2.bsp"
NEW = ROOT / "maps" / "campaign" / "island_c2.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c2.bsp")
BAK = ROOT / "maps" / "r132_island_c2_wet_floor_final.bsp"
PACK = ROOT / "maps" / "island_campaign.vpk"
PACK_GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\island_campaign.vpk")
PACK_OLD = ROOT / "maps" / "r132_island_c2_supplies_backup_20261128-2003" / "island_campaign.vpk"
VMT_PROJ = ROOT / "maps" / "r132_vmt" / "island_w00d.vmt"
CONSOLE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log")
OUT = ROOT / "reports" / "r132_island_c2_final_audit.json"
LH, ENT, PAK = 12, 0, 40
STRING_DATA = BSP_LUMPS.TEXDATA_STRING_DATA.value


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lumps(raw):
    return [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def main():
    old, new = OLD.read_bytes(), NEW.read_bytes()
    ho, hn = lumps(old), lumps(new)
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("old_size", len(old) == 11_737_136, len(old))
    add("new_size", len(new) == NEW.stat().st_size == GAME.stat().st_size == 11_737_136, [len(new), NEW.stat().st_size, GAME.stat().st_size])
    add("entity_offset", hn[ENT] == ho[ENT] == (1036, 131_692, ho[ENT][2], ho[ENT][3]), [ho[ENT], hn[ENT]])
    add("pak_offset", hn[PAK][:2] == ho[PAK][:2] == (6_697_736, 1_578_423), [ho[PAK][:2], hn[PAK][:2]])
    add("pak_not_at_eof", hn[PAK][0] + hn[PAK][1] < len(new), [hn[PAK][0] + hn[PAK][1], len(new)])

    # 64 lumps: only string data changes, and only the material name.
    for i in range(64):
        a, b = ho[i], hn[i]
        hdr_ok = a == b
        if i == STRING_DATA:
            data_ok = old[a[0]:a[0] + a[1]] != new[b[0]:b[0] + b[1]]
            data_ok = data_ok and len(old[a[0]:a[0] + a[1]]) == len(new[b[0]:b[0] + b[1]])
        else:
            data_ok = old[a[0]:a[0] + a[1]] == new[b[0]:b[0] + b[1]]
        add(f"lump{i}_same" + ("_string_changed" if i == STRING_DATA else ""), hdr_ok and data_ok, {"old": a, "new": b})

    old_sd = old[ho[STRING_DATA][0]:ho[STRING_DATA][0] + ho[STRING_DATA][1]]
    new_sd = new[hn[STRING_DATA][0]:hn[STRING_DATA][0] + hn[STRING_DATA][1]]
    add("old_material_name", old_sd.count(b"coord2map/island_wood\x00") == 1, old_sd.count(b"coord2map/island_wood\x00"))
    add("new_material_name", new_sd.count(b"coord2map/island_w00d\x00") == 1, new_sd.count(b"coord2map/island_w00d\x00"))
    add("no_old_name", new_sd.count(b"coord2map/island_wood\x00") == 0, new_sd.count(b"coord2map/island_wood\x00"))

    old_pak = old[ho[PAK][0]:ho[PAK][0] + ho[PAK][1]]
    new_pak = new[hn[PAK][0]:hn[PAK][0] + hn[PAK][1]]
    add("pak_payload_same", old_pak == new_pak, [len(old_pak), len(new_pak)])
    add("entity_same", old[ho[ENT][0]:ho[ENT][0] + ho[ENT][1]] == new[hn[ENT][0]:hn[ENT][0] + hn[ENT][1]], True)
    add("no_gascan_entity", b"r132_gascan" not in new, new.count(b"r132_gascan"))

    hashes = [sha(NEW), sha(GAME), sha(BAK)]
    add("same_hash_project_game_backup", hashes[0] == hashes[1] == hashes[2], hashes)
    add("hash_recorded", hashes[0] == "A8B1E03672FD6A469A3E1DF32672EFA565462D4C7FDE1CD2E040F14C58FE0C14", hashes[0])

    vpk = VPK(PACK)
    vpk_old = VPK(PACK_OLD)
    entries = sorted(vpk.filenames())
    old_entries = sorted(vpk_old.filenames())
    changed = [n for n in entries if n not in old_entries or vpk[n].read() != vpk_old[n].read()]
    add("vpk_entries", len(entries) == 190 and len(old_entries) == 189, [len(old_entries), len(entries)])
    add("vpk_expected_changes", changed == ["maps/island_c2.bsp", "materials/coord2map/island_w00d.vmt"], changed)
    add("vpk_inner_bsp", vpk["maps/island_c2.bsp"].read() == new, len(vpk["maps/island_c2.bsp"].read()))
    add("vpk_inner_vmt", vpk["materials/coord2map/island_w00d.vmt"].read() == VMT_PROJ.read_bytes(), len(VMT_PROJ.read_bytes()))
    pack_hash = sha(PACK)
    add("vpk_game_same", pack_hash == sha(PACK_GAME), [pack_hash, sha(PACK_GAME)])
    add("vpk_hash_recorded", pack_hash == "18585DB091976B5474C8F334F72D5A0D0813FBA16CE6B9AB442E78895937700E", pack_hash)

    vmt = VMT_PROJ.read_text(encoding="utf-8", errors="replace")
    add("vmt_phong", '"$phong" "1"' in vmt, "phong")
    add("vmt_basetexture", '"$basetexture" "coord2map/island_wood"' in vmt, "basetexture")
    add("vmt_bumpmap", '"$bumpmap" "coord2map/island_wood_n"' in vmt, "bumpmap")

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
    print(json.dumps({"all_pass": audit["all_pass"], "passed": passed, "total": len(checks), "sha": hashes[0], "vpk": pack_hash}, ensure_ascii=False))


if __name__ == "__main__":
    main()

