# -*- coding: utf-8 -*-
"""R129 skyscraper_c3 维护间地面排水沟与油漆桶注入审计。"""
import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
NEW = ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"
OLD = ROOT / "maps" / "r129_skyscraper_c3_fire_backup_20261128-1836" / "skyscraper_c3.bsp"
INJ = ROOT / "reports" / "r129_skyscraper_c3_drain_audit.json"
OUT = ROOT / "reports" / "r129_skyscraper_c3_audit.json"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c3.bsp")
LH = 12


def sha(p):
    """返回文件 SHA256 大写十六进制。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lumps(p):
    """读出 BSP 64 个 lump 的 offset/length/version/fourCC。"""
    raw = p.read_bytes()
    return raw, [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def clean(x):
    """把 bytes 转成短十六进制，便于审计 JSON 阅读。"""
    if isinstance(x, bytes):
        return x.hex()[:96]
    if isinstance(x, (list, tuple)):
        return [clean(i) for i in x]
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    return x


def main():
    old_raw, old_h = lumps(OLD)
    new_raw, new_h = lumps(NEW)
    inj = json.loads(INJ.read_text(encoding="utf-8"))
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": clean(detail)})

    add("old_size", len(old_raw) == 22_927_408, len(old_raw))
    add("new_size", len(new_raw) == inj["after_size"], (len(new_raw), inj["after_size"]))
    add("entity_offset", new_h[0][0] == old_h[40][0], (new_h[0][0], old_h[40][0]))
    add("pak_end", new_h[40][0] + new_h[40][1] == len(new_raw), (new_h[40][0], new_h[40][1], len(new_raw)))
    add("old_pak", old_h[40][0] == 21_349_084, old_h[40][0])
    add("new_pak", new_h[40][0] == inj["new_pak_offset"], (new_h[40][0], inj["new_pak_offset"]))
    add("entity_length", new_h[0][1] == inj["new_entity_length"], (new_h[0][1], inj["new_entity_length"]))

    # 除 ENTITIES / PAK 外，其余 62 个 lump 必须逐字节一致；DCT 在 52/55/56 也包含在内。
    for i in range(64):
        if i in (0, 40):
            continue
        a, b = old_h[i], new_h[i]
        if a[1] == 0 and b[1] == 0:
            add(f"lump{i}_empty", a[0] == b[0], (a, b))
        else:
            ok = a[0] == b[0] and a[1] == b[1] and old_raw[a[0]:a[0]+a[1]] == new_raw[b[0]:b[0]+b[1]]
            add(f"lump{i}_same", ok, {"old": a, "new": b})

    new_e = new_raw[new_h[0][0]:new_h[0][0]+new_h[0][1]]
    old_e = old_raw[old_h[0][0]:old_h[0][0]+old_h[0][1]]
    expected_braces = old_e.count(b"{") + len(inj["props"])
    add("entity_braces", new_e.count(b"{") == new_e.count(b"}") == expected_braces,
        (new_e.count(b"{"), new_e.count(b"}"), expected_braces))
    add("entity_start", new_e.startswith(b'{\n"classname" "worldspawn"'), new_e[:30])
    add("entity_end", new_e.rstrip().endswith(b"}"), new_e[-30:])
    add("no_vmf_keyword", b'"entity"' not in new_e and not new_e.lstrip().startswith(b"entity"), "no VMF entity keyword")
    for p in inj["props"]:
        add(f"target_{p['name']}", f'"targetname" "{p["name"]}"'.encode() in new_e, "present")
        add(f"origin_{p['name']}", f'"origin" "{p["origin"][0]:.3f} {p["origin"][1]:.3f} {p["origin"][2]:.3f}"'.encode() in new_e, p["origin"])
    add("models", all(p["model"].encode() in new_e for p in inj["props"]), "5 model paths")

    old_pak = old_raw[old_h[40][0]:old_h[40][0]+old_h[40][1]]
    new_pak = new_raw[new_h[40][0]:new_h[40][0]+new_h[40][1]]
    add("pak_identical", old_pak == new_pak and old_h[40][1] == new_h[40][1], (len(old_pak), len(new_pak)))

    shutil.copyfile(NEW, GAME)
    add("game_hash", sha(NEW) == sha(GAME), sha(NEW))
    add("game_size", GAME.stat().st_size == NEW.stat().st_size, GAME.stat().st_size)

    passed = sum(c["ok"] for c in checks)
    result = {
        "all_pass": passed == len(checks),
        "passed": passed,
        "total": len(checks),
        "new_sha256": sha(NEW),
        "game_sha256": sha(GAME),
        "new_size": NEW.stat().st_size,
        "checks": checks,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("all_pass", "passed", "total", "new_sha256", "new_size")}, ensure_ascii=False, indent=2))
    for c in checks:
        if not c["ok"]:
            print("FAIL", c)


if __name__ == "__main__":
    main()
