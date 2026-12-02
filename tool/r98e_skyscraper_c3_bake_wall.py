# -*- coding: utf-8 -*-
"""R98e：给 skyscraper_c3 挡墙附近加 2 盏静态 light，并用 vrad -both 烘焙。

静态 light 会烘进 LDR/HDR lightmap；-both 保证游戏实际读取的 HDR 也更新。
只加光，不改几何/NAV/PVS。实体用 raw ENTITIES lump 注入，避免 BSP.save
重写 LEAFS/FACES；vrad 只应改 LIGHTING/LIGHTING_HDR。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
from datetime import datetime
from pathlib import Path

from srctools import Entity, VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VRAD = GAME / "bin" / "vrad.exe"
NAME = "skyscraper_c3"
VMF_PATH = CAMPAIGN / f"{NAME}.vmf"
BSP_PATH = CAMPAIGN / f"{NAME}.bsp"
GAME_PATH = GAME / "left4dead2" / "maps" / f"{NAME}.bsp"
LOGS = ROOT / "reports" / "r98e_vrad"
LIGHTS = [
    (2000, 1250, 600, "210 225 245 350", 900),
    (500, 2200, 600, "210 225 245 350", 900),
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def light_entity(vmf_file, x, y, z, color, dist) -> Entity:
    return Entity(vmf_file, keys={
        "classname": "light",
        "origin": f"{x} {y} {z}",
        "_light": color,
        "_distance": str(dist),
        "style": "0",
    })


def write_bsp_ent(path: Path, new_text: str) -> None:
    """附录新实体字符串，改 ENTITIES lump 偏移/长度；不动几何 lump。"""
    raw = path.read_bytes()
    off, length, version, fourcc = struct.unpack_from("<iiii", raw, 12)
    clean = (new_text + "\n").encode("utf-8") + b"\x00"
    out = bytearray(raw)
    out.extend(clean)
    struct.pack_into("<iiii", out, 12, len(raw), len(clean), version, fourcc)
    path.write_bytes(bytes(out))


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r98e_skyscraper_c3_bake_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")
    LOGS.mkdir(parents=True, exist_ok=True)

    before_size = BSP_PATH.stat().st_size
    src = BSP(str(BSP_PATH))
    # 注意：先取原始 ENTITIES 文本，再访问 src.ents；srctools 的 ents 解析会清空该 lump。
    ent_raw = src.lumps[BSP_LUMPS.ENTITIES].data
    before_non_light = {k: sha(src.lumps[getattr(BSP_LUMPS, k)].data) for k in ("LEAFS", "FACES", "VISIBILITY", "PAKFILE")}
    before_lights = sum(1 for e in src.ents.entities if e["classname"] == "light")

    # 1) VMF 追加相同实体
    vmf = VMF.parse(VMF_PATH)
    for spec in LIGHTS:
        vmf.entities.append(light_entity(vmf, *spec))
    temp_vmf = backup / f"{NAME}_after.vmf"
    with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)

    # 2) 原始 ENTITIES lump 文本追加，不动 LEAFS/FACES
    ent_text = ent_raw.rstrip(b"\x00").decode("utf-8", "ignore")
    for x, y, z, color, dist in LIGHTS:
        ent_text += f'\n{{\n"classname" "light"\n"origin" "{x} {y} {z}"\n"_light" "{color}"\n"_distance" "{dist}"\n"style" "0"\n}}'
    temp_bsp = backup / f"{NAME}_after.bsp"
    shutil.copy2(BSP_PATH, temp_bsp)
    write_bsp_ent(temp_bsp, ent_text)
    pret = BSP(str(temp_bsp))
    if sum(1 for e in pret.ents.entities if e["classname"] == "light") != before_lights + len(LIGHTS):
        raise SystemExit("raw 实体注入后 light 数异常")
    pre_non_light = {k: sha(pret.lumps[getattr(BSP_LUMPS, k)].data) for k in ("LEAFS", "FACES", "VISIBILITY", "PAKFILE")}
    if pre_non_light != before_non_light:
        raise SystemExit(f"raw 注入改了非光照 lump: {[k for k in before_non_light if pre_non_light[k] != before_non_light[k]]}")

    # 3) vrad -both 烘焙 LDR/HDR
    cmd = [str(VRAD), "-game", str(GAME / "left4dead2"), "-both", str(temp_bsp)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    log = LOGS / "vrad.log"
    log.write_text((p.stdout or "") + "\n---STDERR---\n" + (p.stderr or ""), encoding="utf-8")
    print("VRAD_RETURN", p.returncode, "LOG", log)
    if p.returncode != 0:
        raise SystemExit(f"vrad 失败，见 {log}")

    after = BSP(str(temp_bsp))
    after_lights = sum(1 for e in after.ents.entities if e["classname"] == "light")
    if after_lights != before_lights + len(LIGHTS):
        raise SystemExit(f"烘焙后 light 数异常 {after_lights} != {before_lights + len(LIGHTS)}")
    after_non_light = {k: sha(after.lumps[getattr(BSP_LUMPS, k)].data) for k in ("LEAFS", "FACES", "VISIBILITY", "PAKFILE")}
    changed = [k for k in before_non_light if after_non_light[k] != before_non_light[k]]
    if changed:
        raise SystemExit(f"vrad 改了非光照 lump {changed}")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)
    result = {
        "round": "R98e",
        "map": NAME,
        "backup": str(backup),
        "size_before": before_size,
        "size_after": temp_bsp.stat().st_size,
        "sha256": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "lights_before": before_lights,
        "lights_after": after_lights,
        "non_light_lumps_unchanged": True,
        "vrad_return": p.returncode,
    }
    (ROOT / "reports" / "r98e_skyscraper_c3_bake.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
