# R619-M8 海岛类 M-P1 材质审计、升级与三关复验

- 轮次：2026-12-24，R619 材质优先专项（M-P1 海岛类）
- 范围：海岛类 `island_c1 / island_c2 / island_c3` 的灯塔、海岸地形、码头木与海面材质；正式生成 → 编译 → NAV → 门禁 → 54 机位实拍 → 目检 → 收口
- 结论分级：**材质包与工程门禁按本报告数据收口；整体视觉验收不通过，已登记 `R619-M8b` 优先整改**（原因见第 7、8 节，不把 100 分门禁等同于画面无缺陷）

## 1. 要求、裁定与结论

### 1.1 要求来源（区分层级）

| 层级 | 内容 |
|---|---|
| 用户要求 | ① 材质升级是跨类型最高优先项，海岛类 M-P1 必须完成正式构建、NAV、门禁、实拍与收口；② 每张海岛图必须有灯塔；③ 质量优先于速度，发现视觉问题不得只靠日志宣称通过；④ 只在本机 Windows 执行、本地 commit 不 push；⑤ 所有代码带中文注释；⑥ 删除走回收站、汇报附证据路径、统计数字必须有验证来源。 |
| 主代理裁定 | ① 海岛 M-P1 的范围为 13 张反照率 + 12 张法线 + 14 个 VMT（含 `coast_terrain` WVT），地形/灯塔/码头/海面全部换自研材质；② c1 首轮 `far_slope` 下视 mean=33.83 < 40 属机位选择问题，不放宽门禁阈值，改选向阳高处重新拍摄；前三轮失败机位与可留存证据原样归档，第四轮按 NAV 邻域平缓度重选后通过；③ **M8 只对材质包和门禁数据收口，不对海岛整体视觉验收签通过**；④ 发现的草皮 256u 哈希棋盘格、车辆/木箱/轮胎悬空倾斜、广场黑缝、c2 `high_vista` 穿墙、建筑黑窗立面列为 `R619-M8b` 的 P0 整改项，排在 metro 等后续类型之前。 |
| 子代理建议 | 本轮未派出子代理；全部工作由主代理直接执行与裁定。 |

### 1.2 结果速览

| 图 | 预检问题 | 最终门禁 | 通过/未达/未知/INFO | 54 机位实拍 | NAV 主连通 |
|---|---|---|---|---|---|
| island_c1 | `far_slope` 前三次机位分别落在低洼、西侧阴影、北侧崖壁阴影，下视 mean=33.83/26.0/34.2 未过 40；第四次按 NAV 邻域平缓度重选，通过 | 100 / 100 | 23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO | 54/54 ok、判废 0、mean_min/max 62.4/151.2 | areas=2851 / comps=1 / 100.00% / outside=0 |
| island_c2 | 首轮 `lighthouse_前` 被 Windows 开始菜单+WLAN 面板覆盖判废 1，重拍后清零 | 100 / 100 | 23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO | 54/54 ok、判废 0、mean_min/max 52.4/160、组均 105.52 | areas=3275 / comps=1 / 100.00% / outside=0 |
| island_c3 | 无（首轮即全过） | 100 / 100 | 23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO | 54/54 ok、判废 0、mean_min/max 44.8/159.4、组均 101.92 | areas=3060 / comps=1 / 100.00% / outside=0 |

数字来源：`D:\L4D2_Work\_r619_island_mat\c{1,2,3}\gate_r619m8.json` 与 `c{1,2,3}\shots\key54\run_wide.json`；汇总副本 `repo\reports\r619_island_m8_stats.json`。

## 2. 海岛材质清单与部署

生成器：`tool\make_r619_island_materials.py`（全中文注释；周期 FFT 噪声 + 环绕绘制 + 周期差分法线；1024×1024、BGR888 未压缩 VTF 带完整 mip）。清单：`D:\L4D2_Work\_r619_island_mat\r619_island_materials_manifest.json`。

| 材质名（`coord2map/`） | 家族 | 说明 | luma_mean | p5–p95 | 法线 |
|---|---|---|---:|---|---|
| coast_grass | terrain | 海岸向阳草丛：橄榄绿+枯草斑+白花点 | 59.85 | 31.15–96.56 | 有 |
| coast_grass_b | terrain | 深色蕨苔：阔叶蕨+落叶+湿土 | 32.25 | 16.57–60.93 | 有 |
| coast_moss | terrain | 湿苔：深浅绿斑+小白花点 | 38.19 | 19.78–67.84 | 有 |
| coast_dirt | terrain | 海岛火山土：深褐湿土+碎石 | 42.65 | 26.04–62.81 | 有 |
| coast_rock | terrain | 风化火山岩：灰褐底+裂纹+苔点 | 83.61 | 55.99–108.50 | 有 |
| coast_cliff | terrain | 海蚀崖：层理+纵向裂缝 | 63.12 | 37.50–87.97 | 有 |
| coast_sand | terrain | 海滨湿砂：细颗粒+贝壳碎屑 | 100.27 | 68.20–138.88 | 有 |
| lighthouse_white | lighthouse | 灯塔白漆：灰白反光+雨痕 | 186.70 | 166.45–205.52 | 有 |
| lighthouse_red | lighthouse | 灯塔红漆：砖红+剥落颗粒 | 48.97 | 34.89–71.22 | 有 |
| lighthouse_glass | lighthouse | 灯室玻璃：深青玻璃+竖向反光 | 33.91 | 21.86–46.67 | 有 |
| lighthouse_metal | lighthouse | 镀锌钢：平台/塔帽/栏杆 | 103.20 | 84.32–127.09 | 有 |
| dock_wood | dock | 码头/安全屋木板：旧木板+钉孔 | 53.94 | 18.26–77.01 | 有 |
| island_ocean | ocean | 海面：深青绿+斜向浪脊 | 52.22 | 39.61–65.89 | 无（海面不做法线） |

- 合计 **13 反照率 + 12 法线 + 14 VMT**（含 WVT `coast_terrain.vmt`：`$basetexture=coast_grass`、`$basetexture2=coast_cliff`、双边法线）。
- 部署与一致性：仓库 `repo\materials\coord2map` 与游戏 loose `left4dead2\materials\coord2map` 共 39 个文件（14 VMT + 25 VTF）逐文件 SHA256 对比，**`COMPARE_FILES=39 MISMATCH_OR_MISSING=0`**。VTF 按仓库白名单制不入 git，只提交 VMT 与生成器源码。
- 预览证据：`_r619_island_mat\preview\sheet_albedo.jpg`（13 反照率总览）、`sheet_tile_2x2.jpg`（6 材质 2×2 平铺）、`sheet_normal.jpg`（12 法线总览）、`baseline_preview\baseline_sheet.jpg`（旧 6 材质基线）；均由主代理 Read 目检，单张贴图本身色调/细节可读、平铺无硬边。
- 部署日志：`deploy_run.log`、`preview_run.log`。

## 3. 生成器、探针与构建接线

- `tool\coord2map.mjs`：海岛地形切换自研 M-P1 材质。陡坡 `coast_terrain` WVT 以顶点 alpha 控制草/崖过渡（坡度 0.46→1.08，海拔 520→940u 补裸岩）；低海拔潮间带 `coast_sand`；陡壁 `coast_cliff`；水下海床 4 池 128u 哈希；平坦/丘陵 6 池 256u 哈希；灯塔四材质、`dock_wood`、`island_ocean` 接入地形/路床/海面/灯塔/码头/安全屋。
- `tool\build_type_campaign.ps1` 海岛分支：恢复 `--synth-buildings 6`、道具、广场、全量材质池（保留 `--no-interior --no-vehicles --no-railings`），`fogmaxdensity 0.95→0.85`（与门禁硬判据一致），仍在笔刷预算内。
- `tool\r567_visual_probe.py`：修复旧正则跳过带嵌套 `dispinfo` 的 displacement side 问题（改为花括号配平切块），并补 `lighthouse_glass`/`lighthouse_metal`/`coast_*`/`dock_wood` 的家族归属；因此海岛家族由 3 类恢复到 5 类。
- `tool\cli\mat.mjs` 与 `tool\qprobe.py`：海面液体正则补 `(island[_-])?ocean`，让 `coord2map/island_ocean` 与旧 `coord2map/ocean_flat` 同口径（从材质占比分母剔除，仍计入种数）。
- 其余改动：`tool\make_r619_island_materials.py` 新增；以上 5 个修改文件 + 14 个 VMT 全部带中文注释。

## 4. 正式构建、NAV 与编译日志

- 构建日志：`_r619_island_mat\build_run_fog085.log`（三关 `EXIT=0`，构建器内部记录 `vvis -fast` 与 `vrad` 完成）；各图 vbsp 日志 `build\island_c{1,2,3}.log`。
- 最终产物（不随后续重拍改变）：

| 图 | VMF 字节 | 最终 BSP 字节 | 最终 NAV 字节 | NAV SHA256 |
|---|---|---:|---:|---|
| island_c1 | 8,440,280 | 20,010,324 | 3,776,669 | E32BA82C2E36CAFDB1F5101A43E02985CC3FA4B47CAD1C0359A6CC3798D7776F |
| island_c2 | 8,844,435 | 21,538,296 | 5,264,195 | E2615E8835CCD8A33749FE0FB7BB1841F5F2DF57D20A945A6E5D4117FC6D6BFF |
| island_c3 | 8,848,448 | 21,655,568 | 4,952,743 | 063198943EF32E3CBC7285A77B2E49657F30D1ED9B56C600290224EBED5978D9 |

- NAV 清理后统计：areas=2851/3275/3060，comps=1，main=100.00%，outside=0；运行时 navgen 报告与日志归档 `_r619_island_mat\navgen_evidence\`。
- vvis/vrad 检查日志位于 `_r619_island_mat\gate_logs\vlogs\{vvis_cN.log,vrad_cN.log}`，来自独立的 `gate_logs\rebuild\` 同 VMF 重建副本。**披露**：重建副本 BSP 字节数为 18,518,356/20,046,264/20,163,568，与最终 BSP 不同（最终 BSP 由构建器全流程产出，含光照阶段差异），但输入 VMF 与几何一致；仅用该副本日志读取 vvis 传送门数（3674/4314/4230）与 vrad 平行面警告（0/0/0），正式门禁的材质/光照面亮度等仍直接解析最终 VMF/BSP。
- vbsp 阶段无重复平面/越界/未加载错误；三图 vrad 平行面警告均为 0。

## 5. 最终门禁（带实拍）

命令模板：`tool\gate.ps1 -Vmf build\island_cN.vmf -Nav build\island_cN.nav -Bsp build\island_cN.bsp -VbspLog build\island_cN.log -VvisLog gate_logs\vlogs\vvis_cN.log -VradLog gate_logs\vlogs\vrad_cN.log -Shots cN\shots\key54 -Json cN\gate_r619m8.json`。

| 指标 | island_c1 | island_c2 | island_c3 |
|---|---|---|---|
| 质量分 / 计数 | 100.00 / 23 PASS+1 INFO | 100.00 / 23 PASS+1 INFO | 100.00 / 23 PASS+1 INFO |
| 材质主导（≤45%） | 19.49% (coord2map/coast_dirt) | 17.59%（coord2map/brick） | 21.20%（coord2map/brick） |
| 前三材质（≤75%） | 41.81% | 44.39% | 46.73% |
| 材质种数（≥18） | 25 | 27 | 25 |
| 走廊重复块（邻接≤30% / 单组≤10%） | 5.52% / 0.27%（77 组） | 4.69% / 0.29%（79 组） | 4.67% / 0.30%（86 组） |
| 可走屋顶平屋面占比（≤5%） | 0.00% / 0 张可走面 / 4,325,467 u² | 0.00%（0 张 / 6,619,058 u²） | 0.00%（0 张 / 6,938,185 u²） |
| 门净空 56u | authority=56.0u（doorClearWidth）/ qprobe 未安装（仅权威值判定）/ 3 门 | PASS（authority 56.0u / 3 门） | PASS（authority 56.0u / 3 门） |
| 雾 maxdensity≤0.85 | 0.85 | 0.85 | 0.85 |
| 材质家族≥5 | 5 类 (glass/metal/ground/facade/structure) | 5 类（glass/metal/ground/facade/structure） | 5 类（同左） |
| 屋顶形态 ridge≥2/slope≥2/mat≥3 | ridge=2 slope=2 mat=3 | ridge2/slope2/mat3 | ridge2/slope2/mat3 |
| 立面覆盖（INFO） | 100%（4/4 栋） | 100%（7/7） | 100%（7/7） |
| NAV 主连通≥95% | 100.00%（2851/1/0） | 100.00%（3275/1/0） | 100.00%（3060/1/0） |
| vrad 平行面警告≤0 | 0 | 0 | 0 |
| brush_luma（零≤30%/均亮≥60） | 零 20.9% / 面均亮 121.5 / 3579 面（纯黑 121） | 零 21.3% / 均亮 120.6 / 4371 面（纯黑 130） | 零 18.7% / 均亮 118.7 / 4285 面（纯黑 148） |
| 生成刷平面/包围盒 | dup0 / solids2223 / maxCoord=10,555u / faces=13226 | dup0 / solids2413 / maxCoord10,555u / faces14344 | dup0 / solids2425 / maxCoord10,555u / faces14416 |
| vvis 传送门≤32768 | 3674 | 4314 | 4230 |
| 过曝 worst≤25% | worst=2.87% (island_c1_r619m8_shot_r619m81_l_2050.0_1737.5_427.4_左.png) / 54 张 / 整组 mean 107.16 | 1.39%（`f_2550.0_312.5_357.3_前`）/ 组均 105.52 | 3.65%（`d_3212.5_-337.5_161.1_下`）/ 组均 101.92 |
| 暗片 mean≥40 | 暗片 0/54 张；最暗 island_c1_r619m8_shot_r619m81_f_987.5_-300.0_861.0_前.png mean=60.17 | 0/54；最暗 49.70（`r_-925.0_462.5_991.6_右`） | 0/54；最暗 47.50（`l_-1025.0_-2125.0_133.7_左`） |
| 确定性 golden | match=3 mismatch=0 | match3 / mismatch0 | match3 / mismatch0 |

最终逐项结果完整副本：`_r619_island_mat\c{1,2,3}\gate_r619m8.json` 与 `c{1,2,3}\logs\gate_r619m8.log`；三关退出码均打印 0，但本报告不只看退出码，以 JSON 的 `quality_score/counts/results` 为准。

## 6. 实拍执行记录

- 计划生成器：`_r619_island_mat\make_island_plan.py`（9 站 × 6 向 = 54 机位；pvc 前缀 `pvc_r619m8cN_*`；地形/灯塔/码头/玻璃屋/出生点/海岸低地/最高点/远端补站均取 NAV 区域中心；出发前读生成 VMF 自动定位灯塔/玻璃屋/码头）。
- 拍摄包装：`_r619_island_mat\run_shoot_island.ps1`（`mk_chain36 --markers` 注入 54 相机 → `r512_nav_patch_bspsize` 对齐 NAV 头 → 复制 `sgmb_island_cN` → `r526_shoot36.ps1 -ExpectShots 54`）；全程不开 `setpos`，机位由 chain 自走。
- 拼板：`_r619_island_mat\make_sheets.py` 把每站六向拼为 `cN\preview\key54\sheet_<站>.jpg`（27 张）。

### 6.1 c1 far_slope 四轮定位（如实保留失败证据）

1. **首轮**：`far_slope=(-2875,775,z63)` 是离其余八站最远的低洼区；54/54 判废 0，但带实拍门禁仅 **92.5 分、22 PASS/1 NOT_MET/1 INFO**，唯一 NOT_MET=`shot.too_dark(mean>=40)`，暗片 `island_c1_r619m8_shot_r619m81_d_-2875.0_775.0_127.3_下.png` mean=33.83。证据归档 `_archive_r619_m8\c1_first_dark_run\`（含 `logs\gate_r619m8.json`、原计划、54 原图、拼板）。首轮前的 70 分旧报告 `gate_r619m8_first70.json` 也随该目录保存。
2. **第二轮**：按“首选 z≥150u 高处远站”规则改选 `(-2850,237,z224)`；实拍 run_wide 判废 0，但 `far_slope 下` mean=26.0（西侧山体阴影），必过不了 mean≥40，故未再浪费门禁直接归档 `_archive_r619_m8\c1_second_high_west_dark\`（计划、54 原图、`shots\key54\run_wide.json`）。教训：单纯抬高海拔不等于向阳。
3. **第三轮**：规则再加“排除西侧阴影扇区 x<-2200u”，选北侧高地 `(-362,1862,z405)`；54/54 判废 0，但 `far_slope 下` mean=34.2（机位俯拍到阴面 `coast_cliff` 崖壁，另 `右` mean=42.1 也贴近阈值），仍未通过 mean≥40，未跑终版 gate 直接归档 `_archive_r619_m8\c1_third_north_cliff_dark\`。教训：仅靠离站最远会把机位推到地形边缘，高海拔和避开西侧都不够。
4. **第四轮（终版）**：给计划生成器 `make_island_plan.py` 增加平缓度约束：`far_pool` 要求 `z≥120`、候选 320u 内 NAV 中心高程极差 `_near_range<=60u`、距已选八站 ≥1100u 且 >220u，再取距离最大者（兜底回退旧规则）。由此选出 `far_slope=(2350,-788,z385)`（NAV 100×125、距八站 1447u、邻域落差 31u）。13:33:00 进图，13:45:53 `shot_at` 完成（wrapper 13:46:30 打印 `SHOOT_DONE island_c1 exit=0`）；54/54 ok、判废 0，mean_min/max 62.4/151.2，`far_slope 下` mean=70.7，`shot.too_dark` 暗片 0/54 张；最暗 island_c1_r619m8_shot_r619m81_f_987.5_-300.0_861.0_前.png mean=60.17、`shot.overexposed` worst=2.87% (island_c1_r619m8_shot_r619m81_l_2050.0_1737.5_427.4_左.png) / 54 张 / 整组 mean 107.16。终版带实拍门禁 **100 / 100、23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO**。最终机位计划 `c1\plan_key54_r619m8.json`；改站只动机位计划，不重编 BSP/NAV。主代理 Read 新 `c1\preview\key54\sheet_far_slope.jpg`：下视已见海面/草地/岩石，不再黑片；但草地/土/石多边形硬接缝仍属 7.2 节 M8b 整改项。

### 6.2 c2 首轮污染与重拍

首轮 12:11:31 进图，54 张完成但判废 1：`lighthouse_前` 被 Windows 开始菜单 + WLAN 快开面板覆盖（fg=false，verdict=CONTAMINATED）。压缩证据已归档 `_archive_r619_m8\c2_first_contaminated\c2_lighthouse_f.jpg` 并由主代理 Read 确认。确认无残留游戏进程后以同一 `run_shoot_island.ps1 -Map island_c2` 重拍，12:38:21 完成 54/54 ok、判废 0，重拍 `lighthouse_前` mean=96.2；首轮日志随覆盖丢失，事实以当时读取到的输出与本报告披露为准，终版以重拍 `run_wide.json` 为准。

### 6.3 终版拍摄摘要

| 图 | 进图→完成（shot_at） | 张数 | 判废 | mean_min / max | 组均 |
|---|---|---|---:|---|---:|
| island_c1（第四轮） | 13:33:00→13:45:53（`shot_at`；wrapper 13:46:30 `SHOOT_DONE`） | 54 | 0 | 62.4/151.2 | 107.16 |
| island_c2 | 12:25:29→12:38:21 | 54 | 0 | 52.4 / 160 | 105.52 |
| island_c3 | 12:39:06→12:51:59 | 54 | 0 | 44.8 / 159.4 | 101.92 |

（注：c1 时间为本轮实际进度：13:33:00 进图由 wrapper.log 记录，13:45:53 为 `c1\shots\key54\run_wide.json.gate.shot_at`，13:46:30 为 wrapper 收尾日志，均以文件为准。）

## 7. 实拍目检：材质生效面与显眼缺陷

主代理累计 Read 拼板 30 张：c1 首轮 9/9（8 个未改站与终版机位坐标一致、BSP 未变，沿用首轮目检结论）+ 第三轮 `far_slope`/`high_vista` 2 张 + 第四轮终版 `far_slope` 1 张；c2 终版 9/9；c3 终版 9/9；未重读的 c1 8 站不以旧图冒充重拍，已在此如实披露。原图 1920/2560 原始 PNG 大于 5MiB，目检用拼板；临时压缩观察用 `review_jpg.py`。

### 7.1 新材质确实生效的可读点（正项）

- 草丛/蕨苔/湿苔/火山土/风化岩/海蚀崖/湿砂在近距离和坡面上材质身份可辨，均有法线响应，不再是旧版纯色/低清图。
- 灯塔白漆、红漆分段、灯室玻璃、镀锌钢平台在 `lighthouse` 站可见（c1/c2 终版清晰；c3 灯塔位于山脊建筑群后，视角部分被树与砖房遮挡，属构图问题）。
- 码头木板、安全屋木板有板缝与钉孔；海面呈深青绿斜向浪纹；混凝土裂缝、砖墙、路面湿砂过渡可读。
- 54 机位拍摄无黑屏/白屏/污染（最终），三关暗片 0、过曝 worst 3.65% 以内；c1/c2/c3 平均亮度 100 左右，未因新材质整体压暗。

### 7.2 必须披露的视觉缺陷（不通过项，证据逐条可查）

| 缺陷 | 图/证据拼板 | 现象 |
|---|---|---|
| 草皮 256u 哈希棋盘格 | c2 `sheet_shoreline.jpg`、`sheet_far_slope.jpg`、`sheet_east_dock.jpg`、`sheet_lighthouse.jpg`；c3 `sheet_west_cross.jpg`、`sheet_east_dock.jpg`、`sheet_lighthouse.jpg`、`sheet_far_slope.jpg`；c1 `sheet_glass_house.jpg`、`sheet_high_vista.jpg`（首轮归档）及第四轮 `sheet_far_slope.jpg` | 平地/丘陵按 256u 网格在 `coast_grass`（亮橄榄绿、黄草纹）、`coast_grass_b`（深绿、大片叶形）、`coast_moss`（圆点白花）等 6 个材质间硬切换，相邻格亮度与图案差异大，形成明显棋盘格拼贴；同一瓦片内叶形/圆斑重复可辨。坡面 WVT 也有明显边界折线。 |
| 草地贴图图案过大、贴纸感 | c3 `sheet_glass_house.jpg`、`sheet_west_cross.jpg`、`sheet_east_dock.jpg` 右列近景 | `coast_grass_b` 的叶片、`coast_moss` 的白花点尺寸偏大且每次平铺重复，近看像画上去的贴纸；与真实照片级草地目标有差距。 |
| 车辆/道具悬空、倾斜、穿模 | c1 `sheet_west_cross.jpg`、`sheet_village_plaza.jpg`；c2 `sheet_spawn_shed.jpg`（左后悬空黄色校车）、`sheet_village_plaza.jpg`（倾斜白皮卡、悬空木箱带橙色飘带）、`sheet_shoreline.jpg`（浮空黑色招牌）；c3 `sheet_glass_house.jpg`（白皮卡头翘起、悬空轮胎/黑箱）、`sheet_village_plaza.jpg`（银色面包车整车被抬高、白皮卡尾部悬空、轮胎/木箱散落）、`sheet_east_dock.jpg` 与 `sheet_lighthouse.jpg`（卡车轮胎悬空到镜头前）、`sheet_shoreline.jpg`（车辆、招牌悬在海面） | 车辆与杂物是恢复 `--no-plazas`/道具池后的旧生成器摆放逻辑，未按地形高程与坡度重新落地；c2 `spawn_shed` 与 c3 多站尤其严重，直接破坏真实感与可玩空间。 |
| 地面/广场交接黑缝与锯齿 | c1 `sheet_west_cross.jpg`、c3 `sheet_village_plaza.jpg` 下视、`sheet_west_cross.jpg` 右下、`sheet_shoreline.jpg` | 路面/广场刷子与地形高程不完全咬合，出现黑色楔形空洞或阶梯锯齿边，近景明显漏底。 |
| c2 `high_vista` 机位穿墙 | c2 `sheet_high_vista.jpg` | 机位落在建筑暗窗墙与岩石夹缝内，六向多张被近黑墙面和悬石堵住，构图不可用；NAV 区域中心未排除建筑外沿/贴墙点。 |
| 建筑立面黑窗墙与砖块拼接感 | c1 `sheet_glass_house.jpg`、c2 `sheet_glass_house.jpg`、c3 `sheet_glass_house.jpg`、`sheet_village_plaza.jpg`、`sheet_lighthouse.jpg` | 房屋立面为高明度橙红砖+近黑矩形窗洞，缺窗框/玻璃反射/室内层次，远看像黑窗户贴片；建筑体量与广场仍简陋（属 R623 海岛有机形与建筑升级范畴）。 |
| c3 灯塔/码头主景不突出 | c3 `sheet_lighthouse.jpg`、`sheet_east_dock.jpg` | 灯塔被卡车、树与砖房抢镜；码头站被卡车轮胎近景遮挡，镜头未正对码头主体；说明机位候选需增加可见性检查（射线遮挡/主体朝向）。 |

**归因判断**：新材质公式与贴图本身基本成立（preview 单图与各站近景均支持）；最伤观感的是旧生成器的**地表材质按 256u 硬哈希分格**（M8 本轮把 6 个差异较大的新材质塞进同一哈希池，放大了格缝）与**恢复建筑/道具池后未做落地/净空/机位可见性检查**。因此不把责任推给贴图生成公式，也不宣称整体视觉通过。

## 8. 遗留整改项与下一批

已向 `QUEUE.md` 追加 **`R619-M8b`**（P0，READY，排在 R620 之前），验收判据：

1. **地表连续性**：取消/弱化海岛 256u 六材质硬哈希；改用大尺度低频区域（≥1024–2048u）或同色系过渡，至少保证平地上不出现高反差棋盘格；保留 mat.dominant≤45%、top3≤75%、distinct≥18 与 family≥5。优先评估“草地/蕨苔/湿苔三合一同色系低对比 + 仅陡坡/海岸/火山土按地貌分区”的方案，必要时把 2–3 个草变体收敛为同底图不同细节或改用 WVT 草/土过渡。
2. **贴图尺度与重复**：降低 `coast_grass_b`/`coast_moss` 叶形和白花点尺寸/对比度，避免 256–512u 内可数出的重复图章；增加微尺度草叶噪点，保持 1024 周期无缝。
3. **道具/车辆落地**：海岛恢复的车辆、木箱、轮胎、招牌按 hull 落地并校平，坡度超过阈值的点不摆车；移除悬空件；封堵广场/路面与地形交接黑缝与阶梯边。
4. **机位净化**：`high_vista` 等站选 NAV 中心时排除贴墙/建筑内/树冠下/主体被遮挡点；每站至少三向能看到主景；c3 灯塔与码头站需真正把灯塔/码头拍进画面。
5. **全链复验**：三关重新生成→编译→NAV→54 实拍→带实拍 gate 均 100 分；9×3 拼板逐张 Read 并通过目检；报告写明几何/道具/材质各改了什么。

后续队列顺序：`R619-M8b`（海岛视觉整改）→ R620 metro 非矩形壳 → R621 迷宫 → R622 桥类 → R623 海岛有机形+灯塔 → R624 全量回归/Q6。

## 9. 证据索引

| 类别 | 路径 |
|---|---|
| 材质生成器/清单 | `repo\tool\make_r619_island_materials.py`；`_r619_island_mat\r619_island_materials_manifest.json` |
| 材质预览 | `_r619_island_mat\preview\{sheet_albedo,sheet_tile_2x2,sheet_normal}.jpg`、`baseline_preview\baseline_sheet.jpg` |
| 构建与 NAV | `_r619_island_mat\build\island_c{1,2,3}.{vmf,bsp,nav,log}`；`build_run_fog085.log`；`navgen_evidence\` |
| 编译日志副本 | `_r619_island_mat\gate_logs\vlogs\{island_cN.log,vvis_cN.log,vrad_cN.log}`；`gate_logs\rebuild\` |
| 门禁 | `_r619_island_mat\c{1,2,3}\gate_r619m8.json`、`c{1,2,3}\logs\gate_r619m8.log` |
| 实拍计划/包装 | `_r619_island_mat\make_island_plan.py`、`run_shoot_island.ps1`、`make_sheets.py`；`cN\plan_key54_r619m8.json` |
| 终版实拍 | `_r619_island_mat\c{1,2,3}\shots\key54\{run_wide.json,54 PNG}`；拼板 `c{1,2,3}\preview\key54\sheet_*.jpg` |
| c1 失败尝试归档 | `_archive_r619_m8\c1_first_dark_run\`、`_archive_r619_m8\c1_second_high_west_dark\`、`_archive_r619_m8\c1_third_north_cliff_dark\` |
| c2 首轮污染证据 | `_archive_r619_m8\c2_first_contaminated\c2_lighthouse_f.jpg` |
| 旧活动图归档 | `_archive_r619_m8\_r613_functional_fix\`、`_archive_r619_m8\_r619_shoot\`（Move-Item 未删） |
| 统计 | `repo\reports\r619_island_m8_stats.json`；本报告 `repo\reports\r619_island_material_audit.md` |

## 10. 清理与约束遵从

- 仅本机 Windows `LAPTOP-U7V51QTV` 执行；未使用云主机/子代理。
- 全部代码（生成器、修改的 5 个脚本、VMT/计划脚本）带中文注释。
- 本地 commit、不 push；`git add` 逐文件指定，不用 `git add -A`。
- 临时游戏地图残留（`left4dead2\maps` 下本轮 `sgmb_island_c{1,2,3}.{bsp,nav}` 与旧 `sgmb_island_c{1,2,3}_b1.bsp/.sched.json` 共 12 个文件）与空 `review` 目录收尾走 `tool\recycle_delete.ps1`（回收站），不永久删除；证据图片归档到 `_archive_r619_m8`（不计入活动图片上限）。活动 `_r6*` 图片实测 490 张 ≤ 500 上限。
- 唯一未做：`R619-M8b` 的全部整改、海岛材质 VPK 补入海岛三关打包（留待全量回归 R624/R619-VPK 续作）、Q6 216 全量实拍。
- **信心指数：8.7/10**（材质文件哈希、构建产物、NAV、c1/c2/c3 终版门禁与实拍数据均由文件/JSON 直接读取；c2 首轮污染与 c1 前三轮失败因日志覆盖或未跑终版 gate，仅保留归档图、run_wide 与当时输出，已在正文披露；整体视觉不通过判定有拼板目检支撑）。