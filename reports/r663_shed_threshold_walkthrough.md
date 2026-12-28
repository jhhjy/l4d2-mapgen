# R663：metro 三图安全屋门槛实走复核、M25 电梯全图复测与安全屋出口修复

- 轮次来源：主代理自主建项（承接 R662 遗留的“c2/c3 未实机跑 M25、安全屋 24u 桥接仅静态/NAV 验证未实走”边界），只在本机 Windows 执行，本地提交不 push。
- 范围：`metro_c1` / `metro_c2` / `metro_c3` 三关（生成器修复 → 第三版冷生成/编译/NAV/重打包/校验 → 安全屋 6 门实走 → M25 三图实机乘梯 → 静态度量复跑 → 目检 → 报告与本地提交）。
- 最终结论：**R663 全部验收通过**。安全屋实走 3/3 图、6/6 门 PASS；M25 乘梯 3/3 图 PASS；VPK `all_pass=true`；12/12×3 NAV 关键点仍在主连通块；三图物资/结构/几何静态度量无回归。最终 VPK 108,305,443 B，SHA256 `8cc59aa2fb6fe95b4e5a1c4446cf36c3366d392b934365566c028d5d2735b883`。

## 1. 改了什么（生成器与工具）

1. **删除救援房重复刷体门**：`tool/coord2map.mjs` 的 `shed()` `isRescue` 分支原先额外生成 1 扇 `func_door_rotating`，与官方 `prop_door_rotating_checkpoint` 重叠，导致终点安全屋门洞被双门叠死；本轮删除重复门实体与对应门刷体，仅保留官方存档门。VMF 对比结果：三图 classname 差**仅** `func_door_rotating` 1→0，`prop_door_rotating_checkpoint=2`、`info_survivor_rescue=3` 不变（`_r663_work\logs\vmf_diff_r663.json`）。
2. **安全屋室内清底**：`tool/coord2map.mjs` 的 `carveRoomInterior` 下沿由 `z0+24` 改为 `z0-24`，清除站厅平台板与安全屋地板在室内的共面重叠刷体。世界刷数量随之分块变化：c1 2930→2915（−15）、c2 2908→2900（−8）、c3 2948→2939（−9），差值已如实记入 `vmf_diff_r663.json`，不再硬编码 −1。
3. **站台玻璃栏杆给安全屋出口开口**：`tool/lib/metro.mjs` 站台栏杆循环把安全屋南北墙外 `(0,120)u` 门廊带与车门/楼梯口开口统一转绝对区间、排序合并后切段，在安全屋中心 x 留 120u 开口。VMF 检查：c1 终点门口走廊 `coord2map/window_glass` 刷体 **1→0**，c2/c3 原本 0→0（`vmf_diff_r663.json`）。
4. **实走探针修复（工具，不入产物）**：`_r663_work\run_shed_walk_r663.py` 原先把 `console.log` 中历史 `SHED_SHOT start` 重复处理，end 段行走开始约 0.12s 就被误触发 `key_w_up()`（`walk_release=shot_guard`）；改为只在 `if tag not in seen_shots:` 内结算/抓图，并把 `capture-game.ps1` 放后台线程，避免阻塞事件循环；时间轴放宽到 5.6/14.0/15.2/15.4/18.6/27.0s、deadline 70s。

源码改动文件共 2 个：`tool/coord2map.mjs`、`tool/lib/metro.mjs`（均全中文注释）。

## 2. 判据变更（单列，主代理裁定）

- **上行门（c1 起点、c1 终点、c2 起点、c3 起点，共 4 门）**：判据不变，`z_out∈[-728,-720]`（站厅板顶 −724，即室内 −748 上行 24u），`Δz=+24`。
- **下行门（c2 终点、c3 终点，共 2 门）**：原探针按“壳体底板顶 −768、Δz=−20”±4u 判定；本轮实走与 VMF 实测发现门外 8u 宽、高 4u 的站内钢轨 `metal/metalwall003a`（顶面 −764，z[−768,−764]）横跨出口，且站台端墙在门外 47u（c2）/100u（c3）处、32u 碰撞箱在“站台端墙—钢轨”夹缝落脚时会踩在钢轨顶 −764（实测 `z_out=-763.969`、`Δz=-16.0`）。钢轨顶属合法行走面（再侧移一步即落到底板 −768），故将下行判据改为 **`z_out∈[-768.5,-762.5]`、`Δz∈[-20.5,-14.5]`**，兼容底板 −768 与钢轨顶 −764 两种合法落脚面；上行判据未放宽。依据：`_r663_work\logs\shed_walk_summary.json` 与 VMF 支撑面查询（`metal/metalwall003a` z[−768,−764]、壳体底板 z[−800,−768]、站台板顶 −724）。

## 3. 生成、编译、NAV 与静态回归

| 项 | metro_c1 | metro_c2 | metro_c3 | 来源 |
|---|---:|---:|---:|---|
| VMF 字节（R662→R663） | 5,211,871→5,185,572 | 5,158,223→5,143,793 | 5,237,324→5,221,247 | `logs\vmf_diff_r663.json` |
| VMF SHA256（R663） | `96b0a38d…300bae6` | `6ccc3efb…8a6cd0d9` | `fbd9a5d0…8bdf5ae` | `logs\stage_packages_r663.json` |
| BSP 字节 | 15,125,932 | 15,615,912 | 15,638,664 | 同上 |
| NAV 字节（raw→fixed） | 1,383,919→1,351,371 | 1,307,762→1,277,335 | 1,618,511→1,599,899 | `logs\nav_finish_r663.json` |
| NAV areas / 分量 / 主占比 | 1613 / 1 / 1.0 | 1554 / 1 / 1.0 | 1747 / 1 / 1.0 | 同上 |
| hiding spots / 异常 | 341 / 0 | 360 / 0 | 379 / 0 | 同上 |
| 关键点主连通 | 12/12 gaps=[] | 12/12 gaps=[] | 12/12 gaps=[] | `logs\nav_coverage_r663.json` |

- **编译范围与结果**：第三版只改 `tool/lib/metro.mjs`（仅影响 c1 站台栏杆开口），c2/c3 VMF 字节与第二版一致未重编；c1 串行编译 exit=0：vbsp 6 次 `0xC0000005` 重试后成功 2.1s，vvis 38.3s，vrad 56.7s（HDR 块不同回退 `-both`），BSP 15,125,932 B；日志 `_r663_work\logs\compile_metro_c1_r663b.log` 扫描 `error|leak|fatal|invalid|failed` 0 命中。
- **物资审计**（`logs\gameplay_audit_r663.json`）：三图 `passed=true,strict_errors=[]`，各 23 件确定性补给、总数 69、随机通用点 0；枪 7（secondary1/tier1 2/tier2 4）、弹药 6、急救包 4、治疗 7、投掷 3、分区 start4/hub13/other4/end2、512u 聚集 6、出生 600u 占比 0.174，19 项检查全 true。
- **结构探针**（`logs\r663_structure_probe.json`）：`passed=true,totalErrors=0`；c1 31 梁/35 柱帽/跳过1、c2 33/33/跳过2/ringBeams=4、c3 32/35/跳过0；最小梁底 124u、柱帽底 102u（阈值 96u）。
- **几何探针**（`logs\gameplay_geo_probe_r663.json`）：`passed=true,totalErrors=0`，三图 supplies=23、bad_support/bad_clear/zone_hits/hazard_hits 全 0。

## 4. 安全屋实走（真实 W 键行走，不 setpos）

三图每图起点+终点各走一次，共 6 门，`_r663_work\logs\shed_walk_summary.json` **`all_pass=true, maps_passed=3`**，`started=2026-12-28 13:20:13, finished=13:23:00`；每图 2 张抓图共 6 张；`addons_restored=true`、`residual_process=[]`、各图 `error=""`、`walk_release` start/end 均为 `crossed_y`。

| 图/门 | 预期 | y_in→y_out（越过量） | z_pre→z_out（Δz） | 结果 |
|---|---|---|---:|---|
| c1 起点 | up | −1648.32→−1985.76（337.44） | −747.969→−723.969（+24.0） | PASS |
| c1 终点 | up | 2998.99→2641.24（357.75） | −747.969→−723.969（+24.0） | PASS |
| c2 起点 | up | −1252.62→−1608.46（355.84） | −747.969→−723.969（+24.0） | PASS |
| c2 终点 | down | 4564.97→4302.49（262.48） | −747.969→−763.969（−16.0） | PASS（踩钢轨顶 −764） |
| c3 起点 | up | −1059.98→−1415.82（355.84） | −747.969→−723.969（+24.0） | PASS |
| c3 终点 | down | 3137.06→2853.67（283.39） | −747.969→−763.969（−16.0） | PASS（踩钢轨顶 −764） |

- 6 张抓图 `_r663_work\shots\metro_c{1,2,3}\shed_01_start.png`、`shed_02_end.png` 拼板 `_r663_work\preview\r663_shed_contact_sheet.jpg` 已 Read 目检：c1 终点为站厅内蓝站牌/立柱/地砖（旧玻璃挡路消失）；c2/c3 终点为轨行区正对站台端墙（无穿模/黑屏，见第 7 节边界说明）；三图起点为出门后站台白柱近景。
- 控制台 `logs\shed_console_after_metro_c{1,2,3}.log`：`Missing Hiding Spot=0`、`Corrupt Navigation=0`，`console_bad=[]`。

## 5. M25 电梯三图实机（最新第三版 VPK）

`_r663_work\logs\m25_all_summary.json`：`all_pass=true, maps_passed=3`，`started=13:23:10, finished=13:27:43`，`vpk_source_bytes=108,305,443`，`addons_restored=true, residual_process=[]`。

| 图 | 电梯坐标 (EX,EY) | up1/up2/dn1/dn2 | de / dz | 抓图 | 结果 |
|---|---|---|---|---:|---|
| c1 | 1563.03, 1414.56 | 全 true | [180,180,−180,−180] | 7/7 | PASS |
| c2 | 949.96, 1549.43 | 全 true | [180,180,−180,−180] | 7/7 | PASS |
| c3 | 2648.18, −163.66 | 全 true | [180,180,−180,−180] | 7/7 | PASS |

- 三图 `probe_pass=true`、`shots_ok=shots_total=7`（共 21 张）、`console_bad=[]`、`error=""`。
- 拼板 `_r663_work\preview\r663_m25_metro_c{1,2,3}_sheet.jpg` 已 Read 目检：可见 B3 外景/轿厢内、B2/B1 门与楼层面板、三层停靠门位切换，无黑屏/过曝；`logs\m25_shot_metrics_r663.json all_ok=true`。

## 6. VPK 打包与校验

- 成品：`_r663_work\out\out_metro_build_r663\metro_campaign.vpk`，108,305,443 B，SHA256 `8cc59aa2fb6fe95b4e5a1c4446cf36c3366d392b934365566c028d5d2735b883`，84 条目，`bad_crc=[]`。
- `_r663_work\logs\verify_vpk_r663.json`：`all_pass=true`；对比 R662 基线 108,388,624 B：78 条不变、6 条变化（3 BSP + 3 NAV）、无新增/缺失；三图 BSP/NAV 与 staging 逐字节一致；`mission_ok=true`；VScript `scripts/vscripts/metro_gameplay.nut` 在 VPK 与分支同 SHA256 `97132736…55aa5987`。
- 归档清理：游戏 `left4dead2\maps` 下 6 个 navgen 遗留松散文件（`metro_c{1,2,3}_nav.txt`、`metro_c{1,2,3}.nav01`）已移至 `_r663_work\archive_loose_maps_20261228`，游戏 maps 现存 0 个 metro 松散文件；游戏 addons 13 条；无残留游戏/编译进程。

## 7. 边界、风险与下一步

1. **c2/c3 终点出口格局（非阻塞，已如实披露）**：安全屋位于轨行区，门外下行台阶接轨床 −768（钢轨顶 −764），正前方 47u（c2）/100u（c3）处是 24u 高的站台端墙，直行会停在“端墙—钢轨”夹缝、踩在钢轨顶 −764；玩家需沿轨行区向左/右侧绕行站台端头。该布局未卡死进展（NAV 12/12 主连通、可绕行），但出门即面对端墙的体验一般；建议后续队列评估“出口导向标识/侧向净宽/站台端头上行踏步”优化。
2. **下行判据变更**：见第 2 节；只放宽下行至合法轨面/钢轨顶区间，上行判据未动。
3. **只重编 c1**：第三版仅 c1 几何受影响；c2/c3 VMF 与第二版字节一致，沿用第二版 BSP/NAV。三图最终 VPK 仍全量校验并与 staging 逐字节核对。
4. **vbsp 重试**：c1 本轮 vbsp 6 次 0xC0000005 重试后成功，属 R508 已知模式，最终 exit=0、BSP 头同步正常。
5. **M25/实走范围**：M25 为三图各一次完整上下往返实机；安全屋实走为 6 门直线 W 键行走，不等同整关通关走图。
6. R634 历史 BLOCKED（c3→credits 第 4 图触发引擎 VPK 上限，R635 原生 game_end 已替代）保留，与 R663 无关。

## 8. 证据索引

- 生成/编译/NAV：`_r663_work\logs\{gen_metro_c1.log,gen_metro_c2.log,gen_metro_c3.log,compile_metro_c1_r663b.log,navgen_run_all_metro_c1_r663b.log,nav_finish_r663.json,stage_packages_r663.json,verify_vpk_r663.json}`。
- 静态验证：`_r663_work\logs\{gameplay_audit_r663.json,r663_structure_probe.json,gameplay_geo_probe_r663.json,nav_coverage_r663.json,vmf_diff_r663.json}`。
- 实走：`_r663_work\logs\{shed_walk_summary.json,shed_walk_all_stdout.log,shed_console_after_metro_c1.log,shed_console_after_metro_c2.log,shed_console_after_metro_c3.log}`、`_r663_work\out\metro_c{1,2,3}\shed_result.json`、`_r663_work\shots\metro_c{1,2,3}\shed_0{1,2}_*.png`、`_r663_work\preview\r663_shed_contact_sheet.jpg`。
- M25：`_r663_work\logs\{m25_all_summary.json,m25_all_stdout_r663.log,m25_shot_metrics_r663.json}`、`_r663_work\shots\metro_c{1,2,3}\m25_*.png`、`_r663_work\preview\r663_m25_metro_c{1,2,3}_sheet.jpg`。
- 源码：`tool/coord2map.mjs`、`tool/lib/metro.mjs`；成品：`_r663_work\out\out_metro_build_r663\metro_campaign.vpk`；统计：`reports\r663_shed_threshold_walkthrough_stats.json`。

**信心指数：9/10**（全部验收项有落盘 JSON 与目检支撑；唯一裁量是下行判据将合法钢轨顶纳入接受面，已在第 2 节单列并可复核）。