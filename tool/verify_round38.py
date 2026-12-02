# -*- coding: utf-8 -*-
"""校验第 38 轮 11 图新增细节：VMF/BSP 双份存在、坐标模型一致、PVS 不变。"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = ROOT / "reports" / "all_maps_detail_round38_points_20261124.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round38_install_20261124.json"
OUT = ROOT / "reports" / "all_maps_detail_round38_verify_20261124.json"

ENT_RE = re.compile(r"entity\s*\{[^{}]*\}", re.S)
BSP_RE = re.compile(r"\{[^{}]*\}", re.S)


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def lumps(path: Path):
    d = path.read_bytes()
    return d, [struct.unpack_from("<iii4s", d, 12 + i * 16) for i in range(64)]


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    install = {x["map"]: x for x in json.loads(INSTALL.read_text(encoding="utf-8"))}
    report = {"maps": {}, "bad": [], "total_added": 0}

    for map_name, cfg in plan.items():
        vmf_path, bsp_path = Path(cfg["vmf"]), Path(cfg["bsp"])
        vmf = vmf_path.read_text(encoding="utf-8", errors="ignore")
        data, ls = lumps(bsp_path)
        ent_off, ent_len, _, _ = ls[0]
        ent = data[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
        detail_targets = len(set(re.findall(r'"targetname"\s+"([^"]*_detail_[^"]*)"', vmf)))
        added = 0
        for item in cfg["add"]:
            t = item["target"]
            vm = None
            for b in ENT_RE.findall(vmf):
                if f'"targetname" "{t}"' in b:
                    vm = b
                    break
            bm = None
            for b in BSP_RE.findall(ent):
                if f'"targetname" "{t}"' in b:
                    bm = b
                    break
            for label, block in (("VMF", vm), ("BSP", bm)):
                if not block:
                    report["bad"].append(f"{map_name}/{t}: {label} 缺实体")
                    continue
                checks = {
                    "model": f'"model" "{item["model"]}"' in block,
                    "origin": f'"origin" "{item["x"]:g} {item["y"]:g} {item["z"]:g}"' in block,
                    "solid": '"solid" "0"' in block,
                    "yaw": f'"angles" "0 {item["yaw"]:g} 0"' in block,
                }
                if not all(checks.values()):
                    report["bad"].append(f"{map_name}/{t}: {label} 字段不符 {checks}")
            added += 1

        if re.search(r"(?m)^entity\s*$", ent):
            report["bad"].append(f"{map_name}: BSP ENTITIES 混入 entity 关键字")
        meta = install.get(map_name, {})
        pvs_before = meta.get("pvs_sha1_before")
        pvs_after = sha1(data[ls[4][0]:ls[4][0] + ls[4][1]])
        if pvs_before and pvs_before != pvs_after:
            report["bad"].append(f"{map_name}: PVS 改变 {pvs_before}->{pvs_after}")

        report["maps"][map_name] = {
            "vmf": str(vmf_path), "bsp": str(bsp_path),
            "added": added, "detail_targets": detail_targets,
            "bsp_size": len(data), "ent_size": ent_len,
            "pvs": pvs_after, "pvs_same": pvs_before == pvs_after,
        }
        report["total_added"] += added
        print(f"{map_name:15s} added={added} detail_targets={detail_targets} BSP={len(data):,} ENT={ent_len:,} PVS_same={pvs_before == pvs_after}")

    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nBAD:", report["bad"] if report["bad"] else "NONE")
    print("TOTAL added:", report["total_added"])
    return 1 if report["bad"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
