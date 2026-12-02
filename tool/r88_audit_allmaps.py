# -*- coding: utf-8 -*-
"""R88 全图基线审计：只读；统计 15 图 BSP 体积、实体、静态道具、屏雨、降水、VScript。"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = [
    ("island_c1", "maps/campaign/island_c1.bsp"),
    ("island_c2", "maps/campaign/island_c2.bsp"),
    ("island_c3", "maps/campaign/island_c3.bsp"),
    ("wheat_c1", "maps/campaign/wheat_c1.bsp"),
    ("wheat_c2", "maps/campaign/wheat_c2.bsp"),
    ("wheat_c3", "maps/campaign/wheat_c3.bsp"),
    ("maze_alone", "maps/maze_alone.bsp"),
    ("maze_c2", "maps/campaign/maze_c2.bsp"),
    ("maze_c3", "maps/maze_c3.bsp"),
    ("metro_c1", "maps/campaign/metro_c1.bsp"),
    ("metro_c2", "maps/campaign/metro_c2.bsp"),
    ("metro_c3", "maps/campaign/metro_c3.bsp"),
    ("skyscraper_c1", "maps/campaign/skyscraper_c1.bsp"),
    ("skyscraper_c2", "maps/campaign/skyscraper_c2.bsp"),
    ("skyscraper_c3", "maps/campaign/skyscraper_c3.bsp"),
]

OUT_JSON = ROOT / "reports" / "r88_allmaps" / "baseline.json"
OUT_MD = ROOT / "reports" / "r88_allmaps" / "baseline.md"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    rows = []
    for name, rel in MAPS:
        path = ROOT / rel
        if not path.exists():
            rows.append({"map": name, "path": rel, "exists": False})
            continue
        bsp = BSP(str(path))
        ents = list(bsp.ents.entities)
        static_props = list(bsp.static_props())
        counts = {}
        for e in ents:
            c = e["classname"]
            counts[c] = counts.get(c, 0) + 1
        spawn = next((e for e in ents if e["classname"] == "worldspawn"), {})
        precip = [
            {k: e.get(k, "") for k in
             ("targetname", "preciptype", "rendercolor", "renderamt",
              "minSpeed", "maxSpeed", "origin")}
            for e in ents if e["classname"] == "func_precipitation"
        ]
        rows.append({
            "map": name,
            "path": rel,
            "exists": True,
            "bytes": path.stat().st_size,
            "entities": len(ents),
            "static_props": len(static_props),
            "hdr_bytes": len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data),
            "pvs_bytes": len(bsp.lumps[BSP_LUMPS.VISIBILITY].data),
            "skyname": spawn.get("skyname", ""),
            "screen_overlays": counts.get("env_screenoverlay", 0),
            "precipitation": precip,
            "logic_scripts": counts.get("logic_script", 0),
            "particle_systems": counts.get("info_particle_system", 0),
            "prop_dynamic": counts.get("prop_dynamic", 0),
            "prop_physics": counts.get("prop_physics", 0),
        })

    OUT_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# R88 全图基线审计",
        "",
        "只读审计；未修改任何 BSP。",
        "",
        "| 地图 | BSP 字节 | 实体 | 静态道具 | HDR | PVS | 天空 | 屏雨 | 降水 | VScript | 粒子 |",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        if not r.get("exists"):
            lines.append(f"| {r['map']} | MISSING | - | - | - | - | - | - | - | - | - |")
            continue
        lines.append(
            f"| {r['map']} | {r['bytes']} | {r['entities']} | {r['static_props']} | "
            f"{r['hdr_bytes']} | {r['pvs_bytes']} | `{r['skyname']}` | {r['screen_overlays']} | "
            f"{len(r['precipitation'])} | {r['logic_scripts']} | {r['particle_systems']} |"
        )
    lines += [
        "",
        "## 降水明细",
        "",
    ]
    for r in rows:
        if r.get("precipitation"):
            lines.append(f"### {r['map']}")
            for p in r["precipitation"]:
                lines.append(
                    f"- `{p['targetname']}` type={p['preciptype']} color=`{p['rendercolor']}` "
                    f"alpha={p['renderamt']} speed={p['minSpeed']}..{p['maxSpeed']} origin=`{p['origin']}`"
                )
            lines.append("")
        else:
            lines.append(f"- `{r['map']}`：无 `func_precipitation`")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"JSON {OUT_JSON} ({len(rows)} maps)")


if __name__ == "__main__":
    main()
