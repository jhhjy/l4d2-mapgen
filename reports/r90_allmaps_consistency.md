# R90 全图一致性优化

用户这轮明确说“优化所有地图”，所以先做 15/15 全量巡检，再把不满足底线的地图改掉；不是只做一张，也不是给每张图硬塞新特效。

## 15 图底线巡检结果

- 雾：15/15 都有 `env_fog_controller`。本轮给原本没有雾的 `maze_alone`、`maze_c3` 补了同款室内雾。
- 降水：9 张室外图全部保留真实 `func_precipitation`；`island_c1/c2/c3` 各 16 块、`wheat_c1/c2/c3` 各 1 块、`skyscraper_c1/c2/c3` 各 1 块。
- 室内：`maze_alone`、`maze_c2`、`maze_c3`、`metro_c1/c2/c3` 共 6 张，`func_precipitation=0`。
- 屏幕雨：15/15 的 `env_screenoverlay` 雨为 0。
- 静态道具：15/15 都 >0；迷宫三图仍各 243。
- 性能唯一明显短板：`metro_c1` PVS 仍为 0；其余图都有 PVS。

## 本轮实际改动

### 1. `maze_c2`：删掉残留的室内屏幕雨

发现 `maze_c2` 还留着 `rain_screen` 的 `env_screenoverlay` 和 `Soundscape.MazeRain` 音景，虽然 `func_precipitation` 已经没了，但屏幕雨仍然遮住室内。

- 处理方式：按原始 ENTITIES 文本块做等长空格替换，不调用 `BSP.save`。
- 原因：`maze_c2` 是 L4D2 特殊 BSP（16.85 MB / PVS 786 KB）；本轮先试 `BSP.save`，会把大量 lump 写空、地图直接坏掉，已完整回退。
- 结果：16,853,460 B / 632 ents / 243 static props / PVS 786,552。
- 实拍：`reports/r90_maze_c2_dry_vpk.png`，室内干燥；`LOADED=True`、`CONSOLE_OK`。
- 对照：`reports/r90_maze_c2_screenrain_compare.png`。

### 2. `maze_alone` / `maze_c3`：补齐室内雾

- 雾参数：color `86 100 120`、start 220、end 3800、maxdensity 0.95、farz 4200，和 `maze_c2` 保持一致。
- `maze_alone`：12,588,172 B / 525 ents / 243 props / PVS 1,776,104。
- `maze_c3`：12,918,827 B / 525 ents / 243 props / PVS 1,955,315。
- 实拍 `r90_maze_alone_fog.png`、`r90_maze_c3_fog.png` 均可加载；近景机位雾感不明显，长走廊还要再验。

### 3. `maze_campaign.vpk`：删旧雨材质，缩小包体

- 旧包 90,327,865 B → 新包 76,677,881 B，减少 13,649,984 B。
- SHA256：`5ADC8EED853572B5B0766548AEB74291ECF58EE9BD726BEF2155EDEDD9AB1CF2`。
- 已复制 `left4dead2/addons/maze_campaign.vpk`。
- 缩小来自移除已无引用的 `rain_*` 屏幕雨贴图；不是删地图内容。

## 没有宣称完成的部分

- `metro_c1` PVS 0 未修；`metro_c2/3` 有 PVS。
- 雷声仍只有试听 WAV，没有游戏内人耳验收。
- 海岛/城市仍没有像麦田那样的闪电点。
- `island_c1/c3` 机位外围悬浮植被未修。
- `metro_c1/c2` 出生点墙边视角试了 yaw 0/102/180 都是墙，没有盲改。
- 15/15 是“底线一致”，不是“每张图都新增大内容”。

## 下一轮候选

1. `metro_c1` PVS 0 的 vvis 可行性评估（先只读，备份后再跑）。
2. `metro_c1/c2` 出生房间补一个真实的墙面/站台细节件；先找落点再实拍，避免悬空。
3. 雷声游戏内监听，或给 `skyscraper` 补闪电点。
