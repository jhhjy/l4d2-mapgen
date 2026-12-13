# R256 maze_c3 低台 NAV 重建 + 3/3 BOT 回归

- 轮次时间：2026-12-01 17:15–17:40（Asia/Shanghai）
- 目标图：`maze_c3`
- 唯一正式改动：重建 `maze_c3.nav` 并同步 `maze_campaign.vpk`；正式 BSP / VMF / 几何 / 实体未改。
- 本轮结论：`nav_pass=true`、`bot_pass=true`、`pass=true`；3/3 BOT 站上低台/桥面；但西台仍有控制面缺口，不能宣称三座低台全部可走。

## 1. 欠账与目标

R250 已给 `maze_c3` 增加错位折返低台，正式 BSP 为 `15,805,799 B / 768A177D...`，但正式 NAV 仍是旧 `21,544 B / ECAD89...`，头 offset 12 为 `22,032,060`，与 BSP 大小不一致。R255 已验收 `maze_c2` 同类 NAV 重建并同步 VPK，因此 R256 按覆盖表选择 `maze_c3`，优先关闭“BSP 新、NAV 旧”的欠账。

R250 低台几何（只读复核，本轮未改）：

- 西台：`1696..1840 / 1468..1600 / z0..24`
- 中央桥：`1840..2000 / 1500..1580 / z0..12`
- 东台：`2000..2080 / 1490..1630 / z0..16`
- 西台北台阶：`1420..1436 z8`、`1436..1452 z16`、`1452..1468 z24`
- 东台北台阶：`1458..1474 z8`、`1474..1490 z16`
- 中央北台阶：`1484..1492 z6`、`1492..1500 z12`
- 14 个 `func_detail` brush；中央柱 `1825..2015 / 1825..2015 / z0..400`

正式基线（本轮开始前）：

- `maze_c3.bsp`：`15,805,799 B / 768A177D445FAE92EA3300B53EAD8B49C8CD7F75F8F52A420123CE49A7AE6175`
- `maze_c3.vmf` / `campaign/maze_c3.vmf`：`3,637,947 B / 65155557A795E6B3142141959C3B4A2646E17F3B2C509F0D7A5AD9A280BCE8D0`
- 旧 `maze_c3.nav`：`21,544 B / ECAD89...`，头 `22,032,060`
- 旧 `maze_campaign.vpk`：`77,326,898 B / D263FC5A...`
- 正式 BSP 结构：923 实体 / 243 静态道具（R250 只读审计 `entity_counts` 合计；BSP 哈希本轮未变）

## 2. 方法

先把工程与游戏副本备份到 `D:\L4D2_Work\r256_maze_c3_nav_20261201-171558`，约 `132,102,318 B`，含 project/campaign/game 三份 VMF/BSP/NAV、旧 `maze_campaign.vpk` 和 R255 参考脚本。

从 `maps/campaign/maze_c3.vmf` 复制出临时 `_r256_bot_probe.vmf`，只追加一个 `logic_script`（id 用未被占用的 `999999`，脚本 `r256_bot_probe`，origin `1920 1690 40`）。临时 VMF `3,638,073 B / FBE96E...`，正式 VMF 未动。

编译探针：

- VBSP exit 0；VVIS `-fast`；VRAD `-hdr -final`；全 exit 0。
- 探针 BSP：`14,227,196 B / 67AAF8...`，32,282 triangles。
- 补正式 `maze_c3` DCT `1,491,921 B / 79E835...` 后：`15,805,983 B / 87833F...`，只比正式 BSP 多 184 B。
- 探针 PAK 3 条：两张 cubemap + `stringtable_dictionary.dct`；正式 BSP 的 PAK 头为 offset `14,227,044`、length `1,578,755`、version `0`、four `0`。

探针加载后 `R256_SCRIPT_LOAD`、`R256_THINK_START`、`R256_NAVCOUNT n=0` 正常；F12 一次触发 `nav_generate;nav_save;sb_add`。最终生成 NAV `211,177 B`，`R256_NAVPATH_COUNT n=660`。探针 NAV 头为 `15,805,983`；正式 NAV 用 `struct.pack_into("<I", bytes, 12, 15,805,799)` 对齐到正式 BSP 大小，NAV 主体字节不变。

## 3. BOT 取证

BOT 测试经历多次机位/链路调整，失败记录保留在 state 与审计里：

1. 主机 `(1920,1690,40)` 朝北：3/3 上低台，但视线被中央柱挡住，截图不能当视觉证据；保存为 pass1。
2. 主机 `(1920,1180,100)` 朝北：BOT 无需跨台，0/3 留地面，正式 NAV 未覆盖。
3. 主机 `(1920,1690,40)` 朝南：1.25 秒触发 `Host_Changelevel` 并载入 `Map: credits`，正式 NAV 未覆盖。
4. 主机 `(1768,1580,24)` 西台顶面：1/3 上低台，正式 NAV 未覆盖。
5. 主机 `(1920,1540,12)` 中央低桥：0/3 上低台，正式 NAV 未覆盖。
6. 最终：主机回到 `(1920,1690,40)` 朝南（`QAngle(10,270,0)`），在临时探针内执行 `EntFire("maze_exit_cmd","Kill")` 移除该 `point_servercommand`；3/3 上低台，`Map: _r256_bot_probe` 两次、`credits` 0、`Host_Changelevel` 1 次但为同图重载；`pass=true`。

最终 BOT 采样：55 个/每 BOT，最终时间 `t=53.25`。

- BOT1：`(1871.90, 1517.95, 12.0313)`，中央桥，`on_deck=true`，42/55 台面采样
- BOT2：`(1919.31, 1524.06, 12.0313)`，中央桥，`on_deck=true`，42/55 台面采样
- BOT3：`(2070.00, 1558.97, 16.0313)`，东台，`on_deck=true`，42/55 台面采样
- 主机：`(1920, 1690, 40)`

关键澄清：`EntFire("maze_exit_cmd","Kill")` 只存在于临时探针，用于阻断测试机的换关链路；正式地图不写、不删 `maze_exit_cmd`，也不改 `trigger_changelevel`。这不是正式修复。

## 4. NAV 诊断

- `R256_NAVPATH_COUNT n=660`
- `ground_to_westdeck`：`ok=true count=2`
- `ground_to_eastdeck`：`ok=true count=3`
- `ground_to_centerbridge`：`ok=true count=2`
- `west_step2`、`west_step3` 单点查询：`null`
- `westdeck_control count=0`
- `eastdeck_control count=1`

结论：地面到三座低台的路径查询存在，但西台控制面仍为 0，西台踏步单点无面。3/3 BOT 实际落在中央桥与东台，不能据此写成“西台也已可走”。下一轮若要收口西台，应单独做西台 NAV 面/踏步连接，而不是只补头。

## 5. 正式结果与 VPK

正式 `maze_c3.nav`：`211,177 B / 43FFF28092FD45D69676EB8F19CC1323DBD226BCC4F67D5A011DA4780018DE77`，头 `15,805,799`。

游戏副本：

- `left4dead2/maps/maze_c3.bsp` 与正式同哈希 `768A...`，未变。
- `left4dead2/maps/maze_c3.nav` 与正式同哈希 `43FF...`。

中间 pass1 NAV `211,222 B / CBAE0404...` 已被最终 `43FF...` 取代，不再作为正式 NAV。

VPK：

- 旧包 `77,326,898 B / D263FC5A...`
- 新包 `77,516,531 B / CF6B51B0...`
- 191 条，`changed` 仅 `maps/maze_c3.nav`
- 包内 c3 BSP `15,805,799 B / 768A...` 与正式一致且未变
- 包内 c2 BSP `14,288,433 B`、maze_alone BSP `11,364,143 B` 未变
- 游戏 `addons` 仍无 `maze_campaign.vpk`，运行时读 loose
- 审计 `r256_maze_c3_vpk_audit.json` `pass=true`

## 6. 资源与清理

- 起始可用内存 `6,727 / 16,011 MB`；收尾 `6,645 / 16,011 MB`
- 无 `left4dead2 / vbsp / vvis / vrad` 残留；一次只启动一个游戏实例，一次只编译一张图
- `D:\L4D2_Work\r256_vpk_stage` `155,026,831 B` 已删
- 探针 BSP/NAV/PRT/log 归档至 `D:\L4D2_Work\r256_probe_archive`，合计 `16,722,073 B`；`maps/_r256_bot_probe.vmf` 与 R256 脚本保留
- 5 个失败/中间测试备份已删；保留最终 `reports/r256_bot_backup_20261201-173136`
- 回收站：C 盘清理前 `1,717` 项 / 约 `2,584,530,740 B`，D 盘 `1` 项 / 0 B；`Clear-RecycleBin C/D` 约 140 秒未返回，已停止，未确认清空，不宣称“已清空”
- 未改账号配置；未删除用户文件；未下载无授权素材；未使用抖音内容

## 7. 结论与下一步

- R256 关闭了 `maze_c3` “BSP 新、NAV 旧”的直接欠账；NAV 头、BSP 哈希、VPK 单条变更均有硬证据。
- BOT 3/3 上台，但 2 人在中央桥、1 人在东台；西台控制面 `0`，仍是最弱残留。
- 下一步优先 `skyscraper_c2` NAV 重建：旧 NAV `3,604,582 B / 8288...`，头 `29,321,868`，正式 BSP `30,585,153 B`，头不匹配，且未做 BOT 回归。
- 之后回到 `maze_alone` 楼梯井第三方案（手工 NAV 面或世界 brush 连续坡道；不再重复 `srctools` 整图导出与 `nav_mark_walkable` 增量两次失败路径）。
- R262 前完成一次 15 图全量只读巡检；R247 的 89/90 旧结论仍有效，不能提前写 90/90。
- 用户尚未验收 R222–R256；最终 GitHub 源码仓库归并方式仍未定。

## 8. 数据来源

- `reports/r256_maze_c3_bot_audit.json`
- `reports/r256_maze_c3_vpk_audit.json`
- `reports/r256_maze_c3_bot_console.log`（26,824 B）
- `reports/r256_bot_manifest.json`
- `reports/r256_probe_pak.json`
- `reports/r256_probe_compile.log`
- `reports/r250_maze_c3_geometry_audit.json`（923 实体 / 243 `prop_static`）
- `reports/r256_maze_c3_bot_30s.png`、`r256_maze_c3_bot_75s.png`（1280×720，最终证据）
- 备份：`D:\L4D2_Work\r256_maze_c3_nav_20261201-171558`
- NAV 参考（沿用 R254/R255，本轮未新增检索）：
  - `https://developer.valvesoftware.com/wiki/Zh/Nav_Mesh_Editing`
  - `https://developer.valvesoftware.com/wiki/Nav_Mesh/Console_commands/en`
  - `https://developer.valvesoftware.com/wiki/Navigation_Mesh_Commands`
  - `https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes`

信心指数：8/10（NAV 头、BSP 哈希、VPK 单条变更、3/3 BOT 均有硬证据；扣分项是西台控制面 0、无完整通关/换关回归）。
