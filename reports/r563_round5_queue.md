# R563 第四/五轮收口报告（2026-12-16 22:00 – 12-17 01:10）

单实例串行队列（同一时刻一个编译进程 / 一个 left4dead2 实例），每项走 `tool/batch15.ps1 -Root D:\L4D2_Work\_r563_final -Only <idx>` 全链：生成 → 编译 → navgen → 36 帧实拍 → gate_full。
所有数值均来自下表「数据来源」路径的 json（utf-8-sig；键：`iso: quality_score/counts/results[{判据,状态,数值,说明}]`；`shots_b1_score.json: count/worst_over/worst_over_name/worst_dark/worst_dark_name/dark_count/frames[]`；`nav_stats.json: areas/edges/components/main_component/main_ratio`）。

## 一、结论总表

| 项 | 时间窗 | 命令 | gate_full | 关键数字 | 数据来源 |
|---|---|---|---|---|---|
| wheat_c2 | 21:48:04→21:59:40 | -Only 11 | **100**（23 PASS / 0 NOT_MET / 1 INFO） | nav 0.9838（1360/6130/19）；36 帧 mean 105.23，overexp 1.38%，最暗 44.43，dark 0；mat.dominant 19.18% | `_r563_final\wheat_c2\gate_full.json`、`nav_stats.json`、`shots_b1_score.json` |
| wheat_c3 | 22:00:02→22:11:35 | -Only 12 | **100**（23 PASS / 0 NOT_MET） | nav 0.9807（1348/6098/19）；mean 115.59，overexp 1.38%，最暗 63.95，dark 0 | `_r563_final\wheat_c3\gate_full.json`、`nav_stats.json`、`shots_b1_score.json` |
| island_c1（第四轮） | 22:12:36→22:25:36 | -Only 7 | 75（22 PASS / 1 NOT_MET） | nav **0.9487**（6142/27094/39，main 5827，过线需 ≥5835）；shots mean 131.55，overexp 2.83%，最暗 79.97，dark 0；build.ps1 修日志轮转后重编+重跑 gate 得 bounds=0 | `_r563_final\island_c1\gate_full.json`、`gate_static.json`、`nav_stats.json`、`shots_b1_score.json` |
| maze_c3（第一轮旧代码） | 22:41:53→22:55:15 | -Only 15 | 92.5（not_met 2） | D1_b 过曝 31.64%（`maze_c3_shot_D1_b_-125.0_-187.5_532.5_后.png` mean 217.1）、D6_f 暗 12.11（`..._D6_f_-4837.5_125.0_507.0_前.png`）；nav 0.979 | 归档：`_r563_archive\maze_c3_shots_old_2310` |
| city_c3（第四轮底面材质） | 22:56:26→23:09:57 | -Only 3 | 92.5（not_met 1） | D3_u 17.79（底面可见但无光）、overexp 11.55%、mean 98.65、nav 0.9852 | 归档：`_r563_archive\city_c3_shots_old_2324` |
| **maze_c3（第二轮，新代码）** | 23:10:41→23:24:02 | -Only 15 | **100**（23 PASS / 0 NOT_MET） | nav 0.9759（8291/35642/78，main 8091）；mean 122.68，overexp **8.56%**，最暗 **41.16**（D4_d），dark 0 | `_r563_final\maze_c3\gate_full.json`、`nav_stats.json`、`shots_b1_score.json` |
| city_c3（第五轮，补光 3 盏） | 23:24:19→23:38:06 | -Only 3 | 92.5（not_met 1） | D3_u 27.71（+9.92）；overexp 11.53%、mean 99.07 | 归档：`_r563_archive\city_c3_shots_r5_2338` |
| maze_c1（第一轮，brick + toneMax 1.55） | 23:39:13→23:52:52 | -Only 13 | 92.5（not_met 1） | nav 0.9758（8142）；mean 72.35，overexp **8.75%**（原 35.12%），dark **3**（D1_u 33.41、D4_b 37.6、D6_u 39.4） | 归档：`_r563_archive\maze_c1_shots_r1_2352` |
| city_c3（第六轮，补光 8 盏） | 23:54:04→00:07:46 | -Only 3 | 92.5（not_met 1） | D3_u 38.19（+10.48）；overexp 11.54%、mean 99.28 | 归档：`_r563_archive\city_c3_shots_r6_0008` |
| maze_c1（第二轮，toneMax 2.25） | 00:08:28→00:24:01 | -Only 13 | 92.5（not_met 1） | nav 0.9813（8134）；mean 77.92，overexp **3.75%**，dark **1**：`maze_c1_shot_D4_b_-4775.0_-4775.0_507.0_后.png` mean **37.75** | 归档：`_r563_archive\maze_c1_shots_r2_0024` |
| **city_c3（第七轮，终稿）** | 00:25:01→00:38:44 | -Only 3 | **100**（23 PASS / 0 NOT_MET） | nav 0.9852（8289/37499/46，main 8166）；mean 99.32，overexp 11.54%，最暗 **40.73**（D3_u），dark 0 | `_r563_final\city_c3\gate_full.json`、`nav_stats.json`、`shots_b1_score.json` |
| **maze_c2（第二轮，brick 复验）** | 00:38:53→00:52:41 | -Only 14 | **100**（23 PASS / 0 NOT_MET） | nav 0.9782（8015/34752/68）；mean 125.61，overexp 8.99%，最暗 62.36，dark 0 | `_r563_final\maze_c2\gate_full.json`、`nav_stats.json`、`shots_b1_score.json` |
| island_c1（第五轮，roadLift 6，已回退） | 00:52:49→01:05:52 | -Only 7 | 75（22 PASS / 1 NOT_MET / 1 INFO） | nav **0.9479**（6009/26433/42，main 5696，过线需 ≥5709）；mean 131.57，overexp 2.81%，最暗 79.21，dark 0；roadLift 6 无拉动 → 已回退 20 | `_r563_final\island_c1\gate_full.json`、`nav_stats.json`、`shots_b1_score.json` |

**截至 01:07 的 board 状态**（逐图取自 `D:\L4D2_Work\_r563_final\<name>\gate_full.json` 的 `quality_score`/`counts`/`generated`）：
- **100 分（10 张）**：city_c1/c2/c3、wheat_c1/c2/c3、maze_c2/c3、island_c2/c3。
- **未满（5 张）**：maze_c1 92.5（not_met 1：D4_b 暗片 37.75，00:21:46）；island_c1 75（not_met 1：nav 0.9479，01:05:52）；metro_c1 62.5（not_met 4，16:35:20）、metro_c2 67.5（not_met 2，16:49:55）、metro_c3 67.5（not_met 2，17:04:45）—— metro 三图为未改代码的基线，分析见 §四 4.2。
- 注：island_c2/c3 的 100 分分别在 17:30/17:43 取得，其代码路径（island 用 roadLift 20、terrainFeature 95）与本轮回退后的代码一致；本轮 maze-only / city_c3(seed 2003) 改动不触及 island 分支。

## 二、代码改动清单（本轮，均带中文注释）

### 2.1 `tool/build.ps1` —— vbsp 日志轮转（修 island bounds 假阳性）
- 位置：build.ps1 开头（`<OutDir>\<Name>.log` 存在则先 `Move-Item` 成 `.log.prev`，不删）。
- 依据：island_c1.log 是引擎追加写，20:52 旧 150m 编译的 `Brush 19532: bounds out of range` 残留在文件头被 gate 数进去；受控重编后 vbsp 块 `vmf_loads=1 bounds=0`（`_r563_final\island_c1\island_c1.vbsp.log` 第 3 块）。修后 island_c1 gate 由 22 PASS/2 NOT_MET → 22 PASS/1 NOT_MET（75 分）。

### 2.2 `tool/coord2map.mjs` —— 迷宫（maze）三处（全部 maze-only）
1. **迷宫墙材质**：`addMaze(... wallMatName: "coord2map/brick")`（第三轮先只对夜图，第四轮扩到全部 maze）。依据：白天 maze_c3 D1_b 过曝 31.64%、夜图 maze_c1 D1_b 过曝 35.12%，都是 D1 机位距墙 97u 把 cinderwall02（反照率 215.6）顶白。`tool/lib/maze.mjs` 的 `addMaze` 加可选 `wallMatName` 参数（缺省仍 `concrete/cinderwall02`）。
2. **合成楼立面池去掉 window_glass**：`synthHouse` 内新增 `_mazeMats = [facade_concrete ×2, brick ×2]`，`opt.maze` 时替代原 `_fmats`（原含 `coord2map/window_glass` 1/5 概率）。依据：maze_c3 D6_f 100u 外正对一栋窗玻璃幕墙合成楼，整帧 mean 12.11（暗片）。确认：`glass` 家族仍 2 变体（`coord2map/window_glass` 窗洞 592 面 + `glass/urban_glass_03` 248 面），visual probe `family_ok=5`。
3. **夜图自动曝光上限** `_toneMaxBase`：`opt.maze && wx.time==="night"` 时 1.22 → 1.55 → **2.25**（其他主题仍 1.22、farm 2.4、island 2.7）。依据：maze_c1 夜图 4 张暗片是夜空盒 + 树影；1.22→1.55 只能换来 ×1.14（指数≈0.5），2.25 后 overexp 仅 3.75%、剩 1 张 37.75。

### 2.3 `tool/coord2map.mjs` —— city_c3 压顶底面补光（seed 2003 only，`!metro && !island && !farm && !maze`）
- 第四轮已改：合成楼“地基+地板”盒朝下底面 `_floorBottom`：`opt.seed===2003 && !metro && !island && !farm && !maze` 时用 `concrete/blend_concrete_01`（原 `TOOLS/TOOLSNODRAW`）。
- 本轮实测：底面变可见后 D3_u 从 39.69 → **17.79**（底面吃不到光：z=520/580 的灯全被压顶挡在上方）。在压顶下方 z=412（底面 z=427 下方 15u）补 8 盏点光（`_r563FillPts` 第 5 项 = `_distance` 300）：
  `[-4512.5,1150,412,430]`、`[-4452,1100,412,360]`、`[-4573,1198,412,360]`、`[-4420,1150,412,260]`、`[-4560,1040,412,260]`、`[-4640,1150,412,300]`、`[-4390,1150,412,300]`、`[-4512.5,1045,412,300]`。
- 实测轨迹：17.79 →（3 盏 130/110/110）27.71 →（5 盏 ×3）38.19 →（8 盏）**40.73 PASS**；其余 35 帧不动（D3_r 49.2、D3_f 50.3 三轮同值）。

### 2.4 `tool/coord2map.mjs` —— island 土路抬升（island-only，**已证伪并回退**）
- 曾改：`const roadLift = opt.island ? 6 : (opt.farm ? 2 : ROAD_LIFT);`（原 `opt.farm ? 2 : ROAD_LIFT`，ROAD_LIFT=20）。
- 依据：island 代理第五轮离线（§四）：孤立斑块以 road 楔形为主、ray 无实体墙命中，半数斑块与主分量平面仅隔 25u 却未连边，高差中位 -30u → 假设「20u 路板唇坎 > nav 可攀 18u」。
- **实测否证**：island_c1 第五轮 nav.main_ratio **0.9479**（main 5696 / areas 6009，过线需 ≥5709），对照 roadLift 20 的 0.9487（main 5827 / 6142）无任何拉动 → 唇坎假设错误。
- **已回退**为 `const roadLift = opt.farm ? 2 : ROAD_LIFT;`（island 恢复 ROAD_LIFT=20），理由：① 假设被否证、无收益；② island_c2/c3 的 100 分是在 20u 口径下取得，回退后与其结果代码一致，不必额外重跑 c2/c3。

## 三、maze_c1 剩余 1 张暗片分析（D4_b 37.75）
- 位置：`D:\L4D2_Work\_r563_final\maze_c1\shots\b1\maze_c1_shot_D4_b_-4775.0_-4775.0_507.0_后.png`（已读图：整帧只有一条极缓的夜空渐变，无任何几何）。
- 机位：`plan_b1_nav.json` D4_01 站 (-4775,-4775,507)，「后」= yaw 180（-x 方向），距地图西边界（-4948）仅 ~173u → 正视界外。
- 证据：该帧在三轮曝光上限 1.22 / 1.55 / 2.25 下均值 37.91 / 37.6 / 37.75，**对 env_tonemap_controller 完全不敏感** → 画面主体（夜空贴图）不吃曝光；D6_u、D3_u 等有几何的帧对曝光敏感（39.4→47.8、46.5→56.4）。
- 结论：不能再靠 toneMax 抬（再抬只抬亮帧、会把 overexp 推高）；可选方向（尚未验证）：① 迷宫夜图换更亮的夜空 skyname；或 ② 在 D4 方向远处补一个可见亮源/几何。
- 其余 35 帧全部 ≥42.3，overexp 最差 3.75%（D4_d 190.7）。

## 四、两条离线线（子代理，未动实机/编译槽）

### 4.1 island_c1 第五轮离线（`reports\r563_island_c1_fix.md` §11，探针 `_r563_recheck\c1\probe_nav_gap.py / probe_vmf_ray.py / probe_near_surface.py`）
- 三对代表点连线 ray-vs-convex 半空间求交：**无实体墙/挡土墙命中** → 排除建筑围合。
- 约半数斑块与最近主分量区平面距离 25.0u 未连边，高差中位 -30u；两侧可走面均以 road 楔形为主。
- 屏障概率（推断）：坡陡/碎岩台阶 ~60%、路缘唇坎（ROAD_LIFT=20）~30%、岔口接点缝 ~10%。
- 过线算数：main≥5835（6142×0.95=5834.9）。并入 rank4(30 区)→0.9536；rank3(51)→0.9570；rank2(63)→0.9590。
- 落码：P1 = roadLift island 20→6（见 §2.4）；P2（若 P1 未拉动）terrain-proc island 分支相邻格落差限幅 ≤18u/格（未落）。

### 4.2 metro 第五轮离线（`reports\r563_metro_fix.md` 第五轮章节，探针 `_r563_recheck\metro\p1/p3/p4/p5`）
- 三图基线 nav 分层（源 `_r563_final\metro_cN\nav_stats.json`）：非主分量 655/728/648 area；壳底板层 ~130/图（z=-1054 薄板，与轨床 z=-768 高差 286u）；轨床隧道层 482~574/图（14~19 分量，收益主体）；月台抬高层 25~37/图。
- metro_c1 top 孤立分量（源 `metro_c1.gen.nav` + `metro_c1.vmf`）：rank2 166（C→D 段）、rank3 131（壳底板单层）、rank4 92（A 西北角）、rank5 74（A→B 隧道段）、rank6 60（C 南隧道竖条）。
- 屏障证据：rank3 为独立 z 层高差；rank2/5 隧道口有 concrete 横墙；rank4 仅 8u 矮台沿。**横墙是否真封堵、铺装（blacktop/grass/skybox 混入隧道）是否断 nav 采样面 —— 离线未坐实，需实机复核。**
- 修法草案（未落码）：A = 密封壳底板 z=-1054 不构成 nav 可站立面（约 130 area/图，预计 c1 0.90 附近，单靠不够）；B = 实机定位 rank2/4/5/6 断点后局部放宽门洞/清误入铺装/补局部连接地板（不重蹈第二轮实心填充→14 area、第三轮收窄底板→0.7403）。
- 现状：metro 三图仍是基线（c1 0.8769 / c2 0.8647 / c3 0.8846，未改代码、未重跑）。

## 五、island_c1 第五轮（roadLift 6 复测）

- 执行：`batch15.ps1 -Only 7`（起 00:52:49，gen 00:53:04 → vmf 00:53:18 → vbsp/vvis/vrad 00:54:26 → navgen.bsp 00:54:34 → nav_stats 00:56:11 → 36 帧实拍至 01:05:41 → gate 01:05:52，耗时 777s，`batch_status.jsonl` 末行 `sec:777`）。
- gate_full（`D:\L4D2_Work\_r563_final\island_c1\gate_full.json`，generated 01:05:52）：counts = total 24 / **PASS 22 / NOT_MET 1 / INFO 1**，**quality_score 75**。
  - 唯一 NOT_MET：`nav.main_ratio>=0.95` → `areas=6009 edges=26433 comps=42 main=0.9479`（过线需 main ≥ 6009×0.95 = 5708.6 → 5709；实测 5696，差 13 个 area）。
  - 视觉全绿：`shot.too_dark` 暗片 0/36，最暗 `D6_r` mean 79.21；`shot.overexposed` worst 2.81%（`D1_l`）；整组 mean 131.57。
  - 其它：`mat.dominant` 29.16%（nature/dirt_ext_02）、`mat.top3` 48.61%、distinct 24、repeat_adjacent 13.01%、door_clear 56.0u Δ0.0、fog.end 0.949、family_ok 5、`light.brush_luma` 零 10.8% / 均亮 134.9、vbsp dup+bounds+notloaded=0（日志轮转修好后再无 bounds 假阳性）、determinism 3/3 match。
- 对照：第四轮（terrainFeature 95、roadLift 20）nav 0.9487（main 5827 / areas 6142 / comps 39）；第五轮（roadLift 6）0.9479（main 5696 / areas 6009 / comps 42）→ **P1 假设（路缘唇坎 20u > nav 可攀 18u）被否证**，roadLift 已回退（§2.4）。
- 对 P2（「island 高度场相邻格落差限幅 ≤18u/格」）的复核结论：**不建议照原样落码**。依据 `tool/coord2map.mjs:1198-1206`（island 强制 `terrainMode="disp"`，格子 ≈5.6m ≈220u，每格 8×8 位移细分）与 `tool/lib/terrain-proc.mjs:48-54,189`（高度场是 nx×ny 粗网格、`heightAt` 双线性插值）：
  - 粗网格一格 ≈220u，把相邻格高差压到 ≤18u/格 等于把全岛坡度压到 18/220 ≈ 0.08 → 双峰山体（amplitude 数十米）会被整座压平成薄饼，与海岛主题的美术/设计目标直接冲突；
  - 离线观测的「平面距 25.0u、高差中位 -30u」对应坡度 ≈50°，在位移面上属陡坡/海岸陡坎（island 分支刻意做了 cliffBand 陡坎与碎岩台阶，`terrain-proc.mjs:150-157`），陡坡本身就会把 nav 切开成独立分量 —— 这与「42 个分量、总缺口 13 area」的形态一致，属于**海岛地形固有坡度导致 nav 断开**，而非可一步消除的几何 bug。
  - 若仍要走限坡方向，只能是**振幅/陡坎参数的档位级重调**（如降 terrainAmp、削 cliffBand 系数、降 crag 权重）并重新做全链实拍复验（视觉会整体变化），属设计决策，需主代理/用户拍板，不宜在离线草案里直接落码。

## 六、待办 / 下一步（按队列）
1. island_c1（nav 0.9479，唯一未过项）：P1 已否证回退；候选方向 = ① 地形参数档位级重调（降 amplitude / 削 cliffBand 陡坎）后全链复验；② 若接受 island 主题天然多分量，需讨论是否改 `nav.main_ratio` 口径（**属判据变更，只能主代理/用户裁定，助手不擅改**）；③ 继续用实机 nav 数据定位 42 个分量里 rank2..rank6 的断点，看是否有「非地形因素」（路板端头、码头/灯塔平台、岔口缝）可局部接通 —— 这部分若并入 ≥8 个 area 即可过线（rank4 30 区即可）。
2. maze_c1 剩 1 张暗片 D4_b 37.75（纯夜空帧，不吃曝光）→ 官方 HDR 天空盒全集只有 8 套（`sky_l4d_c1_1_hdr / c1_2 / c2m1 / c4m1 / c4m4 / night02 / predawn02 / c5_1`，源：`pak01_dir.vpk` 扫描），**夜图仅 `sky_l4d_night02_hdr` 一套**，「换更亮夜空」= 只能换 `sky_l4d_predawn02_hdr`（拂晓，语义不再是深夜，会改全部 36 帧观感）；另一路 = 在 D4 朝向（-x，距西边界 173u）补可见亮源/边界背景（属美术加法，需落码后全链复验）。
3. metro 三图：需先落 A（壳底 z=-1054 不当可站立面）+ 实机复核 B 的断点后落码，再 -Only 4/5/6。
4. 全部十五图全绿后进入放量/桌面控制台/GitHub 仓库交付阶段。

## 七、island_c1 第五轮结果（数据汇总）
- 源文件：`D:\L4D2_Work\_r563_final\island_c1\gate_full.json`（01:05:52）、`gate_static.json`（00:54:34）、`nav_stats.json`（00:56:11）、`shots_b1_score.json`（01:05:42）、`island_c1.gen.stats.json`（00:53:04）。
- nav：`areas=6009 edges=26433 comps=42 main_ratio=0.9479`（main 5696）；对照第四轮 `6142/27094/39/0.9487`（main 5827）。
- 视觉：36 帧 mean 131.57 / overexposed worst 2.81% / 最暗 79.21 / 暗片 0。
- gate：24 项 = 22 PASS + 1 NOT_MET（nav.main_ratio）+ 1 INFO（facade_coverage）；quality_score 75。
- 状态文件：`batch_status.jsonl` 末行 `{"idx":7,"name":"island_c1",...,"nav_ratio":0.9479,"nav_areas":6009,...,"score_full":75,"notmet_full":1,"sec":777}`。
- 批次锁：已归档 `D:\L4D2_Work\_r563_archive\stale_locks\batch_lock_organizer_island_r5_010752`；无 left4dead2 残留进程。
- 代码状态：`tool/coord2map.mjs` roadLift 已回退为 `opt.farm ? 2 : ROAD_LIFT`（island 20u），其余本轮改动（build.ps1 日志轮转、maze 三处、city_c3 八盏补光、island terrainFeature 95、city_c3 `_floorBottom`）保持不变。