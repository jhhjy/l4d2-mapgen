# R88-2 全图优化进展

时间：2026-11-27 21:43（Asia/Shanghai）
范围：15 图战役（island_c1/c2/c3、wheat_c1/c2/c3、maze_alone/maze_c2/maze_c3、metro_c1/c2/c3、skyscraper_c1/c2/c3）。
原则：每轮只做一个高价值改动；改前备份；保留未改动图的 HDR/PVS；实测截图为准。

## 本轮实际改动

### 1. 麦田 c1/c3 接入真实降雨

- 从已验证的 `wheat_c2` 复制整块 `func_precipitation` 刷子，`preciptype=6`、stock `warp_rain2` 材质、`renderamt=0` 由 VScript 控制。
- 复用 `r88_weather.nut`：clear/light/mid/heavy 随机阶段；6 道 `storm_lightning_02` + `cpoint1` 闪电；3 级雷声；`env_wind` 与雨声。
- BSP：
  - `wheat_c1` 13,521,333 B / 986 ents
  - `wheat_c3` 13,519,279 B / 977 ents
- 两张图 HDR 5,607,096 B、PVS 437,259 B 与改前一致。
- 实拍：
  - `reports/r88_wheat_c3_weather3.png`（雨丝、风暴天空、麦田）
  - `reports/r88_wheat_c1_weather3.png`（高空机位雨丝）
- 控制台证据：`r88_weather_script executing script: r88_weather`，`[r88 weather] light renderamt=60 dur=...`。

### 2. metro_c3 出生黑场补光

- 原 BSP 出生点 `-794 -2019 -736`，原画面几乎纯黑，只剩手电光锥。
- 追加 4 个 `light_dynamic`：主光 `205 225 255`、distance 950、brightness 4；副光 3/3/2。
- BSP 19,906,773 B / 625 ents / 8 个 `light_dynamic`。
- 实拍 `reports/r88_metro_c3_lights3.png`：从纯黑变为可读的地下候车厅；下一轮可再微调亮度，避免再次过曝。

### 3. 海岛天气试点回退（负面结果）

- 曾用同一套风暴模板给 `island_c1/c2/c3` 加雨，但统一风暴天空把海岛白天压成近黑，海岸实拍几乎不可读。
- 已完整回退：
  - BSP/VMF 从 `maps/r88_island_before_weather/` 还原；
  - `island_campaign.vpk` 回到 89,980,864 B / SHA256 `9AE0F0DED02ECF68C1333A6B0893E40749295A378147E098153DCA83FF8675BF`；
  - 实拍 `reports/r88_island_c2_restored.png` 恢复蓝天。
- 结论：海岛需要独立“热带阵雨”配置，不能直接套麦田风暴模板。

## 15 图当前状态

| 地图 | 当前 BSP / 实体 | 已做优化 | 下一步 |
|---|---:|---|---|
| island_c1 | 10,874,776 B / 1,142 | 无（天气试点已回退） | 热带阵雨（保蓝天，只轻/中雨） |
| island_c2 | 11,363,488 B / 547 | 无 | 热带阵雨、海岸植被 |
| island_c3 | 10,008,508 B / 531 | 无 | 热带阵雨、灯塔/码头轮廓 |
| wheat_c1 | 13,521,333 B / 986 | 真实 type6 雨 + VScript/闪电/雷声 | 湿麦田、积水材质 |
| wheat_c2 | 13,528,441 B / 1,006 | 真实天气最终版 | 闪电视角覆盖、雷声延迟 |
| wheat_c3 | 13,519,279 B / 977 | 真实 type6 雨 + VScript/闪电/雷声 | 黄昏/风暴过渡 |
| maze_alone | 12,649,524 B / 767 | 243 个动态地面杂物（BSP append） | 静态化/性能评估 |
| maze_c2 | 9,476,097 B / 633 | 屏幕雨幕已删 | PVS 0、走廊可读性 |
| maze_c3 | 12,979,498 B / 767 | 243 个动态地面杂物（BSP append） | 动态灯/天气 |
| metro_c1 | 10,550,548 B / 473 | 无 | 天花板/灯光、PVS 0 |
| metro_c2 | 21,458,516 B / 707 | 无 | 灯光节奏、PVS |
| metro_c3 | 19,906,773 B / 625 | 出生点 4 个 `light_dynamic` 补光 | 亮度微调 |
| skyscraper_c1 | 20,786,328 B / 1,115 | 无 | 楼体立面、窗光 |
| skyscraper_c2 | 22,639,208 B / 1,144 | 无 | 屋顶层次、天际线 |
| skyscraper_c3 | 23,765,004 B / 1,130 | 无 | 终局地标、性能 |

覆盖口径：
- 已发生实质优化：`wheat_c1/c2/c3`、`maze_alone/c2/c3`、`metro_c3` = **7/15**。
- 已接入真实天气：`wheat_c1/c2/c3` = **3/15**。
- 已有 15/15 只读基线；未改动图保持原 BSP。

## 当前包

| 包 | 字节 | SHA256 |
|---|---:|---|
| `wheat_campaign.vpk` | 105,273,722 | `CDE59BFDE21D7DF78D811009EE0A49484AD300F0CDCBC8CD9124FD9FB9749C56` |
| `maze_campaign.vpk` | 91,793,691 | `61E753EFDA8C18C786E9984CB97C19BB2B0A49E3BF53AAC597A58D7BB7F453E2` |
| `island_campaign.vpk` | 89,980,864 | `9AE0F0DED02ECF68C1333A6B0893E40749295A378147E098153DCA83FF8675BF` |

`wheat_campaign.vpk` 已安装到 `left4dead2/addons/`，并核对哈希一致；`metro_c3.bsp` 已复制到 `left4dead2/maps/`，哈希 `5D23F905E6419A75FD74945ACDC68DCB62252AEC27601BDA286AAFF0B923FD96`。

## 下一轮自动任务

- 定时任务：`3 * * * *`，本地；首次 2026-11-27 22:03，之后每小时第 3 分钟；无 deadline，只有用户明确说停才停止。
- 下一轮首选：`island_c1` 热带阵雨专用配置（保留白天蓝天，只做 clear/light/mid，不加 heavy 雷电）；先单图试点。
- 备选：`metro_c3` 亮度微调；`maze_c2`/`metro_c1` PVS 0 只读评估。
