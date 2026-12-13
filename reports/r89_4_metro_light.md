# R89-4 地铁 c3 亮度收口

本轮只动 `metro_c3`：不继续拉高原有主光，改为追加 4 盏低位补光，把出生点/候车厅墙脚和地面从“可读但偏暗”抬一档，同时避免把天花板再次打爆。

## 本轮判断

- 原 `metro_c3` 已有 8 盏 `light_dynamic`：4/3/3/2，历史 5/4/4/3 过曝、3/2/2/1 过暗；当前值是折中但仍偏暗。
- 没有再把主光 4 提到 5：天花板灯带已经接近满亮，主光继续拉高最容易过曝。
- 采用低位补光，照亮墙脚、地砖和站台边缘，主光保持 4/3/3/2。

## 改动

新增 4 盏 `light_dynamic`，色 `210 225 245`：

- `r89_metro_fill_a`：`-1150 -2150 -680`，distance 800，brightness 2
- `r89_metro_fill_b`：`-450 -2150 -680`，distance 800，brightness 2
- `r89_metro_fill_c`：`-1500 -1900 -680`，distance 750，brightness 1
- `r89_metro_fill_d`：`-250 -1900 -680`，distance 750，brightness 1

首版把补光放到 y=-2350，实拍时发现已越过车站南墙；已移回 y=-2150/-1900，保证在站台内。

## 结果

- BSP：19,807,173 B / 633 ents / 219 static props / 12 个 `light_dynamic`
- SHA256：`C0968BAB24DAF0B5EF511533E8F883ACBCAD40D80FF379CD3AA31A34B9B9E968`
- 已复制游戏 `left4dead2/maps/metro_c3.bsp`
- 实拍：`LOADED=True`，`CONSOLE_OK`，无材质缺失/Steam 登录报错
- 同机位补光前：`reports/r89_metro_c3_room_before.png`
- 同机位补光后：`reports/r89_metro_c3_fill_room.png`
- 对照图：`reports/r89_metro_c3_fill_compare.png`

对照能看出墙面瓷砖和天花板暗部略提亮，没有出现整面白掉；`r89_metro_c3_fill_platform2.png` 里站台灯带、墙体和远端走廊也可读。

## 没宣称完成的部分

- 只有一个墙边机位做了前后对照，不等于“所有站位都很亮”；出生点正面仍会被队友模型挡一部分。
- `metro_c1/c2` 未改；`maze_c2`、`metro_c1` 的 PVS 0 仍未处理。
- 雷声仍只有试听 WAV，没有游戏内人耳验收；闪电仍只在 wheat 三图。
- 海岛 c1/c3 机位外围的原图悬浮植被仍未修。

## 下一轮候选

1. `metro_c1` 天花板/瓷砖灯光现实感，先拍基线再决定是否补光。
2. `wheat` 雷声游戏内监听，或把闪电点推广到 `skyscraper`。
3. `maze_c2` / `metro_c1` PVS 0 的 vvis 可行性评估（先只读，不动 BSP）。
