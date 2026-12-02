# -*- coding: utf-8 -*-
"""汇总 11 图细节写入结果：体积、PVS、实体块、SHA1、smoke 状态。"""
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = json.loads((ROOT / "reports" / "all_maps_detail_plan_20261122.json").read_text(encoding="utf-8"))
SMOKE = (ROOT / "reports" / "walk_run" / "smoke_all_details_20261122.log").read_text(encoding="utf-8")


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def bsp_info(path: Path) -> dict:
    d = path.read_bytes()
    lumps = [struct.unpack_from("<iii4s", d, 12 + i * 16) for i in range(64)]
    ent_off, ent_len = lumps[0][0], lumps[0][1]
    pvs_off, pvs_len = lumps[4][0], lumps[4][1]
    ent = d[ent_off:ent_off + ent_len].decode("latin-1")
    return {
        "size": len(d),
        "sha1": sha1(d),
        "ent_len": ent_len,
        "entity_blocks": len(re.findall(r"\{[^{}]*\}", ent, re.S)),
        "pvs_len": pvs_len,
        "pvs_sha1": sha1(d[pvs_off:pvs_off + pvs_len]),
    }

items = []
for name, cfg in PLAN.items():
    if name == "c1_existing_fixes":
        continue
    bsp = Path(cfg["bsp"])
    vmf = Path(cfg["vmf"])
    backup = ROOT / "maps" / "_all_details_backup_20261122" / (bsp.name + ".before-details.bsp")
    info = bsp_info(bsp)
    before = bsp_info(backup) if backup.exists() else {}
    smoke_line = next((ln for ln in SMOKE.splitlines() if ln.startswith(name + " |")), "")
    items.append({
        "map": name,
        "bsp": str(bsp),
        "vmf": str(vmf),
        "vmf_entity_blocks": len(re.findall(r"entity\s*\{", vmf.read_text(encoding="utf-8"))),
        "bsp_size_before": before.get("size"),
        "bsp_size_after": info["size"],
        "ent_before": before.get("ent_len"),
        "ent_after": info["ent_len"],
        "entity_blocks_before": before.get("entity_blocks"),
        "entity_blocks_after": info["entity_blocks"],
        "pvs_bytes": info["pvs_len"],
        "pvs_sha1_before": before.get("pvs_sha1"),
        "pvs_sha1_after": info["pvs_sha1"],
        "pvs_same": before.get("pvs_sha1") == info["pvs_sha1"],
        "sha1": info["sha1"],
        "added": [
            {"target": e["target"], "model": e["model"], "origin": [e["x"], e["y"], e["z"]]}
            for e in cfg["add"]
        ],
        "smoke": smoke_line,
    })

summary = {
    "generated_at": "2026-11-22",
    "maps": len(items),
    "total_added_props": sum(len(i["added"]) for i in items),
    "all_pvs_same": all(i["pvs_same"] for i in items),
    "all_smoke_pass": all("PASS" in i["smoke"] for i in items),
    "total_bsp_size_before": sum(i["bsp_size_before"] for i in items),
    "total_bsp_size_after": sum(i["bsp_size_after"] for i in items),
    "total_pvs_bytes": sum(i["pvs_bytes"] for i in items),
    "items": items,
}
out = ROOT / "reports" / "all_maps_details_audit_20261122.json"
out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: summary[k] for k in summary if k != "items"}, ensure_ascii=False, indent=2))
for i in items:
    print(f'{i["map"]:15s} {i["bsp_size_before"]:>10,} -> {i["bsp_size_after"]:>10,}  PVS {i["pvs_bytes"]:>9,}  add={len(i["added"]):2d}  same={i["pvs_same"]}  smoke={"PASS" if "PASS" in i["smoke"] else "?"}')
print(f"[WRITE] {out}")
