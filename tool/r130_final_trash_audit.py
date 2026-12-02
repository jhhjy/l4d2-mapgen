# -*- coding: utf-8 -*-
"""R130 最终审计：两件夜班遗留道具、64 lump 完整性、武器刷新点 AABB 不重叠。"""
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD = ROOT / "maps" / "r130_metro_c3_locker_backup_20261128-2130" / "metro_c3.bsp"
NEW = ROOT / "maps" / "campaign" / "metro_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c3.bsp")
BAK = ROOT / "maps" / "r130_metro_c3_night_shift_final.bsp"
OUT = ROOT / "reports" / "r130_metro_c3_final_audit.json"
LH, ENT, PAK = 12, 0, 40


def sha(p):
    """文件 SHA256，统一大写。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lumps(raw):
    """读 64 个 lump 的 offset/length/version/fourcc。"""
    return [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def parse_entities(raw):
    """解析 baseline 实体为字典列表。"""
    off, length = struct.unpack_from("<ii", raw, LH)
    text = raw[off:off + length].decode("utf-8", "replace")
    return [{m[0]: m[1] for m in re.findall(r'"([^"]+)"\s+"([^"]*)"', b)} for b in re.findall(r"\{[^{}]*\}", text)]


def main():
    old, new = OLD.read_bytes(), NEW.read_bytes()
    ho, hn = lumps(old), lumps(new)
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("old_size", len(old) == 36_074_922, len(old))
    add("new_size", len(new) == NEW.stat().st_size == GAME.stat().st_size == BAK.stat().st_size, [len(new), NEW.stat().st_size, GAME.stat().st_size, BAK.stat().st_size])
    add("old_entity", (ho[ENT][0], ho[ENT][1]) == (1036, 102_246), [ho[ENT][0], ho[ENT][1]])
    add("new_entity_offset", hn[ENT][0] == 33_973_199, hn[ENT][0])
    add("new_entity_length", hn[ENT][1] == 102_692, hn[ENT][1])
    add("new_pak_offset", hn[PAK][0] == 34_075_891, hn[PAK][0])
    add("pak_length", hn[PAK][1] == 2_101_723, hn[PAK][1])
    add("pak_end", hn[PAK][0] + hn[PAK][1] == len(new), [hn[PAK][0], hn[PAK][1], len(new)])

    for i in range(64):
        if i in (ENT, PAK):
            continue
        a, b = ho[i], hn[i]
        same_hdr = a == b
        same_data = old[a[0]:a[0] + a[1]] == new[b[0]:b[0] + b[1]] if a[1] or b[1] else True
        add(f"lump{i}_same", same_hdr and same_data, {"old": a, "new": b})

    old_pak = old[ho[PAK][0]:ho[PAK][0] + ho[PAK][1]]
    new_pak = new[hn[PAK][0]:hn[PAK][0] + hn[PAK][1]]
    add("pak_payload_same", old_pak == new_pak, [len(old_pak), len(new_pak)])

    old_ent = old[ho[ENT][0]:ho[ENT][0] + ho[ENT][1]]
    new_ent = new[hn[ENT][0]:hn[ENT][0] + hn[ENT][1]]
    base_trim = old_ent.rstrip(b"\x00 \t\r\n")
    add("entity_prefix_same", new_ent.rstrip(b"\x00 \t\r\n").startswith(base_trim), [len(old_ent), len(new_ent)])
    new_block = new_ent[len(base_trim):]
    add("entity_trash_name", new_block.count(b"r130_night_trash") == 1, new_block.count(b"r130_night_trash"))
    add("entity_paper_name", new_block.count(b"r130_night_paper") == 1, new_block.count(b"r130_night_paper"))
    add("entity_no_vmf_keyword", b"entity\n" not in new_ent and b'"entity"' not in new_ent, False)
    add("entity_trash_model", new_block.count(b"models/props_interiors/trashcan01.mdl") == 1, new_block.count(b"models/props_interiors/trashcan01.mdl"))
    add("entity_paper_model", new_block.count(b"models/props/cs_militia/newspaperstack01.mdl") == 1, new_block.count(b"models/props/cs_militia/newspaperstack01.mdl"))
    add("entity_trash_origin", new_block.count(b"-860.00 -1959.00 -767.00") == 1, new_block.count(b"-860.00 -1959.00 -767.00"))
    add("entity_paper_origin", new_block.count(b"-825.00 -2019.00 -766.80") == 1, new_block.count(b"-825.00 -2019.00 -766.80"))
    add("entity_angles", new_block.count(b"0.00 0.00 0.00") >= 1 and new_block.count(b"0.00 20.00 0.00") >= 1, [new_block.count(b"0.00 0.00 0.00"), new_block.count(b"0.00 20.00 0.00")])
    add("entity_solid", new_block.count(b'"solid" "6"') >= 2, new_block.count(b'"solid" "6"'))
    add("entity_balance", new_block.count(b"{") == new_block.count(b"}"), [new_block.count(b"{"), new_block.count(b"}")])

    # 武器刷新点与保守 AABB 的二维重叠检查：垃圾桶按 40×40，报纸按 30×30。
    rows = parse_entities(old)
    boxes = [
        ("r130_night_trash", -860.0, -1959.0, 40.0, 40.0),
        ("r130_night_paper", -825.0, -2019.0, 30.0, 30.0),
    ]
    overlaps = []
    for name, cx, cy, w, d in boxes:
        for r in rows:
            if not r.get("classname", "").startswith("weapon"):
                continue
            try:
                x, y, z = [float(v) for v in r["origin"].split()]
            except (KeyError, ValueError):
                continue
            if abs(z + 760) > 20:
                continue
            if abs(x - cx) < (w / 2 + 8) and abs(y - cy) < (d / 2 + 8):
                overlaps.append([name, r.get("classname"), x, y, z])
    add("weapon_spawn_clear", not overlaps, overlaps)

    hashes = [sha(OLD), sha(NEW), sha(GAME), sha(BAK)]
    add("same_hash_project_game_backup", hashes[1] == hashes[2] == hashes[3], hashes)
    add("hash_recorded", hashes[1] == "F1644C4F7D37D7DA3A7760383729CCD63F41E6B19077B3E77F603AF355502154", hashes[1])

    passed = sum(1 for c in checks if c["ok"])
    audit = {
        "all_pass": passed == len(checks),
        "passed": passed,
        "total": len(checks),
        "new_sha256": hashes[1],
        "game_sha256": hashes[2],
        "backup_sha256": hashes[3],
        "new_size": len(new),
        "entity": {"offset": hn[ENT][0], "length": hn[ENT][1], "old_offset": ho[ENT][0], "old_length": ho[ENT][1]},
        "pak": {"old_offset": ho[PAK][0], "new_offset": hn[PAK][0], "length": hn[PAK][1]},
        "weapon_overlap": overlaps,
        "checks": checks,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": audit["all_pass"], "passed": passed, "total": len(checks), "sha": hashes[1], "overlap": overlaps}, ensure_ascii=False))


if __name__ == "__main__":
    main()
