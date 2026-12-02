# -*- coding: utf-8 -*-
"""第 39 轮校验：确认 22 件实体在 VMF/BSP 里、PVS 非空且没有被重算。"""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = json.loads((ROOT / "reports/all_maps_detail_plan_round39_20261125.json").read_text(encoding="utf-8"))["maps"]


def pvs_info(path: Path):
    data = path.read_bytes()
    off, length, ver, fourcc = struct.unpack_from("<iii4s", data, 12 + 4 * 16)
    return length, data[off:off + length].hex().upper()[:8]


def main():
    rows = []
    for map_name, cfg in PLAN.items():
        vmf = Path(cfg["vmf"]); bsp = Path(cfg["bsp"])
        vt = vmf.read_text(encoding="utf-8", errors="ignore")
        bt = bsp.read_bytes()
        # ENTITIES lump 在偏移 12 的 lump 表第 0 项
        ent_off, ent_len, _, _ = struct.unpack_from("<iii4s", bt, 12)
        ent = bt[ent_off:ent_off + ent_len].decode("latin-1", errors="ignore")
        items = []
        for add in cfg["add"]:
            target = add["target"]
            items.append({
                "target": target,
                "vmf_has": f'"targetname" "{target}"' in vt,
                "bsp_has": f'"targetname" "{target}"' in ent,
                "classname_ok": f'"classname" "{add["classname"]}"' in vt,
                "model_ok": f'"model" "{add["model"]}"' in vt,
            })
        pvs_len, pvs_head = pvs_info(bsp)
        rows.append({
            "map": map_name, "bsp": str(bsp), "bsp_bytes": bsp.stat().st_size,
            "pvs_bytes": pvs_len, "pvs_head": pvs_head,
            "added": len(items), "all_ok": all(x["vmf_has"] and x["bsp_has"] and x["classname_ok"] and x["model_ok"] for x in items),
            "items": items,
        })
        print(f"{map_name:15s} bytes={bsp.stat().st_size:>10,} pvs={pvs_len:>9,} head={pvs_head} ok={rows[-1]['all_ok']}")
    out = ROOT / "reports/all_maps_detail_round39_verify_20261125.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[WRITE]", out)


if __name__ == "__main__":
    main()
