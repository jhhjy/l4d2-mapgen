# -*- coding: utf-8 -*-
"""R88：把麦田三图的闪电从 6 个固定点扩展到 18 个环状点。

只追加 info_particle_system / info_particle_target，不跑 vbsp/vrad；
保留 HDR/PVS/static prop/实体逻辑。VScript 里同步扩展随机点名列表。
"""
from __future__ import annotations

import json
import math
import re
import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
MAPS = ["wheat_c1", "wheat_c2", "wheat_c3"]
NUT = ROOT / "scripts" / "vscripts" / "r88_weather.nut"


def main() -> None:
    added_total = 0
    results = []
    for name in MAPS:
        vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
        bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
        bak = bsp_path.with_name(bsp_path.name + ".bak-bolts-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(bsp_path, bak)
        vmf = VMF.parse(vmf_path)
        bsp = BSP(str(bsp_path))
        existing = {e.get("targetname", "") for e in bsp.ents.entities}
        hdr0 = len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        pvs0 = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)

        # 12 个等角环点；z 用天空高度，target 在落地面
        for i in range(7, 19):
            a = math.radians((i - 7) * 30)
            x = round(5200 * math.cos(a))
            y = round(5200 * math.sin(a))
            bolt = f"storm_bolt_{i}"
            target = f"storm_bolt_target_{i}"
            if bolt in existing:
                continue
            vmf.create_ent(
                "info_particle_target", targetname=target,
                origin=f"{x} {y} 100",
            )
            vmf.create_ent(
                "info_particle_system", targetname=bolt,
                origin=f"{x} {y} 3400",
                effect_name="storm_lightning_02", start_active="0",
                cpoint1=target, angles="0 0 0",
            )
            # 直接从刚创建的 VMF 实体追加到 BSP entity lump
            bsp.ents.entities.append(vmf.entities[-1])
            # 上面追加的是 target；bolt 需要再找出来追加
            bsp.ents.entities.append(vmf.entities[-2])
            added_total += 2

        if len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data) != hdr0 or len(bsp.lumps[BSP_LUMPS.VISIBILITY].data) != pvs0:
            raise RuntimeError(f"{name}: HDR/PVS 被改变，停止")
        bsp.save(str(bsp_path))
        vmf_path.write_text(vmf.export(inc_version=False), encoding="cp1251")
        shutil.copy2(bsp_path, GAME / "maps" / f"{name}.bsp")
        results.append({"map": name, "entities": len(list(bsp.ents.entities)), "bytes": bsp_path.stat().st_size})
        print(name, results[-1], flush=True)

    # VScript：把固定 6 个名字改成 18 个名字
    text = NUT.read_text(encoding="utf-8")
    names = ", ".join(f'"storm_bolt_{i}"' for i in range(1, 19))
    new_array = f"local bolts = [{names}];"
    text2, n = re.subn(r"local bolts = \[[^\]]*\];", new_array, text)
    if n != 1:
        raise RuntimeError(f"VScript bolts 数组替换失败：{n}")
    NUT.write_text(text2, encoding="utf-8")
    shutil.copy2(NUT, GAME / "scripts" / "vscripts" / "r88_weather.nut")
    results.append({"nut": str(NUT), "added_entities": added_total})
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
