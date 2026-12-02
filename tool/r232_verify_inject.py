# -*- coding: utf-8 -*-
"""R232 注入校验：逐 lump 比 payload（忽略整体平移），确认只 ENT 变化。"""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
NEW = ROOT / "maps/campaign/island_c2.bsp"
BACKUP = sorted(ROOT.glob("maps/r232_island_c2_tire_*/island_c2.bsp"))[-1]
OUT = ROOT / "reports/r232_inject_verify.json"


def main() -> None:
    """逐 lump 对比。"""
    old_raw, new_raw = BACKUP.read_bytes(), NEW.read_bytes()
    ho = [struct.unpack_from("<iiii", old_raw, 12 + i * 16) for i in range(64)]
    hn = [struct.unpack_from("<iiii", new_raw, 12 + i * 16) for i in range(64)]
    changed = []
    for i in range(64):
        a, b = ho[i], hn[i]
        pay_o = old_raw[a[0]:a[0] + a[1]]
        pay_n = new_raw[b[0]:b[0] + b[1]]
        if pay_o != pay_n:
            changed.append({"lump": i, "old_len": a[1], "new_len": b[1]})
    ent_off, ent_len = hn[0][0], hn[0][1]
    ent_text = new_raw[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
    block = next((b for b in re.findall(r"\{[^{}]*\}", ent_text) if "r232_island_c2_loose_tire" in b), "")
    fields = {m[0]: m[1] for m in re.findall(r'"([^"]+)"\s+"([^"]*)"', block)}
    result = {
        "changed_payload_lumps": changed,
        "only_entities_changed": [c["lump"] for c in changed] == [0],
        "entity_blocks_before": old_raw[ho[0][0]:ho[0][0] + ho[0][1]].count(b"\n{\n"),
        "entity_blocks_after": ent_text.count("\n{\n"),
        "entity": fields,
        "target_count": ent_text.count('"targetname" "r232_island_c2_loose_tire"'),
        "bsp_bytes": len(new_raw),
        "delta": len(new_raw) - len(old_raw),
        "pak_shift_ok": hn[40][0] == ho[40][0] + (len(new_raw) - len(old_raw)),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
