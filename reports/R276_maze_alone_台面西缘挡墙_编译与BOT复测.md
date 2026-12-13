# R276 `maze_alone` 台面西缘挡墙：单变量几何 + 单图编译 + NAV 重建 + BOT 复测

- 时间：2026-12-02 12:22–13:00（Asia/Shanghai）
- 目标图：`maze_alone`（本轮唯一改动的正式地图）
- 结论一句话：西缘挡墙把 R275 的“上台后 2/3 跌落 z0”消掉了（上台的 2 名 BOT 全程停在 z192），但本轮 deck 局只有 2/3 上台，`pass=false`；同一张图同类失败已累计 2 次，下一轮换图。

## 1. 改动（只加 1 个 world solid）

R276 只读审计（`reports/r276_deck_edge_audit.json`）确认：台面是 `x2110..2174 / y1792..2048 / z180..192` 的 64 宽走道，东侧有栏杆（5910/5903 + 5 根立柱），**西侧 x2110 完全开放**，关注盒内 `clip_like=0`、`rail_props=0`。

本轮只加一个 brush：

| 项 | 值 |
| --- | --- |
| solid id | 7000（side 7001–7006，全局无冲突） |
| bbox | `x2108..2116 / y1792..2048 / z192..248`（8 厚、56 高、256 长） |
| 材质 | `metal/metalwall003a`（与台面下方既有墙板 5798/5805/5812 同材质，视觉上像墙板向上延续） |
| 做法 | 字节级插入到模板 solid 5805 之后，**不调用 VMF.save**，不删不改任何既有 brush/实体 |

字节审计（`reports/r276_parapet_insert.json`）：

- 改前：1,877,283 B / `A6505289AF6AD4D8B3A7E2EC87B70531120689C96BA0D43DD7DFB4C838E9F216`
- 改后：1,878,825 B / `9326A433CDEA510E8C06E4293674423E25723D2AD2216B7BDCDE56F41EE19F8F`
- 增量：+1,542 B；CRLF 85,575 → 85,645，LF-only 始终 0
- 校验：srctools 解析 solid 数 829 → 830，新 solid bbox 回读与写入一致，模板 solid 5805 仍在

## 2. 编译

| 阶段 | 结果 |
| --- | --- |
| vbsp | 退出码 0，1.1 s |
| vvis 完整 | 跑到 PortalFlow pass 5 / 947 s 仍未完（1719 clusters、5609 portals），主动中断，**未采用** |
| vvis -fast | 退出码 0，0.5 s |
| vrad -both | 退出码 0，32.4 s |
| 日志 | 无 leak / ERROR / FATAL；总计 34.0 s |

产物：BSP **16,145,280 B / `72F1EEE4A1EFDECE0FD1D7EE384A50F07900BBB017646896987899999700B68D`**，实体 424（未变）。

**副作用（如实记录）**：vrad 重焙把 HDR 光照真正烘进去了（旧 BSP 的 HDR lump 与 LDR 等长 2,825,408 B，新 BSP HDR 8,010,748 B），BSP 由 10.82 MB 涨到 16.15 MB；这不是挡墙本身带来的，是整图重焙的代价。

## 3. NAV 重建（换了方法）

第一次用“波浪键 + 键入 nav_generate”的控制台注入法，180 s 内 nav 未落盘，console 只有 `The nav mesh needs a full nav_analyze`，判为按键没进控制台（`reports/r276_navgen.log`）。

按协议“同类失败换方法”，改用 `build_maze_alone.ps1` 里已验证的 **F10 绑定法**：cfg `bind F10 "nav_generate"` → 等 `MAZE_SPAWN_START` → 注入 F10。

- 结果：41.2 s、F10 1 次成功，console 出现 `Navigation map '...maze_alone.nav' saved.`
- NAV：**310,795 B / `6EAF69A5E23AF359ED4CDE398EEF9256B1A82073427A8922984E0F6D42C37147`**
- 头部：nav_generate 写的是“加载时 BSP 长度”14,653,404，随后引擎把 stringtable 字典写进 BSP（16,145,280）；已按最终大小回填 `bsp_size`（`reports/r276_nav_header.json`），工程与游戏同哈希
- 游戏侧 BSP 同时取回（含 DCT 1,491,748 B），避免 `missing stringtable dictionary`

## 4. BOT 复测（deck 目标，`IsPlayerABot` + 显式 `CommandABot`）

测试器：`tool/r276_maze_alone_bot.py`（从 R275 克隆，只改输出名）；探针：`_r275_bot_probe`（名字沿用，避免改漏硬编码）。

- `test_valid=true`、`console_bad_pre=[]`、`console_bad_post=[]`、`formal_unchanged=true`
- `host_decision: lsh_bot=false human=true host_bot=false`，`host_in_survivors=false`（本地玩家旁观）
- **`bots_reached_deck=2/3`，`pass=false`，`failure_class=stopped_on_or_after_ramp`**

| BOT | 到台面 | 末点 (x,y,z) | 到台面后是否跌落 |
| --- | --- | --- | --- |
| 1 | 是 | 2132.03, 1930.06, **192.03** | 否（area 467 后无 z<100 采样） |
| 2 | 否（最高 z109.87） | 1888.93, 1383.09, 0.03 | —（没上去，走了另一条路后回地面） |
| 3 | 是 | 2135.91, 1879.02, **192.03** | 否（2134/467 之间往返，始终 z192） |

**与 R275 的对照（同一测试器、同一目标点）**

- R275：3/3 上台，但 2/3 从西缘跌落（BOT3 `(2127.7,1925.9,192)→(2090.3,1938.6,180)→(2030.6,1929.2,130.7)→(2037.2,2000.6,0)`）
- R276：2/3 上台，上台的 2 名全程 x≥2132、z=192.03，**没有再出现西缘跌落**
- 判定：挡墙对“上台后跌落”这一失败模式有效；但 deck 到达率 2/3 仍不达标，BOT2 的失败与挡墙无关（它根本没走到台面）

截图（1280×720）：`reports/R276_maze_alone_bot_deck_c.png`（1,408,490 B / `A807DB3E...`，末帧 BOT 站在 z192 台面）、`R276_maze_alone_bot_ramp_b.png`（1,383,795 B / `0DED6D6D...`）、`R276_maze_alone_bot_low_a.png`。

**没做到的证据**：原计划再做一组“同机位近景前后对照”，用 noclip + setpos 固定机位拍挡墙，但本机出生流程会把玩家拉回出生点/抬到 z292，两次尝试都没拿到可用的固定机位，已删除废图，**不把这两张当证据**。

## 5. 资源与清理

- 可用内存：开始 5,656.4 MB → 结束 5,867.4 MB（总 16,010.8 MB）
- 磁盘：C 124.05 GB / D 180.95 GB 空闲
- 进程：无 `left4dead2/vbsp/vvis/vrad`；锁 `reports\.r88_autopilot.lock` 不存在（本轮未建锁，按只读检查→单任务执行）
- 清理：删 `maps\maze_alone.prt/.log/.vvis.out.txt/.vvis.err.txt`；探针归档 `D:\L4D2_Work\r276_probe_archive_20261202-125309`；游戏侧旧 nav 备份移入同目录
- 备份：`D:\L4D2_Work\R276_maze_alone_deckwall_20261202-122305`（VMF/BSP/NAV + 游戏 BSP/NAV）、`D:\L4D2_Work\R276_bot_backup_20261202-124900`
- 回收站：2,398 项 / 2,897,989,724 B；`Clear-RecycleBin C/D` 60 秒超时，前后不变，**未清空**（`reports/r276_end_resources.json`）

## 6. 债务与下一步

1. **PVS 是 -fast**：本轮为了在合理时间出图用了 `vvis -fast`，PVS 保守；正式发布前需要离线跑一次完整 vvis（`maps\maze_alone.prt` 已删，重跑 vbsp 会重建）。
2. **HDR 重焙**：BSP 体积 10.82 → 16.15 MB；若确认旧图是 LDR-only 口径，需要决定是否统一。
3. `maze_campaign.vpk` 仍未同步；`metro_c1` 工程 NAV 缺失；`island_c1/c2/c3`、`wheat_c1/c2/c3` 6 张 NAV 头仍在战役 VPK；整体发布 0/15。
4. **下一轮换图**：`maze_alone` 的同类失败已累计 2 次（R275 ramp 局 1/3、R276 deck 局 2/3），按协议不再原地连做，改去 `maze_c3` 西台（fail_count=2）或 `metro_c1` 工程 NAV。

## 7. 证据清单

- `reports/r276_deck_edge_audit.json`、`tool/r276_deck_edge_audit.py`（只读几何）
- `reports/r276_parapet_insert.json`、`tool/r276_add_parapet.py`（字节级插入 + 回读校验）
- `reports/r276_compile_fast.log`、`reports/r276_compile.log`（完整 vvis 中断记录）
- `reports/r276_navgen.log`（控制台键入法失败）、`reports/r276_navgen_f10.log`、`reports/r276_navgen_f10.json`（F10 法成功）
- `reports/r276_nav_header.json`、`tool/r276_fix_nav_header.py`
- `reports/R276_maze_alone_bot_audit.json`、`R276_bot_manifest.json`、`R276_maze_alone_bot_console.log`、`reports/r276_bot_deck.log`
- `reports/r276_end_resources.json`
