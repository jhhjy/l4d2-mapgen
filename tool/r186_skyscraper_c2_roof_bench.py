"""R186：给 skyscraper_c2 屋顶出生区分隔墙东面加一张落地候工长椅。

只追加 prop_dynamic 实体，不改 brush、PVS、NAV、光照。模型 bench001 在本图已
有两次 precache，复用最稳；背板贴分隔墙东面留 0.2，modelscale=0.6 缩短到约 46.8 长，椅脚落在 z=376 地面。
VMF 用 srctools 的实体对象追加，避免手工找根花括号时插进历史未闭合实体块。
"""
from __future__ import annotations

import shutil
import struct
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c2.bsp")

NEW_KEYS = {
    "id": "990176",
    "classname": "prop_dynamic",
    "targetname": "r186_skyscraper_c2_roof_bench",
    "model": "models/props_urban/bench001.mdl",
    "origin": "-3018.80 -200.00 376.00",
    "angles": "0 -90 0",
    "solid": "0",
    "modelscale": "0.6",
    "fadedist": "2000",
    "spawnflags": "0",
    "rendermode": "0",
}


def ent_text(raw: bytes) -> tuple[int, int, int, int, str, bytes]:
    """读 BSP 头里的 ENTITIES lump 位置、长度、版本和原始尾块。"""
    off, ln, ver, four = struct.unpack_from("<iiii", raw, 12)
    return off, ln, ver, four, bytes(raw[off:off + ln]).decode("utf8", "ignore"), raw[off + ln:]


def entity_block() -> str:
    """生成和 Hammer 风格一致的可读实体块。"""
    lines = ["{"]
    lines.extend(f'"{k}" "{v}"' for k, v in NEW_KEYS.items() if k != "id")
    lines.append("}")
    return "\n".join(lines)


def main() -> int:
    """先改 VMF 并自检，再追加 BSP 实体块，最后同步游戏副本。"""
    v = vmf.VMF.parse(VMF)
    if len(v.entities) != 1850:
        raise SystemExit(f"VMF_BASE_ENTITY_COUNT_UNEXPECTED={len(v.entities)}")
    if any(e["targetname"] == "r186_skyscraper_c2_roof_bench" for e in v.entities):
        raise SystemExit("ALREADY_INJECTED_VMF")
    # 用对象追加，不碰文本结构；id 由 Hammer 可识别，保留唯一号。
    v.create_ent(
        "prop_dynamic",
        id="990176",
        targetname="r186_skyscraper_c2_roof_bench",
        model="models/props_urban/bench001.mdl",
        origin="-3018.80 -200.00 376.00",
        angles="0 -90 0",
        solid="0",
        modelscale="0.6",
        fadedist="2000",
        spawnflags="0",
        rendermode="0",
    )
    if len(v.entities) != 1851:
        raise SystemExit(f"VMF_ENTITY_COUNT_UNEXPECTED={len(v.entities)}")
    VMF.write_text(v.export(), encoding="utf8")

    # 重新解析，确认新增实体与 brush 数量都没被破坏。
    v2 = vmf.VMF.parse(VMF)
    if len(v2.entities) != 1851 or len(v2.brushes) != 1786:
        raise SystemExit(f"VMF_REPARSE_BAD={len(v2.entities)}/{len(v2.brushes)}")
    if not any(e["targetname"] == "r186_skyscraper_c2_roof_bench" for e in v2.entities):
        raise SystemExit("VMF_TARGET_MISSING")

    raw = BSP.read_bytes()
    off, ln, ver, four, text, tail = ent_text(raw)
    if "r186_skyscraper_c2_roof_bench" in text:
        raise SystemExit("ALREADY_INJECTED_BSP")
    old_count = text.count('"classname"')
    # BSP 实体块追加到文件尾；旧块留在原位但目录项改指向新块，其它 lump 不动。
    new_text = (text.rstrip() + "\n" + entity_block() + "\n\x00").encode("utf8")
    new_off = len(raw)
    new_raw = bytearray(raw)
    new_raw.extend(new_text)
    struct.pack_into("<iiii", new_raw, 12, new_off, len(new_text), ver, four)
    BSP.write_bytes(new_raw)

    raw2 = BSP.read_bytes()
    _, _, _, _, text2, _ = ent_text(raw2)
    new_count = text2.count('"classname"')
    if new_count != old_count + 1:
        raise SystemExit(f"BSP_ENTITY_COUNT_UNEXPECTED={new_count} OLD={old_count}")

    # 游戏副本必须同哈希；备份已由外部完成。
    shutil.copy2(BSP, GAME)
    print(f"BSP_BYTES={len(raw2)} ENT_OFF={new_off} ENT_LEN={len(new_text)} ENT_ENTITIES={new_count} OLD={old_count}")
    print(f"VMF_BYTES={VMF.stat().st_size} ENTITIES={len(v2.entities)} BRUSHES={len(v2.brushes)}")
    print("GAME_BYTES=", GAME.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


