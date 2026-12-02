# -*- coding: utf-8 -*-
"""R174：只读盘点 metro_c3 出生点与近旁道具。

输出 JSON 便于挑选本轮改动落点；不写 BSP/VMF。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "metro_c3.vmf"
OUT = ROOT / "reports" / "r174_metro_c3_inspect.json"


def vec(text: str) -> tuple[float, float, float]:
    """把 VMF origin 字符串转三元组。"""
    parts = text.replace(",", " ").split()
    return tuple(float(p) for p in parts[:3]) if len(parts) >= 3 else (0.0, 0.0, 0.0)


def main() -> None:
    """盘点出生点 900 单位内的道具。"""
    doc = vmf.VMF.parse(MAP)
    starts = []
    for ent in doc.iter_ents():
        if ent["classname"] in ("info_player_start", "info_player_start_red", "info_player_start_blue"):
            starts.append({"origin": vec(ent["origin"]), "angles": ent["angles"]})
    props = []
    for ent in doc.iter_ents():
        model = ent["model"]
        if not model:
            continue
        origin = vec(ent["origin"])
        nearest = min(
            (sum((a - b) ** 2 for a, b in zip(origin, s["origin"])) ** 0.5 for s in starts),
            default=99999.0,
        )
        if nearest <= 900:
            props.append({
                "classname": ent["classname"],
                "targetname": ent["targetname"],
                "model": model,
                "origin": origin,
                "angles": ent["angles"],
                "dist": round(nearest, 1),
                "solid": ent["solid"],
            })
    props.sort(key=lambda p: p["dist"])
    result = {"starts": starts, "props": props}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
