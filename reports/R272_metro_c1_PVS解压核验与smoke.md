# R272 metro_c1 PVS 解压核验与正式 smoke

- 轮次：R272（2026-12-02 10:44–11:10，Asia/Shanghai）
- 目标图：`metro_c1`
- 本轮性质：只读 PVS 核验 + 正式加载 smoke；**未改 BSP/VMF/NAV/VPK，未编译，未跑 BOT**
- 正式地图改动：0/15；关闭一项长期待核验债务：`metro_c1` PVS 不再按“可能全零”挂账。

## 结论

`metro_c1` 的 `VISIBILITY` lump 为 `2,358,668 B`，解压后 **不是全零**：

| 项目 | PVS | PAS |
|---|---:|---:|
| cluster 行数 | 3,256 | 3,256 |
| 每行字节 | 407 | 407 |
| 解压字节 | 1,325,192 | 1,325,192 |
| 置位 bit | 6,342,274 | 7,976,368 |
| 置位比例 | 59.8241% | 75.2379% |
| 全零行 | 0 | 0 |
| 自可见位 | 3,256 | 3,256 |

因此 `pvs_lump_nonempty=true`、`pvs_decoded_all_zero=false`、`pvs_has_self_visibility=true`、`pvs_pass=true`。此前“`metro_c1` PVS 仍待解压核验”应从 backlog 移除；不能再说它是 PVS 0。

## 基线

- 工程 BSP：`14,020,877 B / 7400E52CD287375212ECB60223463229F2056AEE4170929D1CB96398B0C6C6DC`
- 游戏 BSP：同尺寸、同哈希；工程/游戏 BSP 一致。
- 游戏 NAV：`3,603,919 B / 3DEDD622A412863A938AA038955E5E41FD3F18B02EF42C9A1B4344241811237C`
- NAV v16 头：`magic=0xFEEDFACE / version=16 / subversion=14 / bsp_size=14,020,877`，与当前 BSP 对齐。
- 工程 `maps/campaign/metro_c1.nav` 不存在；本轮未复制、未重建 NAV，不能宣称工程 NAV 与游戏同哈希。
- BSP 内容：实体 480、静态道具 159、visleaf 6,049；PAK/DCT 保持原样。
- 改前备份与当前：工程 BSP/VMF、游戏 BSP/NAV 四组哈希一致，本轮对正式文件零字节改动。

## PVS 核验方法

- 工具：`tool/r272_metro_c1_pvs_check.py`（只读，带中文注释）。
- 解析：`srctools.bsp.BSP` 读取 `VISIBILITY`，`srctools` 按 v16 头 `cluster_count` 解压每行 PVS/PAS。
- 统计：非零字节、全零行、置位 bit、自可见 bit；同时核对工程/游戏 BSP 哈希。
- 审计输出：`reports/r272_metro_c1_pvs_check.json`（`4,116 B / EBC7E719...`）。

## 正式 smoke

- 脚本：`tool/r272_metro_c1_smoke.py`；启动前 `console.log` 为上一轮 `8,549 B`，`PRE_BAD=[]`。
- 单实例 1280×720 窗口，`+map metro_c1`，等 24 秒；不键控、不切菜单、不拍桌面。
- 结果：`map_line=true / loaded=true / bad=[] / Host_Changelevel=0 / credits=0`。
- console：`7,096 B`，仅 `Map: metro_c1`；无材质/模型/NAV/Engine/Leak/FATAL 阻断。正则搜到的 10 条 `ERROR` 全部是 `counterterrorist spawnpoint` 单词内的子串，不是 `ERROR:` 行。
- 截图：`reports/r272_metro_c1_smoke.png`，1280×720，`1,432,971 B / E0A20FAB...`；实际 `metro_c1` 出生点画面，四人 HUD 正常，无菜单/桌面隐私。
- 测试后无 `left4dead2/vbsp/vvis/vrad` 残留。

## 资源与清理

- 开始可用内存：`5,191.3 MB / 16,010.8 MB`。
- 结束可用内存：`5,285.4 MB / 16,010.8 MB`。
- 结束磁盘：C `133,596,856,320 B`、D `194,943,905,792 B` 空闲；均远高于 10 GB。
- 备份：`D:\L4D2_Work\r272_metro_c1_pvs_20261202-104459`（工程 BSP/VMF、游戏 BSP/NAV、改前 console）。
- 临时归档：`D:\L4D2_Work\r272_temp_archive_20261202-104837`（旧 `_vbsp_metro_c1.log`、`_vrad_metro_c1.log` 共 2 个）。
- 本轮没有新生成 `.prt/.log`；没有 `.r272` 探针 BSP/NAV/NUT/CFG 残留。

## 回收站

- 清理前：C `1,464` 文件 / `1,440,997,049 B`；D `790` 文件 / `976,947,376 B`。
- `Clear-RecycleBin -DriveLetter C,D -Force` 作为后台作业等待 20 秒仍未完成，停止后作业状态 `Failed`；复核 C `1,466` 文件 / `1,441,003,813 B`、D `790` 文件 / `976,947,376 B`。
- 结论：**C/D 均未清空**，不虚报。

## 局限

- 本轮没有重新编译，因此没有 VBSP/VVIS/VRAD 退出码、leak 日志或新几何验证。
- 只做默认出生点 smoke；未做 BOT、战斗、换关、完整通关。
- 工程 `metro_c1.nav` 缺失，NAV 只存在于游戏目录；不能把“头对齐”写成“NAV 已重建/工程已同步”。
- PVS 非零只证明可见性数据存在且自可见，不证明所有房间的光照、材质或玩法已验收。

## next_action

R273 优先 `skyscraper_c2` BOT 2/3 回归，或 `maze_alone` 低区入口的单变量几何复核；`metro_c1` PVS 不再作为 backlog。若继续 `metro_c1`，应先补工程 NAV 交付链，或做站台细节同机位对照，不再重复 PVS 解压核验。

## 证据

- `reports/r272_metro_c1_pvs_check.json`
- `reports/r272_metro_c1_smoke.json`
- `reports/r272_metro_c1_smoke.png`
- `reports/r272_metro_c1_console.log`
- `reports/r272_pre_console.log`
- `reports/r272_end_resources.json`（结束资源、回收站计数、最终哈希）
