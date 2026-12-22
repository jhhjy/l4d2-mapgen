# R603-Q5 批次 2：metro 视觉二轮 + M25 实机乘梯 + M26 评估 + city c1/c2/c3 二轮视觉收口报告

- 日期：2026-12-22（本机 Windows，LAPTOP-U7V51QTV；环境 `client:582478:3446342790182602`；本地提交不 push）
- 范围：Q5 剩余项中的 metro 二轮视觉（长椅/行李纸箱堆/白瓷砖高光）、M25 实机三层电梯验证、M26 第二车厢/第二组锁钥门评估、city c1/c2/c3 F8/大堂/店面板/空调盒二轮视觉重编与 54 机位实拍，以及 `env_cubemap` 排期记录
- 结论：
  - **metro c1/c2/c3 已完成新版生成 → 编译 → NAV 复用校验 → 36 机位实拍 → 24 项门禁 + Q5 探针**：三图 `QUALITY_SCORE=100/100`（22 PASS + 1 历史 `visual.family_ok` NOT_MET + 1 INFO，0 UNKNOWN/MISMATCH），Q5 探针 10/10 PASS；组均亮度 109.16 / 109.57 / 106.14（105–135 达标），过曝 worst 12.96% / 9.81% / 16.74%，暗片 0/36。
  - **M25 实机三层乘梯验证 PASS**：`m25_result.json` `pass=true`、`pass_probe=true`、`shots_ok=7`、`console_bad=[]`、`residual_process=[]`；电梯 `b3→b2→b1→b2→b3` 四段位移均 180.0u 匹配，7 张实拍全部成功。**诚实标注**：`b3/b2/b1_panel` 三张“面板照”实际拍到轿厢东侧混凝土内壁，按钮面板未在画面中明显成像；乘梯与楼层切换结论由候梯厅外景 + 三门开启动画 + POS 位移曲线共同证明，不冒称按钮特写。
  - **M26 评估完成、未实施**：主代理裁定 Q5 不硬塞第二废车厢/假钥匙门，详细冲突与后续方案见独立报告 `reports/r603_m26_eval.md`；M26 原验收仍欠 1 节车厢与 2 组真实锁钥，已在报告与队列中如实保留。
  - **city c1/c2/c3 均已完整走通新版生成 → 编译 → NAV 复用校验 → 54 机位实拍 → 门禁 + drawings/probe**：三图 `gate_r603c.json` 均 `QUALITY_SCORE=100/100`（23 PASS + 1 历史 fog NOT_MET + 1 INFO，0 UNKNOWN/MISMATCH），drawings 25/25，city probe 15/16（仅历史 P10 FAIL）；NAV 主连通 97.54% / 97.68% / 97.14%，过曝 worst 1.79% / 1.48% / 2.62%，暗片 0/54。c3 因旧基线刷数 8187/8192 逼近 vbsp `MAX_MAP_BRUSHES` 上限，按主代理裁定加 `--lobby-gate-style plain` 回退门厅门墙旧 4 刷木饰面，刷数回到 8187 后编译通过；其余 Q5 改动三图同源生效。
  - **`env_cubemap`/`buildcubemaps` 未实施**：按 `_r602_study\r602_city_night_plan.md` 第 ⑧ 节记录为独立 spike，原因与验收条件见本报告第 6 节。
- 区分：
  - 用户要求：只在本机 Windows 执行、本地提交不 push、所有代码带中文注释、质量优先、不设时间/额度上限、技术分歧由主代理直接裁定。
  - 主代理裁定：① metro 白瓷砖通过降反照率与降 phong 收高光，不靠降灯牺牲 M15 亮度；② M25 接受 7 张实拍 + 位移数值为验证闭环，面板照局限如实披露；③ M26 本轮只评估不硬塞；④ city c1 用最终 `$color` VMT 全量重拍，c2/c3 同链路补齐；⑤ c3 受 8192 刷子上限约束，显式 `--lobby-gate-style plain` 回退门墙旧 4 刷以保住其余 Q5 改动并过编译，c1/c2 保持默认 grille 不变；⑥ `env_cubemap` 留独立 R602c spike。
  - 子代理建议：无（本轮未调用子代理）。

## 1. metro 二轮视觉（Q5 ⑦，已落地 metro 三图）

### 1.1 代码与材质改动

- `tool/coord2map.mjs`：默认 `--metro-bench-model` 由 `models/props_urban/bench001.mdl` 改为官方地铁站室内椅 `models/props_trainstation/bench_indoor001a.mdl`。
- `tool/lib/metro.mjs`：
  - 长椅落位按模型包围盒区分抬升：`bench_indoor001a` 抬 20u、旧 `bench001` 仍抬 30u；修复 `targetname` 使用未计入首站的 `stats.metroHalls+1` 导致 `metro_bench_NaN` 的缺陷，改用 `_hallIdx+1`。
  - 每站候车带新增行李角 5 件纯视觉 `prop_dynamic solid=0`（`luggage_pile1` 1、`luggage1` 1、`luggage3` 1、`cardboard_box01` 1、`cardboard_box04` 1），目标名 `metro_wait_luggage`；位置固定在相邻长椅间隙、不消耗 rng、避开安全栏与过道。
- `tool/make_r603_metro_materials.py`：白瓷砖 A/B 反照率 `(226,226,220)/(216,226,232) → (214,215,210)/(206,216,223)`，phong `36/0.22 → 28/0.16`；`materials/coord2map/metro_wall_tile_a.vmt`、`metro_wall_tile_b.vmt` 同步更新（VTF 被 gitignore，由脚本重建并同步游戏目录）。
- 实体统计（Select-String VMF 直接计数）：三图均 `bench_indoor001a.mdl=13`、`metro_wait_luggage=15`、`metro_bench_NaN=0`。

### 1.2 三图产物与验证

| 图 | 主题 | VMF (B) | BSP (B) | NAV (B) | NAV 主连通（areas/comps/outside） | 组均 mean | 最曝 over% | 最暗帧 mean | 暗片 | gate |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| c1 | transfer | 4,873,306 | 26,154,008 | 1,003,612 | 98.52%（1893/12/28） | 109.16 | 12.96% | 53.88 | 0/36 | 100/100 |
| c2 | atrium | 4,971,824 | 26,245,944 | 1,130,330 | 98.72%（1952/12/25） | 109.57 | 9.81% | 70.49 | 0/36 | 100/100 |
| c3 | gallery | 4,960,838 | 26,219,008 | 1,199,692 | 98.25%（1881/14/33） | 106.14 | 16.74% | 55.84 | 0/36 | 100/100 |

- 三图 gate 均为 **24 项：22 PASS + 1 历史 `visual.family_ok>=5` NOT_MET（3 类 glass/metal/structure）+ 1 INFO，0 UNKNOWN/MISMATCH**；`light.vrad_parallel_warns<=0` PASS；门净空 56.0u；`determinism.golden` match=3 mismatch=0。
- 三图 Q5 探针 10/10 PASS（`M24_three_layers_nav_main`、`M24_two_stair_flights`、`M24_cycle_rank_ge3`、`M25_elevator_static`、`M26_wreck_car_geo`、`M26_side_alley_locked_doors`、`M28_open_grid_lights_dimmed`、`M28_hoarding_func_brush`、`M27_route_rendered`、`M31_overview_4halls_2shafts`）。
- 实拍：三图各 `36/36`、判废 0；均 `RESTORED final metro_cX bsp match=True`；console 在实拍前检查无 Error/FATAL/no matching navigation/leaked（仅历史良性 `Invalid counterterrorist spawnpoint`/metamod 提示）。
- 数字来源：组均/最曝/最暗/暗片来自各图 `score_cX.json`（`shot_score.py` 直接扫描 `shots\key36` 36 张）；NAV 来自各图 `nav_gate.json`/`nav_stats.json`/`nav_polys.json`；门禁来自各图 `gate_r603m.json`；BSP/VMF/NAV 大小来自 `gen\` 文件实际大小；探针来自 `metro_q5b_probe.json`。
- 目检（Read 拼板）：c1 `s1/s2/s6`、c2 `s1/s2/s6`、c3 `s1/s2/s4/s6` 均逐张查看：长椅已换成室内椅并落地；c1 蓝椅黑窗废车厢/白瓷砖、c2 橙线主题与行李箱+纸箱堆、c3 金色线主题行李角可见；白瓷砖保持洁白但无成片死白，无黑屏/白线框/穿模。**局限**：`metro_wait_luggage` 分布于各站候车带，key36 仅在部分站点入镜；不把单张拼板当作每站逐一目检。
- 证据根：`D:\L4D2_Work\_r603_q5b_c1|c2|c3\`（`gen\metro_cX.{vmf,bsp,json,gen.stats.json,gen.stats.log}`、`gen\patched\metro_cX.nav`、`shots\key36\`、`preview\key36\s1..s6.jpg`、`gate_r603m.json`、`metro_q5b_probe.json/.md`、`score_cX.json`、`nav_gate.json`、`nav_polys.json`、`logs\`）。

## 2. M25 实机三层电梯验证（PASS）

- 产物：`D:\L4D2_Work\_r603_q5_m25\m25_result.json`、`console_after.log`、`shots\m25_01..07_*.png`；驱动脚本 `repo\tool\r603_m25_elevator.py`（全中文注释）、游戏内 VScript `repo\tool\r603_m25_elevator.nut`。
- 结果行：`M25_RESULT PASS up1=True up2=True dn1=True dn2=True de=[180.0, 180.0, -180.0, -180.0] dz=[180.0, 180.0, -180.0, -180.0]`（`finished=2026-12-22 20:02:22`，`pass=true`，`pass_probe=true`，`shots_ok=7`，`console_bad=[]`，`residual_process=[]`，`error=""`）。
- 测试路线与实测：B3 候梯厅外景 → 进轿厢 → 按 B3 面板/等门 → 上行 B2（elev_z -528）开门实拍 → 上行 B1（elev_z -348）开门实拍 → 下行 B2 开/关 → 下行回 B3；主机随梯升降，四段位移均 180u，与 `info_elevator_floor` 三层标高差一致。`
- 7 张截图：`m25_01_ext_b3.png`（B3 候梯厅）、`m25_02_b3_door.png`、`m25_04_b2_door.png`、`m25_06_b1_door.png`（轿厢内朝西见对应站厅，b1 可见白瓷砖）均已 Read 目检；`m25_03_b3_panel.png`、`m25_05_b2_panel.png`、`m25_07_b1_panel.png` 为转向东侧所拍轿厢内壁，按钮面板不明显，属视觉局限（见结论与裁定）。
- 调试记录（均已解决）：
  1. `script_execute` 顶层无 `self` → 改为把 Think 闭包挂到 listen server 主机玩家 script scope；
  2. `RunScriptCode` 长字符串触发 `constant too long` → 改短顶层函数 + 闭包；
  3. `host.SetAngles()` 对主机镜头无效 → 新增 `M25Face(yaw)` 同时 `SnapEyeAngles` + `NetProps` 写 `m_angEyeAngles`；
  4. Windows PowerShell 5.1 无法运行 `capture-game.ps1`（`System.Drawing.Common` 缺失）→ Python 侧改用 `pwsh` 调截图脚本；截图均落 `D:\L4D2_Work\_r603_q5_m25\shots\`，不污染 Steam 根目录；
  5. metamod 插件加载失败为每局固有良性提示，预检仅豁免含 `metamod` 的一行，其余 `Unable to load` 仍报错。

## 3. M26 第二废车厢 / 第二组锁钥门评估（评估完成，未实施）

- 独立报告：`repo\reports\r603_m26_eval.md`（完整几何冲突、收益/回归面与后续方案）；证据同源 `D:\L4D2_Work\_r603_q5\M26_eval.md`。
- 现状：M26 原验收要求可进入 ≥2 节废车厢、≥1 条 alternate path、≥2 组锁钥；当前为 1 节废车厢（`hx-700..-200 × hy+215..+345`，两门中心 `hx-562/-256`）+ 1 条 B1 南侧巷 + 2 樘装饰锁门（无拾取/开锁脚本）。
- 主代理裁定：Q5 不硬塞第二车厢与假钥匙门。原因：南侧沿墙仅 199u 深，会与第二组梯洞 `stairWSHole=[hx-506,hy-352,hx-260,hy-148]` 和护栏冲突；西侧车位会与北车体角重叠并挡 B3 西墙站名灯箱；真实钥匙门需新增拾取逻辑、门配对、碰撞/NAV 调整与重拍，收益低于回归面。M26 验收欠账保持为 1 节车厢 + 2 组真锁钥，后续独立批次评估再动。

## 4. city c1/c2/c3 二轮视觉与 54 机位重拍

### 4.1 代码与材质改动

- `tool/lib/city_tower.mjs`：
  - F8 观景层补光：中心低强度冷白 `neonLight(0,0,1258,"214 228 255 85",620)` + 东南角暖白 `neonLight(600,-600,1238,"255 230 204 150",460)`。
  - F1 南门厅门墙改为深灰铝板底 + 双面竖向胡桃木格栅（8u 宽/20u 间距），门楣改深灰包板 + 拉丝钢标识牌；保持中央 192u 净宽、120u 净高。
  - 大堂 7 盏主洗墙灯色温 `255 224 178`→`255 236 210` 降低土黄感，并新增南门墙内侧 2 盏 `255 232 206 125/320` 洗墙灯。
- `tool/coord2map.mjs`：空调外机 `modelscale=0.68`、外挑距离 `t+12 → t+9`、安装高度 `3.6~5.0m → 5.55~6.65m`，不再压住首层店面玻璃。
- `tool/make_r567_shopglass.py` / `shop_glass.vmt`：重建平滑蓝灰玻璃贴图（去噪、去 bumpmap、低 phong）；二次调暗 `$selfillumtint [0.22 0.25 0.30]` 后 shoptest 变化很小，确认主因是 lightmap 反射，再加 `"$color" "[0.45 0.50 0.60]"` 并复测 shoptest 右向面板由偏白变为冷灰蓝玻璃、保留竖向纹理与货架剪影；VTF 未变（mean 70.77、699,280 B）。生成器自动同步仓库与游戏目录。

### 4.2 c1 构建、NAV、实拍与门禁

- 构建链路：`run_gen_r601.ps1`（seed 2001 保留 c1 参数）→ `run_compile_r601.ps1`（vbsp 第 6 次重试成功，vvis/vrad `-both` 完成，日志无 Error/FATAL/leaked）→ `run_nav_make_r601.ps1`（`navharness_run.log` `POST_BSP_BYTES=42549580 dict_in_bsp=True POST_NAV_BSP_SIZE=41055220 NAVHARNESS_OK=True`）→ `run_patch_nav_r601.ps1`（`NAV_PATCH_OK=1 old=41055220 new=41054972 bytes=15286622`）。
- 产物：VMF **14,326,343 B**；BSP **41,054,972 B**；patched NAV **15,286,622 B**（`gen\patched\city_c1.nav`）；NAV 主连通 **97.54%**（areas=8944 / comps=96 / outside=220，`r494` 严口径 96>8 仍显示 FAIL，正式门禁判据 `nav.main_ratio>=0.95` 为 PASS，与 Q3 基线数值一致）。
- 实拍：在最终 `$color "[0.45 0.50 0.60]"` shop_glass VMT 下重拍 `shots\key54` 54/54（前缀 `r603d`，判废 0，`RESTORED final city_c1 bsp match=True`）；旧 Q3 54 张前缀 `r603c` 先移至 `shots\archive\r603c_q3\` 避免门禁扫描混入旧图，结算后为守图片 500 张上限已将该归档送回收站；旧 Q3 `gate_r603c*`/`city_probe_r603c*` 备份为 `*_q3bak.*`。
- 门禁（`gate_r603c.json`，生成时间 2026-12-22 20:41:31）：**QUALITY_SCORE=100/100**，25 项中 **23 PASS + 1 历史 `fog.end>=0.55*短边` NOT_MET（0.487）+ 1 INFO，0 UNKNOWN/MISMATCH**。关键项：`mat.dominant=13.95% / top3=39.87% / distinct=53`；`light.vrad_parallel_warns=0`；`light.brush_luma` 零 12.9% / 面均亮 127.6 / 16743 面；`gen.brush_planes_unique dupPlanes=0 solids=8167`（距 8192 上限余量 25，提醒 c2/c3 重编需盯上限）；`vvis.portal=14920`；`shot.overexposed` worst **1.79%**（54 张，整组 mean **78.88**）；`shot.too_dark` 暗片 0/54，最暗 `r603d_shot_r592_c1_u_-2450.0_750.0_560.0_上.png` mean **41.37**；`determinism.golden` match=3 mismatch=0；`drawings.r603` **25/25 PASS**。
- `r564_city_probe.py`（`city_probe_r603c.json`）：**15 PASS / 1 FAIL**，仅历史 P10 FAIL（`nav=0.9754 gate=100 not_met=1`，因历史 fog NOT_MET 仍然计入）；P10b 主分量 F1–F8 每层 area≥1 已 PASS。
- 目检（Read 9 张拼板）：`s1 main_street` 店面玻璃已变为冷灰蓝半透面板并保留货架/窗框剪影，空调外机缩小并抬到 5.55–6.65m 不再压橱窗，无白斑噪点；`s3 entry_close` 近景立面干净、外机高位；`s5 neon_hotel` 霓虹可读；`s8 lobby` 南门墙深灰铝板+竖向木格栅与门楣标识层次清晰，地面由土黄转中性灰；`s9 f8_obs` 后向亮度仍偏暗但已明显高于旧版 37.1（约 54 级，可辨天花/家具轮廓，未撞暗片门槛）；`s2/s4/s6/s7` 航拍与立面复核见第 5 节。
- 证据根：`D:\L4D2_Work\_r603_city_c1\{gen\city_c1.vmf,gen\city_c1.bsp,gen\patched\city_c1.nav,gen\navgen\city_c1.gen.nav,gen\stage_logs\*,gate_r603c.json,drawings_r603.json,city_probe_r603c.json,shots\key54\run_wide.json,preview\key54\s1..s9.jpg,logs\shoot_r603d_final.out,logs\gate_r603c.log,logs\probe_r603c.log,logs\gate_probe.out}\`。

### 4.3 c2 构建、NAV、实拍与门禁（全链完成）

- 构建链路：`run_gen_r601.ps1`（seed 2002）→ `run_compile_r601.ps1`（vbsp 重试 6 次成功，vvis 9.57s，vrad HDR 非空回退 `-both` 316.13s，总 331.8s）→ `run_nav_make_r601.ps1`（约 5.5min，`navharness_run.log` 记 `POST_BSP_BYTES=39671864 dict_in_bsp=True POST_NAV_BSP_SIZE=38177548 NAVHARNESS_OK=True`，`NAV_COPIED=16601694`）→ `run_patch_nav_r601.ps1`（`NAV_PATCH_OK=1 old=38177548 new=38177304 bytes=16601694`）。
- 产物：VMF **13,955,827 B**；BSP **38,177,304 B**；patched NAV **16,601,694 B**；NAV 主连通 **97.68%**（areas=8886 / comps=91 / outside=206，`r494` 严口径 FAIL 与历史一致，正式门禁 `nav.main_ratio>=0.95` PASS）。
- 实拍：`shots\key54` 54/54 判废 0，`RESTORED final city_c2 bsp match=True`；旧 Q3 54 张先归档后按图片 500 张上限送回收站，旧 gate/probe/drawings 备份 `*_q3bak.*`。
- 门禁（`gate_r603c.json`，生成时间 2026-12-22 21:15:28）：**QUALITY_SCORE=100/100**，25 项 **23 PASS + 1 历史 fog NOT_MET（0.487）+ 1 INFO，0 UNKNOWN/MISMATCH**。关键项：`mat.dominant=13.52% / top3=40.26% / distinct=54`；`light.vrad_parallel_warns=0`；`light.brush_luma` 零 13.5% / 面均亮 126.7 / 15390 面；`gen.brush_planes_unique dupPlanes=0 solids=7964`；`vvis.portal=13055`；`shot.overexposed` worst **1.48%**（`r603d_shot_r599_c2_b_-300.0_150.0_555.0_后.png`）/整组 mean **78.38**；`shot.too_dark` 暗片 0/54，最暗 `r603d_shot_r599_c2_l_3600.0_-400.0_3683.0_左.png` mean **42.08**；drawings 25/25；probe **15/16** 仅历史 P10（`nav=0.9768 gate=100 not_met=1`）。
- 目检（Read 拼板 `s1/s2/s8/s9` 等）：`s1` 右侧店面冷灰蓝玻璃与高位外机、无白斑；`s2` 广场正常；`s8` 大堂铝板+木格栅、中性灰地面；`s9` F8 后向偏暗但可读（与 c1 类似）。
- 证据根：`D:\L4D2_Work\_r603_city_c2\{gen\city_c2.vmf,gen\city_c2.bsp,gen\patched\city_c2.nav,gate_r603c.json,drawings_r603.json,city_probe_r603c.json,nav_gate.json,nav_stats.json,nav_polys.json,shots\key54\*,preview\key54\s1..s9.jpg,logs\{q5b_gen.out,q5b_compile.out,q5b_navmake.out,q5b_patch.out,shoot_r603d.out,q5b_gate_probe.out}}\`。

### 4.4 c3 构建、`MAX_MAP_BRUSHES` 阻塞修复、实拍与门禁（全链完成）

- 阻塞事实：旧 Q3 gate 备份 `gate_r603c_q3bak.json` 记 c3 solids=8187；Q5 新增双面木格栅使每图 +26 刷（c1 8141→8167，c2 7938→7964，c3 8187→8213），c3 首次生成后 `brushAudit.solids=8213`，`run_compile_r601.ps1` 的 vbsp 连续 6 次 `0xC0000005`，`gen\stage_logs\vbsp_city_c3.retry5.log` 明确 `Brush 58603: nummapbrushes == MAX_MAP_BRUSHES` / `Texture: coord2map/ground_sidewalk_c`，未产出新 BSP。
- 修复过程：在 `tool/coord2map.mjs` 新增 `--lobby-gate-style`（默认 `grille`；仅 `plain` 回退旧 4 刷木饰面），在 `tool/lib/city_tower.mjs` 的 `gate wall` 分支按 `ctx.lobbyGateStyle==="plain"` 走旧翼墙/门楣/拉丝钢牌四刷，并把该字段经 `layoutForFloor` ctx 透传（首轮只传 `buildCityTower` 未透传子 ctx，VMF 仍 8213，定位后补齐）。c3 `run_gen_r601.ps1` 追加 `--lobby-gate-style plain` 重建后 `brushAudit.solids=8187/faces=48850/VMF 14,366,583 B`，距 8192 上限余 5 刷。默认 `grille` 路径代码与 c1/c2 编译产物一致，未改动 c1/c2 默认输出。
- 构建链路：`run_compile_r601.ps1`（vbsp 6 次重试后成功 6.68s，vvis 14.04s，vrad 381.96s，总 402.68s，BSP 中间 42,099,368 B）→ `run_nav_make_r601.ps1`（`NAVHARNESS_OK=True`，`POST_BSP_BYTES=43593408 dict_in_bsp=True POST_NAV_BSP_SIZE=42099368`，`NAV_COPIED=16195436`）→ `run_patch_nav_r601.ps1`（`NAV_PATCH_OK=1 old=42099368 new=42099124 bytes=16195436`）。
- 产物：VMF **14,366,583 B**；最终 BSP **42,099,124 B**；patched NAV **16,195,436 B**；NAV 主连通 **97.14%**（areas=8993 / comps=95 / outside=257，`r494` 严口径 FAIL 与历史一致，正式门禁 PASS）。
- 实拍：`shots\key54` 54/54 判废 0，`RESTORED final city_c3 bsp match=True`；旧 Q3 54 张与 `old_shoots` 77 张先归档隔离、随后按图片 500 张上限送回收站，旧 gate/probe/drawings 备份 `*_q3bak.*`；本轮 Q5 工作目录图片结算 395 张（<500）。
- 门禁（`gate_r603c.json`，生成时间 2026-12-22 21:58:16）：**QUALITY_SCORE=100/100**，25 项 **23 PASS + 1 历史 fog NOT_MET（0.487）+ 1 INFO，0 UNKNOWN/MISMATCH**。关键项：`mat.dominant=13.36% / top3=39.86% / distinct=53`；`light.vrad_parallel_warns=0`；`light.brush_luma` 零 12.5% / 面均亮 127.1 / 16865 面；`gen.brush_planes_unique dupPlanes=0 solids=8187`；`vvis.portal=15267`；`shot.overexposed` worst **2.62%**（`r603d_shot_r599_c3_b_200.0_0.0_563.0_后.png`）/整组 mean **78.54**；`shot.too_dark` 暗片 0/54，最暗 `r603d_shot_r599_c3_u_-2450.0_750.0_560.0_上.png` mean **41.30**；drawings 25/25；probe **15/16** 仅历史 P10（`nav=0.9714 gate=100 not_met=1`）。
- 目检（Read 拼板 `s1/s2/s4/s6/s8/s9`）：`s1` 主街冷灰蓝店面板、霓虹与高位外机正常；`s2/s4` 广场与西立面（NEON HOTEL / 霓虹酒店）清晰；`s8` 大堂门厅因 plain 回退呈整面暖木饰面翼墙+深灰门框，室内地面中性灰、竖向木条装饰墙与沙发正常；`s9` F8 偏暗但可读；`s6` 俯瞰边缘仍见历史巨浅灰平板。
- 证据根：`D:\L4D2_Work\_r603_city_c3\{gen\city_c3.vmf,gen\city_c3.bsp,gen\patched\city_c3.nav,gen\stage_logs\*,gate_r603c.json,drawings_r603.json,city_probe_r603c.json,nav_gate.json,nav_stats.json,nav_polys.json,shots\key54\*,preview\key54\s1..s9.jpg,logs\{q5b_gen.out,q5b_compile.out,q5b_navmake.out,q5b_patch.out,shoot_r603d.out,q5b_gate_probe.out},gate_r603c_q3bak.json}\`。

### 4.5 city 三图最终汇总

| 图 | VMF (B) | 最终 BSP (B) | patched NAV (B) | NAV 主连通（areas/comps/outside） | 组均 mean | 最曝 over% | 最暗帧 mean | 暗片 | solids | gate |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| c1 | 14,326,343 | 41,054,972 | 15,286,622 | 97.54%（8944/96/220） | 78.88 | 1.79% | 41.37 | 0/54 | 8167 | 100/100 |
| c2 | 13,955,827 | 38,177,304 | 16,601,694 | 97.68%（8886/91/206） | 78.38 | 1.48% | 42.08 | 0/54 | 7964 | 100/100 |
| c3 | 14,366,583 | 42,099,124 | 16,195,436 | 97.14%（8993/95/257） | 78.54 | 2.62% | 41.30 | 0/54 | 8187 | 100/100 |

## 5. 亮窗三档复核与 city 其余遗留

- 亮窗三档复核对象：c1 新 `r603d` 拼板 `s1 main_street / s4 west_facade / s6 east_aerial / s7 west_aerial`（已 Read）。观察：高层幕墙以冷蓝反光玻璃为主、亮窗呈稀疏条带/零星格，无一整面爆白；裙房店面与酒店入口为局部暖白/霓虹洗亮，与高空冷蓝形成层次；航拍中远塔亮窗密度低于近景灯带，未见大片过曝（全组过曝 worst 1.79%）。复核结论：**亮窗三档仍保持，未发现亮窗退化**。
- 仍在/未改：棕色空调外机仅缩到 0.68 并抬高 5.55–6.65m，仍是官方 `air_conditioner001` 原模型，未换模型/材质；白斑点店面问题经 `shop_glass` 平滑玻璃替换后在三图新拼板已不明显（如实表述为“明显改善/基本消失”，不宣称逐像素验证）。三图 F8 后向亮度较旧版 37.1 提升到约 54 级，仍属偏暗但高于暗片门槛 40，是否继续提亮/改构图留待下一批评估；c1/c3 航拍仍见一块巨大浅灰平板（历史俯瞰边缘巨平面未修，不属亮窗问题）。
- city c3 门厅门墙因 8192 刷子硬上限使用 `--lobby-gate-style plain` 回退旧 4 刷木饰面，因此 c3 大堂门墙与 c1/c2 的深灰铝板+木格栅样式不同；这是受引擎上限约束的显式兼容分支，后续若要三图统一格栅需先合并/削减其他刷子再重编 c3（成本高，本轮不强行返工）。
- 安全屋红砖墙入镜、metro 每站逐一目检：本轮未单独改动/未逐站全量目检，保留在 Q5 未完成项。

## 6. `env_cubemap` / `buildcubemaps` 排期与未实施原因

- 结论：本轮未实施，按 `_r602_study\r602_city_night_plan.md` 第 ⑧ 节作为独立 spike（建议编号 R602c，独立测试副本先行，不进主线）。
- 原因：① L4D2 `buildcubemaps` 为 launcher-only、会改写 `maps\<map>.bsp`、重编/改名即失效，必须自动化 + 可回滚且不能与编译主线并行；② 反射可能抬高玻璃/金属面过曝，需要 `$envmapsaturation`/`envmaptint` 配合并重跑全量曝光门禁；③ 本轮已有 metro 三图 + city c1 的编译/游戏占线，按“同一时刻一个编译进程、一个游戏实例”规则不插入高风险管线实验。
- 后续验收条件：独立副本加 12–16 个 `env_cubemap`（四立面/南入口/1F 大堂/F5/F7/F8/广场/F3 廊桥/主街），进图 VScript 设 `building_cubemaps 1`（配合 `mat_specular 0`）烘入 BSP；记录 BSP 体积变化、`s1/s4/s8` 玻璃出现城市灯/室内倒影、console 无 cubemap 报错、门禁不回退后，才允许进主线并重生成三图。
- 证据：`D:\L4D2_Work\_r602_study\r602_city_night_plan.md`（第 ⑧ 节与 2.1 风险条目）。

## 7. 复现入口（仓库根 `D:\L4D2_Work\repo`）

- metro 生成+编译：`D:\L4D2_Work\_r603_q5\run_metro_gen_build.ps1 -Idx 1 -Seed 2011 -Variant 0 -Scale 1.00`（c2=Idx 2/2012/1/1.04，c3=Idx 3/2013/2/1.08）；之后各图 `run_patch_nav.ps1`（复用 Q4 `gen.nav`，几何/碰撞未变）→ `run_shoot.ps1 -Prefix r603q5b_cX -Plan <w>\plan_key36.json -Expect 36` → `gate.ps1 ... -Json <w>\gate_r603m.json` → `python tool\lightprobe\shot_score.py <w>\shots\key36 --json <w>\score_cX.json` → `python tool\r603_metro_q4_probe.py ... --nav <w>\gen\patched\metro_cX.nav --overview <q4>\gen\metro_cX_overview.json`。
- M25 实机：`python tool\r603_m25_elevator.py`（自动部署 nut/cfg、启动 `sgmb_metro_c1`、走 `M25Think` 时间线、用 `pwsh` 截 7 图、解析 POS 与位移并还原文件）。
- city c1/c2/c3：均按 `_r603_city_cX\run_gen_r601.ps1` → `run_compile_r601.ps1` → `run_nav_make_r601.ps1` → `run_patch_nav_r601.ps1` → `run_shoot_r601.ps1 -Prefix r603d` → `run_gate_probe_r601.ps1` 复现；c3 的 `run_gen_r601.ps1` 额外带 `--lobby-gate-style plain`。
- 材质：`python tool\make_r567_shopglass.py`（shop_glass 同步 repo/game）；`python tool\make_r603_metro_materials.py`（metro 21 材质同步 repo/game）。

## 8. 未完成项（Q5 继续保持 IN_PROGRESS）

1. city 三图全链已补齐；剩余视觉欠账为 F8 后向偏暗、棕色空调盒原模型、历史航拍巨灰平板、c3 门墙 plain 与 c1/c2 grille 样式不统一。
2. metro 安全屋红砖墙入镜未单独改动；行李角/长椅仅 key36 部分站点入镜，未逐站逐一目检。
3. M26 原验收仍欠第二废车厢与第二组真实锁钥（本轮评估完成、未实施）。
4. `env_cubemap`/`buildcubemaps` 独立 spike 未实施（已完成可行性/排期记录）。
5. Q6 规定的 216 全量实拍未做。

## 9. 信心指数

- **9.0/10**：metro 三图、M25、city c1/c2/c3 的 JSON/实拍/门禁数字均由本轮亲自读取核对；扣分项为 M25 面板照视觉局限、c3 门墙样式兼容回退、M26/env_cubemap/Q6 未实施，均已在文中如实披露、不冒称完成。