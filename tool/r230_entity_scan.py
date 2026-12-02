# -*- coding: utf-8 -*-
"""R230 只读扫描：统计 metro_c1 实体类型、道具模型与出生点/灯光。"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c1.vmf")


def blocks(src: str, token: str):
    """按花括号配对提取 token 块。"""
    for m in re.finditer(token + r"\s*\{", src):
        depth = 0
        for i in range(m.end() - 1, len(src)):
            if src[i] == "{":
                depth += 1
            elif src[i] == "}":
                depth -= 1
                if depth == 0:
                    yield src[m.start():i + 1]
                    break


def main() -> None:
    """打印实体类别、模型与灯光分布。"""
    src = VMF.read_text(encoding="utf-8", errors="ignore")
    ents = list(blocks(src, "entity"))
    classes = Counter()
    models = Counter()
    lights = []
    spawns = []
    for e in ents:
        cn = re.search(r'"classname" "([^"]+)"', e)
        if not cn:
            continue
        cls = cn.group(1)
        classes[cls] += 1
        mm = re.search(r'"model" "([^"]+)"', e)
        if mm:
            models[mm.group(1)] += 1
        om = re.search(r'"origin" "([^"]+)"', e)
        if cls == "light" and om:
            lights.append((om.group(1), re.search(r'"_light" "([^"]+)"', e).group(1)
                           if re.search(r'"_light" "([^"]+)"', e) else ""))
        if cls == "info_player_start" and om:
            spawns.append(om.group(1))
    print("entities", len(ents))
    print("classes", classes.most_common(20))
    print("models", models.most_common(20))
    print("lights", len(lights))
    for x in lights[:20]:
        print("L", x)
    print("spawns", spawns)
    decals = Counter()
    for e in ents:
        if '"classname" "infodecal"' in e:
            tm = re.search(r'"texture" "([^"]+)"', e)
            if tm:
                decals[tm.group(1)] += 1
    print("decals", decals.most_common(30))
    print("fire_models", [m for m in models if "fire" in m.lower() or "exting" in m.lower()])
    print("light_models", [m for m in models if "light" in m.lower() or "lamp" in m.lower()])
    print("--- room entities ---")
    for e in ents:
        om = re.search(r'"origin" "([^"]+)"', e)
        cn = re.search(r'"classname" "([^"]+)"', e)
        if not (om and cn):
            continue
        try:
            x, y, z = (float(v) for v in om.group(1).split())
        except ValueError:
            continue
        if -2700 < x < -2200 and 3750 < y < 4300 and -800 < z < -500:
            extra = ""
            for key in ("model", "_light", "_lightHDR", "angles", "targetname"):
                km = re.search(rf'"({key})" "([^"]+)"', e)
                if km:
                    extra += f" {key}={km.group(2)}"
            print(cn.group(1), om.group(1), extra)


if __name__ == "__main__":
    main()
