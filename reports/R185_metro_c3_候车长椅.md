# R185 metro_c3 西墙候车长椅

## 本轮结论

- 目标图：`metro_c3`（15 图之一）；其余 14 张本轮未改。
- 改动：在默认出生点正前方的西墙脚下，追加一张已在本图 precache 的 `bench_indoor001a` 候车长椅。
- 结果：BSP/VMF 静态校验通过，游戏能载入（`Map: metro_c3`、console 6,265 B、`BAD=[]`）；但**没有取得长椅可见的游戏实拍**。
- 原因：默认冒烟镜头 pitch=49°，166 单位外的墙脚长椅被画面上沿裁掉；抬视角启动连续返回 `2147483651` 早退，已停止重试。
- 因此本轮标记为：**静态通过，游戏内可见性未验收**。不把“已载入”冒充“已看见”。

## 改动内容

| 项 | 值 |
|---|---|
| 实体 | `prop_dynamic` / `r185_metro_c3_wall_bench` |
| 模型 | `models/props_trainstation/bench_indoor001a.mdl` |
| 原点 | `(-960, -2020, -747)` |
| 角度 | `0 0 0` |
| solid | `0`（只做视觉，不提供碰撞，不堵出生点） |
| modelscale | `1.0` |
| 模型尺寸 | 34.4 × 88.9 × 38.4 Hammer units |
| 世界包围盒 | x `-977.0 ~ -942.6`；y `-2064.4 ~ -1975.5`；z `-766.9 ~ -728.5` |
| 背板离西墙 | 1.4（墙 x=-978.4） |
| 底部离地 | 0.1（地面 z=-767.0） |

只追加一个实体；brush、PVS、NAV、光照都没有改。VMF 同步写入，并补了唯一 `id=990175`。

## 文件与哈希

| 文件 | 大小 | SHA256 |
|---|---:|---|
| `maps/campaign/metro_c3.bsp` | 36,281,046 B | `F6587C966E11C4DF03B4C794FF43E66A8DCE0B24EF528F050A63A8CD046CD532` |
| `maps/campaign/metro_c3.vmf` | 7,493,182 B | `7C9A03B4AC77F2B2BE7AE8C65B57BC6297D88C585DA4EAB359663F57B5D0CA50` |
| 游戏 `left4dead2/maps/metro_c3.bsp` | 36,281,046 B | 与源同哈希 |

BSP 比改动前 36,177,850 B 增加 103,196 B，全部是 ENTITIES lump；实体 875、brush 3,597 均未改几何。

## 游戏内验证

- 成功载入证据：`reports/r180_smoke_metro_c3.log`，6,265 B，含 `Map: metro_c3`，`BAD=[]`。
- 截图：`reports/r180_smoke_metro_c3.png`，1280×720；画面是默认俯视的出生区地面，**看不到长椅**。
- 默认冒烟镜头 `ang: 49.19 -179.62`；出生实体本身是 `angles "0 -90 0"`，这个 49° 俯角来自启动时的视角状态，不是地图出生角。
- 在 166 单位外，长椅顶 z=-728.5 位于视平线下方约 42.2，但 49° 俯角下落在画面上沿之外；需要平视/抬视角才能拍到。

## 失败记录

- `infodecal` 橙色箭头贴垂直墙：0° 平面不可见；90° 连续两次 `2147483651` 早退，已回滚。
- `small_cabinet` 模型只有约 13×24×18 单位，136~166 单位外基本不可见；`prop_dynamic` / `prop_physics` 版本均遇到启动早退，已换掉。
- 抬视角截图 `r144_launch_capture` 与 `r185_capture_bench` 多次 `NO_GAME_WINDOW` / `2147483651`；未再重试。
- VMF 文本替换一度多出一个 `}`，已修为 32,529/32,529，`srctools` 解析通过（3,597 brushes / 875 entities）。

## 证据文件

- `reports/r185_metro_c3_bench_plan.png`：俯视 + 侧视布置图（1600×900，静态几何验收，不是实拍）。
- `reports/r185_bench_validate.json`：实体坐标、模型包围盒、离墙/离地间隙、BSP/VMF 哈希、载入日志。
- `reports/r180_smoke_metro_c3.png` / `.log`：载入冒烟证据；截图不含长椅。
- 备份：`D:\L4D2_Work\r185_metro_c3_wall_arrow_20261130-0015`（改动前 BSP/VMF 与游戏 BSP）。

## 局限与下一步

1. 长椅虽然静态位置合法，但未拍到游戏内可见画面；`solid=0` 也不提供碰撞。
2. 下一轮优先解决取证：用平视/抬视角相机或 `setpos` 拍西墙，确认长椅是否真的渲染、是否被墙体/视角裁掉。
3. 若长椅实际不可见或太远，改为更靠近出生点的低矮站台物件，或直接回滚，不保留“看不见的改动”。
4. 15 图最近完整巡检仍是 R177 的 15/15、60/60；本轮只改 `metro_c3`，未重跑全量审计。
5. 下一张 15 图候选：`maze_c2` 室内细节，或 `skyscraper` 屋顶立面；按“最弱优先”轮转。

## 验证来源

- 实体坐标/模型尺寸：`maps/campaign/metro_c3.bsp` ENT lump、`pak01_dir.vpk` 内 `bench_indoor001a.mdl` 头。
- 载入与 console：`reports/r180_smoke_metro_c3.log`（6,265 B，`Map: metro_c3`，`BAD=[]`）。
- 图纸/校验：`reports/r185_metro_c3_bench_plan.png`、`reports/r185_bench_validate.json`。

信心指数：7/10（静态结构清楚，但游戏内可见性未完成，不能给更高）。
