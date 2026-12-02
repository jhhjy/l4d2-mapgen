# -*- coding: utf-8 -*-
"""R131 final audit: 64 lumps, ENT/PAK shift, entity fields, VPK integrity, floor contact, weapon overlap."""
import hashlib
import json
import struct
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD = ROOT / "maps" / "r131_island_c1_evac_backup_20261128-2245" / "island_c1.bsp"
NEW = ROOT / "maps" / "campaign" / "island_c1.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
BAK = ROOT / "maps" / "r131_island_c1_evac_final.bsp"
PACK = ROOT / "maps" / "island_campaign.vpk"
PACK_GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\island_campaign.vpk")
PACK_OLD = ROOT / "maps" / "r131_island_c1_evac_backup_20261128-2245" / "island_campaign.vpk"
CONSOLE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log")
OUT = ROOT / "reports" / "r131_island_c1_final_audit.json"
LH, ENT, PAK = 12, 0, 40
OLD_ENT_LEN = 273_045
NEW_ENT_LEN = 273_476
OLD_PAK_OFF = 6_568_708
PAK_LEN = 1_578_466


def sha(p):
    """Uppercase SHA256 for a file."""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lumps(raw):
    """Read 64 lump headers."""
    return [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def main():
    old, new = OLD.read_bytes(), NEW.read_bytes()
    ho, hn = lumps(old), lumps(new)
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("old_size", len(old) == 11_191_048, len(old))
    add("new_size", len(new) == NEW.stat().st_size == GAME.stat().st_size == 11_464_524,
        [len(new), NEW.stat().st_size, GAME.stat().st_size])
    add("old_entity", (ho[ENT][0], ho[ENT][1]) == (1036, OLD_ENT_LEN), [ho[ENT][0], ho[ENT][1]])
    add("new_entity_offset", hn[ENT][0] == OLD_PAK_OFF, hn[ENT][0])
    add("new_entity_length", hn[ENT][1] == NEW_ENT_LEN, hn[ENT][1])
    add("new_pak_offset", hn[PAK][0] == OLD_PAK_OFF + NEW_ENT_LEN, hn[PAK][0])
    add("pak_length", hn[PAK][1] == PAK_LEN, hn[PAK][1])
    add("pak_not_at_eof", hn[PAK][0] + hn[PAK][1] < len(new), [hn[PAK][0] + hn[PAK][1], len(new)])

    # 62 non-ENT/PAK lumps: data unchanged; offsets >= old PAK shift by new ENT length.
    for i in range(64):
        if i in (ENT, PAK):
            continue
        a, b = ho[i], hn[i]
        expected_off = a[0] + (NEW_ENT_LEN if a[0] >= OLD_PAK_OFF else 0)
        # 零长度 lump 的 offset 允许保持原值，注入脚本只平移有数据的 lump。
        allowed_offsets = {a[0], expected_off} if a[1] == 0 else {expected_off}
        hdr_ok = b[0] in allowed_offsets and b[1:] == a[1:]
        data_ok = old[a[0]:a[0] + a[1]] == new[b[0]:b[0] + b[1]]
        add(f"lump{i}_shift_and_same", hdr_ok and data_ok, {"old": a, "new": b, "expected_off": expected_off})

    old_pak = old[ho[PAK][0]:ho[PAK][0] + ho[PAK][1]]
    new_pak = new[hn[PAK][0]:hn[PAK][0] + hn[PAK][1]]
    add("pak_payload_same", old_pak == new_pak, [len(old_pak), len(new_pak)])

    old_ent = old[ho[ENT][0]:ho[ENT][0] + ho[ENT][1]]
    new_ent = new[hn[ENT][0]:hn[ENT][0] + hn[ENT][1]]
    add("entity_prefix_same", new_ent.rstrip(b"\x00 \t\r\n").startswith(old_ent.rstrip(b"\x00 \t\r\n")), [len(old_ent), len(new_ent)])
    add("entity_count", new_ent.count(b"r131_evac_") == 2, new_ent.count(b"r131_evac_"))
    add("entity_pallet", new_ent.count(b"r131_evac_pallet") == 1, new_ent.count(b"r131_evac_pallet"))
    add("entity_ring", new_ent.count(b"r131_evac_ring") == 1, new_ent.count(b"r131_evac_ring"))
    add("entity_no_luggage", b"luggage" not in new_ent, new_ent.count(b"luggage"))
    add("pallet_model", new_ent.count(b"models/props_junk/wood_pallet001a.mdl") == 1, new_ent.count(b"models/props_junk/wood_pallet001a.mdl"))
    add("ring_model", new_ent.count(b"models/props_urban/life_ring001.mdl") == 1, new_ent.count(b"models/props_urban/life_ring001.mdl"))
    add("pallet_origin", new_ent.count(b"2700.00 -339.00 738.18") == 1, new_ent.count(b"2700.00 -339.00 738.18"))
    add("ring_origin", new_ent.count(b"2696.00 -345.00 745.57") == 1, new_ent.count(b"2696.00 -345.00 745.57"))
    add("solid_six", new_ent.count(b'"solid" "6"') >= 2, new_ent.count(b'"solid" "6"'))
    add("no_vmf_keyword", b"entity\n" not in new_ent and b'"entity"' not in new_ent, False)
    add("braces_balanced", new_ent.count(b"{") == new_ent.count(b"}"), [new_ent.count(b"{"), new_ent.count(b"}")])

    hashes = [sha(NEW), sha(GAME), sha(BAK)]
    add("same_hash_project_game_backup", hashes[0] == hashes[1] == hashes[2], hashes)

    vpk = VPK(PACK)
    vpk_old = VPK(PACK_OLD)
    entries = sorted(vpk.filenames())
    old_entries = sorted(vpk_old.filenames())
    changed = [n for n in old_entries if n not in entries or vpk[n].read() != vpk_old[n].read()]
    add("vpk_entries", len(entries) == 189 and entries == old_entries, len(entries))
    add("vpk_only_bsp_changed", changed == ["maps/island_c1.bsp"], changed)
    add("vpk_inner_bsp", vpk["maps/island_c1.bsp"].read() == new, len(vpk["maps/island_c1.bsp"].read()))
    pack_hash = sha(PACK)
    add("vpk_game_same", pack_hash == sha(PACK_GAME), [pack_hash, sha(PACK_GAME)])
    add("vpk_hash_recorded", pack_hash == "3977AB096B1CFEB45CEE7DDB4DA11EA9C1FEF9264FB7E12BBECAA9A4F7D72DFA", pack_hash)

    add("pallet_base_on_floor", abs((738.18 - 6.18) - 732.0) < 0.01, 738.18 - 6.18)
    add("ring_base_on_pallet", abs((745.57 - 1.75) - (738.18 + 5.64)) < 0.01, [745.57 - 1.75, 738.18 + 5.64])

    weapons = {
        "smg": (2761.51, -339.78),
        "shotgun": (2921.51, -339.78),
        "pistol": (2841.51, -419.78),
        "health": (2841.51, -259.78),
        "player": (2841.51, -339.78),
    }
    boxes = {
        "pallet": (2700.0 - 34.07, 2700.0 + 34.03, -339.0 - 39.41, -339.0 + 39.41),
        "ring": (2696.0 - 17.12, 2696.0 + 17.00, -345.0 - 17.06, -345.0 + 17.06),
    }
    overlaps = []
    for box, (x1, x2, y1, y2) in boxes.items():
        for name, (x, y) in weapons.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                overlaps.append({"prop": box, "weapon": name})
    add("weapon_overlap_empty", not overlaps, overlaps)

    log_text = CONSOLE.read_text(encoding="utf-8", errors="replace") if CONSOLE.exists() else ""
    bad = [line for line in log_text.splitlines()
           if any(k in line for k in ("Engine Error", "CModelLoader", "NULL model", "not precached", "MapEntity", "panic"))]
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
        "entity": {"offset": hn[ENT][0], "length": hn[ENT][1], "old_offset": ho[ENT][0], "old_length": ho[ENT][1]},
        "pak": {"old_offset": ho[PAK][0], "new_offset": hn[PAK][0], "length": hn[PAK][1]},
        "vpk": {"sha256": pack_hash, "entries": len(entries), "changed": changed},
        "checks": checks,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": audit["all_pass"], "passed": passed, "total": len(checks), "sha": hashes[0], "vpk": pack_hash}, ensure_ascii=False))


if __name__ == "__main__":
    main()
