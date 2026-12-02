# -*- coding: utf-8 -*-
"""R170：island_c1 撤离舱内、托盘右侧补一只真实汽油桶。

落点 2700,-250 在托盘 (2700,-339) 的侧前方，避开武器刷新点和救生圈；
舱内地面顶面 732.0，gascan hull min_z=-10.719，所以 origin z=742.719，
桶底正好贴地。用 prop_physics/solid 6，保留可碰撞的实体感。

脚本可重入：若 BSP 已经有目标实体，只校验 BSP 并补 VMF，避免重复追加。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

from srctools.vmf import Entity, VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "island_c1.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
OUT = ROOT / "reports" / "r170_island_c1_gascan_inject.json"
LH, ENT, PAK = 12, 0, 40
TARGET = "r170_island_c1_gascan"

PROP = {
    "classname": "prop_physics",
    "targetname": TARGET,
    "model": "models/props_junk/gascan001a.mdl",
    "origin": "2700.00 -250.00 742.72",
    "angles": "0.00 20.00 0.00",
    "solid": "6",
    "spawnflags": "0",
    "rendermode": "0",
}


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """BSP 插入实体，VMF 追加同名字段，并同步游戏 loose。"""
    raw = BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off = h[PAK][0]
    if ent_off + ent_len != pak_off:
        raise SystemExit("ENT 与 PAK 不连续，不能用当前替换方式")

    old = raw[ent_off:ent_off + ent_len]
    if TARGET.encode() in old:
        # 重入分支：BSP 已写入，保留原长度，不再追加。
        new_ent = old
        delta = 0
        print("BSP 已有目标实体，跳过追加")
    else:
        block = "\n".join([
            "{",
            f'"classname" "{PROP["classname"]}"',
            f'"targetname" "{PROP["targetname"]}"',
            f'"model" "{PROP["model"]}"',
            f'"origin" "{PROP["origin"]}"',
            f'"angles" "{PROP["angles"]}"',
            f'"solid" "{PROP["solid"]}"',
            f'"spawnflags" "{PROP["spawnflags"]}"',
            f'"rendermode" "{PROP["rendermode"]}"',
            "}",
        ]).encode("utf-8")
        new_ent = old.rstrip(b"\x00 \t\r\n") + b"\n" + block + b"\n"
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
        tmp = BSP.with_suffix(".bsp.r170tmp")
        tmp.write_bytes(final)
        if tmp.stat().st_size != len(raw) + delta:
            raise SystemExit("BSP 体积异常")
        shutil.move(str(tmp), str(BSP))
        shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.parse(str(VMF_PATH))
    if not any(e.get("targetname") == TARGET for e in vmf.entities):
        ids = [int(e["id"]) for e in vmf.entities if str(e.get("id", "")).isdigit()]
        p = dict(PROP, id=str(max(ids, default=0) + 1))
        vmf.entities.append(Entity(vmf, p))
        with open(VMF_PATH, "w", encoding="utf-8", newline="\n") as fp:
            vmf.export(fp, inc_version=False)
        print("VMF 已追加目标实体")
    else:
        print("VMF 已有目标实体，跳过追加")

    result = {
        "round": "R170",
        "map": "island_c1",
        "prop": PROP,
        "ground_z": 732.0,
        "model_min_z": -10.719,
        "origin_z": 742.72,
        "ent": {"offset": ent_off, "old_length": ent_len, "new_length": len(new_ent)},
        "pak": {"old_offset": pak_off, "new_offset": pak_off + delta},
        "entity_delta_bytes": delta,
        "bsp_bytes": BSP.stat().st_size,
        "bsp_sha256": sha(BSP),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
        "game_loose_sha256": sha(GAME_BSP),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
