# -*- coding: utf-8 -*-
"""第65轮：校验 15 个 VMF 能被 srctools 解析，并核对曝光/雾/清草。"""
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]
TARGET_FOG = {
    **{m: "150 156 168" for m in MAPS[:3]},
    "metro_c1": "124 136 148",
    "metro_c2": "112 124 136",
    "metro_c3": "112 124 136",
    **{m: "98 110 132" for m in MAPS[6:9]},
    **{m: "176 200 216" for m in MAPS[9:12]},
    **{m: "226 219 199" for m in MAPS[12:]},
}
TARGET_EXPO = {
    **{m: (0.55, 1.45) for m in MAPS[:3]},
    **{m: (0.90, 2.50) for m in MAPS[3:6]},
    **{m: (0.70, 1.80) for m in MAPS[6:9]},
    **{m: (0.85, 1.70) for m in MAPS[9:12]},
    **{m: (1.25, 2.40) for m in MAPS[12:]},
}

ok = 0
for name in MAPS:
    vmf = VMF.parse(str(CAMPAIGN / f"{name}.vmf"))
    tones = [e for e in vmf.entities if str(e.get("classname", "")) == "env_tonemap_controller"]
    fogs = [e for e in vmf.entities if str(e.get("classname", "")) == "env_fog_controller"]
    autos = []
    for e in vmf.entities:
        for out in getattr(e, "outputs", []):
            if out.input in {"SetAutoExposureMin", "SetAutoExposureMax"}:
                autos.append((out.target, out.input, out.params))
    weeds = [e for e in vmf.entities
             if str(e.get("targetname", "")).startswith("og_weed_")]
    fog_ok = bool(fogs) and str(fogs[0].get("fogcolor", "")) == TARGET_FOG[name]
    wanted = TARGET_EXPO[name]
    expo_ok = (
        any(a[1] == "SetAutoExposureMin" and abs(float(a[2]) - wanted[0]) < 1e-6 for a in autos)
        and any(a[1] == "SetAutoExposureMax" and abs(float(a[2]) - wanted[1]) < 1e-6 for a in autos)
    )
    print(f"{name}: entities={len(vmf.entities)} tonemap={len(tones)} "
          f"fog={fog_ok} expo={expo_ok} weeds={len(weeds)} autos={len(autos)}")
    if fog_ok and expo_ok:
        ok += 1
print(f"SUMMARY {ok}/15 VMF OK")
