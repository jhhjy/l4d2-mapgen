# R599：城市广场地标、街景净化与城市地面全灰硬质铺装（三图全链验收）

## 1. 修改内容

修改文件（仅 2 个，均未提交前处于工作区）：

- `tool/coord2map.mjs`（+62/-16 行量级）
- `tool/lib/city_tower.mjs`（lobby 分支地标与基座坡材质）

口径区分：用户要求为“还有很多优化点、继续努力”下持续精修 city 夜景与城市中心感；主代理裁定 R599 聚焦“广场地标 + 街景净化 + 地面去泥土化”，并裁定材质池保持长度与互异材质名以不改变 RNG 取数次数、不修改历史 fog 判据；本轮无子代理建议。

### 1.1 街景净化（仅 city 主题）

`coord2map.mjs` 在 `if (opt.propsOn)` 块新增 `_CITY_DENY` 正则（`props_urban/(boat002|buoy001).mdl`、`props_street/rent_sign2.mdl`）与 `citySafePool(arr)`，统一过滤 `streetProps`、`miscProps` 取池和 `AUTO_ADDITIONS` 展示集（仅 `isCityTheme`）。

- 上次目检发现塔楼南广场的滨水小艇 `models/props_urban/boat002.mdl` 与发白折叠告示牌 `rent_sign2` 已从城市街景池移除。
- 三图最终 VMF 中 `boat002`、`buoy001`、`rent_sign2` 计数均为 **0**（脚本核对三图 VMF 文本计数）。

### 1.2 广场地标：城市中心导视景墙 + 夜城光塔

`tool/lib/city_tower.mjs` lobby 分支末尾新增 14 个 `func_detail` + 2 盏灯（不改 world 墙体/楼板/外门洞）：

- 西侧“城市中心导视景墙”：石基座 + 石墨景墙 + 拉丝钢压顶 + 双面 `neon_sign_city` 灯箱（“CITY CENTER 城市中心”）+ 琥珀灯槽 + 暖白点光；塔楼 local x[-460,-260]、y[-908,-858]。
- 东侧“夜城光塔”雕塑：石基座 + 三根钢管/石墨柱嵌青/琥珀/品红竖霓虹槽；local x[260,460]、y[-908,-858]。
- 世界坐标位于塔楼南广场入口中轴两侧（三图塔心 world (-1200,1200)，groundZ 483）。

### 1.3 城市地面去泥土化（最大工作量）

问题现象：城市广场/道路在夜景暖灯下出现大块棕褐色斑块。逐轮排查：

1. 最初将 `ground_soil` 换为 `ground_asphalt_c`，实拍仍显棕。
2. 继续调整 terrain pool 第六格、塔基坡面和路肩后，`hero_plaza` 6 向快检仍见棕褐色粗骨料斑；放大裁剪确认是粗骨料/卵石纹理，而非泥地贴图本身。
3. 逐个预览 VPK 材质后确认夜景暖灯下显棕的来源：`ground_asphalt_b`、`ground_asphalt_c`（粗骨料）、`ROUTE_MATS.rut` 的 `coord2map/farm_rut`（农场泥辙）、`ROUTE_MATS.grass` 的 `nature/ground_grass02`（荒草）、`_paveMats` 的 `ground_asphalt_b`、`ground_soil`。
4. RNG 关键点：曾把材质池写成重复名/缩短池长度，导致 `diversePick` 的 rng 取数次数变化、几何漂移（c1 solids 8028→7918）。随后改为**保持原池长度与互不相同的材质名**，几何统计完全恢复到 R599 初始值（相对 R598 三图均恰为 +14 地标 func_detail solids）。

最终材质配置：

- city 覆盖：`materialGround=coord2map/ground_sidewalk_a`；`materialRoad=coord2map/ground_asphalt_a`；`materialYard=coord2map/ground_curb`；`ROUTE_MATS.asphalt=coord2map/ground_asphalt_a`、`concrete=coord2map/ground_sidewalk_a`、`rut=coord2map/ground_asphalt_a`、`grass=coord2map/ground_curb`、`dirt=coord2map/ground_curb`、`boardwalk=coord2map/ground_sidewalk_b`、`shoulder=coord2map/ground_curb`。
- `GROUND_POOLS` city：road 池 3 个互异冷灰 `[coord2map/ground_asphalt_a, concrete/blacktop_ext_01, coord2map/ground_curb]`；sidewalk/plaza 为 `[ground_plaza_city, ground_plaza_city_b, ground_sidewalk_c]`。
- 城市地形池 6 个互异冷灰：`[coord2map/ground_plaza_city, coord2map/ground_plaza_city_b, coord2map/ground_asphalt_a, coord2map/ground_curb, coord2map/ground_sidewalk_c, coord2map/ground_sidewalk_b]`（两处生成分支同步）。
- `_paveMats` city：`[coord2map/ground_plaza_city, coord2map/ground_plaza_city_b]`；city 路肩缓坡与塔基坡侧面材质改为 `coord2map/ground_plaza_city`。
- 三图最终 VMF 中 `ground_soil`、`ground_asphalt_b`、`ground_asphalt_c`、`farm_rut`、`ground_grass02` 计数全部为 **0**。

## 2. 三图全链结果

| 指标 | city_c1 | city_c2 | city_c3 |
|---|---:|---:|---:|
| seed | 2001 | 2002 | 3004 |
| VMF 字节 | 14,097,977 | 13,886,770 | 13,996,283 |
| solids / faces | 8028 / 47,896 | 7912 / 47,200 | 7979 / 47,602 |
| BSP 字节 | 39,504,888 | 39,233,364 | 39,898,468 |
| NAV 字节 | 19,149,353 | 19,218,347 | 19,579,856 |
| NAV areas | 9058 | 9314 | 9245 |
| components | 96 | 95 | 99 |
| 主连通率（gate 口径） | 97.60% | 97.64% | 97.50% |
| outside_main | 217 | 220 | 231 |
| gate PASS / NOT_MET / UNKNOWN | 22 / 1 / 0 | 22 / 1 / 0 | 22 / 1 / 0 |
| QUALITY_SCORE | 100 | 100 | 100 |
| 探针 PASS | 15/16 | 15/16 | 15/16 |
| P10b 主分量 F1–F8 area | 127/231/82/164/112/150/104/138 | 126/231/82/164/112/150/104/130 | 134/231/84/164/112/150/104/134 |
| X3 主分量楼层覆盖 | 9/9 | 9/9 | 9/9 |
| 54 机位实拍判废 | 0/54 | 0/54 | 0/54 |
| 材质主导 | 13.30% (ground_plaza_city_b) | 13.31% (ground_plaza_city_b) | 13.83% (ground_plaza_city_b) |
| 材质前三 | 39.11% | 39.77% | 39.42% |
| 材质种类数 | 51 | 51 | 51 |
| 走廊相邻重复 | 18.40% / 994 组 | 18.37% / 985 组 | 18.24% / 995 组 |
| 最坏过曝 | 1.30% | 0.48% | 1.97% |
| 实拍最暗（gate） | 41.43 | 41.05 | 40.41 |
| vrad 平行面警告 | 0 | 0 | 0 |

三图共用同一份 R599 生成器源码与夜景参数：`--center 22.817,108.3665 --radius 120 --no-osm --terrain proc --flat-ground --curbs --crosswalks --time-of-day night --weather clear --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88`，塔心均 (-1200,1200)。

编译/NAV 记录：每图 `run_compile_r599.ps1`（vbsp 前若干次 0xC0000005 崩溃后成功，vvis 12–15s，vrad -both 约 292–305s）；c1 几何与早前 R599 navgen 相同，复用 `gen\navgen\city_c1.gen.nav` 重打补丁；c2/c3 通过 `run_nav_r599.ps1`（navharness 夹具 + 引擎生成）产出 `gen\navgen\city_cN.gen.nav`，再 `run_patch_nav_r599.ps1` 写入 BSP。

### 2.1 唯一 NOT_MET 与探针唯一 FAIL

- gate 唯一 NOT_MET 仍是历史 `fog.end>=0.55*短边`：fogend 7,271u / 短边 14,926u = 0.487，三图一致；本轮未改判据。
- 探针唯一 FAIL 为 P10（要求 gate not_met=0），根因同上；nav 主连通率三图均 ≥95%，P10b 与 X3 全 PASS。
- r494 严格门仍对 components>8 报 FAIL（96/95/99），主连通率以 gate `nav.main_ratio>=0.95` 判定。

### 2.2 视觉目检

- c1 `hero_plaza` 最终 6 向快检与 54 实拍前视：广场为连续冷灰石板铺装，无棕色泥斑/粗骨料斑块。
- c1 中轴最终材质重拍（`_r599_c1/preview/peek2/s1_plaza_front.jpg`，1 站 17:17）：灰色石板中轴通透，左侧导视景墙“CITY CENTER 城市中心”霓虹灯箱与右侧青/琥珀/品红竖霓虹光塔清晰可见，门口无小艇、无白色告示牌。
- c1 最终 54 实拍 `preview/key54/s2_hero_plaza.jpg`、`s1_main_street.jpg`、`s8_lobby.jpg` 已目检：灰色广场、真透明玻璃幕墙塔楼、霓虹酒店、通透大堂入口均正常。
- c2 最终 54 实拍 `preview/key54/s2_hero_plaza.jpg` 已目检：灰色石板广场无棕斑。
- c3 最终 54 实拍 `preview/key54/s2_hero_plaza.jpg`、`s1_main_street.jpg`、`s8_lobby.jpg` 已目检：广场/街道为冷灰石板，无棕色泥斑，塔楼玻璃幕墙与“夜市”霓虹、大堂门洞通透正常。

## 3. 证据路径

- c1：`D:\L4D2_Work\_r599_c1\gate_r599.json`、`city_probe_r599.json`、`city_probe_r599.md`、`nav_gate.json`、`nav_stats.json`、`nav_polys.json`、`gen\city_c1.gen.stats.json`、`gen\city_c1.vmf`、`gen\city_c1.bsp`、`gen\patched\city_c1.nav`、`shots\key54\`（54 张）、`preview\key54\s1…s9.jpg`、`shots\peek2\R599p_shot_R599p_f_-1200.0_-80.0_560.0_前.png`、`preview\peek2\s1_plaza_front.jpg`、`preview\peekhero\s1_hero_plaza.jpg`。
- c2：`D:\L4D2_Work\_r599_c2\gate_r599_c2.json`、`city_probe_r599_c2.json`、`city_probe_r599_c2.md`、`nav_gate.json`、`nav_stats.json`、`nav_polys.json`、`gen\city_c2.gen.stats.json`、`gen\city_c2.vmf`、`gen\city_c2.bsp`、`gen\navgen\city_c2.gen.nav`、`gen\patched\city_c2.nav`、`shots\key54\`、`preview\key54\s1…s9.jpg`。
- c3：`D:\L4D2_Work\_r599_c3\gate_r599_c3.json`、`city_probe_r599_c3.json`、`city_probe_r599_c3.md`、`nav_gate.json`、`nav_stats.json`、`nav_polys.json`、`gen\city_c3.gen.stats.json`、`gen\city_c3.vmf`、`gen\city_c3.bsp`、`gen\navgen\city_c3.gen.nav`、`gen\patched\city_c3.nav`、`shots\key54\`、`preview\key54\s1…s9.jpg`。
- 材质/道具 VMF 计数核对：三图 VMF 文本中 `ground_soil`/`ground_asphalt_b`/`ground_asphalt_c`/`farm_rut`/`ground_grass02`/`boat002`/`buoy001`/`rent_sign2` 均为 0。
- 辅助预览与排查裁剪：`D:\L4D2_Work\_r599_work\`（`neon_preview\` 材质拼板、`brown_crop.jpg`、`final_hero_f.jpg`、`c3_hero_f.jpg`、`axis_final.jpg` 等）。

## 4. 遗留与下一轮（R600 候选）

- 目检观察：c1 广场入口花园行 `models/props_urban/mega_phone001.mdl`（world 约 (-1063,202,486)）夜景下像黑色小动物/黑团，中轴最终快检图右侧仍可见；R600 优先从城市街景池清理或替换该模型。中轴地面还有一块黑色八角立牌（位于景墙与光塔之间偏中轴），R600 目检确认来源并处理。
- 广场地标在 `hero_plaza` 机位偏侧向，中轴机位才醒目；R600 可评估地标布置或补一处中轴可见的广场主视觉。
- 历史遗留：fog 下限 NOT_MET 0.487；P11 电梯 12 张沿用 `_r580_c3\shots\elev12` 归档未重拍；电梯实际乘坐仍未游戏内验证；216 全量实拍未做；旧 addons VPK 材质覆盖风险未清。
- 本轮仅本地提交，不 push GitHub；R564 起均保持本地提交。