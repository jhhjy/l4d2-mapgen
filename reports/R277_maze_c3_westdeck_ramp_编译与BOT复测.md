# R277 `maze_c3` 西台北侧台阶改连续坡道（2026-12-02 13:10–13:45）

## 结论先行

- 本轮点名 `maze_c3`，只做 1 个正式地图改动：把西台北侧三级台阶（solid 1000008/1000015/1000022）替换为 1 个 26.565° 连续坡道 `func_detail`（`r277_westdeck_ramp`）。
- 单图编译通过，NAV 已重建并回填 header，工程/游戏 BSP+NAV 同哈希，VPK 已重打包且包内条目与 loose 一致。
- **BOT 回归 0/3 上台、`on_ramp_samples=0`，不能写“坡道已修复”**。只读 NAV 查询证明坡道确有 nav 面（250↔420↔223 相邻连通），因此本轮结论定为“几何与 NAV 已就位，BOT 行为未验证”，不夸大。

## 1. 前置检查

| 项 | 结果 |
|---|---|
| `reports\.r88_autopilot.lock` | 不存在 |
| 残留 `left4dead2/vbsp/vvis/vrad` | 无 |
| 可用内存 | 4,843.8 / 16,010.8 MB |
| C / D 空闲 | 123.71 GB / 180.95 GB |
| `console.log` | 6,141 B / 12:56:54，仅 `Unable to access ChromeHTMLController`、`Invalid counterterrorist spawnpoint` 已知噪声 |

## 2. 只读几何审计

`tool/r277_westdeck_audit.py` 按花括号层级解析全部 solid（首版正则因 VMF 为 CRLF + 顶层 `\tsolid` 失败，改为内存归一化 CRLF 后成功）：

| solid | bbox | 说明 |
|---|---|---|
| 1000008 | `1696 1420 0 → 1840 1436 8` | 台阶 1，顶面 `metal/metalgrate004a` |
| 1000015 | `1696 1436 0 → 1840 1452 16` | 台阶 2 |
| 1000022 | `1696 1452 0 → 1840 1468 24` | 台阶 3 |
| 西台本体 | `1696 1468 0 → 1840 1600 24` | 目标台面 |

`tool/r277_locate_steps.py` 定位三块连续字节区间 `2710679..2715542`（4,863 B），块间只隔单个 LF。

## 3. 正式改动（字节级）

`tool/r277_westdeck_ramp_patch.py`：删除三个台阶 solid，插入 1 个 `func_detail`：

- `targetname=r277_westdeck_ramp`，entity id `1000106`
- bbox `1696 1420 -8 → 1840 1468 24`，北端顶面 z0、南端 z24，run 48 / rise 24 → 26.565°
- 材质：side `metal/metalwall074a`、top `metal/metalgrate004a`、bottom `tools/toolsnodraw`
- 底部取 z-8 避免零厚度边；全程字节插删，不调用 `VMF.save`

| 项 | 改前 | 改后 |
|---|---|---|
| VMF 字节 | 3,637,947 | 3,634,821（**-3,126**） |
| VMF SHA256 | `65155557…BCE8D0` | `98A998A8…67ADEE7E` |
| CRLF | 164,320 | 164,320（不变） |
| LF 总数 | 165,494 | 165,351（删 225 / 插 82） |
| LF-only | 1,174 | 1,031 |

`maps\maze_c3.vmf` 与 `maps\campaign\maze_c3.vmf` 同步写入。

过程瑕疵：补丁首跑在 srctools 回读阶段用 `solid.faces` 报 AttributeError，而文件已写入；按规矩从备份 `D:\L4D2_Work\R277_maze_c3_westdeck_ramp_20261202-131029` 还原（哈希回到 `65155557…`），改用 `solid.get_bbox()` 并加“读回失败自动回滚”后重跑成功。

## 4. 单图编译

`tool/compile-fast.ps1 -Map maps\campaign\maze_c3.vmf`：

| 阶段 | 耗时 | 退出码 |
|---|---|---|
| vbsp | 0.8 s | 0 |
| vvis `-fast` | 1.4 s | 0 |
| vrad `-both` | 31.1 s | 0 |
| 合计 | 33.3 s | — |

`maps\campaign\maze_c3.log` 对 `leak|Leak|ERROR|Error|FATAL|Warning` 为 **NO_MATCH**。

- 编译产物 BSP：22,110,052 B / `AEC3C96F67E7CBE539548D849CB3C238FCC2B0F79D3437FC02F0BF683D7CF7DF`
- 副作用：vrad 重焙写入真实 HDR，BSP 15,805,799 → 22,110,052 B（与 R276 同类，正式发布前需补完整 vvis）

## 5. NAV 重建（本轮最大坑）

1. 按 R276 的 F10 绑定法重建时，先移走旧 NAV，地图一加载即 `Host_Changelevel → Map: credits`，F10 作用在 credits 上，报 `No valid walkable seed positions`。
2. 根因：`trigger_changelevel`（hammerid 69，bmodel `1705 4300 0 → 2135 4333 220`，`map credits`）的 `OnStartTouch → maze_exit_cmd changelevel credits`；出生点 `info_player_start (1920,-200,32)` 不在触发器内，但**没有 NAV 时玩家落点被推进触发器**。
3. 解决：`tool/r277_seed_nav.py` 把备份旧 NAV（211,177 B）复制回游戏并把 header `bsp_size` 改为 22,110,052，做“引导 NAV”让地图先能正常载入。
4. 重跑 10 s 加载完成，F10 一次成功，console 出现 `Navigation map '...\maze_c3.nav' saved.`，NAV 211,190 B，耗时 31.1 s。
5. 引擎随后把 stringtable 字典写进 BSP，BSP 变为 23,602,300 B；`tool/r277_fix_nav_header.py` 回填 header 到 23,602,300（真实布局：+0 magic `0xFEEDFACE`、+4 version 16、+8 sub_version 14、**+12 bsp_size**；+16 含义未核实，不能当 area_count）。

最终哈希：

| 文件 | 字节 | SHA256 |
|---|---|---|
| 工程 root BSP | 23,602,300 | `BC439F5B7ED1D40A26D9C34DCFE94F04EFC01981F5E47287B8864BC033C61D86` |
| 工程 campaign BSP | 23,602,300 | 同上 |
| 游戏 BSP | 23,602,300 | 同上 |
| 工程 NAV | 211,190 | `54174B9C7BD66A5732361EF39827EA60755A006E199BEC3348978BB80B5E0C3B` |
| 游戏 NAV | 211,190 | 同上 |

实体 653，DCT 1,492,119 B。

## 6. VPK 同步

`tool/r277_repack_maze_vpk.py`：只替换包内 `maps/maze_c3.bsp`、`maps/maze_c3.nav`，其余 189 条原样保留。

- 旧包：76,875,312 B / `C92F0B34…E6467BEC`
- 新包：84,671,826 B / `87501DAC6071A7EAF9A1E19DB4045BC606C9AA295BD7B7BB136CC78794559B09`
- `packed_matches_loose=true`（BSP/NAV 与 loose 同哈希）
- 改前包备份：`D:\L4D2_Work\R277_maze_c3_westdeck_ramp_20261202-131029\vpk\maze_campaign_pre.vpk`

## 7. BOT 回归（结果：未通过，且不可归因）

探针 `maps\_R277_bot_probe.bsp`：从正式 BSP 复制，显式删除 `trigger_changelevel` hammerid 69（只影响探针），追加 `logic_script` `r277_bot_probe`，origin `1768 1540 24`；实体 653，DCT 保留；探针 NAV header 改为 23,602,141。

`tool/r277_bot_test.py` 第二次运行（第一次因 `console.log` 缓冲误判 F12 未触发）：

| 指标 | 值 |
|---|---|
| `pass` | false |
| `bot_pass` | false |
| `bots_on_westdeck` | 0 |
| `on_ramp_samples` | 0 |
| `full_team` / `sb_add_done` | true / true |
| `wrong_map` / `host_changelevel_count` | false / 0 |
| `console_bad_pre/post` | `[]` / `[]` |

三名 BOT 末点：BOT1 `(1755.05,1383.31,0.03125)`、BOT2 `(1787.46,1360.72,0.03125)`、BOT3 `(1820,1380,0.03125)`；BOT1 在 t≈30 后完全静止；host 末点 `(1768,1540,24.0313)`；正式 BSP/NAV 测试前后 `project_bsp_unchanged=true`、`formal_nav_unchanged=true`。

截图（1280×720，测试实际运行证据，不作坡道效果证据）：

- `reports/R277_maze_c3_westdeck_single_a.png` 1,986,754 B / `82856C7C741783B2AF9B571417A53C0015D586F56C7BD1FFB2A101EA7C7F1906`
- `reports/R277_maze_c3_westdeck_single_b.png` 1,987,048 B / `F67D2531665951B57DCB242F045AAF06310E650680FF7ED3AD1A168BB7A6DE3F`

## 8. 只读 NAV 查询（判定坡道 nav 是否成立）

`tool/r277_navprobe.nut` + `tool/r277_navquery_run.py` 单次加载探针，结果：

| 采样点 | NAV 面 id | 面中心 |
|---|---|---|
| ground (1768,1380,0.03) | 250 | `1725,1375,1.3956` |
| ramp_base (1768,1424,2) | 250 | 同上 |
| ramp_mid (1768,1444,12) | 420 | `1762.5,1450,13.3956` |
| ramp_top (1768,1464,22) | 420 | 同上 |
| deck_edge (1768,1476,24.03) | 223 | `1762.5,1537.5,24.0313` |
| deck_center (1768,1540,24.03) | 223 | 同上 |

相邻连通查询 `250→420`、`420→223` 均 `ok=true`；`NavMesh.GetNavAreaCount = 657`（旧 660）。

判读：
- 坡道确实有独立 nav 面 420，且与地面 250、台面 223 相邻连通 → **几何与 NAV 层面坡道成立**。
- 地面面 250 中心 z 由旧 `0.03125` 抬到 `1.3956`，说明 `nav_generate` 把坡脚并入了地面面；`GetNavArea` 在 z0.03 处仍能命中该面（0 容差），所以 BOT 并非“离网”。
- BOT 为何释放后几乎不动，本轮**未定因**；不能据此判定坡道失败，也不能判定成功。属于测法/行为层问题，下一轮若继续该图需换成确定性更高的走行验证。

## 9. 资源与清理

| 项 | 开始 | 结束 |
|---|---|---|
| 可用内存 | 4,843.8 MB | 5,085.4 MB |
| C 空闲 | 123.71 GB | 123.18 GB |
| D 空闲 | 180.95 GB | 180.48 GB |

- 已删除：探针 BSP/NAV（工程 + 游戏）、游戏 `scripts\vscripts\r277_bot_probe.nut`、`cfg\r277_navquery.cfg`、`cfg\r277_nav.cfg`、工程 `maps`/`maps\campaign` 的 190 个可再生成 `.prt`。
- 保留：改前备份、编译日志 `maps\campaign\maze_c3.log`、`reports` 下全部证据。
- 回收站：清空前 2,610 项 / 3,247,631,761 B；第一次 `Clear-RecycleBin` 150 s 超时**未清空**，随后后台重试，最终计数见 `reports/r277_end_resources.json`（若仍失败则记“未清空”）。

## 10. 证据路径

- `reports/r277_westdeck_brush_audit.json`、`reports/r277_step_solid_locate.json`、`reports/r277_westdeck_ramp_patch.json`
- `reports/r277_compile_run.log`、`maps/campaign/maze_c3.log`
- `reports/r277_seed_nav.json`、`reports/r277_navgen.log`、`reports/r277_navgen_f10.json`、`reports/r277_nav_header.json`
- `reports/R277_bot_probe_bsp.json`、`reports/R277_maze_c3_westdeck_bot_audit.json`、`reports/R277_maze_c3_westdeck_bot_console.log`
- `reports/R277_navquery.json`、`reports/R277_navquery_console.log`
- `reports/r277_maze_vpk_audit.json`、`reports/r277_bsp_trigger_scan.json`、`reports/r277_spawn_vs_changelevel.json`、`reports/r277_bsp_outputs.json`
- 工具（均带中文注释）：`tool/r277_westdeck_audit.py`、`r277_locate_steps.py`、`r277_westdeck_ramp_patch.py`、`r277_seed_nav.py`、`r277_navgen_f10.ps1`、`r277_fix_nav_header.py`、`r277_make_probe.py`、`r277_bot_probe.nut`、`r277_bot_test.py`、`r277_navprobe.nut`、`r277_navquery_run.py`、`r277_repack_maze_vpk.py`

## 11. 下一轮

- `maze_c3` 同类 BOT 验证已累计 3 次未通过（R267 1/3、R268 0/3、R277 0/3）→ 按协议**换图**。
- 首选 `metro_c1`：工程 `maps\campaign\metro_c1.nav` 缺失，先补齐工程 NAV 并做一次正式 smoke（只读 + 单图）。
- 备选：`skyscraper_c2` `nav_txt_ok=false`（连续 2 次）换 `nav_analyze` 直接法。
- 发布卫生债：`maze_c3` BSP 23.6 MB / PVS `-fast`，`maze_alone` 同；正式发布前统一补完整 vvis。
