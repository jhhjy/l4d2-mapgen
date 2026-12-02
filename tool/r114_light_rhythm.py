# -*- coding: utf-8 -*-
"""R114：metro_c3 出生点“冷顶光 + 东侧暖低位补光”单点。

只改两盏已命名的 light_dynamic：
- r89_metro_fill_b (-450 -2150 -680)
- r89_metro_fill_d (-250 -1900 -680)
颜色从 210 225 245 255 改为 228 214 196 255；亮度/距离/位置不动。
VMF 与带 .dct 的游戏 BSP ENTITIES 同步改，不重编 lightmap。
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "metro_c3.vmf"
SOURCE_BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c3.bsp")
OUT_VMF = ROOT / "maps" / "_r114_metro_c3.vmf"
OUT_BSP = ROOT / "maps" / "_r114_metro_c3.bsp"
AUDIT = ROOT / "reports" / "r114_light_rhythm_audit.json"
DCT_NAME = "stringtable_dictionary.dct"
TARGETS = {
    "r89_metro_fill_b": ("210 225 245 255", "228 214 196 255"),
    "r89_metro_fill_d": ("210 225 245 255", "228 214 196 255"),
}


def sha(data: bytes) -> str:
    """返回大写 SHA256，便于报告引用。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_blocks(text: str) -> list[tuple[int, int, str]]:
    """切出 VMF 顶层 entity 块，返回 (start, end, block)。"""
    out = []
    for match in re.finditer(r"(?m)^\s*entity\s*\r?\n\s*\{", text):
        brace = text.find("{", match.start())
        depth = 0
        index = brace
        while index < len(text):
            if text[index] == "{":
                depth += 1
            elif text[index] == "}":
                depth -= 1
                if depth == 0:
                    index += 1
                    break
            index += 1
        out.append((match.start(), index, text[match.start():index]))
    return out


def edit_vmf(text: str) -> tuple[str, dict]:
    """只替换目标 targetname 实体块内的 _light 字段，其余实体逐字保留。"""
    changes = {}
    pieces = []
    cursor = 0
    for start, end, block in entity_blocks(text):
        pieces.append(text[cursor:start])
        target = re.search(r'"targetname"\s+"([^"]+)"', block)
        if not target or target.group(1) not in TARGETS:
            pieces.append(block)
            cursor = end
            continue
        name = target.group(1)
        old, new = TARGETS[name]
        pattern = re.compile(r'("_light"\s+")([^"]*)(")', re.MULTILINE)
        actual = pattern.search(block)
        if not actual:
            raise RuntimeError(f"{name}: VMF 找不到 _light 字段")
        if actual.group(2) != old:
            raise RuntimeError(f"{name}: VMF 旧颜色不是 {old!r}，实际 {actual.group(2)!r}")
        updated, count = pattern.subn(lambda m: m.group(1) + new + m.group(3), block, count=1)
        if count != 1:
            raise RuntimeError(f"{name}: VMF _light 字段替换数量 {count}")
        pieces.append(updated)
        cursor = end
        changes[name] = {"old": old, "new": new}
    pieces.append(text[cursor:])
    if set(changes) != set(TARGETS):
        raise RuntimeError(f"VMF 目标实体缺失: {set(TARGETS) - set(changes)}")
    return "".join(pieces), changes


def lumps_snapshot(bsp: BSP) -> dict[str, tuple[int, str]]:
    """记录每个 BSP lump 的字节数和哈希。"""
    result = {}
    for name in dir(BSP_LUMPS):
        if not name.isupper():
            continue
        lump = getattr(BSP_LUMPS, name)
        try:
            data = bytes(bsp.lumps[lump].data)
        except Exception:
            continue
        result[name] = (len(data), sha(data))
    return result


def read_dct(bsp: BSP) -> bytes:
    """从 BSP 的 PAKFILE 读取 stringtable_dictionary.dct。"""
    pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        return z.read(DCT_NAME)


def edit_bsp() -> dict:
    """加载带 .dct 的游戏 BSP，只改 ENTITIES 并保存到临时 BSP。"""
    bsp = BSP(str(GAME_BSP))
    before_lumps = lumps_snapshot(bsp)
    before_dct = read_dct(bsp)
    before_entities = len(bsp.ents.entities)
    changes = {}
    for ent in bsp.ents.entities:
        name = ent.get("targetname", "")
        if name in TARGETS:
            old, new = TARGETS[name]
            actual = ent.get("_light", "")
            if actual != old:
                raise RuntimeError(f"{name}: BSP 旧颜色不是 {old!r}，实际 {actual!r}")
            ent["_light"] = new
            changes[name] = {"old": old, "new": new}
    if set(changes) != set(TARGETS):
        raise RuntimeError(f"BSP 目标实体缺失: {set(TARGETS) - set(changes)}")
    bsp.save(str(OUT_BSP))

    after = BSP(str(OUT_BSP))
    after_lumps = lumps_snapshot(after)
    after_dct = read_dct(after)
    after_entities = len(after.ents.entities)
    diffs = [name for name in before_lumps if name != "ENTITIES" and before_lumps[name] != after_lumps.get(name)]
    if diffs:
        raise RuntimeError(f"非 ENTITIES lump 被改动: {diffs}")
    if sha(before_dct) != sha(after_dct):
        raise RuntimeError("PAKFILE 内 .dct 哈希被改动")
    return {
        "entities_before": before_entities,
        "entities_after": after_entities,
        "changed": changes,
        "non_entities_lump_diffs": diffs,
        "dct_bytes": len(after_dct),
        "dct_sha256": sha(after_dct),
    }


def main() -> int:
    """生成临时 VMF/BSP，并输出审计 JSON。"""
    vmf_bytes = VMF_PATH.read_bytes()
    vmf_text = vmf_bytes.decode("utf-8")
    vmf_new, vmf_changes = edit_vmf(vmf_text)
    vmf_out_bytes = vmf_new.encode("utf-8")
    OUT_VMF.write_bytes(vmf_out_bytes)

    bsp_result = edit_bsp()

    result = {
        "round": "R114",
        "map": "metro_c3",
        "change": "spawn lower fill lights b/d warmed from 210 225 245 to 228 214 196; brightness/distance/position unchanged",
        "targets": TARGETS,
        "vmf": {
            "path": str(VMF_PATH),
            "old_bytes": VMF_PATH.stat().st_size,
            "old_sha256": sha(VMF_PATH.read_bytes()),
            "out_bytes": OUT_VMF.stat().st_size,
            "out_sha256": sha(OUT_VMF.read_bytes()),
            "entities_before": len(entity_blocks(vmf_text)),
            "entities_after": len(entity_blocks(vmf_new)),
            "changes": vmf_changes,
        },
        "bsp": {
            "source_path": str(SOURCE_BSP),
            "game_path": str(GAME_BSP),
            "source_bytes": SOURCE_BSP.stat().st_size,
            "game_bytes_before": GAME_BSP.stat().st_size,
            "out_path": str(OUT_BSP),
            "out_bytes": OUT_BSP.stat().st_size,
            "out_sha256": sha(OUT_BSP.read_bytes()),
            **bsp_result,
        },
    }
    AUDIT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
