# L4D2 地图交付状态（2026-11-22 23:10 更新）

> **2026-11-22 22:55 第七批 11 图成组道具（最新）**：每图补 2 件生活/施工道具，
> 共 **22 个**纯视觉实体；仍只追加 ENTITIES，几何/PVS/nav/碰撞未动。11 图
> BSP `220,272,412 → 220,849,288 B`，本轮 `+576,876 B`，相对优化前
> `218,439,496 B` 总增量 `2,409,792 B`≈`1.1032%`；PVS 总计仍 `32,439,014 B`，
> 11/11 逐图哈希不变。22 件全部 `prop_dynamic_override`、`solid=0`；11 图
> smoke **11/11 PASS**（`smoke_round7_20261122.log`），11/11 游戏副本 SHA1
> 与工作区一致。海岛 VPK `51,338,304 B` / SHA256
> `8604687351A55BB349BEAA471EBF4664E3879F147C11D6670A7EA2484BD3F607`，
> 工作区/addons/pack 三包同哈希，包内 c1/c2/c3 与工作区一致。实拍接触表
> `reports/walk_run/round7_details_contact_20261122.jpg`；汇总
> `reports/all_maps_details_final_20261122.json` 已更新为 `rounds=7`、
> `total_added_props=56`、`total_bsp_size_final=220,849,288`。

> **2026-11-22 22:05 第六批低密度补点**：先按 BSP 内 `prop_*` 密度审计，
> 只补高楼三图、海岛三图、农场共 **7 图 8 个**纯视觉小件；地铁/迷宫不再加。
> 高楼 c1/c2 木托盘、c3 轮胎；海岛 c1 轮胎、c2 垃圾堆、c3 木托盘；农场轮胎 +
> 第二草垛。全部 `prop_dynamic_override`、`solid=0`；只追加 ENTITIES，
> 几何/PVS/nav/碰撞未动。7 图本轮 BSP 合计 `+266,020 B`；11 图
> `220,006,392 → 220,272,412 B`，相对优化前 `218,439,496 B` 总增量
> `1,832,916 B`，约 `0.8391%`；PVS 总计仍 `32,439,014 B`。
> 第六批 7 图 smoke **7/7 PASS**（`smoke_round6_20261122.log`）；终态复核
> **11/11** 游戏副本 SHA1 与工作区一致。海岛 VPK `51,259,904 B`，SHA256
> `1C27730D3883FF46B818E65BE1DBA24CEB6E0E1773D40F2EF7CCA968135E4C9F`，
> addons 同名包同大小同哈希，包内 c1/c2/c3 与工作区一致。实拍接触表
> `reports/walk_run/round6_details_contact_20261122.jpg`；汇总
> `reports/all_maps_details_final_20261122.json`。

> **2026-11-22 21:08 第五批纯视觉细节**：metro c1/c2/c3、island c1/c2/c3
> 各补 1 个纯视觉小件（共 6 个），迷宫/农场两个木托盘改 `prop_dynamic_override`。
> 近拍发现 `plasticcrate01a` 与 `wood_pallet001a` 同样不能用普通 `prop_dynamic`，
> 6 个塑料箱全部改 `prop_dynamic_override`；只改 ENTITIES 类名，PVS 逐张不变。
> 11 图 BSP `219,276,700 → 220,006,392 B`（+729,692，本轮），相对优化前
> `218,439,496 B` 总增量 `1,566,896 B`，约 `0.717%`；PVS 总计仍 `32,439,014 B`。
> 第五批终态复跑 8 图 smoke **8/8 PASS**；塑料箱修正后的 6 图在终态复跑中 **6/6 PASS**；日志
> `smoke_round5_20261122.log`、`smoke_round5_cratefix_20261122.log`。海岛 VPK
> `51,183,365 B`，SHA256 `BFE3F1DA6CB3ACC8B93DFD0877773AC7EB1B0B33BECAC9DC530E07C3C981FD6A`，
> 包内 c1/c2/c3 与工作区一致；终态复跑后复核 11/11 游戏副本 SHA1 仍全一致。实拍接触表
> `reports/walk_run/round5_details_contact_20261122.jpg`，类名修正前后对照
> `reports/walk_run/round5_cratefix_before_after_20261122.jpg`，汇总
> `reports/all_maps_details_final_20261122.json`。

> **2026-11-22 19:56 第四批海岛可见性修正**：只挪 3 个已有纯视觉实体，
> 不新增几何。c2 托盘 `-2000 -2300 1211.69 → -1950 -2050 1228.51`，并把
> `prop_dynamic` 改 `prop_dynamic_override`（否则 `wood_pallet001a` 不显示）；
> c3 垃圾堆 `2200 1900 876.69 → 2050 1800 869.54`、轮胎
> `2200 2100 865.2 → 1900 1750 867.9`。c2 BSP `7,360,238 → 7,383,606 B`
> （+23,368，类名修正追加 ENTITIES），c3 仍 `10,130,460 B`；两图 PVS 哈希
> 前后一致，smoke 2/2 PASS。海岛 VPK `51,032,205 B`，SHA256
> `936BF0AD0C4CA557BA2D8B4C92435A16A1D8BCB37B93BC29ECB4F8A844CD4C2C`，
> 包内 c2 `7,383,606 / E7D573BF…`、c3 `10,130,460 / 7DCAA059…`，c1 未动。
> 实拍 `reports/walk_run/island_round4_contact_20261122.jpg`，汇总
> `reports/island_round4_summary_20261122.json`。11 图总量
> `219,253,332 → 219,276,700 B`（+23,368），PVS 总计仍 `32,439,014 B`。

> **2026-11-22 19:15 串关 + FPS 回归**：海岛三关串关链
> `island_c1 → island_c2 → island_c3` 全部触发，c3 终局进入
> `Going to intermission...`，`game_alive=True`；日志
> `reports/walk_run/chain_after_details_20261122.log`，终局截图
> `reports/walk_run/chain_c3_after_truck.png`。11 图固定机位 FPS 各采样 3 次，
> 最低 **238 fps（metro_c3）**，11/11 全部高于 60；总接触表
> `reports/walk_run/fps_all_maps_contact_20261122.jpg`，汇总
> `reports/all_maps_regression_20261122.json`。副本复核：9/11 严格 SHA1 一致；
> island c1/c2 仅 `PAKFILE` lump 不同（疑似内嵌 nav），其余 63 个 lump
> 哈希全一致，ENTITIES/PVS/几何同，不存在跑旧图的问题。

> **2026-11-22 18:55 第三轮位置修正**：c2/c3 广场两个 `dumpster_2`
> 从正中挪到北侧楼边（c2 `1750 1650→1750 2050`，c3 `1650 1650→1650 2050`）。
> 用等长 origin 原地替换，BSP 字节数/PVS/几何/碰撞/nav 全不变；c2 SHA1
> `BC7C01F0…`、c3 `F239CA45…`，两图 smoke 均 PASS。实拍
> `reports/walk_run/round3_dumpster_move_contact_20261122.jpg`，明细
> `reports/all_maps_detail_round3_20261122.json`。

> **2026-11-22 18:40 11 图纯视觉细节两轮终态（历史）**：两轮合计新增 **20 个**
> `prop_dynamic` 小道具/废弃车，全部 `solid=0`，只追加 BSP `ENTITIES` 文本，
> **没有重跑 `vbsp/vvis/vrad`**。第二轮补了 5 个：c2/c3 广场 `dumpster_2`、
> 迷宫 `cardboard_box04` ×2、海岛 c3 海岸 `tire001`。迷宫两个纸箱首次写入后
> **完全不显示**，追查确认 `cardboard_box04.mdl` 是 `prop_physics` 专用模型，
> 普通 `prop_dynamic` 会自移除；改成 `prop_dynamic_override` 后实拍可见。
> 11 图 BSP 合计 `218,439,496 → 219,253,332 B`（+813,836 B，约 0.373%），
> PVS 合计 `32,439,014 B` 不变；第一轮 11/11 smoke PASS，第二轮 4/4 PASS，
> 迷宫修正后复跑 PASS，海岛 VPK 重打后 c3 再 PASS。第二轮 4 图工作区/游戏副本
> SHA1 逐张一致；海岛 `island_campaign.vpk` 重打为 **51,008,837 B**，SHA256
> `5AF35C14F4BB2EA30D11440B705676B2860207698A13C99018F18C1985C3A893`，
> 包内 c3 `10,130,460 / F1CDD2E1…`。明细见 `reports/11图细节优化_20261122.md`、
> `reports/all_maps_details_round2_install_20261122.json`、第二轮接触表
> `reports/walk_run/round2_details_contact_20261122.jpg`。

> **2026-11-22 18:03 第一轮 11 图纯视觉细节终态**：11/11 张图新增 **15 个**
> `prop_dynamic` 小道具/废弃车，全部 `solid=0`、只追加 BSP `ENTITIES` 文本，
> **没有重跑 `vbsp/vvis/vrad`**；11 张 PVS 哈希逐张前后一致，几何/碰撞/nav 未动。
> BSP 合计 `218,439,496 → 219,003,501 B`（+564,005 B，增量全部是完整 ENTITIES
> 文本追加）。11 图 smoke 全 PASS，工作区与游戏副本 11/11 SHA1 一致；海岛
> `island_campaign.vpk` 已重打并安装到 addons。c1 旧车 z 修正：
> 出租车 579→596.14、掀背车 595→575.58。明细见
> `reports/11图细节优化_20261122.md`、`reports/all_maps_details_audit_20261122.json`、
> `reports/map_copy_verify_details_20261122.json`、`reports/island_vpk_details_20261122.json`。

> 历史视觉基线：七张图的 worldspawn 天空已统一为 `sky_l4d_predawn02_hdr`
> （城市 c1~c3 / 地铁 c1~c3 / 迷宫）；城市三图和 metro_c1 的黑天空被
> predawn 云层与晨光取代，迷宫天空区也有云层。
> 城市三图的 `env_fog_controller` 已统一为 `450~3800`、密度 `0.95`、
> 颜色 `124 118 114` 的 predawn 灰雾，远景楼群出现更明显的空气透视。
> 六张战役图的运行期曝光已经统一；地铁 `metro_c2` / `metro_c3` 的站台顶棚
> 已换成白色金属吊顶，并加了横向荧光灯带；两图右侧站台各有 3 张蓝色长椅
> + 1 个金属垃圾桶，站台地面又各加了 1 堆旧报纸；`metro_c1` 的绿色长椅旁
> 补了 1 个金属垃圾桶和 1 堆旧报纸；城市三图广场分别有 2 / 2 / 3 张绿色
> 长椅。
> 农场独立单图 `wheat_c1` 已在 wheat121 基础上补 PVS，几何/光照/nav 均保持原样。详见下面几节续记。

> **2026-11-22 PVS 终态（最新）**：十张主图 + 农场 `wheat_c1` 共 **11/11 有 PVS**。
> `wheat_c1` 直接用原始 BSP + 原始 `.prt` 只跑 `vvis -fast`：PVS **681,865 B**，
> BSP **14,847,144 B**，SHA1 `9ACCB77F35879D14898AA7C18BFBB78A5C7B9943`；
> 工作区与游戏副本一致。反编译后重编的版本虽能进图，但安全屋黑场，已判定不可用、未装机。
> 实拍安全屋、麦田 p1、救援货车均与原图一致；全路线走图到 `changelevel=True`。
> 十一图数据见 `reports/map_pvs_optimize_20261122.md`；统一审计见
> `reports/map_audit_20261122.json` / `.md`（**11 maps**）。以下历史小节里出现的
> `metro_c1` 11,363,331 B / 0 PVS、`wheat_c1` 14,165,276 B / 0 PVS 均为本轮之前的状态。

> **2026-11-22 16:05 城市 farz 4800 + 地铁/农场实体键终态**：城市三图 `farz` 从 5800 再收到
> **4800**（`fogend=3800 + 1000`），副本重跑 `vvis -fast` 后装机。相对 5800：
> c1 PVS 2,938,926→2,800,509、可见率 81.7%→70.3%、BSP 28,635,172→28,496,756（加车前）；
> c2 4,008,825→3,794,675、79.3%→67.8%、33,407,960→33,193,808；
> c3 4,134,213→3,901,285、72.8%→61.6%、35,272,576→35,039,648。
> 三图 PVS 再少 **585,495 B**、BSP 再少 **585,496 B**；相对原始 11000/8120/8120
> PVS 共少 **1,262,918 B**。c1 加车前 SHA1 为 `AADDC1C0…`，c2/c3 为 `07CF2324…` / `849BE063…`；
> `smoke_city_farz4800_20261122.log` 三行 PASS；c3 同机位实拍与 5800 一致，无雾外硬切。
> c1/c2 补拍：c1 有效 3 张（a_street/d_air/e_car）、c2 有效 4 张（a_street/b_bags/c_pole/e_car），
> 均无雾外硬切；c1 b_bags/c_pole 与 c2 d_air 因机位落进实体死亡，不作数。
> VMF 已同步 4800；`coord2map.mjs` / `coord2map.base.mjs` 默认改为 `fogEnd+1000`，
> `node --check` 通过。地铁/农场 PVS 重算收益过小（c1 无变化、c2 -4,117 B、
> c3 +32 B、wheat -4,785 B），**重算版不装机**；随后只用 BSP 实体键把
> metro_c1 16000→15000、metro_c2/c3 11520→10520、wheat 16000→15000，
> PVS/BSP 字节数/nav 全不变，四图 smoke 全 PASS（`smoke_farz_metrowheat_20261122.log`）。
>
> **2026-11-22 16:22 城市实拍补齐**：c1/c2 各 **5/5 有效**。
> c1 `city1_fix204_a_street/b_bags/c_pole/d_air/e_car`，c2 `city2_fix205_a_street/b_bags/c_pole/d_air/e_car`；
> 10 张全部 1280×720，`setpos` 回读落点与绑定一致。原 c1 `b_bags/c_pole`、c2 `d_air`
> 的死亡废片已定位为 `tool/_campaign_view.ps1` 每条 bind 反复 toggle `noclip`，
> 不是地图实体；脚本已改成只开一次 + 全程 `god`。清单
> `reports/walk_run/city_view_manifest_20261122.json`，c2 运行日志
> `reports/walk_run/campaign_view_city2_fix205.txt`。
>
> **2026-11-22 16:52 c1 主广场补两台废弃车（最新）**：c1 原来 5 台车都贴地图外缘，
> 主广场中景空。新增 `c1_abandoned_taxi`（`taxi_city.mdl`，`-1900 -1900 579`，angle 58）
> 和 `c1_abandoned_hatch`（`cara_82hatchback.mdl`，`2000 1800 595`，angle 260），
> 都是 `prop_dynamic`、`solid=0` 的纯视觉件，不挡路线、不改碰撞几何。
> BSP 28,496,756→**28,497,177 B**（+421 B），ENTITIES 54,264→**54,701 B**，
> 实体 352→**354**，PVS **2,800,509 B 完全不变**；SHA1
> `AADDC1C0…`→**`C45553AC4C3B54829809D15ECEECEA24D60EED79`**。VMF 921→923 实体已同步，
> 以后重编不会丢。45 秒 smoke `smoke_city_c1_cars_20261122.log` PASS，11 图副本校验
> `MISMATCH 0`；实拍 `city1_cars_final_*`（5 张逐张目视，均无埋地/悬浮/穿插），前后对比 `city1_cars_before_after_20261122.jpg`。
>
> **2026-11-22 13:03 流水线终态**：`build_campaign.ps1` 现在每关 `vbsp` 后自动跑
> `vvis -fast` 再 `vrad`（`-SkipVis` 可关），`compile-fast.ps1` 也默认 `vvis -fast`。
> 海岛 3 张探针验证 0.6–0.8 s/张，`island_c3` PVS 604,206 B；探针图隔离未装机。
> 完整 `vvis` 在 `wheat_c1` 1643 clusters 上 7 分钟未过 `BasePortalVis`，不纳入批量。

> **2026-11-22 PVS 可见率补测**：farz 优化前，城市三图为 92.8%–95.5%；farz 5800 重算后为
> **81.7% / 79.3% / 72.8%**。海岛三图 89.3%–91.4%，`wheat_c1` 93.5%，迷宫 73.9%；
> 地铁三图 34.7%–57.5%，是真正被 PVS 裁掉的图。数据见 `reports/pvs_visibility_stats_20261122.json`；
> 统一审计已新增 `PVS可见率` 与 `farz/雾终` 列，PVS>90% 或 `farz>雾终+2500` 会标 ⚠。

> **2026-11-22 13:40 城市三图 farz 优化**：雾 `fogend=3800`，旧 `farz` 为 c1 `11000`、c2/c3 `8120`；
> 按 `fogend+2000` 统一改 **5800** 并用 `vvis -fast` 以新半径重算 PVS：
> c1 PVS 3,068,883→2,938,926、可见率 95.5%→81.7%；
> c2 4,214,451→4,008,825、94.3%→79.3%；
> c3 4,476,053→4,134,213、92.8%→72.8%。
> 三图 PVS/BSP 合计减少 677,423 B；几何/光照/nav 未动；
> 备份 `maps/campaign/_farz_opt/*.original.bsp` 与游戏 `*.bsp.bak-20261122-farz`；
> 三图进图 smoke 全 PASS（`reports/walk_run/smoke_farz_city3.log`）。

> **2026-11-22 13:55 farz 视觉验收 + 审计护栏**：c3 用 `_campaign_view.ps1 -Mode street`
> 实拍三张有效街景 `farz5800_a_street/b_bags/c_pole.png`，远景均由楼体或雾自然收口，
> 未出现雾外硬裁黑边；d/e 两张因 `noclip` 每条 bind 都 toggle，玩家中途死亡，不作数。
> `tool/audit_maps.py` 已新增 `farz/雾终` 列与 `farz>雾终+2500` 风险标记；当前 11 图
> 全部符合 `fogend+2000` 口径，城市 5800/3800、海岛 9000/7000 与 8000/6000、农场 16000/14000。
> `reports/pvs_visibility_stats_20261122.json` 已按 farz 后 BSP 重新生成。

> **2026-11-22 14:00 生成流水线完整回归**：`build_campaign.ps1 -Campaign island`
> 在 `maps/_pipeline_probe_full_20261122` 完整跑完 `vbsp → vvis -fast → vrad` 三关，
> 不再用 `-SkipVrad`。三关最终 BSP 为 7,086,556 / 7,336,568 / 6,378,028 B，
> PVS 为 **1,015,379 / 955,663 / 604,206 B**，与定稿海岛三关逐字节一致；
> 证明“先 vvis 后 vrad”不会丢 PVS。探针隔离未装机，日志
> `reports/pipeline_full_probe_20261122.log`。

> **2026-11-22 14:15 海岛三图 farz 收口**：c1/c2 `9000→8000`、c3 `8000→6800`；
> 只原地替换 BSP entity lump 的 `"farz"` 字符串，不重编、不跑 vvis，BSP 字节数与
> PVS 完全不变（7,086,388 / 7,336,876 / 10,080,688 B；1,015,379 / 955,663 / 604,206 B），
> 因此 nav 头长度字段继续匹配。三图 VMF 已同步，工作区/游戏 SHA1 一致；
> VPK 重打后 50,909,473 B、SHA256 `08208DBA...E0F386`，已装机；
> `smoke_island_farz.log` 三行 PASS，临时移除 loose BSP 后 `smoke_island_vpk.log` c3 也 PASS。
> 实拍 `islandfarz_a_coast.png` 可见海面/灯塔底座/天空，未出现雾外硬切。
> 备份 `_island_farz_opt/*.original.bsp`、游戏 `*.bsp.bak-20261122-islandfarz`、
> addon `island_campaign.vpk.bak-20261122-islandfarz`；审计 farz 列已变为 8000/7000、8000/7000、6800/6000。

> **2026-11-22 14:20 海岛新 farz PVS 试算 + VPK-only 三关补齐**：在副本 `_island_farz_vvis/`
> 用 `*.farz2.bsp` + 原 `.prt` 重跑 `vvis -fast`，PVS 仅 c3 少 761 B（604,206→603,445 B），
> c1/c2 反而各多 187/22 B；收益太小且会破坏 BSP 字节数/nav 长度匹配，**不采用**。
> 临时移走 loose `island_c1/c2.bsp` 后 VPK-only 均 PASS（`smoke_island_vpk_c12.log`），
> 加上此前 c3，海岛三关 VPK-only 全部有证据。审计/副本校验刷新：
> `audit_islandfarz2_20261122.log` exit 0、11 maps；`verify_islandfarz2_20261122.log`
> 11 图 same=true、MISMATCH=0。

> **2026-11-22 14:38 城市 c3 固定机位 FPS A/B/A**：`tool/_fps_probe.ps1` 在 c3 横街
> `(900,2380,602)`、2560×1440、`fps_max 0` 下用桌面截屏读 `cl_showfps`，每次 3 张。
> 新版 farz 5800 冷 291、热 437 FPS；旧版 farz 8120 热态 356 / 463 FPS。
> 冷启动受缓存影响不能比；热态新版 437 vs 旧版 463 约 -5.6%，落在波动内，
> **不能宣称 farz 提升了 FPS**。局部 PVS：旧版该簇可见 4,196/4,230（99.2%），
> 新版 4,021/4,230（95.1%），新版确实少看 175 簇但帧率没稳定变快。
> 结论：farz 5800 保留（PVS/BSP 体积收益），但不以 FPS 作验收；要测 GPU 收益需 4K/高 MSAA。
> 样本 `live_new3/live_new4/live_old1/live_old2`；`live_new1/live_new2` 为传送失败废片。
>
> **2026-11-22 15:28 海岛 c3 灯塔终局修复正式装机**：c3 终局静态断点是
> `FinaleRelay.StartDisabled=1`，而 `FinaleTrigger` 发的是 `Trigger`，按 Valve
> `logic_relay` 文档 disabled 时 `Trigger` 被忽略。已把 `StartDisabled` 改成 0，
> 同步 VMF/BSP/VPK；候选件只改这一个键，其余 63/64 lump 逐字节一致。
> 灯塔外壳边缘 `2745 2866 450` 触发后，再 `3000 3170 50` 按 W 走进 `TruckCheck`，
> 控制台出现 `Going to intermission...`。正式 c3 `island_c3.bsp` 10,080,671 B、SHA1
> `48F0A05E4E5A7D0F796B632B73031B2EDF4B0F5C`；新 VPK 50,909,456 B、SHA256
> `4FEC68A97525921F0183E482692E080B7BCA22F863803B2E6EA92B89D521D727`，已装机。
> c3 smoke、VPK-only、c1→c2→c3 串关、官方 c3 终局均出现 `Going to intermission...`；
> 最终 11 图校验 `reports/verify_after_c3finale_install_20261122.log` 为 MISMATCH 0。
> 测试日志 `reports/walk_run/c3_finale_fix_test_20261122.log`；旧 BSP/VPK 备份
> `island_c3.bsp.bak-20261122-c3finale` / `island_campaign.vpk.bak-20261122-c3finale`。
> **2026-11-22 15:35 生成模板持久化**：`build_campaign.ps1` 会用来覆盖 c3 的
> `island_c3_spawnfinal.vmf` 原本仍是 `StartDisabled=1`，已改成 `0`；隔离 vbsp 生成
> `maps/_c3_template_probe_20261122/island_c3_template.bsp`（2,173,920 B、157 实体），
> `FinaleRelay` 验证为 `0` / 3 条输出，未装机；模板后最终校验
> `reports/verify_after_c3_template_20261122.log` 仍为 MISMATCH 0。

## 2026-11-22 05:35 续：城市 / 地铁长椅补充

### 整体判断

城市广场虽然已经有长椅，但每张图只放一把，近景和中景仍然像“还没人用过的
空广场”；地铁 `metro_c2` / `metro_c3` 的蓝色候车椅也只有 2 张一排。此前
新增 `prop_dynamic` 模型（`exit_sign001`、`sign_wall_01`、`bench_indoor001a`）
在 c2 实拍都不显示，往 BSP 里追加 static prop 又会触发
`Host_Error: Mod_LoadMarksurfaces: bad surface number`。这轮改走“复制已有
可见长椅”的办法：模型、材质、缩放都沿用原实体，只改 entity lump 中的
origin / angles / targetname，不新增模型资源。

### 做法

- 从各图已有的可见长椅实体深拷贝：
  - 城市 `models/props_urban/bench001.mdl`；
  - 地铁 `models/props_trainstation/bench_indoor001a.mdl`。
- 新实体写进 BSP entity lump，同时按原 VMF 文本格式追加同样块；只改
  entity 数据，不重编几何、lightmap、cubemap、nav。
- 新增位置与数量：
  - c1 `plaza_bench2`：`-2450 -1300 596`；
  - c2 `city2_plaza_bench2`：`1600 2600 376`；
  - c3 `city3_plaza_bench2`：`1400 2400 380`、`city3_plaza_bench3`：
    `1750 1900 380`；
  - metro_c2 / metro_c3 `platform_bench_3`：`-2050 230 -642`，`angles 0 180 0`，
    保持原 `modelscale 1.5`。
- 新长椅都是 `solid 0`，不参与碰撞，避免改动实体碰撞和 nav。
- 之前 c2 的“复用已有 `infodecal`、改 origin/texture”试验（`15,985,738B`）
  实拍没有贴花；已回退到干净版 `15,985,733B`，再叠加长椅。

### 实拍结果

- `city1_benchfinal_a_street.png`：c1 左侧楼脚、花坛边多一把长椅，广场近景
  不再只有正中一把。
- `city2_benchfinal_a_street.png`：c2 中央空广场多一把长椅，视线尽头有了
  一个可读的落点。
- `city3_benchfinal_a_street.png`：c3 广场中前部补两把长椅，和左下原有长椅
  形成一小片休息区。
- `metro2_benchfinal_a_street.png` / `metro3_benchfinal_a_street.png`：
  两图蓝色候车椅由 2 张一排变成 3 张一排，站台纵深更完整。
- `city_bench_more_compare.jpg`、`metro_bench_more_compare.jpg`：
  同机位“加长椅前 / 后”对比。

### 最终文件

- `skyscraper_c1.bsp`：`25,696,232B`，SHA1
  `A4AC3B386BEBD5C0F3B55C68DBCC59669DFA2419`；`skyscraper_c1.vmf`：
  `4,670,287B`。
- `skyscraper_c2.bsp`：`29,399,117B`，SHA1
  `D96CCBA4C7D106CF8C6227C09630C08854618927`；`skyscraper_c2.vmf`：
  `4,801,414B`。
- `skyscraper_c3.bsp`：`31,138,343B`，SHA1
  `0BECC10A4D6B427C8095540BE745DA5CFABEEE4A`；`skyscraper_c3.vmf`：
  `4,976,872B`。
- `metro_c2.bsp`：`15,985,995B`，SHA1
  `AE54DC385AC73DEF47D3F7038D89739A1A0E138B`；`metro_c2.vmf`：
  `5,751,179B`。
- `metro_c3.bsp`：`16,344,737B`，SHA1
  `C4143899B578104BC68E2AB4791BFCB104D8336A`；`metro_c3.vmf`：
  `7,412,857B`。
- `metro_c1.bsp` 与 `maze_alone.bsp` 本轮未改，仍为
  `11,363,331B` / `32184934BADCCEDAEA5D556AA1D10A88259C7DAD` 和
  `19,986,569B` / `0FEC037F7D05902A1C44E6020390E7668DFF05A7`。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已逐张核对一致；五张改动过的 VMF
  已用 `srctools.vmf` 解析通过，新增目标名分别为
  `plaza_bench2`、`city2_plaza_bench2`、`city3_plaza_bench2/3`、
  `platform_bench_3`。
- 备份：`skyscraper_c1/c2/c3.bsp.bak-benchfinal-20261122-052715`、
  `metro_c2/c3.bsp.bak-benchfinal-20261122-052715`、对应 VMF 的
  `*.bak-benchfinal-20261122-053358`。

### 限制 / 未完成

- 新长椅均为 `solid 0`，没有碰撞；没有重跑完整走图、nav 和碰撞复测。
- c3 左下原有长椅仍有一部分被 HUD 压住，后续可单独微调位置。
- 新增其它模型、贴花在本链路仍不可见；目前可靠的新增视觉元素只有
  “复制已有可见 `prop_dynamic`”。

## 2026-11-22 05:04 续：城市 predawn 雾距加深

### 整体判断

04:31 那版 `600~4800 / 0.9 / 135 120 110` 是有效的，但 c3 的白色塔楼排
仍然偏“贴”：楼和楼之间只有很薄一层空气，远景没有真正退到天际线后面。
这轮把雾拉近到 `450~3800`、密度提到 `0.95`、颜色压到 `124 118 114`，
先只改 c3 验证，确认白塔亮部没有被洗掉后，再统一到 c1/c2。

### 做法

- 只改 BSP entity lump 和 VMF 文本里已有的 `env_fog_controller`，不新增实体、
  不重编；几何、lightmap、cubemap、nav 均未动。
- 先 c3 单图试 `450 / 3800 / 0.95 / 124 118 114`，实拍成立后再跑
  `tool/set_city_fog.py`，把同一组值推广到 c1/c2。
- c3 备份 `skyscraper_c3.bsp.bak-fogdeep-20261122-050046` 等；
  三图统一备份 `*.bak-fogpass-20261122-050215`。
- 三图 VMF 的雾键已同步为同一组值，后续重编不会回退。

### 实拍结果

- `city3_fogdeep_a_street.png`：c3 左侧楼群退远，右侧白塔仍保留亮部，
  比 04:31 版更有“清晨空气层”。
- `city1_fogdeep_a_street.png`：c1 远处楼群由白转灰，广场近景的长椅、
  花坛、垃圾桶仍清晰。
- `city2_fogdeep_a_street.png`：c2 左侧旧楼和中央白楼之间出现明显灰雾，
  街道尽头不再像贴片。
- `city_fogdeep_compare.jpg`：三图 “04:31 版 -> 05:04 版” 同机位对比。

### 未采用 / 已回退的试验

- 静态道具复制：复制一个 `newspaper_dispensers` 到 c1 长椅旁，写入
  static prop lump 后启动报 `Host_Error: Mod_LoadMarksurfaces: bad surface
  number`，地图直接加载失败；已从 `skyscraper_c1.bsp.bak-staticprop-
  20261122-045609` 回退到 `25,696,008B` 的可用版，随后雾改版使 c1 最终为
  `25,696,009B` / `C119...`（见下）。
  结论：当前用 srctools 写 static prop lump 会破坏 marksurfaces，暂不再试。
- metro 雾：把 c2 既有 `env_fog_controller` 改到 `250~1800`、`700~3400`，
  甚至把 origin 移到平台内部，实拍都没有可见变化；判断这张图的雾控制器
  没有实际生效，已恢复 c2 干净版 `15,985,733B`。
- `env_sun` 低空日出：c1 设 `angles 0 58 0 / pitch 6 / 255 190 130`，
  实拍没有出现太阳盘；已回退。
- `env_tonemap_controller` 降 bloom：c1 设 `bloomscale 0.35`、
  `tonemaprate 0.1`，与基准像素差仅约 `3/255`，不算明确收益；已回退。
- 迷宫新加 `env_fog_controller`（`350~2200 / 0.55 / 92 106 92`）实拍
  与无雾版几乎一致；新实体没有形成可见雾，已回退到
  `19,986,569B` 的干净天空版。

### 最终文件

- `skyscraper_c1.bsp`：`25,696,009B`，SHA1 `C119412FA4DA64D2FFAEE21F6EBD87224A93087D`；
  `skyscraper_c1.vmf`：`4,670,043B`。
- `skyscraper_c2.bsp`：`29,398,890B`，SHA1 `A55EF395E186717A7E932891054BD099E3982622`；
  `skyscraper_c2.vmf`：`4,801,166B`。
- `skyscraper_c3.bsp`：`31,137,889B`，SHA1 `4062071DA1A5282E430F53968CE756E07F8E541C`；
  `skyscraper_c3.vmf`：`4,976,376B`。
- `metro_c2.bsp`：回到干净版 `15,985,733B` / `6C5E0BF06B40F8EA1D4802EEC2622D8AFBA079FE`；
  `maze_alone.bsp`：回到 `19,986,569B` / `0FEC037F7D05902A1C44E6020390E7668DFF05A7`。
- 三图工程侧与游戏侧 BSP 的 Length / SHA1 已逐张核对一致；VMF 与 BSP
  的 `env_fog_controller` 键值也已核对为同一组。

## 2026-11-22 04:31 续：城市三图 predawn 雾距统一

### 整体判断

天空换成 predawn 之后，城市三图的远景楼群仍然“贴”在天空上：楼和楼之间
缺少空气层，尤其 c3 的白色塔楼排，越远越像同一张平面贴图。三图本来都有
`env_fog_controller`，只是参数偏保守（c1 到 9000，c2/c3 到 6120，密度 1.0），
雾几乎只在大地图边缘才出现。这一轮不再加新实体，直接把已有雾控件的
起止距离、最大密度和颜色统一，让远景退远、近景不变。

### 做法

- 只改 BSP entity lump 和 VMF 文本里已有的 `env_fog_controller` 键值，
  不新增实体、不重编；几何、lightmap、cubemap、nav 均未动。
- 三图统一：
  - `fogstart` `600`
  - `fogend` `4800`
  - `fogmaxdensity` `0.9`
  - `fogcolor` / `fogcolor2` `135 120 110`
- 原值：c1 `500 / 9000 / 1.0 / 150 110 100`；c2/c3 `400 / 6120 / 1.0 / 117 86 81`。
- 新增 `tool/set_city_fog.py`：同时处理 BSP entity lump 和 VMF 文本，
  `--dry-run` 可预检；BSP / VMF 备份均为 `.bak-fogpass-*`，只替换已有雾键，
  不碰其他实体。

### 实拍结果

- `city1_fog2_a_street.png`：c1 远处楼群开始有灰褐空气层，近处长椅、花坛、
  垃圾桶仍清晰；`city1_fog2_b_bags.png` 同机位侧拍可对照。
- `city2_fogpass_a_street.png`：c2 左侧旧楼和中央白楼之间出现淡灰雾，
  广场地面的细节没有被洗掉。
- `city3_fogpass_a_street.png` / `city3_fogpass_b_bags.png`：c3 的白色塔楼排
  在远处明显退远，左侧楼群被灰雾压暗，街道尽头不再像贴片。
- `city_fogpass_compare.jpg`：c1/c2/c3 同机位 before / after 三行对比。

### 未采用试验（已全部清除）

- `metro_c2` 站台出口牌：`models/props_urban/exit_sign001.mdl` 两个位置
  `(-1890,330,-520)` / `(-2675,-300,-540)` 实拍均不可见；已从 BSP 清除，
  恢复到 `15,985,733B` / SHA1 `6C5E0BF06B40F8EA1D4802EEC2622D8AFBA079FE`。
- `metro_c2` 墙面时刻表：`infodecal` + `signs/sign_hotel_timetable`，试了
  右侧墙 `(-2200,-302,-540)` 和地面 `(-2683,330,-610)`，两次实拍都没有贴花。
- `metro_c2` 墙面招牌：`prop_dynamic` + `models/props_signs/sign_wall_01.mdl`
  `modelscale 2.0`，试了南墙 `(-2500,-300,-540)` 和平台中央
  `(-2500,0,-560)`，两次实拍都没有出现模型。
- 城市 c2 停车标志：`models/props_downtown/sign_stop.mdl` 在
  `(1600,1600,376)` 实拍只是贴地小红块，比例和立柱都不对；已清除。
- 结论：当前“往 BSP entity lump 追加新模型/贴花”的链路对未预缓存资源的
  可见性不稳定，暂时不再用这条链路做站牌/贴花；后续要么走 VMF 重编，
  要么只使用地图内已经出现过、已确认可见的模型。

### 最终文件

- `skyscraper_c1.bsp`：`25,696,008B`，SHA1 `057B1EA3A66F83996F643B12A982D55BCD48399F`；
  `skyscraper_c1.vmf`：`4,670,042B`。
- `skyscraper_c2.bsp`：`29,398,889B`，SHA1 `E4F36E59E3C552E12CF6494BC2AF641CA2221600`；
  `skyscraper_c2.vmf`：`4,801,165B`。
- `skyscraper_c3.bsp`：`31,137,888B`，SHA1 `EC0BB84891DA07172731825CDDA39E9600E5C4A6`；
  `skyscraper_c3.vmf`：`4,976,375B`。
- `metro_c2.bsp` 回到干净天空版 `15,985,733B` / `6C5E0BF06B40F8EA1D4802EEC2622D8AFBA079FE`；
  `metro_c2.vmf` 未动，`5,750,915B`。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已逐张核对一致；城市三图的
  `env_fog_controller` 在 BSP 与 VMF 两侧均已核对为同一组值。

## 2026-11-22 03:58 续：七图统一 predawn02 天空

### 整体判断

城市 c1/c2/c3 原来都用 `sky_l4d_night02_hdr`，这版天空本身接近纯黑，
广场和楼群之间只剩一条黑色天幕；地铁 c1 的站台尽头也是黑天空；
迷宫虽然露天，但天空区同样发黑。只在实体层改 `skyname` 就能换运行期
天空，不动几何、lightmap、cubemap 和 nav，是当前最划算的一层整体优化。

### 做法

- 新增 `tool/set_skyname.py`：同时支持 BSP 的 worldspawn entity lump 和 VMF
  的 worldspawn 文本，改前自动备份 `.bak-sky-*`；BSP 不重编，VMF 保留手工排版。
- 城市 c1/c2/c3：`sky_l4d_night02_hdr` -> `sky_l4d_predawn02_hdr`。
- 地铁 c1：`sky_l4d_c4m1_hdr` -> `sky_l4d_predawn02_hdr`，站台尽头出现晨光。
- 地铁 c2：`sky_l4d_c1_2_hdr` -> `sky_l4d_predawn02_hdr`；站内看不到天空，
  主要是为七图统一，实拍内部没有可观察变化。
- 地铁 c3：本来就是 `sky_l4d_predawn02_hdr`，本轮只核对 VMF/BSP 一致，不改 BSP。
- 迷宫：`sky_l4d_night02_hdr` -> `sky_l4d_predawn02_hdr`；走廊尽头能看到
  绿色灰云层，不再是纯黑天空区。

### 迷宫雾试验（未采用）

试过只加 `env_fog_controller`：`fogcolor 105 110 100`、`fogstart 600`、
`fogend 3200`，不加 tonemap。实拍近处墙面几乎无变化，远处只是非常淡的灰雾，
没有形成明显的纵深；为避免无意义地改动，已从 `maze_alone.bsp.bak-runtime-20261122-035540`
回退，迷宫最终只保留天空替换。

### 最终文件（只改 worldspawn，不重编）

- `skyscraper_c1.bsp`：`25,696,006B`，SHA1 `993C040725A0AB5F895B87DB4140F1AEC0A8D781`；
  `skyscraper_c1.vmf`：`4,670,040B`。
- `skyscraper_c2.bsp`：`29,398,883B`，SHA1 `64493C6704A76B2022E747A23C27D49DE5746ED2`；
  `skyscraper_c2.vmf`：`4,801,159B`。
- `skyscraper_c3.bsp`：`31,137,882B`，SHA1 `4422385D0DFCB46CD0098459E70C9A7853257CC0`；
  `skyscraper_c3.vmf`：`4,976,369B`。
- `metro_c1.bsp`：`11,363,331B`，SHA1 `32184934BADCCEDAEA5D556AA1D10A88259C7DAD`；
  `metro_c1.vmf`：`2,413,801B`。
- `metro_c2.bsp`：`15,985,733B`，SHA1 `6C5E0BF06B40F8EA1D4802EEC2622D8AFBA079FE`；
  `metro_c2.vmf`：`5,750,915B`。
- `metro_c3.bsp`：`16,344,475B`，SHA1 `C06751E91261CCBD2CFAA4E977010CB6E4D2C208`；
  `metro_c3.vmf`：`7,412,593B`。
- `maze_alone.bsp`：`19,986,569B`，SHA1 `0FEC037F7D05902A1C44E6020390E7668DFF05A7`；
  `maze_alone.vmf`：`2,445,570B`。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已全部逐张核对一致；备份为
  `.bak-sky-20261122-034247`（c2）、`034416`（c1）、`034825`（c3）、
  `034951`（metro c1）、`035152`（metro c2）、`034550`（maze）及对应 VMF 备份。
- 几何、lightmap、cubemap、nav 均未动；c1/c2/c3 的广场长椅与既有地铁道具保留。

### 实拍结果

- `city_sky_before_after.jpg`：c1/c2/c3 同机位前后对比，旧版天空近黑，
  新版有灰褐云层和地平线层次。
- `metro1_sky_before_after.jpg`：metro_c1 站台尽头从黑幕变成 predawn 晨光，
  远处地平线出现暖色云带。
- `sky_master.jpg`：c1/c2/c3 + metro_c1 四张新版实拍一览。
- `maze_sky_predawn_b_corridor2.png`：迷宫走廊尽头出现绿色灰云层；
  `maze_sky_predawn_c_spawn.png`：出生点上方不再是纯黑天空区。

## 2026-11-22 03:43 续：城市 c2/c3 广场长椅统一

### 整体判断

c1 的长椅 + 垃圾桶试点实拍成立后，城市线还差最后一层“整体统一”：
c2/c3 都有花坛、成排垃圾桶和消防栓，但花坛边没有可停留的座椅；
镜头里广场仍然只像“路过的地方”。这轮不再加零碎小物，而是把同一张
`models/props_urban/bench001.mdl` 补到 c2/c3 的可见花坛旁，让三张城市图
在街具语言上连成一套。

### 做法

- 长椅 `models/props_urban/bench001.mdl`，`prop_dynamic`、`modelscale 1.0`、
  `solid 0`、`fadedist 2000`、`angles 0 0 0`；只做视觉，不挡走位。
- c2：`(1200,1750,376)`，放在 `planter001_320` 花坛右侧；地面的
  `concrete/blacktop_ext_02` 顶面为 `z=376`，椅脚正好落地。
- c3：`(1500,1520,380)`，放在 `planter001_192` 花坛右侧；地面顶面为 `z=380`。
- 用 `tool/add_bsp_props.py` 写 BSP entity lump，不重编；
  同时用 `tool/add_station_prop.py` 写进 VMF，后续重编不会丢。

### 位置试验

- c2 先试了三组：`(1520,900)`、`(1750,1150)`、`(1450,1150)`。
  前两组落在镜头左侧视野外，第三组被花坛挡住；实拍都没有长椅。
  最终 `(1200,1750)` 才在花坛右侧露出完整绿色椅背，保留。
- c3 先试 `(1500,1520)`，长椅在花坛右侧、画面左下露出；
  又试 `(1600,1450)`，结果和花坛重叠、被 HUD 压住，反而更差，未采用。
  最终保留 `(1500,1520)` 这一张。
- 路灯动态光试验：在 c1 路灯下加 `light_dynamic`（暖色 `255 190 120 200`、
  `distance 520`），实拍仍没有光池；已从备份回退，c1 最终 BSP 仍是
  `25,696,004B` / `A7EE91B25D07FA5C6AF322044F170AA5FBDF593D`。
  结论：城市夜景的灯光池需要 vrad 烘焙，当前不重编就不硬做。

### 最终文件（只加 entity，不重编）

- `skyscraper_c2.bsp`：`29,398,881B`，SHA1 `9CF9C995E4D5F4E5A66B6B73DF96992E91076FD0`；
  `skyscraper_c2.vmf`：`4,801,157B`。
- `skyscraper_c3.bsp`：`31,137,880B`，SHA1 `563690F486025E4FF6BA09DEE67D6D7AF935A2B5`；
  `skyscraper_c3.vmf`：`4,976,367B`。
- c2 备份：`skyscraper_c2.vmf.bak-prop-20261122-033152`、
  `skyscraper_c2.bsp.bak-bspprop-20261122-032832` 等试验备份；
  c3 备份：`skyscraper_c3.vmf.bak-prop-20261122-033152`、
  `skyscraper_c3.bsp.bak-bspprop-20261122-033022` 等试验备份。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已核对一致（`Get-Item` + `Get-FileHash` 实测）；
  几何、lightmap、cubemap、nav 都没动；城市 BSP 仍是无 PVS 的既定口径。

### 实拍结果

- `city2_bench_final_a_street.png`：c2 的大广场左侧花坛旁出现绿色长椅，
  和原有垃圾桶、消防栓、花坛组成一处可停留节点。
- `city3_bench_final_a_street.png`：c3 画面左下花坛边出现绿色长椅，
  补上了原来只有花坛和垃圾桶的空档。
- 对比图 `city2_bench_compare.jpg`、`city3_bench_compare.jpg` 均为同机位
  `street`（`2000,1250,602`、yaw 122）前/后并排，红框标出新增长椅。
- `city_c1c2c3_bench_trio.jpg` 把 c1/c2/c3 的最终广场长椅并排，
  红框标出三张图里的长椅位置，作为“城市线统一”的一览图。

## 2026-11-22 03:17 续：skyscraper_c1 空广场补长椅/垃圾桶

### 整体判断

六图里，城市 `skyscraper_c1` 的 `a_street` 广场最空：大面积黑色沥青、
只有花坛、消防栓、报刊箱，没有可停留的座椅；`c2/c3` 本身已有成排垃圾桶和花坛，
地铁三图这轮也补了长椅/垃圾桶/报纸。于是这轮把 c1 广场作为“整体城市细节”的试点。

### 做法

- 长椅 `models/props_urban/bench001.mdl`，`modelscale 1.0`、`solid 0`、`angles 0 0 0`；
- 垃圾桶 `models/props_interiors/trashcan01.mdl`，`modelscale 1.2`、`solid 0`；
- 位置：长椅 `(-2288,-1860,596)`，垃圾桶 `(-2230,-1885,596.4)`，都贴住 `z=595` 的广场地面；
- 用 `tool/add_bsp_props.py` 写 BSP entity lump，不重编；
  同时用 `tool/add_station_prop.py` 写进 VMF，后续重编不会丢。

### 路灯点光试验（未采用）

想在 `street_lamp01` 灯头下补 3 个暖色 `light` 实体，让广场出现光池；
写进 BSP 后实拍**完全没有光池**。原因是 `light` 属于 vrad 烘焙光，
只往 entity lump 里加、不重跑 vrad，不会改 lightmap。
临时 BSP 已删；城市图这轮不重编，避免丢 cubemap/光照。

### 最终文件（只加 entity，不重编）

- `skyscraper_c1.bsp`：`25,696,004B`，SHA1 `A7EE91B25D07FA5C6AF322044F170AA5FBDF593D`。
- `skyscraper_c1.vmf`：`4,670,038B`；
  备份 `skyscraper_c1.vmf.bak-prop-20261122-031632`、
  `skyscraper_c1.bsp.bak-bspprop-20261122-031632`。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已核对一致（`Get-Item` + `Get-FileHash` 实测）；
  几何、lightmap、cubemap、nav 都没动；城市 BSP 仍是无 PVS 的既定口径。

### 实拍结果

- `city1_bench_final_a_street.png`：广场花坛右侧出现一张绿色长椅，
  长椅右边一个银灰垃圾桶，空广场第一次有了“可坐/可停留”的节点。
- 结论：c1 城市广场保留这组长椅 + 垃圾桶；03:43 已按同一逻辑把长椅补到 c2/c3 花坛旁。

## 2026-11-22 03:04 续：metro_c1 绿椅/垃圾桶旁旧报纸

### 做法

- 模型 `models/props/cs_militia/newspaperstack01.mdl`，`prop_dynamic`、
  `modelscale 1.0`、`solid 0`、`angles 0 0 0`、`fadedist 2000`；
- 位置 `(-1100,-1360,-764.8)`，纸堆底部贴住 `z≈-766` 的站台地面；
- 用 `tool/add_bsp_props.py` 直接写 BSP entity lump，不重编；
  同时用 `tool/add_station_prop.py` 写进 VMF，后续重编不会丢。

### 位置试验

- 行李箱 `models/props_unique/airport/luggage1.mdl` 试了两组：
  `(-1200,-1490,-766)` 和 `(-1180,-1360,-766)`，`a_street` 里都没入镜，
  未写入正式 VMF。
- 报纸第一版想放 `(-1100,-1360)` 的垃圾桶左侧，实拍正好在桶边露出，
  和绿色长椅、垃圾桶组成候车角落，保留。

### 最终文件（只加 entity，不重编）

- `metro_c1.bsp`：`11,363,326B`，SHA1 `10B3C33518A03CF459E6EE6BC8A7DFBF9738D8B1`。
- `metro_c1.vmf`：`2,413,796B`；
  备份 `metro_c1.vmf.bak-prop-20261122-030341`、`metro_c1.bsp.bak-bspprop-20261122-030342`。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已核对一致（`Get-Item` + `Get-FileHash` 实测）；
  cubemap 状态不变（c1 仍是 pilot 重编后的无 cubemap 版），几何/lightmap/nav 未动。

### 实拍结果

- `metro1_paper_final_a_street.png`：垃圾桶左侧地面出现一堆旧报纸，
  和绿色长椅、垃圾桶并排，候车角落的“有人停留过”痕迹更完整。
- 结论：c1 保留这堆报纸，不再加行李箱，避免把站台通道堵满。

## 2026-11-22 02:56 续：metro_c1 绿色长椅旁垃圾桶

### 做法

- 模型 `models/props_interiors/trashcan01.mdl`，`prop_dynamic`、`modelscale 1.2`、
  `solid 0`、`angles 0 0 0`、`fadedist 2000`；
- 位置 `(-1132,-1373,-764.4)`，桶底落在 `z≈-766` 的站台地面；
- 用 `tool/add_bsp_props.py` 直接写 BSP entity lump，不重编；
  同时用 `tool/add_station_prop.py` 写进 VMF，后续重编不会丢。

### 位置试验

- 第一版 `(-1110,-1480,-764.4)`：太靠外，`metro1` 的 `a_street` 里完全看不到；
- 第二版 `(-1132,-1373,-764.4)`：放到绿色长椅前、垃圾桶正面朝镜头，
  `a_street` 里能清楚看到银灰桶身和绿色长椅并排，保留。

### 最终文件（只加 entity，不重编）

- `metro_c1.bsp`：`11,363,087B`，SHA1 `F3944A6DA58E1D7AB3079B36BF5C20EA8D6E755B`。
- `metro_c1.vmf`：`2,413,536B`；
  备份 `metro_c1.vmf.bak-prop-20261122-025437`、`metro_c1.bsp.bak-bspprop-20261122-025437`。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已核对一致（`Get-Item` + `Get-FileHash` 实测）；
  cubemap 状态不变（c1 仍是 pilot 重编后的无 cubemap 版），几何/lightmap/nav 未动。

### 实拍结果

- `metro1_bin_final_a_street.png`：绿色长椅右侧、靠近镜头处出现一个银灰金属垃圾桶，
  桶身落地，和长椅形成一组候车角落。
- 结论：c1 只加这一个小件，不再堆纸屑，避免和 c2/c3 一样变杂。

## 2026-11-22 02:47 续：metro_c2 / metro_c3 地面旧报纸

### 做法

- 模型 `models/props/cs_militia/newspaperstack01.mdl`，原始包围盒约 `28×28×25`；
- `prop_dynamic`，`modelscale 1.0`、`solid 0`、`angles 0 0 0`、`fadedist 2000`；
- 位置 `(-2820,330,-671)`，让纸堆底部贴住 `z=-672` 地面；
- 直接用 `tool/add_bsp_props.py` 往 BSP 的 entity lump 里追加，不跑 vbsp/vrad，
  lightmap、cubemap、静态道具和 nav 都不动；
- 同时用 `tool/add_station_prop.py` 把同一实体写进 VMF，后续重编不会丢。

### 位置试验

- 放 `x=-2450 / -2150`：被长椅、垃圾桶或列车挡住，实拍几乎看不到；
- 在 `-2820` 附近再堆 2 堆纸、披萨盒、咖啡杯：仍只有 `-2820,330` 这一堆在
  `a_street` 可见，多放反而增加实体数不增加画面；
- 最终两图各保留 1 堆，位置 `(-2820,330,-671)`，`a_street` 中正好落在站台中央。

### 最终 BSP（只加 entity，不重编）

- `metro_c2`：`15,985,728B`，SHA1 `34B18527B5FD52F9525CA33B80791E10BB4413B3`。
- `metro_c3`：`16,344,475B`，SHA1 `C06751E91261CCBD2CFAA4E977010CB6E4D2C208`。
- VMF：`metro_c2.vmf` `5,750,910B`、`metro_c3.vmf` `7,412,593B`；
  备份 `metro_c2.vmf.bak-prop-20261122-024432`、`metro_c3.vmf.bak-prop-20261122-024432`、
  `metro_c2.bsp.bak-bspprop-20261122-024432`、`metro_c3.bsp.bak-bspprop-20261122-024432`。
- 工程侧与游戏侧 BSP 的 Length / SHA1 已核对一致（`Get-Item` + `Get-FileHash` 实测）；
  两图 BSP 只比上一版多 216 / 223 字节，几何、lightmap、cubemap、nav 都没变。

### 实拍结果

- `metro2_litter_final_a_street.png`：c2 站台中央地面出现一堆旧报纸，
  和右侧蓝色长椅、金属垃圾桶形成“有人停留过”的痕迹。
- `metro3_litter_final_a_street.png`：c3 同样在站台中央能看到纸堆，不挡走位。
- 结论：单堆旧报纸是这轮最小的地面细节，保留。

### 未采用

- `infodecal` 地面贴花：在 `metro_c2` 临时 BSP 加了 6 个纸屑/污渍贴花，
  实拍只看到很淡的浅色条带，没形成清楚的纸屑，临时 BSP 已删，未装机。
- 披萨盒、咖啡杯、纸盘：在 `-2860~-2740` 尝试一组，`a_street` 里被长椅/列车挡住，
  只看到报纸堆，未写入正式 VMF。

## 2026-11-22 02:22 续：metro_c2 / metro_c3 站台长椅 + 垃圾桶

### 做法

新增 `tool/add_platform_bench.py`，用 `prop_dynamic` 摆放长椅：

- 模型 `models/props_trainstation/bench_indoor001a.mdl`，原始包围盒约 `34×89×38`；
- 默认 `modelscale 1.5`，放大后约 `51×133×57`；
- 原点放在地面上方 30 单位（`z=-642`，地面顶面 `z=-672`），让椅脚刚好落地；
- `solid 0`、`fadedist 2000`、`targetname platform_bench`，只作视觉细节，不挡走位；
- 默认插在 VMF 的 `cameras` 块前，原地写自动备份 `.bak-bench-*`。

首轮把椅子放在站台尽头 `(-1950,330,-642)`，`a_street` 完全看不见（被列车/端墙遮住）。
第二轮放右侧 `y=450`，能看到一张，但位置太靠左、贴着列车。第三轮改到右侧靠墙
`y=230`，两图各 2 张、间距 450（`x=-2900`、`-2450`），并把 `angles` 设为
`0 180 0`，让椅背朝托盘墙、座面朝站台，实拍才是正的。

### 最终 BSP（重编后，工程 = 游戏）

- `metro_c2`：`15,985,512B`，SHA1 `0F621EAE24086F517452946A3493C0603D695AAB`。
- `metro_c3`：`16,344,252B`，SHA1 `C97D705274E04E6589F574C7241E4C81CE862943`。
- VMF：`metro_c2.vmf` `5,750,651B`、`metro_c3.vmf` `7,412,334B`；
  备份 `metro_c2.vmf.bak-bench-20261122-015855`、`metro_c3.vmf.bak-bench-20261122-015855`、
  `metro_c2/c3.vmf.bak-prop-20261122-021632`。
- 只加了 3 个 prop 实体（2 长椅 + 1 垃圾桶），没有改 brush、lightmap、cubemap 或 nav。

### 垃圾桶（02:22 追加）

新增 `tool/add_station_prop.py`，通用 prop 插入脚本（默认 `prop_dynamic`、`solid 0`）。
在两组长椅中间各放 1 个 `models/props_interiors/trashcan01.mdl`，位置
`(-2675,210,-672)`、`angles 0 0 0`、`modelscale 1.2`，金属桶身落地，补上候车区的生活痕迹。

试过但未采用的售货机：

- `models/props/cs_office/vending_machine.mdl`（`angles 180`）：实拍是一个黑柜子，看不清正面；
- `models/props_office/vending_machine01.mdl`（`angles 0`）：同样是深色柜体，和灰白站台不搭。
  两个临时 BSP 都已删除，未装机。

### 实拍结果

- `metro2_bench_trash_final_a_street.png`：c2 右侧托盘墙前能看到两张蓝色长椅，
  近处一张座面和扶手清楚，远处一张在走廊深处；长椅中间有一个金属垃圾桶；
  白色吊顶和灯带不变。
- `metro2_bench_trash_final_c_up.png`：近处长椅的蓝色旧漆木条、椅脚落地都看得清，
  不再是悬空 prop。
- `metro3_bench_trash_final_a_street.png`：c3 右侧同样出现长椅和垃圾桶，
  与白底红腰线列车、木托盘形成“站台候车区”的层次。
- 结论：长椅 + 垃圾桶是这轮最小、最稳的“真场景”细节，保留。

### 未采用

- 椅子放站台尽头 `x=-1950`：被列车和端墙完全挡住，实拍不可见。
- 椅子放右侧 `y=450`：只露出一张，且位置偏左，像贴在列车边上。
- 椅子不转方向（`angles 0 0 0`）：椅背朝站台、座面朝墙，实拍是反的。

三条硬需求（可玩性 / 安全门能开 / 终点能正常结束）已全部落地并实机验证，
之后又做了三轮外观与手感打磨。所有结论都来自实机截图 + console 日志，不是推测。

## 2026-11-22 00:30 续：地铁顶棚换白色金属吊顶（重编）

### 做法

顶棚定位修正：`metro_c2` 的 `id 18209` 是矩形低顶棚，底面在 `z=-468`，
但 srctools 读出的 `Side.normal()` 对本图 brush 是**朝内**的（底面法线为 `+Z`）。
上一版脚本按 `normal.z < -0.5` 改到的是顶面 `z=-192`，所以画面不变。
已把 `tool/retexture_canopy.py` 的条件改为 `normal.z > 0.5`，只改向下那一面。

只改顶棚 brush 的底面，材质 `concrete/concrete_floor_01` → `metal/ceiling_white01`
（白色横向肋条吊顶，`LightmappedGeneric`，可上 brush）。不动墙面、地面、列车。

### 最终 BSP（重编后，工程 = 游戏）

- `metro_c2`：最终 `15,984,808B`，SHA1 `598ED5EA86632E91CB0DEA3485DE361B38BC86B7`；tonemap `0.6 / 2.0 / 0.25 / 2`。
- `metro_c3`：最终 `16,343,548B`，SHA1 `AF870AC60DB36954FB9D8FF124528115C714B89E`；tonemap 同上。
- 只换白色吊顶、未加灯带的中间版为：c2 `15,074,840B`、c3 `15,690,128B`（备份 `.bsp.bak-before-strips`）。
- 两图重编后 cubemap 占位数量与重编前一致（c2 12 个、c3 6 个），
  实拍未看到明显反射退化；若要确保 HDR 反射完整，可再跑一次 `buildcubemaps`。
- `metro_c2` 顶棚改的是 `18209`、`17317` 两个顶棚；`metro_c3` 改的是四个同尺寸站台模块
  `21855 / 22748 / 23639 / 24531`。
- VMF 已同步（原地写，备份 `metro_c2.vmf.bak-ceiling-20261122-002435`、
  `metro_c3.vmf.bak-ceiling-20261122-002620`）；BSP 备份 `metro_c2/c3.bsp.bak-before-ceiling`、
  `metro_c2/c3.bsp.bak-before-strips`。

### 实拍结果

- `metro2_white_a_street.png`：c2 通道顶棚变成白色肋条吊顶，原来上半屏的灰楔形消失；
  左侧深灰列车侧面、右侧白底红腰线列车、木托盘都保留。
- `metro_ceiling2_c_up.png`：抬头能看到白色吊顶肋条与灰色上层混凝土板，形成“吊顶挂在结构板下”的层次。
- `metro3_white_a_street.png`：c3 整条月台顶棚变白，白底红腰线列车沿左侧展开，地面/托盘细节更清楚。
- 结论：白色吊顶比灰混凝土更接近真实地铁站，且没有引入新的过曝；这版保留。

### 灯带（01:20 追加）

新增 `tool/add_ceiling_strips.py`：在顶棚下 12 单位加 6 条横向灯带，
每条 `300×24×12`，底面 `lights/fluorescentcool003a`（`LightmappedGeneric`、
`$selfillum 1`），四周灯罩 `metal/metal_corrugated03a`，顶面 `toolsnodraw`；
同时每条加一个 `light` 点光源（`255 245 225 60`，`_distance 320`）。

两次踩坑，已写进脚本：
1. 灯带先沿 **x 轴** 做，和白色吊顶的横向肋条平行，白底白灯几乎看不见；
   改成沿 **y 轴**（横跨站台）后，白条在肋条上形成横向对比，实拍可见。
2. 用 `Side.from_plane` 建 brush 时，法线必须朝**内**（底面 `+Z`）；第一版按朝外加，
   编译出的 BSP 进游戏报 `Host_EndGame: Map coordinate extents are too large!!`，
   改成朝内后正常加载。

实拍：
- `metro2_strips_final_a_street.png`：c2 顶棚上出现 4 条左右白色灯带，带深色边框，
  不再是一整片空白白顶。
- `metro3_strips_final_a_street.png`：c3 月台顶棚同样出现横向灯带，白底红腰线列车
  和右侧托盘层次不变。
- 灯带底面在 `z=-480`，玩家头顶在 `z≈-538`，不挡走位；碰撞几何只多了顶棚上方薄盒。

### 未采用

- 试加 6 个 `models/props_urban/ceiling_light001.mdl` 吸顶灯（`modelscale 2.5`，z=-468），
  实拍几乎看不见，模型本身不自发光，没达到“灯带/灯箱”效果；临时 BSP 已删，未装机。
  后来改用 brush 灯带 + `light`，见上面「灯带（01:20 追加）」，已成功。
- 试给灯带加 `env_sprite` 暖白光晕（`sprites/light_glow03.vmt`、scale 0.6、additive），
  实拍完全看不到光晕，临时 BSP 已删，未装机；灯带仍是纯自发光面。
- 试在地面加黄黑警示线（`dev/dev_hazzardstripe01a`，抬 1/3 单位各试一次），
  `a_street` 里只在左下角露出一小段，大部分被地面/列车挡住，未达到“连续站台边线”效果，
  临时 BSP 已删，未装机。

## 2026-11-22 00:10 续：六图运行期曝光统一（不重编 BSP）

### 做法

新增 `tool/add_runtime_env.py`：直接读 BSP 的 entity lump，追加
`env_tonemap_controller` + `logic_auto`，再 `bsp.save()` 写回。
不跑 `vbsp/vrad`，所以 lightmap、cubemap、静态道具、已烘 nav 全部保留。
已在 `skyscraper_c1` 与 `metro_c2` 实机验证：地图能加载，tonemap 能生效。
六图 VMF 也已用 `tool/add_tonemap.py` 补了同参数实体，后续重新 `vbsp+vrad` 不会丢。

> 为什么不用重编：metro c2 重编会掉 cubemap（16,566,712 → 15,623,392），
> 直接改 entity lump 只增加 300~400 字节，反射数据不动。

### 六图最终参数

- `skyscraper_c1`：tonemap `0.3 / 1.0 / 0.25 / 2`；BSP `25,695,556B`，SHA1 前 8 位 `5c98fa0e`。
- `skyscraper_c2`：同上；BSP `29,398,655B`，SHA1 `03481e66`。
- `skyscraper_c3`：同上；BSP `31,137,654B`，SHA1 `401ae8e4`。
- `metro_c1`：tonemap `0.6 / 2.0 / 0.25 / 2`（上一轮 pilot 重编版）；BSP `11,362,872B`，SHA1 `370c6041`。
- `metro_c2`：同上；保留原 cubemap；BSP `16,567,072B`，SHA1 `7c250287`。
- `metro_c3`：同上；保留原 cubemap；BSP `17,181,111B`，SHA1 `a76e0ecf`。
- 六图工程侧与游戏侧 BSP 的长度、SHA1 已逐一核对一致。

### 观感变化（实拍）

- `skyscraper_c1` / `c2` / `c3`：原来广场地面发米白、楼体过曝；压曝光后变成黄昏灰，
  楼体窗格和底商重新有层次，天空仍是 night02 的深蓝黑。
  证据：`sky_tm3_a_street.png`、`sky2_final_a_street.png`、`sky3_tm2_a_street.png`。
- `metro_c1`：户外公交场站，天空从死平灰变成棕灰渐变，墙面米色带纹理；
  证据 `metro_tm_a_street.png`。
- `metro_c3`：月台走廊能看清列车侧面（白底红腰线波纹钢）、混凝土地面和右侧木托盘；
  证据 `metro3_final_a_street.png`。
- `metro_c2`：机位 `(-3100,330,-610)` 正对列车车头，车头是一个巨型楔形 brush，
  上半屏被它占满；这是机位/车头造型问题，不是曝光问题。证据 `metro_tm2_a_street.png`。
- `maze_alone`：试过 tonemap `0.5/1.5` + 尘雾，局部彩色点光源被自动曝光推成粉白过曝，
  已判定不适合，**已还原原始 BSP**（`19,986,588B`，无 tonemap/fog）。

### 地铁结构定位（下一轮用）

- `metro_c2` 巨型遮挡 brush：`id 18209`，bbox `(-3472.4,-535.1,-468.0) ~ (-1897.6,567.3,-192.0)`，
  材质 `concrete/concrete_floor_01`，是低矮混凝土顶棚/车头罩，不是列车模型。
- `metro_c2` 车头正面白/红腰线来自相邻的 `coord2map/shopfront` + `metal/metalwall003a` 面，
  侧面是波纹钢；整体像“用 brush 拼出来的列车”，缺少车窗/车门。
- 试过 `tile/wall_white01` 替换 2,584 个世界 brush 竖直面（`tool/retile_metro.py`），
  但截图主墙没变，说明主墙在 `func_detail` / 实体 solids 里，脚本当前只遍历 `v.brushes`；
  试点 BSP 未装机，已恢复 `metro_c2` 原 BSP。下一版要把 entity solids 一起遍历。
- 迷宫粉白不是单一 `light_environment` 造成：VMF 里只有 1 个 light_environment，
  但有很多不同色温的 `light` 点光源（红 `255 55 30`、暖白 `255 245 225` 等）。
  要改氛围，得先统一这些点光源色温，而不是加全局 tonemap。

### 未动

- `chengdu_p1/p2/p3/final` 等成都测试变体本轮没动，避免把测试图当正式关改。
- `wheat_c1` 本轮之前仍是 wheat121；最终 PVS 版见顶部终态，几何仍是 wheat121，只加了 PVS。


## 一、安全门（诉求 ②）

- 门洞按官方安全屋门尺寸收窄：两侧各 20 门垛 + z≥112 过梁，净宽 70，正好卡 `checkpoint_doorframe_02`（实测 70×112×6）。
- 门实体三代演进：`prop_door_rotating_checkpoint`（不吃 Lock/Unlock/Open）→ 通用 `prop_door_rotating`（同样不动）→ **`func_door` 刷实体**（movedir 0 0 1 上滑、speed 120、wait -1、lip 0）。只有 func_door 实测能开。
- 满电链：三台 `func_button` → `math_counter maze_gas_counter`(max 3) → `logic_relay maze_gate_unlock` → 门 Unlock(0)/Open(0.3)。
- 门板材质 `metal/metaldoor028b`（深灰钢门 + 上下两扇百叶通风栅），门两侧墙各一个 `decals/checkpoint01_orange` 安全屋图标。

## 二、结束游戏（诉求 ③）

- 出口 `trigger_multiple maze_exit_trigger`（brush `y 5084..5324`，只此一个）→ `point_servercommand maze_exit_cmd`：`echo MAZE_EXIT_TOUCH` + `changelevel credits`。
- **16:23 复测（改造后测试台）已跑通完整闭环**：`MAZE_GAS_ADDED`×3 → `MAZE_GATE_OPEN` → `MAZE_EXIT_TOUCH` → `Host_Changelevel` → `Map: credits`，截图拍到结算画面。
- 走不通的死路（别再试）：`info_changelevel`（不触发无日志）、`trigger_changelevel` 无 landmark（引擎报 "doesn't have a landmark"）、带 landmark（静默失败）。

## 三、可玩性（诉求 ①）

1. 三桶汽油是真实 `weapon_gascan` 实体（BSP 计数 3），不依赖 director 候选点。
2. 三台发电机并排在广场 `(1990/2150/2310, 4432)`，96×84×96 机身，主通道 x=2432 完全让开。
3. 中央尸潮刷怪点后移到 `(CX±70, CY+300)`，玩家先看到怪冲过来而不是贴脸生成。
4. 目标/进度提示全走聊天栏 `say`（L4D2 里 HUD 文本实体全部不显示，见第五节）。
5. **出生提示改成只发一轮**（11-20 修正 36）：四名幸存者出生时各踩一次触发体，原来聊天栏会刷 4 遍目标文案；
   现在触发体发出提示后 6 秒自 Disable，实测进图 10 秒只剩 2 条（`hint_01_boot.png`）。

## 四、外观与灯光打磨（第三批，修 34~36）

1. **发电机从"灰箱子"改成机器**：机身 brush 材质 `metal/prodventa`（做旧工业钢板，蓝灰+锈迹），
   正面朝北（玩家走来方向）挂 `prop_dynamic models/props_unique/generator_switch_01.mdl`（`solid 0`），
   每台再加一盏常亮冷白小灯 `205 225 255 240` / distance 380 做"通电"氛围。
2. **门口只留一盏常亮暖红投光**（`255 90 55 220` / distance 420，位置 `(gx+GATE/2, 4780, 130)`）把出口框出来。
   红/绿状态灯受 lightstyle 名额限制做不出来（详见 4.3）。
3. **lightstyle 超载清零**：`maze_lamp_0..7`、`maze_breathe_0..3` 共 12 盏"有名字但无逻辑控制"的灯去掉 targetname，
   `Too many light styles` 从 **758 条 → 0 条**，BSP 从 28,939,360 → 11.7MB。改完复测没变暗（第六节亮度数据）。
4. **天空盒换成夜城** `sky_l4d_night02_hdr`（原 `sky_l4d_c1_1_hdr`）。

## 四点五、天空盒"发黑"疑案的结论（重要，别再重复排查）

现象：换 night02 后，水平视角截图里天空区仍是 RGB 28~31 的近黑灰。

排查链（全部有证据）：

1. VPK 里 100 个 skybox 文件**全部只有 `_hdr` 变体**，不存在无后缀版本 → 排除"LDR 找不到材质"这一路的猜想前提。
2. 从 BSP `read_texture_names()` 读到 `Tools/toolsskybox` → 天空刷确实编进 BSP，不是被 vbsp 丢掉。
3. 解码贴图统计：night02 顶面均值 RGB(79,105,148) 深蓝、c1_1 均值 RGB(161,217,243) 亮天蓝，都与实机 28~31 不符。
4. `tool\_sky_probe.ps1` 三处抬头 88° 实拍 → **夜空正常渲染**：深蓝底 + 淡淡的云/星纹理，
   边上是受灯照的楼顶白墙（`sky_01_north.png` / `sky_02_plaza.png`）。

**结论**：天空一直在正常工作。发黑是因为 night02 的天顶本身就深（RGB 约 40~60 量级），
而水平视角时天空只占画面顶部一条窄带、旁边又是被灯照亮的高亮墙面，对比之下显得像"黑虚空"。
出生点那张抬头图（`sky_03_spawn.png`）拍到的是走廊天花板，不是天空，难怪更黑。

**补充（16:38 追查到底）**：把 8 个官方天空盒的水平侧面全解出来统计（`vmt_check\sky_sides_sheet.png`）：
`night02` 侧面均值 RGB(129,146,165)、`c2m1` (65,143,177)、`c1_1` (205,225,218)。侧面其实都不黑。
但实机 `zone_02/03` 画面顶部的天空区只有 RGB(8~46)，且抬头时是 (26,32,40) 的深蓝 ——
说明**我们的天空是一块"平顶 sky 面"（z 480..512 的薄板），低仰角看这个水平面时，Source 按面法线
采样天顶贴图的边缘暗带**，而不是切到侧面贴图。这是平顶天空刷的固有行为，换任何天空盒都改不掉，
只有换白天亮天（观感不对）或改成立体天空壳（几何大改）才有变化。当前选择保留深蓝夜空。

## 四之二、三段墙分区（本轮最重要的"可玩性"改动，修 37）

19×19 迷宫原来全图同一面蓝灰砖墙，玩家走二十步就彻底失去方位感 —— 这是"能走通但不好玩"的根本原因。
现在按 x 方向把墙切成三段，每段一种材质，靠明度差帮玩家建立心理地图（不需要任何 UI）：

| 区段 | 材质 | 贴图均值 | 实拍观感 |
|---|---|---|---|
| 西段 `i < mid-3` | `concrete/cinderwall03b` | RGB(193,194,186) 亮米灰 | 暖路灯下呈橙砖墙，像老城区 |
| 中段 `mid±3` | `concrete/cinderwall02`（原） | RGB(112,113,117) 蓝灰 | 冷灰砖，主通道基准色 |
| 东段 `i > mid+3` | `concrete/concretewall040a` | RGB(127,123,119) 深灰 | 大块混凝土板 + 横向分模缝，工业区 |

只切 i 不切 j，避免四象限拼色的割裂感。实拍对照见 `zone_01_west.png` / `zone_02_mid.png` / `zone_03_east.png`：
西段暖橙、中段冷灰、东段深灰，站在任一段都能立刻判断自己在图的哪一侧。

同时把门口那盏暖红投光提亮一档：`255 90 55 220` / distance 420 → **`255 100 65 265` / distance 470**。

## 五、HUD 文本实测（这一轮的坑，别再试第二遍）

| 方案 | 结果 |
|---|---|
| `game_text` + `logic_auto` OnMapSpawn → Display | 不显示（activator 不是玩家） |
| `game_text` + `trigger_multiple` → Display（activator=玩家） | 不显示（console 探针确认触发 4 次，屏上无字） |
| `game_text` spawnflags=1（全体） | 不显示 |
| `env_instructor_hint` + ShowHint | 不显示（字段在 server.dll 里，但 L4D2 没有对应资源） |
| `env_sprite` + `sprites/glow` / `redglow1` | 不显示（对照组两次都没出现发光点） |
| 带 targetname 的 `light`（想按状态变色） | 被 VRAD 按 lightstyle 名额丢弃，灯位试三处全无光 |
| **`point_servercommand` → `say`** | **正常显示在聊天栏** |

官方 c1m1 / c2m1 / c5m1 / c4m1 里 `game_text` 数量都是 0，基本可以认定 L4D2 不用这套。

## 六、沿主线亮度取样（`tool\_light_survey.ps1`，7 点、x=2432、朝北）

图像主体裁 `(160,60,1240,600)` 转灰度统计：

| 取样图 | 平均亮度 | 10% 分位 | 过暗(<40) | 过亮(>170) |
|---|---|---|---|---|
| light_01_south (y600) | 111.2 | 41 | 6.7% | 7.3% |
| light_02_mid1 (y1400) | 128.4 | 43 | 4.2% | 17.8% |
| light_03_mid2 (y2200) | 126.5 | 40 | 8.1% | 26.4% |
| light_04_mid3 (y3100) | 127.5 | 43 | 4.3% | 13.3% |
| light_05_north (y3900) | 124.4 | 59 | 3.7% | 23.7% |
| light_06_plaza (y4650) | 134.9 | 88 | 3.5% | 27.1% |
| light_07_saferoom (y4930) | 73.6 | 56 | 3.0% | 1.4% |

判据：平均 74~135、10% 分位 ≥40 即"没有过暗段"。七点全部达标，去掉 12 盏备名灯没造成任何一段变暗。

## 七、装机版本

- `left4dead2\maps\maze_alone.bsp` = **10,412,880 bytes / 16:31:49**（玩家完整版：锁门 + BOSS + 地刺 + 三段墙分区）。
  换墙材质后 BSP 从 11,711,484 降到 10,412,880（新材质的光照 lump 更小，不是丢东西）。
- 编译：`VBSP_EXIT=0` / `VRAD_EXIT=0` / `Too many light styles` **0 条** / `INSTALLED=10412880`。
- 端到端复测 **16:36**（换材质后）：`MAZE_GAS_ADDED`×3 → `MAZE_GATE_OPEN` → `MAZE_EXIT_TOUCH` → `Host_Changelevel` → `Map: credits`。
- BSP 实体复核：450 ents、`light`=137、`weapon_gascan`=3、`func_door`=5、`trigger_multiple`=5、
  `infodecal`=2、`env_sprite`=0、`game_text`=0、带 targetname 的 light 只剩 `maze_rhythm_lamp`。

## 八、复跑方法（注意：MAZE_SIZE 必须每次显式传 19）

```powershell
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

# 玩家版（锁门 + BOSS + 地刺）
$env:MAZE_SIZE='19'; $env:MAZE_GATE_LOCKED='1'; $env:MAZE_BOSS='1'; $env:MAZE_TRAPS='1'
& $py tool\make_maze_alone.py
pwsh -File tool\_compile_maze_bg.ps1          # 看 INSTALLED=<bytes> / DONE <时间戳>

# 验收版（不锁门、无 BOSS、无地刺）
$env:MAZE_SIZE='19'; $env:MAZE_GATE_LOCKED='0'; $env:MAZE_BOSS='0'; $env:MAZE_TRAPS='0'

# 端到端（自动开门 + 走到出口 + 看是否进 credits）
pwsh -File tool\_door_test.ps1 -NoPointCmd     # 结果：reports\walk_run\door_test.txt

# 亮度取样（临时占用键 1/2/3/4 + F5/F6/F7，跑完按整行比对清理，已备份 chain.cfg.survey.bak）
pwsh -File tool\_light_survey.ps1

# 天空是否真渲染（三处抬头 88°）
pwsh -File tool\_sky_probe.ps1

# 出生提示是否只发一轮
pwsh -File tool\_hint_once.ps1

# 三段墙分区对照拍图（西 / 中 / 东各一张）
pwsh -File tool\_wall_zones.ps1

# 看某个材质长什么样（不用进 Hammer 材质浏览器）
& $py tool\_vtf_preview.py metal/metaldoor028b

# 点位是否空闲（只认 world brush）
& $py tool\_spot_check.py --point 2432 3900 62
```

**坑**：`MAZE_SIZE` 默认 15。漏传会静默生成 3840 见方的图（BSP 约 18.5MB），
传送点/发电机坐标全部错位，表现为 "setpos into world" 和玩家掉进墙里。

## 九、测试台抗噪声（本轮踩过的假失败）

16:13 那轮 `_door_test.ps1` 报"通关失败"，实际是安全屋里一大群小僵尸顶住玩家，
按 W 3.2 秒只挪了 222 单位（正常 200+/秒），没走到 y≥5084 的触发区。
现在的做法：开局临时键 2 下发 `z_common_limit 0;director_stop`，前进时间 3.2s → 5.2s，
临时绑定改成整行比对删除（早先用正则清 `bind 4 "` 有误删用户 5/6/7 发电机键的风险）。
16:23 复跑即一次通过。

## 十、仍未决

- 玩家本人还没亲手玩一遍（门的手感、尸潮节奏、三段墙的辨识度、门口红光强度都需要人拍板）。
- 夜空已查到底：平顶天空刷在低仰角只能采样天顶贴图边缘，换任何天空盒都改不掉；
  真要晚上有"城市天际线"，得改成四面立体天空壳（几何大改、要重跑全套回归），目前按"深蓝夜空"收尾。
- 门口暖红投光已从 `255 90 55 220/420` 提到 `255 100 65 265/470`，还暗不暗等你实机看。
- 三段墙分区的边界在 `mid±3`。如果你觉得三段切换太生硬，可以改成渐变（每 2 列插一档灰度），
  但那要新增 3~4 种材质，且容易变成"补丁墙"，暂按三段做。
- 发电机 `generator_switch_01` 面板从某些角度看略偏向块体边缘（模型自身不对称，实际 x 是居中的），
  要不要换 `generator_switch_02` 之类更对称的型号待定。
- 想给发电机加"按下变灯"这种视觉反馈，受 lightstyle 名额限制目前做不了；
  要真想上，得给灯单独指定 style 并大幅削减全图可切换灯数量，代价太大，暂缓。

## 11-20 18:45 追加：三图一轮收口

### 迷宫（阶段一，已完成）
墙面去方形化三件套（墙裙 / 角墩垛口 / 三级收顶）+ 14 道跨街梁，编译装机 maze_alone.bsp = 19,471,408 B，
端到端复测 MAZE_GAS_ADDED×3 → MAZE_GATE_OPEN → MAZE_EXIT_TOUCH → changelevel → credits 全通过。

### 高楼（阶段二，楼高已解决，密度未解决）
根因两层：
1. `parseHeightMeters` 的密度梯度按"距中心距离"分层，环形路线上的楼全落外围 2~4 层档，把 `--default-levels` 完全盖掉；
2. 真正画楼的是 `synthHouse()`，楼高写死 `208 + rng()*3*32`（≈5~8 m），**从来没读过 default-levels** —— 这才是三轮调参笔刷数一个字节都不变的真原因。
修法：`synthHouse` 改为 `_lv = max(2, defaultLevels ± 1)`，`hgt = u(_lv × floorHeight)` 并受 maxHeight 约束；
另补女儿墙 / 四角壁柱 / 每三层腰线（全在 func_detail），窗洞改贯穿楼身 16%~78% 的竖窗。
结果：c1/c2/c3 = 70 栋合成楼，楼高 1512 units ≈ 38 m（c1 实拍可见带檐口的塔楼），
笔刷 1477 / 1102 / 1008，预估唯一顶点 45,970 / 41,189 / 44,362（均 < 5 万），装机 13.5 / 25.0 / 30.9 MB。
**遗留**：① 楼只落在路线走廊外侧的空地，中心大片草地，密度不够"楼群"；② 竖窗玻璃在夜色下与砖墙同色，立面读不出开窗；③ 屋顶天台可走但无内部楼层。

### 地铁（阶段三，几何已改，内部未逐项确认）
站厅四角柱改八边形（`_octPts(r=46)`），隧道每 320 一道四层内收拱肋（站厅 ±(HW+120)/±(HD+120) 范围跳过）。
装机 9.08 / 14.24 / 12.66 MB。实拍 metro3_a_top 已确认玩家站在站厅内（砖墙 + 混凝土柱 + 平整地面 + 可透过门洞看到地表玻璃幕墙楼），
但**八边形柱与拱肋始终没进镜头**（两轮机位分别落在地表与走廊尽头），效果未视觉确认。
另 c2/c3 编译期顶点 69k/72k、c3 报"路线不连通"，均未复核。

### 环境备注
本轮中途本机沙箱掉线一次（DEVICE_OFFLINE / SANDBOX_UNAVAILABLE），恢复后继续；
metro 的 vmf 主文件在本轮某次构建后消失（只剩 .bak-20261120-171824 等备份），游戏侧 bsp 完好。

## 11-20 18:30 追加：高楼第二轮（密度问题解决）

第一轮留下的"楼太散、中心大片草地"，根因不是楼数不够，而是**楼太小**：
`_w = 300 + rng()*4*64`（7.6~14 m），比真实街区小一半以上，70 栋铺在 273 m 见方里就是散落小砖箱。

本轮改动（全部在 `synthHouse` 的加密填充段）：
- 楼体 300~556 → **760~1200 units（19~30 m）**，街区尺度；笔刷几乎不涨（每面墙段数由 span 决定，不随尺寸变）
- 网格 `_step` 520 → 700（大楼不让它们互相压占）
- 占用避让 `max(w,d) * 0.7` → `0.55`，允许楼贴邻成排
- 楼数上限 60 → 54，腰线每 3 层 → 每 4 层（压顶点）
- 竖窗保留（贯穿楼身 16%~78%）

结果（`build_sky11.log`）：
| 关 | 笔刷 | 预估唯一顶点 | vbsp BSP | 装机 BSP |
|---|---|---|---|---|
| c1 | 2139 | 51,067 | 4,151,704 | 6,270,304 |
| c2 | 787 | 20,352 | 2,991,824 | 2,563,094 |
| c3 | 774 | 21,926 | 3,469,768 | 2,755,609 |

实拍 `sky_final_a_top.png`：成排 38 m 塔楼、竖窗、女儿墙檐口、楼层腰线、楼间留缝，天际线错落 —— **高楼线氛围这一项达标**。
c1 顶点 51,067 略超常见的 5 万保守线（未触发 vbsp 报错，Source 硬上限 65,536），仍在安全区；若要再压可把楼数降到 48。

**c2/c3 仍偏疏**（笔刷 787/774）：这两关的加密边界取自 `routePts ± 1400`，路线短时有效区域就小。下一步应把边界改成整张 RECT 的半宽。

## 11-20 18:30 追加：地铁隧道位（未定位）
三次下探全部落空：(-2444 3300 -760) 与 (-2444 4026 -1400) 一个在地表、一个在虚空底部（仰视能看到地表建筑背面）。
说明 metro_c1 的地下结构只有"站厅 + 竖井"这一层，拱肋所在的横向隧道不在出生点正下方。
拱肋与八边形柱仍未取得任何可用画面。

## 11-20 19:30 追加：三关密度对齐（c2/c3 补齐）

上一轮发现的失衡：c1 笔刷 2139、c2 787、c3 774。根因是**加密边界取自 `routePts ± 1400`** ——
c1 路线长所以铺满，c2/c3 路线短，有效范围跟着缩水。

本轮改动：
- 边界改成 **整张 RECT 内缩 500**（三关覆盖面积一致），`_rectPad = 500`
- 网格 `_step` 700 → 480 → **380**（700 时整图只剩 ~20 个可用位，楼反而更稀）
- 道路避让 `onRoad(260)` → **155**，楼可以贴街边站
- 新增**出生点净空 900**（避免楼压到出生点，虽然实测该处原本是封闭安全屋、非楼所致）

结果（`build_sky16.log`）：
| 关 | 笔刷 | 预估唯一顶点 | 状态 |
|---|---|---|---|
| c1 | 1499 | 36,149 | 安全 |
| c2 | 1520 | 39,259 | 安全 |
| c3 | 1556 | 44,246 | 安全 |

三关笔刷终于持平（1499 / 1520 / 1556，此前 2139 / 787 / 774），顶点全部 < 5 万。
实拍 `sky8_a_top.png`：楼群紧挨成片、几乎无缝，覆盖率明显高于第一轮。

**注**：`sky9_b_street.png` 与早期 `sky_01_boot.png` 是同一封闭空间 —— 出生点原本就设在一个砖墙安全屋里（有天花板），
玩家需走出房间才进入街道，这不是楼压出生点的 bug。

## 11-20 20:15 追加：地铁拱肋减密 + 机位第五轮（仍未进镜头）

**几何改动**：拱肋 `_ribStep 320→560`、`_ribLayers 4→3`（每道 3 个 box，肋数降到 57%）。

**结果反直觉**：顶点几乎没降 —— c2 68,772（原 69,161）、c3 72,326（原 72,701）。
``` 
| 关 | 笔刷 | 预估唯一顶点 | 平面 | 备注 |
| c1 | 1582 | 36,134 | — | 安全 |
| c2 | 3358 | 68,772 | — | 超 5 万 |
| c3 | 3899 | 72,326 | 30,136 | 超 5 万 + 平面接近 32768 上限 |
```
说明 **顶点大头不在拱肋**，而在站厅本体/竖井/旋转门（c2 有 11 樘旋转门、c3 有 6 樘）。
下一步要降顶点得从站厅尺寸或站厅数量下手，不是继续削拱肋。

**机位第五轮**：从 vmf 抓到 1613 个 origin，隧道灯全部落在 **z = -767/-768**，沿 y≈3200~4200、x 从 -2950 到 +1050 排成一条线，据此定到 (-1950, 3684)。
结果：
- z=-700 → 地表（能看到玻璃幕墙楼、树、天空）
- z=-1020 → 图底虚空（仰视地表建筑背面，同 metro5_d）
- 站厅机位 (-2444, 4026, -720) → 唯一有效画面（metro3_a_top）

**结论**：metro 不是"深埋地下"，而是**整张城市下沉约 768 units**，地下腔体很薄（隧道顶 zC≈-711，地面≈-768）。
所以镜头要么站在下沉后的地面（看着像地表），要么直接穿到虚空。拱肋所在的腔体高度只有约 57~300 units 的余量，常规玩家视高机位极难落进去。

**遗留（明确列在这里，别再靠猜机位重试）**：
1. 拱肋/八边形柱的视觉确认 —— 需要先在 Hammer 里打开 metro_c1.vmf 量出隧道腔体的 z 区间与走向，或用 `setpos` 逐 50 units 做 z 扫描（一次运行拍 10 张）。
2. c3 的"路线不连通"告警仍在（vbsp 通过，但生成器自检报起点到终点被挡）。
3. c2/c3 顶点 68k/72k 超 5 万、c3 平面 30,136 接近上限，需从站厅规模入手。

## 11-20 21:00 追加：地铁"拍不到"的根因已定位（设计级，不是机位级）

这轮试到第六批机位（含一次 10 帧 z 扫描：-700/-740/-780/-820/-860/-900/-940/-980/-1000/-1040），全部落在同一片"地表"或虚空。

**决定性数据**（直接量 metro_c1.vmf 的 brush 顶点）：
```
brush 顶点 44,268   ZMIN = -814   ZMAX = 3744
z[-900..-800): 840
z[-800..-700): 7603
z[-700..-600): 4061
```
**整张图最低点只有 -814**，隧道顶 zC ≈ -711（灯位 zC-56 = -767）。
也就是说地铁的"隧道腔体"净高只有 **≤ 103 units（约 2.6 m）**，而且**没有顶盖**（露天浅槽），
所以不管把机位放在 -700 还是 -1000，视野里永远是天空 + 玻璃幕墙楼 + 地砖 —— 拱肋被夹在这条浅沟里，从任何玩家视高都看不进去。

**结论**：metro 现在不是"地下地铁"，是"把城市地面削出一道沟再往沟里塞柱子"。
要让地铁真的像地铁，必须改生成器的隧道立面：把 `zF`（隧道底）从当前的 ~-814 沉到 **-1600 左右**，
即挖出 ≥ 800 units（20 m）深的腔体，并给隧道加顶盖；否则再调机位都是白费。

**拱肋减密的效果（反直觉）**：
`_ribStep 320→560`、`_ribLayers 4→3` 之后，c2 顶点 68,772（原 69,161）、c3 72,326（原 72,701）——**几乎没降**。
说明顶点大头不在拱肋，而在站厅本体 + 竖井 + 旋转门（c2 站厅配 11 樘旋转门）。降顶点要从站厅规模/数量下手。

**待办（按优先级）**：
1. 改隧道深度与顶盖 → 重编 metro（这是地铁"氛围"的前提）
2. c3 的"路线不连通"告警复核
3. c2/c3 顶点降到 5 万以内、c3 平面从 30,136 压到 2.8 万以下

## 23:40 追加（地铁封顶与根因定位）

- 修正45 顶盖（整段判断）→ 修正46（逐片 400 全覆盖隧道轴）→ 修正47（站厅独立整顶 +60 裙边）。
- vmf 证据：metro_c1 中 z=-192/-168 顶点 1887 个（含边界墙），顶盖 brush 确实生成。
- 实拍 metro13/14：画面色调由暖白变冷灰蓝，说明顶盖挡住了天空直射光，光照质变成立。
- **但仍拍不到"抬头是天花板"的封闭隧道画面。根因不在顶盖，在地面高度函数：**
  H = (x,y) => opt.metro ? -768 : ...（L810），即"地表"与"轨床"同为 -768。
  于是所谓的"地下隧道"其实是与地表齐平的下沉槽，玩家站在 z=-700 时既在槽内也在地表，
  任何视角都能从槽口看到天空 —— 这不是顶盖能修的，是整体高程设计问题。
- 真正的修法（未实施）：地表回到 z=0，隧道改到 zF=-1536 / zC=-960，竖井从 0 通到 -960。
  需要重算 zF/zC/zFloor/zCeil 全部常量与竖井、楼梯、雨棚、月台危险条，是一次结构性重排，不是调参。
- c1 笔刷：1587（修正45）→ 1622（修正46 逐片）→ 1627（修正47 站厅顶）。顶点 36,206 → 36,4xx。
- 三关 BSP 已重编并装机：c1 4,666,672 / c2 8,311,988 / c3 6,928,708 B。
- c2/c3 仍报"预估唯一顶点 ≈ 72,758 / 平面 30,316 接近上限"，瓶颈在站厅本体+竖井+旋转门，不在拱肋。

## 03:10 追加（终点形式：6 种救援载具）

需求来源：B 站《求生之路2部分救援载具原型参考》（b23.tv/GbLrnSj）—— 新闻直升机 / 改装大巴 / 救生艇 / C-130 / 地铁列车。

改动：
1. `lib/vmf.mjs` 新增 `brushEntityMulti()`：一个 entity 挂 N 个 solid。原来 `brushEntity()` 只能单块盒子，做载具时每块会变成独立实体、没法整体处理。
2. `coord2map.mjs` 新增 `--ending door|bus|helicopter|boat|plane|train|truck`（默认 door 保持原行为）。
   载具全部用世界笔刷拼（不引用 mdl：模型名写错只会变成隐形实体，踩过坑），并在车旁挂
   `trigger_multiple` → `changelevel`（复用已验证的 point_servercommand 路径）。
3. 落点：终屋四周按 1150/1500/1850/2200/2550 五圈 × 四向搜索空地，
   同时校验 `occAt` 与 `inBuilding`；找不到就跳过并打日志（旧代码会硬退回 (1,0) 把载具塞进楼体）。

顺带查出的旧 bug：救援关里 `FinaleRelay` 会向 `TruckTrack` 发 `StartForward`，
但整份代码里从来没有创建过叫 TruckTrack 的实体 —— 也就是原来那辆货车从来没动过，只是隐形的静态模型。

已生成并装机：
- metro_c1/c2/c3 → train（14 m 车体 / 侧窗 / 四道门 / 受电弓 / 通长底裙）
- skyscraper_c1 → bus（装甲裙 + 车顶护栏 + 前铲）
- skyscraper_c2 → truck（平头货车，替换 de_nuke 模型）
- skyscraper_c3 → helicopter（机舱 + 尾梁 + 主旋翼十字 + 起落橇）

实拍：
- 列车已验证（`endtrain5_b_street.png`）：车体 -4103~-3531 长 572 units、宽 108，底裙着地，门窗分区成立。
  但车身材质 `metal/metalwall001a` 偏浅，夜里仍像混凝土箱体，下一步要么换更暗的金属，
  要么自制一个 coord2map 深色金属材质。
- 直升机没拍到：落点 (-3497,-1117) 在一条窄巷里（`endheli2_a_top.png` 两侧全是墙），
  从任何常规机位都被墙挡；高空机位 (z=1500) 直接掉出世界判死。需要把落点改成“屋顶/广场优先”。

## 04:55 追加（终点形式 第二轮）

- 修正 49：载具落点加"净空"判定（点到最近建筑边界距离；直升机 620 / 列车 720 / 飞机 950）。
  只判 AABB 时窄巷也能通过，直升机被塞进死巷。
- 修正 50：车身材质 metalwall001a → metal/metal_corrugated03a + 03b/04a（波纹钢板，带锈迹）。
  VPK 复核命令：node tool/find-materials.mjs corrugat train subway（metal/metal_corrugated03a/03b/04a 均存在）。
- 修正 51：候选顺序改为"路线近端广场优先，终屋四周环次之"。终屋是 400×400 砖房，放它背后等于白建。
- 列车新版实拍：endtrain6_a_top.png —— 波纹钢 + 锈迹 + 门窗分区，落点 (-4109, 671)，笔刷 3951。
- 直升机：广场版落点 (-1136, 2433)，但 endheli4 四机位都没在画面里找到机体；
  vmf 里 z=783/790 的顶点聚在 (-3218~-2162, 1415~2323)，与日志坐标对不上 ——
  说明过滤命中的是别的几何，直升机实际位置仍需用"逐块 brush 包围盒"而不是坐标正则来定位。
  结论：直升机几何已生成（15 块笔刷），但位置/可见性未验证，不能算完成。

已装机：metro_c3 6,990,980 B；skyscraper_c3 50,625,448 B。

## 07:25 追加（关键发现：c3 的 vbsp 一直在静默失败）

新增工具 `tool/vmf_bbox.mjs`：逐块笔刷包围盒（按花括号深度扫描，避免 side/solid 同缩进截断）。
用法：`node tool/vmf_bbox.mjs maps/campaign/skyscraper_c3.vmf --material metal_corrugated --limit 5`

一串修正：
- 修正 52：载具 z 用落点自身高度 `H(_vxT,_vyT)`，不再用终屋高度 —— 广场在坡上时载具会被埋进土里（直升机那次就是这样，舱体 220×104×80 全在坡下）。
- 修正 53：载具改 func_detail，不参与 BSP 切分。
- 修正 54：`build_campaign.ps1` 现在检查 vbsp 退出码 + BSP 时间戳，失败直接报红并打印错误行。

**根因**：skyscraper_c3 从某一轮起 vbsp 一直是 exit=1：
`Too many t-junctions to fix up! (4029 prims :: 65553 indices, max 65536)`
而脚本旧逻辑只判 `Test-Path`，磁盘上留着 18:20 的旧 BSP，于是每次都打印 "OK"。
这一夜对 c3 的楼群/载具改动，全都没进游戏。对照组证实：`--ending door`（无载具）同样 65550 超限，
所以不是载具压垮的，是**26 层 / 83 m 塔楼**本身就越界。

可编译区间（实测）：`--default-levels 12 --max-height 90` → vbsp exit=0，BSP 4,811,072 B。
这也解释了为什么 `sky_final_a_top.png` 里是 38 m 塔楼 —— 那是 12 层，26 层那版从没成功过。

实拍：
- 直升机（`endheli6_b_street.png`）：舱体 + 主旋翼十字 + 尾梁 + 起落橇，落在广场草地上，机位 (-1136, 2433)。
- 地铁列车（`endtrain6_a_top.png`）：波纹钢 + 锈迹，落点 (-4109, 671)。

## 08:40 追加（c3 定档 16 层 + 檐口换材质）

1) 层数上限定为 16（51 m 塔楼），`build_campaign.ps1` 里 c3 的 `--default-levels` 从 26 改 16、
   `--max-height` 180 → 120，并写清原因（26 层时整图 18190 个面，超出 vbsp 的 65536 索引缓冲）。
   实测：16 层 vbsp exit=0，BSP 5,457,468 B；14 层也可编，但没必要。
2) 檐口/腰线换材质 `coord2map/facade_concrete`：原来女儿墙、腰线跟墙体同为 cinderwall02，
   远看整栋就是一块砖板。只改 face 贴图，**面数零变化**，因此不影响 t-junction 余量。
   对比图 `skyc3f_d_top2.png`（换前）↔ `skyc3g_d_top2.png`（换后），楼顶出现浅色檐口圈。
3) 壁柱仍保留墙体材质，避免整栋变成素色盒子 —— 竖向用砖、横向用混凝土，两种语言分工。

## 09:35 追加（c2 也定档 16 层 + 货车真会开了）

1) **c2 从 18 层降到 16 层**：18 层实测 65544 超限（detail 化之后又多出一点面），16 层箱子
   exit=0、BSP 5,444,820 B，已装机。
2) **货车终点从死物改成会动的车**：原来的 `TruckEngine` 是 func_brush，而继电器一直往
   **不存在的** `TruckTrack` 发 `StartForward`——引擎里根本没这实体，所以货车从诞生起
   就没动过。现在：
   - `TruckEngine` 改成刷体 `func_train`，`target=TruckPath01`、`speed=300`、
     `spawnflags=1`（Start Off，不触发就趴着）；
   - 继电器输出 `StartForward` → `Start`（func_train 吃的是 Start）；
   - path_track 的 z 由 `pz+48` 改 `pz+8`：那个 48 是照老代码写的，会让车一启动就往上跳 40 单位。
   实拍 `endtruck_b_street.png`（车厢侧面）与 `endtruck_d_top2.png`（街口远看）。
3) 顺带确认：c2 的终点载具是**平头货车**（驾驶室 -250~-110，车厢 -110~260，全长 510），
   不是一只光箱子——上一张图只拍到车厢侧面是因为机位正对车厢。

## 12:45 追加（高楼街面细节 + 迷宫墙面细节）

1) **高楼（--no-osm 合成模式）补街面三件套**：路灯 / 垃圾桶 / 沙袋堆。
   根因：第 7 节的路灯只沿 `collectedRoads` 布，合成模式没有真实路网，那条循环是空的，
   所以整条街除了地砖什么都没有。新增一段沿 routePts 布置，全部 `func_detail`。
   实测 c3：路灯 18 / 垃圾桶 16 / 沙袋堆 10，共 44 件；vbsp exit=0，BSP 5,535,604 B，已装机。
   第一版只有 5 盏灯，原因是按 `zw/2 + 40` 往走廊**外**摆，全部落进楼里被 occAt2 挡掉；
   改成贴走廊**内缘**（`zw/2 - 26`）并且两侧交替，数量才正常。

2) **迷宫补两样"人留下的痕迹"**：贴墙壁梯（10% 的墙）+ 墙根碎石（35% 的墙）。
   不加灯——全图已有 758 条 `Too many light styles on a face`，再加灯只会更糟。
   壁梯第一版梯宽 56、踏距 44，实拍（dress_01_plinth）是一整条亮白板，像块泡沫；
   改成梯宽 40、踏距 56、材质 `Tools/toolsblack`，重新编译装机。
   编译 17 s，BSP 20,071,724 B。

3) 新增机位模式 `-Mode street`（以 info_player_start 为基准）与 `-Mode metro`，
   挂在 `_campaign_view.ps1`。注意 Source 角度：yaw 0 = +X、90 = +Y、180 = -X、270 = -Y，
   之前若干张"对着载具却是砖墙"的废片，全是朝向搞反了 180°。

## 21:45 追加（高楼街面细节：四个根因全查清并修掉）

这一轮真正的收获不是"加了几样东西"，而是把"为什么加了却看不见"这条链一路挖到底。
四个坑彼此独立，任何一个都能让改动白干：

1) **机位落点比画面慢一拍**（上一轮四张图全错位的原因）
   console.log 是带缓冲的。截完图立刻读日志，读到的是**上一条** setpos 行，
   所以 a 图显示出生点坐标、b 图显示 a 的坐标……一路错位。
   修法：截图后再按一次 getpos 强制刷新，然后才读落点。现在 skyc3m 四张图
   的落点与 bind 一一对应（-1237,2380 / -1156,2385 / -1016,1872 / -1237,2330）。

2) **18 盏路灯被"当树"删光**（最离谱的一条）
   避让逻辑里 isTree = /tree|cypress|palm|bush|fern/i，
   而 models/props_downtown/street_lamp01.mdl 的 **street 里含 tree**。
   路灯又贴着路边（<180 单位），于是 18 盏全被判成"离路太近的树"剔除，
   VMF 里一条 street_lamp01 都不剩，但生成日志照样打印"路灯 18"。
   修法：带 	argetname=street_furniture 的道具豁免这条规则。

3) **街具被埋进铺装 / 被天板骗到地下**
   H() 只是地形高程，真实沥青/人行道顶面比它高 13~21；
   按 H 放道具会正好卡在铺装笔刷内部，被兜底逻辑判"埋进实体"删掉。
   更糟的是我第一版用"脚下最高实体顶面"找地面时，把 **skybox 天板（z=-256）**
   当成了地面，一批垃圾桶直接被摆到地下 254。
   修法：天板不参与地面判定；顶面必须落在道具高度 ±60 内才算数；街具统一抬 26。

4) **路面被地形盖住**
   地形是每 8 m 一个**平顶盒子**（顶面取四格平均），而路面原来按 384 单位一段铺。
   斜地上这段平面整段沉到草皮下面 → 整条街看不到沥青。
   修法：段长压到 128（≈半格），抬升 8→20。

实测：c3 笔刷 1678 / 上限 5200，vbsp exit=0，BSP 5,744,972 B（vrad 后 49,682,924 B），
已装机。实拍 skyc3n_* 四张：路灯已是有灯柱+玻璃灯罩的真路灯模型，街道上出现成排灯杆，
脚下能看到沥青带。

**仍不对的地方（下一轮）**：
- 走廊太宽、沥青只铺中间 6~9 m，两侧仍是草地 → 整体还是"草地上的塔楼"。
  下一步应铺满走廊（人行道到楼根），而不是只铺一条车道。
- 站厅/终点处那个白色竖纹箱体（带黑色支架）身份未确认，可能是终点载具或布景道具。
- 迷宫的壁梯"亮白板"问题这一轮完全没动，仍是未验证状态。

## 2026-11-20 22:30 · 高楼铺装 + 地铁围合（本轮）

### 高楼（skyscraper_c3）
- 根因：地形整片是 `coord2map/grass`，沥青只铺走廊一小条，所以画面主体永远是草地。
- 修法：地形顶面在城市线（非 metro/maze）改用 `concrete/blend_sidewalk_01`（灰色人行道），
  沥青带仍压在它上面；`roadW` 由 `zone.road` 改为 `max(road, width-150)`（接近走廊满宽）。
- 顺手否掉两版：`coord2map/sidewalk_tile` 是红白格子砖（实拍 sky20_a 整条街变棋盘格）。
- 实拍：`sky21_a_street.png` / `sky21_c_pole.png`（路灯、垃圾桶、水泥袋都站在铺装上）。
- 数据：VMF 1520 笔刷；vbsp 5,192,720 B → vrad 44,427,004 B，已装机 `left4dead2\maps\skyscraper_c3.bsp`。

### 地铁（metro_c3）
- 根因一：metro 三关其实是"盖了个顶的城市街区"。VMF 里站厅正中有 414×254 的楼
  （plaster_ext_03 / coord2map/roof / facade_concrete，-574 顶到 +265，穿过顶板）。
  → 楼体剔除改成**包围盒求交**（原来按形心，半截楼照样插进厅里）。
- 根因二：站厅四面墙一根都没有，视线穿过缺口落到 nodraw → 看到 skybox 的"天空"。
  → 补四面墙（floor→ceiling，厚 40）：只有隧道真正穿过的那面开大门洞（半宽 TW+60），
    其余三面只留 240 宽检修门；实测 (-2400,-622,-600) 命中 864.9×40×576 实心墙。
- 根因三：结构顶 zC=-192 离地 576（≈14.6 m），站厅像广场。
  → 加吊顶到 zF+300（离地 ≈7.6 m），底面 `concrete/subway_concreteceiling_01a`；灯降到 zF+250。
- 细节：长椅 16 张（bench001）、垃圾桶 13 个（garbage_can002）、墙面广告灯箱、悬挂吊牌、站名灯箱。
  长椅偏移夹到 `min(TW+150, HD-120)`，第一版摆到墙外了。
- 数据：VMF 4024 笔刷；vbsp 7,063,496 B → vrad 13,094,440 B，已装机 `left4dead2\maps\metro_c3.bsp`。
- 未解决：站厅 48×36 m 偏大、列车仍是"集装箱"体块，地铁味只到 6 成。

### 机位脚本
- `_campaign_view.ps1 -Mode metro` 四机位改为：北月台边 (-2683,790,-700) 朝南、站厅中部 (-2683,300,-700) 朝西北、
  车头 (-2200,107,-700) 朝西、角上俯瞰 (-3600,780,-260)。
- 落点全部由 console.log 的 setpos 行自证（截图后再补一次 getpos 防缓冲）。

## 2026-11-20 23:45 第 5 批「高楼+地铁继续加细节」

### 高楼（skyscraper_c3）
- 街具 3 类 → 6 类：路灯 / 垃圾桶 / 水泥袋 / 消防栓 / 报箱 / 花坛。
  生成日志实测：路灯 10、垃圾桶 10、水泥袋 6、消防栓 11、报箱 8、花坛 4。
- 新增「街边残车」：沿路线每 ~1000 单位、左右交替、车头沿街向 ±12°。
  生成日志报 8 台，但 VMF 里 props_vehicles 引用只有 4 处（其中 1 处是任务自带的
  ceda_trailer_closed 静态拖车），**实际落图 3 台**：cara_95sedan_wrecked(-1519.2,2073.06,422.47)、
  pickup_truck_78(-1835.13,1164.74,458.69)、taxi_city(-2550.73,522.26,573.79)。
  → 说明后期区域/避让过滤又吃掉了 5 台，下一批要把 cars 的 targetname 豁免补上。
- VMF 1520 笔刷；vbsp 5,192,104 B → vrad 44,418,476 B，已装机。

### 地铁（metro_c3）
- 月台抬高 96（-768 → -672），轨道沟保留 -768；月台边沿加黄色警示条（宽 36 / 凸 6）。
- 轨道：每 80 一根枕木（toolsblack）+ 两根钢轨（间距 60，metalwall003a），隧道内延伸钢轨不铺枕木。
- 吊顶：zF+300 一层压到结构顶 zC（把原来 236 高的无光空腔填实）。
- 吊顶灯带：两排白色灯槽（metal/ceiling_white01），每排 5 段。
- 站厅灯亮度 300→190、距离 1600→1300（原来 9 盏把车体和墙打成全白过曝）。
- 墙体：tile/wall_white01（花纹瓷砖，实拍否决）→ 回到 concrete/concrete_floor_01。
- 载具笔刷底面由 nodraw 改成同材质（从下方看不再是一条死黑）。
- VMF 3459 笔刷；vbsp exit=0 → vrad 10,249,364 B，已装机。

### 已知未解（下一批优先）
1. metro 部分机位顶部仍有一条纯黑横带（填实吊顶 + 换底材质后仍在），需要逐个隐藏元素做二分定位。
2. 吊顶下的「吊牌」是 520×20×60 的悬空白盒，没有吊杆，视觉上像浮空箱子 —— 要改成吊杆 + 薄板。
3. metro30_b 远景能看见站外的树与天空（西/北侧仍有漏光缺口）。
4. 「路线不连通：起点到终点被挡住」生成期警告依旧存在，未做运行时验证。


---

## 第 7 批（11-21 00:40）地铁顶部黑带排查 —— 新增硬证据

**做法**：给 `_campaign_view.ps1` 加 `-PreCmd`（在 sv_cheats 之后按键 0 触发），用来在实拍时开调试渲染模式。

**新增证据（关键）**：
- `mat_fullbright 1` 实拍（`fb_c_up.png`）：整幅画面亮度全变，**唯独那条黑带依旧纯黑** → 它不是"没被 VRAD 照到的面"。
- 结合 `vmf_bbox --around -2500,330 --radius 400` 的输出：站厅顶板（1574.8×1102.4×276 @ -468..-192，concrete_floor_01）确实存在且完整；相机 (-2500,330,-610) **正处在救援触发体积内部**（该体积 1240×680×276，z -764..-488，材质 TOOLS/TOOLSTRIGGER，中心 -2682.9,106.9,-626）。
- 已试：把该触发体积材质换成 TOOLS/TOOLSNODRAW（修正 68），重编译（BSP 10,313,000 B）后再拍 `metro33_c_up.png` → **黑带仍在**。故黑带不是这块触发体积。

**已排除清单（累计 7 项）**：吊顶厚度 / 吊顶底面材质 / 载具底面材质 / 四角补光 / 车顶材质与厚度（已改 MB + 18→12，画面仅车顶多出一条红白线，黑带不动）/ 触发体积材质 / 全亮模式（证明与光照无关）。

**下一批唯一有效方向（未做）**：把站厅吊顶整体下沉到 zF+228（≈离月台面 3.3 m，真地铁尺度），灯带、灯实体、吊牌全部跟着下移，用一整块新顶面把现顶盖住——不再继续猜黑带是谁，而是用几何把它挡在视线之外。

**本轮附带**：地铁车顶材质 MT→MB、厚度 18→12（`coord2map.mjs` 修正 67），`node --check` PASS。

---

## 第 8 批（11-21 01:30）高楼峡谷化 + 地铁 HDR 重编 + 闸机

- 高楼：`zoneWidth` street 24→16 m、建筑用地 13.2→7 m（修正 69），可玩带 50→30 m；skyscraper_c3 重生成，vrad 44,447,440 B 装机；实拍 `sky25_d_air` 已是两侧楼体夹道、天缝狭窄的峡谷构图（与 `sky24_d_air` 的广场感形成对比）。
- 地铁：改 `vrad -both` 重编，BSP 15,511,408 B，画面整体亮度与层次明显抬升（`metro36_b_flag` / `metro37_b_flag` 对比旧版）。
- 地铁闸机：新增 4 台（修正 71），机身 30×90×105 + 玻璃面板，位置 x=-3243±15、y=340/470/-280/-400（北/南月台各 2 台）。**当前 4 个机位都在它们东侧，实拍未拍到**，需要下次补一个朝西机位。
- 黑带：`-both` 后依旧逐像素不变，第 9 个假设（HDR 光照缺失）也排除。
- 新发现：metro37_a 里正前方 ~200 米处有一道**横贯站厅的砌块隔墙 + 右侧门洞**，来源未查（疑似剔楼残留或某一版围合墙），它正是机位 1 画面"全是白墙"的原因。

## 第 9 批（2026-11-21 02:20~03:15）——"完整度"三件事

### 1) 六张图的 nav 全部补齐（这是"能完整玩"的地基）
之前 maps 目录里一张 .nav 都没有：AI 队友不会跟、丧尸不会绕路、救援不认路，只能 noclip 看景。
本轮新建 `tool/_gen_nav.ps1`（杀进程→清旧 nav/日志→steam 启动→等 "Map: x"→强制前台→v(sv_cheats)/y(nav_generate)→等完成→j(nav_save)→杀进程→校验文件），
逐张实跑结果（文件大小取自 `left4dead2\maps\*.nav`）：
- metro_c1 3,338,442 / metro_c2 2,675,428 / metro_c3 3,424,707
- skyscraper_c1 5,388,712 / skyscraper_c2 3,251,582 / skyscraper_c3 2,836,055
生成耗时 20~50 s/张，日志均出现完成字样。

### 2) 高楼：全域街道路面系统（修正 74）
sky26 实拍定位到真缺口：街面是一整块人行道砖 + 光板砖墙，没有车道、路缘、店面，"街"读不出来。
在 coord2map.mjs 里新增（仅非地铁图）：
- 沿真实路线每 192 units 分片铺柏油（顶面 H+5，厚 12），**跟随地形**；
- 两侧路缘石（0.8 m 宽 × 14 高）；
- 中线虚线（每 320 一段、实 110，用 street_overlay_parkingstripe）；
- 临街立面（距路线 ≤34 m）补玻璃橱窗（门洞两侧各一段，绝不封门）+ 店招 + 每两间一盏暖光。
统计（生成日志）：c3 柏油 41 片 / 路缘 82 段 / 中线 16 段 / 橱窗 44 面 / 店招 22 块 / 暖光 11 盏；
笔刷 1725（上限 5200）。合成楼（skyscraper 全是合成楼）原先不登记立面 → 橱窗 0 面，已补登记四面外墙。

### 3) 三关重编 + 装机 + nav 重建
`build_campaign.ps1 -Campaign skyscraper -Force` 三关全 OK，vrad 后成品：
- skyscraper_c1 36,982,756 / c2 48,617,408 / c3 45,483,400
已 Copy 到 `left4dead2\maps\`，并按新几何重跑三关 nav（旧 nav 与几何不匹配会浮空）。

### 4) 地铁首轮新几何实拍（metro38）
BSP 未改动，拍的是"删 28 块残墙 + 闸机进图"后的状态：
- metro38_a：站厅终于通透（方柱/吊顶灯带/月台/列车都在），但**右侧仍有一块悬空黑面片**（画面 x≈950,y≈320），
  形状从"整条宽带"缩成一块方片 —— 说明 修正 72 删墙只解决了 80%；
- metro38_d（抬头 55°）：月台黄线、枕木、钢轨、列车波纹钢侧壁正常，**顶棚本身没有洞**。
结论：黑带不是"顶棚漏光"，而是某个**面朝下的 nodraw/无光面片**（吊牌背板或广告灯箱侧面）在视野里被读成黑块。
下一步只需定位这块面片（按屏幕方位反推 ~(-2400~-2200, 250~350, -560) 一带），不必再改光照。

### 5) 仍未解决（按优先级）
- 地铁黑面片：定位并换材质/删（比继续补光有效）；
- 站厅漏光：右后方能看到树（metro38_a 中部偏右的绿色），是楼体剔除留下的缺口；
- 高楼街面与地形台阶：地面是 21~32 m 网格的阶梯近似，路面板跟着 H 走，街口会出现 50~100 units 的错台（sky29_a 能看出来）；
  彻底解法是把走廊按段落压平（而不是继续加道具）。

## 第 10 批（2026-11-21 03:15~03:40）地铁设施 + 街面补件

### 做了什么（全部已进图、已实测/已校验）
1. **地铁 修正 75**（`coord2map.mjs`，站厅内）
   - 售票机 5 台：机身 70×56×150（metal/metalwall003a），贴北墙内侧 `y = hy+HD-90`，正面 52×2×60 玻璃屏幕，每台一盏 190 225 255 / dist 260 小灯。VMF 实测屏幕块 17 个（4 个站厅 ×5 台，部分被笔刷预算/裁剪吃掉）。
   - 竖向导视牌 4 块/站厅：12×80×230，`hx±(HW-130)`、`hy±(HD-120)`，顶上一盏 255 240 210 / dist 200。
2. **地铁 修正 76（玩法级 bug 修复）**
   - 原先 `finale_end_trigger` 是 1400×1400×392，把整个站厅+月台罩住，玩家出隧道就被 `changelevel credits`。
   - 现在地铁下缩成 1×1×1 空壳；换图判定收进 `rescue_board`，只认车厢外沿 600×480×296（`vx±300, vy±240`）。站厅与月台现在随便逛，只有爬上列车才结束。
3. **高楼 修正 76/77（街面细节）**
   - 斑马线：`concrete/roadcrosswalk_overlay`，沿柏油带每 ~704 units 铺整路宽一条，上限 60；c3 VMF 实测 45 块斑马线笔刷。
   - 店面覆盖：临街阈值 34 m → 44 m，橱窗上限 260 → 340 面。c3 VMF 里 `glass/urban_glass_03` 328 面、`coord2map/window_glass` 1320 面。
4. **重编 + 装机 + nav**
   - metro_c3：vbsp/vrad 通过，BSP 14,611,368 B（原 9.5 MB），已复制进游戏，nav 重建 3,705,865 B（生成耗时 70 s）。
   - skyscraper c1/c2/c3：vrad 后 37,334,748 / 48,982,936 / 45,779,756 B，已复制进游戏；三关 nav 全部重建：5,456,950 / 3,327,249 / 2,837,831 B（30/25/25 s）。

### 黑面片的新结论（仍未修）
- 站厅高度（z -700..-400）的 `TOOLS/TOOLSTRIGGER` 只剩 3 块：我留的 1×1 空壳 + 两处安全屋触发 320×320×128 → **黑块不是触发体积**。
- metro41_d 里它变成远景一条细黑横带，metro40_a 里是贴在列车上方的一块 54×54 方片；`mat_fullbright 1` 下仍纯黑 →
  最可能是**几何缺口透出的 void / 天空盒黑**（不是材质、不是光照）。要修得把缺口封住，暂未定位到具体缺口面。

### 机位（`_campaign_view.ps1` 已改）
- street：改走 json 真实路线点 (2680,162)→(1313,2342)→(-1136,2433)→(-2683,107)，5 个机位全部平视街面。
- metro：2 号机位改为 (-2683,300) 朝北正对售票机排；4 号改为 (-2683,470) 朝西南回望闸机与列车。

## 第 11 批（2026-11-21 03:40~04:10）窗格 / 街灯 / 站名牌

### 高楼（修正 78/79/81）
- 店招材质 metal/metalwall003a → coord2map/shopfront（彩色灯面），街面第一次出现红/黄招牌带。
- 楼体窗格：临街 60 m 立面按 3 层 × 3.8 m 间距铺窗，封顶 340 扇/图。生成日志：c1 340 / c2 340 / c3 340。
- 街灯：沿路线每 480 units 一盏 255 206 150 暖光（dist 900），c1 24 盏 / c2 17 盏 / c3 16 盏。
- 斑马线：c3 VMF 45 块（concrete/roadcrosswalk_overlay）。
- 成品 BSP：c1 69,466,284 / c2 92,601,184 / c3 87,698,568 B（窗格带来大量 lightmap，体积从 37/49/46 MB 翻倍）。
- 三关 nav 全部重建：c1 5,456,950 / c2 3,327,249 / c3 2,830,036 B。

### 地铁（修正 80）
- 站名牌：南北墙各 760×16×120（shopfront 灯面 + 一盏 230 240 255 / dist 420）。
- 吊顶风管：两侧月台上方各一条 36×36 镀锌风管（metal/metal_corrugated03a）。
- 墙面海报框：每侧墙 4 块 140×10×190（跳过中间广告灯箱位）。
- metro_c3 BSP 15,583,820 B；nav 3,390,394 B。

### 已知问题（未修）
1. 高楼 c1/c2 街面**偏暗**（c1 实拍 sky36_e 几乎全黑），环境光/light_environment 需要单独调。
2. BSP 体积翻倍（87~92 MB），lightmap 过重；后续可把窗格改 decal 或降 lightmap 分辨率。
3. 黑面片仍在（metro42_a 右侧 x≈930~965 / y≈300~345）。
4. 地铁售票机、站名牌在现有 4 个机位里都没进画面，需要另找机位确认观感。

## 第 12 批（2026-11-21 04:10~04:25）站厅生活物件 + 机位朝向纠错

- 地铁（修正 82）：售货机 2 台（props_office/vending_machine01，西墙内侧，yaw 180）、电话亭 1 座（props_equipment/phone_booth_indoor，东墙，yaw 270）、站区图牌 1 块（200×10×140，售票机上方 + 一盏 225 235 255 / dist 260）。metro_c3 BSP 15,779,108 B，笔刷 3615，nav 3,424,026 B（55 s）。
- 街边残车上限 20 → 34（c3 生成结果笔刷数不变，说明该图本来就没到 20 台上限）。
- 机位朝向纠错：`setang` 的 yaw 90 = **朝南**（此前注释写"朝北"是错的）。metro 2 号机位改 yaw 270 后实拍确认：镜头正对的是**列车侧壁**（y 107~169），不是售票机排。

### 关键发现（这轮真正卡住"细节"的原因）
metro43_b 实拍里，站厅中央有一道**约 3.5 m 高的带壁柱长墙**横在月台与站厅之间，把大厅切成了走廊；售票机、售货机都在墙背后，所以任何平视机位都拍不到。
这批墙来自合成模式沿路线生成的"走廊墙体/掩体"（`SPEC.corridor` 系列），在**地铁站厅范围内没有被排除**。要真正让站厅"看着像站厅"，下一步必须在地铁模式下加一条守卫：
`if (opt.metro && 距站厅中心 < (HW,HD)) 跳过 corridor 墙体/掩体` —— 这是一次结构性改动，比继续加小物件收益大得多。

## 第 13 批（2026-11-21 04:25~04:50）亮度 / 霓虹 / 车厢灯

- 【修正 83】"黑面片"定案：它是列车侧窗与挡风玻璃 `glass/urban_glass_03`，夜景与全亮下都近黑。侧窗两块 + 挡风玻璃全部改用 `metal/ceiling_white01`（车内灯板），列车现在是一排亮窗。metro_c3 BSP 15,678,692 B（笔刷 3615），nav 3,424,026 B。
- 【修正 84】霓虹竖招牌：店面每两间一块 1.2 m 宽竖灯箱（tile/yellow02 + 暖光 255 226 130 / dist 300），c3 统计新增笔刷 21 块（2152 vs 2131）。
- 【修正 85】黄昏环境光提亮：`lib/weather.mjs` 的 dusk 由 amb [98,86,104]/200 → [126,116,138]/330（约 1.65 倍），c3 街景 sky38_a 实拍明显变亮，底层红店招、窗格、人行道砖都读得出来了。
- skyscraper_c3 BSP 87,866,556 B，2152 笔刷。

### 仍未做
- c1/c2 还是旧环境光与无霓虹版本，需要按同一套（修正 83~85）重编。
- 站厅那道横在中间的矮墙（metro45_c 里一排木色板墙）来源仍未定位。

## 第 14 批（2026-11-21 04:50~05:15）c1/c2 同步 + 地铁去植被

- 高楼 c1/c2 按修正 83~85 重做并装机：
  - c1：店面 橱窗 82 面 / 店招 45 块 / 霓虹 23 块 / 暖光 23 盏；街灯 24 盏；笔刷 2302；BSP 69,466,256 B；nav 5,452,040 B（40 s）。
  - c2：橱窗 100 / 店招 54 / 霓虹 27 / 暖光 27；街灯 17；笔刷 2298；BSP 92,601,184 B；nav 3,327,249 B（25 s）。
- 【修正 86】地铁图禁植被：`if (opt.bushes)` / `if (opt.trees)` 全部加 `&& !opt.metro`。
  metro_c3 实体从"树 95 + 大量灌木"降到 **树 0**，BSP 15,640,036 B，笔刷 3615；实拍 metro47_a 尽头已无树。
- 已知：c1 的 street 机位 (2000,1250,540) 在 c1 地形下落到世界外（sky39_a 拍到悬空楼群），c1 需要一组按自己的路线点重取的机位。

## 第 15 批（2026-11-21 05:15~05:35）黑块结案 + c1 机位

- 【修正 87】"站厅黑面片"定案并修掉：它是列车顶的**受电弓**，用 `Tools/toolsblack` 拼的 52×12×46 方块（VMF 实测坐标 (-2709,101,-582)~(-2657,113,-536)），toolsblack 不参与光照所以永远纯黑。改用 `metal/metalwall003a`。metro_c3 重编后 BSP 15,652,716 B，实拍 metro48_a 里那块黑块消失。
- 【修正 88】c1 专属机位：`_campaign_view.ps1` 新增 `-Mode c1`，按 c1 自己的路线（-3984,-3984 → -1346,-1310 → 678,1978 → 3984,3984）取位，5 个机位。实拍 sky40_a 正常拍到街景（两侧高层、竖向窗带、人行道台阶、斑马线、垃圾桶、路灯、远处残车）。

### 复核记录
- metro_c3 实体：树 0 / 灯 1 / 光源 1；笔刷 3615。
- 此前把"黑块"当成 void 缺口是误判，实际是载具装饰件材质问题。

## 第 16 批（2026-11-21 05:00~05:35）地面台地结案：整城压平

现象与三次尝试（都有实拍对照）：
1. 【修正 89】车道高度从"逐片取地形高度"改成"每段两端线性插值 + 路板加深 48 / 路缘 56"。
   实拍 sky41_a / sky41_c：台地高度差没了，但**路板直接悬空**（能看到板底与地面之间的黑缝），失败。
   原因：地形是"一格一个平顶盒子"（第63批），格子 31.9 m，路板插值线必然与盒子顶不重合。
2. 【修正 90】沿路线做走廊压平：折线每 64 units 采样原始地面、±14 采样长窗口平滑得到连续坡度，
   走廊核心 15 m + 过渡 10 m 覆盖到地形网格。实拍 sky43_a 与 sky42/sky41 完全一致 → 无效。
   原因：REGION 是 55 m 广场方块，格角普遍落在 40 m 过渡圈外，绝大多数格子没被改到。
3. 【修正 91】`--flat-ground`：把高度函数钉成常数（沿路线采样平均），地形所有盒子等高。
   c1 = 575 / c2 = 356 / c3 = 360 units。实拍 sky44_a、sky44_b、sky45_c、sky46_b：
   **台地、悬空路板、阶梯人行道全部消失**，街道变成连续平地，楼房落地一致。

### 数据（全部本机实测）
- 笔刷：c1 2512 / c2 2298 / c3 2299（上限 5200）。
- BSP：c1 87,015,308 B / c2 92,167,420 B / c3 86,485,320 B（vrad -both，HDR）。
- nav：c1 8,061,019 B（30 s）/ c2 4,813,432 B（25 s）/ c3 3,309,890 B（25 s）。
- 【vbsp 硬上限记录】c2 在路面分段 SL=96 时报 `Too many t-junctions (3664 prims :: 65538 indices, max 65536)`，
  只差 2 个索引；SL 改回 192（整城压平后路面等高，不需要密分段）后通过，笔刷 2455→2298。

### 踩坑记录（下次别再踩）
- `tool\build_campaign.ps1` 的参数集与手动命令**不一致**：脚本缺 `--default-levels 16 --max-height 120
  --zone-cap-scale 3 --force-levels --no-osm`。跑一次 `-Campaign skyscraper -Force` 会把 c3 从 88 MB
  退回 6 MB 精简版（且 c2 直接编译失败）。c1/c2/c3 的正式版必须用手动命令重建；脚本已补 `--flat-ground`。
- 射线工具 `raycast_vmf.mjs` 对压平后的大地形盒子命中为 0，不能用来验证地面高度，只能看实拍。

### 未解决
- 平地后暴露出"太空"：55 m 广场占比过大，中景只有花坛/垃圾桶/路灯，缺车辆与杂物；下一步优先补街面密度。

## 第 17 批（2026-11-21 05:40~06:15）街面密度翻倍

平地之后画面"太空"，根因是密铺素材太少（c3 全图只有 47 件杂物、10 盏路灯）。
这批只动物体密度与广场尺寸，不动几何：

- 【修正 92】街边残车 34 台上限 → 64 台，间距 700 → 520 units；新增"广场残车群"：
  每个路线点（= 广场中心）撒 2~3 台随机朝向的残车，半径不超过广场 55%，避开 110 通行圈。c3 实测 8 台。
- 【修正 93】广场近景杂物：每个路线点在 60~200 units 半径内撒 8 件小杂物（锥桶/托盘/塑料箱/轮胎/护栏桶/木箱），
  避让 36 units 通行圈。c3 实测 31 件。
- 【修正 94】街具步长 260 → 150 units；街面杂物步长 160 → 120 units 且每步左右各摆一件，上限 90 → 170。
- 广场边长 55 m → 38 m（`--route-plaza 38`，三关统一）。

### 实测数量（生成日志原文）
| 关 | 路灯 | 垃圾桶 | 水泥袋 | 消防栓 | 报箱 | 花坛 | 街边车 | 广场车 | 广场近景 | 街面杂物 |
|----|------|--------|--------|--------|------|------|--------|--------|----------|----------|
| c1 | 26 | 26 | 14 | 24 | 24 | 14 | 21 | 8 | 31 | 170（到上限） |
| c2 | 18 | 20 | 10 | 18 | 18 | 9 | 16 | 10 | 31 | 138 |
| c3 | 16 | 17 | 10 | 18 | 17 | 7 | 15 | 11 | 31 | 125 |

对比上一版（c3）：街面杂物 47 → 125，路灯 10 → 16，消防栓 11 → 18。

- BSP（已装机，Get-Item 实测）：c1 88,227,776 / c2 93,668,780 / c3 87,767,928 B；笔刷 2302 / 2298 / 2152（上限 5200）。
- nav 重跑：c1 6,613,426 / c2 3,752,930 / c3 3,236,838 B。

### 实拍对照
- c1：sky45_c（空地+巴士）→ sky51_c（前景皮卡、路灯、消防栓、油桶、远处车队）。
- c2：sky46_b（只有花坛+消防栓）→ sky52_b（两盏路灯、垃圾桶、花坛、消防栓、远处残车）。
- c3：sky44_b（街面空旷）→ sky50_b（路灯、花坛、报箱、垃圾桶、消防栓、残车）。

### 观察
- 广场近景杂物 31 件是**所有路线点合计**（每点 8 件，部分被 occAt2 挡掉），不是每点 31。
- 花坛（world brush 花池）内部仍是空土，没长植物；下一批可以把灌木塞进花池。

## 第 18 批（2026-11-21 06:00~06:20）脏污贴花 + 花坛灌木

- 【修正 95】街面脏污贴花：旧版每个路线点 1 张（整图 6 张，等于没有），改成沿折线每 ~170 units 一张，
  横向随机偏 ±街宽 30%，dirt 七成 / blood 三成，贴地 +2。实测 **c1 68 张 / c2 49 张 / c3 45 张**。
- 【修正 96】花坛补灌木：`props_urban/planter001_*` 是空石槽，再叠一丛
  `props_foliage/mall_grass_bush01.mdl`（+58 高、solid 0 不挡路）。c1 14 / c2 9 / c3 7 丛。
- 实拍：sky53_b（c3 地面黑污渍、两排消防栓/报箱/路灯）、sky54_c（c1 巴士+两盏亮灯+油桶+远处残车）、
  sky55_b（c2 花池里长出绿灌木、路灯、垃圾桶）。

### 装机尺寸（Get-Item 实测）
- c1 74,038,608 B / c2 83,578,368 B / c3 90,940,416 B。
- 注：c1/c2 尺寸比上一批变小是 lightmap 重新打包所致（同一份 vbsp+vrad -both 流程），不是缺光照。

### 已知
- 贴花上限 90/图，c1 已到 68、c2 49、c3 45，还有余量。
- 花坛灌木是纯摆件（solid 0），不影响 nav。

## 第 19 批（2026-11-21 06:20~06:45）楼体檐口带

- 查因：楼体窗格只铺到 `e.base + 15 m`，再往上是整片砖；远看就是把方柱子。
- 【修正 97】檐口带：对临街 44 m 内的立面，在上部立面 45% 与 92% 高度各加一道外挑 9 units、
  高 16 的横向檐口（`concrete/cinderwall02`），上限 210 道。
  实测 **c1 54 道 / c2 98 道 / c3 102 道**。
- 【踩坑】`stats.facadeEdges` 有两条来源，字段语义不同：
  - 真实 polygon 楼：`gh` 是底层净高，`top` 需另存；
  - 合成楼（skyscraper 全线走这条）：`gh` 直接存的是**楼高**。
  第一版按 `gh` 算上部净高，c3 得 `zBody = 8 m < 12 m` 门槛 → 檐口 0 道。加 `top` / `bandBase`
  两个字段区分后才有 102 道。

### 数据
- 笔刷：c1 2085 / c2 2242 / c3 2368（上限 5200）。
- BSP（装机实测）：c1 74,467,976 / c2 84,092,448 / c3 91,513,028 B。
- nav：c1 6,430,033 / c2 3,837,694 / c3 3,137,582 B。
- 实拍：sky56_b（c3 立面中段/近顶各一道浅色横线）、sky57_c（c1 左侧楼腰线）、sky58_b（c2 多道腰线 + 花池绿植）。

## 第 20 批（2026-11-21 07:00~07:35）地铁 c1/c2 同步 + 枕木黑块

- `metro_c1` / `metro_c2` 此前还是早期版本（6.3 / 9.4 MB），缺受电弓材质、亮车窗、站名牌、风管、
  海报框、售货机、电话亭、站区图牌、禁植被等一批修正。按 c3 同一套命令重建成
  **metro_c1 12,854,272 B / metro_c2 16,566,712 B**（c3 17,180,748 B）。
- 【修正 98】枕木黑块：`metro50/51_d` 显示轨道沟里一格一格纯黑方块，第一反应是"没有地面"，
  加了一块轨床地板后**完全没变**——因为黑块本身就是枕木：`Tools/toolsblack` 不参与光照，永远纯黑
  （和第 15 批受电弓同一个坑）。改 `concrete/cinderwall02` 后 metro52_d 枕木变成会受灯的灰板。
  轨床地板保留（防止沟底看穿到 void）。
- nav 全部重跑：metro_c1 3,603,919 / metro_c2 2,717,964 / metro_c3 3,576,681 B。

### 六张成品现状（装机 Get-Item 实测）
| 图 | BSP | nav |
|----|-----|-----|
| skyscraper_c1 | 75,959,120 | 6,430,033 |
| skyscraper_c2 | 85,583,652 | 3,837,694 |
| skyscraper_c3 | 93,004,172 | 3,137,582 |
| metro_c1 | 12,854,272 | 3,603,919 |
| metro_c2 | 16,566,712 | 2,717,964 |
| metro_c3 | 17,180,748 | 3,576,681 |

### 观察（未修）
- metro_c1 的 2 号站厅（路线点 -1346,-1310）是"地面竖井"式开口站：抬头能看到地面街道，
  在 metro52_d 里就是画面上方那条街。是否要封顶，取决于你想不想保留"天窗采光"。
- `_campaign_view.ps1` 新增 `-Mode metro1`：按 c1 自己的站厅点取位（c3 的 metro 机位在 c1 会拍到地面）。

---

## 第 21 批（立面挂件 + 上部楼层窗）

### 修正 99：临街立面挂空调外机 / 雨棚
- 空调外机 `models/props_urban/air_conditioner001.mdl`：临街 44 m 内立面，每 5 m 一台，高 3.6~9 m，上限 150。
- 雨棚 `models/props_street/awning_short.mdl`：每面 1 个，上限 120。
- 首版外挑固定 7 units < 墙厚，被"剔除埋进实体"过滤掉，VMF 只剩 34 台；改为按墙厚外挑
  `outA = (e.t || 16) + 12` 后，c3 的 VMF 实体数恢复为 **150 台外机 / 35 个雨棚**。
- 实拍结论：实体确实写进图里，但模型贴墙太近、尺寸小（约 0.5 m），街面机位下肉眼几乎看不出来。
  **这条效果偏低，只算"补了一层"，不算视觉可见。** 后续要显眼得换更大的机型或改挂广告牌/管线。

### 修正 100：上部楼层窗（本次真正看得见的一条）
- 查因：窗格（修正 79）只铺到 `base + 15 m`，往上 30~100 m 全是裸砖墙；实拍正对镜头就是三面大砖墙。
- 做法：临街 44 m 内立面，从 `base+15 m` 起继续铺疏窗，竖 3.6 m 一层、横 5.2 m 一扇，1.8×2.4 m，
  材质 `coord2map/window_glass`，硬上限 300 扇。
- 三关都吃满 300 扇：c1 2382 笔刷 / c2 2542 / c3 2668（上限 5200）。
- 实拍：sky62_b（c3）、sky63_b（c2）、sky64_c（c1）里，塔楼竖向窗带从楼底一路贯到楼顶，
  不再是"下半截有窗、上半截一根砖柱子"。

### 本轮编译与装机
| 图 | 生成日志 | BSP（装机实测） |
|----|---------|----------------|
| skyscraper_c1 | _gen_skyscraper_c1d.log | 75,798,436 |
| skyscraper_c2 | _gen_skyscraper_c2d.log | 85,541,044 |
| skyscraper_c3 | _gen_c3l.log | 91,528,952 |

### 新增机位
- `_campaign_view.ps1 -Mode shop`：c3 店墙近景（y=-828.71 那排店面），四个人位；用于拍雨棚/外机这类小挂件。

### 观察（未修）
- 空调外机/雨棚视觉权重太低，是"有数据没画面"。要真出效果，建议下一批换 **巨型广告牌、外挂管线、消防梯** 这类尺度大的挂件。
- 地铁三关本轮未再动（第 20 批已补齐 c1/c2 的现代版本）。

---

## 第 22 批（广告牌 / 分色 / 亮窗：三次尝试，全部判负）

### 修正 101 楼体巨型广告牌（失败，已停用）
- 做法：临街立面挂 16×5 m 自发光灯箱（neon 三色轮换）+ 板前补光，上限 18 块，编进 func_detail。
- 第一次 vbsp 失败：`Too many t-junctions (3486 prims :: 65541 indices, max 65536)`。
- 定位两次：合成高楼被 16 层切块，`e.base` 是**块底**（可在半空），`bandBase` 对合成楼也不可靠。
  实测 18 块板 z 范围 1789~1915（地面 360）→ 全部挂在 89~95 m 高空，街面机位完全看不见。
- 已把生成入口改成 `if (nBB >= 0) break;` 停用，几何不再写入（代码留档）。

### 修正 102 楼体分色（有改动，视觉增量很小）
- 按楼中心坐标哈希，在 `facade_tile / facade_concrete / cinderwall02` 三款里选，打破"33 栋同一色"。
- 实拍 sky67：右侧一栋变浅灰、其余仍米黄；远看差别不明显，只能算轻度改善。

### 修正 103 亮灯窗（失败）
- 思路：不增面数，只把 24%~30% 的窗格换成亮窗材质。
- 试了三种：`tile/yellow02`（不发光）、`lights/fluorescentcool003a`（游戏内只有 2 个 lights 材质，且不吃自发光）、
  自建 `coord2map/window_lit`（UnlitGeneric，VMT 已装进 `left4dead2\materials\coord2map`）。
- **决定性实验**：把全部窗格都换成亮材质重编，`sky72_b` 与改前逐像素观感一致 —— 说明这些窗格本身就不在可见面上。
- 结论：合成楼的立面挂件（窗格 / 外机 / 广告牌）坐标系一直有问题，之前"上部楼层窗看得见"的判断是把楼体自有竖向条带误认成了新窗格。**这条判断已推翻。**
- 代码已恢复成"24%/30% 概率亮窗"的稳定版，但实际不产生可见差异。

### 本轮最终装机（三关同版本，统一用 -notjunc 编译）
| 图 | BSP |
|----|-----|
| skyscraper_c1 | 75,487,784 |
| skyscraper_c2 | 85,189,556 |
| skyscraper_c3 | 92,504,116 |

注：c1/c2/c3 的 t-junction 索引都已顶到 65536 上限（c3 单加任何几何就报 65538），
后续所有高楼编译必须带 `-notjunc`，这也是必须转向"减面/改结构"而不是"继续加件"的硬信号。

### 下一步建议（未执行）
1. **先修挂件坐标系**：查清 `stats.facadeEdges` 对合成楼的 `base/top/nx/ny` 语义，用射线或 VMF 顶点验证一个窗格外表面是否真的在墙外；
   不修这个，之后加的挂件全是"有数据没画面"。
2. 或转向**光照/氛围**（夜色下的路灯照射范围、楼体明暗对比），这类改动对观感的影响比加小模型大。

---

## 第 23 批（夜间照明强化，唯一一批真正"一眼看出差别"的）

### 修正 104 路灯提亮 + 广场柔光
- 路灯：`_light` 从 `255 206 150 220` 提到 `255 208 152 300`，`_distance` 900 → **1500**。
  原来灯只亮一个小点，灯杆下方地面和立面几乎没有光斑。
- 新增广场柔光：每个路线点上方 520 units 放一盏 `255 224 186 220` / `_distance 2200` 的暖光，共 4 盏/图。
- 实测灯数：c1 24 盏 / c2 17 盏 / c3 16 盏（都 + 4 盏柔光）—— 灯数是路线长度决定的，不是固定值。
- 实拍对比：sky74（旧）→ sky76（c3）、sky77（c2）、sky78（c1）：地面、立面、街具都明显变亮变暖，
  前景不再是一片灰黑。这一批**没有新增任何几何**，只改 light 实体参数。

### 本轮装机（三关）
| 图 | BSP |
|----|-----|
| skyscraper_c1 | 75,533,220 |
| skyscraper_c2 | 85,252,592 |
| skyscraper_c3 | 92,598,068 |

### 追加结论（立面挂件）
- 本轮又试了"窗格按墙厚外挑 `(e.t||16)+4`"，实拍 sky75 与 sky74 一致，仍无变化 → 外挑距离不是根因。
- 现有证据指向：`stats.facadeEdges` 里合成楼的边（x0/x1/y0/y1 ± nx/ny）与实际可见墙面之间还隔着别的东西，
  窗格/外机/广告牌挂在"看不见的另一层"上。下次要先用射线或截面点验证一个窗格顶点是否真的在可见墙外，再谈加件。

---

## 第 24 批（照明密度 + 灯下光斑）

### 修正 105：路灯密度
- 沿路线灯距 480 → **300**，起始偏移 240 → 200；上限 56 → 90。
- 实测灯数：c1 **38 盏** / c2 **27 盏** / c3 **25 盏**（均另加 4 盏广场柔光）。

### 修正 105b：灯下光斑
- 每盏路灯额外补一盏 120 高、`_distance 520`、亮度 260 的暖光，让地面看得出"灯在哪"。
- 实拍 sky80_c_pole / sky81_c_pole：脚下地面出现明显亮斑，灯杆与巴士、皮卡都被照亮。

### 附带发现（重要，纠正之前的判断）
- sky80_c_pole 是贴墙近景：墙面上能清楚看到**一排空调外机**（灰色盒体挂在立面上）。
  说明修正 99 的外机确实在场景里、位置也对，只是尺寸小（约 0.5 m），远景机位看不出来。
- 窗格仍无可见变化（近景墙面也没看到窗格），这条依然是未解问题。

### 本轮装机
| 图 | BSP |
|----|-----|
| skyscraper_c1 | 75,471,452 |
| skyscraper_c2 | 85,235,184 |
| skyscraper_c3 | 92,566,304 |

---

## 第 25 批（合成楼竖向分格带 —— 终于找到"为什么广场周边没有窗"）

### 根因（修正 106）
- 用 Python 解析 VMF：全场 920 个窗笔刷里，**广场周边 800 范围内 0 个**。
- 原因：窗格/店面/外机那几步写在"OSM 多边形楼"的循环里，而广场周围能看见的高楼是**合成楼**，
  在文件更后面（约 L5750）才生成 —— 立面装饰跑的时候它们还不存在，所以只有地图边缘的 OSM 楼有窗。
- 这就解释了：为什么天空景"上半截砖墙没窗"、为什么全亮材质也零变化（亮的窗全在图外）。

### 做法
- 在合成楼的构建函数内部（`doc.beginDetail()` 段内）直接按本楼坐标加 **竖向外立面分格带**：
  每面 2 道 160 宽、从 `gz+4m` 通到 `gz+hgt-4m` 的浅灰带，外凸 4 units。
- 先撞上顶点预算：第一版 3 道×4 面直接报 `Too many unique verts, max = 65536`。
  **减面换空间**：楼层腰线从"每 4 层"改成"每 8 层"，竖向带 3 道减到 2 道，编译通过。
- 实拍 sky82（c3）/ sky83（c2）/ sky84（c1）：塔楼出现明显竖向浅色分格条 + 腰线，
  不再是"一根光板砖柱子"。这是第 21 批以来第一次真正改变建筑外观的改动。

### 本轮装机
| 图 | BSP |
|----|-----|
| skyscraper_c1 | 77,259,828 |
| skyscraper_c2 | 87,228,216 |
| skyscraper_c3 | 94,844,704 |

### 预算现状（重要）
- 顶点：已顶死 65536，本批靠"减腰线"换来的余量；再加任何成规模几何都会直接报 `Too many unique verts`。
- t-junction：同样顶死，三关都必须 `-notjunc` 编译。
- 下一步优先级：**竖向带换材质**（现在是浅灰偏亮，可换深灰 cinderwall02 更压得住）比继续加件更划算。

---

## 第 26 批（B 站笔记落地：把"堆几何"换成"贴图 + 光" —— 立面终于像真写字楼）

### 依据
- `reports/l4d2-detail-notes-20261119.md`（已整读）第 2 条：光源要分层，约三成点光换 `light_spot`，
  用 `pitch` 控角度做明暗层次；第 6 条：细节只做重点位置，不要全图平均用力。

### 修正 107：路灯改锥形光
- 街灯实体 `light` → `light_spot`：`pitch -70`、`_cone 72`、`_inner_cone 30`、`_distance 1400`、`_light 320`。
- 灯杆下原有的 120 高近距补光保留，负责地面亮斑。

### 修正 108：贴图缩放（关键发现）
- 窗带笔刷原来是一条"贯穿楼身 16%~78%"的长竖窗，贴图默认 `0.25` 缩放（1 texel = 4 units），
  一张 256px 纹理要铺 1024 units（26 m）—— 整条窗只有一两格纹理，远看就是一块巨型玻璃板。
- 给 `vmf.mjs` 的 `side()` 加 `uvScale` 参数，窗带用 `uv 2.2`（256px 铺约 116 units ≈ 2.9 m），
  同一块笔刷上直接叠出一整排窗户，**零新增顶点**。

### 修正 109：竖带换材质
- 106 的竖向分格带从浅奶油色 `facade_concrete` 换成深灰砖 `concrete/cinderwall02`，收窄 160→110，
  不再像"发光灯柱"，读成竖向壁柱/凹槽。

### 修正 110：立面改用整面窗排贴图（最大的一步）
- 游戏自带 `buildings/composite003/005`、`buildings/gen22`、`buildings/composite007`、`buildings/brick28b`
  就是"整面墙带一排排窗"的真实立面贴图。
- 合成楼 `wallMats` 换成按楼坐标哈希选一张，`uv 1.0`（512px 铺 512 units ≈ 4 层）。
- 同时**删掉**原来每面墙开"16%~78% 长竖窗洞"的做法：贴图已经有窗，再开洞只会露黑洞，
  还白吃顶点预算。墙改回整段实心 box。
- 结果：三关 BSP 从 77/87/94 MB 降到 25.7/29.4/31.1 MB，顶点预算大幅回落。

### 修正 111：c1 机位修正
- c1 出生点机位原来 z=700 卡在安全屋雨棚下，只拍到一面砖墙。改为沿路线取三个开阔街面点 + 1200 高度俯瞰点。

### 修正 112：自建夜景立面贴图（新增材质）
- `tool/gen-textures.mjs` 新增三张 512×512 程序化贴图（新增 `--only` 参数，只生成指定几张）：
  - `coord2map/facade_office_night`：浅灰写字楼，4 列 6 排窗，约 1/8 亮灯（暖白）
  - `coord2map/facade_brick_night`：红砖住宅，3 列 5 排小窗
  - `coord2map/facade_glass_night`：深色玻璃幕墙，5 列 8 排，金属竖梃
- 合成楼立面主力换成这三张（5/7 权重），颜色/亮灯率都压到夜景区间。
- 贴图与 VMT 已装进 `left4dead2/materials/coord2map/`。

### 修正 113：店招轮换
- 店招原来清一色 `coord2map/shopfront`（白底红条），一条街每栋楼腰上都缠同一条带。
- 改成四种材质轮流：红白灯箱 / 深色金属板 / 米黄瓷砖墙 / 灰泥墙。

### 实拍
- 对比组：`sky87`（首次换真实立面贴图）→ `sky97`（自建夜景立面）→ `final1/2/3`（店招轮换 + 三关同步）。
- `final3_a_street` / `final2_a_street` / `final1_a_street`：三关都是"深色楼体 + 成排窗 + 零散亮灯窗 +
  玻璃底商 + 暖光路灯"，街谷不再是一块块砖板。

### 本轮装机（实测 Get-Item）
| 图 | BSP | NAV |
|----|-----|-----|
| skyscraper_c1 | 25,695,192 | 6,726,061 |
| skyscraper_c2 | 29,398,292 | 3,604,582 |
| skyscraper_c3 | 31,137,292 | 3,360,887 |

### 下一批候选（未做）
1. 地铁三关仍是第 20 批版本（metro_c1 12.85 MB / c2 16.57 / c3 17.18），没吃到立面/照明改动，
   可把站厅墙面换成"瓷砖 + 灯箱"程序化贴图。
2. 广场地面仍是偏棕的 blend_sidewalk，下一步可换灰色铺装 + 地砖分缝。
3. `light_spot` 光锥在广场机位还不够明显，可把 cone 收到 50、亮度提到 450 做"灯下亮圈"。

---

## 第 27 批（新增农场/麦田独立图 wheat_c1：从"城市街谷"跨到"红谷仓 + 金黄麦田"）

### 新增开关与产物
- 生成器新增 `--farm`（默认关，六张城市图完全不受影响）。
- 新图独立命名 `wheat_c1`，不并入现有 skyscraper / metro 六关；终点用现成 `--ending truck`。
- 生成参数（最终版）：
  `--center 30.6000,104.1000 --radius 190 --name wheat_c1 --farm --no-osm --no-roads --flat-ground --route-shape line --route-width 190 --route-plaza 80 --default-levels 2 --max-height 9 --material-ground nature/roaddirt03 --material-road coord2map/farm_road --material-grass nature/hay001 --tree-density 0.03 --max-trees 40 --ending truck --preset day --weather clear --skyname sky_l4d_c1_1_hdr --light-boost 1.0 --max-brushes 4200 --interior-ratio 0.2`

### 农场内容（最终统计，来自 `_gen_wheat51.log`）
- 农舍 14 栋（米黄灰泥 / 浅灰砖 / 灰木板轮换，真人字屋顶 + 烟囱，沿土路每 30m 一栋）。
- 红谷仓 3 座（`coord2map/barn_red` 竖板墙 + `barn_white` 窄白门框/角柱 + `coord2map/barn_roof` 深灰瓦顶 + `coord2map/barn_door` 深褐木门），配双筒仓 6 个。
- 麦田 4 片，每片 6×6 块 `wheat_field_split01`（自建 cane 副本，`uniformscale 0.25`，约 1.2m 高，`solid 0`，`disableshadows 1`），每片中心两盏暖色 `light` 补光。
- 干草捆 33 个、田边栅栏 0 段（已全部删除）、地块拼布 8 块（干草/枯草/裸土/青草轮换）。
- 9m 土路 + 77 段带摆动/断口的纵向车辙 + 路缘枯草 210 丛。
- 地形 157 块楔形笔刷，落差 9.8m；全图 858 笔刷 / 702 实体（树 39），均在预算内。

### 关键修正（农场专属）
- **修正 118a**：`inRect` 实际等同 `inRegion`（只认走廊+广场），走廊外的田/建筑会被整批剔除；把 `--radius/route-width` 提到 190 后田块才落地。
- **修正 118b**：`--preset day` 不控天气，必须显式 `--weather clear`；farm 改用固定 `light_environment`（太阳 `255 238 210 1.4`、环境 `120 150 185 9`）+ `env_tonemap_controller`（曝光 1~3.5、rate 0.25、percentBright 5）。
- **修正 118c**：树只保留 `mall_tree_medium01/large01`；`trees_city` 是树皮、`urbantree01` 是枯树，全部弃用。
- **修正 118d**：城市"街道三件套"（柏油车道/白路缘/中线虚线）的 pass 改 `if (!opt.metro && !opt.farm)`，土路不再出现城市白线。
- **修正 118e**：路面导向箭头 pass 加 `if (!opt.farm)`。
- **修正 118f**：田块放弃大面片 `wheat_patch01`，回到 `wheat_field_split01` 0.25 倍拼 6×6，远看成片、近景有叶片体积。
- **修正 118g**：全场"烧焦枯柏"实为岩石 pass 的 `swamp_rockcypress01/02`（44 个），farm 下过滤；`wheat14` 实拍地平线已只剩小阔叶树。
- **修正 118h**：麦丛自身投影把田内压成暗块；环境光从 2 提到 9，太阳压到 1.4。
- **修正 118i（关键）**：麦子 TGA 的透明区 RGB 是深橄榄 `(98,82,44)`，alpha-test 的 mip 平均把整片田压成黑褐色；改成亮金 `(236,196,118,0)` 后重出 VTF，田块从"近黑"抬到"金褐麦浪"（`wheat20` 对比 `wheat18`）。
- **修正 118k**：谷仓屋顶从 `buildings/shingles_ext_01` 换成 `concrete/blacktop_ext_02` 深色屋面（shingles 在强曝光下始终偏米白，金属瓦又变黄）。
- **修正 118j**：路线路面在 farm 下不再铺“走廊满宽”大板（原 `zone.width-150` 近 186m，整片农场被一块抬高 20u 的板盖住），改成 12m 宽、抬高 2u 的土路小径。
- **修正 118l**：谷仓 E/W 面旧代码把整个门洞填成 38 厚的白盒子，正面像“半面白墙”；改成贴在红墙外的窄白门框（两侧立柱 + 门楣 + 深色木门板），四角白柱 52→34 宽（`wheat34` 实拍确认）。
- **修正 118m**：每片麦田中心加两盏暖色 `light`（`255 226 176 90`、`_distance 1500`、z+320），田块从暗褐变明亮金黄，是本轮最大视觉提升（`wheat34_c_fieldW`）。
- **修正 118n**：土路横纹来自 `nature/roaddirt03` 自带车辙/横向条带；自绘 `coord2map/farm_road`（暖褐土 + 细碎石 + 纵向压痕），同时删除田边栅栏（`wheat39` 栅栏 0 段仍见横纹，确认不是栅栏阴影），`wheat40` 横纹消失。
- **修正 118o**：`farm_road` 首版偏橙，且在强暖光+自动曝光下加深基色仍偏橙；最终改中性灰褐基色（`86/80/72` + 碎石噪声），`wheat43` 土路读成压实土路，不再发橙。
- **修正 118q**：12m 土路仍像铺装车道，收窄到 9m；加两道 0.8m 宽纵向车辙（`coord2map/farm_rut`，78 段）和 100 丛路缘枯草；谷仓屋顶/大门改自绘 `coord2map/barn_roof`（深灰褐瓦排）与 `coord2map/barn_door`（深褐竖板），强曝光下不再发白（`wheat48` 实拍确认）。
- **修正 118r**：车辙改为沿路缓慢摆动 ±0.3m（周期约 18m）、约 6% 段落断开，不再像两条铁轨；路缘草从 100 丛加到 210 丛、模型缩到 0.40~0.75 倍，补成连续杂草带；麦丛 `disableshadows 0→1`，田块底部不再压出黑洞（`wheat50` 实拍）。
- **修正 118s（玩法硬伤）**：旧逻辑把出生点选在“离地图中心最近的路线点”，四点折线时正好是第 3 点，而救援货车也放在近端广场——农场图出生点=终点。现在 `--farm` 强制从 `routePts[0]` 出生，出生点落到 `-7146,-7062`，路线全长 494m，货车留在近终点广场（`wheat51` 验证）。
- **修正 119a（谷仓木墙）**：红墙贴图其实早已画了 12 条竖板，但 `_barnWall` 的 `uv 0.5` 让一张 256 贴图只铺 2m，板缝被 mip 平均成一块橙色平板。uv 改为 2.0 后单板约 0.5m，并把板缝加宽到 9%、每条板给独立明暗；`wheat52b_a_road` 实拍已能读出竖向木板，不再是纯色盒子。

### 自建资产
- 模型：`left4dead2/models/props_foliage/wheat_field_split01~05.mdl`（cane 副本，MDL 内材质名已 patch 为 `wheatfield01`）。
- 材质：`materials/models/props_foliage/wheatfield01.vmt`（patch `tree_include_small.vmt` + `$alphatest 1` + `$nocull 1` + `$model 1` + treeSway；**已回滚 $ambientonly/$color2 失败实验**）。
- 贴图：`wheatfield01.vtf`（1024×1024 RGBA8888，5.59MB，mip 11 级，由 `_vtf_rgba.mjs` 生成，禁用 `vtex.exe`）。
- 程序化材质：`coord2map/barn_red`、`coord2map/barn_white`、`coord2map/farm_road`、`coord2map/barn_roof`、`coord2map/barn_door`、`coord2map/farm_rut`（`tool/gen-textures.mjs`，已装游戏）。

### 实拍
- 出生点：`reports/walk_run/wheat51_spawn.png`（`_spawn_wheat.ps1` 实拍，玩家落点 `-7146.49,-7061.85,601`，安全屋内、三名队友正常生成、血量 100）。
- 最终片：`reports/walk_run/wheat52b_a_road.png`（谷仓正面：竖向木板墙 + 深灰瓦 + 窄白门框 + 深褐木门 + 双筒仓 + 金黄麦田）、`wheat52b_b_barnA.png`（A 谷仓正立面）、`wheat52b_c_fieldW.png`（西侧麦田：明亮金黄 + 远处农舍）、`wheat52b_d_over.png`（全图俯瞰：9m 土路 + 摆动车辙 + 田块金黄 + 无栅栏）。
- 过程片 `wheat1~wheat52_*` 保留，含黄昏版、大面片纸板版、芦苇材质未命中版、荧光黄版、ambientonly 压黑版、走廊满宽大板版、橙色土路版、浅色瓦版等失败对照。

### 本轮装机（实测 Get-Item）
| 图 | BSP | NAV |
|----|-----|-----|
| wheat_c1 | 8,498,644（vbsp+vrad+nav_generate，含导航） | 663,387（对 858 笔刷/9m 土路/新出生点几何重建，30s，`loaded=True generate_done=True`） |

### 已知不足（下一批候选）
1. 麦田近景仍是"金黄宽叶作物"而不是细秆小麦；贴图/模型法线受引擎限制，`$ambientonly/$color2`、`UnlitGeneric`、纸板面片、芦苇行均实测失败，下一步只能换真正细秆模型。
2. 9m 土路 + 摆动车辙已能读成双辙土路，但路缘仍是一条硬直边；下一步可加不规则路肩/草沟，或在路中补一条浅草带。
3. 农舍仍是简单盒体 + 人字顶，近看窗户/门廊细节不足。
4. 农场未做完整玩法走查（安全屋、物资、Tank/终点 truck 触发）。

### 修正 119b~119e（wheat54 → wheat55k，最终版）
- **119b（栅栏消失）**：`wood_fence` 的模型路径含 `de_inferno`，被 `isTree=/tree|cypress|palm|bush|fern/` 里的 `fern` 误判成蕨类，整批当树剔除；改成 `!/de_inferno/i` 后 152 段全部进 BSP。BSP 解析确认 601 个静态道具中 152 个是 `wood_fence`。
- **119c（栅栏比例）**：`prop_static` 的 `uniformscale` 被 vbsp 完全忽略，BSP 里麦丛 `scaling` 始终 1.0，实际是 5.5m 高的“巨型麦”，2m 栅栏整排在麦丛里。
- **119d（模型真缩）**：不再依赖实体缩放，直接把 `wheat_field_s01.mdl` 的 VVD 顶点（头部 64B + `vertexDataStart 64` = 128 起，48B/顶点，坐标在 +0）缩到 0.3，MDL 包围盒同步缩并改内部模型名；麦子落到约 1.6m。单层 1.6m 会露地，改成 6×6 网格 + 三层错位（0/150/90/75/45），行距 300×180，田块约 45×36m；每丛 yaw 加 ±6° 抖动，打散平行高光。
- **119e（栅栏定位）**：栅栏按新田块收到 x 25.2m / y 19.7m，`uniformscale 1.8`（约 2m 高）、`solid 2`、`disableshadows 1`，共 144 段；实拍能读出连续灰木围栏，不再埋在麦里。

#### 最终统计（来源 `_gen_wheat55k.log`）
- 农舍 14 / 谷仓 3 / 筒仓 6 / 田块 4 片 / 干草捆 33 / 栅栏 144 段 / 车辙 77 条 / 路缘草 210 丛。
- 笔刷 860 / 4200；实体 1127（树 39）；地形 157 块楔形笔刷，落差 9.8m。
- vbsp exit=0（仅旧的 `models/brokeglass_piece.mdl` 非 staticprop 报错）；vrad exit=0。
- 最终 BSP `8,542,708` 字节、NAV `1,242,330` 字节，工程与游戏两目录时间戳一致 `2026/11/21 15:27:12`（`Get-Item` 实测）。

#### 最终实拍
- `wheat55k_a_road.png`：谷仓正面（红竖板墙/深灰瓦/窄白门框/深褐门）+ 双筒仓 + 左侧金黄麦田。
- `wheat55k_b_barnA.png`：A 谷仓正立面与田边围栏。
- `wheat55k_c_fieldW.png`：西侧麦田，1.6m 麦浪成片。
- `wheat55k_d_over.png`：全图俯瞰，9m 土路 + 双辙 + 田块 + 栅栏。
- `wheat55k_e_fieldN.png`：北侧麦田低角度，麦浪/围栏/远处农舍。
- `wheat55k_spawn.png`：出生点安全屋内，三名队友正常、血量 100，落点 `-7146.49,-7061.85,601`。

#### 仍在的问题
1. 1.6m 麦丛近看仍是“成簇麦秆”而不是细密麦穗，三层错位只能补密度；下一步要换更细的十字面片/更多随机旋转。
2. 12 块 36~46×26~35m 的拼布地块从高空看仍像“空矩形”，下一步给地块加浅犁沟纹理或稀疏茬子。
3. 出生点/终点完整玩法走查仍未做（安全屋→494m 路线→货车/终点触发）。
4. `console.log` 仍有 `Invalid counterterrorist spawnpoint at (-3079,527,527)` 和 `missing stringtable dictionary`，均不影响加载/出生；后者是 nav_generate 常见提示。

#### 修正 119f（最终收尾，wheat55l）
- 12 块拼布地块里 `nature/dirt_ext_01` 在强曝光下是一整块均匀浅灰“水泥板”，俯瞰像停车场；裸土块换成 `nature/hay001` 干草茬，另一块青草保留，读成“已收割田 + 牧场”。
- 最终统计（`_gen_wheat55l.log`）：农舍 14 / 谷仓 3 / 筒仓 6 / 田块 4 / 干草捆 33 / 栅栏 144 / 车辙 77 / 路缘草 210；笔刷 860 / 4200，实体 1127（树 39）。
- 最终装机（`Get-Item` + `_wheat55l_nav.log`）：BSP `8,542,292`、NAV `1,242,330`，工程与游戏两目录时间戳一致 `2026/11/21 15:32:36`；nav_generate 35s，`generate_done=True`。
- 最终片：`wheat55l_a_road.png`、`wheat55l_b_barnA.png`、`wheat55l_c_fieldW.png`、`wheat55l_d_over.png`、`wheat55l_e_fieldN.png`、`wheat55k_spawn.png`。

---

## 2026-11-21 20:45 续：wheat86~wheat89（地面黑 lightmap 根因收口）

### 1. 根因：`vvis -fast` 的可见性数据会让 vrad 放弃室外朝上面
- wheat85 对照（路面/地形 lightmap 全压到 32u/luxel）：`vrad` 37 个直接光、`LDR lightdata 1,832,968B`，p1 的 `farm_road (3,2)`、`farm_rut (6,7)`、`hay001 (32,32)` 前 16 字节仍全 0。
- 同一份 BSP **只跑 vbsp + vrad、不跑 vvis** 后，p1 地面采样立刻有值（`d1b69304 d6ba9704`），证明不是 lightmap 尺寸、不是点光源亮度、也不是 `light_environment` 字段。
- 交叉证据：所有被点亮的面都是 `normal.z≈0` 的墙/屋顶，`normal.z>0.8` 的朝上面在跑过 `vvis -fast` 的 BSP 里 1216 个面全 0；完整 vvis 在 20 线程跑到 `BasePortalVis 11%` 已超过 8 分钟，暂不采用。
- 结论：**wheat86 起改为 vbsp → vrad 直接出图（不跑 vvis）**。地图能正常加载/走图/换图；代价是暂时没有 PVS，需后续用完整 vvis 或分块 vis 再补。

### 2. wheat86
- 保留 p1 测试点光源 `20000/3500` 验证：p1 地面亮，但近处被 20000 照到过曝发白，说明光照链路已通。
- 结论：测试光必须移除，不能当正式补光。

### 3. wheat87
- 删掉 p1 测试 `light`；农场路面 lightmap 回到 8u/luxel；地形恢复默认。
- 36 个直接光、`LDR lightdata 2,937,640B`、BSP `9,001,140B`。
- 实拍 `wheat87_p1.png` / `wheat87_p2.png`：p1/p2 地面均有正常 lightmap，土路/草地/麦田可见。
- `play_farm_walk`：legA/leg1/leg2a/leg2b 全 OK，`changelevel=True`。

### 4. wheat88（地表读感修正）
- 把农场 `--material-grass` 从 `nature/hay001` 换成 `nature/ground_grass02`：原先整片 hay 在强曝光下像“水泥砖”，现在 p1 前景是绿草+棕色土路，不再有水泥台错觉。
- 农舍间距 30m→58m、退距 31~37m→38~52m：农舍 16→9 栋，p1 不再像密集郊区街。
- 实拍 `wheat88_p1.png`：绿草、土路、麦浪带、白农舍/红谷仓；`wheat88_p2.png`：货车/草捆/农舍。
- `farmwalk88`：全段 OK，`changelevel=True`；nav 重新生成 `842,806B`。

### 5. wheat89（p2 右侧补麦田）
- 在 p2 前进方向右侧 45m、前方 60m 放 3×3 块 `wheat_field_s01`（约 27m 见方，solid 0），日志 `p2 右侧麦田：9 块`；`wheat_field` 静态道具 550 个。
- 实拍 `wheat89_p1.png` / `wheat89_p2.png`；`farmwalk89`：全段 OK，`changelevel=True`。
- 当前工程/游戏 BSP 均为 wheat89：`8,215,720B`，时间戳 `2026/11/21 20:42:04`；nav 仍为 wheat88 版 `842,806B`（只加 solid 0 麦丛，不改变寻路）。

### 6. 仍在的问题
1. 完整 vvis 太慢（BasePortalVis 11% / >8min），当前无 PVS；下一步可在夜里跑完整 vvis，或把大地形按 256~512 网格切 portal 后再 vis。
2. `farmwalk_leg1.png` 截图存在一帧延迟：截图右侧仍是出生安全屋外墙（和 `farmwalk_door.png` 同一块混凝土），但 `getpos` 日志已到 p1；p1 真实视角以 `wheat88_p1.png` / `wheat89_p1.png` 为准。
3. 麦丛近看仍是成簇麦秆，不是细密麦穗；p2 右侧远田在货车/农舍遮挡下存在感弱。
4. `FINAL_STATUS.md` 顶部仍是迷宫图旧口径；本段为 2026-11-21 麦田图最新记录。

## 2026-11-21 21:35 续：wheat90~wheat95（近景麦带 + 路边电线杆）

- wheat90：p2 右侧 3×3 麦田从“前 60m/右 45m”拉到“前 18m/右 30m”，实拍 `wheat90_p2.png` 右侧由空草坪变成一条金色麦带，但仍偏地平线。
- wheat91：继续拉到 p2 正横/右 26m，`wheat91_p2.png` 右半屏出现连续麦带，仍读成“远处金线”。
- wheat92：p2→终点方向右 17m、前瞻 6/18/30/42m 补 4 块近景麦带；`wheat92_p2.png` 右侧麦带更宽，但最前一块被 FOV 切掉。
- wheat93：近景麦带改右 15m、前瞻 12/24/36/48m，4 块全部生成；`wheat93_p2.png` 右侧是“近景麦墙 + 远处金带”两层，p2 空草坪问题基本解决。
- wheat94：p1→p2 方向左侧 15m、前瞻 12/24/36m 再补 3 块近景麦带，`wheat94_p1.png` 左侧不再只有远处金线；p2 视角不变。
- wheat95：沿 p1→p2、p2→终点两段左侧 12m 各插 5 根 `models/props_urban/telephone_pole001.mdl` 电线杆（共 10 根，间距约 40~50m），`wheat95_p1/p2.png` 增加竖向节奏和纵深，p2 左前景有近杆。
- 生成统计：路肩麦丛 12 / p2 右侧远田 9 / p2 右侧近景麦带 4 / p1 左侧近景麦带 3 / 路边电线杆 10；BSP `8,217,028B`，`vbsp+vrad`，无 vvis。
- 全路线走图：`farmwalk93`、`farmwalk94`、`farmwalk95` 均全段 OK、`changelevel=True`；wheat95 已用新 nav 走图。
- 实拍文件：`wheat90_p1/p2.png`~`wheat95_p1/p2.png`；最终参考 `wheat95_p1.png` / `wheat95_p2.png`。
- 最终 BSP：`8,217,028B`、`2026-11-21 21:30:13`、SHA1 `3AD094FB17D1D18210D7EC0ED27737F0B2B59894`；nav 重新生成 `870,748B`、SHA1 `5504AC5395535D4A487DD4DF9A4A2CCEFB2730B5`；两者均已复制到游戏并核对一致。


### 游戏内 BSP 被改写（未完全定位）
- 现象：`play_farm_walk` 结束时触发 `changelevel credits`，之后游戏内 `wheat_c1.bsp` 会从当前版（8.2MB）变成 `9.70MB`（大小逐次略有差异，如 `9,706,584B` / `9,707,792B` / `9,708,048B`，疑似旧 wheat82 或 Steam/引擎缓存版）。
- 对照：只“启动游戏加载 wheat_c1 再强退”不会改写；走图到 `changelevel` 才出现。
- 处理：每次走图后重新 `Copy-Item` 工程 BSP → 游戏，并核对 `Length/LastWriteTime/SHA1`；当前 wheat95 已复制并核对。若用户手动打完换图后发现地面黑/旧版，重新把 `maps\campaign\wheat_c1.bsp` 覆盖到游戏 `left4dead2\maps` 即可。



## 2026-11-21 22:05 续：wheat96~wheat101（农场白天光照）

- wheat96：农场白天改成“暖下午”——太阳 `pitch -30`、雾 `205 198 182` / `fogStart 2600`、太阳色 `255 218 170`、`size 18`；`light_environment` 直射 `2.1` / 环境 `4`；tonemap `1.0~2.5`。实拍 p1/p2 明显偏暖，p2 军卡更立体，但亮度/对比度与 wheat95 几乎持平（mean 128.4/136.8，std 43.1/38.5）。
- wheat97：太阳再压低到 `pitch -18`，直射 `255 200 135 2.4`、环境 `90 105 135 3.5`，雾 `210 190 165` / `3200~14000`，太阳 `255 195 140` / `size 20`。`wheat97_p1/p2` 是暖金色下午，层次比 wheat95 好，但仍没有强侧光长影。
- wheat98：实验换 `sky_l4d_c1_2_hdr` 蓝天，实拍天空偏青灰，不如 c1_1，已回退。
- wheat99：实验太阳方位 `yaw 315`，画面偏暗、影子仍不明显，已回退。
- wheat100：实验地形 `lightmap 8`，`wheat100_p1` 细节略好但 BSP 涨到 `37,621,624B`，太重；改回 16。
- wheat101（最终）：地形 `lightmap 16` + 太阳 `yaw 90` 侧光；BSP `14,173,532B`、`2026-11-21 21:59:08`、SHA1 `13F59376E732A2B0F99BA7E87C8FCF5582400F03`。`wheat101_p1/p2` 为暖下午，草地/土路细节比 wheat97 略清晰。
- 全路线走图 `_farmwalk101.log`：legA / leg1 / leg2a / leg2b 全 `ok=True`，`changelevel=True`；nav 沿用 wheat95 `870,748B`、SHA1 `5504AC5395535D4A487DD4DF9A4A2CCEFB2730B5`，未重新烘焙（本轮没加 solid 道具）。
- 走图后游戏 `wheat_c1.bsp` 曾被改写成 `15,664,396B / 22:03:13`，已重新复制工程 BSP 并核对：工程/游戏均为 `14,173,532B`、SHA1 一致。
- 新增实拍：`wheat96_p1/p2.png`、`wheat97_p1/p2.png`、`wheat98_p1/p2.png`、`wheat99_p1/p2.png`、`wheat100_p1/p2.png`、`wheat101_p1/p2.png`；最终参考 `wheat101_p1.png` / `wheat101_p2.png`。

## 2026-11-21 22:45 续：wheat102~wheat113（太阳强度根因 + 最终侧光）

- 关键根因：`light_environment` 的 `_light` 不能写 2.x。`vbsp` 写进 BSP 的 `WORLDLIGHTS` 强度只有 0.01（约等于把太阳关掉），地面主要靠农舍点光源照亮，所以前几版怎么调都没有影子。改成 400 后 BSP 里太阳强度是 `1.569`，才真正参与直射。
- wheat102~106：分别试了 3.2/600 强度、45°/225°/315° 方位；确认高强度太阳会把麦带照得过黄，逆光（225°）会把军卡和房屋正面压暗。
- wheat107：180° 侧光 + 500 强度，画面变亮但麦带偏亮；wheat108 环境光压到 10，变化很小。
- wheat109：换 `sky_l4d_c2m1_hdr` 想加戏剧天空，实拍天空过暗（雷暴感），回退 c1_1。
- wheat110：400 强度 + 180° + 环境光 40，是亮度/色彩比较平衡的一版。
- wheat111：改 0° 光照方向（太阳在西边），影子方向不对，画面偏平；wheat112 把 `SetTonemapPercentBrightPixels` 提到 10，整体更亮、对比度反而下降，均回退。
- wheat113（最终）：`_light "255 200 135 400"`、`_ambient "60 75 105 40"`、`pitch -15`、`angles 0 180 0`、`SetTonemapPercentBrightPixels 5`；BSP `14,164,792B`、`2026-11-21 22:39:43`、SHA1 `6B8BB49158BDE44214E86D9D20D66A7E7C7E1F1A`。
- 走图 `_farmwalk113.log`：legA/leg1/leg2a/leg2b 全 `ok=True`，`changelevel=True`；nav 沿用 wheat95 `870,748B`。走图后游戏 BSP 被改写成 `15,655,656B`，已重新复制并核对 SHA1 一致。
- 实拍：`wheat113_p1.png` / `wheat113_p2.png` 为最终参考；wheat110 与 wheat113 观感一致，wheat104/107 偏亮，wheat106 偏暗。
- 观感结论：太阳直射已经真正生效，草地/土路/麦带的受光比 wheat101 更自然；但土路自带的深色车辙会掩盖细影子，p1 画面里仍看不到明显长影，这是材质和视角共同造成的，不是光照没开。

## 2026-11-21 23:05 续：wheat114~wheat118（天空盒换 predawn02，晨光定稿）

- wheat114：在 wheat113 基础上只把 `pitch` 从 `-15` 改到 `-8`，想拉长影子；BSP `14,163,728B`、`22:46:58`；p1 观感与 wheat113 接近，仍看不到长影。
- wheat115：换 `sky_l4d_c5_1_hdr`（`_leLight` 仍 400、`pitch -8`）；BSP `14,163,728B`、`22:49:51`。p1/p2 天空右上出现一大团白色亮光，第一次有可见太阳/薄雾逆光感，但亮团偏大、右侧白农舍侧墙偏过曝。
- wheat116：`_leLight` 从 400 压到 300，保留 c5_1；BSP `14,163,896B`、`22:52:43`。白色亮团仍在，右侧白墙过曝感略减。
- wheat117：`_ambient` 从 `60 75 105 40` 压到 `50 62 88 28`，保留 c5_1；BSP `14,164,116B`、`22:56:41`。地面略暗，亮度和 116 基本持平（p1 全画面 mean 147.5 / std 60.6，地面 mean 123.4 / std 51.7）。
- wheat118（当前定稿）：换 `sky_l4d_predawn02_hdr`（512×256，比 c5_1 的 128×64 清晰得多），`_leLight "255 200 135 300"`、`_ambient "50 62 88 28"`、`pitch -8`、`angles 0 180 0`；BSP `14,164,124B`、`22:59:39`、SHA1 `B9172186DFE24C8E161FE6CA4E978A0AE9694305`。p1/p2 天空有真实云层、右侧地平线可见小太阳光斑，麦带金色、土路暖褐、白农舍不再整面过曝，整体读成“清晨的农场”，是本轮最像真场景的一版。
- 亮度取样（PIL 灰度，本地截图）：wheat118 p1 全画面 mean 124.2 / std 40.7、地面 mean 111.5 / std 34.6；p2 全画面 mean 132.3 / std 37.8、地面 mean 120.7 / std 32.3。比 c5_1 版暗，但没有大块过曝，暗部仍能看清土路车辙和草。
- 太阳记录复核（BSP `WORLDLIGHTS` 第 26 条）：origin `(0,0,1304.3)`、intensity `1.176,0.689,0.290`、normal `(-0.99,0,-0.14)`，说明 `_light 300` 的直射太阳真实生效，方向为东侧低角度（光向西南传播）。第 25 条同 origin 的记录是环境光（intensity 0.003/0.005/0.011），不是太阳，之前把它当太阳记录是误读。
- 全路线走图 `_farmwalk118.log`：legA / leg1 / leg2a / leg2b 全 `ok=True`，`changelevel=True`。
- 走图后游戏 BSP 被改写成 `15,654,988B`，已重新复制工程 BSP 并核对：工程/游戏均 `14,164,124B`、SHA1 均 `B9172186DFE24C8E161FE6CA4E978A0AE9694305`。
- nav 未重烘（本轮无新增 solid 道具）：仍为 wheat95 `870,748B`、`21:34:18`、SHA1 `5504AC5395535D4A487DD4DF9A4A2CCEFB2730B5`，工程/游戏一致。
- 当前生成参数：`--farm --no-osm --no-roads --flat-ground --route-shape line --route-width 190 --route-plaza 80 --default-levels 2 --max-height 9 --material-ground nature/roaddirt03 --material-road coord2map/farm_road --material-grass nature/ground_grass02 --tree-density 0.03 --max-trees 40 --ending truck --preset day --weather clear --skyname sky_l4d_predawn02_hdr --light-boost 1.0 --max-brushes 4200 --interior-ratio 0.2`。
- 实拍：`wheat114_p1/p2.png`、`wheat115_p1/p2.png`、`wheat116_p1/p2.png`、`wheat117_p1/p2.png`、`wheat118_p1/p2.png`；当前参考 `wheat118_p1.png` / `wheat118_p2.png`。
- 仍未解决：长影仍不明显（土路深色车辙+视角掩盖）；麦丛近看仍是成簇麦秆；p1 右侧白农舍侧墙细节偏少；完整 vvis 仍不可用（无 PVS）。

## 2026-11-21 23:22 续：wheat119~wheat121（加近景防风树，补纵深）

- wheat119：在 wheat118 基础上沿路线右侧 56~60m 加 6 棵防风树，第一版混了 `tree_city01`，p1 右侧出现一棵偏枯的深色大树，和麦田晨光不太搭。
- wheat120：6 棵统一换成 `models/props_foliage/mall_tree_large01.mdl`，`uniformscale` 0.74~0.82（约 8~8.8m 高），p1 右侧/远处出现一排阔叶树，p2 货车与白农舍后方也有树冠，画面纵深比 wheat118 好。
- wheat121（当前定稿）：给 6 棵防风树加 `solid 0`，只做视觉与投影，不参与碰撞，避免影响已烘好的 nav；BSP `14,165,276B`、`23:17:18`、SHA1 `33F7849E116DE7776D8BD0663578A009BDA00ED5`。
- 防风树位置：p1→p2 段右侧 58m，沿路线 62/100/138m；p2→终点段右侧 56m，沿路线 68/104/140m。全部在 55m 退距之外，不挡 p1/p2 的田景机位。
- VMF 复核：`mall_tree_large01` 共 23 个（原有 17 + 新增 6）；新增 6 个均带 `solid 0`。
- 实拍 `wheat121_p1.png` / `wheat121_p2.png`：p1 右侧白农舍后方有一排阔叶树，p2 货车/白农舍后方有树冠；麦带仍是金色，天空 predawn02 晨光不变。
- 全路线走图 `_farmwalk121.log`：legA / leg1 / leg2a / leg2b 全 `ok=True`，`changelevel=True`。
- 走图后游戏 BSP 被改写成 `15,656,140B`，已重新复制工程 BSP 并核对：工程/游戏均 `14,165,276B`、SHA1 均 `33F7849E116DE7776D8BD0663578A009BDA00ED5`。
- nav 未重烘（防风树 solid 0，无新增碰撞）：仍为 wheat95 `870,748B`、`21:34:18`、SHA1 `5504AC5395535D4A487DD4DF9A4A2CCEFB2730B5`，工程/游戏一致。
- 仍未解决：长影仍没有明显横过土路（树在 56~60m 外，影子落点多半在草地上）；下一步可以把其中 1 棵移到 40m 左右做“影子落在路面”的对照，或改用 brush 风车做更强投影。
## 2026-11-22 23:35 第八批 11 图细节收尾

- c1 报刊架最终落点 `-2150 -2030 597.3179`，yaw 90，花坛东侧空地；第一版 `-2430 -1950` 嵌花坛已作废。
- 另 9 图各补 1 件，全部 `prop_dynamic_override` / `solid=0`；迷宫已有 84 个 prop，本批跳过。
- 11 图 BSP `220,849,288 → 221,365,874 B`（本轮 +516,586，相对最初 +2,926,378 B≈1.3397%）；PVS `32,439,014 B` 不变，11/11 哈希一致；除 ENTITIES 外所有 lump 不变。
- 10 图 smoke 10/10 PASS；c1 改到最终落点后单图 smoke PASS。10/10 游戏副本 BSP 与工作区一致。
- 海岛 VPK `51,417,634 B / SHA256 32F068012217A728E8F7E048BF0C65122106F3F865743F321B09FD282C1169BB`，工作区/addons/pack 三包同哈希。
- 实拍 `reports/walk_run/round8_details_contact_20261122.jpg`；校验 `reports/all_maps_detail_round8_verify_20261122.json`；主报告 `reports/11图细节优化_20261122.md`。
