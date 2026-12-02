"""R186 修正：把屋顶长椅从默认视野外的西墙移到画面对着的南墙内侧。

只改这一个实体的 origin/angles；VMF 用对象改键，BSP 重新追加完整 ENT 块并改
目录项，旧未引用块留在文件里，几何/PVS/NAV 不动。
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
TARGET = "r186_skyscraper_c2_roof_bench"
NEW_ORIGIN = "-3050.00 -313.00 376.00"
NEW_ANGLES = "0 0 0"


def ent_text(raw: bytes) -> tuple[int, int, int, int, str]:
    """读 BSP 的 ENTITIES 块，返回目录项和文本。"""
    off, ln, ver, four = struct.unpack_from("<iiii", raw, 12)
    return off, ln, ver, four, bytes(raw[off:off + ln]).decode("utf8", "ignore")


def block() -> str:
    """生成修正后的实体块。"""
    return (
        "{\n"
        f'"id" "990176"\n'
        f'"classname" "prop_dynamic"\n'
        f'"targetname" "{TARGET}"\n'
        '"model" "models/props_urban/bench001.mdl"\n'
        f'"origin" "{NEW_ORIGIN}"\n'
        f'"angles" "{NEW_ANGLES}"\n'
        '"solid" "0"\n'
        '"modelscale" "1.0"\n'
        '"fadedist" "2000"\n'
        '"spawnflags" "0"\n'
        '"rendermode" "0"\n'
        "}"
    )


def main() -> int:
    """先改 VMF，再改 BSP，最后同步游戏。"""
    v = vmf.VMF.parse(VMF)
    found = [e for e in v.entities if e["targetname"] == TARGET]
    if len(found) != 1:
        raise SystemExit(f"VMF_TARGET_COUNT={len(found)}")
    found[0]["origin"] = NEW_ORIGIN
    found[0]["angles"] = NEW_ANGLES
    VMF.write_text(v.export(), encoding="utf8")

    v2 = vmf.VMF.parse(VMF)
    if len(v2.entities) != 1851 or len(v2.brushes) != 1786:
        raise SystemExit(f"VMF_BAD={len(v2.entities)}/{len(v2.brushes)}")
    t2 = [e for e in v2.entities if e["targetname"] == TARGET]
    if len(t2) != 1 or t2[0]["origin"] != NEW_ORIGIN:
        raise SystemExit("VMF_ORIGIN_BAD")

    raw = BSP.read_bytes()
    off, ln, ver, four, text = ent_text(raw)
    i = text.find(f'"targetname" "{TARGET}"')
    if i < 0:
        raise SystemExit("BSP_TARGET_MISSING")
    s, e = text.rfind("{", 0, i), text.find("}", i)
    if s < 0 or e < 0:
        raise SystemExit("BSP_BLOCK_BAD")
    new_text = (text[:s] + block() + text[e + 1:]).rstrip() + "\n\x00"
    data = new_text.encode("utf8")
    new_off = len(raw)
    raw2 = bytearray(raw)
    raw2.extend(data)
    struct.pack_into("<iiii", raw2, 12, new_off, len(data), ver, four)
    BSP.write_bytes(raw2)

    # 重新读，确认实体数没变、目标坐标唯一。
    _, _, _, _, text3 = ent_text(BSP.read_bytes())
    if text3.count('"classname"') != 1151:
        raise SystemExit(f"BSP_ENTS={text3.count(chr(34)+'classname'+chr(34))}")
    if text3.count(f'"targetname" "{TARGET}"') != 1:
        raise SystemExit("BSP_TARGET_DUP")
    if NEW_ORIGIN not in text3:
        raise SystemExit("BSP_ORIGIN_MISSING")

    shutil.copy2(BSP, GAME)
    print(f"BSP_BYTES={BSP.stat().st_size} ENT_OFF={new_off} ENT_LEN={len(data)}")
    print(f"VMF_BYTES={VMF.stat().st_size} ENTITIES={len(v2.entities)} BRUSHES={len(v2.brushes)}")
    print(f"ORIGIN={NEW_ORIGIN} ANGLES={NEW_ANGLES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
