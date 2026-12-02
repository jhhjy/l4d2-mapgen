# -*- coding: utf-8 -*-
"""R90：maze_c2 去室内雨，只改原始 ENTITIES 文本块，不调用 BSP.save。

maze_c2 是 L4D2 特形 BSP（16.85 MB / PVS 786 KB）；srctools 的 save 会丢大量 lump。
这里按原始字节扫描实体块，把要删的 3 个实体块替换成等长空格，文件长度与所有偏移不变。
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = ROOT / "maps" / "campaign" / "maze_c2.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c2.vmf"
BACKUP = ROOT / "maps" / "r90_maze_consistency"


def is_bad_block(text: bytes) -> bool:
    return (
        (b'"classname" "func_precipitation"' in text and b'"targetname" "rain"' in text)
        or (b'"classname" "ambient_generic"' in text and (b'"targetname" "r88_rain_loop"' in text or b'rain' in text.lower()))
        or (b'"classname" "env_screenoverlay"' in text and b'rain' in text.lower())
        or (b'"classname" "env_soundscape"' in text and b'"soundscape" "Soundscape.MazeRain"' in text)
    )


def is_bad_ent(e) -> bool:
    if e["classname"] == "func_precipitation" and e.get("targetname") == "rain":
        return True
    if e["classname"] == "ambient_generic" and (e.get("targetname") == "r88_rain_loop" or "rain" in e.get("message", "").lower()):
        return True
    if e["classname"] == "env_screenoverlay" and ("rain" in e.get("targetname", "").lower() or any("rain" in e.get(k, "").lower() for k in ("OverlayName1", "OverlayName2", "OverlayName3"))):
        return True
    if e["classname"] == "env_soundscape" and e.get("soundscape") == "Soundscape.MazeRain":
        return True
    return False


def main() -> None:
    BACKUP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BSP_PATH, BACKUP / "maze_c2_before_textblank.bsp")
    shutil.copy2(VMF_PATH, BACKUP / "maze_c2_before_textblank.vmf")

    raw = BSP_PATH.read_bytes()
    start = raw.find(b'{\n"world_maxs"')
    if start < 0:
        start = raw.find(b'{\n"classname" "worldspawn"')
    if start < 0:
        start = raw.find(b'{\n', 1000)
    if start < 0:
        raise RuntimeError("找不到实体起点")
    end = raw.find(b"\x00", start)
    if end < 0:
        raise RuntimeError("找不到 ENTITIES 终止 NUL")

    blocks = list(re.finditer(rb"\{[^{}]*\}", raw[start:end], re.S))
    removed = []
    hits = []
    for m in blocks:
        b = m.group(0)
        if is_bad_block(b):
            hits.append((start + m.start(), start + m.end(), b))
            removed.append(b)
    if not 2 <= len(hits) <= 4:
        raise RuntimeError(f"预期删 2–4 个雨实体块，实际 {len(hits)}：{[h[2][:80] for h in hits]}")

    patched = raw
    for s, e, b in hits:
        patched = patched[:s] + b" " * len(b) + patched[e:]
    if len(patched) != len(raw):
        raise RuntimeError("文件长度变化")
    BSP_PATH.write_bytes(patched)
    shutil.copy2(BSP_PATH, GAME / "maps" / "maze_c2.bsp")

    vmf = VMF.parse(VMF_PATH)
    vmf_removed = [e for e in vmf.entities if is_bad_ent(e)]
    vmf.entities = [e for e in vmf.entities if not is_bad_ent(e)]
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")

    check = BSP(str(BSP_PATH))
    info = {
        "bytes": BSP_PATH.stat().st_size,
        "entities": len(check.ents.entities),
        "props": len(check.props),
        "pvs": len(check.lumps[BSP_LUMPS.VISIBILITY].data),
        "removed_bsp": len(removed),
        "removed_vmf": len(vmf_removed),
        "blocks": [(s, e, b[:40].decode("ascii", "replace")) for s, e, b in hits],
    }
    report = ROOT / "reports" / "compile_test" / "r90_maze_c2_textblank.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
