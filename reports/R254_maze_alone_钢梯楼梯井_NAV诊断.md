# R254 maze_alone 钢梯楼梯井与 NAV 诊断

- 目标图：`maze_alone`；15/15 已建，本轮实质改动 1/15；其余 14 图未动。
- 结论先说：**楼梯井几何已进 BSP，但低区到 z192 走道的 NAV 仍不连通，BOT 仍不能上梯。本轮不能宣称修复成功。**
- 核心证据：`low_to_hole ok=true count=3`；`hole_to_deck ok=false count=0`；第一级/第二级/中段踏步 nav 面均为 `null`，只有第 12 级有面；BOT 从楼梯井东侧 `(2180,1600,0)` 出发，70 秒 `max_z=0.0`。

## 1. 本轮唯一正式改动

在 `maze_alone.vmf` 开真实楼梯井：

- `solid 608`（z88–96 混凝土楼板）拆为 3 段：洞口 `x2100..2184 / y1536..1800`；
- `solid 624`（z0–96 混凝土台阶块）拆为 3 段：北侧缺口 `x2100..2184 / y1528..1536`，接通第一级踏步；
- VMF solid `1017 → 1021`，目标 `608/624` 已消失，无重复 solid id。

备份：`D:\L4D2_Work\r254_maze_alone_stairwell_20261201-154051`（旧 VMF/BSP/NAV 与 game 副本）。

## 2. 编译与 NAV

- 单图 VBSP/VVIS/VRAD（HDR final + StaticPropLighting/Polys）。
- 最终 BSP：`11,355,924 B` / `B470AB818A6128F6104E8B208C981234078DECD0D08E745DA82AF81D211E84EF`；424 实体 / 92 静态道具 / 95 条 PAK（DCT + 92 个 sp_hdr vhv）。
- 最终 NAV：`298,980 B` / `2FDCA86168019BEFC1C98A4C5AD31E65BDD424D4E45B73B43410402107560D3B`，头部 offset 12 = `11,355,924`。
- 游戏 `left4dead2\maps\maze_alone.bsp/.nav` 与工程同哈希。

## 3. BSP 几何复核

排除 `TOOLS/TOOLSTRIGGER` 后逐 brush 点测：

- 洞内点 `(2180,1700,95)`、`(2180,1600,95)` 不在实体 brush；
- 西侧 `(2090,1700,95)`、东侧 `(2200,1700,95)` 仍在实体 brush；
- 台阶缺口 `(2142,1532,50)` 为空，缺口南侧 `(2142,1520,50)` 仍实体。

说明楼板/台阶块确实被切开，不是“只改 VMF 没编译进去”。

## 4. NAV 与 BOT 硬结果

最终 probe NAV 704 面：

| 查询 | 结果 |
|---|---|
| `low_to_hole` 低区→楼梯井 | `true`，`count=3` |
| `hole_to_deck` 楼梯井→走道 | `false`，`count=0` |
| `deck_to_stairmid` 走道→楼梯上段 | `true`，`count=4` |
| `step1` / `step2` / `step6` / `stepmid` | `null` |
| `step12` | `id=1047`，`c=2137.5,1775,178.531` |

BOT 复测（`r253_bot_probe_f12_audit.json`）：

- 1 名 BOT，`key_f12_count=3`、`sb_add_done_count=3`；
- BOT `Rochelle` 从 `(2180,1600,0)` 出发，70 个采样最终仍 `(2180.0,1600.0,0.0)`，`max_z=0.0`，`on_deck=false`；
- host 最终 `(2142,2000,192)`；
- `pass=false`，`console_bad_pre=[]`、`console_bad_post=[]`、`Map 1`、`fatal 0`。

结论：低区已经能到楼梯井地坪，但自动导航网格没有给 13 级钢梯踏步生成可走面；BOT 不是“不会走”，是没有 nav 面可走。

## 5. 失败尝试与退役判断

1. `nav_mark_walkable` 在 16 个点（低区、楼梯井、13 级踏步、顶部走道）全部返回“Walkable position marked”，再 `nav_generate_incremental`：
   - 结果 1,408 面，但 `NavMesh Visibility List Lengths min=0 avg=0 max=0`，`step1/step2/stepmid=null`，`deck=null`，不可用，已回滚。
2. `nav_generate` 全量重新生成：
   - 结果 731 面，仍然 `step1/step2/stepmid=null`，`step12` 有面；不能解决。
3. 在踏步上加 `toolsclip` 连续导步坡：
   - `srctools` 导出 VMF 后编译成功，但进图报 `Map coordinate extents are too large!!`，地图不可载入；
   - 已从 `D:\L4D2_Work\r254_ramp_before_compile_20261201-161900` 回滚 BSP/NAV，并重新生成无导步坡的 VMF（`1,888,732 B`）。
   - 同类失败已两次（NAV 种子、VMF 导出坡道），本轮不再重试；下一轮若继续该点，必须换“手工 nav 面 / 不改 VMF 导出方式”的方案。

## 6. 证据文件

- `reports/r253_bot_probe_f12_audit.json`：BOT 审计，`pass=false`，BOT 从楼梯井东侧出发 `max_z=0.0`。
- `reports/r253_bot_probe_f12_console.log`：`R254_NAVAREA`、`low_to_hole true`、`hole_to_deck false`。
- `reports/r253_maze_alone_bot_f12_30s.png`、`r253_maze_alone_bot_f12_75s.png`：1280×720，BOT 低区实拍。
- `reports/r254_stairwell_carve.json`：洞口坐标与 solid 拆分；`r254_maze_alone_stairwell_compile.log`、`r254_nav_generate.log`。
- `reports/r254_maze_alone_stairwell_view.png`：楼梯井东侧只读机位；画面以低区地面/武器为主，**不把它当作楼梯全貌证据**。
- `reports/r254_backup_dir.txt`、`r254_ramp_backup_dir.txt`。

## 7. 下一步

优先候选（一次只做一个）：

1. 若继续 `maze_alone`：改用**手工 nav 面/世界 brush 连续坡道**，且不再用 `srctools` 导出整张 VMF；先做单图原型，不直接改正式 BSP。
2. 或先做 `maze_c2` / `maze_c3` 的 NAV 头同步与 BOT 回归，把迷宫系列的导航欠账逐图清掉。
3. R262 前补一次 15 图全量只读巡检，仍按 89/90 旧结论，不虚报 90/90。

信心指数：6/10（几何改动已硬验证；NAV 未连通是硬证据；修复路径尚未验证）。
