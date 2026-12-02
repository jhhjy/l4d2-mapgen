# -*- coding: utf-8 -*-
"""R177：把 metro_c1 垃圾桶从 prop_dynamic_override 转为 prop_physics。

原因：R176 的 solid 6 在 prop_dynamic_override 上不产生实体碰撞，
玩家可穿过桶。这里改 classname，并设 spawnflags=1（Start Asleep），
避免物理桶入场时自己滑动。改 ENT 长度后同步平移 PAK 偏移。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "metro_c1.vmf"
OUT = ROOT / "reports" / "r177_metro_c1_physics_inject.json"
TARGET_ENT = b'"targetname" "r175_metro_c1_trashcan"'
TARGET_TXT = '"targetname" "r175_metro_c1_trashcan"'
OLD_CLASS = b'"classname" "prop_dynamic_override"'
NEW_CLASS = b'"classname" "prop_physics"'


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def change_bsp() -> dict:
    """改目标实体 classname/spawnflags，并重建 ENT + 平移 PAK。"""
    raw = BSP_PATH.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent_off, ent_len = h[0][0], h[0][1]
    pak_off = h[40][0]
    if ent_off + ent_len != pak_off:
        raise SystemExit("ENT/PAK 不连续")

    current = raw[ent_off:ent_off + ent_len]
    start = current.find(TARGET_ENT)
    if start < 0:
        raise SystemExit("BSP 找不到目标实体")
    ent_start = current.rfind(b"{", 0, start)
    class_pos = current.find(OLD_CLASS, ent_start, start)
    if class_pos < 0:
        raise SystemExit("BSP 目标实体不是 prop_dynamic_override")
    spawned_pos = current.find(b'"spawnflags" "0"', start, current.find(b"}", start))
    if spawned_pos < 0:
        raise SystemExit("BSP 目标实体 spawnflags 不是 0")

    new_ent = current[:class_pos] + NEW_CLASS + current[class_pos + len(OLD_CLASS):]
    # 类名变短后必须重新定位 spawnflags，不能复用旧偏移，否则会重复截断。
    start_new = new_ent.find(TARGET_ENT)
    spawned_pos = new_ent.find(b'"spawnflags" "0"', start_new, new_ent.find(b"}", start_new))
    if spawned_pos < 0:
        raise SystemExit("BSP 转换后 spawnflags 不是 0")
    new_ent = new_ent[:spawned_pos] + b'"spawnflags" "1"' + new_ent[spawned_pos + len(b'"spawnflags" "0"'):]
    # ENT 尾部补到 4 字节对齐，避免引擎按旧长度截断最后一个字符串。
    new_ent += b"\n" * ((4 - len(new_ent) % 4) % 4)
    new_len = len(new_ent)
    delta = new_len - ent_len

    body = raw[:ent_off] + new_ent + raw[pak_off:]
    header_len = 12 + 64 * 16
    header = bytearray(raw[:header_len])
    for i, (off, length, version, fourcc) in enumerate(h):
        if i == 0:
            off, length = ent_off, new_len
        elif off >= pak_off and length:
            off += delta
        struct.pack_into("<iiii", header, 12 + i * 16, off, length, version, fourcc)
    final = bytes(header) + body[header_len:]
    if len(final) != len(raw) + delta:
        raise SystemExit("BSP 体积异常")
    BSP_PATH.write_bytes(final)
    return {"old_ent_len": ent_len, "new_ent_len": new_len, "delta": delta, "pak_off": pak_off + delta}


def change_vmf() -> dict:
    """只替换目标 entity 块的 classname 和 spawnflags。"""
    text = VMF_PATH.read_text(encoding="utf-8")
    idx = text.index(TARGET_TXT)
    ent_start = text.rfind("entity", 0, idx)
    ent_end = text.find("\n}", idx)
    if ent_start < 0 or ent_end < 0:
        raise SystemExit("VMF 目标实体边界异常")
    block = text[ent_start:ent_end]
    if '"classname" "prop_dynamic_override"' not in block:
        raise SystemExit("VMF 目标实体不是 prop_dynamic_override")
    block = block.replace('"classname" "prop_dynamic_override"', '"classname" "prop_physics"')
    block = block.replace('"spawnflags" "0"', '"spawnflags" "1"', 1)
    new_text = text[:ent_start] + block + text[ent_end:]
    VMF_PATH.write_text(new_text, encoding="utf-8")
    return {"old_chars": len(text), "new_chars": len(new_text)}


def main() -> None:
    """执行转换并输出。"""
    bsp_info = change_bsp()
    vmf_info = change_vmf()
    result = {
        "round": "R177",
        "map": "metro_c1",
        "target": "r175_metro_c1_trashcan",
        "class_before": "prop_dynamic_override",
        "class_after": "prop_physics",
        "spawnflags": "1",
        "bsp": bsp_info,
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "vmf": vmf_info,
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
