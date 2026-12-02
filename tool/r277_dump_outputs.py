# -*- coding: utf-8 -*-
"""R277：打印 maze_c3 正式 BSP 中换关相关实体的输出连线（只读）。

srctools 的 Entity.outputs 里是 Output 对象；把 target/input/param 打出来，
用来判定是谁在地图加载时触发 changelevel credits。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_c3.bsp"
OUT = ROOT / "reports" / "r277_bsp_outputs.json"


def main() -> int:
    bsp = BSP(BSP_PATH)
    rows = []
    for e in bsp.ents.entities:
        cn = e.get("classname", "")
        outs = []
        try:
            for o in e.outputs:
                outs.append({
                    "output": o.output,
                    "target": o.target,
                    "input": o.input,
                    "param": o.params,
                    "delay": o.delay,
                    "times": o.times,
                })
        except Exception:
            outs = []
        if not outs:
            continue
        if cn in {"trigger_changelevel", "logic_auto", "logic_relay"} or any(
            "changelevel" in (o["input"] or "").lower() or "changelevel" in (o["param"] or "").lower()
            or o["target"] in {"maze_exit_cmd", "maze_probe", "maze_exit_auto", "maze_start_auto"}
            for o in outs
        ):
            rows.append({
                "classname": cn,
                "targetname": e.get("targetname"),
                "hammerid": e.get("hammerid"),
                "outputs": outs,
            })
    result = {"bsp": str(BSP_PATH), "rows": rows}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
