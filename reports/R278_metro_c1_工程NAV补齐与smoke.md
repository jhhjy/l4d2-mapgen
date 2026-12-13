# R278 `metro_c1` 工程 NAV 补齐与正式 smoke

- 日期：2026-12-02 13:33–13:37（Asia/Shanghai）
- 目标图：`metro_c1`（本轮唯一点名图）
- 轮次性质：交付链补齐 + 正式 smoke；未改 VMF/BSP/VPK，未编译，未重生成 NAV
- 结论：工程侧缺失的 `maps/campaign/metro_c1.nav` 已由游戏侧同哈希 NAV 字节级补齐；`metro_c1` 正式 smoke `loaded=true`、无阻断错误。

## 1. 前置检查

| 项目 | 结果 | 来源 |
|---|---|---|
| 锁文件 `reports\.r88_autopilot.lock` | 不存在 | `Test-Path` |
| 残留 `left4dead2/vbsp/vvis/vrad` | 无 | `Get-Process` |
| 开始可用内存 | 5,863.9 / 16,010.8 MB | `Win32_OperatingSystem` |
| 开始 C 盘空闲 | 124.90 GB | `Get-PSDrive C` |
| 开始 D 盘空闲 | 181.63 GB | `Get-PSDrive D` |
| 旧 `console.log` | 6,266 B / 2026-12-02 13:22:04，`PRE_BAD=[]` | `r278_pre_console.log`、smoke JSON |

旧 console 只有已知噪声（`Unable to access ChromeHTMLController`、`Invalid counterterrorist spawnpoint`、`SCRIPT PERF WARNING`），无阻断错误。

## 2. NAV 头与 BSP 对齐审计

| 对象 | 大小 | SHA256 | 关键字段 |
|---|---:|---|---|
| 工程 `maps/campaign/metro_c1.bsp` | 14,020,877 B | `7400E52CD287375212ECB60223463229F2056AEE4170929D1CB96398B0C6C6DC` | 与游戏 BSP 同哈希 |
| 游戏 `left4dead2/maps/metro_c1.bsp` | 14,020,877 B | 同上 | — |
| 游戏 `left4dead2/maps/metro_c1.nav` | 3,603,919 B | `3DEDD622A412863A938AA038955E5E41FD3F18B02EF42C9A1B4344241811237C` | 头 u32：`0xFEEDFACE / 16 / 14 / 14,020,877 / 0x01000001` |
| 工程 `maps/campaign/metro_c1.nav`（改前） | — | — | **缺失** |
| 工程 `maps/campaign/metro_c1.nav`（改后） | 3,603,919 B | `3DEDD622...` | 与游戏 NAV 同哈希 |

判读：

- NAV 头偏移 +12 的 `bsp_size` 精确等于当前 BSP 的 14,020,877 B，`header_matches_bsp=true`；
- 工程与游戏 BSP 同哈希，工程缺的只是 NAV 副本，不存在“NAV 过期”；
- 未调用 `nav_generate`/`nav_analyze`，导航区域、连接、ladder 等数据字节未改。

来源：`reports/r278_metro_c1_nav_audit.json`；基线对比 `reports/r272_metro_c1_pvs_check.json`（R272 时 `project_nav.exists=false`、`same_nav_hash=false`）。

## 3. 本轮改动

- 把游戏侧 `metro_c1.nav` 字节级复制到 `C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c1.nav`；
- 不修改任何字节、不改文件名、不重打包；先写 `.r278tmp` 再替换，避免半写；
- 改前备份：`D:\L4D2_Work\R278_metro_c1_nav_sync_20261202-133352\game_metro_c1.nav`（3,603,919 B）与 `project_metro_c1.bsp`（14,020,877 B）。

复制后工程/游戏 NAV 同哈希 `3DEDD622A412863A938AA038955E5E41FD3F18B02EF42C9A1B4344241811237C`，BSP 仍为 `7400E52C...`，未变。

## 4. 打包核查（只读）

`maps\_pack_metro.vpk`：

- 2,243,590 B / 5 条目：`addoninfo.txt` 100 B、`maps/metro_c1.bsp` 743,116 B、`maps/metro_c2.bsp` 744,864 B、`maps/metro_c3.bsp` 754,832 B、`missions/metro_campaign.txt` 494 B；
- 三个 BSP 均**不等于**工程正式 BSP（14,020,877 / 25,327,605 / 24,619,267 B），是旧壳版本；
- 无任何 `.nav` 条目；
- 游戏 `left4dead2\addons` 无 metro VPK，`left4dead2\maps\_pack_metro.vpk` 不存在，该包未安装。

判定：`_pack_metro.vpk` 是历史壳包，不是正式交付包；本轮不重打包、不删除，只在文档与 state 中标注，防止误用。

来源：`reports/r278_metro_pack_check.json`、`reports/r278_metro_pack_entries.json`。

## 5. 正式 smoke

启动参数：`-novid -console -condebug -windowed -w 1280 -h 720 -nogameoverlay +cl_showpos 1 +map metro_c1`；单实例，未切菜单，未键控。

| 指标 | 结果 |
|---|---|
| `map_line` | true（console 出现 `Map: metro_c1`） |
| `loaded` | true |
| `bad` | `[]`（无材质/模型/NAV/字符串表/FATAL 命中） |
| `host_changelevel` | 0 |
| `credits` | 0 |
| console 大小 | 7,096 B（与 R272 smoke 的 7,096 B 完全一致） |
| 截图 | `reports/r278_metro_c1_smoke.png`，1280×720，1,461,385 B |
| HUD | Ellis / Rochelle / Coach 三名 BOT 在队；console `Players: 1 (0 bots)` 是生成前统计，不作为 BOT 数证据 |

结论：NAV 补齐后 `metro_c1` 正常进图，无 NAV 缺失/过期报错；这是一次回归 smoke，不代表 NAV 重建、BOT 走行、战斗或换关验收。

来源：`reports/r278_metro_c1_smoke.json`、`reports/r278_metro_c1_console.log`、`reports/r278_metro_c1_smoke.png`。

## 6. 未验证与边界

- 未查询 NAV 区域数/连通性（本轮没有 `NavMesh` 探针）；
- 未跑 BOT 走行、战斗、换关；
- 工程 NAV 是“副本补齐”，不是从 VMF 重新生成；如果后续改 `metro_c1` 几何，必须重新生成并回填 header；
- `metro_c2`、`metro_c3` 的工程 `maps/campaign/*.nav` 仍缺失，本轮只补 `metro_c1`，不声称三图都已收口。

## 7. 资源与回收站

| 项目 | 开始 | 结束 |
|---|---|---|
| 可用内存 | 5,863.9 / 16,010.8 MB | 5,553.3 / 16,010.8 MB |
| C 盘空闲 | 124.90 GB | 125.02 GB |
| D 盘空闲 | 181.63 GB | 181.61 GB |
| 游戏/编译进程 | 无 | 无 |
| 锁 | 无 | 无 |

回收站：

- 清空前：C 937 文件 / 248,001 B；D 102 文件 / 24,881 B；合计 1,039 文件 / 272,882 B；
- `Clear-RecycleBin -DriveLetter C,D -Force` 作业状态 `Completed`，复核计数不变；
- 残留构成：C 933 个 `$I` 元数据 + 3 个 `$R` + 1 个其他；D 100 个 `$I` + 1 个 `$R` + 1 个其他；合计 1,033 个 `$I`；
- 判定：**未完全清空**，不写“已清空”。

## 8. 证据清单

- `reports/r278_metro_c1_nav_audit.json`（NAV 头/BSP 对齐/复制结果）
- `reports/r278_metro_c1_smoke.json`（smoke 结果）
- `reports/r278_metro_c1_console.log`（smoke console）
- `reports/r278_metro_c1_smoke.png`（1280×720 截图）
- `reports/r278_metro_pack_check.json`、`r278_metro_pack_entries.json`（`_pack_metro.vpk` 只读核查）
- `reports/r278_pre_console.log`（启动前 console）
- `tool/r278_nav_audit.py`、`tool/r278_metro_c1_smoke.py`、`tool/r278_pack_check.py`、`tool/r278_pack_entries.py`（均带中文注释）

## 9. 下一步

- 首选：`skyscraper_c2` 换直接只读 NAV 查询（或受控 `nav_analyze` 路线），关闭 `nav_txt_ok=false` 连续 2 次的 NAV 验证欠账；
- 备选：`metro_c2` 工程 NAV 补齐（同类交付链欠账，换图执行）；`metro_c3` 排后；
- `maze_c3` 西台 BOT 暂停，等确定性走行方法。

## 10. 信心指数

**8.5 / 10**：NAV 头/BSP 尺寸、工程/游戏同哈希、smoke `loaded=true`/`bad=[]`/截图是硬证据；扣分项是未做 NAV 区域连通查询、未跑 BOT/战斗/换关，以及回收站未完全清空。
