# -*- coding: utf-8 -*-
"""批量校验 11 图新增实体：名字、坐标、模型、solid、BSP 格式与 PVS 不变。"""
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
plan = json.loads((ROOT / "reports" / "all_maps_detail_plan_20261122.json").read_text(encoding="utf-8"))
bad = []


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def ent_of(path: Path) -> tuple[str, int, int]:
    d = path.read_bytes()
    off, ln, _, _ = struct.unpack_from("<iii4s", d, 12)
    return d[off:off + ln].decode("latin-1").rstrip("\x00"), len(d), off


def pvs_of(path: Path) -> str:
    d = path.read_bytes()
    lumps = [struct.unpack_from("<iii4s", d, 12 + i * 16) for i in range(64)]
    off, ln, _, _ = lumps[4]
    return sha1(d[off:off + ln])

for map_name, cfg in plan.items():
    if map_name == "c1_existing_fixes":
        continue
    vmf_path = Path(cfg["vmf"])
    vmf = vmf_path.read_text(encoding="utf-8")
    print(f"{map_name:15s} VMF blocks={len(re.findall(r'entity\s*\{', vmf))}")
    for item in cfg["add"]:
        target = item["target"]
        vm = re.search(r'entity\s*\{[^{}]*"targetname" "' + re.escape(target) + r'"[^{}]*\}', vmf, re.S)
        if not vm:
            bad.append(f"{map_name}: VMF 缺 {target}")
        elif f'"origin" "{item["x"]:g} {item["y"]:g} {item["z"]:g}"' not in vm.group(0):
            bad.append(f"{map_name}: VMF {target} 坐标不对")

    bsp = Path(cfg["bsp"])
    ent, size, _off = ent_of(bsp)
    print(f"{map_name:15s} size={size:,} ent={len(ent):,}")
    if re.search(r"^entity\s*$", ent, re.M):
        bad.append(f"{map_name}: ENTITIES 里混入 entity 关键字")
    for item in cfg["add"]:
        target = item["target"]
        m = re.search(r'\{[^{}]*"targetname" "' + re.escape(target) + r'"[^{}]*\}', ent, re.S)
        if not m:
            bad.append(f"{map_name}: 缺 {target}")
            continue
        block = m.group(0)
        checks = [
            f'"model" "{item["model"]}"' in block,
            f'"origin" "{item["x"]:g} {item["y"]:g} {item["z"]:g}"' in block,
            '"solid" "0"' in block,
        ]
        if not all(checks):
            bad.append(f"{map_name}/{target}: block={block}")
        print(f"  {target:22s} {item['model']} @ {item['x']},{item['y']},{item['z']}")

    backup = ROOT / "maps" / "_all_details_backup_20261122" / (bsp.name + ".before-details.bsp")
    if backup.exists():
        p_before, p_after = pvs_of(backup), pvs_of(bsp)
        if p_before != p_after:
            bad.append(f"{map_name}: PVS 变了 {p_before}->{p_after}")
        print(f"  PVS {p_before} -> {p_after}")

print("BAD", bad if bad else "NONE")
raise SystemExit(1 if bad else 0)
