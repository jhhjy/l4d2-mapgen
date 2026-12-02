# -*- coding: utf-8 -*-
"""R169：把 wheat_c3 信箱从相机身后移到道路左缘，并重建 ENT 段。

出生点 3000,1000 实际朝向 +y，公路左缘在 x≈2669；旧 2920,900 落在相机
右后方。新 2680,1120 在公路左缘、贴近麦茬，地面采样
coord2map/wheat_rut 顶面 521.2，底边 521.2。

新 y 坐标比旧值多 1 字节，所以不能只做等长替换：读取原 ENT、替换 origin、
按 4 字节对齐后放回原 ent_off，PAK 及其后的 lump 偏移统一平移 delta。
仍然只有一段 ENT，不生成第二段历史 ENT。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c3.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c3.bsp")
OUT = ROOT / "reports" / "r169_wheat_c3_mailbox_road.json"
LH, ENT, PAK = 12, 0, 40

OLD = '"origin" "2920.00 900.00 535.20"'
NEW = '"origin" "2680.00 1120.00 535.20"'


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """重建 ENT 段，平移 PAK 偏移并同步游戏 loose。"""
    raw = BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if ent_off + ent_len != pak_off:
        raise SystemExit("ENT 与 PAK 之间存在额外段，拒绝二次追加")
    ent_text = raw[ent_off:ent_off + ent_len].decode("utf-8", "replace")
    if ent_text.count(OLD) != 1:
        raise SystemExit("BSP 中旧信箱 origin 不唯一")

    new_ent = ent_text.replace(OLD, NEW, 1).encode("utf-8").rstrip(b"\x00 \t\r\n") + b"\n"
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

    tmp = BSP.with_suffix(".bsp.r169road")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    data = VMF.read_bytes()
    if data.count(OLD.encode()) != 1:
        raise SystemExit("VMF 中旧信箱 origin 不唯一")
    VMF.write_bytes(data.replace(OLD.encode(), NEW.encode(), 1))

    result = {
        "round": "R169",
        "map": "wheat_c3",
        "action": "move mailbox to left road edge",
        "old": "2920.00 900.00 535.20",
        "new": "2680.00 1120.00 535.20",
        "ground_z": 521.2,
        "model_min_z": -14.0,
        "bottom_z": 521.2,
        "ent": {"offset": ent_off, "old_length": ent_len, "new_length": len(new_ent)},
        "pak": {"old_offset": pak_off, "new_offset": pak_off + delta, "length": pak_len},
        "entity_delta_bytes": delta,
        "bsp_bytes": BSP.stat().st_size,
        "bsp_sha256": sha(BSP),
        "vmf_bytes": VMF.stat().st_size,
        "vmf_sha256": sha(VMF),
        "game_loose_sha256": sha(GAME_BSP),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
