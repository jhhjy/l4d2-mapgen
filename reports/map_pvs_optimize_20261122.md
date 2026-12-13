# 全部定稿地图 PVS 优化记录（2026-11-22）

## 结论

- **十张主图 + 农场单图 `wheat_c1`，共 11/11 已写入 PVS**；统一审计 `maps=11`、`pvs_positive=11`。
- 十张主图全部完成进图回归：日志均出现 `Map: <地图名>`，无 `Host_Error` / `Engine Error` / `Map ... not found`。
- 农场 `wheat_c1` 最终采用**原始 BSP + 原始 `.prt` 只跑 `vvis -fast`**：不改几何、不重烘光照、不动 nav；安全屋、麦田 p1、救援货车实拍与原图一致，全路线走图到 `changelevel=True`。
- 城市 / 地铁 / 迷宫 / 海岛 / 农场的新 BSP 均已同步到游戏 `left4dead2/maps`；`metro_c1` 与 `wheat_c1` 的旧图都单独备份。
- 11 张工作区 BSP 与游戏副本已逐张核对，**Length / SHA1 全部一致**；完整 SHA1 见 `reports/map_copy_verify_20261122.json` 与下方审计 JSON。
- **城市 c1/c2 实拍补齐到 5/5**：旧废片定位为测试脚本 `noclip` 反复 toggle，不是地图实体；c1/c2 各 5 张全部 1280×720，`setpos` 回读落点与绑定坐标一致，清单 `reports/walk_run/city_view_manifest_20261122.json`，十图对照 `reports/walk_run/city_c1c2_5shot_20261122.jpg`。
- **c1 主广场补两台废弃车**：`prop_dynamic`、`solid=0`，BSP 28,496,756→28,497,177 B（+421 B），PVS 2,800,509 B 不变，实体 352→354；VMF 已同步，45 秒 smoke PASS，11 图 MISMATCH 0。详见下方 16:52 小节。
- 海岛三关已重新写入新 PVS 并重建 `island_campaign.vpk`，新 VPK 已安装到 addons。
- 农场反编译后重编的试验版本**可以进图，但安全屋黑场**，已判定不可用、未装机；错误 BSP 保留为反例。
- **完整 `vvis`（非 `-fast`）试点不可行**：`wheat_c1` 1643 clusters 在 `BasePortalVis` 第 10 轮之后约 7 分钟无进展，进程已停止；正式 BSP 未替换。
- **生成流水线已改为默认自动补 PVS**：`build_campaign.ps1` 与 `compile-fast.ps1` 都在 `vbsp` 后自动跑 `vvis -fast`，新生成地图不再天然缺可见性数据；需要旧行为时用 `-SkipVis`。
- **生成流水线完整回归通过**：海岛三关 `vbsp → vvis -fast → vrad` 全流程跑通，最终 PVS 与定稿一致；探针隔离未装机。
- **城市三图 farz 已两段收口**：`11000/8120/8120 → 5800 → 4800`（`fogend=3800 + 1000`），按 4800 重算 PVS。相对原始 11000/8120/8120，PVS 合计减少 **1,262,918 B**，可见率从 95.5% / 94.3% / 92.8% 降到 **70.3% / 67.8% / 61.6%**；相对 5800，PVS 再少 **585,495 B**（BSP 再少 585,496 B）。三图 smoke 全 PASS；c3 同机位 4800/5800 实拍一致，远景仍由雾收口。
- **海岛三图 farz 收口**：c1/c2 `9000→8000`、c3 `8000→6800`；只原地替换 BSP 实体键，BSP 字节数不变，PVS 保持 1,015,379 / 955,663 / 604,206 B；VPK 已重打装机，三图 smoke 全 PASS。
- **审计新增 farz 护栏**：`audit_maps.py` 增加 `farz/雾终` 列，`farz > fogend + 2500` 标风险；当前 11 图都满足 `farz >= fogend`。正式图现状：城市 `+1000`、海岛 `+1000/+800`、地铁/农场也已用**只改实体键**的方式收到 `+1000`（不跑 vvis，PVS/BSP 字节数/nav 全部不变）。生成器 `coord2map.mjs` 默认已从 `+2000` 改为 `+1000`，避免以后 `build_campaign -Force` 把城市又拉回 5800。
- **海岛 c3 灯塔终局定位到静态死链并已修复装机**：`FinaleRelay.StartDisabled=1`，而 `FinaleTrigger` 发 `Trigger`；按 Valve `logic_relay` 文档 disabled 时 `Trigger` 被忽略。已把 `StartDisabled` 改为 `0`，同步 VMF/BSP/VPK，并把 `build_campaign.ps1` 会使用的 `island_c3_spawnfinal.vmf` 模板一并改掉；c3 smoke、VPK-only、c1→c2→c3 串关和官方 c3 终局都通过，出现 `Going to intermission...`。

- **2026-11-22 18:03 11 图纯视觉细节批量落地**：11/11 张图共新增 **15 个** `prop_dynamic` 小道具/废弃车，只追加 `ENTITIES` 文本，不跑 `vbsp/vvis/vrad`；11 张 PVS 哈希逐张前后一致，几何/碰撞/nav 未动。BSP 合计 `218,439,496 → 219,003,501 B`（+564,005 B，全部来自完整 ENTITIES 文本追加）；11 图 smoke 全 PASS，工作区与游戏副本 11/11 SHA1 一致。海岛 VPK 已重打并安装。明细见 `reports/11图细节优化_20261122.md` 与 `reports/all_maps_details_audit_20261122.json`。

- **2026-11-22 18:40 第二轮 5 个补点 + 迷宫纸箱修复**：c2/c3 各补 `dumpster_2`、迷宫补 `cardboard_box04` ×2、海岛 c3 补 `tire001`。`cardboard_box04` 是 `prop_physics` 专用模型，普通 `prop_dynamic` 会自移除，已改 `prop_dynamic_override`。11 图 BSP 合计 **219,253,332 B**（较第一轮 +249,831 B，较优化前 +813,836 B，约 0.373%）；PVS 合计 **32,439,014 B** 不变；第二轮 4 图 PVS 哈希一致，smoke 4/4 PASS，迷宫修正后复跑 PASS，海岛 VPK 重打后 c3 再 PASS；4 图工作区/游戏副本 SHA1 一致。明细见 `reports/all_maps_details_round2_install_20261122.json`、`reports/all_maps_details_final_20261122.json`、`reports/walk_run/round2_details_contact_20261122.jpg`。

## 逐图数据

| 地图 | 优化前 BSP | 优化后 BSP | PVS 字节 | 光照字节 | 进图 |
|---|---:|---:|---:|---:|---|
| skyscraper_c1 | 25,696,232 | 28,497,177 | 2,800,509 | 9,421,304 | PASS |
| skyscraper_c2 | 29,399,117 | 33,193,808 | 3,794,675 | 10,869,192 | PASS |
| skyscraper_c3 | 31,138,343 | 35,039,648 | 3,901,285 | 11,595,808 | PASS |
| metro_c1 | 11,363,331 | **15,714,464** | **4,359,469** | 2,484,208 | PASS |
| metro_c2 | 15,985,995 | 22,738,436 | 6,752,419 | 2,973,256 | PASS |
| metro_c3 | 16,344,737 | 21,782,968 | 5,438,216 | 3,195,420 | PASS |
| maze_alone | 19,986,569 | 22,121,916 | 2,135,328 | 7,396,976 | PASS |
| island_c1 | 6,071,008 | 7,086,388 | 1,015,379 | 3,048,352 | PASS |
| island_c2 | 6,381,212 | 7,336,876 | 955,663 | 3,460,688 | PASS |
| island_c3 | 9,476,480 | 10,080,671 | 604,206 | 3,141,548 | PASS |
| wheat_c1 | 14,165,276 | **14,847,144** | **681,865** | 5,711,740 | PASS |

数据来源：`reports/map_audit_20261122.json`（11 图 BSP / PVS / 光照）、`reports/walk_run/vis_fast_20261122.log`（前九张耗时与前后体积）、`reports/walk_run/smoke_pvs_11maps.log`（11 图进图结果）、`maps/campaign/_wheat_opt/wheat_vvis/wheat_c1.vvis.log`（wheat PVS）。

## PVS 实际裁剪效果（2026-11-22 补测）

只检查“有没有 PVS”不够：PVS 可能很大，但每簇仍看见几乎全部簇。用 `tool/pvs_stats.py` 读取 BSP 的 VISIBILITY lump，统计每簇平均可见簇数：

| 地图 | clusters | 平均可见簇 | 可见率 | 最小/最大 | PVS 字节 |
|---|---:|---:|---:|---:|---:|
| skyscraper_c1 | 3490 | 2453.5 | **70.3%** | 0.6 / 96.5% | 2,800,509 |
| skyscraper_c2 | 4099 | 2778.1 | **67.8%** | 0.1 / 97.5% | 3,794,675 |
| skyscraper_c3 | 4230 | 2604.9 | **61.6%** | 12.3 / 98.3% | 3,901,285 |
| metro_c1 | 4355 | 2504.3 | **57.5%** | 0.4 / 88.9% | 4,359,469 |
| metro_c2 | 5862 | 3298.7 | **56.3%** | 0.2 / 78.3% | 6,752,419 |
| metro_c3 | 6105 | 2121.1 | **34.7%** | 0.2 / 60.0% | 5,438,216 |
| maze_alone | 2944 | 2174.7 | **73.9%** | 2.0 / 97.7% | 2,135,328 |
| island_c1 | 2017 | 1800.3 | **89.3%** | 5.6 / 99.9% | 1,015,379 |
| island_c2 | 1947 | 1745.7 | **89.7%** | 4.1 / 99.8% | 955,663 |
| island_c3 | 1541 | 1408.7 | **91.4%** | 2.5 / 99.9% | 604,206 |
| wheat_c1 | 1643 | 1537.0 | **93.5%** | 2.1 / 99.9% | 681,865 |

数据来源：`reports/pvs_visibility_stats_20261122.json`（由 `tool/pvs_stats.py` 生成）。

结论：

- **地铁三图是真正受益的**：c3 只保留 34.7% 的簇可见，c1/c2 约 56%–58%，PVS 确实在做遮挡裁剪。
- **城市三图经 farz 4800 重算后已明显下降**：c1/c2/c3 为 **70.3% / 67.8% / 61.6%**，不再是 92%–95% 的全可见近似；相对 5800 又降约 11 个百分点，但离“真正强裁剪”仍有距离。
- **海岛三图、迷宫、`wheat_c1` 的 `-fast` PVS 仍基本是“全可见”近似**：89%–94% 的簇互相可见；它保证了不出裁切黑洞，但渲染裁剪收益有限，主要代价是 BSP 增大。
- 这解释了为什么完整 `vvis` 仍有价值：如果要让室外图的 PVS 真正裁掉远景，必须跑完整 `PortalFlow`；但完整 `vvis` 在当前机器上 1643 clusters 都超过 7 分钟，11 图批量不现实。
- 下一步若要继续压室外图渲染，优先考虑 **areaportal / occluder / 远景裁切**，而不是继续加 `-fast` PVS。

## 城市三图 farz 优化（2026-11-22）

城市三图的雾在 `fogend=3800` 时已接近不透明，但 `env_fog_controller.farz` 仍留着旧值：c1 `11000`、c2/c3 `8120`，等于把远景渲染到雾外很远。按生成器自己的公式 `farz = fogend + 2000` 统一改为 **5800**，再用 `vvis -fast` 以新 `farz` 为 vis 半径重算 PVS；不改几何、光照、nav：

| 地图 | farz 前→后 | PVS 前 | PVS 后 | 减少 | 可见率 前→后 | BSP 前→后 |
|---|---:|---:|---:|---:|---:|---:|
| skyscraper_c1 | 11000→5800 | 3,068,883 | 2,938,926 | **-129,957（-4.2%）** | 95.5%→**81.7%** | 28,765,132→**28,635,172** |
| skyscraper_c2 | 8120→5800 | 4,214,451 | 4,008,825 | **-205,626（-4.9%）** | 94.3%→**79.3%** | 33,613,584→**33,407,960** |
| skyscraper_c3 | 8120→5800 | 4,476,053 | 4,134,213 | **-341,840（-7.6%）** | 92.8%→**72.8%** | 35,614,416→**35,272,576** |

- 三图 PVS 合计减少 **677,423 B**，BSP 合计减少同量；可见率下降 13.8–20.0 个百分点。
- `vvis` 日志明确记录 `max farz in all env_fog_controller entities: 5800.000000 (used for radial vis)`，说明 PVS 是按新远裁距离重算的，不是只改实体键。
- 备份：`maps/campaign/_farz_opt/<map>.original.bsp`、`<map>.vmf.original`；游戏侧 `left4dead2/maps/<map>.bsp.bak-20261122-farz`。
- 三张 VMF 的 `env_fog_controller.farz` 也同步为 5800，避免以后从 VMF 重编又回到 11000/8120。
- 回滚：把上述任一 `.original.bsp` 复制回工作区与游戏 maps 即可；PVS 会回到优化前版本。
- 进图 smoke：`reports/walk_run/smoke_farz_city3.log`（c1/c2/c3 三行，预期 PASS）。
- 街景实拍（c3，farz 5800 新版）：`reports/walk_run/farz5800_a_street.png`（路线第一段，顺街看）、`farz5800_b_bags.png`（第二段横街，朝西看）、`farz5800_c_pole.png`（第三段临街，朝西南）。三张里远景都由楼体/雾自然收口，没有出现雾外硬裁黑边。`farz5800_d_air.png` / `farz5800_e_car.png` 因 `noclip` 每条 bind 都 toggle，玩家在第四/第五机位死亡，不作为验收图。

### 城市 farz 再收到 4800（`fogend+1000`，2026-11-22 15:45）

5800 已验证安全，但 `fogend=3800` 时仍留了 2000 的雾外余量。本轮按 `farz = fogend + 1000` 再收到 **4800**，用副本重跑 `vvis -fast`，确认收益后才装机：

| 地图 | farz 5800→4800 | PVS 5800 | PVS 4800 | 减少 | 可见率 5800→4800 | BSP 5800→4800 | SHA1（4800） |
|---|---:|---:|---:|---:|---:|---:|---|
| skyscraper_c1 | 5800→4800 | 2,938,926 | 2,800,509 | **-138,417** | 81.7%→**70.3%** | 28,635,172→**28,496,756** | `AADDC1C045CFB767662A3C2A863FDECF535AEE8E` |
| skyscraper_c2 | 5800→4800 | 4,008,825 | 3,794,675 | **-214,150** | 79.3%→**67.8%** | 33,407,960→**33,193,808** | `07CF2324EFC3686785DC65306AFC8869E8995171` |
| skyscraper_c3 | 5800→4800 | 4,134,213 | 3,901,285 | **-232,928** | 72.8%→**61.6%** | 35,272,576→**35,039,648** | `849BE0632824A1B04D0910F9439A58107A78DF9B` |

> 注：c1 这行是**加车前**的 4800 基准。16:52 加两台视觉车后 BSP 为 **28,497,177 B**、SHA1 为 **`C45553AC4C3B54829809D15ECEECEA24D60EED79`**，PVS 仍 2,800,509 B，见下节。

- 三图 PVS 合计再少 **585,495 B**，BSP 合计再少 **585,496 B**；相对原始 11000/8120/8120，PVS 合计少 **1,262,918 B**。
- `vvis` 日志明确记录 `max farz in all env_fog_controller entities: 4800.000000 (used for radial vis)`，PVS 是按 4800 重算的。
- 进图 smoke：`reports/walk_run/smoke_city_farz4800_20261122.log`，`skyscraper_c1/c2/c3` 三行全 **PASS**。
- 视觉复核：c3 同机位 `city3_farz4800_a_street.png` 与 5800 的 `city3_benchfinal_a_street.png` 画面一致，`b_bags` / `c_pole` 也没有黑边或雾外硬切。**2026-11-22 16:22 补拍后 c1/c2 都已补齐 5/5 有效街景**：c1 为 `city1_fix204_a_street/b_bags/c_pole/d_air/e_car`，c2 为 `city2_fix205_a_street/b_bags/c_pole/d_air/e_car`，10 张全部 1280×720，`setpos` 回读落点与绑定坐标一致；原 c1 `b_bags/c_pole` 与 c2 `d_air` 的死亡废片已定位为 `_campaign_view.ps1` 每条 bind 反复 toggle `noclip`，不是地图实体问题。清单 `reports/walk_run/city_view_manifest_20261122.json`（16:52 后已更新为 c1 加车版 + c2 共 10 张）。
- VMF 三张 `env_fog_controller.farz` 已同步为 4800；备份 `maps/campaign/_farz1000_city_install_backup_20261122/<map>.before-farz4800.vmf` 与 `<map>.original5800.bsp`；游戏侧备份 `left4dead2/maps/<map>.bsp.bak-20261122-farz4800`。
- 持久化：`tool/coord2map.mjs` 与 `coord2map.base.mjs` 的默认 `farz` 从 `fogEnd + 2000` 改为 `fogEnd + 1000`，并已通过 `node --check`；以后 `build_campaign -Force` 重新生成城市时不会再回到 5800。
- 地铁/农场试算结论：metro c1 完全无变化，metro c2 只少 4,117 B，metro c3 反而多 32 B；wheat 只少 4,785 B（约 0.03%）。**PVS 重算版不装机**；随后改用“只改 BSP 实体键”的 farz 收口，见下节。试算数据在 `reports/farz1000_metro_wheat_compare_20261122.json`。

### 城市 c1 主广场街面密度：两台废弃车（2026-11-22 16:52）

c1 原本有 5 台车，但都在地图外缘，主广场中景仍空。新增两台 **纯视觉** `prop_dynamic`，`solid=0`，不挡路线、不改碰撞几何、不改 PVS：

| 车辆 | targetname | 模型 | origin | angles |
|---|---|---|---|---|
| 废弃出租车 | `c1_abandoned_taxi` | `models/props_vehicles/taxi_city.mdl` | `-1900 -1900 579` | `0 58 0` |
| 废弃掀背车 | `c1_abandoned_hatch` | `models/props_vehicles/cara_82hatchback.mdl` | `2000 1800 595` | `0 260 0` |

- BSP：28,496,756→**28,497,177 B**（+421 B）；ENTITIES lump 54,264→54,701 B（+437 B）；实体 352→**354**。
- PVS：**2,800,509 B 完全不变**；除 ENTITIES 外，其余有数据的 lump SHA1 全部一致。
- SHA1：`AADDC1C045CFB767662A3C2A863FDECF535AEE8E`→**`C45553AC4C3B54829809D15ECEECEA24D60EED79`**。
- VMF：921→923 实体，`skyscraper_c1.vmf` 已同步；以后 `vbsp` 重编不会丢。
- 备份：`_city_car_install_backup_20261122/skyscraper_c1.before-cars.bsp`、`skyscraper_c1.before-cars.vmf`；游戏侧 `skyscraper_c1.bsp.bak-20261122-cars`。
- 验证：45 秒 smoke `reports/walk_run/smoke_city_c1_cars_20261122.log` **PASS**；11 图副本校验 `MISMATCH 0`；实拍 `city1_cars_final_a_street/b_bags/c_pole/d_air/e_car.png`（5 张已逐张目视，均无埋地/悬浮/穿插），前后对比 `city1_cars_before_after_20261122.jpg`。

### 地铁/农场 farz 实体键收口（`fogend+1000`，2026-11-22 16:05）

既然 PVS 重算收益过小，就不碰 `VISIBILITY` lump；只把 BSP entity lump 内的 `"farz"` 同长度替换，PVS、BSP 字节数、nav 头长度全部保持不变：

| 地图 | farz 前→后 | BSP 字节 | PVS 字节 | SHA1（farz 后） | smoke |
|---|---:|---:|---:|---|---|
| metro_c1 | 16000→**15000** | 15,714,464（不变） | 4,359,469（不变） | `8C46409EEB934AC4F48603902F8DD6CCCB38DA90` | PASS |
| metro_c2 | 11520→**10520** | 22,738,436（不变） | 6,752,419（不变） | `610EFFF958AA8AF97504DCC8D8E1AA61426CE97D` | PASS |
| metro_c3 | 11520→**10520** | 21,782,968（不变） | 5,438,216（不变） | `EBA7D16D22FE733145991D590D737D5F2ED8CC60` | PASS |
| wheat_c1 | 16000→**15000** | 14,847,144（不变） | 681,865（不变） | `9ACCB77F35879D14898AA7C18BFBB78A5C7B9943` | PASS |

- 四张 VMF 的 `env_fog_controller.farz` 已同步（`wheat_c1.vmf` 在生成器源目录 `C:\Users\<user>\Documents\agent-workspace\maps\campaign`）。
- 备份：`maps/campaign/_farz1000_metro_wheat_install_backup_20261122/<map>.before-farz*.vmf` 与 `<map>.original-farz*.bsp`；游戏侧 `*.bsp.bak-20261122-farz-entity`。
- 进图 smoke：`reports/walk_run/smoke_farz_metrowheat_20261122.log`，四行全 PASS。
- 工作区/游戏 SHA1：`reports/map_copy_verify_20261122.json`，11 图 MISMATCH 0。
- 收益口径：PVS 不变，削减的是运行时 farz 远裁；`farz` 仍比 `fogend` 多 1000，不会在雾未收口时硬切。`(●'◡'●)`

### 城市 c3 固定机位 FPS A/B/A 实测（2026-11-22）

用 `tool/_fps_probe.ps1` 在 c3 第二段横街固定机位（`setpos 900 2380 540; setang -4 265 0`）测 `cl_showfps`，分辨率 2560×1440，`fps_max 0`；游戏内只传送、不调用 `screenshot`，改用桌面截屏连拍 3 张，避免截图卡顿污染读数。每次运行热机 8 秒，样本间隔 3 秒：

| 版本 / 状态 | 三次读数 | 中位数 |
|---|---:|---:|
| 新版 farz 5800，冷启动 | 291 / 337 / 275 | **291** |
| 旧版 farz 8120，热态第一次 | 399 / 356 / 313 | **356** |
| 新版 farz 5800，热态 | 464 / 397 / 437 | **437** |
| 旧版 farz 8120，热态第二次 | 479 / 367 / 463 | **463** |

- 冷启动样本受着色器/材质缓存影响明显（新版冷 291，热 437，差 50%），不能直接比较。
- 热态两组：新版 437，旧版 463（第一次热态 356，波动很大）。差值约 **-5.6%**，落在样本波动范围内；**不能据此宣称 farz 5800 提升了 FPS**。
- 局部 PVS 复核：机位 b 所在簇旧版可见 **4,196 / 4,230（99.2%）**，新版 **4,021 / 4,230（95.1%）**；新版确实少看 175 个簇，但 FPS 没稳定变快，说明该机位/该分辨率下更可能是 CPU 或测量噪声受限，farz 的确定收益是 **PVS/BSP 体积**，不是帧率。
- 结论：城市 farz 当前已进一步收到 **4800**；这组 FPS 只测了 5800，不能外推到 4800。farz 的确定收益仍是 **PVS/BSP 体积**，**不以 FPS 作为验收指标**；若以后要测 GPU 收益，需要 4K 或高 MSAA 的 GPU-bound 场景，而不是当前 1440p 400+ FPS 的 CPU-bound 场景。
- 原始 A/B 截图：`reports/walk_run/live_new3_b_s1..s3.png`、`live_new4_b_s1..s3.png`、`live_old1_b_s1..s3.png`、`live_old2_b_s1..s3.png`；`live_new1/live_new2` 是传送失败落在出生点的废片，不作数。

## 海岛三图 farz 收口（2026-11-22）

海岛雾：c1/c2 `fogend=7000`、`farz=9000`；c3 `fogend=6000`、`farz=8000`，都是 `fogend+2000`。本轮把远裁再收紧一档：c1/c2 `9000→8000`（`+1000`），c3 `8000→6800`（`+800`），仍大于 `fogend`，避免在雾未完全收口时硬切：

| 地图 | farz 前→后 | BSP 字节 | PVS 字节 | 可见率 | smoke |
|---|---:|---:|---:|---:|---|
| island_c1 | 9000→8000 | 7,086,388（不变） | 1,015,379（不变） | 89.3% | PASS |
| island_c2 | 9000→8000 | 7,336,876（不变） | 955,663（不变） | 89.7% | PASS |
| island_c3 | 8000→6800 | 10,080,671（已含终局修复） | 604,206（不变） | 91.4% | PASS |

- 关键做法：**只在 BSP entity lump 内原地替换 `"farz"` 字符串**，不重编、不跑 `vvis`、不碰 PVS / 光照 / 几何。farz 新旧值都是 4 位数字，BSP 字节数保持完全不变，nav 头里的 BSP 长度字段因此继续匹配。
- 三张 VMF 的 `env_fog_controller.farz` 已同步；备份 `maps/campaign/_island_farz_opt/<map>.original.bsp` 与 `<map>.vmf.original`。
- 游戏侧松散 BSP 已替换，备份 `left4dead2/maps/<map>.bsp.bak-20261122-islandfarz`；工作区/游戏 SHA1 三张全部一致。
- VPK：`maps/island_campaign.vpk` 重打后 **50,909,473 B**，SHA256 `08208DBA75EBA768A9A12CB42F6DC9E71FDBDDA8F728028EFE13604E51E0F386`；已安装到 `left4dead2/addons/island_campaign.vpk`，旧包备份 `island_campaign.vpk.bak-20261122-islandfarz`。（这是 c3 终局修复前的包；修复后为 50,909,456 B / `4FEC68…`，见下节。）
- VPK 自证：从已安装包内抽出三张 BSP，SHA1 分别为 `71C46629…` / `72645E80…` / `72CBA082…`，与工作区逐张一致；包大小与 addon 完全相同。
- smoke：`reports/walk_run/smoke_island_farz.log`，`island_c1/c2/c3` 三行全 PASS。
- VPK-only：临时移走 `left4dead2/maps/island_c*.bsp` 后启动，c3 的 `reports/walk_run/smoke_island_vpk.log` 与 c1/c2 的 `reports/walk_run/smoke_island_vpk_c12.log` 均 PASS，证明不是靠松散 BSP 冒充。
- 新 farz 重算 PVS 试算（副本，不装机）：用 `_island_farz_opt/*.farz2.bsp` + 原 `.prt` 重跑 `vvis -fast`，c1 PVS 1,015,379→1,015,566 B、c2 955,663→955,685 B、c3 604,206→603,445 B（仅 -761 B）；c3 可见率 91.4%→90.1%。收益太小且会改变 BSP 字节数/破坏 nav 长度匹配，**不采用**，保留只改实体键的版本。试算目录 `maps/campaign/_island_farz_vvis/`。
- 视觉：`reports/walk_run/islandfarz_a_coast.png` 可见海面、灯塔底座与天空，未出现黑场/雾外硬切；`b_inland` / `c_lighthouse` 机位贴地形或抬头，只作辅助记录，不作为主验收。
- 回滚：把 `_island_farz_opt/*.original.bsp` 复制回工作区与游戏 maps，再用旧 addon 备份覆盖 `addons/island_campaign.vpk`；VMF 用 `*.vmf.original` 覆盖。



## 海岛 c3 灯塔终局链审计与候选修复（2026-11-22）

海岛 c1→c2→c3 串关已实测通过：c1/c2 的 `finale_end_trigger` 在 `OnStartTouch` 里给 `finale_endcmd` 发 `Command`，两次 `Host_Changelevel` 后分别落在 `island_c2/c3`。真正没跑通的是 c3 灯塔终局。

### 静态断点

- `FinaleTrigger` 的输出是 `FinaleRelay Trigger`，但 `FinaleRelay` 的 `StartDisabled=1`。
- Valve Developer Community 的 `logic_relay` 文档写明：`StartDisabled` 为真时 relay 处于休眠，`Trigger` 输入不会让 `OnTrigger` 触发；必须先 `Enable`。
- 因此 c3 终局在静态逻辑上就是死链：即使玩家碰到 `FinaleTrigger`，`FinaleRelay` 也不会启动后续的 `TruckCheck Enable` / `ReturnBlock SolidityOn` / `ReturnNav Enable`。
- `TruckCheck` 自己也是 `StartDisabled=1`，只靠 `FinaleRelay` 的 `Enable` 唤醒；relay 不启动，卡车终点也不可能响应。
- 服务器里 c3 的 `FinaleTrigger` 是嵌在灯塔实体外壳里的环形体：中心 `2866.39,2866.39,397.01` 是 SOLID，直接 `setpos` 到中心/2790/2800 一带会报 `setpos into world`；外壳外缘 `2745,2866,450` 可以站人并触碰触发体积。

### 候选修复实测

测试件 `maps/campaign/_c3_fix_test/island_c3.fixed.bsp`：只把 `FinaleRelay.StartDisabled` 从 `1` 改成 `0`，不动几何、光照、PVS，也不加临时输出。另做了一份带临时 `FinaleRelay.OnTrigger -> FinaleEnd.EndGame` 的观测件 `island_c3_fix.bsp`。

| 测试 | 操作 | 结果 |
|---|---|---|
| A：边缘触发 + 临时终局输出 | `setpos 2745 2866 450` 触碰灯塔外壳边缘 | 控制台出现 `Going to intermission...` |
| B：只改 StartDisabled，走卡车终点 | 边缘触碰后，`setpos 3000 3170 50`，按住 W 走进 `TruckCheck` | 控制台出现 `Going to intermission...` |

- 测试 B 证明完整链 `FinaleTrigger -> FinaleRelay -> TruckCheck Enable -> TruckCheck OnStartTouch -> FinaleRelay2 -> FinaleEnd EndGame` 能自然收尾。
- 过程中仍有一条 `setpos into world`，无法从现有日志断定是哪一次传送失败；但 `Going to intermission...` 是实际终局事件，不以“每次传送都成功”作为结论。
- 尺寸/哈希：正式 `island_c3.bsp` 10,080,688 B、SHA1 `72CBA082AC4AB2064669558FC1F86941D8CA6C9E`；候选件 10,080,671 B、SHA1 `48F0A05E4E5A7D0F796B632B73031B2EDF4B0F5C`。
- Lump 级复核：64 个 lump 中只有 `ENTITIES` 的 SHA256 不同，其余 63 个（几何、光照、PVS、nav 相关等）逐字节一致；实体数仍为 157，`FinaleRelay` 仍只有原来的 3 条输出，没有临时 EndGame 输出。
- 测试日志：`reports/walk_run/c3_finale_fix_test_20261122.log`；测试截图 `reports/walk_run/chain_c3_fix2_truck.png`。

### 正式装机与回归（2026-11-22 15:28）

- VMF：`maps/campaign/island_c3.vmf` 的 `FinaleRelay.StartDisabled` 已从 `1` 改成 `0`，未来重编不会回退。
- BSP：`maps/campaign/island_c3.bsp` 已换成候选件，10,080,671 B、SHA1 `48F0A05E4E5A7D0F796B632B73031B2EDF4B0F5C`；旧正式件备份 `island_c3.bsp.bak-20261122-c3finale`（10,080,688 B）、`_c3_fix_test/install_backup_20261122/island_c3.before-install.bsp`。
- VPK：`maps/island_campaign.vpk` 重打后 **50,909,456 B**、SHA256 `4FEC68A97525921F0183E482692E080B7BCA22F863803B2E6EA92B89D521D727`；已安装到 `left4dead2/addons/island_campaign.vpk`，旧包备份 `island_campaign.vpk.bak-20261122-c3finale`（50,909,473 B）。打包时曾把 staging 里的 `.bak` 旧 BSP 一起打进去，包变成 60.99 MB；已把备份移出 staging 重打，`vpk l` 确认只有一份 `maps/island_c3.bsp`。
- 回归：c3 单图 smoke `smoke_island_c3_c3finale.log` PASS；VPK-only `smoke_island_c3_vpkon_c3finale.log` PASS；串关 `chain_c3finale_20261122.log` 出现 `Map: island_c2` / `Map: island_c3`，c3 段出现 `Going to intermission...`；官方 c3 单独回归 `c3_official_finale_20261122.log` 也出现 `Going to intermission...`。
- 最终 11 图校验：`verify_after_c3finale_install_20261122.log` **MISMATCH 0**；审计刷新 `audit_after_c3finale_20261122.log`，c3 条目为 10,080,671 B、SHA1 `48F0A05E…`、PVS 604,206 B。
- 仍未解决：灯塔触发体积中心仍是 SOLID，`setpos` 到中心会失败；玩家需要从外壳边缘触碰。测试件已从游戏 `left4dead2/maps` 清理，正式 c3 文件保留。

### 生成模板持久化

- `build_campaign.ps1` 正式输出 `island_c3` 时，会用 `maps/campaign/island_c3_spawnfinal.vmf` 覆盖刚生成的结果；这个模板原本仍是 `FinaleRelay.StartDisabled=1`，不修就会在下次重编时把终局断链带回来。
- 已把 `island_c3_spawnfinal.vmf` 的 `StartDisabled` 改成 `0`，备份 `_c3_fix_test/install_backup_20261122/island_c3_spawnfinal.before-fix.vmf`（2,621,093 B）。
- 隔离 `vbsp` 验证：把模板复制到 `maps/_c3_template_probe_20261122` 编译，产出 `island_c3_template.bsp` **2,173,920 B**、157 个实体，`FinaleRelay` 为 `StartDisabled=0`、3 条输出；测试件未装机。
- 隔离编译仍打印 `prop_static` 模型类型/加载警告（`wood_pallet_debris_01.mdl`、`generator_switch_01.mdl`），与正式 c3 已有的已知噪音一致；不影响实体键验证。

## metro_c1 补 PVS 过程

### 1. 自动密封为什么会卡住

- 原图缺 `metro_c1.prt`，`vvis` 直接报 `LoadPortals: couldn't read ... .prt`。
- 用 `vbsp` 重编时，`metro_c1` 报世界泄漏；逐块补顶板、底板、南 / 北 / 东 / 西围墙能改变泄漏实体，但始终没有生成 `.prt`。
- 全封闭六面盒版本在 `FixTjuncs` 阶段报：
  `HashVec: Vector 65134.77 2672.72 -558.00 outside valid range, must be within world extents: +/-16384.`
- 早期误以为 `-nooptimize` 是关闭 shell 优化的参数；实际上 `vbsp` 只认 **`-noopt`**，`-nooptimize` 不是有效选项。`-notjunc` 也不能绕过该 HashVec。

### 2. 真正的突破口：`vbsp -noopt`

`vbsp -noopt` 会关闭“移除地图外壳”的优化步骤。用它对已加六面外壳的完整底图编译时：

- `vbsp` **exit 0**；最终成功段不再出现 `HashVec`，也不再报 `**** leaked ****`（日志前半段保留普通 `vbsp` 的失败对照）；
- 正常写出 `metro_hammer_shell.prt`，大小 **1,850,091 B**；
- 随后 `vvis -fast` 读到 **4355 portalclusters / 14407 numportals**，写出 PVS **4,359,469 B**；
- `vrad -both` **exit 0**，重新烘焙 LDR / HDR 光照，最终 BSP **15,714,464 B**。

这说明 HashVec 不是六块外壳墙的 brush 面本身有问题，而是 `vbsp` 默认的外壳裁剪阶段在这个大盒结构上算出了异常节点。`-noopt` 跳过该阶段后，密封和 `.prt` 都正常。

### 3. 最终采用的文件

- 底图：`maps/campaign/_seal/hammer_metro_c1_20261122.vmf`（Hammer 工作副本，已删除未空心大盒）
- 加壳脚本：`tool/build_metro_shell.py`
- 加壳结果：`maps/campaign/_seal/metro_hammer_shell.vmf`，**3,801,157 B，1329 solids**
- 外壳范围：x/y `±6128`，z `-1728 .. 4028`；六块墙厚 128，材质 `TOOLS/TOOLSSKYBOX`，全部在可玩区 `±5214 / -814..3744` 之外。
- 编译链：`vbsp -noopt` → `vvis -fast` → `vrad -both`
- 最终 BSP SHA1：`7CAD15318ECFFAC3BBD13033143722ECFE9B3DAA`
- 正式 VMF `maps/campaign/metro_c1.vmf` **未改动**，仍是原始 2,413,801 B / SHA256 `316B3990DE596AF3AFCC999AC417E832B4A0731FFE9D560CE12A11219C364A81`。

### 4. 备份与回滚

- 游戏旧图：`left4dead2/maps/metro_c1.bsp.bak-20261122-prehammer`，**11,363,331 B**
- 工作区旧图：`maps/campaign/_vis_backup/metro_c1.bsp`，**11,363,331 B**
- 游戏目录另有统一旧图备份：`left4dead2/maps/_optimized_backup_20261122/metro_c1.bsp`
- 回滚：把上述任一旧 BSP 复制回 `left4dead2/maps/metro_c1.bsp` 即可。

## 前九张图的快速 PVS

前九张图使用 `vvis -fast` 直接写 PVS，单图 0.6–8.1 秒；`metro_c1` 因为要先解决密封与 `.prt`，走的是完整重编链。九张图的前后体积见上表，工作副本在 `maps/campaign/_vis_out`，旧图备份在 `maps/campaign/_vis_backup`。

## wheat_c1 补 PVS 过程

### 1. 先走错的弯路：反编译后重编

- 游戏里只有 `wheat_c1.bsp`，一开始误判“没有源 VMF / 没有 `.prt`”，于是用 `bspsrc` 反编译游戏 BSP。
- 反编译 VMF：`maps/campaign/_wheat_opt/rejected_recompile_20261122/wheat_c1.vmf`，**2,340,892 B，783 solids，1378 entities，972 prop_static**。
- 普通 `vbsp` 一次成功，写出 `.prt` 741,730 B；`vvis -fast` 得到 1657 portalclusters / 5908 numportals、PVS 694,127 B；`vrad -both` 后 BSP **14,679,040 B**，SHA1 `070813E532E6BF64ADE4A5459C1FE74709D799D5`。
- 该版本能进图（smoke `wheat_c1 | PASS`），但实机首屏**安全屋黑场**：只有手电光圈，两个幸存者模型悬在黑背景；原图同机位是明亮混凝土安全屋。强制 LDR 同样黑，A/B 对照确认是重编几何/光照坏了，不是启动参数或出生点问题。
- 因此“反编译 wheat 再重编”判定不可用；错误 BSP 未装机，仅留作反例。

### 2. 正确路线：原始 BSP + 原始 `.prt` 只跑 `vvis -fast`

- 生成器源目录其实保留了完整源文件：`C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf`（1,878,974 B）、`wheat_c1.prt`（733,753 B）、`wheat_c1.bsp`（14,165,276 B）、`wheat_c1.nav`（870,748 B）。
- 把原始 BSP 与原始 `.prt` 复制到 `maps/campaign/_wheat_opt/wheat_vvis/`，**只跑 `vvis -fast`**，不跑 `vbsp`、不跑 `vrad`、不改任何几何或光照。
- `vvis` 读到 **1643 portalclusters / 5860 numportals**，写出 PVS **681,865 B**；`visdatasize 681865 compressed from 683488`。
- 最终 BSP **14,847,144 B**，SHA1 `2D11B1673179AD9CB9DF0F5099ACE3AE0E64E276`；相对原图只增加 **681,868 B（+4.8%）**。
- 关键安全证据：`vvis -fast` 的 `Optimized: 6617 visible clusters (0.00%)`、`Average clusters visible: 1540`（总 1643），即**几乎全部 leaf 对所有位置可见**，是保守 PVS，不会大面积裁掉远景。
- 已同步到 `maps/campaign/wheat_c1.bsp` 和游戏 `left4dead2/maps/wheat_c1.bsp`，工作区/游戏 SHA1 一致。
- `wheat_c1.nav` 仍为 **870,748 B**，原样复制到工作区，未重烘；本轮只加 PVS，不动碰撞几何。

### 3. 实机验证

- 安全屋首屏：`reports/walk_run/wheat_c1_vvisonly_spawn_20261122.png`，明亮混凝土安全屋，与原图 `wheat_c1_original_spawn_20261122.png` 一致。
- 麦田 p1：`reports/walk_run/wheat_c1_vvisonly_p1_20261122.png`，土路、麦带、白农舍、电线杆、远处树全部正常，无裁切黑洞。
- 救援货车：`reports/walk_run/wheat_c1_vvisonly_rescue_20261122.png`，货车、农舍、麦田远景正常。
- 全路线走图：`legA` / `leg1` / `leg2a` / `leg2b` 全部 `ok=True`，终点触发 `changelevel=True`；没有掉出世界、没有被 PVS 裁掉的远景。
- 走图到 `changelevel` 后，游戏侧 `wheat_c1.bsp` 被引擎改写成 **16,338,008 B**（历史重复现象）；已重新把最终 14,847,144 B 复制回游戏并核对 SHA1。以后手动打完换图后，建议从 `maps/campaign/wheat_c1.bsp` 回拷一次，防止引擎写入变大版本。
- 备注：1280×720 窗口下引擎截图/桌面捕获出现过世界黑场，是窗口尺寸与后台缓冲不一致的截图问题；2560×1440 原始帧裁剪出的 1920×1080 画面正常，PVS 文件本身无异常。

### 4. 备份与回滚

- 工作区原始 BSP：`maps/campaign/_wheat_opt/wheat_c1_original.bsp`、`maps/campaign/_vis_backup/wheat_c1.bsp`，均 **14,165,276 B**。
- 游戏原始 BSP：`left4dead2/maps/wheat_c1.bsp.bak-20261122-pvs`，**14,165,276 B**。
- 反编译重编版：`maps/campaign/_wheat_opt/rejected_recompile_20261122/wheat_c1.bsp`，**14,679,040 B**，黑场，不可用。
- 回滚：把上述任一原始 BSP 复制回 `left4dead2/maps/wheat_c1.bsp` 即可；PVS 版回滚到原始版不会破坏 nav 或 mission。

## 完整 vvis 试点与生成流水线改造

### 1. 完整 `vvis` 试点：不可行

- 试点目录：`maps/campaign/_vvis_full/wheat_c1/`；复制最终 BSP（14,847,144 B）与原始 `.prt`（733,753 B），不改几何。
- 命令：`& vvis.exe -game <...>\left4dead2 <完整 BSP 路径>`，不带 `-fast`；20 线程。
- 日志：`vvis_full3.log`，读到 1643 portalclusters / 5860 numportals 后，停在
  `BasePortalVis: 0...1...2...3...4...5...6...7...8...9...10 (1)`。
- 约 7 分钟无进展，进程 PID 41716 已停止；试点 BSP 仍是 14,847,144 B，没有生成新 PVS，正式图未替换。
- 结论：连 11 张里最小的 `wheat_c1` 都无法在可接受时间内完成完整 `vvis`，其余 10 张 clusters 更多（1541–6105），全量完整 `vvis` 在当前时间预算内不可行。`-fast` 是保守近似，不等同于完整遮挡优化，但能保证有 PVS 且不裁远景。

### 2. 生成器默认补 PVS

根因：`tool/build_campaign.ps1` 的编译段原来只有 `vbsp` + `vrad`，根本不调用 `vvis`，所以新生成的战役图天然没有 PVS。

改动：

- `tool/build_campaign.ps1`
  - 新增 `-SkipVis` 开关；默认关闭。
  - 新增 `$Vvis = <游戏>\bin\vvis.exe`。
  - 每关 `vbsp` 成功后，若存在 `.prt`，自动执行 `vvis -fast`，再进 `vrad`；失败只打印警告，不阻断出图。
  - `vrad` 完成后重新读取 BSP 体积，汇总表反映最终大小。
- `tool/compile-fast.ps1`
  - 默认在 `vbsp` 后跑 `vvis -fast`；`-SkipVis` 退回旧行为，`-WithVis` 仍跑完整 `vvis`。
  - 完整分支的 `Start-Process` 改为带引号的单条参数字符串，避免 `-game` 路径含空格被拆错。

### 3. 流水线验证

- 生成器探针：`build_campaign.ps1 -Campaign island -OutDir maps\_pipeline_probe_20261122 -SkipVrad`，日志 `reports/pipeline_autovis_probe_20261122.log`。
  - `island_c1` BSP 3,726,208 B，`vvis -fast` 0.8 s，PVS **1,015,379 B**；
  - `island_c2` BSP 3,582,604 B，0.6 s，PVS **955,663 B**；
  - `island_c3` BSP 2,976,860 B，0.6 s，PVS **604,206 B**。
  - 三张探针 PVS 与定稿海岛三关一致（1,015,379 / 955,663 / 604,206），说明默认流水线能稳定复现现有 PVS。
- 手工编译探针：`compile-fast.ps1 -Map maps\_pipeline_probe_20261122\island_c3.vmf -NoLight`，日志 `reports/pipeline_compilefast_probe_20261122.log`；vbsp 3.0 s、vvis -fast 0.6 s。
- 端到端探针：同一张图去掉 `-NoLight` 再跑一次，`vbsp 3.0 s → vvis -fast 0.6 s → vrad 54.8 s`，总 58.4 s；vrad 后 BSP **10,081,032 B**，PVS 仍为 **604,206 B / 非零 598,566**，证明“先 vvis 后 vrad”的顺序不会丢 PVS。日志 `reports/pipeline_compilefast_probe_vrad_20261122.log`。
- 用 srctools 复核 `island_c3` 探针 BSP：VISIBILITY lump **604,206 B**，非零字节 **598,566**，确认不是空 PVS。
- 探针图只用于验证流水线，输出隔离在 `maps/_pipeline_probe_20261122`，未装机、未覆盖 11 张定稿图。
- **完整生成回归**：`build_campaign.ps1 -Campaign island -OutDir maps\_pipeline_probe_full_20261122` 不用 `-SkipVrad`，三关完整走 `vbsp → vvis -fast → vrad`；最终 BSP 7,086,556 / 7,336,568 / 6,378,028 B，PVS 1,015,379 / 955,663 / 604,206 B，与定稿海岛三关一致。日志 `reports/pipeline_full_probe_20261122.log`；探针未装机。

## 海岛 VPK

- 文件：`maps/island_campaign.vpk`
- 大小：**50,909,473 B**
- SHA256：`2867F416A209F0D47630D481990D4827A5B641C90759505C38ACE488C98B1E92`
- 已安装到 `left4dead2/addons/island_campaign.vpk`，同 SHA。
- 旧 addon 备份：`left4dead2/addons/island_campaign.vpk.bak-20261122-pvs`。

## 风险与边界

- 范围：工程内 `Get-ChildItem -Recurse -Filter *.bsp` 共 **322** 个 BSP；本报告只覆盖 **11 张定稿图**，其余 311 个是备份、测试、发布版、历史快照和第三方参考图，**本轮未修改**，避免把测试图当正式图改坏。
- `vvis -fast` 是近似 PVS，不是完整 `vvis` 的最终质量；本次只验证“能进图 + 农场全路线能走通”，没有做 FPS / 长时间游玩 / 联机对比。
- `metro_c1` 的 BSP 从 11.36 MB 增到 15.71 MB（+38%），主要来自 4.36 MB PVS；这是“用体积换渲染裁剪”的取舍。
- `metro_c1` 的外壳墙在可玩区外约 900 单位，材质为 skybox；正常视野里不应看到实体墙面，但仍建议后续实机走一圈确认没有视觉穿插。
- `wheat_c1` 只增加 681,868 B（+4.8%），安全屋/麦田/救援货车画面与原图一致；没有独立 mission 文件，保持单图直开 + 终点 `changelevel` 的现状。
- 所有 BSP 体积都增大；`skyscraper_c3` 从 31,138,343 增到 35,039,648（约 +3.9 MB），`metro_c2` 增加约 6.75 MB。
- 十张主图只验证进图 / 局部走图；城市 c3 farz 4800 版有 3 张有效街景实拍，但街道 FPS、完整通关 / 联机仍未系统测试；海岛 c3 灯塔终局已修复 `FinaleRelay StartDisabled=1` 的死链并装机，c3 smoke、VPK-only、串关和官方终局回归均出现 `Going to intermission...`，但完整三关真人通关仍未做。

## 数据来源

- 十一图审计：`reports/map_audit_20261122.json` / `.md`
- 工作区/游戏副本校验：`reports/map_copy_verify_20261122.json`
- 前九张耗时：`reports/walk_run/vis_fast_20261122.log`
- 十一图进图：`reports/walk_run/smoke_pvs_11maps.log`
- `wheat_c1` PVS 日志：`maps/campaign/_wheat_opt/wheat_vvis/wheat_c1.vvis.log`
- `wheat_c1` 实拍：`reports/walk_run/wheat_c1_vvisonly_spawn_20261122.png` / `wheat_c1_vvisonly_p1_20261122.png` / `wheat_c1_vvisonly_rescue_20261122.png`
- `metro_c1` 编译日志：`maps/campaign/_seal/metro_hammer_shell.log`（vbsp）、`metro_hammer_shell.vvis.log`（vvis）；光照字节由 `reports/map_audit_20261122.json` 复核。
- 完整 vvis 试点：`maps/campaign/_vvis_full/wheat_c1/vvis_full3.log`（停在 `BasePortalVis ... (1)`）。
- 生成器自动 PVS 探针：`reports/pipeline_autovis_probe_20261122.log`；手工编译探针：`reports/pipeline_compilefast_probe_20261122.log`；端到端（含 vrad）：`reports/pipeline_compilefast_probe_vrad_20261122.log`。
- 城市 farz 优化：`maps/campaign/_farz_opt/skyscraper_c1.farz5800.vvis.log` / `skyscraper_c2.farz5800.vvis.log` / `skyscraper_c3_farz5800.vvis.log`；三图 smoke `reports/walk_run/smoke_farz_city3.log`。
- 城市 farz 4800：`maps/campaign/_farz1000_city_probe/skyscraper_c1.farz4800.vvis.log` / `skyscraper_c2.farz4800.vvis.log` / `skyscraper_c3.farz4800.vvis.log`；对比数据 `reports/farz1000_city_compare_20261122.json`；smoke `reports/walk_run/smoke_city_farz4800_20261122.log`；c3 实拍 `reports/walk_run/city3_farz4800_a_street.png` / `b_bags.png` / `c_pole.png`；c1/c2 补拍 `city1_farz4800_a_street/d_air/e_car.png`、`city2_farz4800_a_street/b_bags/c_pole/e_car.png`（c1 b/c、c2 d 为机位死亡废片）。
- 地铁/农场 farz+1000 试算：`maps/campaign/_farz1000_metro_wheat_probe/*.vvis.log`；对比数据 `reports/farz1000_metro_wheat_compare_20261122.json`；PVS 重算版未装机。
- 地铁/农场 farz 实体键装机：`reports/walk_run/smoke_farz_metrowheat_20261122.log` 四行 PASS；备份 `maps/campaign/_farz1000_metro_wheat_install_backup_20261122`；工作区/游戏 SHA1 见 `reports/map_copy_verify_20261122.json`。
- 城市 farz 视觉验收：`reports/walk_run/farz5800_a_street.png` / `b_bags.png` / `c_pole.png`；无效的 d/e 两张也保留但未计入。
- PVS 可见率（farz 后）：`reports/pvs_visibility_stats_20261122.json`；审计复核日志 `reports/audit_farz2_20261122.log`。
- 生成流水线完整回归：`reports/pipeline_full_probe_20261122.log`；探针 BSP 在 `maps/_pipeline_probe_full_20261122`。
- 海岛 farz：`reports/walk_run/smoke_island_farz.log`；实拍 `reports/walk_run/islandfarz_a_coast.png` / `b_inland.png` / `c_lighthouse.png`；审计日志 `reports/audit_islandfarz_20261122.log`。
- 海岛 VPK：`maps/island_campaign.vpk`；addon 备份 `left4dead2/addons/island_campaign.vpk.bak-20261122-islandfarz`。
- c3 终局链：`reports/walk_run/c3_finale_fix_test_20261122.log`；候选 BSP `maps/campaign/_c3_fix_test/island_c3.fixed.bsp`；测试截图 `reports/walk_run/chain_c3_fix2_truck.png`；正式装机回归 `smoke_island_c3_c3finale.log` / `smoke_island_c3_vpkon_c3finale.log` / `chain_c3finale_20261122.log` / `c3_official_finale_20261122.log`；最终校验 `verify_after_c3finale_install_20261122.log`（MISMATCH 0）。
- c3 生成模板持久化：`maps/campaign/island_c3_spawnfinal.vmf`（`StartDisabled=0`）；隔离编译件 `maps/_c3_template_probe_20261122/island_c3_template.bsp`（2,173,920 B）；备份 `_c3_fix_test/install_backup_20261122/island_c3_spawnfinal.before-fix.vmf`；验证记录 `reports/walk_run/c3_template_persist_20261122.log`；模板后最终校验 `reports/verify_after_c3_template_20261122.log`（MISMATCH 0）。
- **2026-11-22 19:15 细节收尾回归**：海岛三关触发器级串关链 `island_c1 → island_c2 → island_c3` 通过，c3 终局进入 `Going to intermission...`，日志 `reports/walk_run/chain_after_details_20261122.log`；11 图固定机位 FPS 各 3 样本全部高于 60，最低 **238 fps（metro_c3）**，总接触表 `reports/walk_run/fps_all_maps_contact_20261122.jpg`，汇总 `reports/all_maps_regression_20261122.json`。副本复核：9/11 严格 SHA1 一致，island c1/c2 仅 `PAKFILE` lump 不同（疑似内嵌 nav），其余 63 个 lump 哈希全一致。仍是触发器级串关，不是逐段清僵尸的真人完整通关。

- **2026-11-22 19:56 海岛 c2/c3 可见性修正**：c2 托盘 `-2000 -2300 1211.69 → -1950 -2050 1228.51`，并改 `prop_dynamic_override`；c3 垃圾堆 `2200 1900 876.69 → 2050 1800 869.54`、轮胎 `2200 2100 865.2 → 1900 1750 867.9`。只挪 3 个已有实体，c2 BSP +23,368 B（类名修正追加 ENTITIES），c3 不变；两图 PVS 哈希前后一致，smoke 2/2 PASS。海岛 VPK 51,032,205 B / SHA256 `936BF0AD…`，包内 c2 `7,383,606 / E7D573BF…`、c3 `10,130,460 / 7DCAA059…`、c1 未动。实拍 `reports/walk_run/island_round4_contact_20261122.jpg`，汇总 `reports/island_round4_summary_20261122.json`。

- **2026-11-22 21:08 第五批纯视觉细节 + 类名修正**：metro c1/c2/c3、island c1/c2/c3 各补 1 个小件（共 6 个），`maze_detail_pallet` / `wheat_detail_pallet` 改 `prop_dynamic_override`。近拍发现 `plasticcrate01a` 普通 `prop_dynamic` 不渲染，6 个塑料箱统一改 `prop_dynamic_override`；只改 ENTITIES，PVS 逐张不变。11 图 BSP `219,276,700 → 220,006,392 B`（本轮 +729,692），相对优化前 `218,439,496 B` 总增量 `1,566,896 B`≈`0.717%`；PVS 合计 `32,439,014 B` 不变。第五批终态复跑 8 图 smoke 8/8 PASS，塑料箱修正后的 6 图 6/6 PASS；海岛 VPK `51,183,365 B` / SHA256 `BFE3F1DA6CB3ACC8B93DFD0877773AC7EB1B0B33BECAC9DC530E07C3C981FD6A`，包内 c1/c2/c3 与工作区一致；终态复跑后逐文件复核 11/11 游戏副本 SHA1 全一致。实拍 `reports/walk_run/round5_details_contact_20261122.jpg`，前后对照 `reports/walk_run/round5_cratefix_before_after_20261122.jpg`，汇总 `reports/all_maps_details_final_20261122.json`。

- **2026-11-22 22:05 第六批低密度 7 图补点**：按 `prop_*` 密度审计只补高楼 c1/c2/c3、海岛 c1/c2/c3、农场共 7 图 8 个小件（木托盘 ×3、轮胎 ×3、垃圾堆 ×1、草垛 ×1），全部 `prop_dynamic_override`、`solid=0`。只追加 ENTITIES，7 图 BSP 本轮 `+266,020 B`，11 图 `220,006,392 → 220,272,412 B`，相对优化前总增量 `1,832,916 B`≈`0.8391%`；PVS 合计仍 `32,439,014 B`，除 ENTITIES 外所有 lump 不变。7 图 smoke 7/7 PASS；海岛 VPK `51,259,904 B` / SHA256 `1C27730D3883FF46B818E65BE1DBA24CEB6E0E1773D40F2EF7CCA968135E4C9F`，addons 同名包同大小同哈希，包内 c1/c2/c3 与工作区一致；11/11 游戏副本 SHA1 全一致。实拍 `reports/walk_run/round6_details_contact_20261122.jpg`，校验 `reports/all_maps_detail_round6_verify_20261122.json`，smoke `reports/walk_run/smoke_round6_20261122.log`。

- **2026-11-22 22:55 第七批 11 图成组道具**：每图补 2 件生活/施工道具，共 22 件，仍只追加 ENTITIES、不跑 vbsp/vvis/vrad。11 图 BSP `220,272,412 → 220,849,288 B`（本轮 +576,876 B，相对优化前 `218,439,496 B` 总增量 `2,409,792 B`≈`1.1032%`）；PVS 合计仍 `32,439,014 B`，11/11 逐图哈希不变；除 ENTITIES 外所有 lump 偏移/长度/哈希一致。22 件全部 `prop_dynamic_override`、`solid=0`；11 图 smoke 11/11 PASS，11/11 游戏副本 SHA1 一致。海岛 VPK `51,338,304 B` / SHA256 `8604687351A55BB349BEAA471EBF4664E3879F147C11D6670A7EA2484BD3F607`，工作区/addons/pack 三包同哈希，包内 c1/c2/c3 与工作区一致。实拍 `reports/walk_run/round7_details_contact_20261122.jpg`，校验 `reports/all_maps_detail_round7_verify_20261122.json`，smoke `reports/walk_run/smoke_round7_20261122.log`。
- **2026-11-22 23:35 第八批 10 图细节**：c1 把 `booth01` 红色卡座换成 `newspaper_dispensers` 报刊架，最终 `-2150 -2030 597.3179`、yaw 90；第一版 `-2430 -1950` 因 yaw 90 长边沿 X、四角仍按未旋转包围盒复核而嵌进花坛，恢复 pre-round8 后按旋转后包围盒重扫并检查 `z+5`/`z+20`，最终落到花坛东侧空地，最近道具 120.0。另 9 图各补 1 件（`mail_dropbox`、`shopping_cart001`、`garbage_pizza_box`、`newspaperstack01`、`styrofoam_cups`、`metal_cart` ×2、`plastic_chair001` ×2），全部 `prop_dynamic_override` / `solid=0`。只改 ENTITIES，11 图 BSP `220,849,288→221,365,874 B`（本轮 +516,586，相对优化前 +2,926,378 B≈1.3397%）；PVS 总计 `32,439,014 B` 不变，11/11 哈希一致；10 图 smoke 10/10 PASS，c1 最终单图再 PASS。海岛 VPK `51,417,634 B` / SHA256 `32F068012217A728E8F7E048BF0C65122106F3F865743F321B09FD282C1169BB`，三包同哈希。实拍 `reports/walk_run/round8_details_contact_20261122.jpg`，校验 `reports/all_maps_detail_round8_verify_20261122.json`。
