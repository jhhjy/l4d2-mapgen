# -*- coding: utf-8 -*-
"""R112：把编译耗时、清理结果和资源状态补进最终审计 JSON。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
AUDIT = ROOT / "reports" / "r112_final_audit.json"
VPK_AUDIT = ROOT / "reports" / "r112_island_c3_vpk_audit.json"

def main() -> int:
    data = json.loads(AUDIT.read_text(encoding="utf-8"))
    vpk = json.loads(VPK_AUDIT.read_text(encoding="utf-8"))
    data["compile"] = {
        "vbsp_seconds": 3.1,
        "vvis_fast_seconds": 1.1,
        "vrad_both_seconds": 62.7,
        "total_seconds": 66.9,
        "log": str(ROOT / "maps" / "campaign" / "island_c3.log"),
        "reported_errors": 0,
        "static_props_kept": 184,
    }
    data["pack"]["changed_entries"] = vpk["pack"]["changed_entries"]
    data["cleanup"] = {
        "stage_removed": True,
        "temp_vpk_removed": True,
        "prt_removed": True,
        "backup_kept": str(ROOT / "maps" / "r112_island_c3_finalize_20261128-110825"),
        "recycle_c": {
            "files": 11154,
            "bytes": 4266398038,
            "status": "Clear-RecycleBin 25s timeout; stopped; not cleared",
        },
        "recycle_d": {
            "files": 168,
            "bytes": 123440,
            "status": "Clear-RecycleBin exit 0 but counts unchanged; not cleared",
        },
        "stop_after_two_failures": True,
    }
    data["resources"] = {
        "free_gb": 5.55,
        "total_gb": 15.64,
        "game_processes": "none",
        "compile_processes": "none",
    }
    AUDIT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("UPDATED", AUDIT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
