# -*- coding: utf-8 -*-
"""R234：island_c1 出生木甲板东墙补一只壁挂救生圈。

复用本图已加载的 life_ring001.mdl，只追加 ENTITIES + 同步 VMF；
不动 brush/NAV/PVS/光照，不改天气。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
VMF = ROOT / "maps" / "campaign" / "island_c1.vmf"
PACK = ROOT / "maps" / "island_campaign.vpk"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
OUT = ROOT / "reports" / "r234_island_c1_lifering_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_BSP_SHA = "4E47512A84F867D32DB2EAF4448905B72C771A4B6B472CE4A7C45898AC8077D9"
EXPECTED_PACK_SHA = "6B32AC41C432C0BC245D5532E072A1ECCA7A7DD63A21A7E33F6F741CD4E9217A"
EXPECTED_ENT = (1036, 274346)
EXPECTED_PAK = (9613866, 1578466)
EXPECTED_VMF_BYTES = 3466920

PROP = {
    "name": "r234_island_c1_wall_lifering",
    "classname": "prop_dynamic",
    "model": "models/props_urban/life_ring001.mdl",
    "origin": (3024.15, -300.00, 800.00),
    "angles": (90.0, 0.0, 0.0),
    "solid": 0,
    "scale": 1.0,
    "note": "东墙内表面 x=3026；pitch 90 让救生圈竖立成 YZ 平面，厚 3.5，背面 x=3025.9 贴墙；中心高 1.73 m",
}


def sha(data) -> str:
    """字节或路径的 SHA256，统一大写。"""
    if isinstance(data, (str, Path)):
        data = Path(data).read_bytes()
    return hashlib.sha256(data).hexdigest().upper()


def block() -> str:
    """BSP 纯实体块；不能带 entity 关键字。"""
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
        f'"modelscale" "{PROP["scale"]:.1f}"',
        '"disableshadows" "0"',
        '"fademindist" "-1"',
        '"fademaxdist" "0"',
        "}",
    ]) + "\n"


def vmf_block() -> str:
    """VMF 可重编译实体块。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990234"'] + lines[1:-1] + ["}", ""])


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
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r234_island_c1_wall_lifering" in old_ent:
        raise SystemExit("救生圈实体已存在")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    work = Path(r"D:\L4D2_Work")
    existing = sorted(work.glob("r234_island_c1_lifering_*"))
    backup = existing[-1] if existing else work / f"r234_island_c1_lifering_{stamp}"
    if not backup.exists():
        backup.mkdir(parents=True)
        for src in (BSP, VMF, PACK):
            shutil.copy2(src, backup / src.name)
        shutil.copy2(GAME_BSP, backup / "game_island_c1.bsp")
    print("BACKUP", backup)

    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block().encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)
    # 不把 ENT 插到文件中部：GAME_LUMP 里有绝对 file_off，任何中部插入都可能移位。
    # 改为把新 ENT 追加到文件末尾，只改 ENT 的 header 指针，其余 lump 偏移不动。
    ent_off_new = len(raw)
    pad = (-ent_off_new) % 4
    body = raw + (b"\n" * pad) + new_ent
    delta = pad + len(new_ent)

    header = bytearray(raw[:LH + 64 * 16])
    struct.pack_into("<iiii", header, LH + ENT * 16, ent_off_new + pad, len(new_ent), h[ENT][2], h[ENT][3])
    final = bytes(header) + body[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r234tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r234_island_c1_wall_lifering" in vmf:
        raise SystemExit("VMF 中救生圈实体已存在")
    if not vmf.endswith(b"\n"):
        vmf += b"\r\n"
    vmf += vmf_block().encode("utf-8")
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
        "round": "R234",
        "map": "island_c1",
        "change": "wall-mounted life ring on the east wall of the spawn deck",
        "prop": PROP,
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
            "ent": [ent_off_new + pad, len(new_ent)],
            "pak": [pak_off, pak_len],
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
