# -*- coding: utf-8 -*-
"""R233：wheat_c2 暴雨土路补三处浅积水（纯视觉，贴地）。

只追加 ENTITIES + 同步 VMF，不动 brush/NAV/PVS/光照。
puddle 模型来自 pak01，wheat_c2 当前没有同类实例。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
PACK = ROOT / "maps" / "wheat_campaign.vpk"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c2.bsp")
OUT = ROOT / "reports" / "r233_wheat_c2_puddle_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_BSP_SHA = "D3D5917E68B665A41D43DD26B9808C13B4A669CD03E811AEB60AAB7511E84B4D"
EXPECTED_PACK_SHA = "6344B74992418FCE7BC9C40CFE8A5A0D705E72497D2F80AA1615E2C59D01452F"
EXPECTED_VMF_BYTES = 2800386

PROPS = [
    {
        "name": "r233_wheat_c2_puddle_large",
        "model": "models/effects/urban_puddle_model03a.mdl",
        "origin": (6320.00, 6040.00, 521.05),
        "angles": (0.0, 12.0, 0.0),
        "scale": 0.80,
        "id": 990233,
        "note": "最大一片，覆盖右车道与车辙，中心地面 521.0",
    },
    {
        "name": "r233_wheat_c2_puddle_medium",
        "model": "models/effects/urban_puddle_model02a.mdl",
        "origin": (6255.00, 6125.00, 521.18),
        "angles": (0.0, -22.0, 0.0),
        "scale": 0.75,
        "id": 990234,
        "note": "出生点前方 75 单位，覆盖两条车辙之间的低洼",
    },
    {
        "name": "r233_wheat_c2_puddle_small",
        "model": "models/effects/urban_puddle_model01a.mdl",
        "origin": (6390.00, 6150.00, 521.08),
        "angles": (0.0, 40.0, 0.0),
        "scale": 0.90,
        "id": 990235,
        "note": "右侧路肩小水洼，靠白栅栏但不压栅栏",
    },
]


def sha(data: bytes | Path) -> str:
    """字节或路径的 SHA256，统一大写。"""
    if isinstance(data, Path):
        data = data.read_bytes()
    return hashlib.sha256(data).hexdigest().upper()


def block(p: dict) -> str:
    """BSP 纯实体块；BSP ENT 不能带 entity 关键字。"""
    return "\n".join([
        "{",
        f'"classname" "prop_dynamic_override"',
        f'"targetname" "{p["name"]}"',
        f'"model" "{p["model"]}"',
        f'"origin" "{p["origin"][0]:.2f} {p["origin"][1]:.2f} {p["origin"][2]:.2f}"',
        f'"angles" "{p["angles"][0]:.1f} {p["angles"][1]:.1f} {p["angles"][2]:.1f}"',
        '"solid" "0"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        '"rendercolor" "255 255 255"',
        '"renderamt" "255"',
        f'"modelscale" "{p["scale"]:.2f}"',
        '"disableshadows" "1"',
        '"fademindist" "-1"',
        '"fademaxdist" "0"',
        "}",
    ]) + "\n"


def vmf_block(p: dict) -> str:
    """VMF 可重编译实体块。"""
    lines = block(p).strip().splitlines()
    return "\r\n".join(["entity", "{", f'"id" "{p["id"]}"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """备份、注入并记录。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_BSP_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    if sha(PACK) != EXPECTED_PACK_SHA:
        raise SystemExit(f"源包哈希不符: {sha(PACK)}")
    if VMF.stat().st_size != EXPECTED_VMF_BYTES:
        raise SystemExit(f"VMF 体积不符: {VMF.stat().st_size}")

    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r233_wheat_c2_puddle" in old_ent:
        raise SystemExit("积水实体已存在")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\L4D2_Work") / f"r233_wheat_c2_puddles_{stamp}"
    backup.mkdir(parents=True)
    for src in (BSP, VMF, PACK):
        shutil.copy2(src, backup / src.name)
    print("BACKUP", backup)

    blocks = b"".join(block(p).encode("utf-8") for p in PROPS)
    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + blocks
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)
    delta = len(new_ent) - ent_len

    body = raw[:ent_off] + new_ent + raw[ent_off + ent_len:]
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = ent_off, len(new_ent)
        elif off >= ent_off + ent_len and length:
            off += delta
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final = bytes(header) + body[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r233tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r233_wheat_c2_puddle" in vmf:
        raise SystemExit("VMF 中积水实体已存在")
    if not vmf.endswith(b"\n"):
        vmf += b"\r\n"
    for p in PROPS:
        vmf += vmf_block(p).encode("utf-8")
    VMF.write_bytes(vmf)

    # 只允许 ENTITIES 变化：逐 lump 比对。
    new_raw = BSP.read_bytes()
    nh = [struct.unpack_from("<iiii", new_raw, LH + i * 16) for i in range(64)]
    changed = []
    for i in range(64):
        if i == ENT:
            continue
        a, b = h[i], nh[i]
        if a[0] == b[0] and a[1] == b[1]:
            same = raw[a[0]:a[0] + a[1]] == new_raw[b[0]:b[0] + b[1]]
        else:
            same = False
        if not same:
            changed.append(i)

    audit = {
        "round": "R233",
        "map": "wheat_c2",
        "change": "rain puddles on the dirt road",
        "props": PROPS,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_BSP_SHA,
            "ent": [ent_off, ent_len],
            "pak": [pak_off, pak_len],
            "vmf_bytes": EXPECTED_VMF_BYTES,
        },
        "after": {
            "bsp_bytes": BSP.stat().st_size,
            "bsp_sha256": sha(BSP),
            "vmf_bytes": VMF.stat().st_size,
            "ent": [ent_off, len(new_ent)],
            "pak": [pak_off + delta, pak_len],
            "entity_delta_bytes": delta,
        },
        "changed_lumps": changed,
        "only_entities_changed": changed == [],
        "backup": str(backup),
        "backup_pack": str(backup / PACK.name),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
