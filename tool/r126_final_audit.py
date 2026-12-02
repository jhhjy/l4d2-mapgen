# -*- coding: utf-8 -*-
"""R126 最终审计：只允许 ENTITIES 与 PAKFILE 变化，其余 lump 与地图 revision 不变。"""
import hashlib
import io
import json
import re
import struct
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r126_metro_c2_prop_backup_20261128-164100" / "metro_c2.bsp"
FINAL = ROOT / "maps" / "campaign" / "metro_c2.bsp"
GAME_BSP = GAME / "maps" / "metro_c2.bsp"
OUT = ROOT / "reports" / "r126_final_audit.json"
CONSOLE = ROOT / "reports" / "r126_metro_c2_final_console.log"
BEFORE_PNG = ROOT / "reports" / "r126_metro_c2_before_level2.png"
AFTER_PNG = ROOT / "reports" / "r126_metro_c2_after_level2.png"
TARGETS = ("r126_detail_bench", "r126_detail_can", "r126_detail_paper", "r126_detail_cup")


def sha(data: bytes) -> str:
    """返回大写 SHA-256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """执行审计并写 JSON。"""
    if not BACKUP.exists() or not FINAL.exists():
        raise SystemExit("缺少备份或最终 BSP")
    before = BACKUP.read_bytes()
    after = FINAL.read_bytes()
    checks = []

    def check(name: str, ok: bool, detail="") -> None:
        """记录单项审计。"""
        checks.append({"name": name, "pass": bool(ok), "detail": str(detail)})

    old_e = [struct.unpack_from("<iiii", before, 8 + i * 16) for i in range(64)]
    new_e = [struct.unpack_from("<iiii", after, 8 + i * 16) for i in range(64)]
    old_rev = before[8 + 64 * 16:8 + 64 * 16 + 4]
    new_rev = after[8 + 64 * 16:8 + 64 * 16 + 4]
    old_ent_off, old_ent_len = old_e[0][1], old_e[0][2]
    old_pak_off, old_pak_len = old_e[40][1], old_e[40][2]
    new_ent_off, new_ent_len = new_e[0][1], new_e[0][2]
    new_pak_off, new_pak_len = new_e[40][1], new_e[40][2]

    check("map_revision_preserved", old_rev == new_rev, old_rev.hex())
    check("only_entities_pak_changed", all(
        (old_e[i][1:3] == new_e[i][1:3]) for i in range(64) if i not in (0, 40)
    ), "其它 62 个 lump 的 offset/length 全部不变")
    check("game_lump_untouched", old_e[35][1:3] == new_e[35][1:3], str(new_e[35][1:3]))
    check("entities_before_pak", new_ent_off == old_pak_off, f"{new_ent_off}")
    check("pak_at_file_end", new_pak_off + new_pak_len == len(after), f"{new_pak_off + new_pak_len}")
    check("delta_is_new_entity_only", len(after) - len(before) == new_ent_len,
          f"delta={len(after)-len(before)}")

    old_ent = before[old_ent_off:old_ent_off + old_ent_len].rstrip(b"\x00").decode("latin1")
    new_ent = after[new_ent_off:new_ent_off + new_ent_len].rstrip(b"\x00").decode("latin1")
    check("old_entities_preserved", old_ent.rstrip() in new_ent, f"old_chars={len(old_ent)}")
    blocks = re.findall(r"\{([^{}]*)\}", new_ent)
    missing = [b for b in blocks if '"classname"' not in b]
    check("all_entity_blocks_have_classname", not missing, f"blocks={len(blocks)} bad={len(missing)}")

    added = {}
    for target in TARGETS:
        found = [b for b in blocks if f'"targetname" "{target}"' in b]
        if len(found) != 1:
            added[target] = 0
            continue
        props = dict(re.findall(r'"([^"]+)" "([^"]*)"', found[0]))
        added[target] = {
            "classname": props.get("classname", ""),
            "model": props.get("model", ""),
            "origin": props.get("origin", ""),
            "angles": props.get("angles", ""),
        }
    check("four_targets_present", all(v != 0 for v in added.values()),
          json.dumps(added, ensure_ascii=False))
    check("all_dynamic_override", all(v != 0 and v["classname"] == "prop_dynamic_override"
                                      for v in added.values()), "")

    old_pak = before[old_pak_off:old_pak_off + old_pak_len]
    new_pak = after[new_pak_off:new_pak_off + new_pak_len]
    check("pak_bytes_identical", old_pak == new_pak, sha(new_pak))
    with zipfile.ZipFile(io.BytesIO(old_pak)) as old_zip:
        old_dct_data = old_zip.read("stringtable_dictionary.dct")
    with zipfile.ZipFile(io.BytesIO(new_pak)) as z:
        dct = z.getinfo("stringtable_dictionary.dct")
        dct_data = z.read("stringtable_dictionary.dct")
        names = z.namelist()
    check("dct_present", "stringtable_dictionary.dct" in names, f"entries={len(names)}")
    check("dct_stored", dct.compress_type == 0, f"compress_type={dct.compress_type}")
    check("dct_size", dct.file_size == 1491992, str(dct.file_size))
    check("dct_bytes_unchanged", sha(dct_data) == sha(old_dct_data), sha(dct_data))
    check("dct_count", dct_data.count(b"maps/metro_c2.bsp") == 2 and
          dct_data.count(b"maps/metro_c2.nav") == 1, "BSP 2 次 + NAV 1 次")

    check("game_copy_matches", sha(GAME_BSP.read_bytes()) == sha(after), sha(after))
    check("file_size", len(after) == 24196524, str(len(after)))
    check("sha256", sha(after) == "34DCE467EE167852EE0F211F3D8DF7EF6855AD539DD0784F1F21FC93B441538C",
          sha(after))
    check("final_console_exists", CONSOLE.exists(), str(CONSOLE))
    log = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
    bad_tokens = ("MapEntity_ParseAllEntities", "Engine Error", "CModelLoader", "NULL model",
                  "Missing model", "MapEntity")
    check("no_entity_or_model_errors", not any(t in log for t in bad_tokens),
          ",".join(t for t in bad_tokens if t in log))
    check("spawn_loaded", "Host_NewGame on map metro_c2" in log, "")
    check("before_png_exists", BEFORE_PNG.exists(), str(BEFORE_PNG))
    check("after_png_exists", AFTER_PNG.exists(), str(AFTER_PNG))

    audit = {
        "round": "R126",
        "map": "metro_c2",
        "target": "spawn room station bench group",
        "backup": str(BACKUP),
        "before": {
            "bytes": len(before),
            "sha256": sha(before),
            "entity_bytes": old_ent_len,
            "entity_offset": old_ent_off,
            "pak_offset": old_pak_off,
            "pak_bytes": old_pak_len,
            "revision": old_rev.hex(),
        },
        "after": {
            "bytes": len(after),
            "sha256": sha(after),
            "entity_bytes": new_ent_len,
            "entity_offset": new_ent_off,
            "pak_offset": new_pak_off,
            "pak_bytes": new_pak_len,
            "revision": new_rev.hex(),
            "entity_blocks": len(blocks),
            "classname_missing": len(missing),
        },
        "added": added,
        "checks": checks,
        "all_pass": all(c["pass"] for c in checks),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"checks": len(checks), "all_pass": audit["all_pass"], **audit["after"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
