# -*- coding: utf-8 -*-
"""重建第三十四批安装记录：用安装前备份在临时目录复跑安装脚本。

原 install_round34.py 带 --maps 参数时会覆盖输出文件，导致 c1/i1/wheat
三条记录丢失。这里不改动任何正式 BSP/VMF，只把安装前备份复制到临时目录，
按同一份计划复跑安装脚本，得到四条完整记录，并与当前正式文件逐字节比对。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = ROOT / "reports" / "all_maps_detail_plan_round34_20261123.json"
BACKUP = ROOT / "maps" / "_all_details_round34_backup_20261123"
OUT = ROOT / "reports" / "all_maps_detail_round34_install_20261123.json"
TMP = ROOT / "maps" / "_round34_record_rebuild_tmp"
PY = r"C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe"


def sha1_bytes(data: bytes) -> str:
    """返回大写 SHA1，和安装脚本口径一致。"""
    import hashlib
    return hashlib.sha1(data).hexdigest().upper()


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    if TMP.exists():
        shutil.rmtree(TMP)
    (TMP / "maps").mkdir(parents=True)
    (TMP / "backup").mkdir(parents=True)

    temp_plan = {"batch": plan.get("batch"), "date": plan.get("date"), "maps": {}}
    for map_name, cfg in plan["maps"].items():
        # 临时副本统一放在 TMP/maps，避免动到正式工作区文件。
        tv = TMP / "maps" / f"{map_name}.vmf"
        tb = TMP / "maps" / f"{map_name}.bsp"
        shutil.copy2(BACKUP / f"{map_name}.vmf.before-round34.vmf", tv)
        shutil.copy2(BACKUP / f"{map_name}.bsp.before-round34.bsp", tb)
        item = dict(cfg)
        item["vmf"] = str(tv)
        item["bsp"] = str(tb)
        temp_plan["maps"][map_name] = item

    temp_plan_path = TMP / "plan.json"
    temp_plan_path.write_text(json.dumps(temp_plan, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        PY, str(ROOT / "tool" / "install_round34.py"),
        "--plan", str(temp_plan_path),
        "--backup", str(TMP / "backup"),
        "--out", str(TMP / "install.json"),
    ]
    subprocess.run(cmd, check=True, cwd=str(ROOT))

    rows = json.loads((TMP / "install.json").read_text(encoding="utf-8"))
    by_map = {r["map"]: r for r in rows}

    checks = []
    for map_name, cfg in plan["maps"].items():
        r = by_map[map_name]
        real_v = Path(cfg["vmf"]).read_bytes()
        real_b = Path(cfg["bsp"]).read_bytes()
        temp_v = (TMP / "maps" / f"{map_name}.vmf").read_bytes()
        temp_b = (TMP / "maps" / f"{map_name}.bsp").read_bytes()
        checks.append({
            "map": map_name,
            "vmf_same_as_real": temp_v == real_v,
            "bsp_same_as_real": temp_b == real_b,
            "real_bsp_sha1": sha1_bytes(real_b),
            "record_bsp_sha1_after": r["bsp_sha1_after"],
        })
        # 记录里的路径改回正式路径，字节与哈希保持复跑结果。
        r["vmf"] = cfg["vmf"]
        r["bsp"] = cfg["bsp"]

    merged = [by_map[name] for name in plan["maps"].keys()]
    OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"records": len(merged), "checks": checks}, ensure_ascii=False, indent=2))
    print(f"[WRITE] {OUT}")
    all_same = all(c["vmf_same_as_real"] and c["bsp_same_as_real"] for c in checks)
    print("ALL_SAME", all_same)
    return 0 if all_same else 2


if __name__ == "__main__":
    raise SystemExit(main())
