# R629：metro 三图 M26 最终收口（双废车厢 / 双真锁钥门 / 监控室 / 侧巷西洞）

> 统计复核源：`reports/r629_metro_m26_closeout_stats.json`（逐图记录 VMF/BSP/NAV 字节数、SHA256、编译秒数、门禁/探针/实拍原值）
> 证据根目录：`D:\L4D2_Work\_r629_work`
> 生成日期：2026-12-26
> 基线：`64a3cf3`（R628）

## 0. 结论总览

| 验收项 | 结论 | 关键证据 |
|---|---|---|
| M26 两节废车厢 | 通过 | 三图 Q4 探针 `M26_wreck_cars_ge2=PASS`；`hub.wreckCar=2`、`wreckProps=12`；`metro_wreck_car`（北）/`metro_wreck_car_south`（南）真实 `info_target` + 车体笔刷/道具 |
| 两组真锁钥门 | 通过 | 三图 `M26_key_locks_ge2=PASS`；2 `func_door` + 2 `func_brush` 门禁卡 + 2 `trigger_once` + 2 `logic_relay`，旧装饰 `prop_door_rotating` 归零 |
| 监控室 | 通过 | 三图 `M26_control_room=PASS`、`hub.controlRoom=1`；南车青卡解锁东侧监控室，内有控制台/屏幕/补给 |
| 侧巷西洞 alternate path | 通过 | 三图 `M26_side_alley_locked_doors=PASS`、`hub.sideAlleyWestArch=1`；B1 侧巷北门真锁钥 + 西侧常开 64×96 拱门可绕行 |
| 侧巷门 `movedir` 穿巷修正 | 通过 | `metro_keydoor_alley` 改为 `movedir "-1 0 0"`，沿 -X 滑入北墙西侧实墙段；实测 k05 开启后门板不占走道 |
| 三图全链生成/编译/字典/NAV | 通过 | 三图 VMF→raw BSP→字典回写(+1,493,384 B)→NAV 独立生成与离线裁剪→最终 BSP/NAV 哈希入统计 |
| 三图 NAV 主连通 | 通过 | c1 1591 区 / c2 1514 区 / c3 1685 区，均 `components=1`、`main_share=1.0`、`outside_main=0` |
| 三图最终门禁（含实拍） | 通过 | 三图均 **100/100**、**23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO** |
| 实拍 66×3 | 通过（双口径披露） | c1 66/66、c3 66/66；c2 本地单通道诊断 65/66（`HUB_B3A_右 p_any250=0.253`，与 R624/R627 同机位同值），官方门禁三通道口径 PASS、目检非烧白 |
| 功能实测 | c1 通过；c2/c3 由探针+实拍覆盖 | `METRO_KEY_ALLEY_USED`、`METRO_KEY_CONTROL_USED` 均回显；两组门初始锁定 `+USE` 无效，触碰对应门禁卡后 `Unlock/Open`；补拍 6 张干净视图 |

**主代理裁定**：M26 最终收口成立。c2 的单帧诊断偏差为既有确定性亮墙现象、非本轮引入，按 R627 双口径如实保留；`M28_hoarding_func_brush=FAIL` 为 Q4 既有存量项且不在 R629 范围，本轮未伪改。

## 1. 代码改动（全部带中文注释）

| 文件 | 变更规模 | 内容 |
|---|---|---|
| `tool/lib/metro.mjs` | +251 / −131（合计 382 行变动） | ① B3 枢纽双废车厢：北/南月台各一节，车体三图固定 500×130、内净高约 122u，按门洞避开立面开洞；② 两套真锁钥链路：`func_door` + `func_brush` 门禁卡 + `trigger_once` + `logic_relay` + `point_servercommand` 音效/提示，两樘旧装饰 `prop_door_rotating` 删除；③ B1 东侧监控室实体与内部补给/控制台；④ B1 侧巷西墙 64×96 常开拱门形成 alternate path；⑤ **侧巷门 `movedir` 由 `"0 180 0"` 修正为 `"-1 0 0"`**，门板沿 -X 滑入北墙西侧 120u 实墙段，不再向巷内伸出 64u；⑥ 走廊杂物避开南车占位、海报/长椅避让监控室。 |
| `tool/coord2map.mjs` | +6 | `metro` sidecar 与 `.gen.stats.json` 导出 `keyDoors/keyCards/keyTriggers/controlRoom/sideAlleyWestArch`，供探针复核。 |
| `tool/r603_metro_q4_probe.py` | +37 / 若干 | 实体统计加入 `trigger_once/logic_relay/point_servercommand`；新增 `M26_wreck_cars_ge2`、`M26_key_locks_ge2`、`M26_control_room` 三项；旧 `M26_side_alley_locked_doors` 升级为需 ≥2 真锁钥门；保留并输出 `m26_key_locks` 明细。 |

目标名：`metro_wreck_car`、`metro_wreck_car_south`；`metro_keydoor_{alley,control}`；`metro_keycard_{alley,control}`；`metro_keytrig_{alley,control}`；`metro_keyrelay_{alley,control}`；辅助发光/音效 `metro_keyglow_*`、`metro_keysnd_*`、`metro_keycmd`。

## 2. 几何与联动事实（三图共用）

- 枢纽三层 z：B1=-364、B2=-544、B3=-724；废车厢地板 `cf=-714`、顶面约 `-592`，车体 x 范围约 `223.03..723.03`，北车 y≈`1969.56..2099.56`，南车 y≈`1409.56..1539.56`。
- 门禁卡触发器中心：北卡 `(383.03, 2057.56, -668.5)`（glow z=-664.5）；南卡 `(383.03, 1451.56, -668.5)`；均为 `func_brush` 发光模型 + `trigger_once` 触碰。
- 侧巷北门：`metro_keydoor_alley`，origin `1105.03 1340.38 -316`，`movedir "-1 0 0"`、`distance 64`；重生成后 VMF 中 `movedir "-1 0 0"`=1、`movedir "0 90 0"`=1、旧 `movedir "0 180 0"`=0。
- 监控室门：`metro_keydoor_control`，origin `1515.44 1624.56 -316`，`movedir "0 90 0"`，沿墙滑开；南车青卡触发后开门，内见控制台、监控屏、桌面与补给。

## 3. 生成、编译与字典修复

- 生成参数沿用 R624 三图 seed/形状：c1 seed 2011 wide + tone-min0.80，c2 seed 2012 tall + tone-min0.80，c3 seed 2013 wide；VMF 大小 **4,917,492 / 4,863,541 / 4,942,716 B**。
- 串行编译（每图独立 vbsp→vvis→vrad `-both`，exit=0）：c1 **106.0s**、c2 **107.7s**、c3 **105.7s**；raw BSP **14,630,944 / 14,781,596 / 14,847,088 B**。elevfix exit=1 为既有预期行为，不影响产物。
- 字典修复：`r629_dictfix_batch.ps1` 先 c2+c3 同批、c1 单独批，三图 `DICT_SAVED`、`BATCH_ALL_OK=True`；每图 delta 均为 **+1,493,384 B**。
- 最终三图正式 BSP 与 SHA256：

| 图 | 最终 BSP 字节 | SHA256 |
|---|---:|---|
| metro_c1 | 16,124,328 | `1666D3E623CA5D679150B6D301A015FF83CCCAFC072DACFBB41FF565A7BD8E49` |
| metro_c2 | 16,274,980 | `91572EF1CEDFF1F0BC9B9BF7ED31188E1279ADCD4F397505301A7FE5F7B019CD` |
| metro_c3 | 16,340,472 | `A4AC9737B73AB84D3A9608418077DDC1BD47E99E36A173E0D1CC82252AC9D631` |

## 4. NAV 独立生成、离线裁剪与连通

- 最终 BSP 上逐图跑 `r627_navgen_run.ps1`：三图均 `NAVGEN_RUN_OK=1`（c2 30s、c3 34s、c1 正常结束未挂）；生成态 NAV 字节 **1,381,972 / 1,304,320 / 1,564,435 B**。
- `nav_prune_offline.py` 离线裁剪并回读校验 `回读分量=1、孤立=0`：

| 图 | 裁剪前区数 | 裁剪后区数 | 剔除小区 | 剔除小分量 | 最终 NAV 字节 | SHA256 |
|---|---:|---:|---:|---:|---:|---|
| metro_c1 | 1614 | 1591 | 23 | 8 | 1,361,092 | `EEBECF70ADF2D9A8C5D3539CAEB8B04E41D597D355D03ACB8EE6B549F4E98CFF` |
| metro_c2 | 1543 | 1514 | 29 | 11 | 1,280,257 | `E26C5D7C4374BF33E92A416CF9D7CF16ACF3661F7E2B5A8D7EF512E21813C93D` |
| metro_c3 | 1703 | 1685 | 18 | 13 | 1,550,536 | `EFD0407C8C550FAA6637646F3B53FDC6C182120F70B21D1F686072EF54062506` |

- `r494` 复核三图主分量 **100%**，NAV 头 `bsp_size` 等于最终 BSP 字节（16,124,328 / 16,274,980 / 16,340,472），`nav_final_metro_c*.json` 记录 `components=1 / main_share=1.0 / outside_main=0`。

## 5. Q4 探针与最终门禁

### 5.1 Q4 探针（`_r629_work\logs\q4probe_metro_c{1,2,3}.json`）

三图一致：`M24_three_layers_nav_main`、`M24_two_stair_flights`、`M24_cycle_rank_ge3`、`M25_elevator_static`、`M26_wreck_car_geo`、`M26_wreck_cars_ge2`、`M26_key_locks_ge2`、`M26_control_room`、`M26_side_alley_locked_doors`、`M27_route_rendered`、`M28_open_grid_lights_dimmed` 全 **PASS**；仅既有 `M28_hoarding_func_brush` **FAIL**（围挡计数为 0，属 Q4 存量技术债，本轮未改）。
- `hub`：`wreckCar=2 / wreckProps=12 / sideAlley=1 / keyDoors=2 / keyCards=2 / keyTriggers=2 / controlRoom=1 / sideAlleyWestArch=1 / lockedDoors=2`；`decorative_prop_door_rotating=0`。
- `cycle_rank`：c1 1288（V=1591,E=2878）、c2 1207（V=1514,E=2720）、c3 1411（V=1685,E=3095）。
- NAV 层（B1/B2/B3/B3_B2_STAIR/B2_B1_STAIR/ABOVE_B1）：c1 `86/86/1146/261/8/4`；c2 `92/65/1157/190/8/2`；c3 `102/87/1249/239/6/2`，主分量层分布与全量一致。

### 5.2 最终门禁（`_r629_work\logs\final_gate_metro_c{1,2,3}.json`，使用去 Remove-Item 安全副本 `_r629_work\gate_r629_nodel.ps1`）

| 图 | 质量分 | 分项 | 结论数 | 主导材质 | top3 | distinct | 材质族 | brush 零/均亮（面数） | 最曝 worst | 暗片/最暗 | 整组 mean |
|---|---:|---|---|---|---:|---:|---|---|---|---|---:|
| c1 | 100 | nav25/mat20/expo15/door15/vrad10/roof15 | 23 PASS,0 NOT_MET,0 UNKNOWN,0 MISMATCH,1 INFO | 18.12% | 45.38% | 47 | 5 | 6.1% / 161.0（12255） | 18.22% | 0/66，60.56 | 134.90 |
| c2 | 100 | 同上 | 同上 | 18.50% | 45.35% | 47 | 5 | 5.8% / 156.7（12297） | 19.62% | 0/66，68.43 | 134.13 |
| c3 | 100 | 同上 | 同上 | 18.73% | 44.83% | 47 | 5 | 6.1% / 161.8（12230） | 16.47% | 0/66，64.77 | 116.51 |

- 唯一 INFO 为既有 `visual.facade_coverage>=60%（INFO）` 无 faceTags 提示；无任何 NOT_MET/UNKNOWN/MISMATCH。
- 预检（不带 Shots）三图均为 85 分：21 PASS + 2 UNKNOWN（shot.overexposed / shot.too_dark 未提供截图）+ 1 INFO；带实拍后两 Unknown 转 PASS、分数 100。
- `vbsp/vvis/vrad` 结果：三图 vbsp `dup=0 bounds=0 notloaded=0`，vvis portal 15350/15845/15353（余量均 >1.6 万），vrad 平行告警 0，`determinism.golden` 3/3、门宽 56u、屋顶规则均 PASS。

## 6. 实拍 66×3 与主代理目检

- 最终目录：`_r629_work\shots\metro\metro_c{1,2,3}\key66\`，各 66 PNG + `run_wide.json` + `logs\shots_list_r629_metro_c{1,2,3}.txt`；三图合计 **198 张**。
- 启动方式沿用 R628：direct exe，无 `-insecure`、无 `+sv_lan`，主菜单 F11 绑定 `sv_lan 1; map <map>`；本轮修复了 `-insecure` 警告框时序（原实拍前按 Enter 落空，改为等待 `NextBot tickrate changed` + `Receiving uncompressed` 握手后，先发图内 F7 再发两次 Enter），修正后所有最终帧画面中心无警告框/控制台遮挡。
- 本地 `run_wide.json` 判据（mean≥25、p_dark≤0.85、任一通道≥250≤25%、抢前台成功）：
  - c1：**66/66 ok**，判废 0，mean 60.1–180.7；`shot.overexposed` 官方 worst 18.22%、暗片 0。
  - c2：**65/66 ok，1 张诊断 OVEREXPOSED** —— 第 40 张 `HUB_B3A_右`，mean=170.3、p_dark=0.003、**p_any250=0.253**（阈值 0.25）。重跑整组后逐值复现（170.3 / 0.253），与 R624/R627 同机位同值；官方门禁三通道≥250 口径 worst=19.62% **PASS**，主代理 Read 1280×720 预览确认是暖色灯下白瓷砖墙继承既有亮度，非死白/非本轮引入。首轮失败批次归档 `_r629_work\shots_overexp_r1\metro_c2_key66`，最终目录为第二轮。
  - c3：**66/66 ok**，判废 0，mean 64.3–165.6；官方 worst 16.47%、暗片 0。
- 主代理实际 Read 的最终预览（1280×720 JPG，保存在 `_r629_work\logs\preview_r629_c{1,2,3}\`）：c1 `HUB_B3A_f/r`、`HUB_B3B_f/l`；c2 `HUB_B3A_r`、`HUB_B3B_f/l/r`；c3 `HUB_B3A_r`、`HUB_B3B_f/l`。目检要点：三图 B3 月台可见废车厢车体正脸（窗带、底架、雨刷/路牌、前方挡车石墩与消防栓），侧巷/监控室区域可见锁钥门立面与常开洞口；无黑屏、无警告框、无控制台遮罩、无炸白。
- 中途废弃批次（不当作最终证据）：`_r629_work\shots_overlay_r1\metro_c1_key66`（c1 首轮 66 张被 `-insecure` 警告框居中遮挡，整批归档）；`shots_partial_r1`/`shots_partial_r2`（movedir 前/Steam 掉线历史）；`shots_overexp_r1\metro_c2_key66`（c2 首轮诊断批次）。
- console 归档 `console_after_metro_c{1,2,3}_20261226_*.log`：`FATAL|Executing command failed|Error reading map|Unable to load map|Host_Error|Dropped .*No Steam logon|Disconnect: No Steam logon` 计数均为 **0**；LAN 模式日志中的 `STEAMAUTH failure code 8` 为 build 10097 无害警告，未掉线、66 张完整拍完。

## 7. c1 真锁钥功能实测与补拍

- 实测脚本 `run_func_key_r629.ps1` + `r629_key_test.cfg`，临时图 `sgmb_r629func_metro_c1`；日志 `_r629_work\logs\func_key\func_key_progress.log`、`archive\console_after.log`。进度：`READY=True after=17.5s`、`FG_READY=True`、14 次 `SHOT_OK`（k00–k13）、`FUNC_KEY_DONE alley_echo=True control_echo=True`；console 同时回显 `METRO_KEY_ALLEY_USED` 与 `METRO_KEY_CONTROL_USED`，fatal-like=0。
- 联动目检：k00 侧巷北门初始锁定（卷帘门关闭）→ k01 锁定 `+USE` 无效 → k02 顶门前进被挡 → k03 北车长椅琥珀门禁卡触发（继电器 Unlock/Open）→ k05 门板沿 -X 滑入北墙实墙段、门洞打开可见站厅；k06 监控室门初始锁定 → k07 锁定 `+USE` 无效 → k08 南车青卡触发 → k10 门滑开见控制台/监控屏 → k11 监控室内完成。
- 局限与补拍：k12/k13 误在 B1 层拍摄（拍到海报/电梯厅而非 B3 废车厢），已归档为误拍记录不用于车体结论；改用 `run_func_views_r629.ps1` 在正确 B3 坐标补拍 `logs\func_views\v00..v05*.jpg` 共 6 张（修正 setang 正 pitch 向下）：v00/v01 北/南废车厢正面，v02 北车琥珀发光门禁卡，v03 南车青色发光门禁卡，v04 B1 侧巷西常开拱门（alternate path，可见锁定钢门与油桶），v05 北车内部座椅/扶手杆/窗带/卡边缘。首轮 pitch 反向的 6 张归档 `logs\func_views_r1\` 不用。
- c2/c3 未分别重跑逐键功能实测；同一生成器逻辑、同一目标名/事件链由三图 VMF 探针与实拍验证，如实披露。

## 8. 交付与残留

- 新增：`reports/r629_metro_m26_closeout.md`、`reports/r629_metro_m26_closeout_stats.json`；修改三份工具源码（`tool/lib/metro.mjs`、`tool/coord2map.mjs`、`tool/r603_metro_q4_probe.py`）。仅精确 `git add` 上述 5 文件；历史未跟踪 `reports/r148_campaign_{bridge,island,maze,wheat}.json` 不纳入。
- 夹具清理：实拍临时 `left4dead2\cfg\r629_shoot_lan.cfg` 每批结束移入 `_r629_work\logs\cfg_archive\`；游戏 `left4dead2\maps\metro_c*` 计数 0；`steamapps\common\Left 4 Dead 2\left4dead2\screenshots` 递归计数 0；无 `left4dead2/vbsp/vvis/vrad` 残留进程。
- 遗留：`M28_hoarding_func_brush` 存量 FAIL；c2 `HUB_B3A_右` 单通道诊断临界过曝（官方 PASS，既有）；c2/c3 未单独做逐键功能实测；movedir 修复已重编三图并全量重拍，但功能序列仅 c1 实机执行。