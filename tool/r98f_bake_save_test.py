# -*- coding: utf-8 -*-
"""R98f：标准 BSP.save 版静态光烘焙测试，重点看 vrad 后体积是否膨胀。"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
from datetime import datetime
from pathlib import Path

from srctools import Entity
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VRAD = GAME / "bin" / "vrad.exe"
NAME = "skyscraper_c3"
LIGHTS = [
    (2000, 1250, 600, "210 225 245 350", 900),
    (500, 2200, 600, "210 225 245 350", 900),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    outdir = ROOT / "maps" / f"r98f_bake_save_{stamp}"
    outdir.mkdir(parents=True)
    src = MAPS / f"{NAME}.bsp"
    temp = outdir / "test.bsp"
    shutil.copy2(src, temp)
    b = BSP(str(temp))
    before_lights = sum(1 for e in b.ents.entities if e["classname"] == "light")
    for x, y, z, c, d in LIGHTS:
        b.ents.entities.append(Entity(b.ents, keys={
            "classname": "light", "origin": f"{x} {y} {z}",
            "_light": c, "_distance": str(d), "style": "0",
        }))
    b.filename = str(temp)
    b.save()
    after_save = temp.stat().st_size
    log = outdir / "vrad.log"
    p = subprocess.run([str(VRAD), "-game", str(GAME / "left4dead2"), "-both", str(temp)],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    log.write_text((p.stdout or "") + "\n---STDERR---\n" + (p.stderr or ""), encoding="utf-8")
    after_vrad = temp.stat().st_size
    info = {
        "dir": str(outdir),
        "size_before": src.stat().st_size,
        "size_after_save": after_save,
        "size_after_vrad": after_vrad,
        "vrad_return": p.returncode,
        "lights_before": before_lights,
        "sha_after": sha(temp),
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))
    (ROOT / "reports" / "r98f_bake_save.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if p.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
