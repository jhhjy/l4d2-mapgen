"""盘点每张地图的环境视觉参数。

只读 VMF，不改任何文件。输出 JSON 便于批量对比：
- worldspawn.skyname
- light_environment 的 _light / _ambient / angles / pitch
- env_fog_controller 的 fogcolor / fogstart / fogend / farz / angles
- env_tonemap_controller 的 tonemaprate / hdr 相关键
- shadow_control / env_sun / color_correction / sky_camera 是否存在
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"

# 需要盘点的成品图；wheat_c2/c3 与 maze_c2/c3 是第 44/45 轮新加章节。
MAPS = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]

KEY_RE = re.compile(r'"([^"]+)"\s+"([^"]*)"')


def entities_of(text: str):
    """按花括号深度切出顶层 entity 块。

    VMF 里 connections 也是嵌套 {}；只取深度 1 的块作为实体，
    再在块内读取 key/value。这样不会把 connections 误当实体。
    """
    ents = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i + 1
        elif ch == "}":
            if depth == 1 and start is not None:
                ents.append(text[start:i])
            depth -= 1
    return ents


def kv(block: str):
    """实体块顶层键值对；connections 里的 targetname 不算实体属性。"""
    out = {}
    depth = 0
    for line in block.splitlines():
        s = line.strip()
        if s == "{":
            depth += 1
            continue
        if s == "}":
            depth -= 1
            continue
        if depth == 0:
            m = KEY_RE.fullmatch(s)
            if m:
                out[m.group(1).lower()] = m.group(2)
    return out


def main():
    result = {}
    for name in MAPS:
        # 迷宫系列不在 campaign 子目录，源码在 maps 根目录。
        path = CAMPAIGN / f"{name}.vmf"
        if not path.exists():
            path = ROOT / "maps" / f"{name}.vmf"
        if not path.exists():
            result[name] = {"missing": str(path)}
            continue
        text = path.read_text(encoding="utf8", errors="ignore")
        info = {"vmf": str(path), "size": path.stat().st_size}
        for block in entities_of(text):
            props = kv(block)
            cls = props.get("classname", "")
            if cls == "worldspawn":
                info["skyname"] = props.get("skyname")
            elif cls == "light_environment":
                info.setdefault("light_environment", []).append({
                    k: props.get(k) for k in
                    ("_light", "_ambient", "angles", "pitch", "_lightscale", "_ambientscale")
                })
            elif cls == "env_fog_controller":
                info.setdefault("fog", []).append({
                    k: props.get(k) for k in
                    ("fogcolor", "fogcolor2", "fogstart", "fogend", "farz",
                     "fogmaxdensity", "fogdir", "angles", "fogenable", "fogblend")
                })
            elif cls == "env_tonemap_controller":
                info.setdefault("tonemap", []).append({
                    k: props.get(k) for k in
                    ("tonemaprate", "minlight", "maxlight", "minexposure", "maxexposure",
                     "bloomscale", "bloomamount", "bloomdarkness")
                })
            elif cls == "shadow_control":
                info.setdefault("shadow_control", []).append({
                    k: props.get(k) for k in ("color", "angles", "distance", "disableallshadows")
                })
            elif cls == "env_sun":
                info.setdefault("env_sun", []).append({
                    k: props.get(k) for k in
                    ("suncolor", "color", "size", "overlaycolor", "angle", "use_sun_luminance")
                })
            elif cls == "color_correction":
                info.setdefault("color_correction", []).append({
                    k: props.get(k) for k in ("filename", "minweight", "maxweight", "fadein", "fadeout")
                })
            elif cls == "sky_camera":
                info.setdefault("sky_camera", []).append({
                    k: props.get(k) for k in ("scale", "angles", "origin")
                })
        result[name] = info
    out = ROOT / "reports" / "visual_env_audit_20261126.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    print(out)
    for name, info in result.items():
        if "missing" in info:
            print(name, "MISSING")
            continue
        le = (info.get("light_environment") or [{}])[0]
        fog = (info.get("fog") or [{}])[0]
        print(f"{name:14} sky={info.get('skyname')!s:28} "
              f"light={le.get('_light')!s:22} amb={le.get('_ambient')!s:20} "
              f"fog={fog.get('fogcolor')!s:16} {fog.get('fogstart')}->{fog.get('fogend')} farz={fog.get('farz')}")


if __name__ == "__main__":
    main()
