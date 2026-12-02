"""第58轮验收：检查三张麦田的贴图替换、实体数量和换关输出是否仍一致。

只读检查，输出给报告用：
- BSP 里旧的 ground_grass02 / grasswithered00 必须为 0；
- BSP 与 VMF 的 og_weed / og_weed_edge 数量必须一致；
- trigger_changelevel 的 OnStartTouch 输出必须为 0。
"""

from __future__ import annotations

from pathlib import Path

import srctools.bsp as bsp_mod

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
OLD = ("nature/ground_grass02", "nature/grasswithered00")
NEW = "wheat/ground_drygrass"


def main() -> int:
    print("map      bsp_old bsp_new vmf_old vmf_new bsp_weed bsp_edge vmf_weed vmf_edge chg_out")
    for name in ("wheat_c1", "wheat_c2", "wheat_c3"):
        bsp = bsp_mod.BSP(str(MAPS / f"{name}.bsp"))
        ents = bsp.ents.entities
        targets = [e["targetname"] for e in ents if "targetname" in e]
        bsp_weed = sum(1 for t in targets if t.startswith("og_weed"))
        bsp_edge = sum(1 for t in targets if t.startswith("og_weed_edge"))
        bsp_old = sum(1 for t in bsp.textures if t.lower() in OLD)
        bsp_new = sum(1 for t in bsp.textures if t.lower() == NEW)
        chg_out = 0
        for e in ents:
            if e["classname"] == "trigger_changelevel":
                for out in e.outputs:
                    if out.output == "OnStartTouch":
                        chg_out += 1

        vmf_text = (CAMPAIGN / f"{name}.vmf").read_text(encoding="utf-8")
        vmf_old = sum(vmf_text.lower().count(f'"material" "{m}"') for m in OLD)
        vmf_new = vmf_text.lower().count(f'"material" "{NEW}"')
        vmf_weed = vmf_text.count('"targetname" "og_weed_')
        vmf_edge = vmf_text.count('"targetname" "og_weed_edge_')
        print(
            f"{name:8s} {bsp_old:7d} {bsp_new:7d} {vmf_old:7d} {vmf_new:7d} "
            f"{bsp_weed:8d} {bsp_edge:8d} {vmf_weed:8d} {vmf_edge:8d} {chg_out:7d}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
