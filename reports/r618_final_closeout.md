# R618 最终收口：田类改造复核 + 海岛 c3 灯塔室内终局 / 新码头全链验收

- 日期：2026-12-26（自动巡航轮次，锁 token `fc9241625d39`）
- 范围：R618 全项收口——(A) 田类改造最终复核；(B) 海岛三关灯塔计划，本轮重点完成 `island_c3` 迭代3 最终收口（正式编译 → NAV → 室内探针 → 无人工干预功能实测 → 54 机位实拍 → 终审门禁 → VPK 重打 → 报告/提交）。
- 结论：**R618 完成（DONE）**。田类 wheat c1–c3 沿用 R627 最终门禁三图 100/100；海岛 `island_c3` 最终门禁 100/100（23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO）；无人工干预终局链路实测 PASS；island 战役 VPK 已用最终 BSP/NAV 重打且 `ALL_MATCH=True`。
- 统计真源：`reports/r618_final_closeout_stats.json`（由 `_r618_work/make_r618_final_stats.py` 从最终产物/日志直接生成，本文所有数字可在其中回溯到文件路径）。

## 一、海岛 c3 迭代3 改动（工具链，全中文注释）

改动文件（`git diff --numstat`：3 文件 +210/−45）：

- `tool/coord2map.mjs`（+195/−44）：本批落地海岛 c3 灯塔室内终局与码头/海蚀柱收口。
  1. **终局继电器恢复**：删除 `FinaleRelay` 的 `StartDisabled=1`，修复 `FinaleTrigger.OnTrigger → FinaleRelay.Trigger` 死链；`TruckCheck` 保持 `StartDisabled=1`（由继电器 Enable 激活），链路为 `FinaleTrigger → FinaleRelay.Trigger → TruckCheck.Enable → TruckCheck.OnStartTouch → FinaleRelay2.Trigger → FinaleEnd.EndGame`。VMF 实体核对：`FinaleTrigger/FinaleRelay/TruckCheck/FinaleRelay2/FinaleEnd` 各 1 个，仅 `TruckCheck.startdisabled_1=1`，其余为 0。
  2. **灯塔室内曝光修复**：`_useLhFinale` 分支不再生成 `env_glow`（VMF `env_glow` 类实体计数 **0**）；灯塔室内灯改为暖色 `_light "255 205 150 90"`、`_distance "340"`（上灯保持 `"255 226 170 180"` / dist 900），消除室内灰白过曝。
  3. **新码头与救生艇**：显式迁至东南登陆滩 `p0=(1420,-1775) yaw0 len300 → p1=(1720,-1775)`，甲板顶 z60；救生艇侧靠栈桥右侧（along 20 / side −125），`models/props_urban/boat001.mdl` `origin "1740 -1900 58"` `angles "0 0 0"`（VMF 已核对）。
  4. **海蚀柱净空**：新增 `_dockGuard` 150u 净空（先抽随机数后 `continue`，保持 RNG 消费序列），码头 420u 内仅余 2 个岩石（距艇 296.3u / 310.3u），另保留 2 个远景海蚀柱。
- `tool/build_type_campaign.ps1`（+5/−1）：为 `island_c3` 绑定显式码头参数 `--island-dock-x 1420 --island-dock-y -1775 --island-dock-yaw 0 --island-dock-len 300`。
- `tool/r631_pack_final_campaigns.py`（+10/−0）：新增 `island_c3` 早期分支，直接取 `_r618_work\dictfix` 的最终字典版 BSP/NAV；island c1/c2 仍走原 R624/R628 产物路径。

灯塔室内（`.gen.stats.json.islandMeta.lighthouseChamber`）：`enabled=true, floorZ=1177, ceilingZ=1297, innerRadius=74, wallThickness=16, doorEdge=7, doorYaw=359, doorHeight=96, steps=1, radio="FinaleTrigger"`；底座 `top=1177, bottom=1046, drop=83`。海岛轮廓 `cove`：面积 23,317 m²、岸线 792 m、紧凑度 0.467、岬 3/湾 2、相对请求方形省 51.8%，灯塔位于“西侧三岬之西岬”178°。

## 二、正式编译、字典修复与 NAV

- **VMF**：`_r618_work\build\island_c3.vmf`，9,373,050 B，SHA256 `BF3FF3E61F77068B88A0BD8B95C5CD94CC12B9E562539BC78E719BEC73C8A9DC`；实体块 789；`brushAudit`: solids 2296 / faces 13318 / dupPlanes 0 / boundsOut 0 / maxCoord 10554.71 / badIds[]。
- **正式编译**（`stage_logs_rebuild3\stage_compile_report.json`）：vbsp 3.91 s（3 次尝试，第 3 次成功）、vvis 1.28 s、vrad `-both` 58.92 s，合计 **64.11 s**。编译态 BSP 21,616,564 B，SHA256 `24D6FF13E1E86CD802CE54E9995FA1194D605A54929D7EA44E9F9D97EF06D32B`。
- **字典修复**（`dictfix_c3.ps1`）：最终 BSP **23,108,500 B**（+1,491,936 B），SHA256 `2A682A4E7800719AF9582D0A56BF58C04256B7C2E2CA3CC4BFAD213B87E9F865`，含 `stringtable_dictionary`；NAV 头 `bsp_size` 已同步（`dict=True`, `DICT_SAVED`, `BATCH_ALL_OK=True`）。
- **最终 NAV**：4,141,321 B，SHA256 `D1CF74BA836532C32C4FC8758422200B7A125DCDB5EA635E47D41751260F9348`。
  - 引擎生成态（`navgen9\audit_gen.json`）：3373 区 / 14 块 / 主连通 99.32% / outside 23 / ladder 0；
  - 离线剪枝（`prune4\audit_after.json`）：3350 区 / 1 块 / 主连通 100.0% / outside 0 / ladder 0；
  - 严口径复跑（`dictfix\nav\audit_final.json`，已重跑覆盖早期误参条目，现仅 1 条有效记录）：3350 / 1 / 1.0 / 0 / 0，exit 0。
- **披露**：vrad 日志含 13 个 degenerate faces（非阻断，平行面告警 0，门禁 `light.vrad_parallel_warns<=0` PASS）；`FinaleRelay` 去 `StartDisabled` 为生成器级改动，见“风险与后续”。

## 三、灯塔室内探针与无人工干预终局功能实测

- **室内探针**（14:35:58–14:36:02，`_r618_work\logs\probe_lh\`：`h1_door_far.jpg`、`h2_door_near.jpg`、`h3_behind_radio.jpg`；主代理 Read）：三张均为暖色灰泥内墙与清晰可见的 `hamradio` 电台/室外景，修复前灰白过曝消失。
- **正式功能实测**（`_r618_work\run_func_island_r618.ps1`，已删除 U/O/M/N 人工 relay 指令，仅保留码头与灯塔无线电触发区传送）：
  - `READY=True after=16.8s`、`FG_READY=True`；
  - `PRE_DOCK_ALIVE=True PRE_DOCK_INTERMISSION=0`（码头触发区内停留不触发终局）；
  - `AFTER_TRIGGER_INTERMISSION=0 ALIVE=True`（触达电台后尚未回码头不结算）；
  - `POST_RADIO_DOCK_INTERMISSION=1 ALIVE=True`、`CONSOLE_END_HINTS=Going to intermission...`；
  - `FUNC_ISLAND_DONE pre_dock_alive=True post_dock_alive=True inter_pre=0 inter_trig=0 inter_post=1 PASS=True`。
  - 证据：`logs\func_island_r618\{g00_dock_outside..g07_post_radio_dock_9s}.jpg`（8 张，主代理 Read 拼板 `preview_iter3\func_sheet_iter3.jpg`）、`func_progress.log`；`archive\console_after.log` 11,048 B，fatal-like 0，“Going to intermission” 1 次。

## 四、54 机位最终实拍与终审修正（只调机位朝向，不改地图）

- 初始计划（基于 prune4 NAV 的 `plans\island_c3_r618c.json`）于 14:39:55–14:52:47 拍摄 54/54，wrapper 判废 0；但官方 `gate.ps1` 的 `shot_score.py`（`too_dark mean>=40`）判 **5 张过暗**：`glass_house/下` 25.32、`high_vista/下` 27.14、`shoreline/下` 35.28、`far_slope/下` 39.70、`east_dock/左` 34.68。均为近距离俯拍暗色岩石/草皮，不是黑屏/漏底。
- **主代理裁定按质量优先修正**：不动 BSP/NAV/灯光，只改这 5 台相机朝向并定点重拍（旧计划备份 `plans\island_c3_r618c_iter3_initial_p60.json`，旧 6 张与初始 `run_wide.json` 归档 `shots\island_c3\archive_superseded_iter3_6cam\`）：
  - 4 台 `下` 俯角 60°→32°；`east_dock/左` 俯角 4°→−8°（`plans\island_c3_r618c_fix5.json`，`shoot_iter3_fix5_run.log`），其中 4 张转亮（east_dock 56.7、shoreline 67.7、high_vista 51.1、far_slope 59.3），但 `glass_house/下` 仍 30.1（镜头正对暗崖壁，官方口径 31.87）。
  - 二次单拍：`glass_house/下` 转向开阔海面（后向 yaw −106.9°、俯角 26°），官方口径 mean **84.80**（`plans\island_c3_r618c_fix1.json`、`shoot_iter3_fix1_run.log`）。
- **最终 54 帧**：`shots\island_c3\key54\run_wide.json`——54/54 ok、判废 0、`mean_min=47.0 / mean_max=161.8`、暗像素最大占比 0.32、过曝最大占比 4.6%、54/54 抢前台成功。
  - 官方 `shot_score.py`（`preview_iter3\shot_score_key54_final.json`）：54 帧、整组 mean **97.66**、最亮过曝 worst **0.93%**（后向）、暗片 **0/54**、最暗 mean **48.02**。
- **目检**：主代理已 Read 全部 9 站×6 向拼板（`preview_iter3\sheet_<station>_iter3.jpg` 9 张）及九站前视总览 `sheet_front9_iter3.jpg`、码头六向 `sheet_east_dock_iter3.jpg`、功能拼板 `func_sheet_iter3.jpg`。结论：无黑屏/白雾/穿模；新码头木板 + 侧靠白艇 + 海面正常；灯塔室内暖光电台可见；终局结算面板出现；`east_dock/左` 近景草皮片边缘与地形网格缝为既有观感债（不阻断门禁），已如实记录。

## 五、最终门禁（`_r618_work\dictfix\gate_r618_final.json`）

- **QUALITY_SCORE = 100 / 100**（nav 25、mat 20、expo 15、door 15、vrad 10、roof 15）。
- 计数：**24 项 = 23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO**；唯一 INFO 为既有 `visual.facade_coverage>=60%（INFO）100%（5/5 栋）`。
- 关键项：材质主导 17.04%（`coord2map/brick`）、top3 45.46%、distinct 25、crosscheck 0pp；走廊重复 9.26% / 单组最大 0.35%；屋顶平面 0.00%；门净宽 56.0u（1 门）；雾 `end/farz 0.949`、`end/短边 0.600`、`fogmaxdensity 0.85`；family 5 类、屋顶形式 ridge2/slope2/mat3；NAV 3350 区 / 1 块 / 100.00% / outside 0（r494 严口径 pass）；vrad 平行告警 0；brush 光图零占比 18.4% / 面均亮 124.7 / 5979 面；vvis portals 8678（≤32768）；vbsp dup/bounds/notloaded = 0/0/0；gen dupPlanes 0；determinism 3/3；shot 两项见上节全部 PASS。
- 日志：`dictfix\gate_r618_final.log`、`gate_r618_final.json`（SHA256 `2D7CD1F8513BE4107A08B10D911FAF69E1B635D118B576BFB37D2C66A9E9906D`）。

## 六、island 战役 VPK 重打与六包汇总

- 命令：`python tool\r631_pack_final_campaigns.py --only island`（日志 `_r618_work\pack_island_final.log`），exit 0；旧包备份 `vpk_bak_20261226_150411_island_r631_campaign.vpk`（222,203,704 B）。
- 新包：`_r631_pack\island\island_r631_campaign.vpk` **221,995,888 B**，SHA256 `A7EAE6EBC051BBF556014F7B2AB5B8EC9171431E3E68F932680899D375D20B18`，65 条目（meta 3 / bsp 3 / nav 3 / vmt 18 / vtf 33 / asset 5），`ALL_MATCH=True`、`warnings_clean=True`、`conflicts=0`、`resolved_conflicts=0`、missing texture/material/model refs 全 0（官方材质引用 13、官方模型引用 76）。
- `_r631_pack\six_pack_summary_r631.json` 已更新：六包合计 **1,113,485,728 B / 412 条目**，6/6 ALL_MATCH、6/6 warnings_clean（较原汇总 1,113,693,544 B 仅少 island 包减小的 207,816 B）。
- 说明：本轮未把新 VPK 再挂载进游戏；功能实测使用的是最终 dictfix BSP/NAV 原样副本，VPK 校验为逐条目 SHA256/字节级 `ALL_MATCH`。

## 七、田类改造最终复核（R618 前半项）

- 最终门禁（`_r627_work\logs\final_gate_wheat_c{1,2,3}.json`）：三图均 **100/100**、23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO；NAV 终审 areas **2771 / 3036 / 3061**、comps 1、main 100%、outside 0；实拍 18/12/12 张全 ok、暗片 0，过曝 worst 1.15% / 0.01% / 1.02%，最暗 77.97 / 76.84 / 63.31。
- 作物与田块（`_r627_work\wheat\wheat_c{1,2,3}.gen.stats.json.farm`）：
  - c1：`dry`，fields 4、wheatFields 2，`cropCounts {wheat:410, corn:72, sugarcane:72}`；
  - c2：`paddy`，fields 3、paddyFields 3、paddyTiers 9、wheatFields 0，`cropCounts {rice:1301}`；
  - c3：`dry`，fields 4、wheatFields 1，`cropCounts {wheat:162, corn:234, rapeseed:162}`；
  - 三图 `paddyWheatCoexist=false`（水田/麦田互斥）。
- 作物外观与材质（详见 `reports\r619_m3_crop_readability.md`）：金色小麦平均 RGB **(207.0, 161.1, 62.2)**（旧 99.2/82.7/45.9）；修复 2×2×512 源图集被 4×4 硬切的劈板问题（`atlas_grid=2`）；5 作物参数与 4 套 1024 地表/水面材质落地，`cropCounts` 与互斥均由最终生成统计验证。

## 八、证据索引

| 类别 | 路径 |
|---|---|
| 最终 VMF / dictfix BSP / NAV | `_r618_work\build\island_c3.vmf`、`dictfix\bsp\island_c3.bsp`、`dictfix\nav\island_c3.nav` |
| 编译日志 | `_r618_work\stage_logs_rebuild3\stage_compile_report.json`、`vbsp_island_c3.retry2.log`、`vvis_island_c3.log`、`vrad_island_c3.log.both` |
| NAV 审计 | `_r618_work\dictfix\nav\audit_final.json`、`navgen9\audit_gen.json`、`prune4\audit_after.json` |
| 探针与功能实测 | `_r618_work\logs\probe_lh\h1..h3*.jpg`、`logs\func_island_r618\*`、`preview_iter3\func_sheet_iter3.jpg` |
| 实拍与拼板 | `_r618_work\shots\island_c3\key54\`（54 PNG + `run_wide.json`）、`preview_iter3\sheet_front9_iter3.jpg` 等 9 站拼板、`shot_score_key54_final.json` |
| 最终门禁 | `_r618_work\dictfix\gate_r618_final.json` / `.log` |
| VPK | `_r631_pack\island\island_r631_campaign.vpk`、`six_pack_summary_r631.json`、`_r618_work\pack_island_final.log` |
| 田类 | `_r627_work\logs\final_gate_wheat_c{1,2,3}.json`、`_r627_work\wheat\wheat_c{1,2,3}.gen.stats.json`、`reports\r619_m3_crop_readability.md` |
| 统计 | `reports\r618_final_closeout_stats.json` |

## 九、风险、披露与后续

1. **生成器级改动覆盖范围**：`FinaleRelay` 去 `StartDisabled=1` 是 `coord2map.mjs` 共用逻辑；本轮只重编 `island_c3`。city/wheat/maze/metro/bridge 与 island c1/c2 的既有 BSP 未重建，未逐一核验其终局 relay 是否使用旧 `StartDisabled`；新生成/重建地图自动受益。已追加队列项 **R633（READY）**：六类 18 图终局 relay 静态链路复核 + 受影响旧图排队重编。
2. **余留观感债（非阻断）**：草地/地形网格接缝、砖楼暗窗立面、`east_dock/左` 近景草皮片边缘；`glass_house/下` 为展现海面转向后向，非六向严格同底朝向，已在计划 meta 记录。
3. **推送口径**：本轮提交为本地精确提交；沿用本机已记录的 2026-12-26 用户“允许上传 GitHub”最新授权，在隐私复扫 HITS=0 后同步 `origin/main`，并核验远端 SHA 一致。
4. **环境**：全程本机 Windows；无 `left4dead2/vbsp/vvis/vrad` 残留；游戏 maps 临时 BSP/NAV 已移入 `_r618_work\game_maps_archive\`；无永久删除。