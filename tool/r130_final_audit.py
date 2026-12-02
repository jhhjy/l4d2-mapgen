# -*- coding: utf-8 -*-
"""R130 最终审计：64 lump 完整性、ENT/PAK 偏移、实体字段、项目/游戏/备份同哈希。"""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD = ROOT / "maps" / "r130_metro_c3_locker_backup_20261128-2130" / "metro_c3.bsp"
NEW = ROOT / "maps" / "campaign" / "metro_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c3.bsp")
BAK = ROOT / "maps" / "r130_metro_c3_waiting_bench_final.bsp"
OUT = ROOT / "reports" / "r130_metro_c3_final_audit.json"
LH, ENT, PAK = 12, 0, 40


def sha(p):
    """文件 SHA256，统一大写。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lumps(raw):
    """读 64 个 lump 的 offset/length/version/fourcc。"""
    return [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def main():
    old, new = OLD.read_bytes(), NEW.read_bytes()
    ho, hn = lumps(old), lumps(new)
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("old_size", len(old) == 36_074_922, len(old))
    add("new_size", len(new) == NEW.stat().st_size == GAME.stat().st_size, [len(new), NEW.stat().st_size, GAME.stat().st_size])
    add("old_entity", (ho[ENT][0], ho[ENT][1]) == (1036, 102_246), [ho[ENT][0], ho[ENT][1]])
    add("new_entity_offset", hn[ENT][0] == 33_973_199, hn[ENT][0])
    add("new_entity_length", hn[ENT][1] == 102_464, hn[ENT][1])
    add("new_pak_offset", hn[PAK][0] == 34_075_663, hn[PAK][0])
    add("pak_length", hn[PAK][1] == 2_101_723, hn[PAK][1])
    add("pak_end", hn[PAK][0] + hn[PAK][1] == len(new), [hn[PAK][0], hn[PAK][1], len(new)])

    # 62 个非 ENT/PAK lump 必须逐字节一致。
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
    add("entity_prefix_same", new_ent.rstrip(b"\x00 \t\r\n").startswith(old_ent.rstrip(b"\x00 \t\r\n")), [len(old_ent), len(new_ent)])
    add("entity_only_bench_added", new_ent.count(b"r130_waiting_bench") == 1, new_ent.count(b"r130_waiting_bench"))
    add("entity_no_vmf_keyword", b"entity\n" not in new_ent and b'"entity"' not in new_ent, False)
    add("entity_model", new_ent.count(b"models/props_urban/bench001.mdl") == 1, new_ent.count(b"models/props_urban/bench001.mdl"))
    add("entity_origin", new_ent.count(b"-858.00 -2019.00 -767.00") == 1, new_ent.count(b"-858.00 -2019.00 -767.00"))
    add("entity_angles", new_ent.count(b"0.00 90.00 0.00") >= 1, new_ent.count(b"0.00 90.00 0.00"))
    add("entity_solid", new_ent.count(b'"solid" "6"') >= 1, new_ent.count(b'"solid" "6"'))
    add("entity_balance", new_ent.count(b"{") == new_ent.count(b"}"), [new_ent.count(b"{"), new_ent.count(b"}")])

    hashes = [sha(OLD), sha(NEW), sha(GAME), sha(BAK)]
    add("same_hash_project_game_backup", hashes[1] == hashes[2] == hashes[3], hashes)
    add("hash_recorded", hashes[1] == "0B39E618DBD1937BE7930541614C58E06F111374FC8C8861F5EAA4B68C094ED0", hashes[1])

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
        "checks": checks,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": audit["all_pass"], "passed": passed, "total": len(checks), "sha": hashes[1]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
