# -*- coding: utf-8 -*-
"""R232：island_c2 胎堆旁沙地补一只滚落平躺的旧轮胎（纯视觉，贴地）。

轮胎模型 tire001 在本图已有 7 个静态实例，属于已加载模型；
用 prop_dynamic_override 只追加 ENTITIES，不动 brush/NAV/PVS。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
PACK = ROOT / "maps" / "island_campaign.vpk"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c2.bsp")
OUT = ROOT / "reports" / "r232_island_c2_tire_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "45BA8D93DFBA71E3E9987F0D4CA339AB288DB2C7146B4519505CA21A95E70675"
EXPECTED_ENT = (6829796, 133176)
EXPECTED_PAK = (6962972, 1578423)
EXPECTED_VMF_BYTES = 3127861

PROP = {
    "name": "r232_island_c2_loose_tire",
    "classname": "prop_dynamic_override",
    "model": "models/props_urban/tire001.mdl",
    "origin": (-2313.00, -1841.20, 1228.10),
    "angles": (90.0, 62.0, 0.0),
    "solid": 0,
    "skin": 0,
    "note": "胎堆南侧 135 单位沙地；pitch 90 平放，胎底按 25 点地面最低值埋 0.30",
}


def sha(data) -> str:
    """字节或路径的 SHA256，统一大写。"""
    if isinstance(data, (str, Path)):
        data = Path(data).read_bytes()
    return hashlib.sha256(data).hexdigest().upper()


def block() -> str:
    """BSP 纯实体块。"""
    return "\n".join([
        "{",
        f'"classname" "{PROP["classname"]}"',
        f'"targetname" "{PROP["name"]}"',
        f'"model" "{PROP["model"]}"',
        f'"origin" "{PROP["origin"][0]:.2f} {PROP["origin"][1]:.2f} {PROP["origin"][2]:.2f}"',
        f'"angles" "{PROP["angles"][0]:.1f} {PROP["angles"][1]:.1f} {PROP["angles"][2]:.1f}"',
        f'"solid" "{PROP["solid"]}"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        '"rendercolor" "255 255 255"',
        '"renderamt" "255"',
        f'"skin" "{PROP["skin"]}"',
        '"modelscale" "1.0"',
        '"disableshadows" "0"',
        '"fademindist" "-1"',
        '"fademaxdist" "0"',
        "}",
    ]) + "\n"


def vmf_block() -> str:
    """VMF 可重编译实体块。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990232"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """备份、注入并记录。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r232_island_c2_loose_tire" in old_ent:
        raise SystemExit("轮胎实体已存在")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r232_island_c2_tire_{stamp}"
    backup.mkdir(parents=True)
    for src in (BSP, VMF, PACK):
        shutil.copy2(src, backup / src.name)
    print("BACKUP", backup)

    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block().encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)
    delta = len(new_ent) - ent_len

    body = raw[:ent_off] + new_ent + raw[pak_off:]
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = ent_off, len(new_ent)
        elif off >= pak_off and length:
            off += delta
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final = bytes(header) + body[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r232tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if len(vmf) != EXPECTED_VMF_BYTES:
        raise SystemExit(f"VMF 体积不符: {len(vmf)}")
    if b"r232_island_c2_loose_tire" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    # 只允许 ENTITIES 变化：逐 lump 比对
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
        "round": "R232",
        "map": "island_c2",
        "change": "storm-loosened tire lying flat on the sand beside the tire stack",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_SHA,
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
            "file_delta_bytes": BSP.stat().st_size - len(raw),
        },
        "changed_lumps": changed,
        "only_entities_changed": changed == [],
        "backup": str(backup),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
