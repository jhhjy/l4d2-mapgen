# R606：metro 三图安全屋瓷砖化 / 安全屋净空 / 地表街具净化 与 66 机位逐站实拍验收

- 日期：2026-12-23
- 范围：`metro_c1`（seed 2011 / variant 0 / scale 1.00）、`metro_c2`（seed 2012 / variant 1 / scale 1.04）、`metro_c3`（seed 2013 / variant 2 / scale 1.08）
- 性质：Q5 批次 3（metro 二轮视觉遗留修复），本地提交，不 push GitHub
- 证据根：`D:\L4D2_Work\_r606_metro_c1`、`_r606_metro_c2`、`_r606_metro_c3`
- 首轮过曝证据归档：`D:\L4D2_Work\_archive_pre_r606\c1_r606pre\`（Move-Item 归档，未删除）

## 1. 背景与问题

旧版 metro 实拍只用 `key36` 拍枢纽站及少量月台，未拍 H1/H2/H3 安全屋，导致以下问题长期漏检：

1. 起点/终点安全屋沿用了城市地面图的红砖墙 `_shedWallMat = opt.materialWall`，与站厅白瓷砖/蓝腰线割裂。
2. metro 安全屋位于站厅/月台中央，而列车、月台长椅、站厅随机杂物没有避让安全屋：
   - 旧 Q5b `c1`：安全屋内 3 件违禁物（`metro_train_2_1`、`metro_bench_2_1_2`、`metro_train_4_2`）；
   - 旧 Q5b `c2`：安全屋内 5 件（列车/长椅/`bench001` 等）；
   - 旧 Q5b `c3`：安全屋内 3 件（含 `station_junk wood_pallet_01`）。
3. `coord2map.mjs` 三段通用“地面街道家具/车辆/沿街官方街具”逻辑未排除 `opt.metro`，把消防栓、邮筒、报箱、街椅、垃圾桶等地面街具塞进地下站厅与安全屋。
4. `metro.mjs` 站厅中央悬挂导向牌及其 2 盏底部补光灯（`255 242 214 150`）跨进相邻安全屋；安全屋改白瓷砖后反照率提高，首轮 c1 `H2_02` 四向墙面均值 188~202、过曝像素 26%~33%（>25% 门禁）被实拍抓出。

## 2. 本轮修改（全部带中文注释）

### 2.1 `tool/coord2map.mjs`

- `_shedWallMat`：`opt.metro` 时安全屋墙面改 `coord2map/metro_wall_tile_a`；海岛仍为码头木板，其他地面图沿用原 `materialWall`。
- 三段街具/车辆/沿街官方街具条件统一增加 `&& !opt.metro`，地下 metro 不再生成地表街具与车辆。
- 安全屋灯光：`_shedCorePower = opt.metro ? 175 : 320`、`_shedRingPower = opt.metro ? 100 : 180`；只降低 metro 安全屋吊灯与 4 盏吸顶灯，其余地图不变。

### 2.2 `tool/lib/metro.mjs`

- 新增 `_shelterRects`：起点取距地图中心最近的 route 点（H2 出生屋）沿起点方向外推 320u、±200u；终点取 `route[-1]` 沿末段方向外推 320u、±200u（与 `coord2map.mjs` 半宽 200 的安全屋算法一致）。
- 列车：模型包络半长 256.4u + 半宽 59.6u + 10u 净空，命中安全屋则跳过该节车（P1 单节车取消；P3 东端第二节取消、西端第一节保留）。
- 月台长椅：按 yaw90 后包络 70×110u + 6u 净空跳过命中安全屋的长椅（门洞与室内净空，两侧各保留 2 张对称长椅）。
- 站厅随机杂物：按安全屋外扩 90u 跳过（托盘/塑料箱/纸箱/桶等不进入安全屋或贴墙遮门）。
- 悬挂导向牌：牌面 AABB（hx±260 × hy±170±10，外扩 8u）与安全屋相交时整组跳过牌面、吊杆与两盏 150 亮底部补光，保留未重叠的另一侧吊牌。

### 2.3 `tool/r606_metro_shelter_audit.py`（新增）

离线审计脚本：读取 `gen.stats.json` + VMF，按与生成器相同的安全屋矩形算法统计：

- 安全屋内违禁 prop（排除合法 `prop_door_rotating_checkpoint`）；
- 安全屋内站厅吊牌底部补光灯数量；
- 全图列车/室内长椅/站厅杂件行李/垃圾桶/仅地表街具数量；
- 输出 `shelter_audit_old.json`（旧 Q5b 对照）与 `shelter_audit_new.json`（R606 产物）。

## 3. 三图全链结果

生成参数：`--center '22.817,108.3665' --radius 120 --no-osm --no-compile --no-terrain --metro --name metro_cN --seed 20xx --metro-variant X --metro-station-scale X --out-dir gen`。

| 项目 | metro_c1 | metro_c2 | metro_c3 |
|---|---:|---:|---:|
| VMF 字节 | 4,847,563 | 4,945,973 | 4,936,005 |
| BSP 字节 | 25,853,136 | 25,954,224 | 25,932,232 |
| solids / faces（门禁） | 2740 / 16472 | 2794 / 16796 | 2788 / 16760 |
| vbsp / vvis / vrad 秒 | 2 / 100 / 49 | 2 / 97 / 49 | 2 / 97 / 51 |
| portals / 余量 | 20726 / 12042 | 20831 / 11937 | 20931 / 11837 |
| NAV 主连通（areas/comps/outside） | 98.52% (1893/12/28) | 98.72% (1952/12/25) | 98.25% (1881/14/33) |
| patched NAV 字节 | 1,003,612 | 1,130,330 | 1,199,692 |
| gate 分数 / 计数 | 100/100（22 PASS + 1 NOT_MET + 1 INFO） | 100/100（同） | 100/100（同） |
| 材质 dominant / top3 / distinct | 21.89% / 49.02% / 43 | 21.64% / 48.76% / 43 | 21.40% / 48.65% / 43 |
| 刷面均亮 / 零亮度占比 | 154.6 / 7.3% | 150.3 / 7.4% | 154.7 / 7.8% |
| 门净宽 / 门数 | 56.0u / 3 | 56.0u / 3 | 56.0u / 3 |
| 实拍评分整组 mean | 114.41 | 116.52 | 116.15 |
| 实拍最曝（三通道≥250，门禁口径） | 12.97% | 5.78% | 14.61% |
| 实拍最暗 / 暗片数 | 54.40 / 0 | 63.54 / 0 | 51.43 / 0 |
| 实拍张数 / gate 判废 | 66 / 0 | 66 / 0 | 66 / 0 |

说明：

- 三图 gate 唯一 NOT_MET 均为历史 `visual.family_ok>=5`（metro 家族 3 类 glass/metal/structure，与 Q2/Q4/Q5 基线一致，非本轮回归），1 INFO 为 facade_coverage 信息项；0 UNKNOWN / 0 MISMATCH。
- 三图 `nav_gate.json` 旧 `r494` 严口径 `comps>8` 仍显示 FAIL（12/12/14），与 Q4/Q5 历史基线一致，未修改阈值；硬指标主连通率均 ≥95%（98.52/98.72/98.25%）。
- c2/c3 的 NAV 沿用 Q5b 的 `gen.nav` 并仅做 BSP 大小补丁（`r512_nav_patch_bspsize.mjs`）：R606 只改材质、安全屋灯光与 solid=0 的动态道具/非碰撞街具，未改 NAV 几何；三图主连通率与 Q5b 一致。
- 证据：各图 `gate_r606.json`、`gate_r606.results.json`、`metro_r606_probe.json/.md`、`nav_stats.json`、`nav_gate.json`、`score_r606_cN.json`、`logs/build_cN.log`、`logs/shoot_key60.log`、`gen/metro_cN.build.json`。
- 三图 metro 探针 `checks_fail=0`（14 项检查均 PASS，`metro_r606_probe.json`）。

## 4. 安全屋/站厅实体离线审计前后对照

来源：各图 `shelter_audit_old.json` / `shelter_audit_new.json`（Bash 汇总，脚本 `tool/r606_metro_shelter_audit.py`）。

| 指标 | c1 旧 → 新 | c2 旧 → 新 | c3 旧 → 新 |
|---|---:|---:|---:|
| 安全屋内违禁 prop | 3 → **0** | 5 → **0** | 3 → **0** |
| 安全屋内吊牌底部补光灯 | 5 → **0** | 5 → **0** | 5 → **0** |
| 全图列车 | 6 → 4 | 6 → 4 | 6 → 5 |
| 室内长椅 | 13 → 12 | 13 → 12 | 13 → 11 |
| 站厅杂件/行李 | 24 → 24 | 25 → 25 | 33 → 29 |
| 垃圾桶 | 17 → 16 | 13 → 12 | 13 → 12 |
| 仅地表街具（消防栓/邮筒/报箱/街椅/地面垃圾桶） | 5 → **0** | 5 → **0** | 3 → **0** |
| 安全屋矩形起点/终点中心 | (-578.87,-2318.77) / (4634.40,4486.06) | (-1823.98,-1073.65) / (4628.21,4498.17) | (-1328.87,-1568.77) / (4489.02,4632.95) |

- 新图 `furniture_models` 仅剩 `garbage_can002.mdl`（c1 16、c2 12、c3 12）；旧图中的 `firehydrant.mdl`、`newspaper_dispensers.mdl`、`bench001.mdl`、`trashbin01.mdl` 全部归零。
- 安全屋内吊牌补光灯与违禁 prop 均归零；`pass_inside_zero=true`、`pass_hang_lights_zero=true`。

## 5. 实拍目检（66 张/图，11 点×6 向）

- 机位计划：三图 `plan_station60.json` 各 66 个 camera，标签 `H1_01`、`H2_01`、`H2_02`（安全屋内）、`H2_03`、`HUB_B1`、`HUB_B2`、`HUB_B3A`、`HUB_B3B`、`H3_01`、`H3_02`、`H3_03`（终点安全屋内）；方向顺序前/左/后/右/上/下，水平 pitch=4、上 60、下 -60。
- 脚本：各图 `run_shoot.ps1` → `mk_chain36.py --markers` → `r512_nav_patch_bspsize.mjs` → `r526_shoot36.ps1 -UseMarker -ExpectShots 66` → `r575_contact_sheet.py --per-sheet 2`（6 张拼板）→ finally 还原正式 BSP/NAV 并 MD5 校验。
- 三图收尾日志均输出 `RESTORED final metro_cX bsp match=True`；实拍完成行 `完成 66 张`。
- **c1 首轮白瓷砖过曝修复验证**：c1 首轮 `H2_02` 四向前/左/后/右均值 202.4/199.8/188/192.6、过曝 33%/30%/28%/26%（证据 `_archive_pre_r606\c1_r606pre\diag_H2_02.jpg` 及首轮拼板）；降灯 + 剔除吊牌后终版 `H2_02` 六向均值 132.8/138/129.3/117/104.3，过曝 1%/1%/1%/1%/0%，全部 ok。c2 `H2_02` 六向均值 140.8/137/115.2/127.4/114.8/132.6、过曝 ≤1%；c3 `H2_02` 前/左为 128.6/137.3、过曝 1%，六向全部 ok（各图 `logs\shoot_key60.log`）。
- **逐张 Read 目检的拼板**：c1/c2/c3 各 6 张（`preview\key60\s1_H1_01_H2_01.jpg`、`s3_H2_02_H2_03.jpg`、`s5_HUB_B1_HUB_B2.jpg`、`s7_HUB_B3A_HUB_B3B.jpg`、`s9_H3_01_H3_02.jpg`、`s11_H3_03.jpg`），共 18 张全部看过。
  - 安全屋内部（`H2_02`、`H3_03`）：白瓷砖墙面干净、色调暖白不过曝、无列车/长椅/行李堆/垃圾桶；`H2_02` 可见幸存者与内墙，`H3_03` 仅白瓷砖墙、地面与墙脚，确认真净空。
  - 安全屋门外（`H2_01`）：蓝灰/白瓷砖外墙 + `checkpoint` 门，门洞无长椅遮挡。
  - 站厅与枢纽（`H1_01`、`H2_03`、`HUB_B1`、`HUB_B2`、`HUB_B3A`、`HUB_B3B`、`H3_01`、`H3_02`）：站厅白瓷砖、腰线、柱列、长椅、导向牌、线网图、闸机、废车厢与月台均可读；不再出现消防栓/邮筒/报箱/街椅/地面垃圾桶等地面街具。

## 6. 主代理裁定（技术决策，不逐项请示）

1. **c1 首轮安全屋过曝按“安全屋降灯 + 剔除重叠吊牌与底部补光”解决**，不改门禁阈值也不改实拍评分口径；只影响 metro，不改 city/其他地图。
2. **R606 只聚焦安全屋瓷砖/净空与地下地表街具净化**；首轮和终版目检发现的“官方 `luggage_pile1.mdl` 行李堆无接触阴影显得略悬空/杂乱”、c1/c3 `H3_03` 顶部边缘可见站厅墙面蓝色站名条残片等观感问题，登记为 Q5 后续项（必要时 R607 单独立项），不在本轮扩大改动面以免作废已验收的三图全链证据。

## 7. 验证局限与遗留（如实披露）

- **c3 `H3_01_r` 拍摄脚本单帧严口径提示**：`logs\shoot_key60.log` 以“任一通道≥250”诊断阈值标出 `H3_01_r` 过曝 27%（判废 1 张）；门禁与 `shot_score.py` 的正式口径为“三通道同时≥250”（历史统一口径），该帧为 26.54% 诊断值、正式过曝 0%，c3 整组门禁 worst=14.61%（`HUB_B2_b`），`shot.overexposed<=0.25 PASS`。人工压图目检 `diag_H3_01_r.jpg`：白瓷砖受光略亮但纹理/蓝牌文字可读、未出现纯白死区。为保持判据一致，不改阈值；若后续用户要求连诊断口径也清零，可在 R607 对 H3 南墙灯局部降功率重拍。
- **c1/c3 终点安全屋 `H3_03` 上方站名蓝条残片**：c1 左侧墙顶可见整段“火车站 RAILWAY STATION”蓝牌，c3 前/后视顶端可见少量蓝底残片；c2 为空白净墙。未影响室内净空与曝光，但观感上属于标识穿入安全屋，登记后续。
- **行李堆观感**：`metro_wait_luggage` 及站厅随机杂物中的 `luggage_pile1.mdl` 是官方机场行李堆模型，呈多件行李斜靠堆叠；因 `disableshadows=1` 无落影，部分视角显“悬空乱堆”。长椅（`bench_indoor001a.mdl`）木腿落地观感正常。
- **NAV 历史基线**：`r494_nav_gate.py` 旧严口径 `comps>8` 仍报 FAIL（12/12/14），与 Q4/Q5 相同，不改阈值；主连通 98.52/98.72/98.25% 均 ≥95%。
- **Q6 216 全量实拍未做**；本轮三图 66 张为 11 点逐站快检，不冒充 216 全量。
- 截图与编译仅在 `D:\L4D2_Work` 与 Steam 临时 maps 目录操作，收尾已还原正式 BSP/NAV（MD5 match=True）；无游戏/编译进程残留。

## 8. 图片与文件整理

- c1 首轮 60 张原图、10 张拼板、`diag_H2_02.jpg` 及旧 gen/logs/audit 用 `Move-Item` 移至 `D:\L4D2_Work\_archive_pre_r606\c1_r606pre\`，未删除；`_archive_pre_r606` 当前共 197 张图片（含本轮移入的 71 张与更早归档的 `metro_q5b_cX` 备份等），全目录保留待用户统一清理。
- 活动目录图片实点：city c1/c2/c3 104+75+75 + `_r605_ac_diag` 17 + `_r605_walnut_diag` 3 + `_r606_metro_c1` 77 + `_r606_metro_c2` 72 + `_r606_metro_c3` 73 = **496 < 500**。

## 9. 复现/证据索引

- c1：`D:\L4D2_Work\_r606_metro_c1\`（`gen\metro_c1.vmf|bsp|gen.stats.json|build.json`、`gen\patched\metro_c1.nav`、`gate_r606.json`、`metro_r606_probe.json/.md`、`score_r606_c1.json`、`shelter_audit_old.json|new.json`、`nav_stats.json`、`shots\key60\` 66 PNG、`preview\key60\` 6 JPG、`logs\`、`run_gen_build.ps1`、`run_shoot.ps1`、`run_gate.ps1`、`plan_station60.json`）
- c2：`D:\L4D2_Work\_r606_metro_c2\` 同名产物
- c3：`D:\L4D2_Work\_r606_metro_c3\` 同名产物 + `diag_H3_01_r.jpg`、`diag_lights.py`（诊断）
- 首轮 c1 归档：`D:\L4D2_Work\_archive_pre_r606\c1_r606pre\`（含 `preview\key60\s1..s10.jpg`、`diag_H2_02.jpg`、60 张旧图、旧 `gen`/`logs`/审计）
- 旧 Q5b 对照：`D:\L4D2_Work\_r603_q5b_c{1,2,3}\gen\metro_cN.{vmf,gen.stats.json}`、`metro_q5b_probe.json/.md`