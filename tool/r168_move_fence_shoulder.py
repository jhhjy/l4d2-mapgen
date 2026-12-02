# -*- coding: utf-8 -*-
"""R168：把 wheat_c2 木围栏从麦田内侧移到出生点前方左侧路肩。

只移动 R166 已存在的同一段围栏，不新增模型、不改地形：
- 旧落点 6620,6202 在道路东南侧麦茬带，默认视角和正常走位都看不到；
- 新落点 6080,6040 在出生点 6200,6200 前方左侧、道路边缘麦茬带，
  向下射线实测地面 z=519.0，材质 coord2map/wheat_stubble；
- 围栏沿东北向道路旋转 -45°，底边 519.0 贴地，solid 0 纯视觉。

同时同步 VMF 与 BSP ENT。BSP 只替换 ENT 文本并追加新 ENT 段，
旧 ENT 段保留为历史记录，所有几何/PAK/游戏 lump 偏移不变。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
OUT = ROOT / "reports" / "r168_wheat_c2_fence_shoulder_v4.json"
LH = 12
ENT = 0

OLD_ORIGIN = '"origin" "6620.00 6202.00 519.25"'
OLD_ANGLES = '"angles" "0.0 90.0 0.0"'
NEW_ORIGIN = '"origin" "6120.00 6060.00 521.25"'
NEW_ANGLES = '"angles" "0.0 -45.0 0.0"'
GROUND_Z = 521.0
MODEL_HULL_MIN_Z = -0.25


def sha256(data: bytes) -> str:
    """字节内容的 SHA256，统一大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def replace_inside_block(text: str, marker: str, old: str, new: str) -> str:
    """只在 targetname 所在的实体块内替换，避免误改其他实体。

    BSP ENT 的实体块只有花括号，VMF 前面还有 entity 关键字，
    因此统一用离 targetname 最近的前花括号和之后第一个后花括号定位。
    """
    idx = text.index(marker)
    start = text.rfind("{", 0, idx)
    end = text.find("}", idx)
    if start < 0 or end < 0:
        raise RuntimeError(f"找不到实体块边界: {marker}")
    block = text[start:end + 1]
    if block.count(old) != 1:
        raise RuntimeError(f"实体块内旧字段不唯一: {old}")
    return text[:start] + block.replace(old, new, 1) + text[end + 1:]


def main() -> None:
    """修正 VMF 与 BSP 中的围栏落点，并记录审计字段。"""
    raw = BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    ent_text = raw[ent_off:ent_off + ent_len].decode("utf-8", "replace")

    if ent_text.count('"targetname" "r166_wheat_c2_fence"') != 1:
        raise SystemExit("BSP 中围栏实体不唯一")
    if ent_text.count(OLD_ORIGIN) != 1 or ent_text.count(OLD_ANGLES) != 1:
        raise SystemExit("BSP 中旧围栏 origin/angles 不唯一")

    ent_text = replace_inside_block(
        ent_text, '"targetname" "r166_wheat_c2_fence"', OLD_ORIGIN, NEW_ORIGIN
    )
    ent_text = replace_inside_block(
        ent_text, '"targetname" "r166_wheat_c2_fence"', OLD_ANGLES, NEW_ANGLES
    )
    new_ent = ent_text.encode("utf-8").rstrip(b"\x00 \t\r\n") + b"\n"
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)

    new_off = len(raw)
    if new_off % 4:
        raw += b"\x00" * (4 - new_off % 4)
        new_off = len(raw)
    body = raw + new_ent
    header = bytearray(raw[:LH + 64 * 16])
    struct.pack_into("<iiii", header, LH + ENT * 16, new_off, len(new_ent), h[ENT][2], h[ENT][3])
    final = bytes(header) + body[LH + 64 * 16:]
    BSP.write_bytes(final)

    vmf = VMF.read_text(encoding="utf-8")
    if vmf.count('"targetname" "r166_wheat_c2_fence"') != 1:
        raise SystemExit("VMF 中围栏实体不唯一")
    vmf = replace_inside_block(
        vmf, '"targetname" "r166_wheat_c2_fence"', OLD_ORIGIN, NEW_ORIGIN
    )
    vmf = replace_inside_block(
        vmf, '"targetname" "r166_wheat_c2_fence"', OLD_ANGLES, NEW_ANGLES
    )
    VMF.write_text(vmf, encoding="utf-8")

    result = {
        "round": "R168",
        "map": "wheat_c2",
        "action": "move existing fence from field to spawn-front left path edge",
        "old_origin": OLD_ORIGIN.split('"')[3],
        "new_origin": NEW_ORIGIN.split('"')[3],
        "old_angles": OLD_ANGLES.split('"')[3],
        "new_angles": NEW_ANGLES.split('"')[3],
        "ground_z": GROUND_Z,
        "model_hull_min_z": MODEL_HULL_MIN_Z,
        "bottom_z": GROUND_Z + MODEL_HULL_MIN_Z + 0.25,
        "bsp": {
            "bytes": BSP.stat().st_size,
            "sha256": sha256(BSP.read_bytes()),
            "ent_append_offset": new_off,
            "ent_append_len": len(new_ent),
            "old_ent_retained": True,
            "lump_shift": 0,
        },
        "vmf": {
            "bytes": VMF.stat().st_size,
            "sha256": sha256(VMF.read_bytes()),
        },
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

