# -*- coding: utf-8 -*-
"""第79轮：15 图动态阴影 + 曝光微调。

- shadow_control：角色、道具、感染者在地面落出接触阴影；
- logic_auto 的曝光输入做小幅调整：城市略降黑位、地铁/迷宫收高光、
  海岛/麦田提亮，同时放慢自动曝光适应速度。
- 颜色 LUT 已验证不可用：L4D2 控制台没有 mat_colorcorrection。
- 只改 VMF；随后用 vbsp -onlyents 增量更新，HDR/PVS 保留。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
BACKUP = MAPS / "r79_before"
OUT = ROOT / "reports" / "compile_test" / "r79_build"
OUT.mkdir(parents=True, exist_ok=True)

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]

# 每主题阴影参数：角度、颜色、最大投影距离。
# 角度沿用 Source 的 Pitch Yaw Roll 约定，80 30 0 是偏正下方的短阴影。
SHADOW = {
    "skyscraper": {"angles": "80 30 0", "color": "142 148 158", "distance": "64"},
    "metro": {"angles": "78 15 0", "color": "112 118 130", "distance": "56"},
    "maze": {"angles": "82 40 0", "color": "82 86 96", "distance": "52"},
    "island": {"angles": "74 35 0", "color": "132 140 150", "distance": "68"},
    "wheat": {"angles": "72 28 0", "color": "128 116 100", "distance": "66"},
}

# 曝光：min / max / rate / 高光像素百分比（没有该输出的图保持原样）。
EXPOSURE = {
    "skyscraper": {"min": "0.50", "max": "1.52", "rate": "0.20", "bright": "2"},
    "metro": {"min": "0.85", "max": "2.35", "rate": "0.20", "bright": "2"},
    "maze": {"min": "0.60", "max": "1.65", "rate": "0.20", "bright": "2"},
    "island": {"min": "0.90", "max": "1.82", "rate": "0.20", "bright": "2"},
    "wheat": {"min": "1.30", "max": "2.55", "rate": "0.20", "bright": "3"},
}

TRANSLATE = str.maketrans({"\\": "/"})


def theme(name: str) -> str:
    return name.split("_")[0]


def source_path(name: str, ext: str) -> Path:
    p = CAMPAIGN / f"{name}{ext}"
    return p if p.exists() else MAPS / f"{name}{ext}"


def set_output(logic_auto, target: str, input_name: str, value: str) -> bool:
    for out in getattr(logic_auto, "outputs", []):
        if out.target == target and out.input == input_name:
            out.params = value
            return True
    return False


def add_shadow(vmf: VMF, theme_name: str) -> tuple[str, str, str]:
    cfg = SHADOW[theme_name]
    spawn = next(
        (ent["origin"] for ent in vmf.entities if ent["classname"] == "info_player_start"),
        "0 0 0",
    )
    existing = [ent for ent in vmf.entities if ent["classname"] == "shadow_control"]
    if existing:
        ent = existing[0]
        for key in ("origin", "angles", "color", "distance", "disableallshadows", "enableshadowsfromlocallights"):
            if key in ent:
                ent.remove(key)
    else:
        ent = vmf.create_ent("shadow_control", origin=spawn)
    ent["origin"] = spawn
    ent["angles"] = cfg["angles"]
    ent["color"] = cfg["color"]
    ent["distance"] = cfg["distance"]
    ent["disableallshadows"] = "0"
    ent["enableshadowsfromlocallights"] = "0"
    return spawn, cfg["angles"], cfg["color"]


def main():
    report = []
    for name in NAMES:
        theme_name = theme(name)
        vmf_file = CAMPAIGN / f"{name}.vmf"
        if not vmf_file.exists():
            vmf_file = MAPS / f"{name}.vmf"
        # 从 r79_before 恢复干净 VMF，避免把颜色校正测试残留带进来。
        shutil.copy2(BACKUP / f"{name}.vmf", vmf_file)
        vmf = VMF.parse(vmf_file)
        spawn, angles, color = add_shadow(vmf, theme_name)

        cfg = EXPOSURE[theme_name]
        before = {}
        changed = {}
        for ent in vmf.entities:
            if ent["classname"] != "logic_auto":
                continue
            for target, key in (
                ("map_tonemap", "min"), ("map_tonemap", "max"),
                ("map_tonemap", "rate"), ("map_tonemap", "bright"),
                ("r64_tonemap", "min"), ("r64_tonemap", "max"),
                ("r64_tonemap", "rate"), ("r64_tonemap", "bright"),
                ("tonemap_global", "min"), ("tonemap_global", "max"),
                ("tonemap_global", "rate"), ("tonemap_global", "bright"),
            ):
                input_name = {
                    "min": "SetAutoExposureMin",
                    "max": "SetAutoExposureMax",
                    "rate": "SetTonemapRate",
                    "bright": "SetTonemapPercentBrightPixels",
                }[key]
                # 只处理当前地图实际存在的 tonemap 目标。
                if target not in (ent["targetname"] if "targetname" in ent else "",):
                    # 这里不按 logic_auto 的 targetname 过滤，target 在输出里。
                    pass
                for out in getattr(ent, "outputs", []):
                    if out.input == input_name:
                        before[key] = out.params
                        if key in cfg:
                            out.params = cfg[key]
                            changed[key] = cfg[key]
        vmf_file.write_text(vmf.export(inc_version=False), encoding="cp1251")
        report.append({
            "map": name, "theme": theme_name, "spawn": spawn,
            "shadow_angles": angles, "shadow_color": color,
            "shadow_distance": SHADOW[theme_name]["distance"],
            "exposure_before": before, "exposure_after": changed,
        })
        print(name, "shadow", angles, color, "exposure", changed, flush=True)

    (OUT / "r79_build.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT / "r79_build.json", "maps", len(report), flush=True)


if __name__ == "__main__":
    main()
