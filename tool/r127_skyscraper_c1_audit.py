# -*- coding: utf-8 -*-
"""R127 skyscraper_c1 道具注入审计：实体、PAK、其它 lump、游戏 loose。"""
import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
NEW = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
OLD = ROOT / "maps" / "r127_skyscraper_c1_prop_backup_20261128-1715" / "skyscraper_c1.bsp"
OUT = ROOT / "reports" / "r127_skyscraper_c1_audit.json"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c1.bsp")
LH = 12


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lumps(p):
    raw = p.read_bytes()
    return raw, [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def main():
    old_raw, old_h = lumps(OLD)
    new_raw, new_h = lumps(NEW)
    inj = json.loads((ROOT / "reports" / "r127_skyscraper_c1_prop_audit.json").read_text(encoding="utf-8"))
    checks = []

    def clean(x):
        if isinstance(x, bytes):
            return x.hex()[:96]
        if isinstance(x, (list, tuple)):
            return [clean(i) for i in x]
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items()}
        return x

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": clean(detail)})

    add("old_size", len(old_raw) == 20195577, len(old_raw))
    add("new_size", len(new_raw) == inj["after_size"], (len(new_raw), inj["after_size"]))
    add("ent_offset", new_h[0][0] == old_h[40][0], f"{new_h[0][0]} vs {old_h[40][0]}")
    add("pak_offset", new_h[40][0] + new_h[40][1] == len(new_raw), f"{new_h[40][0]}+{new_h[40][1]}")
    add("ent_old_pak", old_h[40][0] == 18617136, old_h[40][0])
    add("ent_new_pak", new_h[40][0] == inj["new_pak_offset"], (new_h[40][0], inj["new_pak_offset"]))
    add("ent_length", new_h[0][1] == inj["new_entity_length"], (new_h[0][1], inj["new_entity_length"]))

    # 除 ENTITIES / PAK 外，所有 lump 的数据必须逐字节一致
    for i in range(64):
        if i in (0, 40):
            continue
        a = old_h[i]
        b = new_h[i]
        if a[1] == 0 and b[1] == 0:
            add(f"lump{i}_empty", a[0] == b[0], (a, b))
        else:
            ok = a[0] == b[0] and a[1] == b[1] and old_raw[a[0]:a[0]+a[1]] == new_raw[b[0]:b[0]+b[1]]
            add(f"lump{i}_same", ok, {"old": a, "new": b})

    new_e = new_raw[new_h[0][0]:new_h[0][0]+new_h[0][1]]
    expected_entities = 1119 + len(inj["props"])
    add("ent_braces", new_e.count(b"{") == new_e.count(b"}") == expected_entities, (new_e.count(b"{"), new_e.count(b"}"), expected_entities))
    add("ent_start", new_e.startswith(b'{\n"classname" "worldspawn"'), new_e[:30])
    add("ent_end", new_e.rstrip().endswith(b"}"), new_e[-30:])
    add("ent_no_vmf_keyword", b'"entity"' not in new_e and not new_e.lstrip().startswith(b"entity"), "no VMF entity keyword")
    for prop in inj["props"]:
        name = prop["name"]
        add(f"ent_{name}", f'"targetname" "{name}"'.encode() in new_e, "present")
    add("ent_models", all(prop["model"].encode() in new_e for prop in inj["props"]), "4 model paths")

    # 旧 PAK 原样搬移
    old_pak = old_raw[old_h[40][0]:old_h[40][0]+old_h[40][1]]
    new_pak = new_raw[new_h[40][0]:new_h[40][0]+new_h[40][1]]
    add("pak_identical", old_pak == new_pak and new_h[40][1] == old_h[40][1], (len(old_pak), len(new_pak)))

    # 写入游戏 loose，并核验
    shutil.copyfile(NEW, GAME)
    add("game_copy_hash", sha(NEW) == sha(GAME), sha(NEW))
    add("game_copy_size", GAME.stat().st_size == NEW.stat().st_size, GAME.stat().st_size)

    passed = sum(c["ok"] for c in checks)
    result = {"all_pass": passed == len(checks), "passed": passed, "total": len(checks),
              "checks": checks, "new_sha256": sha(NEW), "game_sha256": sha(GAME),
              "new_size": NEW.stat().st_size}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": result["all_pass"], "passed": passed, "total": len(checks),
                      "new_sha256": result["new_sha256"], "new_size": result["new_size"]}, ensure_ascii=False, indent=2))
    for c in checks:
        if not c["ok"]:
            print("FAIL", c)


if __name__ == "__main__":
    main()

