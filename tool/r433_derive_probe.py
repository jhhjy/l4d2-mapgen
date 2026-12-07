# -*- coding: utf-8 -*-
"""R433：派生 maze_c1 的 3-BOT 探针三件套（make_probe / nut / bot_run）。

源：R431 的 maze_alone 版本。替换三类内容：
1) 轮次与地图名：R431→R433、maze_alone→maze_c1、_r431_bot_probe→_r433_bot_probe；
2) 台面坐标：c1 台面 x 1280..2048（R431 是 1792..2560），中心 x=1664；
3) 判定 bbox 同步改成 1280..2048。

坐标依据：maps\\maze_c1.route.json platform={y0:1536,y1:2304,z:96,halfWidth:384}
+ `tool\\r433_vmf_audit_c1.py` 实测台面板 [1280,1536,88 → 2048,2304,96]。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOOL = ROOT / "tool"


def load(name: str) -> str:
    with (TOOL / name).open("r", encoding="utf-8", newline="") as fh:
        return fh.read()


def save(name: str, text: str) -> None:
    (TOOL / name).write_text(text, encoding="utf-8", newline="")


def common(text: str) -> str:
    text = text.replace("R431", "R433").replace("r431", "r433")
    text = text.replace("maze_alone", "maze_c1")
    return text


# ---- 1) make_probe ----
mp = common(load("r431_make_probe.py"))
save("r433_make_probe.py", mp)

# ---- 2) nut ----
nut = common(load("r431_bot_probe.nut"))
coord_pairs = [
    ("deck_target <- Vector(2176.0, 1920.0, 100.0);", "deck_target <- Vector(1664.0, 1920.0, 100.0);"),
    ("host_deck <- Vector(2176.0, 2000.0, 100.0);", "host_deck <- Vector(1664.0, 2000.0, 100.0);"),
    ("Vector(2100.0, 1290.0, 1.0),", "Vector(1600.0, 1290.0, 1.0),"),
    ("Vector(2176.0, 1290.0, 1.0),", "Vector(1664.0, 1290.0, 1.0),"),
    ("Vector(2250.0, 1290.0, 1.0),", "Vector(1728.0, 1290.0, 1.0),"),
]
for old, new in coord_pairs:
    assert nut.count(old) == 1, f"nut 未命中：{old}"
    nut = nut.replace(old, new, 1)
save("r433_bot_probe.nut", nut)

# ---- 3) bot_run ----
br = common(load("r431_bot_run.ps1"))
bbox_pairs = [
    ("if ($z -ge 88 -and $x -ge 1792 -and $x -le 2560 -and $y -ge 1536 -and $y -le 2304) { $r.onDeck = $true }",
     "if ($z -ge 88 -and $x -ge 1280 -and $x -le 2048 -and $y -ge 1536 -and $y -le 2304) { $r.onDeck = $true }"),
    ("deck_bbox = @(1792, 1536, 2560, 2304)", "deck_bbox = @(1280, 1536, 2048, 2304)"),
]
for old, new in bbox_pairs:
    assert br.count(old) == 1, f"bot_run 未命中：{old[:50]}"
    br = br.replace(old, new, 1)
save("r433_bot_run.ps1", br)

print("OK", (TOOL / "r433_make_probe.py").stat().st_size, (TOOL / "r433_bot_probe.nut").stat().st_size, (TOOL / "r433_bot_run.ps1").stat().st_size)
print("残留 R431:", (mp + nut + br).count("R431"), "残留 maze_alone:", (mp + nut + br).count("maze_alone"))
