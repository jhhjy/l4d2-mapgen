# -*- coding: utf-8 -*-
"""生成第十批完整安装 JSON：i1/i2 补算哈希，wheat 用已有安装结果。"""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PKG = Path(r"C:\Users\<user>\Documents\agent-workspace")
BACKUP = ROOT / "maps" / "_all_details_round10_backup_20261123"

ITEMS = [
    {
        "map": "island_c1",
        "vmf": ROOT / "maps" / "campaign" / "island_c1.vmf",
        "bsp": ROOT / "maps" / "campaign" / "island_c1.bsp",
        "added": ["i1_detail_grill"],
    },
    {
        "map": "island_c2",
        "vmf": ROOT / "maps" / "campaign" / "island_c2.vmf",
        "bsp": ROOT / "maps" / "campaign" / "island_c2.bsp",
        "added": ["i2_detail_trashcan"],
    },
    {
        "map": "wheat_c1",
        # wheat 的 VMF 源在 agent-workspace 根目录，不在 default-workspace
        "vmf": PKG / "maps" / "campaign" / "wheat_c1.vmf",
        "bsp": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
        "added": ["wheat_detail_grill"],
    },
]


def sha1_bytes(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def lumps(d: bytes):
    return [struct.unpack_from("<iii4s", d, 12 + i * 16) for i in range(64)]


rows = []
for item in ITEMS:
    before = (BACKUP / f"{item['map']}.bsp.before-round8.bsp").read_bytes()
    after = Path(item["bsp"]).read_bytes()
    lb, la = lumps(before), lumps(after)
    off_b, len_b, _, _ = lb[0]
    off_a, len_a, _, _ = la[0]
    off_pb, len_pb, _, _ = lb[4]
    off_pa, len_pa, _, _ = la[4]
    pvs_b = sha1_bytes(before[off_pb:off_pb + len_pb])
    pvs_a = sha1_bytes(after[off_pa:off_pa + len_pa])

    # 统计除 ENTITIES 外“非空且完全一致”的 lump 数量
    kept = 0
    for idx in range(1, 64):
        ob, lb_, _, _ = lb[idx]
        oa, la_, _, _ = la[idx]
        if lb_ == 0 and la_ == 0:
            continue
        if lb_ == la_ and sha1_bytes(before[ob:ob + lb_]) == sha1_bytes(after[oa:oa + la_]):
            kept += 1

    rows.append({
        "map": item["map"],
        "vmf": str(item["vmf"]),
        "bsp": str(item["bsp"]),
        "added": item["added"],
        "bsp_before": len(before),
        "bsp_after": len(after),
        "ent_before": len_b,
        "ent_after": len_a,
        "bsp_sha1_before": sha1_bytes(before),
        "bsp_sha1_after": sha1_bytes(after),
        "pvs_sha1_before": pvs_b,
        "pvs_sha1_after": pvs_a,
        "pvs_same": pvs_b == pvs_a,
        "meta": {
            "entity_lump_len": len_a,
            "entity_lump_offset": off_a,
            "lump_hashes_preserved": kept,
        },
    })

out = ROOT / "reports" / "all_maps_detail_round10_install_20261123.json"
out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for r in rows:
    print(r["map"], r["bsp_before"], "->", r["bsp_after"], "ent", r["ent_before"], "->", r["ent_after"],
          "pvs_same", r["pvs_same"], "kept", r["meta"]["lump_hashes_preserved"])
print(out)
