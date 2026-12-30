# R697 学习线：island / wheat「野地应急气象站」守点机关 —— 设计依据、只读复算与平衡评审

- 日期：2026-12-30（产物跨 0 点；主代理 2026-12-31 00:0x 已按本线发现修改生成器并重建 island c1/c2）
- 模式：**只读学习线**。未调用 `guard.ps1`，未读写 `QUEUE.md` / `STATE.md`，未启动游戏、未编译、未改仓库文件；只写 `D:\L4D2_Work\_r697_study\`（本文件、`sources.json`、5 个探针脚本与 4 份探针 JSON）。
- 题源（推断，非从 QUEUE 读取）：本轮主改线是 island/wheat 六图的「野地应急气象站」守点机关（`outdoor_supplies.mjs` + `outdoor_gameplay.nut` + `coord2map.mjs` 接入），本线围绕它做设计依据、只读复算、平衡评审与风险清单。
- 口径区分：**用户要求**＝机关/可玩性/平衡/物资布置先补（2026-12-27 批评）；**主代理裁定**＝R697 采用 topSurfaceInRange 取真实顶面 + 重建六图（已通知）；**本学习线建议**＝§7 清单，均为建议不是裁定。

---

## 0. 结论速览（先看这 8 条）

1. **件数与聚集**：六图均为 17 基线补给 + 4 机关奖励 = 21 件；512u 聚集：wheat_c1/c3 = 6、wheat_c2 = 4；island 旧版 6/5/5，重建后 island_c1/c2 = 6/6（island_c3 仍为旧版待重建）。红线 ≤6 全部通过但**贴线**。
2. **island_c1 是约束瓶颈**：路线仅 5153.4u（最短），targetFrac 0.56 附近合格窗只剩 `f∈[0.491,0.496] ∪ {0.506}`；实际选中 `f=0.5061`，距站 3 补给最近 186.8u（**贴站**：圈 r=120 外沿距补给 67u），奖励散布 60u。
3. **island_c1 基线 512u 聚集 = 5 是 R666 遗留缺陷**（其余五图=4）：站 5→站 6 沿路线只隔 **470u**（欧氏 491u），3 件 + 2 件互落 512u。最小修：站 6 `frac 0.90→0.92`（映射到 `hi≈0.874`）可把间距拉到 ~565u（建议，待核）。
4. **island_c1 中段有抬高路面刷体（本线关键发现，主代理已采纳修复）**：bbox `x 0..1270 × y −120..120 × z 576..736` 顶面 `concrete/blacktop_ext_02 @736`；baseline NAV 有 `400×200` 的 MOSTLY_FLAT 区（id 182，z=736.17）。旧版只按地形 `H(x,y)` 取高 → 锚点 z=664.25，比站在台面的玩家原点（≈772）低 **107.9u**，超出 ±100 容差 → **机关可能永不触发 / 奖励埋进台面下**。主代理已改：`collectDocSolids + topSurfaceInRange(H−12..H+180)` 取真实朝上顶面（回落 H），锚点=顶面+36u、奖励=顶面−hull_min+0.25u。
5. **NAV 复核（R688 baseline NAV）**：除旧 island_c1 锚点外，其余 5 轴点圈内地面 NAV 覆盖 100%、120–240u 环带覆盖 93–100%、法向连续绕行 160–380u，两端沿路线 ±100u 有 NAV → 「不卡路可绕行」成立。island_c1 旧锚点圈内地面 NAV 覆盖仅 **15.9%**，起终最短 NAV 路径（36 跳）**绕过台体走地面**（不含 182）→ 机关只对走上台面的玩家生效；是否会被绕/是否必经需实机确认。
6. **重建后 island_c1 奖励跨层（待验证）**：3 件落台面（z 736.6–741.3），弹药落地面层 `z=631.99`（`surface_from_solid=true`，`delta_from_terrain_z −0.65`）→ 要核"4 件一次齐全"的验收（`R697_CountReward` 半径 360u 疑似只算 XY）与弹药可达性。
7. **构成公平性**：户外 21 件 = 枪 7（T1×2+手枪 1 + T2×4，其中**自动霰弹 ×2**）+ 弹药 5 + 急救包 4 + 短效治疗 2（止痛药/肾上腺素）+ 投掷 3（管雷 ×2 + 燃烧瓶）；对比 metro 23 件（T2×4 全异、弹药 6、急救 4、短效 3、投掷 3）。缺短效 1、弹药 1；同款折中与 R696 city 相同 → 列可选优化，不阻塞本轮。
8. **建议（不裁）**：（a）锚点加硬约束 `minSupply ≥ 150`（现在只是打分惩罚，符合 `cluster≤6` 的候选中已出现 minS=119.3/140.7 → 补给几乎压进触发圈，捡枪即触发）；（b）island_c1 站 6 frac 提一档；（c）奖励主枪若 `SUPPLY_HULL_MIN_Z` 有 `weapon_rifle` 可换 M4 避同款。

---

## 1. 设计依据（沿用 R661 / R696，不新造规则）

| 沿用项 | 参数 | 依据 |
|---|---|---|
| 守点形态 | XY 圆 r=120u（直径 240u），玩家须在圈内 | R696 城市先例同口径；R661-06 |
| 守点节奏 | 守 16s；第 1s / 8s 各一发 `director.ForcePanicEvent`；离开 6s 复位；复位后 8s 冷却；可无限重试；奖励只发一次 | R661-06、R661-09、R656 实机链路 |
| 奖励 | 4 件：自动霰弹 + 弹药 + 急救包 + 管型炸弹；`point_template` + `env_entity_maker ForceSpawn` | R661-06；R696 同款 |
| 零阻挡 | 只加点实体（13 个 `outdoor_mech_*`）+ VScript，不加阻挡刷体、不改随机流 | R661-01/03 |
| 三色信标 | 琥珀待机 / 红守点 / 绿完成；`rendermode=5` + `renderamt=255`，`env_sprite` 抬到 anchorZ+160（R696 因过低出绿屏雾） | R661-09；R696 经验 |
| 平衡红线 | 512u 聚集 ≤6；出生 600u 占比 ≤0.25；随机池 0 | R661-10 |
| 外部设计来源 | VDC（Weapon and Item Spawning / FGD / Weapon_spawn / Weapon_item_spawn）、L4D Wiki Developer Commentary、VDC L4D Design Theory、Mapcore Drop Dead Gorges | 同 R661 表 S1–S8（URL 见 `sources.json`） |

户外与城市的差异（本轮决定「参数能不能照搬」）：
- 走廊是 45m（`--route-width 45`，`build_campaign.ps1` L111）但**实际路板只有 5m（island，196.85u，另加两侧 24u 路肩 → 半宽 122.4u）/ 9m（wheat，354.33u，半宽 177.2u）**（`coord2map.mjs` L9156）。即 zone 直径 240u 在 island 上把路面+路肩全盖住，绕行只能踩路缘外的走廊地面。
- 地形有起伏，故 `R697_ZONE_TOL=100`（比城市宽）；NAV 圈内/环带覆盖是户外特有的新风险（§3.4）。

---

## 2. 当前实现速查（R697 WIP，含主代理 00:0x 修复）

`repo/tool/lib/outdoor_supplies.mjs`
- L11：引入 `collectDocSolids / topSurfaceInRange / SUPPLY_HULL_MIN_Z / SUPPLY_GROUND_EPS`（R697 修复）。
- L22–48 `STATIONS`：6 站（frac 0.16/0.32/0.48/0.64/0.80/0.90）：站1 弹药+管雷；站2 自动霰弹+弹药；站3 急救包+止痛药；站4 猎枪+弹药；站5 急救包+燃烧瓶+肾上腺素；站6 沙漠步枪+弹药（13 件）。
- L94–106 `stationRange`：`lo=min(0.42,max(0.10,650/total))`，`hi=min(0.92,max(lo+0.35,1−650/total))`；站 frac 映射 `lo+(hi−lo)(st−0.10)/0.82`（L130）。
- L108–167 `applyOutdoorSupplyPlan`：清掉旧随机池 4 类；13 件按交替侧 `72+34k` 横向展开，`z=H+8`（L141，**基线站仍按 H 取高，未套 surfaceAt**）。
- L176–480 `addOutdoorHoldoutMechanism`：
  - L183 `targetFrac=0.56`（站3 .48 与站4 .64 之间）；L184 散布上限 120u。
  - L187–194 `surfaceAt(x,y)`：`topSurfaceInRange(solids, x, y, H−12, H+180)` → `{z, mat, from_solid}`，找不到回落 `H`。
  - L196–216 `baselinePts`（全部 `weapon_*`，17 件）与 `baselineCluster`。
  - L219–233 `propPts`（带 `model` 的非 weapon 实体）与 `roomAvoid`（start/endRoomCenter）。
  - L244–257 `offsets`：同心环 0..120 步长 20，环内 1/6/12 点，按 `(dist, al, nr)` 排序。
  - L260–285 `tryCompactRewards`：逐件选首个满足 `H 有限 / 距基线≥118 / 距道具≥120 / 距安全屋≥180 / 彼此≥55` 的偏移。
  - L288–321 扫描 `f∈[fLo, fHi]` 步长 0.005：`H 有限`、`surfaceAt 有效`、距道具 ≥100、距安全屋 ≥220、4 件奖励可放、`clusterAfter ≤6`、`scatter ≤120`；打分
    `score = clusterAfter*10000 + |f−0.56|·total·0.4 + max(0, 632 − minSupply)·1.0`。
    **注意：minSupply 只进打分，不是硬约束**（`clusterAfter ≤6` 的候选里允许锚点距补给 <120u）。
  - L323–325 `anchorZ = anchorSurf.z + 36`（玩家原点参考）；L342–347 奖励 `z = 顶面 − SUPPLY_HULL_MIN_Z[cls] + 0.25`，缺常量直接 throw。
  - L376–421 点实体：`outdoor_mech_zone`(info_target)、`_alarm`(ambient alarm1)、`_bell`(timer_bell)、`_shake`(env_shake 7/85/1.4s/1100)、`_cmd`(point_servercommand)、`_beacon`(env_sprite light_glow03，琥珀 255,160,48，scale 1.5，GlowProxySize 10，z=+160)、`_tpl`(point_template 4 模板)、`_maker`(env_entity_maker)、`_script`(logic_script→outdoor_gameplay)。
  - L424–430 `postCluster>6` 抛错拒绝交付；L435–478 写完整审计 stats 到 `stats.outdoorHoldoutMechanism`。

`repo/tool/vscripts/outdoor_gameplay.nut`
- 常量 L11–19：`R697_ZONE_R=120`、`R697_ZONE_TOL=100`、`HOLD_NEED=16`、`LEAVE_RESET=6`、`RETRY_CD=8`、`REWARD_RADIUS=360`。
- L84–104 `R697_PlayerInZone`：`z0=FLOOR_Z+36`（FLOOR_Z 由 zone.z−36 反推）；`dx²+dy²≤120²` 且 `|o.z−z0|≤100`。
- L106–130 `R697_CountReward`：按 XY 半径 360u 统计奖励。
- L268–295：第 1/8 秒 `EntFire("director","ForcePanicEvent")`；守满 `EntFire("outdoor_mech_maker","ForceSpawn")`；日志前缀 `[R697][OUTDOOR]`；say 文案 ASCII。

`repo/tool/coord2map.mjs`：L21 import；L12371 `applyOutdoorSupplyPlan`；L12374 `addOutdoorHoldoutMechanism`；L12629–12630 stats 字段 `outdoorSupplyPlan` / `outdoorHoldoutMechanism`。

---

## 3. 六图只读复算（探针脚本见 `probe_*_r697.py`，JSON 产物同目录）

### 3.1 路线与站距（R666 基线，复算自 R688 VMF + JSON `route`）

| 图 | route_len (u) | lo / hi | 6 站 frac | 站间沿路间距（u） | 基线 512u 聚集 |
|---|---|---|---|---|---|
| island_c1 | 5153.4 | .1261 / .8739 | .181/.327/.473/.619/.765/.856 | 752×4 + **470** | **5** |
| island_c2 | 6593.5 | .1000 / .9014 | .159/.315/.471/.628/.784/.882 | 1031×4 + 645 | 4 |
| island_c3 | 6604.5 | .1000 / .9016 | .159/.315/.472/.628/.784/.882 | 1033×4 + 645 | 4 |
| wheat_c1 | 6523.2 | .1000 / .9004 | .159/.315/.471/.627/.783/.881 | 1018/1019×3 + 637 | 4 |
| wheat_c2 | 8387.7 | .1000 / .9200 | .160/.320/.480/.640/.800/.900 | 1342×4 + 839 | 4 |
| wheat_c3 | 6436.9 | .1010 / .8990 | .159/.315/.471/.627/.782/.880 | 1002×4 + 626 | 4 |

- 17 件/图：起点 4（急救包 / 泵动霰弹 / 手枪 / SMG）+ 站1 2 + 站2 2 + 站3 2 + 站4 2 + 站5 3 + 站6 2。
- island_c1 的 512u 聚集 5 全来自「站 5（3 件）+ 站 6（2 件）」：两站沿路 470u（欧氏 491u），5 件互落 512u。其余五图最近站距 ≥626u，均 4。

### 3.2 锚点复算 vs 生成器实际落点（**独立复算逐位一致**）

探针 3（含 propPts 避让 + H 网格 + 与生成器同式打分）复算的 6/6 锚点 XY 与生成器实际落点一致（误差 <0.1u），说明该探针可作为后续改参/换种子的离线复核工具。

| 图 | 复算 f | 实际 anchor (x, y) | 旧 z → 新 z（重建后） | 最近补给距 minS | 奖励散布 | prior postCluster → 重建后 |
|---|---|---|---|---|---|---|
| island_c1 | 0.506 | 39.12, −9.05 | 664.25 → **772.14**（floor 736.14，from_solid） | 186.8 | 60 | 6 → 6 |
| island_c2 | 0.550 | −406.42, 1489.29 | 731.92 → **737.82**（floor 701.82，from_solid，above_terrain 5.9） | 517.8 | 60 | 5 → 6 |
| island_c3 | 0.550 | −334.10, 1611.86 | 694.59（旧版，重建待） | 519.3 | 60 | 5 → 待 |
| wheat_c1 | 0.550 | 236.69, −535.51 | 409.74 | 507.8 | 60 | 6 |
| wheat_c2 | 0.560 | −305.11, 1161.55 | 344.63 | 674.9 | 60 | 4 |
| wheat_c3 | 0.551 | 373.08, 622.23 | 367.15 | 491.5 | 60 | 6 |

island_c1 前 5 候选（探针 3）：`0.5061`(minS 186.8, scatter 60) → `0.4961`(140.7, 120) → `0.4911`(119.3, 100) → `0.3661`(231.7) → `0.3611`(206.9)。合格窗（cluster≤6 且 4 件可放）仅 `[0.146,0.161]、[0.201,0.226]、[0.291,0.366]、[0.491,0.496]、{0.506}`——中段全被压缩，`0.56` 根本不可用。

### 3.3 island_c1 抬高顶面（关键发现 → 主代理已修，待重建后复核）

证据（全部只读，取自 R697 重建前 VMF / R688 baseline NAV）：
- VMF 世界刷体 bbox `0..1270 × −120..120 × 576..736`，顶面材质 `concrete/blacktop_ext_02`（另 2 组 coast_dirt/blacktop 板），覆盖旧锚点 XY；同 XY 下另有 605..640 的路面小刷体（地形 H+6 层）。
- baseline NAV：area id 182 = `400×200`，center z `736.17`，`attr 0x20000000 (+NAV_MESH_MOSTLY_FLAT)`，`spawn_attr 0`，bbox 覆盖旧锚点；最近地面层（z 600–700）NAV 区中心距锚点 97–156u。
- 旧锚点 z = 664.25（H=628.25 +36）。玩家站台面：origin ≈ 736.17+36 = 772.2 → 与 664.25 差 **107.9 > 100**（容差外，不触发）；玩家站地面层（≈H+36=664）差 ~0（但需在圈内 XY）。
- 旧锚点圈内地面层（|area.z − floor|≤100）NAV 覆盖 **15.9%**；120–240u 环带 68.6%；沿路线前向 100u 无地面 NAV。NAV BFS：起点→终点最短路径 36 跳，**不含 182**，近锚点绕经 (−150,150)z626 → (−62,338)z633 → (25,462)z633；182 从起、终两端均可到达（33 跳）。
- 修复后（重建 island_c1 stats）：`anchor z 772.14 / floor_z 736.14 / floor_surface_from_solid true / mat concrete/blacktop_ext_02 / floor_above_terrain 107.89 / frac 0.5061 / nearest 187 / post 512 聚集 6`；奖励 z：自动霰弹 738.68、急救包 736.57、管雷 741.29（台面），**弹药 631.99（地面层，delta −0.65）**。

### 3.4 NAV 圈/环带覆盖（按真实锚点 + baseline NAV；floor=anchor.z−36）

| 图 | 圈内(r≤120)地面 NAV 覆盖 | 环带(120<r≤240) | 法向连续绕行 reach（+ / −） | 沿路 ±100u 有 NAV |
|---|---|---|---|---|
| island_c1（旧锚点） | 15.9% | 68.6% | 0 / 0 | 前 False / 后 True |
| island_c2 | 100% | 100% | 380 / 380 | T / T |
| island_c3 | 100% | 93.6% | 380 / 160 | T / T |
| wheat_c1 | 100% | 100% | 380 / 380 | T / T |
| wheat_c2 | 100% | 99.1% | 380 / 380 | T / T |
| wheat_c3 | 100% | 93.0% | 380 / 340 | T / T |

- NAV 审计（`nav_audit_*_r688.json`）：六图 `spawn_attr_top` 全 0（island_c3 仅 1 个 0x2800 起点区），**无 BATTLEFIELD** → 两发 `ForcePanicEvent` 应正常按波出怪；main_share 0.9803–0.9923。
- 圈内「地面 NAV」按 `|area.center.z − floor| ≤ 100` 过滤 bbox 覆盖；这是离线近似（见 U2/U4），最终以重建后新 NAV + 实机漏点为准。

---

## 4. 平衡评审

### 4.1 件数与密度（21 件 / 路线长）

| 图 | 路线长 u | 件/1000u | 对照 |
|---|---|---|---|
| island_c1 | 5153.4 | **4.07** | city_c1 3.97（R667）；**全战役最密** |
| island_c2 | 6593.5 | 3.18 | city_c2 2.58 |
| island_c3 | 6604.5 | 3.18 | city_c3 2.58 |
| wheat_c1 | 6523.2 | 3.22 | |
| wheat_c2 | 8387.7 | 2.50 | |
| wheat_c3 | 6436.9 | 3.26 | |

- island_c1 密度 4.07 是「最短路线（5.15k）+ 固定 21 件」的结果；比 R696 city 最密图（3.97）略高。未破红线，但是后续若要再补件应先加路线/撤件。
- 出生 600u 占比（件数粗算）：4/21 = 0.190 ≤ 0.25（口径同 R661-10，未跑审计脚本）。
- metro 路线长在既有审计 JSON 未记录（r667 U5），本轮不做 metro 密度对比。

### 4.2 构成对照

| 类别 | metro（23） | city R696（基线 19/18/19 + 4 = 23/22/23） | outdoor R697（17 + 4 = 21） |
|---|---|---|---|
| 枪（T1 主武 + 手枪 + T2） | 2+1+4（T2 全异） | — | 2+1+4（**自动霰弹 ×2**、猎枪、沙漠步枪） |
| 弹药 | 6 | — | 5（−1） |
| 急救包 | 4 | — | 4 |
| 短效治疗 | 3 | — | 2（−1：止痛药、肾上腺素） |
| 投掷物 | 3 | — | 3（**管雷 ×2** + 燃烧瓶） |
| 合计 | 23 | 23/22/23 | 21 |

- 奖励 4 件套（自动霰弹/弹药/急救包/管雷）与 R696 city 一致；自动霰弹与站 2 重复、管雷与站 1 重复，属「同款折中」。若要消重：主枪换 `weapon_rifle`（M4），前提是 `SUPPLY_HULL_MIN_Z` 有该常量（缺常量会 throw，见 L344–345）。
- 户外路线更长（5.2–8.4k vs city 4.8–7.4k），弹药 5 比 metro 6 少一件可接受；短效 2 比 metro 3 少一件属可选项补差。

### 4.3 512u 聚集与红线

- 红线 ≤6：post 值 6 / 6 / 待（island c1/c2/c3）与 6 / 4 / 6（wheat）→ 全部通过，但 island_c1 是「5 基线 + 贴站奖励」贴线到 6。
- island_c1 破线原因不是 R697 造成：基线 5 是 R666 站距压缩遗留（§3.1）。R697 的奖励放在站 3 旁（187u），把站 3 的 2 件 + 4 件奖励=6 拉满。
- 建议（不裁）：R666 站 6 frac 由 0.90 改 0.92（对 island_c1 映射到 hi=0.8739，与站 5 间距 0.1094×5153≈564u > 512）；或把站 5 的肾上腺素挪到站 4。属 R666 口径，改动需重新验收补给表。

### 4.4 贴站与触发公平性

- 触发圈 r=120；island_c1 锚点距站 3 补给 186.8u（圈外沿距补给 67u）——玩家先把站 3 捡完再进圈，可接受但无余量。
- 打分式对 minSupply 只有 1.0/u 惩罚（L312–314）；探针 3 前 5 里 `0.4911`(minS 119.3)、`0.4961`(140.7) 都在合格集里，说明**换种子/换路线时会被选到「补给在圈内」的锚点**（玩家摸枪即触发警报）→ 建议加硬约束 `minSupply ≥ 150`（= R+30）。
- 触发 z 容差 100：重建后 island_c1 台面锚点 772.14，台面玩家 772±几 u 命中；地面层玩家原点 ≈664 落于 672 之下 8u → 不在区内（好，只有台面算）。**这是一个 8u 的薄余量**：若有人把 TOL 调到 ≥108 就会把地面层误算进区，建议保持 100 不动。

---

## 5. 与 R661-10 / R696 验收口径对照

| 指标 | 口径 | 基线（R666） | R697 后 | 判定 |
|---|---|---|---|---|
| 件数 | metro 23；户外 17+4 | 17/图 | 21/图 | 按户外口径成立；比 metro 少 2 |
| 随机池 | 0 | 0 | 0 | 通过 |
| 512u 聚集 | ≤6 | 4/4/4/4/4/**5** | 6/6/待（island）·6/4/6（wheat） | 通过但贴线；island_c1 基线遗留 5 |
| 出生 600u 占比 | ≤0.25 | 4/17=0.235 | 4/21=0.190（件数粗算） | 通过（未跑脚本） |
| 守点 | 16s；1/8s 两波；离 6s；冷 8s；4 件一次 | — | 实现同口径（代码核对） | 待实机 |
| 零阻挡 | 无新增阻挡刷体 | — | 只 13 个点实体 | 通过（代码核对） |

---

## 6. 风险与待验证清单（按优先级）

| # | 状态 | 风险 | 证据 / 处理 |
|---|---|---|---|
| R1 | **已修，待实机** | island_c1 高架台面：旧版锚点 z 低 107.9u → 永不触发/奖励埋台面下 | 主代理已改 topSurfaceInRange（L187–194, L324, L342–347）；重建后 stats：floor 736.14 from_solid → anchor 772.14。待实机确认触发 |
| R2 | 待验证 | island_c1 奖励跨层：3 件在台面（736.6–741.3）、弹药在 631.99 地面层 | 核查 `R697_CountReward` 是否只按 XY 统计（若是，验收数到 4 但 1 件在 100u 下）；核实弹药落点是否可下到、可拾取；建议要么换一个都在台面的偏移（例如 `0.496/0.491` 两候选全是台面 scat 100–120），要么接受跨层并写清 |
| R3 | 待验证 | island_c1 玩家/NAV 走线：baseline NAV 起终最短路径绕台体走地面（z 626–633），不含 182 | 重建后新 NAV 重跑探针 5；确认主路是否经台面；若 BOT 只走地面 → 机关对 BOT 不触发（不会卡，是可选）；玩家沿路面刷体是否上台面需实机 |
| R4 | 待验证 | 重建后 island_c3 / 新 NAV 的圈/环带覆盖未测 | 本轮按提示未深挖；新 NAV 出后重跑 `probe_nav_round_zone_r697.py`（把 ANCHORS 换成新 stats 的 x,y,z 即可） |
| R5 | 待验证 | 信标：beacon z=anchorZ+160（重建后 772+160=932，在台面上方 196u），scale 1.5、GlowProxySize 10 | 海岛白昼/麦田黄昏背景下的可读性与是否整屏雾（R696 曾因过低出绿屏雾）需实机截图 |
| R6 | 记录 | island_c1 基线 512 聚集=5（R666 遗留） | 不在 R697 范围；建议后续按 §4.3 最小修 |
| R7 | 记录 | 打分式没有 minSupply 硬约束 | 建议 `minSupply ≥ 150`（§4.4） |
| R8 | 记录 | `tryCompactRewards` 选位只校验 `H(x,y)` 有限（L272），未校验该点 `surfaceAt` 是否有效；奖励 z 在 L342–347 才取 surfaceAt 并可能 throw | 建议在选位时也 `surfaceAt` 预筛，避免个别种子在奖励点缺刷体顶面时整图 throw |
| R9 | 记录 | 基线站 13 件仍用 `H+8`（L141），未套 surfaceAt | island/wheat 站点目前都在地面层（站 3/4 在台体外）；若后续路线改动让站点压到高架，建议同口径套 surfaceAt |

---

## 7. 建议清单（本学习线建议，非主代理裁定）

1. `outdoor_supplies.mjs` 锚点打分/过滤加硬约束：`minSupply ≥ R697_ZONE_R + 30`（150u），或在 `clusterAfter≤6` 前加 `if (minSupply < 150) continue;`。
2. island_c1 站 6 frac 0.90→0.92（或 `STATIONS` 支持按图微调），把站 5↔6 从 470u 拉到 ≥512u。
3. 奖励 4 件套若 `SUPPLY_HULL_MIN_Z` 有 `weapon_rifle`，把主枪换 M4 以消除自动霰弹 ×2（管雷 ×2 可保留，清尸潮手段）。
4. 重建后复跑：`probe_outdoor_anchor_scan_props_r697.py`（需重导 R697 锚点数据）→ `probe_nav_round_zone_r697.py`；重点看 island_c1 新锚点圈/环带覆盖与老锚点 15.9% 是否改善。
5. 实机验收项：island_c1 站台面触发（±100 容差、8u 薄余量）、奖励 4 件可拾取（含下层弹药）、信标在三图可见、`[R697][OUTDOOR]` 日志 4 件 delta=4、无绿屏雾。

---

## 8. 本线产物与探针（均在 `D:\L4D2_Work\_r697_study\`）

- `study.md`（本文件）、`sources.json`（来源清单与不确定度）
- 探针脚本（只读，可复跑）：
  - `probe_outdoor_baseline_r697.py` → `probe_outdoor_baseline_r697.json`（六图基线 17 件、route、站 range、512 聚集）
  - `probe_outdoor_anchor_scan_r697.py` → `probe_outdoor_anchor_scan_r697.json`（同式扫描，未建模 prop）
  - `probe_outdoor_anchor_scan_props_r697.py` → `probe_outdoor_anchor_scan_props_r697.json`（加 propPts，6/6 命中实际锚点）
  - `probe_nav_lateral_r697.py` / `_v2.py` → `probe_nav_lateral_r697*.json`（NAV 法向覆盖/绕行）
  - `probe_nav_round_zone_r697.py` → `probe_nav_round_zone_r697.json`（实际锚点的圈内/环带/沿路 NAV 覆盖）
- 只读依据：R688 六图 VMF/JSON/gen.stats/nav、R697 重建后 `out_r697` 的 gen.stats、`repo/reports` 中 R656/R661/R666/R667/R670 报告、`repo/tool` 的 R697 WIP 代码（详见 `sources.json`）。

## 9. 不确定度说明（诚实标注）

- U1：island_c3 重建尚未完成，其锚点/聚集数字来自旧版 VMF（无 gen.stats 字段），重建后以新 stats 为准。
- U2：§3.4 的 NAV 圈/环带数字用 R688 baseline NAV + 旧锚点 z 算出；island_c1 重建后锚点移到 736 台面，新 NAV 未出，**不能直接引用 15.9% 于新锚点**。
- U3：`R697_CountReward` 的 360u 是否含 z 未逐行核实（L120 只见 `dx*dx+dy*dy`，疑似仅 XY）。
- U4：探针 H 为 terrain 双线性近似（与补给 z−8 校验 max err 16.5–57.4u、median 5.7–24.2u），只用于 XY/聚集复算与粗横断面，**不作高度结论**；真实高度以生成器 surfaceAt/stats 为准。
- U5：island_c1 台面（NAV 182）是否就是策划主路尚未定论（baseline NAV 最短路径绕地面、不含 182；182 虽两端可达）→ 需实机。
- U6：本线按提示未读 QUEUE/STATE，R697 验收口径来自主代理通知与仓库 WIP 代码。
