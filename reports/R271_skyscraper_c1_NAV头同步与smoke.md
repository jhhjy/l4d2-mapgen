# R271 skyscraper_c1 NAV 头同步与正式 smoke

- 轮次：R271（2026-12-02，Asia/Shanghai）
- 目标图：`skyscraper_c1`
- 本轮性质：NAV 发布卫生 + 正式 smoke；不改几何、不编译、不跑 BOT
- 正式改动：1/15；其余 14 图未动；未做 15 图全量巡检

## 1. 前置

- `reports\.r88_autopilot.lock`：到轮不存在。
- 残留进程：无 `left4dead2` / `vbsp` / `vvis` / `vrad`。
- 开始可用内存：`5,210.0 MB / 16,010.8 MB`。
- 磁盘：C `133,559,746,560 B`（124.39 GB）、D `195,005,829,120 B`（181.61 GB）空闲。
- 启动前 `console.log`：`35,234 B`；未命中材质、模型、MapEntity、Engine Error、Leak、FATAL 类阻断模式，仅有既有 `Invalid counterterrorist spawnpoint` 与 R270 BOT 调试输出。

## 2. 基线

| 文件 | 字节 | SHA256 |
|---|---:|---|
| 工程 BSP `maps/campaign/skyscraper_c1.bsp` | 20,444,545 | `3B14CD9B605B0B7444871622722FC44D9191652950C246AA4592EA38210B7205` |
| 游戏 BSP `left4dead2/maps/skyscraper_c1.bsp` | 20,444,545 | 同上 |
| 游戏 NAV `left4dead2/maps/skyscraper_c1.nav` | 6,726,061 | `D0E2263253FDE493D33FF57DAC9D2C569847B01420BDB9F311C55D04C11ADA77` |
| 工程 NAV | 不存在 | — |

- NAV v16 头：`magic=0xFEEDFACE`、`version=16`、`subversion=0`、`header_bsp_size=25,638,724`。
- 头内 BSP 尺寸比当前正式 BSP 大约 5.19 MB，属于 R262 记录的 7 图 NAV 头债务之一。
- 当前主题没有战役 VPK；游戏按 loose BSP/NAV 读取，addons 中未发现 `skyscraper`/`city` 覆盖包。

## 3. 唯一正式改动

只改 NAV v16 头偏移 `12` 的 `bsp_size` 字段：

- 旧值：`25,638,724`
- 新值：`20,444,545`
- NAV 长度：`6,726,061 B`，不变。
- 逐字节复核：仅偏移 `12,13,14` 三个字节变化；其余 6,726,058 字节完全一致。
- 工程 NAV 由当前游戏 NAV 复制后写入，工程/游戏 NAV 同哈希：`B6E363445E8B63CDE1B8C03F51FA54C79DE5AE0471EF24A03909D5AE11F46704`。
- BSP 零字节改动，工程/游戏同哈希 `3B14CD9B...`；VMF、几何、实体未改。
- 审计 JSON：`reports/r271_skyscraper_c1_nav_sync.json`。

说明：这是“NAV 头尺寸同步”，不是重新生成 NAV；不能据此宣称全路径或 BOT 已验收。

## 4. 正式 smoke

第一次运行退出码 `7`、`map_line=false`，但截图已经是 `skyscraper_c1` 实际出生点；定位为测试器缺陷：`r144_launch_capture` 模块级 `MAP` 默认 `maze_c3`，R271 脚本未设置 `cap.MAP`。

修正 `cap.MAP = "skyscraper_c1"` 后重跑：

| 项 | 结果 |
|---|---|
| `map_line` | true |
| `loaded` | true |
| `bad` | `[]` |
| `Host_Changelevel` | 0 |
| `credits` | 0 |
| console | `8,549 B` |
| 截图 | `1280×720`、`1,514,800 B` |
| 游戏/编译进程 | 测试后无残留 |

- console 只出现 `Map: skyscraper_c1`；未命中 `nav file is outdated`、`Navigation file is missing`、`Error loading nav`、`CNavMesh::Load`、`Engine Error`、`Leak`、`FATAL`。
- 截图：`reports/r271_skyscraper_c1_smoke.png`；console：`reports/r271_skyscraper_c1_console.log`；结果：`reports/r271_skyscraper_c1_smoke.json`。
- 视觉内容：出生点消防栓、路锥、四人 HUD 可见；可作为“实际进图且 HUD/场景正常”的证据，不当作全图视觉验收。

## 5. BSP 内容与资源

- 实体：`1,123`
- 静态道具：`653`
- PVS：`3,168,927 B`
- HDR lighting：`5,229,188 B`
- 未编译，因此没有 VBSP/VVIS/VRAD 退出码、也没有 leak 日志；本轮不把 smoke 当作几何编译验证。

## 6. 备份与清理

- 改前备份：`D:\L4D2_Work\r271_skyscraper_c1_nav_20261202-101246`（VMF/BSP/游戏 BSP/游戏 NAV/console）。
- 可再生成的 `.prt/.log` 归档：`D:\L4D2_Work\r271_temp_archive_20261202-101724`。
- 临时 `.r271tmp`：工程与游戏 maps 目录均无残留。
- 结束可用内存：`5,534.5 MB / 16,010.8 MB`；C `133,622,734,848 B`、D `194,964,697,088 B` 空闲；无游戏/编译进程。

## 7. 回收站

- 清理前（PowerShell 文件计数）：C `3,725` 文件 / `1,440,978,595 B`；D `1,649` 文件 / `977,104,238 B`。
- `Clear-RecycleBin C/D` 两个后台作业均 20 秒超时停止。
- Shell COM 复核：`2,206` 项 / `2,417,439,474 B`，与清理前总量基本一致；**C/D 均未清空**，不虚报。

## 8. 判定与下一步

- `skyscraper_c1` 的“旧 NAV 头 / 旧 smoke”债务关闭：NAV 头已与当前 BSP 对齐，正式 smoke `loaded=true / bad=[]`。
- 仍未闭环：NAV 内容未重新生成、未做 BOT/战斗/完整通关；因此不能写“全路径通过”。
- 剩余 6 张 NAV 头债务：`island_c1/c2/c3`、`wheat_c1/c2/c3`（均在战役 VPK，需包重建，排发布卫生轮）。
- `metro_c1` PVS 仍欠“解压后是否全零”的核验；`skyscraper_c2` BOT 2/3 与 `nav_txt_ok=false` 仍在。
- next_action：R272 优先 `metro_c1` PVS 解压核验（只读），或 `skyscraper_c2` BOT 2/3 回归；不改 `skyscraper_c1` 几何。
- 信心指数：**8.5/10**（NAV 头、字节差、工程/游戏同哈希、smoke、截图、console 均为硬证据；未重生成 NAV、未 BOT/战斗、未编译、回收站未清空是扣分项）。
