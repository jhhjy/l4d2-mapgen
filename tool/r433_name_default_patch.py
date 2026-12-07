# -*- coding: utf-8 -*-
"""R433 补丁：build_type_campaign.ps1 默认命名改为按类型。

背景：`-Name` 默认值是 'campaign'，任何类型忘了传 -Name 都会产出
campaign_c1..c3（R432 已踩：装出第 11 个 addon，还差点覆盖现役 maze 包）。
改法：$Name 默认改为空，空时用 $Type 当前缀；显式传名不变。

约束：脚本为纯 LF，字节级替换，命中数必须为 1。
"""
from __future__ import annotations

from pathlib import Path

P = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\build_type_campaign.ps1")
BK = Path(r"D:\L4D2_Work\R433_backup\build_type_campaign.ps1.pre")

with P.open("r", encoding="utf-8", newline="") as fh:
    raw = fh.read()
assert "\r\n" not in raw, "期望纯 LF"
before = len(P.read_bytes())

old_param = "    [string]$Name = 'campaign',"
assert raw.count(old_param) == 1, f"param 命中 {raw.count(old_param)}"
raw = raw.replace(old_param, "    [string]$Name = '',", 1)

old_base = """$Base = ($Name -replace '(_c[123])$', '').Trim()
if (-not $Base) { throw '地图名为空' }"""
new_base = """$Base = ($Name -replace '(_c[123])$', '').Trim()
# 【R433】默认 -Name 为空时用类型名当前缀，避免所有类型都落成 campaign_c1..c3
# （R432 实际踩过：忘了传 -Name，装出第 11 个 addon，还差点覆盖现役 maze 包）。
if (-not $Base) { $Base = $Type }
if (-not $Base) { throw '地图名为空' }"""
assert raw.count(old_base) == 1, f"base 块命中 {raw.count(old_base)}"
raw = raw.replace(old_base, new_base, 1)

BK.parent.mkdir(parents=True, exist_ok=True)
if not BK.exists():
    BK.write_bytes(P.read_bytes())

P.write_text(raw, encoding="utf-8", newline="")
after = len(P.read_bytes())
print("BYTES", before, "->", after, "DELTA", after - before)
print("CRLF", P.read_bytes().count(b"\r\n"), "LINES", len(raw.split("\n")))
