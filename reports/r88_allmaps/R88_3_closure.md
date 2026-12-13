# R88-3 收口报告

时间：2026-11-27 22:02（Asia/Shanghai）
对应上一份“还没完全收口的地方”截图逐项处理。

## 1. 迷宫静态道具：已真正写回 BSP

`maze_alone` / `maze_c3` 不再靠 `prop_dynamic` 冒充静态道具：
- 删除 BSP entity lump 中 243 个 `r88_maze_static_*` `prop_dynamic`；
- 直接向 BSP static prop lump 写入 243 个 `StaticProp`，每个都计算了所在 `visleaf`；
- 实体数 767 → 524，静态道具 0 → 243；
- HDR/PVS 保持不变。

| 地图 | BSP 字节 | 实体 | 静态道具 | HDR | PVS |
|---|---:|---:|---:|---:|---:|
| maze_alone | 12,587,909 | 524 | 243 | 3,288,008 | 1,776,104 |
| maze_c3 | 12,918,564 | 524 | 243 | 3,311,112 | 1,955,315 |

实拍：
- `reports/r88_maze_alone_static2.png`
- `reports/r88_maze_c3_static3.png`

同时发现并修复 `maze_c3` 的真实问题：`logic_auto` 的 `OnMapSpawn -> maze_exit_trigger` 会在出生 0.1 秒后触发 `changelevel credits`，导致直接加载 c3 立刻跳片尾。已从 VMF/BSP 删除该条输出，现可直接加载并实拍。

## 2. 麦田闪电：6 点扩到 18 点

- `wheat_c1/c2/c3` 每图新增 12 组 `info_particle_system + info_particle_target`，从 6 个固定天点扩展为 18 个 360°环状点；
- `r88_weather.nut` 的随机闪电列表同步为 `storm_bolt_1..18`；
- 不跑 vbsp/vrad，HDR/PVS 保留。

| 地图 | BSP 字节 | 实体 | 静态道具 |
|---|---:|---:|---:|
| wheat_c1 | 13,524,896 | 1010 | 1,656 |
| wheat_c2 | 13,532,004 | 1030 | 1,680 |
| wheat_c3 | 13,522,842 | 1001 | 1,658 |

## 3. 雷声：已导出试听样本，但没做游戏内混音录制

- 试听样本：`reports/r88_thunder_levels.wav`，32.58 秒，44.1kHz 单声道，依次为 far / mid / near 三级雷声，间隔 0.8 秒；
- 源文件：`thunder_far_away_2.wav`（11.23s）、`thunder_close03.wav`（10.33s）、`thunder_close01.wav`（8.62s）；
- **仍然没有做游戏内实际混音录音**，所以“雷声在枪声/雨声里的真实响度和距离延迟”还不能算人耳验收完成；这个样本只用于确认音色和三级差异。

## 4. 室外天气：目前只完成麦田 3 张

- 已接入：`wheat_c1/c2/c3`（type6 雨 + 随机阶段 + 18 闪电点）。
- 海岛 `island_c1/c2/c3` 试过风暴模板，会把白天压黑，已完整回退；需要单独做“热带阵雨”轻量配置。
- `skyscraper_c1/c2/c3`、`maze_alone/c2/c3` 尚未接入同款雨；`metro_*` 是地下图，不做室外雨。

## 5. 当前包

| 包 | 字节 | SHA256 |
|---|---:|---|
| `wheat_campaign.vpk` | 105,284,411 | `6021EB78DB8B7B9B6F96ABB40F2EA8EEBE506F71023BE2899D74974BD5727328` |
| `maze_campaign.vpk` | 91,671,142 | `3AE5C86AFFC7C368586EC059B103BF20AD8550A8981C3CE5D9657E5D43D73496` |
| `island_campaign.vpk` | 89,980,864 | `9AE0F0DED02ECF68C1333A6B0893E40749295A378147E098153DCA83FF8675BF` |

均已安装到游戏目录；`maze_c3.bsp` 也单独复制到 `left4dead2/maps/`。

## 6. 结论

截图里的四项中：
- **静态道具：已完成**；
- **闪电覆盖：从 6 点扩到 18 点，明显改善，但不是每个视角的绝对保证**；
- **雷声：有可试听样本，游戏内混音人耳验收仍未完成**；
- **全室外天气：麦田 3 张已完成，其余室外图未完成**。

不把后两项写成“已完成”，避免瞎猜。下一轮自动任务优先做 `island_c1` 热带阵雨轻量配置。
