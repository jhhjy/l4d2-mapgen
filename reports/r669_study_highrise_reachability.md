# R669 只读学习报告：L4D2 补给点可达性与物理落点规则（附 highrise 三关核查清单与验收阈值）

- 日期：2026-12-28（R669）
- 性质：**只读**学习/审计线（未执行 guard.ps1，未读写 autopilot 的 STATE/QUEUE，未编译、未启动游戏、未做 git 写操作、未改仓库文件；仅写本报告与本目录 `study_highrise_reachability_sources.json`）
- 对象：highrise（city 主题）c1 / c2 / c3 的 `urbanSupplyPlan` 7 站 × 2 件 = 14 件/图（合计 42 件）确定性补给
- 方法：读本机 L4D2 源码（`D:\L4D2_Work\l4d2_src\l4d2_src-main`）+ 读仓库生成器源码（`D:\L4D2_Work\repo\tool`）+ 读游戏 VPK/mdl 头 + 对 R668 输出 VMF/BSP 做只读探针（BSP leaf 点实体判定，逐 0.05u 步进）
- 约定：文中每个数字后括注来源编号（S-01…S-16，见 §12）；**“事实”**与**“建议/阈值”**分节标注

---

## 0. 关键结论（先看这里）

1. **【严重·实测事实】三图 42 件新补给全部“整件埋进可走地面以下”，不是贴地偏差，而是 12u / 32u 级埋深。**
   - 依据：对 `highrise_c{1,2,3}.bsp` 做 world-leaf 点实体判定（S-12）：42 件的 VMF origin 点**全部落在实心刷（地面薄板）内部**；其上方第一个非实心高度（即真实可走/碰撞顶面）比 origin 高 **12.00u（道路）**、**13.60u（c3 st1 弹药，坡段）**、**32.00u（c3 st2 两件，塔基广场铺装）**（S-12 表见 §6）。
   - 叠加模型碰撞盒（S-11，从 `pak01_dir.vpk` 读 MDL hull）：所有 9 类物品的 hull 上界只有 origin+2.06 ~ +8.99u，**埋 12u 后顶面仍在地面以下 3.0~9.9u**；埋 32u 后在地面以下 23.0~29.9u（§4 表）。→ 视觉不可见，且 `+use` 的视线 trace 会被地面挡住（§3 规则），**按源码逻辑无法拾取**。
   - 根因（事实）：`urban_supplies.mjs` 用 `z = H(x,y) + 8`（S-08:143/158/176/189）；而 city 实际可行走顶面是 车道 `H+ROAD_LIFT(20)`（S-09:8267、6347-6351，BSP 实测 H+20）与 人行道/路缘 `zt+16+CURB_H ≈ H+38`（S-09:6378、6404）、塔基广场 `gz = H+40`（S-09:9320；实测 503 = 463+40）。
2. **【严重·实测事实】c3 站 2 两件 fallback 落在塔基广场铺装面（实测顶面 z=503），埋深 32.00u**：自动霰弹枪 (-25.53, 104.48)（offset 0，中线）、弹药 (-125.78, 170.43)（offset 120）（S-12）。修 z 时必须用广场面 503，而不是用车道面 483（§7）。
3. **【事实】11 件“中线点位”（c1×4 / c2×3 / c3×4）不阻挡通行**：`weapon_*_spawn` 是 SOLID_NONE 点实体（S-06、S-07），不参与物理阻挡；它们的问题只在 z 埋深（10/11 件 dz=12.00；c3 站 2 自动霰弹枪 32.00，位于广场面）与“压在中线”的审美/交互风险（§8）。
4. **【事实】L4D2 拾取判定不是“看到就自动捡”**：`player_use_radius` 默认 **96u**（S-03:58），测距中心是 **玩家 XY + 眼高 z（站立 62 / 蹲 44）**（S-04:229、S-05:2734-2740），量到**实体 OBB 最近点**（S-04:395-408），再做**视线 trace**（S-04:527-547）与**视角圆锥 cos ≥ 0.82（≈34.9°）**（S-03:56、S-04:514）。
5. **【建议】最小修复（仅改 z，不改 xy）**：`z_item = surface_top(x,y) − hullMin.z`（取 BSP/实际顶面；可 +0.1~0.5u 防共面）。按此公式（surface_top 取实测面：c1 440 / c2 500 / c3 车道 483、坡段 484.6、广场 503）：道路面 40 件 → 如 c3 为 483+1.16~5.33u（即 484.16~488.33），c3 坡段 1 件 → 484.60+1.16=485.76；c3 站 2 两件 → 505.29 / 504.16（§10）。

---

## 1. 取证方法（可复核）

| 编号 | 方法 | 关键点 |
|---|---|---|
| M1 | 读 L4D2 源码常量 | 玩家 hull、view、使用半径、步高、模型碰撞盒来源（S-01~S-07） |
| M2 | 读仓库生成器源码 | 补给落点算法、7 站配置、城市地面/塔基高程公式（S-08~S-10） |
| M3 | VPK 只读探针（Python 内存解析，不落盘） | `pak01_dir.vpk` 目录树 + `scripts/weapon_*.txt` 的 `worldmodel/playermodel/AddonModel` → MDL studiohdr `hull_min/hull_max`（偏移 104/116，MDL ver 49）（S-11） |
| M4 | BSP leaf 点实体判定（只读） | `VBSP` v21：lump1 planes / lump5 nodes / lump10 leafs（leaf 32B，contents at +0）；`node>=0` 走 BSP 树，`contents & 1` 判实心（S-12） |
| M5 | VMF 实体邻近扫描（只读） | 200u 内是否存在 prop_static / prop_dynamic / 门等可能遮挡物（S-12） |
| M6 | 路线折线投影（只读） | sidecar `route` 折线：偏离值、沿程、到最近节点距离（S-12） |

> 交叉对照：`D:\L4D2_Work\_r669_work\audit_supply_surface_probe.py`（另一条线同轮写的只读探针，走 VMF 世界刷体几何）与本报告 BSP 结论方向一致，可互为复核（S-16）。

---

## 2. 事实 A：玩家碰撞盒、视线与移动阈值（L4D2 / TERROR 分支）

| 项 | 数值 | 来源 |
|---|---|---|
| 站立 hull | X/Y ±16（宽 32）× Z 0..71（高 71） | S-01:97-98 `Vector(-16,-16,0)`/`(16,16,71)` |
| 蹲伏 hull | ±16 × Z 0..55（高 55） | S-01:100-101 |
| 站立眼高 | 62（= 站立 view offset） | S-01:95 |
| 蹲伏眼高 | 44（duck view） | S-01:103 |
| 步高上限 | **sv_stepsize = 18**（TERROR 分支；非 TERROR 为 24） | S-02:63 vs 65 |
| 1 段楼梯/台阶（外部佐证） | 最大可越 18u；大门口径 56×104u；常规走廊 64 宽×128 高；45° 斜走廊需 ≥46u 净宽（AXBB 对角 45.25u） | S-14 |
| 官方尺寸表另一版 | 站立 71/72、蹲 56、宽 32/33、眼 62/44（两份 VDC 版本 1u 级差异） | S-14 |
| 塔内门洞净宽 | `doorW = 56`（塔内门洞，与 gate doorClearWidth=56 口径一致） | S-10:21 |
| 塔内层高/大堂 | `floorH = 144`；1F 大堂 z0..288（挑高）；2F 288 起每层 144；8F 止 1296；天台 2220 | S-10:22-23、28-37 |

**推导（基于 S-01/S-10/S-14）**：玩家 32 宽穿 56 门洞，左右各余 12u；45° 走向至少需 46u（对角 45.25u）。因此放在门洞/墙角附近时，站姿中心到门框边需留 ≥16u（半宽）+ 余量。

---

## 3. 事实 B：+use 拾取 / 使用判定规则（`CTerrorPlayer::FindUseEntity`）

| 规则 | 数值/公式 | 来源 |
|---|---|---|
| 使用半径 | `player_use_radius` 默认 **96**（`PLAYER_USE_RADIUS` 宏=该 cvar） | S-03:58、baseplayer_shared.h:16；外部佐证 S-15 |
| 视角圆锥 | `z_use_tolerance` 默认 **0.82** → arccos(0.82) ≈ **34.9°**；若手里拿着可丢物则收紧至 0.98 | S-03:56、S-04:164-168、514 |
| 测距中心 | `searchCenter = EyePositionZOnly` = (玩家 origin.x, origin.y, EyePosition.z)（站立 = 脚底+62） | S-04:229、S-05:2734-2740 |
| 候选枚举 | 球查询半径 `flUseRange + 32` = **128u**（非固体实体也入列：`IsUseableEntity`） | S-04:320、226 注释 |
| 距离判定 | `CollisionProp()->CalcSqrDistanceFromPoint(searchCenter)` 到 **OBB 最近点** 的平方 ≤ `96²` | S-04:395-408 |
| 落点取样 | 若 `SOLID_OBB` 用射线-OBB 求交，否则射线-AABB 求交；取 `CalcNearestPoint(testPos)` 作为 `point` | S-04:435-481 |
| 视角判定 | `dot(dir, forward) < flTolerance` 则跳过（`dir = normalize(point − searchTraceCenter)`） | S-04:508-515 |
| 遮挡判定 | `UTIL_TraceLine(searchTraceCenter(=EyePosition), point, useableContents, occlusionFilter)`：`fraction==1.0` 或命中实体本身才算通过；否则再试 trace 到 `WorldSpaceCenter()` | S-04:227、527-547 |
| 先判箭头命中 | 先沿 `useForward = forward×96` 做一次 `UTIL_TraceLine`，命中可互动物优先 | S-04:221-235、262-308 |
| 实体碰撞盒来源 | `CWeaponSpawn::Spawn → SetModel(GetWeaponModel())`（S-07:108）→ `CBaseEntity::SetModel → UTIL_SetModel → modelinfo->GetModelBounds(mod, mins, maxs) → SetMinMaxSize`（S-06:util.cpp 1419-1425）→ 即 **MDL studiohdr 的 hull_min / hull_max** | S-06、S-07 |
| 实体是否固体 | `CBaseEntity` 构造默认 `SetSolid(SOLID_NONE)`、碰撞边界 (0,0,0)（baseentity.cpp:631、641）；`itemweaponspawn.cpp` 全文**无** `SetSolid`/`SetCollisionBounds` 调用 → 补给点实体 **SOLID_NONE，不阻挡玩家/BOT 走位** | S-06、S-07 |
| 弹药堆模型 | `weapon_ammo_spawn` 默认模型 `models/props/terror/ammo_stack.mdl`（itemweaponspawn.cpp:1317） | S-07 |

**推导（基于 S-04/S-05，仅作量级参考）**：设物品 hull 顶在脚底面以上 `h≈8u`（如燃烧瓶 8.99、急救包 8.11、弹药 6.11），站立时测距中心到 hull 顶的竖直差 = 62−8 = 54u，则水平方向可及半径 ≈ √(96²−54²) ≈ **79.4u**（站立）/ √(96²−36²) ≈ **89.0u**（蹲伏 44−8=36）；若物品贴地正确（hull 顶 ≈ 地面+6~9u），在 3D 距离上**完全不是问题**，真正的硬门槛是**视线遮挡**：埋进地面后 eye→hull 最近点的 trace 必先命中地面刷（§6 探针已证实 origin 在地面刷体内），`trCheckOccluded.fraction<1` 且 `m_pEnt≠pObject`，两次 trace 均失败 → 不可拾取。

---

## 4. 事实 C：9 类补给实体的模型、碰撞盒（MDL hull）与“贴地正确 z”

数据来源：S-11（`pak01_dir.vpk` 内 `scripts/weapon_*.txt` 的 worldmodel/AddonModel/playermodel → `pak01_00x.vpk` 的 `.mdl` studiohdr，MDL ver 49，hull = offsets 104..128）。
单位：Source units（1u≈1 英寸）。hull 以**实体 origin 为原点**（实体 angles 为 `0 yaw 0`，见 urban_supplies.mjs:281）。

| 补给类 | 模型文件 | hull.x | hull.y | hull.z（下/上） | 尺寸(宽×深×高) | 贴地 z（= surface_top − hullMin.z）示例：道路 483 / 广场 503 |
|---|---|---|---|---|---|---:|---:|
| weapon_ammo_spawn | `models/props/terror/ammo_stack.mdl` | −12.88..12.94 | −16.80..16.98 | −1.16 / +6.11 | 25.82×33.78×7.27 | 484.16 / 504.16 |
| weapon_first_aid_kit_spawn | `models/w_models/weapons/w_eq_medkit.mdl` | −2.89..2.89 | −6.14..6.04 | −0.18 / +8.11 | 5.77×12.17×8.29 | 483.18 / 503.18 |
| weapon_pain_pills_spawn | `models/w_models/weapons/w_eq_painpills.mdl` | −1.66..1.80 | −1.74..1.73 | −0.25 / +6.25 | 3.46×3.47×6.50 | 483.25 / 503.25 |
| weapon_adrenaline_spawn | `models/w_models/weapons/w_eq_adrenaline.mdl` | −1.24..1.36 | −4.50..7.23 | −0.46 / +2.06 | 2.60×11.73×2.51 | 483.46 / 503.46 |
| weapon_pipe_bomb_spawn | `models/w_models/weapons/w_eq_pipebomb.mdl` | −1.63..1.76 | −1.47..1.95 | −4.90 / +7.61 | 3.39×3.41×12.51 | 487.90 / 507.90 |
| weapon_molotov_spawn | `models/w_models/weapons/w_eq_molotov.mdl` | −2.01..2.01 | −2.00..2.81 | −5.25 / +8.99 | 4.02×4.80×14.24 | 488.25 / 508.25 |
| weapon_autoshotgun | `models/w_models/weapons/w_autoshot_m4super.mdl` | −9.46..31.02 | −1.00..0.80 | −2.29 / +5.46 | 40.49×1.80×7.74 | 485.29 / **505.29** |
| weapon_hunting_rifle | `models/w_models/weapons/w_sniper_mini14.mdl` | −8.11..30.42 | −1.71..0.98 | −1.89 / +7.35 | 38.54×2.69×9.24 | 484.89 / 504.89 |
| weapon_rifle_desert | `models/w_models/weapons/w_desert_rifle.mdl` | −8.02..27.15 | −1.22..1.43 | −5.33 / +7.56 | 35.17×2.65×12.89 | 488.33 / 508.33 |

**要点（事实）**：
- 枪类世界模型长 35~40u（x 向），原点在枪身中段偏后（x 从 −8~−9 到 +27~+31）；管雷/燃烧瓶/步枪的 hull 下界为负（−4.90/−5.25/−5.33）→ **origin 必须比地面高出 4.9~5.33u 才是贴地**，不是“origin 贴地”。
- 所有 9 类的 hull 上界都 < 9u：**任何 ≥9u 的埋深都会导致整件不可见**。
- 埋深 12u 时，各类 hull 顶相对地面的净高度（calc）：弹药 −5.89、急救包 −3.89、药片 −5.75、肾上腺素 −9.94、管雷 −4.39、燃烧瓶 −3.01、自动霰弹 −6.54、猎枪 −4.65、沙漠步枪 −4.44（= hullMax.z − 12，S-11 计算）；埋 32u 时：−25.89 / −23.89 / −25.75 / −29.94 / −24.39 / −23.01 / −26.54 / −24.65 / −24.44。

---

## 5. 事实 D：highrise 三关结构 与 2D 路线站点

### 5.1 塔内结构（S-10）
- 塔尺寸：标准层 1600×1600（half 800）、核心筒 720×720（coreHalf 360）、环廊 128u（ringInner 360 → ringOuter 488）、外围房间进深 312u、墙厚 16u、门洞净宽 **56u**、层高 **144u**（S-10:14-25）。
- 楼层表（相对地面 z0/z1）：F1 0–288（大堂挑高）/ F2 288–432 / F3 432–576 / F4 576–720 / F5 720–864 / F6 864–1008 / F7 1008–1152 / F8 1152–1296；1296 以上不开放塔身；天台 **2220**（S-10:28-37、23-24）。
- 电梯停靠（`ELEV_STOPS`，相对地面）：1F 0 / 3F 432 / 4F 576 / 6F 864 / 8F 1152 / 天台 2220；**2F/5F/7F 无停靠**（S-10:46-53）。
- 单向落差洞口（`DROP_HOLES`，96×96）：F2 [-640,-640]、F4 [640,640]（S-10:40-43）。
- 塔位/标高（三关）：c1 塔心 (-1200,1200) gz=460；c2 (-1200,1200) gz=520；c3 (-1200,800) gz=503（S-12 gen.stats `cityTowerPlaced`；gz=round(H(塔心))+40，S-09:9320）。塔基登记 obstacles 为 ±800（S-09:9322）；**更外圈还有城市中心预留 AABB ±1370**（S-09:9166）——这是 c3 站 2 触发 fallback 的直接原因。
- 塔内实测：c3 塔心 (-1200,800) 处 BSP 实心顶面 502.75/503（= gz，F1 大堂地坪）（S-12）。

### 5.2 2D 路线站点（`urban_supplies.mjs`，S-08）
- 只对 city/highrise 生效（`metro/maze/island/farm` 跳过）（S-08:200）。
- 7 站，每站 2 件：`[ammo, pipe_bomb] / [autoshotgun, ammo] / [first_aid_kit, pain_pills] / [hunting_rifle, ammo] / [first_aid_kit, molotov] / [adrenaline, pipe_bomb] / [rifle_desert, ammo]`（S-08 顶表 1-59 行）。
- 站区间留安全区：`lo=max(0.10, min(0.40, 650/routeLen))`、`hi=min(0.92, max(lo+0.35, 1−650/routeLen))`（S-08:113-119）。三关 `station_range`：c1 0.1357~0.8643（路线长 4788.3u）；c2 0.1~0.9069（6979.1u）；c3 0.1~0.9117（7361.0u）（S-12 stats；与 S-13 一致）。
- 落点搜索：法向偏移候选 `offs=[offBase, …, 120, 165, 0, 45]`、沿程 `[0, ±42, ±84, ±120]`；每候选查 `inRegion` → `inBuilding(x,y,26)` → `occFree(x,y,38)` → `tooClose(<120u)`（S-08:131-163）。
- 第二层兜底（fallback）：`fbOffs=[0,±30,±60,±90,±120,±150]`、`fbAlongs=[0,±40,±80]`；**跳过 inBuilding**、只查 `inRegion + occFree(x,y,22) + tooClose(120)`；命中即 `fallback_used=true`（S-08:166-181）。
- 第三层：沿路线中线严格取点（`offset=0`）（S-08:182-193）。
- **所有落点 z 一律 `H(x,y)+8`**（S-08:143/158/176/189）。
- 实体 angles：`0 yaw 0`，yaw 为路线切向（S-08:268、281）。

### 5.3 城市地面真高（S-09，实测 S-12 对照）
| 面 | 代码口径 | 三关实测 BSP 顶面（S-12） |
|---|---|---|
| 主车道（可走面） | `H + ROAD_LIFT(20)`（S-09:8267、6347-6351） | c1 H=420→440；c2 H=480→500；c3 H=463→483（c3 st1 弹药处坡段 484.6） |
| 路缘/人行道带 | `zt+16+CURB_H ≈ H+38`（S-09:6378、6404；注释 6347/9317） | 未逐点采样（落点均在车道内，offset 85~190 < 车道半宽） |
| 塔基广场/大堂地坪 | `gz = round(H(塔心))+40`（S-09:9320） | c3 塔心 503 及 c3 站 2 两点 503 |
| 补给当前 z | `H+8`（S-08:143 等） | c1 428 / c2 488 / c3 471 |

> 车道半宽：`R603_STREET_SPEC`（S-09:6231-6232）给出 3.5m×2 车道 + 0.35m 路缘 + 4.0m 人行道；站点 `offBase=min(175, max(85, pref+itemIdx*42))`、`pref=min(190, max(85, roadHalf*0.42))`（S-08:127-133），故落点都在车道面（H+20）上，只有 c3 站 2 落进广场面。

---

## 6. 实测表：42 件落点 vs 实际可走顶面（BSP leaf 探针，S-12）

> 判据：以 VMF origin (x,y,z) 在 BSP world leaf 做点实体判定；`inside=True` 表示该点位于实心刷体内；`top` 为从 origin 向上步进 0.05u 的首个非实心面（真实碰撞/行走面）；`dz = top − z`。
> 设备口径：三图 BSP 取自 `D:\L4D2_Work\_r668_work\out_r668\highrise\highrise_c{1,2,3}.bsp`（R668 打包产物，世界刷体与 VMF 前缀一致，S-13 审计）。

| 图 | 站 | 物品类 | 坐标 (x,y) 两件 | origin z | inside | 顶面 top | 埋深 dz |
|---|---:|---|---|---:|---:|---:|---:|
| c1 | 1 | ammo / pipe | -309.79,-584.88 / -183.68,-568.75 | 428 | True | 440.00 | 12.00 |
| c1 | 2 | autoshotgun / ammo | 166.66,-859.96 / 275.31,-926.00 | 428 | True | 440.00 | 12.00 |
| c1 | 3 | medkit / pills | 713.82,-802.49 / 839.93,-786.36 | 428 | True | 440.00 | 12.00 |
| c1 | 4 | hunting_rifle / **ammo（中线）** | 1272.75,-1109.34 / **1203.41,-948.67** | 428 | True | 440.00 | 12.00 |
| c1 | 5 | medkit / **molotov（中线）** | 1614.48,-580.66 / **1606.69,-774.62** | 428 | True | 440.00 | 12.00 |
| c1 | 6 | adrenaline / **pipe（中线）** | 2233.57,-694.68 / **2164.23,-534.00** | 428 | True | 440.00 | 12.00 |
| c1 | 7 | desert_rifle / **ammo（中线）** | 2575.30,-165.99 / **2644.64,-326.67** | 428 | True | 440.00 | 12.00 |
| c2 | 1 | ammo / pipe | -120.43,-897.95 / -49.75,-792.26 | 488 | True | 500.00 | 12.00 |
| c2 | 2 | autoshotgun / ammo | 656.88,-526.21 / 778.03,-487.66 | 488 | True | 500.00 | 12.00 |
| c2 | 3 | medkit / pills | 1229.86,117.28 / 1300.53,222.97 | 488 | True | 500.00 | 12.00 |
| c2 | 4 | hunting_rifle / ammo | 1493.76,103.01 / 1433.50,322.94 | 488 | True | 500.00 | 12.00 |
| c2 | 5 | medkit / **molotov（中线）** | 2407.65,1798.50 / **2560.77,1713.77** | 488 | True | 500.00 | 12.00 |
| c2 | 6 | adrenaline / **pipe（中线）** | 2903.22,1971.20 / **2750.10,2055.92** | 488 | True | 500.00 | 12.00 |
| c2 | 7 | desert_rifle / **ammo（中线）** | 3005.95,2879.73 / **3159.07,2795.00** | 488 | True | 500.00 | 12.00 |
| c3 | 1 | ammo / pipe | -589.13,-597.52 / -690.17,-674.69 | 471 | True | **484.60** / 483.00 | **13.60** / 12.00 |
| c3 | 2 | **autoshotgun（fallback，中线）** / **ammo（fallback，off 120）** | **-25.53,104.48 / -125.78,170.43** | 471 | True | **503.00** | **32.00** |
| c3 | 3 | medkit / pills | 396.06,899.91 / 426.93,1023.24 | 471 | True | 483.00 | 12.00 |
| c3 | 4 | hunting_rifle / ammo | 1030.67,1555.19 / 1131.72,1632.36 | 471 | True | 483.00 | 12.00 |
| c3 | 5 | medkit / **molotov（中线）** | 1715.98,2106.81 / **1776.94,1942.77** | 471 | True | 483.00 | 12.00 |
| c3 | 6 | adrenaline / **pipe（中线）** | 2678.00,2090.92 / **2617.04,2254.96** | 471 | True | 483.00 | 12.00 |
| c3 | 7 | desert_rifle / **ammo（中线）** | 3396.18,2731.19 / **3457.13,2567.15** | 471 | True | 483.00 | 12.00 |

**汇总（事实）**：42/42 件 `inside=True`；dz 分布：**39 件 12.00u**、1 件 13.60u（c3 st1 弹药，坡段）、**2 件 32.00u**（c3 st2）。地下板厚参考：c1 车道板 415.75–440（24u 厚）、c3 广场板 458.75–503（44u 厚）（S-12 层厚探测）。

**对照复核**：c3 st2 的 `ammo` 在 VMF 附近 200u 内只有 `light/light_spot/infodecal/info_zombie_spawn(city_manual_mob_3)/env_cubemap` 等非阻挡实体；`c3 st5/6/7` 中线点 200u 内只有灯与贴花，**无 prop_static/prop_dynamic 阻挡**（S-12，M5）。

---

## 7. c3 站 2 两件 fallback 核查清单（逐项）

背景（S-12/S-13）：站 2 路线点 frac=0.2623、(x,y)=(-25.53,104.48)（站 2 第一件 offset=0 即路线点本身）；第二件 offset=120（法向 +120u）→ (-125.78,170.43)。两件均 `fallback=True`。原因：城市中心预留 AABB `[-2570,170]×[-570,2170]`（S-09:9166，塔心 (-1200,800) ±1370）覆盖该处 → 第一层 `inBuilding(x,y,26)` 必拒；第二层跳过 inBuilding，首个候选 `fbOffs[0]=0` 命中（第二件因 tooClose(<120u) 跳过 0/±30/±60/±90 后命中 120）。

| 编号 | 检查项 | 现状（实测/计算） | 验收阈值 | 当前判定 |
|---|---|---|---|---|
| C3-2-01 | 实际地面顶面 | 503.00（两件一致，塔基广场铺装；= H+40；H=463） | 记录即可 | 事实 |
| C3-2-02 | origin z vs 地面 | z=471 → 埋深 **32.00u** | dz ≤ 1.0u（见 H1） | **FAIL** |
| C3-2-03 | 模型可见性 | 霰弹 hull 顶 471+5.46=476.46（顶面下 26.54u）；弹药 471+6.11=477.11（顶面下 25.89u） | hull 顶 ≥ 地面 +0.05u（H2） | **FAIL** |
| C3-2-04 | 贴地正确 z | 霰弹 505.29、弹药 504.16（= 503 − hullMin.z） | 与 H1 一致 | 建议值 |
| C3-2-05 | 与塔体/**建筑**占位 | 塔基 obstacles 为 x∈[-2000,-400]×y∈[0,1600]（S-09:9322）；两点 x=-25.53/-125.78 → 距塔东墙 **374.47u / 274.22u**，在塔外 | ≥ 32u（建议 40u） | PASS |
| C3-2-06 | 塔基广场半径 | 距塔心 (-1200,800) 水平距：p1 **1364.9u**、p2 **1245.0u**（广场家具环 r=1120，S-09/city_center.mjs:89） | 记录 | 在广场/外环铺装 |
| C3-2-07 | 两件间距 | 120.00u（= tooClose 阈值边界，`<120` 才算过近，S-08:138） | ≥120u（建议留 ≥10u 余量） | PASS（零余量） |
| C3-2-08 | 邻近阻挡物（200u） | 无 prop_static/prop_dynamic；仅灯光/贴花/`info_zombie_spawn city_manual_mob_3`（134.6u）/`env_cubemap`（175.4u） | 200u 内无固体 prop/门 | PASS |
| C3-2-09 | 站立净空（hull 32×32×71） | **待脚本算**（需在 503 顶面上做 5 点净空，见 R1；本报告只验到 503 是实心顶、504 点为空） | 503..574 无实心（除地面） | 待核 |
| C3-2-10 | NAV 连通 | **未核**（NAV 需由 .nav 或游戏内 nav 数据判定） | 32u 内有同层 NAV area | 待核 |
| C3-2-11 | 车道/广场占位性质 | 该点不是车道（车道顶面 483，此处 503）→ 不存在“挡车道”；但广场是玩家/BOSS 走位区 | 不压门洞/不平整处 | 记录 |
| C3-2-12 | 是否在刷怪点/触发区 | 距 `city_manual_mob_3` 134.6u；距 env_cubemap cm_street_entry 175.4u | ≥120u 为宜（建议） | PASS |

---

## 8. 三图“中线点位”11 件核查清单

定义：`offset = 0` 的落点（含 c3 站 2 自动霰弹枪，它同时在 fallback 里）。清单：c1 站 4 弹药 / 站 5 燃烧瓶 / 站 6 管雷 / 站 7 弹药；c2 站 5 燃烧瓶 / 站 6 管雷 / 站 7 弹药；c3 站 2 自动霰弹枪 / 站 5 燃烧瓶 / 站 6 管雷 / 站 7 弹药（S-12 stats）。

| 图 | 站 | 物品 | x | y | z | 地面 top | dz | 偏离路线折线 | 到最近路线节点 | 判定 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| c1 | 4 | ammo | 1203.41 | -948.67 | 428 | 440.00 | 12.00 | 0.00u | 75.8u | z FAIL |
| c1 | 5 | molotov | 1606.69 | -774.62 | 428 | 440.00 | 12.00 | 0.00u | 515.0u | z FAIL |
| c1 | 6 | pipe_bomb | 2164.23 | -534.00 | 428 | 440.00 | 12.00 | 0.00u | 1122.2u | z FAIL |
| c1 | 7 | ammo | 2644.64 | -326.67 | 428 | 440.00 | 12.00 | 0.00u | 824.4u | z FAIL |
| c2 | 5 | molotov | 2560.77 | 1713.77 | 488 | 500.00 | 12.00 | 0.00u | 1374.3u | z FAIL |
| c2 | 6 | pipe_bomb | 2750.10 | 2055.92 | 488 | 500.00 | 12.00 | 0.00u | 1765.3u | z FAIL |
| c2 | 7 | ammo | 3159.07 | 2795.00 | 488 | 500.00 | 12.00 | 0.01u | 931.6u | z FAIL |
| c3 | 2 | autoshotgun | -25.53 | 104.48 | 471 | 503.00 | **32.00** | 0.01u | 1851.3u | z FAIL（广场） |
| c3 | 5 | molotov | 1776.94 | 1942.77 | 471 | 483.00 | 12.00 | 0.00u | 837.4u | z FAIL |
| c3 | 6 | pipe_bomb | 2617.04 | 2254.96 | 471 | 483.00 | 12.00 | 0.00u | 1733.6u | z FAIL |
| c3 | 7 | ammo | 3457.13 | 2567.15 | 471 | 483.00 | 12.00 | 0.00u | 948.7u | z FAIL |

**中线点位的专门核查（事实+阈值）**
1. **不阻挡**：`weapon_*_spawn` 为 SOLID_NONE（S-06:baseentity.cpp:631；S-07 无 SetSolid）→ 不挡玩家、BOT、门、车；`EntitySphereQuery` 仍能收录非固体可用实体（S-04:226-235、320）。
2. **不在路口/转弯**：11 件到最近路线折点距离最小 75.8u（c1 站 4），其余 ≥ 515u（S-12，M6）→ 均位于直线路段中点，压在“双黄线/路中”上；建议保持在直段且距折点 ≥ 60u（建议值）。
3. **周边无 props**：c3 站 5/6/7 中线点 200u 内仅 light/light_spot/infodecal（S-12，M5），无 prop_static/prop_dynamic。
4. **z 必须随车道面修正**：车道面 = H+20（S-09:6347-6351；实测 483/500/440）→ 中线件的正确 z 见 §10 表（如 c3 燃烧瓶 488.25）。
5. **“压中线”剩余影响**：实体本身无碰撞，不挡路；但视觉上物品躺在路线正中，且 BOT 沿中线行走时脚下会经过物品（无碰撞、无副作用）；清理建议：可接受，或改回法向 85~127u（需先修 z 后再走图）。

---

## 9. 通用验收阈值（建议；每条阈值都标了依据）

> 编号供脚本化审计使用；括号内为“依据来源”。这是**建议标准**，不是现有代码已有检查——现有 `audit_urban_supply_r668.py` 只查数量/路线距离/世界刷体哈希，**未查高度、净空、视线**。

### H（高度/可见/贴地）
- **H1 贴地误差**：`| z_item − (surface_top − hullMin.z) | ≤ 1.0u`（surface_top 取 BSP leaf 实测；hull 取 MDL，S-11）
- **H2 不得整件埋没**：`z_item + hullMax.z ≥ surface_top + 0.05u`（hull 上界最高仅 8.99u，S-11；埋 12u 即挂）
- **H3 不得悬空**：`z_item + hullMin.z ≤ surface_top + 3.0u`（避免肉眼可见的浮空；枪类每侧厚度仅 1.8~2.7u，S-11）
- **H4 落点面平整**：在 (x,y) 与 (±16,±16) 4 角共 5 点，BSP 顶面高差 ≤ 4u（排除坡边/路缘/广场台阶边）；top 必须等于该站类型面（车道 H+20；广场/人行道 H+38~40）
- **H5 面型一致**：若落点落在 `zt+16+CURB_H`（≈H+38）或塔基 gz（H+40）面，必须以该面为基准，不得用 H+20

### R（可达/站位）
- **R1 站立净空**：对 (x,y) 与 (±16,±16) 5 点，在 `surface_top+1 .. surface_top+71`（站立 hull 高 71，S-01:98）内无实心刷；若只能蹲姿，`surface_top+1 .. surface_top+55`（S-01:101）无实心
- **R2 NAV 连通**：32u 内存在 NAV area 且 `|Δz| ≤ 18`（step 上限 18，S-02:65）
- **R3 站位余量**：离墙/门框/建筑边 ≥ 32u（hull 半宽 16×2；建议 40u）；离门洞中线 ≥ 16+12=28u（门洞 56 − hull 32 = 24u 余量，S-10:21、S-01）
- **R4 上落步高**：落点面到最近可行走面的高差 ≤ 18u（S-02:65）
- **R5 塔内补充项（若将来在塔内布补给）**：z 世界 = gz + 相对楼层标高（S-10:28-37）；避开 DROP_HOLES 96×96 洞口（距洞口中心 ≥ 80u，S-10:40-43）；2F/5F/7F 无电梯停靠 → 只能楼梯到达，必须 NAV 连通（S-10:46-53）

### I（交互/拾取）
- **I1 距离**：站姿站位 (px,py,surface_top+62)（S-01:95）到物品 OBB 最近点 ≤ 96u（S-03:58、S-04:395-408）；等价地，站立水平余量约 ≤79.4u（推导，§3）
- **I2 视线**：从 (px,py,surface_top+62) 到物品 OBB 最近点的 `UTIL_TraceLine`（`MASK_SOLID_BRUSHONLY|MASK_OPAQUE_AND_NPCS|CONTENTS_IGNORE_NODRAW_OPAQUE`，S-04:231）结果 `fraction==1.0` 或 `m_pEnt==item`（S-04:530）；否则再验 `WorldSpaceCenter`（S-04:539-540）
- **I3 视角**：看向物品时 `dot(dir,forward) ≥ 0.82`（S-03:56、S-04:514）
- **I4 站内间距**：同站两件 ≥ 120u（tooClose，S-08:138）；建议 ≥ 130u 留余量

### P（占用/不阻挡）
- **P1**：补给必须保持 SOLID_NONE 点实体（无需额外检查；不得被改为 prop_physics）
- **P2**：落点 22u（fallback 层）/ 38u（严格层）内无 occ 占位（S-08:156/174）；200u 内无 prop_static/prop_dynamic 挡视线（本报告 M5 建议阈值 200u）
- **P3**：离已有补给/起点终点 ≥ 120u（S-08:138、209-212）
- **P4**：不压在门洞 trigger / 结局触发区（`stationRange` 已留 650u 安全区，S-08:114）

**整图通过线（建议）**：42/42 件 H1~H5 全过；R1/R2/R3 全过；I2 全过；P2~P4 全过；`centerline` 件数作为审计列单独报告（≤ 每图 4 件、且每件须 H 全过）。

---

## 10. 修复建议（只提方案，未改任何代码）

1. **一处生效的修法**：在 `urban_supplies.mjs` 的 `makeSpot` 与三层候选的 `z = H(x,y) + 8`（S-08:143/158/176/189）改为“实际可走面顶 + 贴地偏移”：
   - `z = surfaceTop(x,y) − hullMin.z(cls)`（可再加 0.1~0.5u 防共面）；
   - `surfaceTop` 需能区分 车道（H+20）/ 人行道（H+38）/ 塔基广场（H+40）。当前生成器只有 H(x,y)（S-09 8203-8255），最简单是：落点若落在 `obstacles` 的中心预留 AABB 内且距塔心 ≤1370 → 用 `gz`；否则用 `H(x,y)+20`（车道）——**这是建议，需要按实际放置代码路径确认**。
2. **给审计脚本加高度探针**：把本报告 M4 的 BSP leaf 探针并入 R669 的 VMF 审计（在编译后的 .bsp 上跑），输出每件 `surface_top / dz / inside / hullTopBelow` 四列，阈值按 H1~H3。
3. **c3 站 2 两件**：xy 可保留（不贴墙、不在路口、200u 无 props），只改 z 为 505.29（霰弹）/504.16（弹药）；若担心两件间距 120.00u 零余量，可把弹药沿法向再推 10~20u（保持 ≥130u）。
4. **中线 11 件**：z 按车道面 483/500/440 修正（如 c3 燃烧瓶 488.25、管雷 487.90、弹药 484.16）；xy 可不动。
5. **验证顺序（建议）**：改 z → 重编 → 用 BSP 探针复测 dz ≤1.0 → 再走图实拍/拾取（注意主代理规矩：跑自动测试前先看 console.log 无报错）。

---

## 11. 不确定项（按“不瞎猜”原则单列）

1. **拾取失败的最终判定**：本报告的“埋地 → 无法拾取”是**基于源码逻辑 + BSP 实测**的推导（§3 + §6），未在游戏里实按 E 验证；`WorldSpaceCenter` 回退 trace（S-04:539）对完全埋入地下的物体同样会被地面挡住，但**未实机验证**。
2. **NAV 是否覆盖这 42 点**：未读 .nav / 未跑 nav 探针；只确定了 BSP 顶面高度与平面位置。
3. **hull 的朝向**：实体 angles = `0 yaw 0`（S-08:281），故 MDL hull 直接用世界 AABB；若引擎对 model 的 hull 做了额外旋转/缩放，数值会有偏差（未实测）。
4. **surfaceTop 的判定口径**：本报告用 BSP leaf 的 `contents & 1` 做“实心”判定（正确反映碰撞/行走面），与“可见模型面”在极少数 func_detail 上可能有差异（本三图落点处未见 detail 覆盖：200u 内无 props）。
5. **c3 st1 弹药 13.60u**：该点位于坡段（顶面 484.60 非整数），说明车道面在坡上不恒为 H+20；阈值 H4 的 4u 平整检查需要覆盖这种情况。
6. **`weapon_ammo_spawn` 用 `ammo_stack.mdl`** 来自 C++ 默认（S-07:1317）；VMF 若带 `model` key 则改用其值（S-07:1314-1315）；本三图 VMF 无自定义 model。

---

## 12. 来源清单

### 外部 URL（访问日期均为 2026-12-28）
| 编号 | URL | 用途 |
|---|---|---|
| S-14 | https://developer.valvesoftware.com/wiki/Dimensions/Left_4_Dead?uselang=zh （另参 https://developer.valvesoftware.com/wiki/Zh/Dimensions/Left_4_Dead 与 https://developer.valvesoftware.com/wiki/Dimensions/Left_4_Dead/en） | L4D 系列尺寸：站立 71/72、蹲 56、宽 32/33、眼 62/44、最大越障 18u、大门 56×104、走廊 64×128、对角 45.25u |
| S-15 | https://forums.alliedmods.net/showthread.php?t=341119 ；https://forums.alliedmods.net/showthread.php?t=320828 | 佐证 `player_use_radius` 默认 96（SourceMod 插件说明，L4D2 实测口径） |

### 本机 L4D2 源码（只读）
| 编号 | 路径（相对 `D:\L4D2_Work\l4d2_src\l4d2_src-main\`） | 行号 |
|---|---|---|
| S-01 | `game\shared\terror\terrorgamerules.cpp` | 94-109（eye 62 / hull −16..16,0..71 / duck 0..55 / duck view 44） |
| S-02 | `game\shared\movevars_shared.cpp` | 63（24）、65（18） |
| S-03 | `game\shared\baseplayer_shared.cpp` | 56（z_use_tolerance 0.82）、58（player_use_radius 96） |
| S-04 | `game\shared\terror\terrorplayeruse.cpp` | 152-168、217、226-235、262-308、320、395-408、435-481、508-547 |
| S-05 | `game\server\baseentity.h` | 2734-2740（EyePositionZOnly） |
| S-06 | `game\server\baseentity.cpp` 631/641；`game\server\util.cpp` 1404-1436（1419-1425 GetModelBounds→SetMinMaxSize） | — |
| S-07 | `game\server\terror\itemweaponspawn.cpp` | 108（SetModel）、1312-1321（ammo_stack）、1336（Precache）；全文无 SetSolid |

### 本机仓库生成器（只读）
| 编号 | 路径 | 行号 |
|---|---|---|
| S-08 | `D:\L4D2_Work\repo\tool\lib\urban_supplies.mjs` | 1-59（站点表）、113-119、121-195（含 138/143/155-157/166-181/182-193）、200、227-299 |
| S-09 | `D:\L4D2_Work\repo\tool\coord2map.mjs` | 6231-6232（车道/路缘/人行道尺寸）、6345-6351（zt/zRoadTop）、6378、6404（人行道顶）、8267（ROAD_LIFT=20）、9166（中心预留 ±1370）、9317-9322（塔基 gz=H+40、obstacles ±800） |
| S-10 | `D:\L4D2_Work\repo\tool\lib\city_tower.mjs` | 14-25（TOWER）、28-37（FLOORS）、40-43（DROP_HOLES）、46-53（ELEV_STOPS） |

### 本机数据/产物（只读）
| 编号 | 路径 | 用途 |
|---|---|---|
| S-11 | `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk`（+ `pak01_00x.vpk`）内 `scripts\weapon_*.txt`、`models\w_models\weapons\w_eq_*.mdl`、`w_autoshot_m4super.mdl`、`w_sniper_mini14.mdl`、`w_desert_rifle.mdl`、`models\props\terror\ammo_stack.mdl` | worldmodel 名与 MDL hull（ver 49，offsets 104/116） |
| S-12 | `D:\L4D2_Work\_r668_work\out_r668\highrise\highrise_c{1,2,3}.vmf / .bsp / .json / .gen.stats.json` | 42 件 origin、BSP leaf 顶面实测、200u 实体扫描、route 折线投影、tower gz |
| S-13 | `D:\L4D2_Work\repo\reports\r668_highrise_supplies.md`（§2.3 第 49 行 c3 站 2 fallback 记录、§2.4 表 53-57 行）、`r668_highrise_supplies_stats.json`、`r668_study_highrise_supply_balance.md`、`r667_city_supplies.md` | R668 基线与统计口径 |
| S-16 | `D:\L4D2_Work\_r669_work\audit_supply_surface_probe.py` | 同轮并行线的 VMF 世界刷体探针（交叉复核用） |

---

## 13. 信心指数

**9/10**
- 高置信部分：玩家 hull/眼高/步高/使用半径/视线规则（源码逐行）、9 类物品 MDL hull（VPK 实测）、42 件落点埋深（BSP leaf 步进实测，三图层厚与地面高度交叉自洽）、c3 站 2 的成因与周边环境（VMF 实体扫描+预留 AABB 代码）。
- 扣分项：未实机验证“按 E 拾取失败”；未核 NAV 覆盖；`surfaceTop` 用“碰撞实心面”而非“渲染可见面”的口径差异（func_detail）未逐点确认；`gz` 与 `H+20` 的正确取值公式属建议、需回到生成器实际调用路径最终确认。