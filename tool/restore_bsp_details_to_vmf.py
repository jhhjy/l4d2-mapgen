# -*- coding: utf-8 -*-
"""从旧 BSP 的 ENTITIES 文本中抢救 round38/39 detail 实体，追加回 VMF。

背景：round38/39 的部分细节当时只写进 BSP 的 ENTITIES lump，没有回写 VMF；
第40轮从 VMF 重编译时这些实体丢失。旧 BSP 的 ENTITIES 是纯文本，
这里按 targetname 含 detail 提取实体块，再去重追加到 VMF 顶层。
"""
from pathlib import Path
import struct, re

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BK = WS / "maps/_all_details_round40_backup_20261125"
MAPS = {
    "skyscraper_c1": WS / "maps/campaign/skyscraper_c1.vmf",
    "skyscraper_c2": WS / "maps/campaign/skyscraper_c2.vmf",
    "skyscraper_c3": WS / "maps/campaign/skyscraper_c3.vmf",
    "metro_c1": WS / "maps/campaign/metro_c1.vmf",
    "metro_c2": WS / "maps/campaign/metro_c2.vmf",
    "metro_c3": WS / "maps/campaign/metro_c3.vmf",
    "island_c1": WS / "maps/campaign/island_c1.vmf",
    "island_c2": WS / "maps/campaign/island_c2.vmf",
    "wheat_c1": Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"),
}


def entity_blocks(text: str) -> list[str]:
    """从 BSP ENTITIES 文本中按平衡括号切出每个顶层实体块。"""
    blocks = []
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start >= 0:
                blocks.append(text[start:i + 1])
                start = -1
    return blocks


for name, vmf in MAPS.items():
    bsp = BK / f"{name}.bsp"
    raw = bsp.read_bytes()
    o, l, v, cc = struct.unpack_from("<iiii", raw, 12)
    entities = raw[o:o + l].decode("utf-8", "ignore")
    vtext = vmf.read_text(encoding="utf-8", errors="ignore")
    existing = set(re.findall(r'"targetname"\s+"([^"]+)"', vtext))
    added = 0
    out = []
    for block in entity_blocks(entities):
        m = re.search(r'"targetname"\s+"([^"]+)"', block)
        if not m or "detail" not in m.group(1).lower():
            continue
        if m.group(1) in existing:
            continue
        out.append("entity\n" + block + "\n")
        existing.add(m.group(1))
        added += 1
    if out:
        if not vtext.endswith("\n"):
            vtext += "\n"
        vtext += "\n".join(out)
    vmf.write_text(vtext, encoding="utf-8")
    print(f"{name}: appended {added} detail entities")
