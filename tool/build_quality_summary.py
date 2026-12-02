# -*- coding: utf-8 -*-
"""汇总 11 图质量结果：10 图 final 部署，wheat 因 vrad HDR 烘黑回滚。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
AUDIT = ROOT / "reports" / "map_quality_audit_20261124.json"
BATCH = ROOT / "reports" / "all_maps_quality_final_bake_20261124.json"
DEPLOY = ROOT / "reports" / "quality_deploy_20261124.json"
METRICS = ROOT / "reports" / "quality_visual_metrics_20261124.json"
OUT = ROOT / "reports" / "all_maps_quality_final_summary_20261124.json"

GAME_FILES = {
    "skyscraper_c1": "skyscraper_c1.bsp", "skyscraper_c2": "skyscraper_c2.bsp",
    "skyscraper_c3": "skyscraper_c3.bsp", "metro_c1": "metro_c1.bsp",
    "metro_c2": "metro_c2.bsp", "metro_c3": "metro_c3.bsp",
    "maze_alone": "maze_alone.bsp", "island_c1": "island_c1.bsp",
    "island_c2": "island_c2.bsp", "island_c3": "island_c3.bsp",
    "wheat_c1": "wheat_c1.bsp",
}


def sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    audit = {x["map"]: x for x in json.loads(AUDIT.read_text(encoding="utf-8"))}
    batch = {x["map"]: x for x in json.loads(BATCH.read_text(encoding="utf-8"))}
    metrics = json.loads(METRICS.read_text(encoding="utf-8"))
    rows = []
    for name, a in audit.items():
        g = GAME / GAME_FILES[name]
        final = name != "wheat_c1"
        row = {
            "map": name,
            "status": "final_deployed" if final else "reverted",
            "final_bake_ok": batch[name]["ok"],
            "entity_same": batch[name]["entity_same"],
            "pvs_same": batch[name]["pvs_same"],
            "hdr_before": a["hdr_before_final"],
            "hdr_after": a["hdr_after_final"],
            "ldr_before": a["ldr_before_final"],
            "ldr_after": a["ldr_after_final"],
            "bsp_bytes": g.stat().st_size,
            "game_sha1": sha1(g),
            "cubemap_samples_bytes": a["cubemap_lump_after_final"],
            "vmf_prop_static": a["vmf_entities"]["prop_static"],
            "vmf_env_cubemap": a["vmf_entities"]["env_cubemap"],
        }
        if name == "wheat_c1":
            row["reason"] = "vrad -hdr -final 输出后画面全黑；LDR-only final 也偏暗；已回滚到 final 前 BSP"
        rows.append(row)

    # 修正部署报告里 wheat 的旧记录，以实际游戏文件为准
    DEPLOY.write_text(json.dumps([
        {
            "map": r["map"], "dst": str(GAME / GAME_FILES[r["map"]]),
            "dst_sha1": r["game_sha1"], "bytes": r["bsp_bytes"],
            "status": r["status"],
        } for r in rows
    ], ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "generated_at": "2026-11-24T06:25:00+08:00",
        "total_maps": len(rows),
        "final_deployed": sum(1 for r in rows if r["status"] == "final_deployed"),
        "reverted": sum(1 for r in rows if r["status"] == "reverted"),
        "hdr_restored": ["island_c1", "island_c2"],
        "cubemap_unchanged": True,
        "cubemap_note": "env_cubemap 存在但引擎未重建，日志报 without rebuilding map；本次没有新增真实反射",
        "wheat_issue": "vrad -hdr -final 后画面黑；hdr-only、ldr-only、vbsp 重建后 full final 均复现；保留原版",
        "visual_metrics": metrics,
        "maps": rows,
    }
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    print(json.dumps({k: summary[k] for k in ("total_maps", "final_deployed", "reverted", "hdr_restored")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
