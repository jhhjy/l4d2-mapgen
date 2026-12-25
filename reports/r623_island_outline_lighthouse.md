# R623 海岛类有机轮廓（花生 / 月牙湾 / 三岬双湾）与灯塔锁岬角三关验收

- 日期：2026-12-25
- 范围：新建 `tool/lib/island_outline.mjs`；修改 `tool/coord2map.mjs`、`tool/lib/terrain-proc.mjs`、`tool/build_type_campaign.ps1`；`island_c1 / island_c2 / island_c3` 三关生成、编译、独立 NAV、统一门禁、各 54 机位实拍、拼板目检与统计收口。
- 基线：R622（本地 commit `ad6f6c9`，未 push）
- 结论：海岛三关从「径向椭圆 + 角向噪声」改为同一套归一化有机轮廓场驱动地形、内容裁剪、统计与灯塔锚点：c1 `peanut`（西南—东北双瓣花生，腰部两湾）、c2 `crescent`（北岸宽肩 + 南部月牙大湾 + 东南/西南月牙岬）、c3 `cove`（北岸宽肩 + 南侧双湾 + 中央南岬与东、西两岬）。三关陆地面积 **17,064 / 22,482 / 23,317 m²**、岸线周长 **719 / 717 / 792 m**、紧凑度 **0.415 / 0.549 / 0.467**、设计级岬/湾 **2/2、2/1、3/2**；相对 48,400 m² 请求方形省去 **64.7% / 53.5% / 51.8%** 面积；灯塔在三关均锚定指定岬角并落地。三关统一门禁均 **100/100**（23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO），各 **54/54** 实拍 ok、判废 0，15 张最终拼板全部 Read 目检；本地提交（不 push）。独立 NAV 主连通 **97.97% / 98.55% / 99.26%**，但 r494 严口径因连通块数 12/21/15 > 8 仍 `pass=false`，如实披露。数字来源见第 3、4、5 节。

## 一、目标、设计真因与裁定

- 用户 2026-12-23 要求：所有图都只有方形、部分区域根本用不到，应合理规划形状；R618 追加：每张海岛图必须有灯塔并写进计划。R623 顺位承接 R622，目标是把海岛从对称椭圆岛改为有辨识度、有岬湾的有机岛形，并让灯塔不靠摆设、而是落在真实选出的岬角上。
- 旧版海岛地形用径向椭圆叠角向噪声，轮廓接近圆/方，灯塔位置与海岸形状脱节。本轮新增**一个归一化轮廓场 `s`**（`island_outline.mjs`）：`s<=1` 为陆，同一函数同时驱动地形高度、`coord2map.mjs` 的 `inRegion` 裁剪、轮廓统计与灯塔岬角搜索，保证「看到的海岸线 = 能生成内容的范围 = 统计口径 = 灯塔落脚点」。轮廓仅叠约 `0.04` 归一化幅度（≈4~6 m）的低频扰动，保留设计形状可读性，不做碎锯齿。
- **岬角锚点**：三关分别选 `peanut` 东北双瓣主岬（45°）、`crescent` 东南月牙岬（-32°）、`cove` 西侧三岬之西岬（178°）；`terrain-proc.mjs` 在新有机轮廓分支内沿海岸带（`s<=0.982` 内陆满高，`0.982~1.008` 平滑落到海床，`>=1.008` 全海底）生成地形，并在灯塔岬角处叠高斯肩台抬升，保障灯塔底座与环塔地面连续落地；`coord2map.mjs` 用同一岬角参数搜索并记录 `shoreRho / inwardFactor / fieldS / ringMinH / ringMaxS`。
- 旧径向椭圆分支在 `terrain-proc.mjs` 完整保留，供不带 `--island-outline` 的旧图复现；本轮未改门禁阈值、未用降低验收线换通过。

## 二、代码改动（四文件均带中文注释）

### 1. `tool/lib/island_outline.mjs`（新建，184 行）

- 定义三种轮廓 `ISLAND_OUTLINES = ["peanut","crescent","cove"]`；`baseField` 以归一化坐标构造双瓣/宽肩+月牙湾/宽肩+双湾，`coastPerturb` 仅加低频小扰动。
- 导出 `islandOutlineFieldUV / islandOutlineFieldAt / pointInIslandOutline`（统一陆地判定）；`ISLAND_OUTLINE_CAPES` 固化三关岬角标签、角度、`targetS`、`peakRho`；`outlineShoreRho / islandOutlineMetrics / islandCoastMask` 提供岸线、面积周长紧凑度与岬湾统计；全文件中文注释说明每种形状与共享口径。

### 2. `tool/lib/terrain-proc.mjs`（+75 / -1）

- 引入 `islandOutlineFieldAt / islandOutlineCape`；`buildProceduralHeights` 新增 `islandOutline / outlineRect` 参数，新增有机轮廓地形分支，按 `s` 控制海岸带降落与海床，cape 高斯肩台参与高度合成（cove 另有专用海湾/登陆口修正），旧径向分支保留并注释说明。

### 3. `tool/coord2map.mjs`（+172 / -21）

- 解析 `--island-outline`（`off/peanut/crescent/cove`，非法值直接报错）；接入 `inRegion` 轮廓裁剪，使建筑/道路/道具/植被统一落在有机轮廓内，不再生成方形残余。
- 灯塔选点与校验接入 `islandOutlineCape / outlineShoreRho / islandOutlineFieldAt`，记录 `stats.islandOutline`（面积、周长、紧凑度、岬湾计数、coverage、saved%、`lighthouseCape`、`lighthouse` 落地余量等）；相关分支均带中文注释。

### 4. `tool/build_type_campaign.ps1`（+5 / -1）

- 海岛三关构建参数：c1 `--tone-min 0.72 --island-outline peanut`、c2 `--island-outline crescent`、c3 `--island-outline cove`；其余流水线步骤与门禁口径不变。

## 三、轮廓与灯塔锚点实测

数字来源：`D:\L4D2_Work\_r623_work\build\island_cN.gen.stats.json` 的 `islandOutline / islandMeta`；汇总 `reports\r623_island_outline_lighthouse_stats.json`。方法：192×192 归一化网格面积/四邻跨岸岸线；72 向岸线突出度 ≥0.25 统计设计级岬/湾。三关请求方形面积 `requestedSquareAreaM2=48,400`，宽幅包围盒 `wideBboxAreaM2=32,267`，轮廓矩形 `[-4330.71,-2887.14,4330.71,2887.14]`。

| 项 | island_c1 | island_c2 | island_c3 |
|---|---|---|---|
| 轮廓名 / 设计形态 | `peanut` 双瓣花生 | `crescent` 月牙湾 | `cove` 三岬双湾 |
| 归一化陆地面积 (u²) | 26,448,890 | 34,846,870 | 36,141,163 |
| 陆地面积 (m²) | **17,064** | **22,482** | **23,317** |
| 岸线周长 (u / m) | 28,300 / **719** | 28,240 / **717** | 31,187 / **792** |
| 紧凑度 | 0.415 | 0.549 | 0.467 |
| 设计级岬数 / 湾数 | **2 / 2** | **2 / 1** | **3 / 2** |
| 占宽幅包围盒 coverage | 0.5288 | 0.6968 | 0.7226 |
| 占请求方形 coverage | 0.3526 | 0.4645 | 0.4818 |
| 相对请求方形省去面积 | **64.7%** | **53.5%** | **51.8%** |
| 锚定岬角（角度 / targetS / peakRho） | 东北双瓣主岬（45° / 0.88 / 0.95） | 东南月牙岬（-32° / 0.88 / 0.72） | 西侧三岬之西岬（178° / 0.90 / 0.80） |
| 灯塔落地 `shoreRho / inwardFactor` | 1.1956 / 0.965 | 0.9400 / 0.935 | 0.9932 / 0.923 |
| 灯塔 `fieldS / groundH / baseZ` | 0.9385 / 557.4 / 549 | 0.9348 / 546.2 / 538 | 0.9351 / 1136.9 / 1129 |
| 灯塔坐标 `x / y / z / yaw` | 3533.2 / 2355.5 / 549 / 34 | 3228.1 / -1344.7 / 538 / -23 | -3967.5 / 92.4 / 1129 / 179 |
| 环塔 `ringMinH / ringMaxS` | 184.2 / 0.9982 | 346.5 / 0.9742 | 1053.9 / 0.9620 |
| 基座 `top / bottom / drop` (u) | 597 / 189 / 360 | 586 / 361 / 177 | 1177 / 1046 / 83 |
| 海蚀柱 / 礁石 / cubemap | 9 / 1 / 10 | 5 / 8 / 8 | 3 / 13 / 4 |
| 起点道具 / 终局 / 码头 | dock / false / 1 | dock / false / 1 | dock / false / 1 |

- 轮廓可读性：`peanut` 通过两瓣+腰湾省去方形四角，`crescent` 以南侧大湾形成明显月牙不对称，`cove` 的岬/湾计数达到 3/2；三者海岸线均由同一函数驱动，未出现内容跑到海里的方形残留。
- 灯塔落地：三关 `fieldS` 均在 0.93 左右（陆地内），`ringMaxS<1.0` 说明环塔一圈都在陆上；基座 `drop` 83~360u 是按各岬地形自动适配的封底高度，非统一柱子。c1 岬角高差最大（drop 360u），实际拼板中灯塔基座被前景草岩坡遮挡约 1/3（已列视觉债）。

## 四、三关全链结果（最终版）

数字来源：`D:\L4D2_Work\_r623_work\build\island_cN.{vmf,bsp,nav,raw.nav,gen.stats.json}`、`logs\compile_island_cN_final.log`、`logs\nav_gate_r623.json`、`logs\gate_r623_cN.json`、`shots\island_cN\key54\run_wide.json`；汇总 `reports\r623_island_outline_lighthouse_stats.json`。

| 项 | island_c1 | island_c2 | island_c3 |
|---|---|---|---|
| VMF 大小 (B) | 8,570,571 | 9,020,084 | 8,748,986 |
| VMF SHA256（前 12…后 8） | `81A00B29E52D…7A173A8E` | `E24B70A1B734…72244081` | `3F0507823CE8…825A9701` |
| 正式 BSP (B) | **22,402,352** | **23,183,520** | **21,692,868** |
| BSP SHA256（前 12…后 8） | `E469D1FC7D8A…9CD5400A` | `814A1B256BC5…5B7CFE53` | `BB3839C20608…42E67D44` |
| NAV / raw.nav (B) | 3,412,743 / 3,412,743 | 4,332,757 / 4,332,757 | 4,277,515 / 4,277,515 |
| NAV SHA256（前 12…后 8） | `4C8F1096D803…5272A7C4` | `8C8F4D5EBFC5…F27C6348` | `B446FA40549B…7F9A66D3` |
| 独立 NAV areas / comps / outside | 3008 / 12 / 61 | 3593 / 21 / 52 | 3399 / 15 / 25 |
| 独立 NAV 主连通（≥95% PASS） | **97.97%** | **98.55%** | **99.26%** |
| r494 严口径 `pass` / reason | `false` / 连通块 12 > 8 | `false` / 连通块 21 > 8 | `false` / 连通块 15 > 8 |
| `mat.dominant`（≤45%） | 21.83% `coord2map/brick` | 17.99% `coord2map/brick` | 16.31% `coord2map/brick` |
| `mat.top3`（≤75%） / `distinct`（≥18） | 47.71% / 25 | 46.19% / 26 | 44.69% / 25 |
| `mat.crosscheck` | mat.mjs 与 qprobe 21.83/47.71 一致 | 17.99/46.19 vs 17.99/46.20 | 16.31/44.69 vs 16.31/44.68 |
| corridor repeat 相邻 / 最大组 | 8.00% / 0.14%（143 组） | 10.42% / 0.27%（190 组） | 9.25% / 0.35%（136 组） |
| roof.flat_ratio（≤5%） | 0.00% / 0 张可走面 / 6,216,146 u² | 0.00% / 0 / 7,154,982 u² | 0.00% / 0 / 5,740,390 u² |
| 门净宽 / 门数 | 56.0u / 3 门 PASS | 56.0u / 3 门 PASS | 56.0u / 3 门 PASS |
| fog end / farz / 短边比 / maxdensity | 0.949 / 0.600 / 0.85 PASS | 同左 PASS | 同左 PASS |
| visual.family / roof_form | 5 类 / ridge2 slope2 mat3 PASS | 5 类 / 同左 PASS | 5 类 / 同左 PASS |
| facade_coverage（INFO） | 100%（7/7 栋） | 100%（8/8 栋） | 100%（5/5 栋） |
| brush_luma 零 / 面均亮 / 面数（纯黑） | 20.5% / 123.5 / 5992（215） | 20.9% / 123.0 / 6647（348） | 18.2% / 124.7 / 6032（170） |
| solids / maxCoord / faces | 2321 / 10,555u / 13568 | 2472 / 10,555u / 14384 | 2306 / 10,555u / 13382 |
| vbsp dup / bounds / notloaded | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| vvis numportals（≤32768） | 8103 | 9273 | 8977 |
| 统一门禁 `gate_r623_cN.json` | **100/100** | **100/100** | **100/100** |
| 门禁 PASS / NOT_MET / UNKNOWN / MISMATCH / INFO | 23 / 0 / 0 / 0 / 1 | 23 / 0 / 0 / 0 / 1 | 23 / 0 / 0 / 0 / 1 |
| 实拍 `run_wide` | 54/54 ok，判废 0 | 54/54 ok，判废 0 | 54/54 ok，判废 0 |
| 过曝 worst（≤25%） | 1.05% PASS | 1.13% PASS | 0.95% PASS |
| 暗片 / 最暗 mean（≥40） | 0/54 / 58.78 PASS | 0/54 / 44.91 PASS | 0/54 / 44.68 PASS |
| 整组 mean | 100.46 | 104.09 | 100.02 |
| determinism.golden | match=3 mismatch=0 | match=3 mismatch=0 | match=3 mismatch=0 |

- 编译/NAV 链：三关均从最终 VMF 走 `vbsp → vvis → vrad → LDR 转 HDR` 生成正式 BSP，独立 NAV 生成器重跑并经 `r512_nav_patch_bspsize.mjs` 对齐后供门禁与实拍包装器使用；门禁 `vbsp dup_plane+bounds+notloaded=0`、`determinism match=3 mismatch=0`、`vvis numportals` 分别为 8103/9273/8977。
- **NAV 如实披露**：三关主连通率均 ≥95%，门禁 `nav.main_ratio>=0.95` PASS；但 `logs\nav_gate_r623.json` 的 r494 严口径 `pass=false` 三项全是「连通块数 > 8」：c1 12 块/61 区在主分量外（最大离组 24 区，z 528~624、x 2237~2562、y 1387~1725；另有 x3725~3887,y2487~2612 的低位小分量 11 区）、c2 21 块/52 区（最大离组 9 区在码头低位 z60~83，另有 6 区小分量）、c3 15 块/25 区（最大离组 6 区）。主代理裁定：本轮以「主连通≥95% + 门禁100 + 实拍全过」验收，r494 严口径失败保留为已知技术债（c1/c2 均含码头栈桥低位独立小分量，c3 为高台/边缘小分量），不修改阈值、不伪报 pass=true。
- 门禁 INFO 项 `visual.facade_coverage>=60%` 仅证明有立面面片不做视觉验收，三关均 100% 但仍是 INFO，不计分。

## 五、实拍与目检

- 包装器：`shoot_r623_one.ps1`，每关 9 关键站 × 6 向 = 54 机位；统一禁 `setpos`；拍摄前自动归档 `console.log` 并核对尾部无致命错误，装临时注入 BSP 到游戏 maps，拍后移出临时文件并校验 `FORMAL_BSP_UNCHANGED=True`。
- **c1（最终，一轮重拍定版）**：`logs\shoot_wrap_island_c1.log`，09:51:03 启动、10:04:02 结束，`SHOTS_PNG=54 GATE=pass=True total=54 ok=54 black=0 over=0 cont=0`、`FORMAL_BSP_UNCHANGED=True`；`run_wide` started 09:51:10、mean_min 59.6 / max 159.1；`logs\gate_r623_c1.json` 100/100、组均 100.46、最暗 58.78、过曝 worst 1.05%。
- **c2（最终第三轮）**：第二轮 54 图中 `village_plaza_左` 被近距亮黄木货架/木箱占满过曝，改站到 `[-1562,1750,696]`（origin `[-1562,1750,760]`，yaw0 pitch4）并归入 `plans\overrides_r623.json`；第三轮仍因 `far_slope_下` pitch60 过暗（gate 92.5、NOT_MET）重调：先试 pitch28 得 wrapper44.8 余量不足，最终 `far_slope_下` pitch60→**14**。最终 `logs\shoot_wrap_island_c2_v4.log`，10:41:43 启动、10:54:35 结束，`SHOTS_PNG=54 GATE=pass=True total=54 ok=54 black=0 over=0 cont=0`、`FORMAL_BSP_UNCHANGED=True`；`logs\gate_r623_c2.json` 100/100、组均 104.09、最暗 44.91（lighthouse_下）、过曝 worst 1.13%。
- **c3（最终第二轮）**：第一轮 54 全部判 ok，但统一 gate 仅 **92.5/100**（22 PASS / 1 NOT_MET）：`shot.too_dark` 4/54，`glass_house_下` 27.1、`shoreline_下` 35.5、`high_vista_下` 36.5、`far_slope_下` 39.0。首轮实拍归档 `D:\L4D2_Work\_archive_pre_r624\r623_shots_archive\c3_v1_down_dark\`。修正机位并全部同步 `angles`（校验 54/54 无 mismatch）：`glass_house_下` pitch60→18 且 yaw 由 73.1 改 **-16.9**（面朝海岸/海面，避开脚下暗岩顶）、`shoreline_下` 60→16、`high_vista_下` 60→14、`far_slope_下` 60→20，另将 `lighthouse_前` yaw130.55→**155**、pitch-34→**-24**让红白塔身更居中、多纳入左侧天空。试拍证据（已归档 `r623_test_shots`）：`test_down4`（wrapper 47.9/96.7/81.1/67.5）、`test_glassdown3`（三向 88.4/93.4/91.9 选 -16.9 向）、`test_lhview4`（东侧邻楼遮塔，弃）、`test_lhrotate4`（四偏角选 yaw155/pitch-24）。最终 `logs\shoot_wrap_island_c3_v2.log`，11:21:10 启动、11:34:02 结束，`SHOTS_PNG=54 GATE=pass=True total=54 ok=54 black=0 over=0 cont=0`、`FORMAL_BSP_UNCHANGED=True`；`logs\gate_r623_c3.json` **100/100**（23 PASS/0 NOT_MET/0 UNKNOWN/0 MISMATCH/1 INFO），组均 100.02、最暗 44.68（lighthouse_下）、过曝 worst 0.95%。
- **最终拼板全部 Read（15/15）**：`preview\island_cN\key54\s1..s5*.jpg`，三关每关 5 张（每板 2 站、第 5 板 1 站），c1/c2/c3 最终目录逐张由主代理 Read 目检，无黑屏、无过曝白屏、无洋红缺材质；拼板 TAGS 9 MISSING []。
- c1 观感：`spawn_shed` 可见红砖房+黑窗、木板棚与围栏；`glass_house` 有卡车、砖房外挂混凝土斜板；`village_plaza` 大卡车、白面包车、草坡摊；`east_dock` 白艇+蓝海，但左/后为暗崖占大半、D2 只剩下崖顶红白灯塔小顶；`lighthouse` D1 红顶灰观景台红腰带白塔露在草坡后、塔基被前景坡遮约 1/3；`shoreline`/`high_vista`/`far_slope` 为海岸、砖楼、草坡。全部为已知 R619-M8b 视觉债（黑窗砖楼、草坡楔形、外挂斜板）与机位取景限制。
- c2 观感：`east_dock` D1 白艇完整、D2~D4 草岩岸/海面/艇，D6 木甲板+艇边；`lighthouse` D1 红白灯塔完整居中、蓝天棕榈+草坡（主景最佳），D2 海面礁石，D4 草屋顶+红砖外伸斜板；`village_plaza` 新站 D1 白皮卡+广场、D2 白墙+灌木棕榈、D3 铺装+白楼、D4 远景木货架与车不再占满；`far_slope` D6 修后已见砖楼/树/天空并变亮。欠佳处：`spawn_shed` D1 木棚近景占大半较平淡，`glass_house` D4~D6 大片硬化铺装/地面近景略空，`high_vista` 前/上大面积草坡占前景。
- c3 观感：`spawn_shed`/`west_cross` 草地街区、砖房、车辆、轮胎与路灯正常；`village_plaza` 街道、皮卡、货车与远景白楼可读；`glass_house` 下视修后 D6 已是岩崖边+树+草坡+右侧蓝海+左上灯塔尖顶（不再整幅暗岩顶），前/上仍见红白灯塔紧邻巨大黑窗砖楼；`east_dock` 前/下为白艇+海，左/后因码头切入深窄峡湾仍以暗崖壁+天空为主；`lighthouse` D1 红白塔身更居中、左侧天空/海面，但塔东紧贴的巨大黑窗红砖建筑仍占右侧约半幅；`shoreline` 下视修后 D6 为海平线+草岸，`high_vista` 下视 D6 为木甲板+建筑+树，`far_slope` 下视 D6 为草坡海岸+海+巨石，均达曝光门禁且画面可读。
- 归档（`Move-Item`，未永久删除）：首轮/试拍图在 `D:\L4D2_Work\_archive_pre_r624\r623_shots_archive\`（含 `c1_first54`、`c2_v3_farslope_dark`、`c2_second54_plaza_bright`、`c2_first36`、`c3_v1_down_dark` 等）与 `r623_test_shots\`；最终证据仍在 `_r623_work\shots\island_cN\key54`。

## 六、证据、清理与工作区

- 最终证据：`D:\L4D2_Work\_r623_work\build\island_cN.{vmf,bsp,nav,raw.nav,json,gen.stats.json}`、`build\patched\island_cN.nav`、`logs\{compile_island_cN_final.log,nav_gate_r623.json,gate_r623_cN.json,gate_r623_cN_stdout.log,shoot_wrap_island_c1.log,shoot_wrap_island_c2_v4.log,shoot_wrap_island_c3_v2.log}`、`shots\island_cN\key54\`（54 PNG + `run_wide.json`）、`preview\island_cN\key54\`（5 JPG）；统计 `reports\r623_island_outline_lighthouse_stats.json`；试拍计划 `_r623_work\plans\island_c3_{down4,glassdown3,lhview4,lhrotate4,dock6}.json` 与备份 `*.bak_before_*`。
- 活动证据图片实点：归档过程图后，`_r623_work` 活跃图片 **221 张**（162 实拍 + 15 最终拼板 + 其余预览/诊断），`_r622_work` 229 张；活动 `_r6*` 顶层图片合计 **450 ≤ 500**；试拍与旧轮图移入 `_archive_pre_r624`，不占活动配额。
- 进程与游戏目录：`left4dead2 / vbsp / vvis / vrad` 进程 0；游戏 `left4dead2\maps` 无 `island_c*` 松散残留；Steam `left4dead2\screenshots` 0 文件。
- 仓库本轮改动：新建 `tool/lib/island_outline.mjs`、`reports/r623_island_outline_lighthouse.md`、`reports/r623_island_outline_lighthouse_stats.json`；修改 `tool/coord2map.mjs`、`tool/lib/terrain-proc.mjs`、`tool/build_type_campaign.ps1`、`docs/roadmap.md`；`git add` 仅逐项加入本轮文件，本地提交不 push。

## 七、偏差、遗留与下一步

- 偏差：c2 因 `village_plaza` 近距亮货架占满与 `far_slope_下` 俯角过暗共重拍三轮；c3 第一轮 54 全 ok 但 gate 92.5 暴露 4 张下视暗片，修机位后又做 4 组试拍并全 54 重拍一次才达 100/100。所有失败图归档保留，最终数值以本报告表格口径为准。未改门禁阈值。
- 遗留（不阻断本轮，全部如实披露）：① **NAV r494 严口径三关 FAIL（comps 12/21/15>8）**，主连通率达标但不能称 NAV 全绿；② c1 灯塔基被前景草岩坡遮约 1/3、c1/c2 `east_dock` 暗崖占比高；③ c3 `lighthouse`/`glass_house` 旁紧贴巨大黑窗红砖建筑，塔身只能偏转构图缓解，东侧邻楼遮挡的机位试拍已弃用；`east_dock` 左/后仍以峡湾暗壁+天空为主；④ 多处黑窗砖楼、外挂混凝土斜板、草坡位移楔形接缝/草地网格黑缝与铺装近景平淡属 R619-M8b 存量视觉债，非本轮轮廓改动引入，也未靠机位全部遮掉；⑤ c3 灯塔内部可进入与 `--finale-rescue --ending boat` 终局玩法尚未实现（R617 遗留）；⑥ 本轮未做游戏内实机行走/终局通关测试，仅编译/NAV/门禁/实拍验收。
- 队列：R623 DONE；下一项 **R624 六类 18 图全量回归与 Q6**（随后 Q5 剩余技术债：city 全量 vbsp 重编/湿夜 env_cubemap、metro M26 真锁钥与第二废车厢、海岛 VPK 打包等）。

## 八、信心指数

- 轮廓面积/周长/紧凑度/岬湾计数、灯塔落地参数、三关 VMF/BSP/NAV 大小与哈希、门禁 24 项、NAV 主连通、实拍判废/曝光数字均直接来自最终 `island_cN.gen.stats.json`、`gate_r623_cN.json`、`nav_gate_r623.json`、`run_wide.json` 与 `r623_island_outline_lighthouse_stats.json`，15 张最终拼板全部 Read 目检：**9/10**。
- 扣分项：c3 `east_dock`/`lighthouse` 邻楼遮挡与 c1/c2 存量视觉债是否达到用户主观「好看」标准仍有观察空间；NAV 严口径 FAIL 为已披露遗留而非误判：**8/10**。