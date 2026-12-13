# R279 `skyscraper_c2` NAV 只读查询与 `nav_txt` 判据退役

- 日期：2026-12-02 14:10–14:20（Asia/Shanghai）
- 目标图：`skyscraper_c2`（本轮唯一点名图）
- 轮次性质：只读 NAV 验证；未改 VMF/BSP/NAV，未编译，未起 BOT
- 结论：`nav_api_ok=true`；三个 BOT 台面终点均精确命中 NAV 面 10688，地面到检修台/上层沿 6/6 路径可建；`nav_txt_ok=false` 属 F9 `nav_analyze` 文本判据问题，正式退役，不再作为阻塞。

## 1. 前置检查

| 项目 | 结果 | 来源 |
|---|---|---|
| 锁文件 | 不存在 | `Test-Path` |
| 残留 `left4dead2/vbsp/vvis/vrad` | 无 | `Get-Process` |
| 开始可用内存 | 6,345.4 / 16,010.8 MB | `Win32_OperatingSystem` |
| 开始 C / D 空闲 | 124.63 GB / 181.61 GB | `Get-PSDrive` |
| 旧 console | 7,096 B，`PRE_BAD=[]` | `R279_navquery.json`、`console_pre.log` |

旧 console 只有已知噪声（`Unable to access ChromeHTMLController`、`Invalid counterterrorist spawnpoint`、`SCRIPT PERF WARNING`），无阻断错误。

## 2. 为什么 `nav_txt_ok=false`

R273 的测试器 `r257_bot_retest.py` 在 BOT 到达后按 F9 执行：

```
bind F9 "echo R257_ANALYZE_KEY;sv_cheats 1;nav_analyze"
```

然后轮询 `left4dead2/maps/_r257_bot_probe_nav.txt` 是否大于 1,000 B：

- R265：`nav_txt_ok=false`、`nav_txt_bytes=0`；
- R273：`nav_txt_ok=false`、`nav_txt_bytes=0`，但 `bot_pass=true`、`bots_on_deck=3`、`bots_on_top=3`。

判读：F9 路径没有生成文本文件，属于按键/判据问题；它不能证明 NAV 缺失。R279 改用 VScript `NavMesh` API 直接查询，不再依赖 F9。

## 3. 探针与查询方法

- 从正式 `maps/campaign/skyscraper_c2.bsp` 复制探针 `_R279_c2_navprobe.bsp`，只追加一个 `logic_script`：
  - `vscripts=r279_navprobe`，`origin=-3095 -320 400`；
  - 实体 1155→1156，DCT 1,491,159 B 保留，PAK 4 条目不变。
- 从正式 `maps/campaign/skyscraper_c2.nav` 复制探针 NAV，只把 v16 头偏移 12 的 `bsp_size` 从 30,763,309 改成探针 BSP 的 30,676,628；仅偏移 12/13/14 三个字节变化。
- 启动单实例 1280×720，`+map _R279_c2_navprobe coop`；脚本加载后一次性查询，不移动 BOT、不按键、不切菜单。

探针文件：

| 对象 | 大小 | SHA256 |
|---|---:|---|
| 探针 BSP | 30,676,628 B | `6917D33C25980CE334F73100C8952C6637E7E872E62B9F5D7ADF043D627BF2D4` |
| 探针 NAV | 3,593,603 B | `49348443236AD2D4B7CF23172A8B60C15F13452A6C621CF6692DFF380C17211D` |
| 正式 BSP（只读） | 30,763,309 B | `8E693051BF3FD85E8021F3DD02B16E6A858732D399A6384F6847C33845152DE2` |
| 正式 NAV（只读） | 3,593,603 B | `00A12185323BDEBBE2DF509A0A66EBCBEFD3C9CE4B8F17B355E2E4379392A59F` |

来源：`reports/r279_probe_bsp.json`、`reports/r279_probe_nav.json`。

## 4. 查询结果

`R279Q_NAVCOUNT n=3386`。

| 点位 | 来源 | 精确命中 | NAV 面 id | 面中心 |
|---|---|---:|---:|---|
| `spawn_room` (-2784,-208,439) | 检修房相机附近 | false（最近面） | 283 | -2887.5,-212.5,376.031 |
| `ground` (-2822.32,-146.314,376.031) | R273 旧 BOT0 停点 | true | 283 | -2887.5,-212.5,376.031 |
| `deck_bot1` (-3079.64,-250.472,400.031) | R273 BOT1 终点 | true | 3092 | -3087.5,-262.5,406.156 |
| `deck_bot0` (-3097.97,-319.289,400.031) | R273 BOT0 终点 | true | 10688 | -3098,-285.5,400.031 |
| `deck_bot2` (-3095.53,-286.621,400.031) | R273 BOT2 终点 | true | 10688 | -3098,-285.5,400.031 |
| `target` (-3095,-290,400) | R273 台面目标 | true | 10688 | -3098,-285.5,400.031 |
| `upper_z412` (-3100,-300,412.281) | z412 上层沿 | true | 3091 | -3112.5,-312.5,406.156 |

路径（`NavMesh.GetNavAreasFromBuildPath`，只读，不移动实体）：

| 路径 | ok | 节点数 |
|---|---:|---:|
| `spawn_to_ground` | true | 0（同一面 283） |
| `ground_to_deck_bot1` | true | 4 |
| `ground_to_deck_bot0` | true | 3 |
| `ground_to_deck_bot2` | true | 3 |
| `ground_to_target` | true | 3 |
| `ground_to_upper_z412` | true | 7 |

判读：

- 三个 BOT 终点全部精确命中 NAV 面，台面不再是“无 nav 面”；
- 地面 283 到三个台面点、到目标、到 z412 上层沿都是 `ok=true`；
- `nav_api_ok=true`，`deck_points_on_nav=3/3`，`paths_ok=6/6`。

来源：`reports/R279_navquery.json`、`reports/r279_nav_api_verdict.json`。

## 5. 与 R273 旧记录的关系

R273 报告称“台面本身没有独立 NAV 面（上台后 `GetNavArea` 返回 null）”，当时 `R273_BOTPATH` 对 BOT0/BOT2 显示 `area=-1`。本轮在同一份正式 NAV 上查询，三个终点都精确命中 area 10688，R273 的 null **未复现**。

保守判读：这是 R273 查询时点/点位或 BOT 站立姿态导致的读数差异，不足以判定 R273 记录错误；本轮以可复现的只读 API 结果为准，同时保留 R273 原始 JSON/console 不改写。BOT 3/3 的结论仍引用 R273，不在本轮重跑。

## 6. 正式文件未变

| 文件 | 大小 | SHA256（改前=改后） |
|---|---:|---|
| `maps/campaign/skyscraper_c2.bsp` | 30,763,309 B | `8E693051BF3FD85E8021F3DD02B16E6A858732D399A6384F6847C33845152DE2` |
| 游戏 `left4dead2/maps/skyscraper_c2.bsp` | 30,763,309 B | 同上 |
| `maps/campaign/skyscraper_c2.nav` | 3,593,603 B | `00A12185323BDEBBE2DF509A0A66EBCBEFD3C9CE4B8F17B355E2E4379392A59F` |
| 游戏 `left4dead2/maps/skyscraper_c2.nav` | 3,593,603 B | 同上 |
| `maps/campaign/skyscraper_c2.vmf` | 5,437,011 B | `2E24033C3DB20DA8EE2BDDC3C3CC47348726481CC7127202CBA219D1634CBBFB` |

`R279_navquery.json` 的 `formal_unchanged=true`；游戏/工程 BSP、NAV 四份同哈希。

## 7. 资源与回收站

| 项目 | 开始 | 结束 |
|---|---|---|
| 可用内存 | 6,345.4 / 16,010.8 MB | 5,762.5 / 16,010.8 MB |
| C 盘空闲 | 124.63 GB | 124.52 GB |
| D 盘空闲 | 181.61 GB | 181.48 GB |
| 游戏/编译进程 | 无 | 无 |
| 锁 | 无 | 无 |

回收站：

- 清空前：C 947 文件 / 65,291,903 B；D 112 文件 / 34,306,644 B；合计 1,059 文件 / 99,598,547 B；
- `Clear-RecycleBin -DriveLetter C,D -Force` 作业 `Completed`，复核计数不变；
- 残留构成：C 938 个 `$I` + 8 个 `$R`，D 105 个 `$I` + 6 个 `$R`；合计 1,043 个 `$I`、14 个 `$R`；
- 判定：**未完全清空**，不虚报。

## 8. 证据

- `reports/R279_navquery.json`（查询原始行、`formal_unchanged=true`）
- `reports/r279_nav_api_verdict.json`（`nav_api_ok=true`、3/3、6/6、`nav_txt_retired=true`）
- `reports/R279_navquery_console.log`（6,903 B，`NO_BAD_HITS`）
- `reports/r279_probe_bsp.json`、`reports/r279_probe_nav.json`（探针字节级审计）
- `reports/r279_end_resources.json`（资源/回收站）
- `tool/r279_make_probe_bsp.py`、`r279_make_probe_nav.py`、`r279_navprobe.nut`、`r279_navquery_run.py`、`r279_nav_api_verdict.py`（均带中文注释）
- 备份：`D:\L4D2_Work\R279_skyscraper_c2_navquery_20261202-141020`（正式 BSP/NAV/VMF、游戏 BSP/NAV、console）、`R279_navquery_20261202-141112`（探针 BSP/NAV/NUT、console_pre）

## 9. 下一步

- R280 首选 `maze_alone` BOT 2/3（R276 遗留）：先只读核查 BOT2 起点、host 判定与 `CommandABot` 返回，不先加几何；这是换方法，不是重复挡墙。
- 备选 `metro_c2` 工程 NAV 补齐（`maps/campaign/metro_c2.nav` 仍缺），`metro_c3` 排后。
- `skyscraper_c2` 的 NAV 债务已关闭；残余是正式 smoke、战斗、换关与人类验收，不再用 `nav_txt_ok` 阻塞。

## 10. 信心指数

**9.0 / 10**：NAV 区域数、7 个点位、6 条路径、探针/正式哈希、console 无阻断都是可复现硬证据；扣分项是未重跑 BOT（沿用 R273 3/3）、未做战斗/换关/正式 smoke，以及回收站未完全清空。
