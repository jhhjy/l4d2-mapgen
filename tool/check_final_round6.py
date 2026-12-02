# -*- coding: utf-8 -*-
"""第六批交付前的只读一致性检查：报告口径 / 11 图副本 / 海岛 VPK。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
REPORT = ROOT / "reports" / "11图细节优化_20261122.md"
FINAL = ROOT / "reports" / "all_maps_details_final_20261122.json"
VERIFY = ROOT / "reports" / "all_maps_detail_round6_verify_20261122.json"

MAPS = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3", "maze_alone",
    "island_c1", "island_c2", "island_c3", "wheat_c1",
]


def sha1(p: Path) -> str:
    """分块算 SHA1，避免大 BSP 一次性读入内存。"""
    h = hashlib.sha1()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    final = json.loads(FINAL.read_text(encoding="utf-8"))
    verify = json.loads(VERIFY.read_text(encoding="utf-8"))
    text = REPORT.read_text(encoding="utf-8")

    errors = []
    if final["rounds"] != 6:
        errors.append("final rounds != 6")
    if final["total_added_props"] != 34:
        errors.append("final total_added_props != 34")
    if final["total_bsp_size_final"] != 220272412:
        errors.append("final total_bsp_size_final mismatch")
    if final["total_bsp_delta"] != 1832916:
        errors.append("final total_bsp_delta mismatch")
    if abs(final["total_bsp_delta_percent"] - 0.8391) > 1e-9:
        errors.append("final delta percent mismatch")
    if final["total_pvs_bytes"] != 32439014:
        errors.append("final PVS mismatch")
    if final["total_bsp_size_final"] != verify["total_bsp_size"]:
        errors.append("final vs verify BSP mismatch")
    if sum(m["bsp_bytes"] for m in final["map_totals"]) != 220272412:
        errors.append("map_totals sum mismatch")

    # 报告只检查终态关键数字，历史第五批仍保留 220,006,392 是正常的。
    for token, label in [
        ("220,272,412", "report BSP total"),
        ("1,832,916", "report delta"),
        ("0.8391%", "report percent"),
        ("34 个", "report prop count"),
        ("7/7 PASS", "report smoke"),
        ("51,259,904", "report VPK size"),
        ("1C27730D3883FF46B818E65BE1DBA24CEB6E0E1773D40F2EF7CCA968135E4C9F", "report VPK hash"),
    ]:
        if token not in text:
            errors.append(f"missing {label}: {token}")

    game_rows = []
    for name in MAPS:
        # maze 的正式 BSP 在 maps 根目录，其余在 maps/campaign。
        ws = (ROOT / "maps" / "maze_alone.bsp") if name == "maze_alone" else (ROOT / "maps" / "campaign" / f"{name}.bsp")
        gm = GAME / "maps" / f"{name}.bsp"
        a, b = sha1(ws), sha1(gm)
        game_rows.append((name, ws.stat().st_size, gm.stat().st_size, a == b))
        if a != b:
            errors.append(f"game copy mismatch: {name}")

    vpk = ROOT / "maps" / "island_campaign.vpk"
    addon = GAME / "addons" / "island_campaign.vpk"
    if vpk.stat().st_size != final["round6"]["vpk"]["size"]:
        errors.append("VPK size mismatch")
    if addon.stat().st_size != vpk.stat().st_size or sha1(addon) != sha1(vpk):
        errors.append("addons VPK mismatch")

    print(f"final rounds={final['rounds']} props={final['total_added_props']} "
          f"BSP={final['total_bsp_size_final']:,} PVS={final['total_pvs_bytes']:,}")
    print(f"report tokens OK={len(errors) == 0} errors={errors}")
    for name, ws_size, gm_size, same in game_rows:
        print(f"{name:16s} ws={ws_size:>10,} game={gm_size:>10,} sha1_same={same}")
    print(f"VPK {vpk.stat().st_size:,} / {sha1(vpk)} addon_same={sha1(addon) == sha1(vpk)}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
