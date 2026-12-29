# R687 精修轮：metro_c3 北侧环带遮挡收口 + 全战役 `func_brush` 无效 `solid` 键只读审计 + R685 视频学习线归档

- 执行环境：本机 Windows 主机，`D:\L4D2_Work\repo`。
- 门禁：`guard.ps1 -Action begin` 成功取锁，收尾已 `end` 释放。
- 用户授权/偏好：只在本机 Windows 执行、本地提交不 push、所有代码带中文注释、质量优先、不设时间和额度上限、技术裁定由主代理直接作出、每轮至少一条只读学习线。
- 只读约束：除 metro_c3 经批准的环带视觉坐标内收外，本轮**未修改** island/wheat/maze/metro 其他生成器与任何已验收 canonical 图；全战役 `solid` 键审计为只读扫描。

## 0. 本轮结论速览

1. **metro_c3 北侧地贴遮挡已收口**：不改 `trigger_finale`/`TruckCheck`/`0x8000` 属性盒/碰撞/NAV 拓扑，仅把环带四条视觉地贴的北边界从原 `y=2828` 内收到 `y=2749`（`_mo2.rescueAttr` 北界、玻璃屏蔽门立柱南面 0.6u 净空），北横条 `y=2743..2749`、东西竖条同步止于 `y=2743`，形成完整闭合矩形；实机 7 机位探针 PASS（`ok=true reason=guide_visual_ok elapsed_sec=105.0`，7/7 机位出图、`script_errors=[]`），新增西北角 `ring_nw_corner` 与改位后 `ring_north` 均见北侧地贴连续可见。静态审计 VMF 28/28、NAV 17/17、BSP 12/12 全 PASS，NAV 仍 1773 区/45 分量/最大 1714、0x40 171 区/101 平地/1,011,875 u²/out_of_box 13、0x8000 15 平地全 -724；`metro_campaign.vpk` 仅替换 `maps/metro_c3.bsp`/`.nav`，92 条、其余 90 条与 R686 逐字节一致（新 SHA256 `093d82d1…`）。
2. **全战役 `func_brush` 无效 `solid` 键只读审计完成**：源码扫到 **11 处调用点**（`coord2map.mjs` 7 处、`lib/metro.mjs` 2 处、`make_maze_alone.py` 2 处）；9 套 27 张成品 BSP 实体块复核确认 **4 套 10 图共 357 个 `func_brush` 带无效 `solid` 键**：island 297（每图 99 个 `island_sea`，`solid:"0"`）、wheat_c2 33（`farm_paddy_*`，`solid:"0"`）、metro 三图共 9（2 keycard + 1 warnstrip/图，`solid:"0"`）、maze 三图共 18（`maze_spikes_*`/`maze_rhythm_spikes`，实为无效 `solid:"2"`，与 `solid:"0"` 同类）。city/highrise/bridge/cruise/skyisle 五套 15 图 **0** 个。逐处清单/风险/分战役修补顺序见第 2 节与 `reports/r687_solid_key_audit.json`；本轮未改这些已验收 canonical 图。
3. **R685 视频学习线已收口并归档**：原挂起学习线 `o_00047nSdSak` 已在 VM 会话项目目录落盘 `_r685_video_study`（399 候选/352 L4D2/399 弹幕/12 下载/4 深度分析，缺口 ≥659 条已在报告标注 <7 分）；本轮将其压缩包（14 MB，排除 3.0 GB 原始 mp4 与 `audio16k.wav`）经上传链接下载到 `D:\L4D2_Work\_r687_work\_r685_video_study\` 归档，并把主报告 `r685_video_study_report.md` 与 `r685_video_catalog.json` 复制进 `repo/reports`（`r687_study_video_full_r685.md`、`r687_study_video_full_r685_catalog.json`）。学习报告明确说明其为**阶段 v1.0**，未把 4/352 深度覆盖率伪装成全量看完。

---

## 1. metro_c3 北侧环带视觉收口

### 1.1 遮挡根因（VMF 只读几何证据）

- 站台北侧既有玻璃屏蔽门/台基：`window_glass` 刷体约 `y=2755.6..2759.6`，立柱 `metalwall003a` 在 `x=3978.5..3992.5`、`x=4160.5..4174.5` 等处且南面到 `y=2749.6`，玻璃/立柱顶面高约至 `z=-672..-684`；其北侧还有抬高平台边带（约 `y=2801.6..2837.6`，NAV 抬升约 3~4.5u）。
- R686 环带地贴原坐标：竖条 `x=3860..3866` / `4284..4290`，`y=2610..2828`；横条 `y=2604..2610` / `2822..2828`，`x=3876..4274`。北横条 `y=2822..2828` 落在玻璃屏蔽门以北的抬高台面内，从站台可走面（尤其 `ring_north` 机位）被玻璃台基完全遮挡；西竖条北段 `y>2757` 也被玻璃截断。
- 可行走/救援语义：`0x8000` 救援属性区北界为 `y=2749`（NAV 15 个平地 area 全部 `z=-724.0` 落在其内），玻璃立柱南面 `y=2749.6`；原环带 `ring` 北界 `y=2838` 属于列车登车触发盒外沿，用于 `TruckCheck` 触发，不应因视觉问题改动。

### 1.2 候选方案评估（主代理裁定，质量优先）

| 方案 | 做法 | 优点 | 问题 | 裁定 |
|---|---|---|---|---:|
| A 两段翼条避让 | 北横条拆成屏门左右两段，绕开中间玻璃/台基 | 不动屏门本体 | 中间断线，导视环带失去闭合感；玩家从站台中轴看仍是“缺一边”，且西竖条北段仍可能被截断 | 不采用 |
| B 台基/屏门顶面 | 把北横条贴到屏门顶面 `z≈-684` 或抬高台面 `z≈-718` | 避开屏门正面遮挡 | 脱离“地面导视”语义；屏门顶面可被攀爬/误认踏面；与属性区/可走面不重合，视觉漂浮 | 不采用 |
| **C 整体北边界内收（采用）** | 北外边取 `rescueAttr` 北界 `y=2749`，北横条 `y=2743..2749`，东西竖条同步截短到 `y=2743` | 四边完整闭合；全部位于 `z=-724` 站台平地；紧贴屏门南侧但留 0.6u 净空；与 `0x8000` 救援区北界视觉一致 | 环带北缘视觉比原触发盒浅 89u（但触发盒/救援语义不变，视觉只标可走区） | **采用** |

### 1.3 源码改动（`tool/coord2map.mjs`）

- 在环带段新增 `_ringNorthY = _mo2.rescueAttr[4]`（=2749），并加中文注释说明 R687 根因、备选 A/B 不采用原因、C 方案边界。
- 环带同名两个 `func_brush` 仍共 4 条 brush，全部 `solidity:"1"`（Never Solid）、`spawnflags:"0"`、`disableshadows:"1"`、无输出、无碰撞、z=`-723.67..-723.37`（站台面 -724 上方 0.3~0.6u）：
  - 东西竖条：`x=3860..3866` 与 `4284..4290`，`y=2610..2743`（原到 2828）；
  - 南横条不变：`x=3876..4274`，`y=2604..2610`；
  - 北横条：`x=3876..4274`，`y=2743..2749`（原 2822..2828）。
- `stats.metroFinaleGuide` 新增 `visualRing: [_gx0, _gy0, _gx1, _ringNorthY]`，与 `ring` 原触发坐标分开记录；`ring`/`rescueAttr`/`TruckCheck` 计算未动。
- 审计门槛：R687 静态审计新增 `guide_ring_visible_south_of_screen_ok`，要求环带两实体 bbox 北界 `<=2749.01`、南界 `>=2603.99`（已 PASS，见 `logs/static_audit_r687.json`）。

### 1.4 静态/NAV/BSP 审计结果（R687 独立输出目录 `_r687_work/out_r687/metro`）

| 项 | R687 值 | 说明/来源 |
|---|---|---|
| VMF 大小 / SHA256 | 5,255,951 B / `8092d1bd2375527fe9c10feb71aab605d92b153befe2f4f0385d81c8e8e68e6a` | `logs/static_audit_r687.json` |
| BSP 大小 / SHA256 | 18,113,924 B / `e0b26faecb003d3ccb470c1710d7bc12e00acc2a44f68619577267c798927670` | 编译后 + nav_generate 重烘 |
| NAV 大小 / SHA256 | 1,700,412 B / `1a46ef3aab088d866b8bf25438afcfb962c996860ad0d270b857be0a5088f5aa` | 与 R686 字节大小一致，拓扑门禁 PASS |
| c1/c2 canonical VMF SHA | `3bb05073…` / `1b1c7469…` | 与 R686 审计值逐位相同，`c1_c2_canonical_ok=true` |
| VMF 检查 | 28/28 PASS | `trigger_finale=1`、`game_end=0`、`attr_rescue_bbox_ok`、`truck_check_bbox_ok`、`metro_pre_supplies_eq3`、`guide_ring_visible_south_of_screen_ok` 等 |
| NAV 检查 | 17/17 PASS | 1773 区 / 45 分量 / 最大 1714；0x40 171 区 / 101 平地 / 1,011,875 u² / out_of_box=13 / upper=0；0x8000 15 平地区全 z=-724.0、out_of_ring=0；171/171 0x40 区到环带 BFS 可达 |
| BSP 检查 | 12/12 PASS | `FinaleTrigger=1`、`TruckCheck=1`、`attr_finale_room=1`、`attr_rescue_vehicle=1`、`metro_train_4_1=1`、`metro_finale_guide_*=2/1…`；13 个 `func_brush` = 10 个导视（`solidity=1`）+ 2 keycard + 1 warnstrip（legacy 无效键另见第 2 节） |
| 环带 bbox | 竖条 `[3860,2610,-723.7 .. 4290,2743,-723.4]`；横条 `[3866,2604,-723.7 .. 4284,2749,-723.4]` | `vmf.guide_ring_bboxes` |
| 其他 | 4 个 0x8040 站位仍 flat：area49 / 452 / 454 / 38；预补给 3 件仍在 room area12 | 与 R686 基线一致 |

### 1.5 实机复拍（7 机位）

- 探针：`_r687_work/r687_guide_visual_probe.py` + `.nut`（复制自 R686 探针并改输出目录/标记；新增第 7 机位）。
- 结果文件：`_r687_work/logs/guide_visual_result_metro_c3.json`：`ok=true`、`reason=guide_visual_ok`、`elapsed_sec=105.0`、`ready_seen=true`、`probe_done_seen=true`、`script_errors=[]`，7/7 机位 `seen=true`。
- 机位：`approach_east`、`approach_se`、`west_post_front`、`ring_south`、`ring_north`、`ring_west`、`ring_nw_corner`。其中 `ring_north` 改为西南斜看（host `3925,2650,-723.969` → target `4037.5,2746,-723.4`，避开 x4050..4100 站台柱），`ring_nw_corner` 从 `4037.5,2650` 看 `3880,2740`。
- 目检（截图 `_r687_work/shots/guide_*.png`）：
  - `guide_ring_north.png`：北横条（y2743..2749）在玻璃屏蔽门前的站台地面清晰可见，跨过画面中段并从屏门前穿过；平台柱右侧有部分画面遮挡但靶线/地贴可辨。
  - `guide_ring_nw_corner.png`：西竖条止于 y2743 并与北横条在西北角闭合，北横条、东/西竖条、南横条与站台玻璃门关系清楚，**无原北条被台基吞没现象**。
  - `guide_ring_south.png`、`guide_ring_west.png`、`guide_west_post_front.png`、`guide_approach_east.png`、`guide_approach_se.png`：地贴仍平滑单线，东西灯箱 `< EXIT >` 正向可读、未见过曝/黑块回归。
  - 注：截图左上角 `[R687_GV] STATE ...` 为探针 `NPrintToScreen` 调试屏显（与 R686 探针同机制），不是游戏脚本报错；`console.log` 无 `Host_Error|FATAL|Engine Error|Error reading map|SCRIPT ERROR`。

### 1.6 正式 VPK/校验更新

- 重打包脚本：`_r687_work/repack_metro_vpk_r687.mjs`（以 R686 正式包为基线备份到 `_r687_work/original/metro_campaign_r686.vpk`、`SHA256SUMS_r686.txt`、`README_r686.md`）。
- 基线：R686 `metro_campaign.vpk`，92 条，113,203,025 B，SHA256 `d48b4e97febb6641a69c11ad4c555599f7cbcd19d81960aa947f56c60cfb1b78`。
- 新包：`_r687_work/out_r687/metro/metro_campaign.vpk` → 已写入 `D:\L4D2_Work\final_packages\metro_campaign.vpk`，**92 条，113,202,985 B，SHA256 `093d82d1c5bc5adb4c28b49a724d638655822f21e417db0e7ce2875ab13578d2`**。
- 审计（`_r687_work/logs/repack_metro_vpk_r687.json`）：`ok=true`、`issues=[]`、`added=[]`、仅替换 `maps/metro_c3.bsp`（18,113,924 B，CRC 3160265138）与 `maps/metro_c3.nav`（1,700,412 B，CRC 1575472507）且两者与磁盘逐字节一致；其余 **90 条逐字节一致**；c1/c2 bsp/nav+addoninfo 仍在；81 条 materials 条目保持；CRC 全部通过。
- `final_packages/SHA256SUMS.txt` 首行与 `final_packages/README.md`（标题改 R687 后、追加 R687 说明段、替换 metro 表格行）已同步。

---

## 2. 全战役 `func_brush` 无效 `solid` 键只读审计

### 2.1 规范与判据（证据链）

- L4D2 `base.fgd:1437-1442`：`func_brush` 有效键为 `Solidity`，枚举 **0=Toggle / 1=Never Solid / 2=Always Solid**；`solid` 是 `prop_static/prop_dynamic` 的碰撞键，不是 `func_brush` 的键。
- 引擎侧依据（`reports/r686_study_tank_guide.md` §2.1，源码 `modelentities.cpp/h` + `CBaseEntity::operator new` calloc 清零）：VMF 缺 `Solidity` 时 `m_iSolidity=0(Toggle)`；启用态 Spawn 默认实心，只有 `Solidity=1` 才加 `FSOLID_NOT_SOLID`。
- 源码扫描：对 `tool/coord2map.mjs`、`tool/lib/metro.mjs`、`tool/make_maze_alone.py`、`tool/gen_cruise.mjs`、`tool/gen_skyisle.mjs` 扫描 `solid:"0"`/`solid:"2"` 并归类最近实体构造；原始输出 `_r687_work/logs/funcbrush_source_scan_r687.json`。
- 成品 BSP 实体块复核（只读）：`_r687_work/audit_solid_keys_bsp_r687.py` 用 `srctools.bsp.BSP` 读取 R682 后解包成品 `_r682_work\extracted_after\`（9 套 27 图；metro_c3 用 R687 当前产物覆盖），逐 `func_brush` 统计 `solid`/`solidity` 键与 targetname；完整 JSON `_r687_work/logs/solid_key_bsp_audit_r687.json`，汇总副本 `reports/r687_solid_key_audit.json`。

### 2.2 逐处源码清单（11 个无效键调用点）

| ID | 文件:行 | targetname | 无效键/写法 | 设计意图 | 实际回落（Solidity 缺失） | 影响成品（BSP 实测） | 风险 | 分战役修补建议 |
|---|---|---|---|---|---:|---|---|---:|---|
| S1 | `tool/coord2map.mjs:4337,4348`（2 个分支） | `island_sea` | `solid:"0"` | 海面纯视觉、不要碰撞 | Toggle 启用态实心 | island c1/c2/c3 每图 99，共 **297** | 中：海面变实心 collider，掉海落在水面，可能拦抛射物/影响海面周 NAV | 两处均改 `solidity:"1"`；起 island 专属重建轮（三图编译+nav_generate+BSP/VMF 零无效键+落海 spot check），通过后才换正式包 |
| S2 | `tool/coord2map.mjs:10633,10636,10638,10676,10692`（5 处） | `farm_paddy_levee/mud/water/rack_post/nursery` | `solid:"0"` | 水田梯田/泥水/苗架视觉，源码注释明确“只做视觉，不制造孤立 NAV 岛、不挡玩家” | Toggle 启用态实心 | wheat_c2 共 **33**（levee 9 / mud 9 / water 9 / rack_post 4 / nursery 2）；wheat c1/c3 为 0 | **高**：多层台地/田块成实体障碍，可能堵 BOT/玩家并改变 NAV 与既有验收结论 | 5 处均改 `solidity:"1"`；起 wheat 专属重建轮（重编三图 + nav_generate；确认 c1/c3 无 paddy 不受影响；c2 全路线 BFS/实机走图/稻田 spot check），通过后才换正式包 |
| S3 | `tool/lib/metro.mjs:2427` | `metro_keycard_alley` / `metro_keycard_control` | `solid:"0"` | 钥匙卡展示小件，应无碰撞 | Toggle 启用态实心 | metro c1/c2/c3 每图 2，共 **6** | 低：小件刷体参与碰撞，可能影响准星/投掷物/贴边 | 改 `solidity:"1"`；与 S4 合并在 metro 三图重建轮验证（钥匙卡拾取+alley spot check）后换正式包 |
| S4 | `tool/lib/metro.mjs:2536` | `metro_alley_warnstrip` | `solid:"0"` | 侧巷警告条视觉，应无碰撞 | Toggle 启用态实心 | metro c1/c2/c3 每图 1，共 **3** | 低-中：地面贴条多余碰撞，可能影响子弹/投掷物/贴边微碰撞 | 改 `solidity:"1"`；并入 metro 三图重建轮，通过后换正式包 |
| S5 | `tool/make_maze_alone.py:3562,3622` | `maze_spikes_*` / `maze_rhythm_spikes` | `solid:"2"`（同类无效键，非 `"0"`） | 注释：可见地刺只负责“看得见危险”，真正伤害由 `trigger_hurt`；预期 Never Solid | Toggle 实心；且注释把 2 误当“永不实心” | maze c1 5 / c2 4 / c3 9，共 **18** | **中高**：每个实体是 4×4 根 10×10×44u 小柱，实心会成为约 118×118u 障碍阵列，可能挡 BOT/玩家、干扰机关节奏 | **两处改 `solidity:"1"`（Never Solid），不要写 `"2"`（2=Always Solid）**；改正确注释；起 maze 重建轮+nav_generate+机关/NAV 实机 spot check 后换正式包 |

> 注：`tool/coord2map.mjs` 中另外 17 处 `solid:"0"` 与 `tool/lib/metro.mjs` 中其余 `solid:"0"` 属于 `prop_dynamic`/`prop_static`（`solid` 是合法键），不在本清单；完整原始扫描与 BSP 分布见 `reports/r687_solid_key_audit.json`。

### 2.3 成品 BSP 实体块复核（9 套 27 图）

| 战役 | 图数 | 带无效 `solid` 的 `func_brush` 总数 | 每图分布（BSP `targetname` 计数） | 无效键值 | 本轮建议优先级 |
|---|---:|---:|---|---|---:|
| island | 3 | **297** | c1/c2/c3 各 99：`island_sea` 99 | `"0"` | 3 |
| wheat | 3 | **33** | c1 0；c2 33（`farm_paddy_levee` 9、`mud` 9、`water` 9、`rack_post` 4、`nursery` 2）；c3 0 | `"0"` | 1（高风险） |
| metro | 3 | **9** | c1/c2/c3 各 3：`metro_keycard_alley` 1、`metro_keycard_control` 1、`metro_alley_warnstrip` 1；R687 c3 另有 10 个导视 `func_brush` 已为有效 `solidity:"1"`（BSP 总 13 个 func_brush） | `"0"` | 4 |
| maze | 3 | **18** | c1：`maze_spikes_0..3` + `maze_rhythm_spikes` =5；c2：`maze_spikes_0..2` + `maze_rhythm_spikes` =4；c3：`maze_spikes_0..7` + `maze_rhythm_spikes` =9 | `"2"` | 2（中高） |
| city | 3 | 0 | 0 个 `func_brush` | — | 无需 |
| highrise | 3 | 0 | 0 个 `func_brush` | — | 无需 |
| bridge | 3 | 0 | 0 | — | 无需 |
| cruise | 3 | 0 | 0（`USE_SEA_HAZE=false` 分支未运行） | — | 无需 |
| skyisle | 3 | 0 | 0 | — | 无需 |
| **合计** | **27** | **357**（其中 `solid:"0"` 339、`solid:"2"` 18） | 10 张图命中，17 张图 0 | — | — |

### 2.4 分战役修补路线（建议顺序，均需独立验证后再替换正式包）

1. **wheat（最高优先）**：`coord2map.mjs` 5 处 paddy `solid:"0"` → `solidity:"1"`；重建 wheat c1/c2/c3 + 重烘 NAV；回归 c1/c3 VMF SHA 是否与现 canonical 一致、c2 的 `farm_paddy_*` BSP `solidity=1` 且 `solid` 清零，全路线 BFS + 实机 BOT/玩家走图/稻田区不碰撞。
2. **maze**：`make_maze_alone.py` 两处地刺 `solid:"2"` → `solidity:"1"`（**不要写成 `solidity:"2"`**）并修正注释；重建 maze c1/c2/c3 + nav_generate，验证机关伤害仍由 `trigger_hurt` 生效、地刺不再挡 BOT/玩家；18 个实体 BSP 审计清零。
3. **island**：`coord2map.mjs` 两分支 `island_sea` → `solidity:"1"`；重建 island c1/c2/c3 + nav_generate；验证 297 个实体清零、海面不再是实心碰撞、周边 NAV 与 BFS 无异常。
4. **metro**：`lib/metro.mjs` 两处 keycard/warnstrip → `solidity:"1"`；重建 metro c1/c2/c3 + NAV，验证 BSP 9 个 legacy 实体清零（c3 13 个 func_brush 全为 `solidity=1`）、钥匙卡拾取与侧巷行走正常；可与下一次 metro 功能性重建合并。
5. **次级清理**：
   - `tool/coord2map.mjs:2796` 电梯井护栏 `func_brush`（`parentname:_en`）当前未写 `Solidity`（无无效键），缺省 Toggle 启用态实心可能正是护栏所需；建议下次 city/highrise/maze 电梯相关重建时显式写 `solidity:"2"` 并实机确认，不在本轮改 canonical。
   - `tool/gen_cruise.mjs:181` `func_brush` 空 keys 分支受 `USE_SEA_HAZE=false` 关闭，当前 cruise BSP 0 个 func_brush；若未来启用需显式 `solidity`（视觉 `"1"` 或阻挡 `"2"`），当前无需改动。

---

## 3. R685 视频学习线追踪、落盘与归档

- 原学习线 `o_00047nSdSak`：`peek_task_progress` 状态 `finished/completing 85%`，摘要说明已按 R687 要求停止扩展并产出一版 staged v1.0；VM 项目目录 `/home/user/Doubao/chats/38445474261114626/_r685_video_study` 已落盘（报告时间 2026-12-30 02:20）。
- 归档动作：
  - VM 侧打包（排除 3.0 GB `videos/` 与 4 个 `deep/*/audio16k.wav`，保留报告、候选 JSON、`data/`、`logs/`、`tools/`、`deep/` 的 meta/asr/notes/montage）：`_r685_video_study_archive_r687.zip`，13,730,597 B，SHA256 `9a2235d6370fbd7ad57efb0ba5f51882b2adf6532cbd11bca5b8350d86ebf574`。
  - 已下载并解压到本机：`D:\L4D2_Work\_r687_work\_r685_video_study\`；压缩包保留于 `_r687_work\_r685_video_study_archive_r687.zip`。
  - 已复制进 repo：`reports/r687_study_video_full_r685.md`（27,628 B）与 `reports/r687_study_video_full_r685_catalog.json`（605,134 B）；原始 3.0 GB 视频留在 VM 目录未复制（节省 D 盘空间；如需回看可再从 VM 取）。
- 报告核心数字/口径（全部见 `r687_study_video_full_r685.md` 与 catalog，已按用户偏好标注信心）：
  - 已枚举 399 条，其中标题级 L4D2 相关 352 条；弹幕 XML 399/399 全拉；下载 360p mp4 12 条（约 3.0 GB），完成视图级深度分析 4 条（`BV1y7HmepEjT` 死亡终点站、`BV1nAt6e3EPx` 归途列车、`BV1RCHW62ExH` 池核 m4 机关、`BV1LsRjBkEiH` 刺杀装置）；其余 8 条仅下载未分析。
  - 覆盖缺口：匿名 app 接口每 UP 第 11 页起 412 风控，两位 UP 合计 ≥659 条未枚举（约 62%），报告明确将“两位 UP 全量视频都被看过”信心标 **1/10 ⚠️、完整覆盖信心 4/10 ⚠️（<7 已标注）**；因此不能把该报告当作全量看完，只能作为已枚举 399 条 + 4 条深度样本的**阶段 v1.0 只读学习记录**。
  - 可复核要点：①终局“环带式琥珀/橙灯导视 + 重复灯箱节拍”是正面范本（死亡终点站 6 处立杆橙灯箱）；②反例“归途列车”登车无灯无牌+黑屏 BUG 支持 R684/R685 保留官方 `TruckCheck` + 属性区，不自造传送；③池核/刺杀装置强调机关可读性（状态提示/统一黄黑或琥珀色码）与“不要加 kill-all 条件”；④报告 P0/P1 中引用的旧结论“solid=0 不阻挡”已在 R686 纠正为 `func_brush` 必须 `Solidity=1`，学习报告本身保持原样不改写，按本报告与 R686 主报告为准。
  - 该学习线为只读（未启动游戏、未编译、未改 repo/VMF/NAV/autopilot 锁）；本轮满足“每轮 ≥1 条只读学习线”要求。

---

## 4. 证据文件与复现命令

- 静态/NAV/BSP 审计：`D:\L4D2_Work\_r687_work\audit_static_r687.py` → `_r687_work\logs\static_audit_r687.json`、`.stdout.log`。
- 视觉探针：`_r687_work\r687_guide_visual_probe.py` / `.nut`；结果 `_r687_work\logs\guide_visual_result_metro_c3.json`；第 1 次（北机位 x4037）日志 `guide_visual_r687.stdout.log`，第 2 次（北机位改西南斜看）日志 `guide_visual_r687_take2.stdout.log`；截图 `_r687_work\shots\guide_{approach_east,approach_se,west_post_front,ring_south,ring_north,ring_west,ring_nw_corner}.png`。
- VPK 重打：`_r687_work\repack_metro_vpk_r687.mjs` → `_r687_work\logs\repack_metro_vpk_r687.json`；正式包更新脚本 `_r687_work\update_final_packages_r687.py`。
- 无效键审计：`_r687_work\audit_solid_keys_bsp_r687.py` → `_r687_work\logs\solid_key_bsp_audit_r687.json`；源码扫描 `_r687_work\scan_funcbrush_sources_r687.py` → `_r687_work\logs\funcbrush_source_scan_r687.json`；汇总 `reports\r687_solid_key_audit.json`。
- 学习线归档：`_r687_work\_r685_video_study_archive_r687.zip`、`_r687_work\_r685_video_study\`、`reports\r687_study_video_full_r685.md`、`reports\r687_study_video_full_r685_catalog.json`。
- 本地复核命令（均在本机 Windows 执行）：
  - `build_type_campaign.ps1 -Type metro -OutDir D:\L4D2_Work\_r687_work\out_r687\metro -Compile -Force`
  - `nav_generate_map.ps1 -Map metro_c3 -BspPath D:\L4D2_Work\_r687_work\out_r687\metro\metro_c3.bsp -ProjectRoot D:\L4D2_Work\repo -Force`
  - `python _r687_work\audit_static_r687.py`
  - `python _r687_work\r687_guide_visual_probe.py`
  - `node _r687_work\repack_metro_vpk_r687.mjs`；`python _r687_work\update_final_packages_r687.py`
  - `python _r687_work\audit_solid_keys_bsp_r687.py`；`python _r687_work\build_solid_audit_json_r687.py`

## 5. 信心指数与残余风险（按用户偏好打分）

| 结论 | 信心 | 依据/备注 |
|---|---:|---|
| R687 北横条/西北角地贴已不被台基遮挡、四边闭合可见 | **9/10** | 最终实拍 `ring_north`/`ring_nw_corner` 目检 + 静态 bbox/7 机位探针 PASS；未再跑完整终局波次（因触发/属性/NAV 未改，已有 R686 全链 PASS 基线） |
| R687 未改触发链/属性盒/碰撞/NAV 拓扑 | **9/10** | 静态 VMF/NAV/BSP 28/17/12 全 PASS、NAV 1773/45/1714 与 0x40/0x8000 数字与 R686 一致、c1/c2 VMF SHA 与 R686 相同 |
| VPK 仅 c3 bsp/nav 变化、其余 90 条逐字节一致 | **10/10** | `repack_metro_vpk_r687.json` 全量 CRC + 逐字节比对，`ok=true` |
| 全战役无效 `func_brush` 计数（357 个；island 297/wheat 33/metro 9/maze 18） | **10/10** | 直接解析 27 张成品 BSP 实体块，可按 targetname 复核；原始 JSON 已存档 |
| `Solidity` 缺失回落 Toggle 实心的引擎语义与“默认 `solid` 写法实心”结论 | **9/10** | base.fgd 1437-1442 + `r686_study_tank_guide.md` §2.1 引用的引擎源码/实测链；但未对每个函数逐个实机验证其碰撞体影响幅度，风险等级为工程判断 |
| 分战役修补顺序与方案（wheat→maze→island→metro） | **8/10** | 依据影响体量/障碍性/风险；具体重建耗时与 NAV 变化需在各专属轮实测确认 |
| R685 视频学习线“已枚举 399/352/399 弹幕/12 下载/4 深度” | **9/10** | 来自落盘 catalog/报告，可复核 |
| R685 视频学习线“两位 UP 全量覆盖/全部看完” | **1/10 ⚠️ 低于7已标注** | 缺口 ≥659 条未枚举、仅 4/352 深度分析，报告本身已明确标注；不可当全量结论 |
| 本轮学习线为只读、未干扰主任务 | **9/10** | 学习线只做公开网页/接口读取；主代理未用其改任何 VMF/NAV |

**残余风险**：
- 本轮未重新执行 metro_c3 终局全链实机（4 波/2 Tank/登车）和 Tank 定向探针；如果后续要求“改视觉后全链回归 100%”，需补跑 R686 的 `r686_tank_probe.py`/`r686_tank_ring_probe.py`（本轮仅改无碰撞视觉 brush 的 x/y/z，理论上不影响，但应如实列为未跑项）。
- R687 只更新了 metro_campaign.vpk；其余 8 个正式包仍含第 2 节列出的无效 `solid` 键（island/wheat/maze 共 348 个，metro c1/c2 另有 6 个，c3 另有 3 个），按计划需后续分战役修补并单独验收，本轮严格遵守“未验证前不改已验收 canonical 图”。
- R685 视频学习线的 3.0 GB 原始 mp4 只在 VM 项目目录保留，本机归档未包含；若 VM 清理则需重下。学习报告覆盖缺口已显式标注。