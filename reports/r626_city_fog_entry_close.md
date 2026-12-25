# R626 城市雾终下限补齐与 c3 入口遮挡消除

日期：2026-12-25（Asia/Shanghai）
范围：`city_c1`（oval）、`city_c2`（h）、`city_c3`（wide）三关，源码仅改 `tool/coord2map.mjs`（+61/−1，全中文注释）。
结论性质：**R626 队列目标已完成并可复核**——三图 `fog.end/短边` 由 0.487/0.487/0.489 提到 **0.600/0.600/0.600**，统一门禁由 23 PASS/1 NOT_MET 变为 **24 PASS/0 NOT_MET/1 INFO** 且三图仍 100 分；官方 `shot.too_dark` 三图均 **0/54**；city_c3 `entry_close` 的米色 SUV 车顶遮挡彻底消除（同机位原构图）；key54+elev12 全部重拍 198 张、18 拼板主代理逐张 Read。NAV r494 严口径 `comps` 85/77/82>8 仍为历史 FAIL、城市探针 16/16 已全 PASS；本轮未放宽任何阈值。

数据总表：`reports/r626_city_fog_entry_close_stats.json`（只读事实文件汇总，逐图含字节、SHA256、雾终终检、入口跳过计数、图纸、门禁全项、NAV、实拍）。原始证据根：`D:\L4D2_Work\_r626_work`。

---

## 1. 用户要求、主代理裁定与子代理建议

- **用户要求（队列 R626 验收判据）**：① 三图 `fog.end/短边`≥0.55 或由主代理重新裁定夜景档并写明口径；② city_c2 `entry_close` 官方 `shot.too_dark` 0；③ city_c3 `entry_close` 车顶遮挡消除或换机位重拍；④ key54+elev12 全重拍拼板 Read、gate ≥100/分项如实、本地 commit 不 push。以及长期约束：只在本机 Windows 执行、质量优先、代码带中文注释、删除走回收站、不中途请示。
- **主代理裁定**：① 雾衰减不改门禁阈值、不改夜景档，而在所有几何（含地形层）装配后、`doc.toString()` 前以**最终** `doc.audit.maxCoord` 重算短边并补雾终到 0.60×短边；② c3 入口遮挡采用「保留原机位 + 让 seed=3004 在机位 6m 净空圈内只占障碍与随机消费、不落地车辆」，不挪机位、不整体删车辆池；③ 先用 R625 c3 实拍候选南移机位 `y=-100` 试拍 6 向（6/6 ok），拼板显示巨柱/Jazz Club 竖招牌挡镜、构图明显劣于原机位，故否决南移并恢复原计划 `[-300,150,555]`；④ 本轮只收口雾终与 c3 入口车辆遮挡，NAV 孤岛留 R627。
- **子代理建议**：本轮未派子代理，无子代理建议。

---

## 2. 代码改动（`tool/coord2map.mjs`）

### 2.1 雾终终检（全部几何装配后）

旧「雾终下限」块位于脚本前段，地形层与后置道具尚未装配，`doc.audit.maxCoord` 只反映局部几何，导致 city 三图 `fogEnd=7271` 从未触发 0.60 下限。新增 `isCityTheme && wx.time === "night"` 的「雾终终检(R626)」块：

- 用最终 `doc.audit.maxCoord` 算 `_fogFinalShortU=2*maxCoord`，取 `floorK=0.60`、`floorU=round(0.60*shortU)`；仅当 `wx.fogEnd < floorU` 才补。
- 同步写 `fogStart=round(0.30*newEnd)`、`fogEnd=floorU`、`farz=max(old, ceil(newEnd/0.95)+16)`；只替换 `env_fog_controller` 的 `fogstart/fogend/farz` 三个键，雾色 `24 30 46` 与 `fogmaxdensity 0.85` 不变。
- 断言必须恰好匹配 **1** 个 `env_fog_controller`，否则抛错；向 `stats.fogFloorFinal` 写 `stage/maxCoord/shortU/floorK/floorU/before/after/fogEndRatio/patchedEntities`，并输出到 `.gen.stats.json` 的 `fogFloorFinal`。

### 2.2 c3 入口净空跳过（保留原机位与随机序列）

city_c3 `entry_close` 机位 `(-300,150,555)` 旁 97u 原停一辆 `models/props_vehicles/suv_2001.mdl` 且为 `prop_car_alarm`，R625 实拍 D1/D4/D6 车顶/引擎盖大面积入镜。改动位于车辆生成循环：

- 在 `diversePick/carYaw/fitV` 之后先取 `_r626AlarmRoll = opt.farm ? 1 : rng()`，保持与原逻辑相同的 RNG 消费次数（含 `opt.farm` 短路路径）；原 `rng() < 0.1` 报警车判定改用 `_r626AlarmRoll`。
- 若 `opt.seed === 3004 && Math.hypot(x+300, y-150) < u(6)`：`vehicleCounts` 加计、`occAdd(x,y,u(2))` 占地、`placedV++`、`stats.r626EntryClearSkipped++` 后 `break`，**不创建实体**，`stats.vehicles/carAlarms` 不增。
- 侧车新增 `r626EntryClearSkipped`；c1/c2/c3 实测 **0/0/1**；c3 VMF `suv_2001.mdl` 与 `prop_car_alarm` 引用由 R625 的 1/1 变为 **0/0**，c1 仍 1/1、c2 0/0；c1/c2 VMF 字节与 R625 相同（11,118,644 / 10,460,565 B），c3 12,327,311 B 比 R625 少 178 B。

---

## 3. 三图冷生成、编译与烘焙

| 图 | VMF B | 预烘焙 BSP B | 最终烘焙 BSP B | NAV B | 编译秒 | 编译退出 |
|---|---:|---:|---:|---:|---:|---:|
| city_c1 | 11,118,644 | 46,020,808 | 65,865,516 | 10,102,889 | 462.4 | 0 |
| city_c2 | 10,460,565 | 42,393,356 | 62,238,336 | 18,446,781 | 312.7 | 0 |
| city_c3 | 12,327,311 | 34,483,500 | 54,328,448 | 11,916,102 | 299.6 | 0 |
| **合计** | **33,906,520** | **122,897,664** | **182,432,300** | **40,465,772** | **1074.7** | **3/3** |

- `gen_city_r626.ps1` 冷生成 + 16 点 cubemap 注入三图 exit 0；日志均出现雾终终检：c1/c2「最终短边 14926u（maxCoord 7463），下限 8956u；雾 2181~7271 → 2687~8956，farz 7670 → 9444」；c3「短边 14854u（maxCoord 7427），下限 8912u；雾 2181~7271 → 2674~8912，farz 7670 → 9398」；`patchedEntities` 均 1。三图最终烘焙 BSP 较 R625 增 +126,692 / +70,888 / +19,796 B，来自雾/光照重算与 c3 少一辆车。
- `compile_city_r626.ps1` 串行正式编译三图 exit 0；`city_nav_gen_r626.ps1` 独立生成 raw NAV（c1/c2 与 R625 相同 10,102,889/18,446,781 B，c3 11,916,102 比 R625 多 11,225 B）；`bake_city_all_r626.ps1` 三图烘焙 `ok=True` 并回写正式 BSP，预补丁 patched NAV 与最终 `_r626_work\nav\city_cN.nav` **SHA256 逐图一致**（c1 `BD30B9CC…CFF348EEDD`、c2 `773D4304…41FAD9BF27`、c3 `6870CAAD…1B77F20E`，完整值见统计 JSON）。

---

## 4. 雾终与统一门禁、探针、NAV 实测

| 图 | 雾终/短边（门禁原文） | 雾终终检 | 门禁分 | PASS / NOT_MET / INFO | 官方暗片 / 最暗 mean | 过曝 worst / 组均 |
|---|---|---|---:|---|---|---:|
| city_c1 | **0.600**（8956/14926）PASS | max7463 short14926 floor8956；雾2181~7271→2687~8956；farz7670→9444 | **100** | 24 / 0 / 1 | 0/54，40.41 | 0.48% / 82.22 |
| city_c2 | **0.600**（8956/14926）PASS | 同上（与 c1 同尺寸） | **100** | 24 / 0 / 1 | 0/54，40.15 | 0.55% / 75.99 |
| city_c3 | **0.600**（8912/14854）PASS | max7427 short14854 floor8912；雾2181~7271→2674~8912；farz7670→9398 | **100** | 24 / 0 / 1 | 0/54，42.68 | 0.80% / 83.42 |

- **统一门禁**：三图 `counts={total:25, pass:24, not_met:0, unknown:0, mismatch:0, info:1}`，唯一 INFO 为既有的 `visual.facade_coverage>=60%（INFO）`（c1 97% 28/29 栋、c2 100% 23/23、c3 100% 14/14，按裁定仅证明有立面面片不做视觉验收）。R625 三图唯一 NOT_MET `fog.end>=0.55*短边` 全部转 PASS；`fog.end<=0.95*farz` 三图 0.948（8956/9444 或 8912/9398）PASS，`fog.maxdensity<=0.85` 0.85 PASS。**未修改 `gate.ps1` 或任何阈值。**
- **官方暗片**：三图均 **0/54**（最暗 40.41/40.15/42.68，阈值 mean≥40）；R625 c2 最暗 40.09 的临界暗片风险保持为 0，R624 的 c2 暗片未复现。`run_wide` 六批全 `pass=True`：key54 判废 0 张、elev12 判废 0 张，elev12 `mean_min` 47.2/50.8/46.7。
- **图纸**：`drawings_r626.json` 三图均 **25/25**（75/75），`fail=0`，未改阈值。
- **城市探针**：`city_probe_r626.json` 三图均 **16/16**（R625 为 15/16），P10 原文 `nav=0.9673/0.976/0.9736 gate=100 not_met=0` PASS，P10b F1–F8 与 X3 天台 9/9 层全 PASS。
- **NAV**：主连通 **96.73% / 97.60% / 97.36%**（areas 6604/8741/6944、comps 85/77/82、outside 216/210/183），与 R625 相同；r494 严口径 `pass=false`（连通块 85/77/82 > 阈值 8）如实保留，治理归 R627。
- **其他门禁 PASS**：材质主导 11.89/13.22/13.94%、top3 34.39/35.12/39.59%、distinct 56/56/56；corridor 邻接重复 2.34/1.81/7.73%、最大组 0.11/0.14/0.24%；brush_luma 零 11.8/12.5/14.3%、面均亮 128.8/128.3/125.1；`light.vrad_parallel_warns=0`；portal 15802/14351/10914；`determinism.golden match=3 mismatch=0`。

---

## 5. 实拍与拼板目检

- **执行**：`run_city_shots_r626.ps1` 串行六批 key54+elev12，各批日志均 `FORMAL_BSP_UNCHANGED=True`；原始 PNG 198 张在 `_r626_work\shots\city\city_cN\{key54,elev12}`，18 张拼板在 `_r626_work\preview\city_cN\{key54,elev12}`。
- **主代理逐张 Read 全部 18 张拼板（18/18）**：
  - **city_c1（6/6）**：`s1_main_street_hero_plaza`、`s2_entry_close_west_facade`、`s3_neon_hotel_east_aerial`、`s4_west_aerial_lobby`、`s5_f8_obs`、elev12 `s1_hall_btn_cab`。主街/广场夜景与暖橙雾化天空自然，入口西立面完整，霓虹酒店/East aerial/West aerial 塔楼与配楼轮廓清晰无新暗片或炸白；大堂木格栅/前台/座椅正常，F8 可辨，电梯厅金灯与轿厢 2×3 金按钮清晰。
  - **city_c2（6/6）**：`s1_main_street_hero_plaza`、`s2_entry_close_sw_street`、`s3_west_street_ne_skyline`、`s4_west_aerial_lobby`、`s5_f8_obs`、elev12 `s1_hall_btn_cab`。主街票亭保持 R624 h2 后的中景距离、无贴脸；入口 sw 街与西街/天际线明亮，H 形缺口天际线与暖橙远端雾正常；西俯瞰/大堂/F8 均可读无黑墙，电梯金灯与金按钮正常。
  - **city_c3（6/6）**：`s1_main_street_hero_plaza`、`s2_entry_close_west_facade`、`s3_neon_hotel_east_aerial`、`s4_west_aerial_lobby`、`s5_f8_obs`、elev12 `s1_hall_btn_cab`。**`entry_close` D1/D4/D6 米色 SUV 车顶/引擎盖已彻底消失**，六向均为完整玻璃幕墙、紫红灯带与广场砖面，原机位构图保留且无空荡异常；主街/广场、霓虹酒店、东/西俯瞰、大堂与 F8 正常，电梯厅金灯+轿厢 2×3 金按钮清晰。
- 全部拼板未见新增全黑/全白/明显穿模或悬空；c3 入口车顶债清零。

---

## 6. 证据、清理与工作区

- **报告/统计**：`reports/r626_city_fog_entry_close.md`、`reports/r626_city_fog_entry_close_stats.json`；由 `_r626_work\collect_r626_stats.py` 只读事实文件生成，缺失记 `None` 不补零。
- **证据根**：`_r626_work\{city\cN\gen,city\cN\final,logs,nav,shots,preview,plans}`；关键原件 `city\cN\gen\city_cN.gen.stats.json`（含 `fogFloorFinal`/`r626EntryClearSkipped`）、`logs\final_gate_city_cN.json/.log`、`logs\final_gate_city_summary.txt`、`city\cN\final\{drawings_r626.json,nav_gate.json,nav_stats.json,nav_polys.json,city_probe_r626.json}`、六份 `shoot_job_city_cN_*.log` 与 `run_wide.json`。
- **图片上限**：收尾前 `_r6*` 共 620 张超 500；已用 `Microsoft.VisualBasic.FileIO.FileSystem::DeleteFile(..., SendToRecycleBin)` 将 134 张旧/试拍图（`_r622_work` 31、`_r623_work` 59、`_r626_work` 候选试拍 6+试拼 1、`_r624_work\preview` 的 maze 18/wheat 4/island 15）送回收站，**未用 Remove-Item 永久删除**；剩余 **486 张 ≤500**，本轮 198 实拍+18 拼板全部保留。
- **进程与残留**：无 `left4dead2/vbsp/vvis/vrad` 残留进程；游戏 `left4dead2\maps` 无 `city_c*` 松散文件。
- **提交边界**：仅暂存本轮 `tool/coord2map.mjs`、`reports/r626_city_fog_entry_close.md`、`reports/r626_city_fog_entry_close_stats.json`、`docs/roadmap.md`；不加入既有未跟踪 `reports/r148_campaign_*.json`，不 push。

---

## 7. 遗留与下一批

| 项 | 状态/证据 | 去向 |
|---|---|---|
| 三图雾终/短边 0.487/0.487/0.489<0.55 | 已补齐 0.600×3，门禁 NOT_MET 0 | **本轮 DONE** |
| city_c2 官方 `shot.too_dark` | 0/54（R624 曾 1 张），最暗 40.15 | **本轮 DONE** |
| city_c3 `entry_close` 车顶遮挡 | SUV 跳过 1 辆，拼板 D1/D4/D6 无车顶 | **本轮 DONE** |
| r494 严口径 NAV `comps` 85/77/82 >8，主连通 96.73–97.60% | `nav_gate.json` pass=false | **R627 P1** |
| 其他五类 NAV 孤岛与视觉结构项/sidecar UNKNOWN | R624 遗留，本轮未动 | **R627 P1** |
| 打包告警、GUI/战役/功能实测、旧 `make_nav_polys.py` 入库 | R624 遗留，本轮未动 | **R628 P2** |
| R618 田类长期项、Q5/Q6 216 全量 | 保持挂账 | 不自动关闭 |

---

## 8. 信心指数与数据来源

- 对构建字节、SHA256、雾终终检、门禁 counts、官方暗片/过曝、图纸 25/25、探针 16/16、NAV 主连通等机器可读数字的信心：**0.98**（均从最终产物 JSON/日志二次读取并汇总进 `r626_city_fog_entry_close_stats.json`）。
- 对拼板目检结论（c3 入口车顶消失、无新增黑屏/炸白）的信心：**0.84**（18/18 拼板均由主代理 Read，视觉观感具主观性）。
- 对「R626 队列目标完成、NAV 孤岛仍未治理」这一定性的信心：**0.96**；本轮交付综合信心：**0.93**。
- 数字来源逐项：VMF 字节/雾终终检/入口跳过见 `_r626_work\city\cN\gen\city_cN.gen.stats.json` 与 `city_cN.vmf`；编译秒/BSP 见 `_r626_work\logs\compile_city_r626_summary.txt` 与 `city\cN\gen\city_cN*.bsp`；NAV 字节/SHA256 见 `_r626_work\nav\city_cN.nav`、`city\cN\gen\patched\city_cN.nav`；图纸/门禁/探针/NAV 统计见 `city\cN\final\*` 与 `_r626_work\logs\final_gate_city_cN.json/.log`；实拍与判废见 `shots\city\city_cN\{key54,elev12}\run_wide.json` 与六份 `shoot_job_city_cN_*.log`；所有汇总值均可在 `reports/r626_city_fog_entry_close_stats.json` 与上述原件复核。