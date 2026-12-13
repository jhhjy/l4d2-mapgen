# 第65轮：VMF 同步与海岛出生点清草

## 结论

这一轮补的是第64轮的“源文件欠账”，不是再堆新模型：

1. **15 个 VMF 全部同步第64轮的曝光与雾色**；
2. **迷宫、海岛共 6 张图补上 `env_tonemap_controller` + `logic_auto`**，输出放进标准 `connections` 块；
3. **15 图按出生点清草**，海岛 c1 半径从 420 提到 **520**，清掉木屋右上那丛穿墙草；
4. **修掉迷宫 VMF 里缺 delay/times 的 `maze_exit_cmd` 输出**，让 Hammer 重新编译时换关命令不再坏格式；
5. 海岛 c1 重新打包、安装，实拍确认出生木屋不再有草叶糊脸。

## VMF 同步结果

| 地图组 | 曝光 min/max | VMF 雾色 | VMF 原状态 | 出生点清草(三章) |
|---|---|---|---|---|
| 城市 | 0.55 / 1.45 | 150 156 168 | 已有 tonemap，旧值 0.30/1.00 | 7 / 3 / 9 |
| 地铁 | 0.90 / 2.50 | 124 136 148（c2/c3 112 124 136） | 已有 tonemap，旧值 0.60/2.00 | 5 / 5 / 6 |
| 迷宫 | 0.70 / 1.80 | 98 110 132 | 无 tonemap，本轮新增 | 10 / 10 / 11 |
| 海岛 | 0.85 / 1.70 | 176 200 216 | 无 tonemap，本轮新增 | 10 / 1 / 3 |
| 麦田 | 1.25 / 2.40 | 226 219 199 | 已有 tonemap，fog 旧值 220 216 202 | 0 / 3 / 2 |

- 15 个 VMF 的 `fogcolor` 与 `fogcolor2` 都写成新值。
- 6 张原本没有 tonemap 的图各追加 1 个 `env_tonemap_controller` + 1 个 `logic_auto`；`SetAutoExposureMin/Max/Rate` 放进 `connections` 块。
- 9 张已有 tonemap 的图只改 `SetAutoExposureMin` / `SetAutoExposureMax` 的参数，不动原有 `SetTonemapRate` / 亮度像素参数。
- 迷宫三张的 `maze_hint_cmd` 提示输出原文件就是 ESC 分隔，保持不动；只补了 `maze_exit_cmd` 缺的 `,0,-1`。

## 海岛 c1 穿墙草

- 原 420 半径下最近的草在 439~455 单位，正好在木屋右上角露头。
- 改为 520 后，BSP 与 VMF 都删除 10 株 `og_weed_island_c1_*`。
- 实拍 `reports/walk_run/r65_island_clean.png`：出生木屋地板干净，右上角不再有草叶穿墙。
- 对照 `reports/walk_run/r64_island2.png`：上一轮同一位置还有草。

## 验证来源

- VMF 解析与字段核对：`tool/validate_vmf_r65.py` 输出 **15/15 VMF OK**；每张 `tonemap=1`、`fog=True`、`expo=True`。
- BSP 实体闭合：`tool/validate_bsp_entities.py` 输出 **15/15 OK**。
- 海岛出生点 520 内杂草：`tool/probe_island_veg.py` 已无 `d<520` 的 `og_weed` 记录。
- 海岛 c1：BSP `11,016,543 B`，SHA256 `D93C0FB326330A7E0A00F6D3D828560D30E1EAE3411930A7FA087822CF87D047`。
- 海岛包：`59,053,504 B`，SHA256 `FA7DEFC47AEC77FB96738877C4DEF4DBAA3E5168A11078D952FA483EDAAFDBE6`。
- 安装副本：`island_campaign.vpk` 与 `island_c1.bsp` 的 SHA256 均与源文件一致（PowerShell `Get-FileHash`）。
- VMF 备份：`maps/r65_vmf_backup/`，15 个文件，合计 55,847,949 B。

## 遗留

1. **静态植被仍是 BSP-only**：第64轮新增的 1,700 多个 `og_r64_*` 静态 prop 没有写成 VMF 的 `prop_static`；从 VMF 重编会丢，需要下一次单独同步。
2. **13 张图仍未逐张实拍**：本轮只补拍海岛 c1；城市、地铁、迷宫、麦田的 BSP 没改，沿用第64轮画面。
3. **光照仍是实体曝光，不是重烘 lightmap**：地铁/迷宫墙面的烘焙固有色不会被 `env_tonemap_controller` 改掉。
4. **VMF 里其他历史坏 output 未全量审计**：本轮只修了迷宫 `maze_exit_cmd` 与本轮新增的 6 个 `logic_auto`；其他旧实体没有逐条扫。

## 回滚

- VMF 原始文件：`maps/r65_vmf_backup/<name>.vmf`
- 海岛 BSP 原始文件：`maps/r64_bsp_backup/island_c1.bsp`（第64轮备份，不含本轮 520 清草）
- 海岛包原文件：`maps/island_campaign.vpk` 当前已是本轮版本；若要回第64轮，用 `maps/r64_bsp_backup` 重打。
