# -*- coding: utf-8 -*-
"""R234 注入后审计：按偏移变化归一化比对每个 lump，确认只有 ENTITIES 内容变化。"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps/campaign/island_c1.bsp"
BACKUP = Path(r"D:\L4D2_Work\r234_island_c1_lifering_20261130-231813")
OUT = ROOT / "reports/r234_island_c1_lifering_inject.json"
LH, ENT = 12, 0


def sha(data: bytes) -> str:
    """字节 SHA256，统一大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """逐 lump 比对内容并写回审计。"""
    old_raw = (BACKUP / "island_c1.bsp").read_bytes()
    new_raw = BSP.read_bytes()
    oh = [struct.unpack_from("<iiii", old_raw, LH + i * 16) for i in range(64)]
    nh = [struct.unpack_from("<iiii", new_raw, LH + i * 16) for i in range(64)]
    content_changed, shifted, zero_len = [], [], []
    for i in range(64):
        if i == ENT:
            continue
        oo, ol = oh[i][0], oh[i][1]
        no, nl = nh[i][0], nh[i][1]
        if ol == 0 and nl == 0:
            zero_len.append(i)
            continue
        if ol != nl:
            content_changed.append(i)
            continue
        if old_raw[oo:oo + ol] != new_raw[no:no + nl]:
            content_changed.append(i)
        elif oo != no:
            shifted.append(i)
    audit = json.loads(OUT.read_text(encoding="utf-8"))
    audit["after"]["bsp_sha256"] = sha(new_raw)
    # 修正注入脚本的原始偏移比较：偏移变化不等于内容变化。
    audit["shifted_lumps"] = shifted
    audit["changed_lumps"] = content_changed
    audit["only_entities_changed"] = content_changed == []
    audit["verification"] = {
        "content_changed_lumps": content_changed,
        "shifted_lumps": shifted,
        "zero_length_lumps": zero_len,
        "only_entities_changed": content_changed == [],
        "ent_old_new": [oh[ENT][:2], nh[ENT][:2]],
        "ent_old_sha256": sha(old_raw[oh[ENT][0]:oh[ENT][0] + oh[ENT][1]]),
        "ent_new_sha256": sha(new_raw[nh[ENT][0]:nh[ENT][0] + nh[ENT][1]]),
        "old_bytes": len(old_raw),
        "new_bytes": len(new_raw),
        "delta": len(new_raw) - len(old_raw),
        "vmf_sha256": sha((ROOT / "maps/campaign/island_c1.vmf").read_bytes()),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
