# R691 学习线：weapon_*_spawn 与 env_sprite 源码语义（只读研究记录）

- 日期：2026-12-30（Asia/Shanghai）
- 性质：**只读学习线**。本轮未编译、未启动游戏、未修改 repo/autopilot/门禁锁、未写入游戏目录；仅在本目录 `D:\L4D2_Work\_r691_study` 产出文件，并只读访问 `D:\L4D2_Work\l4d2_src\l4d2_src-main`、`D:\L4D2_Work\_r691_work`、`D:\L4D2_Work\repo\tool`、官方 `pak01_dir.vpk`（用 repo 的 vpk.mjs 只读读取脚本）与 FGD。
- 证据基线：
  - 源码根：`D:\L4D2_Work\l4d2_src\l4d2_src-main`
  - R691 审计产物：`D:\L4D2_Work\_r691_work\logs\spawn_count_audit_r691.json`、`sprite_audit_r691.json`；审计脚本 `audit_spawn_count_r691.mjs` / `audit_sprite_r691.mjs`
  - 既有报告：`D:\L4D2_Work\repo\reports\r656_gameplay_mechanisms.md`、`r661_metro_gameplay_rules_sources.md`、`D:\L4D2_Work\_r686_study\r686_study_tank_guide.md`
  - 官方脚本（只读）：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk` 内 `scripts/weapon_*.txt`
  - FGD：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd`、`left4dead2.fgd`
  - 逐条来源与行号见 `D:\L4D2_Work\_r691_study\R691_来源清单.json`
- 并发说明：本轮期间主代理正在跑门禁并修 R691；repo 工具源码可能处于编辑中。本记录只以"本轮读到的快照"为准，不对 repo 现状做断言。

---

## 0. 结论速览（TL;DR）

| # | 结论 | 性质 | 信心 |
|---|---|---|---|
| 1 | `weapon_*_spawn` 的 `count` 缺省**不是 FGD 里写的 5**：`CWeaponSpawn` 构造函数不初始化 `m_itemCount`（`itemweaponspawn.cpp:55-60`），仅由 `DEFINE_KEYFIELD(m_itemCount,...,"count")`（:578）赋值；引擎未写 count 即按 0 处理（零初始化惯例，见 §2.3 边界）。生成器必须**显式写 `count>=1`**。 | 源码事实 | 9 |
| 2 | `CWeaponSpawn::Spawn` 在 `m_itemCount <= 0` 时（:145-156）：若武器 `iSlot` 为 `WEAPON_SLOT_PRIMARY(0)` 或 `WEAPON_SLOT_GRENADES(2)` → **`AddEffects(EF_NODRAW)`（隐形但实体还在，且失去 FCAP_IMPULSE_USE，无法拾取）**；其他槽位（secondary=1 / firstaid=3 / painpills=4 / carried_prop=5）→ **`UTIL_Remove(this)`（实体直接消失）**。 | 源码事实 | 9.5 |
| 3 | 医疗/急救/肾上腺/电击器/升级包由父类**自动置 1**（:113-117：`WEAPONTYPE_HEALING/REVIVING/UPGRADEPACK`）；`weapon_ammo_spawn`（:1325-1332）、`weapon_scavenge_item_spawn`（:1437-1446）、`weapon_chainsaw_spawn`（:1190-1194）自身 Spawn 先置 1；`weapon_melee_spawn` 只在 `==0` 时置 1（:1038-1040，`count=-1` 的负值挡不住）。 | 源码事实 | 9 |
| 4 | `weapon_grenade_launcher_spawn`（:1245-1249）与 `weapon_rifle_m60_spawn`（:1282-1286）**先 `BaseClass::Spawn()` 再把 `m_itemCount=1`**，顺序反了：VMF 不写 `count=1` 时，Spawn 内仍按 0 走 `EF_NODRAW`（两者 `bucket=0` 主武器槽）+ 不注册可见性监视；之后置 1 也不会清掉 EF_NODRAW。**必须 VMF 显式 `count>=1`。** | 源码事实 | 9 |
| 5 | `weapon_gascan_spawn` 走通用 `DECLARE_WEAPON_SPAWN(gascan, WEAPON_GASCAN)`（:1022），**没有任何置 1 逻辑**；`weapon_gascan.txt` 里 `WeaponType=carried_prop`、`bucket=5`（→ `WEAPON_SLOT_CARRIED_PROP`），按 :148-154 缺 count 时是 **`UTIL_Remove`（直接删除）**，不是 EF_NODRAW。R691 审计脚本把它归入"自身 Spawn 置 1（安全）"是**口径错误**（`audit_spawn_count_r691.mjs:46-48, 67`）。幸好当前 9 包 27 图里 `weapon_gascan_spawn` 数量为 0，未污染 R691 统计结论。 | 源码事实 + 审计口径修正 | 9 |
| 6 | `spawnflags` 位语义（`game\server\items.h:40-43`）：`1=Start Constrained`（`SF_ITEM_START_CONSTRAINED`，由 CItem 固定约束/物理悬挂处理）、`2=Must Exist`（`SF_ITEM_MUST_EXIST`，禁止导演程序化人口系统改动它）、`4=Absorb All Weapons`、`8=Infinite Pickup`。`spawnflags=8` 只在"拾取/Use 是否递减"生效，**不能让 `count<=0` 通过 Spawn 检查**（:145 只看 `m_itemCount<=0`）。 | 源码事实 | 9 |
| 7 | `Must Exist(2)` 消除的是导演人口改造：`CDirectorItemManager::CollectItemLocations<T>`（`director_itemmanager.cpp:413-455`，:443）在非 Scavenge/Survival 模式下跳过带 `SF_ITEM_MUST_EXIST` 的实体（不进 population → 后续不会被改写/删除/迁移；checkpoint 与 player start 附近的豁免见 :418-434）；Scavenge/Survival 模式下**全部**收录（Must Exist 不豁免）。导演人口流程中确会 `UTIL_Remove` 落选刷点（:1373、1508、1621、1679），故生成器给主武器/投掷物刷点补 `|2` 是对的方向。 | 源码事实 | 8.5 |
| 8 | R691 审计快照实测：9 包 27 图，`risky_total=31`（全部是缺 count 的 `weapon_molotov_spawn`=17、`weapon_pipe_bomb_spawn`=14，分属 bridge_c1~c3 各 2/2、3/3、3/3 与 maze_c1~c3 各 3/2、3/2、3/2），两者 `bucket=2`（GRENADES）→ 对应 **EF_NODRAW 隐形幽灵刷点**（实体仍占位、不可拾取）；`must_exist_missing_total=15` 全在 maze（molotov 9 + pipe_bomb 6）。 | 实测数据 | 9 |
| 9 | `env_sprite` 的 `rendermode` 枚举（`public\const.h:304-319`）：`0 Normal, 1 TransColor, 2 TransTexture, 3 Glow, 4 TransAlpha, 5 TransAdd, 6 Environmental, 7 TransAddFrameBlend, 8 TransAlphaAdd, 9 WorldGlow, 10 None`。它们不是 1 号位互斥的"透明/叠加"开关，而是**三套不同渲染路径**：`5 TransAdd` 走 Sprite 着色器 additive 分支（深度测试保持开启、无 visibility/距离衰减）；`3 Glow` 与 `9 WorldGlow` 走 `GlowBlend` 分支（**关闭深度测试** + 像素可见性查询 + 距离衰减），两者唯一差别是 `9` 不做"屏幕等大"缩放（`c_sprite.cpp:172-181`）。 | 源码事实 | 9 |
| 10 | 真正让 sprite "全模式都看不见"的头号坑是 **alpha=0**：`rendercolor` 用 `V_StringToColor32` 解析（`baseentity_shared.cpp:323-336` → `strtools.cpp:2510-2544`），**3 个数字（无第 4 位 alpha）时 alpha 被写 0**；若 VMF 又没写 `renderamt`（或在 `rendercolor` 之前写了 `renderamt`，后解析的 `rendercolor` 会把 alpha 再清 0），`CSprite::Spawn` 的 `SetBrightness(GetRenderAlpha())`（`sprite.cpp:257`）得到 `m_nBrightness=0`；`DrawModel` 把 alpha 取整为 0（`sprite.cpp:834`），像素着色器 `sample *= i.color`（`sprite_ps2x.fxc:36`）乘 0 → **任何 rendermode（含 5）都不可见**。 | 源码事实 | 9 |
| 11 | `WorldGlow(9)` 在源码里**没有"开阔场景强制不画"的分支**（着色器 `sprite_dx9.cpp:220-471` 与 Glow 同 case）。它在开阔/远距显得"消失"的源码级原因是三类衰减叠加：(a) `PixelVisibility_FractionVisible` 遮挡查询为 0 就直接 `return 0` 不画（`c_sprite.cpp:152-156`；probe 球默认 `m_flGlowProxySize=2.0`，`sprite.cpp:181`；若不支持硬件查询或 `r_dopixelvisibility=0` 则退化为 `GlowSightDistance(...,true)` 视线 trace，被挡即 0，`c_pixel_visibility.cpp:579-582`）；(b) 距离衰减 `fadeOut=clamp((1200/dist)^2,0,1)`（`c_sprite.cpp:168-170,183`）；(c) WorldGlow 不做 `*pscale *= dist/200` 的屏幕等大放大（`c_sprite.cpp:172-181`），远处几何尺寸自然变小。(b)(c) 恰好只在 Glow/WorldGlow 生效，Additive(5) 不经过 `GlowBlend`（`c_sprite.cpp:406-426`），因此 Additive 在远距/开阔更"确定可见"。 | 源码事实 + 对旧实机结论的再解释 | 8.5 |
| 12 | 旧结论（R586/R656/R661/R686 的"rendermode 9 WorldGlow 在开阔场景不显形"）**不能当作"rm=9 必不显"的定理**：那轮实机同时存在缺 `renderamt`/alpha 被清零的混淆变量（结论 10），没有做"只改 rendermode 9↔5、alpha 固定 255"的对照。可保守沿用的工程规则是：**统一用 `rendermode=5` + `renderamt=255`（且写在 `rendercolor` 之后）+ 有 targetname 必带 `spawnflags|1`**；不要用 rm=9 除非做了带对照的实机验证。 | 推断/工程裁定建议 | 8 |
| 13 | `GlowProxySize` **只对 Glow(3)/WorldGlow(9) 生效**（`CSprite::GlowBlend`，`c_sprite.cpp:210-216`）；Additive(5) 不走 `GlowBlend`，所以给 Additive sprite 写 `GlowProxySize=10` 是**无害但无用**（旧规范里的这条可以保留但应注明"仅防将来切回 3/9 模式"）。 | 源码事实 | 9 |
| 14 | `env_sprite` 命名 + 缺 `spawnflags` 的 "Start On(1)" 位 → `Spawn` 会 `TurnOff()`= `AddEffects(EF_NODRAW)`（`sprite.cpp:222-230, 560-583`）。**匿名的 sprite 不受影响**（条件带 `GetEntityName()!=NULL_STRING`）。`spawnflags` 定义：`SF_SPRITE_STARTON=0x1, ONCE=0x2, TEMPORARY=0x8000`（`sprite.h:17-19`）。 | 源码事实 | 9.5 |
| 15 | 材质缺失时 `CEngineSprite::IsValid()==false` → `DrawSprite` 直接 `return 0`（`c_sprite.cpp:380-384`）；`kRenderNone(10)`/`kRenderEnvironmental(6)` 在 `GetMaterial` 直接返回 NULL（`spritemodel.cpp:456-457`），也不为其建材质（`spritemodel.cpp:304,326`），不要用。 | 源码事实 | 9 |

信心指数（整体）：**9.0 / 10**（源码行级证据充分；低分项仅在 §2.3 实体零初始化惯例 与 旧实机结论再解释两处，已标注边界，见 §5）。

---

## 1. weapon_*_spawn 源码语义

### 1.1 类层次与注册

- 所有刷新点继承 `CWeaponSpawn : public CItem`（`itemweaponspawn.h`）；基类 `CItem` 负责 `Spawn` 里的统一物品逻辑（`item_world.cpp:162-234`）。
- 通用模板 `DECLARE_WEAPON_SPAWN_BASE(classname, weaponID, ...)` → `LINK_ENTITY_TO_CLASS( weapon_##classname##_spawn, CWeapon##classname##Spawn )`（`itemweaponspawn.cpp:965-976`）；具体注册列表见 :981-1024、1012(`weapon_hegrenade_spawn`)、1153/1165(`weapon_melee_spawn`)、1224(`weapon_chainsaw_spawn`)、1262(`weapon_grenade_launcher_spawn`)、1299(`weapon_rifle_m60_spawn`)、1410(`weapon_ammo_spawn`)、1531(`weapon_scavenge_item_spawn`)、1560(`weapon_item_spawn`=CMultiSpawner)、957(`weapon_spawn`=CWeaponSpawnConfigurable)。
- `weapon_spawn` 的 key：`weapon_selection`（:952）、`spawn_without_director`（:953）。不设 `spawn_without_director` 时，进入导演刷点池 `RegisterWeaponSpawn`（:616-618），由导演在到达点再 `MakeWeaponSelection` 指定武器（:758+），此时 Spawn 阶段 `m_weaponID=NONE`，靠 `count`（FGD 约定 5）维持存活；**生成器若不打算让导演接管，必须写 `spawn_without_director=1` 或直接使用固定的 `weapon_xxx_spawn`**。

### 1.2 `CWeaponSpawn::Spawn` 执行顺序（`itemweaponspawn.cpp:76-171`）

1. `:78-98`：PressDemo/挑战模式不允许该武器 → `UTIL_Remove(this)`（若 `SF_ITEM_PICKUP_INFINITE` 则跳过此检查）；**ammo 特例**：还会顺带删除同名位置上的 `prop_dynamic` 模型。
2. `:100`：`ModifyWeaponSpawns()` 变异转换；转换时把 0 计数抬到 1（`:220 SetItemCount(newCount)`，详见 :173-233）。
3. `:106-112`：`SetModel/GetWeaponModel`、`m_weaponID=GetWeaponID()`。
4. `:113-117`：`GetWeaponInfo` 的 `GetWeaponType()` ∈ {`WEAPONTYPE_HEALING`, `WEAPONTYPE_REVIVING`, `WEAPONTYPE_UPGRADEPACK`} → **`m_itemCount = 1`**（医疗/电击/升级包自动兜底）。
5. `:119-137`：`SF_ITEM_START_CONSTRAINED` 的位在传入 CItem 前被**反相**处理（`wasConstrained` → 传给 CItem 时取反，返回后再恢复），保证 CItem 走固定约束逻辑。
6. `:139-143`：非约束态的刷点 `SetMoveType(MOVETYPE_NONE)`。
7. `:145-156`：**关键的 `m_itemCount <= 0` 分支**：
   - `info && (info->iSlot == WEAPON_SLOT_PRIMARY || info->iSlot == WEAPON_SLOT_GRENADES)` → `AddEffects( EF_NODRAW )`（隐形占位，实体存在，但 `ObjectCaps`（:236-242）不再含 `FCAP_IMPULSE_USE`、`GetUsePriority`（:310-318）最低 → 玩家无法拾取；`Use`（:322-）里若被外部 `SendUseInput` 仍会走到 :448 再 `AddEffects(EF_NODRAW)`）。
   - 否则（或无 info）→ `UTIL_Remove(this)`（实体立即删除）。
8. `:158-162`：仅在 `m_itemCount > 0` 时向可见性监视注册（`VisibilityMonitor_AddEntity`）→ GL/M60 顺序坑会导致即便后来 count=1 也没注册监视。
9. `:164-169`：`m_initialItemCount = m_itemCount`；`m_takedamage=DAMAGE_NO`；`AddEffects(EF_NOSHADOW)`。

> 说明：继承链 `CWeaponSpawn::Spawn` 最后会调用 `BaseClass::Spawn()` 即 `CItem::Spawn`（`item_world.cpp:162-234`）：其中 `g_pGameRules->IsAllowedToSpawn(this)` 不通过会 `UTIL_Remove`；且 `CItem::Spawn` 负责 `SF_ITEM_START_CONSTRAINED` 的物理固定与 `EnableFixedConstraint`（:200-229）。`SF_ITEM_MUST_EXIST` 不在 CItem::Spawn 里判断。

### 1.3 `count` 缺省值：FGD 的 "5" 不是引擎值

- `DEFINE_KEYFIELD( m_itemCount, FIELD_INTEGER, "count" )`（`itemweaponspawn.cpp:578`）；构造函数（:55-60）**不赋初值**。
- FGD `left4dead2.fgd:794` 的 `count` 默认值 `"5"` 是 **Hammer 新建实体时的建议默认**，只影响 Hammer 写进 VMF 的数字，不是引擎默认值。程序化生成 VMF 不写 `count` → 键缺失 → 字段保留下层初值。
- 边界（见 §5）：本源码树未包含引擎实体分配器实现；"缺省=0"依赖 Source 实体内存零初始化惯例（结合实测：R691 审计前观测到缺 count 与隐形现象吻合）。如要 100% 硬证：实机 `ent_text` 读 `m_itemCount` 或用 VScript 读 `NetProps.GetPropInt(ent,"m_itemCount")`（见 §4 V3）。

### 1.4 各子类/特殊刷新实体对照表（按源码实测）

| 实体 | Spawn 覆盖 | 缺 count 的后果 | 证据 |
|---|---|---|---|
| `weapon_first_aid_kit_spawn` / `pain_pills` / `adrenaline` / `defibrillator` / `upgradepack_incendiary` / `upgradepack_explosive` | 通用模板 | 父类 `:113-117` 置 1（`weapon_*.txt`：healing/upgradepack；电击器脚本 WeaponType 也写的是 `healing`）→ 安全 | `itemweaponspawn.cpp:113-117,1016-1024`；scripts |
| `weapon_ammo_spawn` | `:1325-1332` | Spawn 先 `m_itemCount=1` → 安全（且受 `AllowWeaponSpawn(WEAPON_AMMO)` 控制，:78-98 会删本体+prop_dynamic） | 同上 |
| `weapon_chainsaw_spawn` | `:1190-1194` | 先置 1 → 安全（`chainsaw.txt` bucket=1 secondary） | 同上 |
| `weapon_scavenge_item_spawn` | `:1437-1446` | 先置 1，`m_weaponID=WEAPON_GASCAN`，Spawn 后**恒 `AddEffects(EF_NODRAW)`**（由 `SpawnItem` 输入产出汽油桶）→ 安全但本体永远隐形 | 同上 |
| `weapon_melee_spawn` | `:1035-1049` | 仅 `m_itemCount==0` 时置 1；`count=-1` 不挡；`melee_weapon` 选择无效则 `UTIL_Remove`。`weapon_melee.txt` bucket=1（secondary）→ 缺 count 时若为 0 会被置 1，但负数会走 `UTIL_Remove` | 同上 |
| `weapon_grenade_launcher_spawn` | `:1245-1249` | **先 BaseClass::Spawn（按 0 检查）后置 1** → VMF 缺 count → 主武器槽(`weapon_grenade_launcher.txt` bucket=0) → **EF_NODRAW 隐形幽灵**，且无 VisibilityMonitor | 同上 |
| `weapon_rifle_m60_spawn` | `:1282-1286` | 同上（同一顺序坑）→ 必须显式 `count>=1` | 同上 |
| `weapon_molotov_spawn` / `weapon_pipe_bomb_spawn` / `weapon_vomitjar_spawn` | 通用模板 | `bucket=2`(GRENADES) → **EF_NODRAW 隐形幽灵**（R691 实测 31 处即此类） | scripts + :145-151 |
| `weapon_pistol_spawn` / `pistol_magnum` | 通用模板 | `bucket=1`(SECONDARY) → **UTIL_Remove 直接消失** | scripts + :153-155 |
| `weapon_smg/rifle/...` 等主武器 | 通用模板 | `bucket=0` → EF_NODRAW | scripts + :145-150 |
| `weapon_gascan_spawn` | **通用模板（无置 1！）** | `WeaponType=carried_prop`，`bucket=5`(CARRIED_PROP) → **UTIL_Remove 直接删除** | `:1022`、scripts、:145-155 |
| `weapon_item_spawn`(CMultiSpawner) | `:1650-1800` | 内部 `SetItemCount(1)`（:1785）、可透传 `SF_ITEM_MUST_EXIST`（:1772-1774，`SF_MULTI_SPAWNER_MUST_EXIST`）/START_CONSTRAINED/PICKUP_INFINITE；先 `DispatchSpawn` 再落地（:1789+） | 同上 |
| `weapon_spawn`(Configurable) | `:609-627` | 导演模式：靠 `count` 撑命（FGD 默认 5）；`spawn_without_director=1` 时 `MakeWeaponSelection(NULL)`→`SetWeaponID` 里 GL/M60 会置 1（:929-932），普通主武器仍需 count>=1 | 同上 |

### 1.5 拾取/用尽/计数递减（`Use`，`itemweaponspawn.cpp:322-476`）

- `ShouldPickupDecrementCount`（:462-476）：Versus 模式下主武器不递减（`pInfo->iSlot == WEAPON_SLOT_PRIMARY` 直接 false），但可配置刷点对 GL/M60 覆写为 true（:941-948）；`SF_ITEM_PICKUP_INFINITE` 永不递减；`WEAPONTYPE_CARRIED_PROP` 不递减。
- 递减后为 0（:435-446）：主武器/投掷物 → `AddEffects(EF_NODRAW)`；其他槽位 → `UTIL_Remove`。所以"隐蔽点用完即消失/隐形"就是这两个分支，生成器不需要额外逻辑，但 **count 必须写**。
- `AbsorbWeapon`（:246-278）：`SF_ITEM_ABSORB_ALL_WEAPONS(4)` 时把丢到附近的武器吸收掉，并从玩家数量扣减、`RemoveEffects(EF_NODRAW)` 恢复显示。

### 1.6 Must Exist 与导演人口系统

- 位定义：`items.h:41`（注释即"prevent the procedural population system from modifying this item"）。
- `CollectItemLocations<T>`（`director_itemmanager.cpp:413-455`）：非 Scavenge/Survival 时，`SF_ITEM_MUST_EXIST` 的实体直接跳过（:443），位于 checkpoint/起始安全区内的也跳过（:418-434）；Scavenge/Survival 模式全部收录（:450 之后 `bAddItem=true` 分支）→ **这两个模式 Must Exist 不保护**。
- 导演人口流程会把落选刷点 `UTIL_Remove`（:1373、:1508、:1621、:1679），并会重建/移动刷点；`RestorableItems` 列表（:41-59）决定哪些类会被改名/改名回滚。
- `weapon_spawn` 在 `RegisterWeaponSpawn`（:346）前若带 Must Exist 则不会被转换/删除；`SetItemCount` 多处会被导演改数（:782 → 1、:808 → 1、:1923/2090/2098 → 1 或 5），所以**不要依赖导演替我们补 count**。
- 其它置了 Must Exist 的地方：`itemweaponspawn.cpp:1774`（多刷点器透传）、`prophealthcabinet.cpp:207`（药柜生成的医疗物品自带 Must Exist + count 1 再 DispatchSpawn，:207-209）。

### 1.7 R691 审计数据与口径校正

- 快照（`spawn_count_audit_r691.json`）：`packages=9, maps=27, risky_total=31, must_exist_missing_total=15, unknown_total=0`。
  - risky：bridge_c1 `molotov 2 / pipe_bomb 2`；bridge_c2 `3/3`；bridge_c3 `3/3`；maze_c1 `3/2`；maze_c2 `3/2`；maze_c3 `3/2`。按类合计 `weapon_molotov_spawn=17`、`weapon_pipe_bomb_spawn=14`。
  - must_exist_missing：15 条全在 maze（molotov 9 + pipe_bomb 6）；bridge 的 16 条带 `spawnflags=2`。
  - 上述 31 处全是 grenade 槽（bucket=2）→ 对应 §1.2 的 `EF_NODRAW` 分支：**地图上少 31 个投掷物，且刷点仍占实体/碰撞位**。
- **口径修正 1**：`audit_spawn_count_r691.mjs:46-48,67` 把 `weapon_gascan_spawn`、`weapon_gascan` 放进 `AMMO_SPECIAL_CLASSES` 判为"自身 Spawn 置 1（安全）"。源码显示 `weapon_gascan_spawn` 是通用模板（`itemweaponspawn.cpp:1022`），无置 1；`bucket=5` → 缺 count 会被 `UTIL_Remove`。应移入"需 count>=1"。当前包内该类数量 0，不影响本轮统计，但规则口径必须改，防止 metro/city 后续加 gascan 刷点时漏检。
- **口径修正 2**：`weapon_gascan` 不是刷新点类（是物理道具/可搬运武器类，需确认其 classname 归属）；不应作为 `<class>_spawn` 在刷点审计里计数。
- 审计规则（本轮已核验成立、建议固化）：
  1. 所有 `weapon_*_spawn`（含 `weapon_spawn`、`weapon_melee_spawn`、`weapon_grenade_launcher_spawn`、`weapon_rifle_m60_spawn`、`weapon_gascan_spawn`）**必须显式写 `count>=1`**；医疗/升级包也建议统一写 `count=1`（与引擎兜底一致，便于审计）。
  2. 主武器/投掷物/近战/特殊刷新点 **`spawnflags` 必须含 `2`（Must Exist）**（Scavenge/Survival 关卡除外，模式内不保护）。
  3. 不意图让导演接管 → 不使用 `weapon_spawn`（或写 `spawn_without_director=1`）；使用固定 `weapon_xxx_spawn` 时，`spawnflags` 的 `1`（Start Constrained）与 `4`（Absorb）/`8`（Infinite）按玩法需要显式写。
  4. 期望"无限取用"≠`count` 缺失：`spawnflags=8` 只阻止递减，**仍需 `count>=1`** 才能在 Spawn 存活。

---

## 2. env_sprite 源码语义

### 2.1 关键字段与解析

- `rendermode`：`CBaseEntity` 的 `DEFINE_KEYFIELD( m_nRenderMode, ..., "rendermode" )`（`game\server\baseentity.cpp:2118`）；枚举 `public\const.h:304-319`（见 TL;DR #9）。
- `rendercolor`：`V_StringToColor32`（`baseentity_shared.cpp:325-328` → `tier1\strtools.cpp:2510-2544`）。`V_StringToIntArray` 对不足 4 个分量**剩余数组清零**（`strtools.cpp:2530-2534`）→ `"rendercolor" "255 160 48"` 的 alpha=0。
- `renderamt`：`baseentity_shared.cpp:330-334` 解析后 `SetRenderAlpha(atoi)`：服务器写 `m_clrRender.SetA()`（`server\baseentity.h:2608-2616` 内联 `Set/GetRenderAlpha`），客户端同样生效。**键的解析按 VMF 内出现顺序执行**：`renderamt` 在 `rendercolor` 之前 → 后者的 alpha=0 覆盖前者。
- 默认值：服务器 `CBaseEntity` 构造即 `SetRenderColor(255,255,255)` + `SetRenderAlpha(255)`（`server\baseentity.cpp:619-620`）→ **没写 rendercolor/renderamt 时默认 255**；一旦写了 3 分量 rendercolor，alpha 才被清 0。
- `renderfx`：默认 0（`kRenderFxNone`）；只有 `kRenderFxNoDissipation` 会让 `StandardGlowBlend` 走 `alpha/255*brightness` 分支（`c_sprite.cpp:163-166`），默认走 `fadeOut*brightness`（:168-183）。
- 客户端读取：`C_BaseEntity::SetRenderAlpha/GetRenderAlpha` 见 `c_baseentity.cpp:1443-1461`；客户端解析实体时 `pEnt->SetRenderAlpha(c.a)`（:507），构造默认 `SetRenderAlpha(255)`（:1155）。sprite 侧真正支配绘制的是网络化的 `m_nBrightness`（`sprite.cpp:155`，8bit UNSIGNED）与 `instance.m_nAlpha`（见 2.3）。
- `GlowProxySize`：`DEFINE_KEYFIELD( m_flGlowProxySize, FIELD_FLOAT, "GlowProxySize" )`（`sprite.cpp:60`）；构造函数 `m_flGlowProxySize=2.0f`、`m_flHDRColorScale=1.0f`（:179-188）；Spawn 时 > `MAX_GLOW_PROXY_SIZE`(64) 夹紧并 DevWarning（:215-221，常量 :28-29）；DT_Sprite 里 `SendPropFloat( m_flGlowProxySize, 6, SPROP_ROUNDUP, 0, 64 )`（:144），`m_flSpriteScale`（:140-142），`m_nBrightness`（:155），网络表 :133-176。
- `spawnflags`：`SF_SPRITE_STARTON=0x1`、`SF_SPRITE_ONCE=0x2`、`SF_SPRITE_TEMPORARY=0x8000`（`sprite.h:17-19`）。

### 2.2 `CSprite::Spawn`（`sprite.cpp:192-265`）

1. `:196-200`：X360 或 `force_disablex360` 且 `m_bDisableX360` → 直接 `UTIL_Remove`。
2. `:207-212`：`Precache/SetModel`、取帧数、`AddEffects(EF_NOSHADOW | EF_NORECEIVESHADOW)`。
3. `:214-230`：**`GetEntityName() != NULL_STRING && !(m_spawnflags & SF_SPRITE_STARTON)` → `TurnOff()`；否则 `TurnOn()`**。`TurnOff`=`AddEffects(EF_NODRAW)`+停 think（:560-564）；`TurnOn`=`RemoveEffects(EF_NODRAW)`+帧动画（:569-583）。
4. `:243-254`：`scale` 超出 `[0, 64]` 夹紧并 DevMsg。
5. `:257-258`：**`SetBrightness( GetRenderAlpha() )`**；`SetScale(scale)`。→ 这就是"alpha 决定生灭"的入口。

### 2.3 客户端绘制链

1. `CSprite::DrawModel`（`sprite.cpp:778-843`）：`!IsVisible() || !m_bReadyToDraw` 直接 0（:782）；非 `mod_sprite` 模型 0（:805-813）；`m_bWorldSpaceScale` 时 `renderscale /= min(w,h)`（:815-821）；**alpha 参数=`(float)(GetRenderBrightness()*instance.m_nAlpha)/255 + 0.5f`**（:834，传给 `int alpha` 形参 → 0.5 截断为 0，**brightness=0 即 alpha=0**）；调 `DrawSprite`。
2. `DrawSprite`（`c_sprite.cpp:365-447`）：
   - `:380-384`：`!psprite || !psprite->IsValid()` → 0（材质/模型加载失败不画）。
   - `:406-426`：`rendermode != kRenderNormal` 时 `blend = render->GetBlend()`；**仅 `kRenderGlow(3)`/`kRenderWorldGlow(9)`** 走 `blend *= GlowBlend(...)` 并对 rgb 乘 blend；`SetBlend(blend)`；`blend<=0 → return 0`（**完全不画**）。
   - 对 `kRenderTransAdd(5)`：不改 blend、不做 visibility、不做距离衰减、不做 scale 放大。
3. `GlowBlend`（`c_sprite.cpp:210-216`）用实体的 `m_flGlowProxySize` 与 `SpriteAspect(psprite)` 初始化 `pixelvis_queryparams_t`（`c_pixel_visibility.h:25`，默认 2.0）；走 `StandardGlowBlend`（`c_sprite.cpp:147-184`）：
   - `:152-156`：`brightness = PixelVisibility_FractionVisible(...)`，**≤0 直接 return 0**；
   - `:157-161`：`dist = GlowSightDistance(pos,false)`（**false=不 trace**，仅取距离，附带 `GetFOVDistanceAdjustFactor`（`c_pixel_visibility.cpp:833-861`））；`<=0` return 0；
   - `:163-166`：`renderfx == kRenderFxNoDissipation` → `return alpha/255*brightness`；
   - `:168-170`：`fadeOut = clamp( (1200/dist)^2, 0, 1 )`；
   - `:172-181`：`rendermode != kRenderWorldGlow` → `*pscale *= dist/200`（屏幕等大）；WorldGlow 不缩放（世界大小）；
   - `:183`：`return fadeOut * brightness`。
4. 像素可见性（`c_pixel_visibility.cpp`）：
   - `:533-552`：`m_hwCanTestGlows = r_dopixelvisibility && HasFastQueries()` 且能创建 occlusion query，否则 false；
   - `:577-600`：不支持硬件 → `GlowSightDistance(pos,true)>0 ? 1 : 0`（**做 trace，被墙挡即 0**）；支持 → 遮挡查询集合；
   - `:393-410`：`pixels>0 → target=1`（淡入速率*0.5），`pixels==0 → target=0`（淡出更快），未稳定前用 `m_brightnessTarget`；`pixels<0` 失败时返回缓存值；
   - `MIN_PROXY_PIXELS`（`:50-52`，PC=5）与 proxy 球最小屏幕像素膨胀（`:64-81`）；
   - 结论：**Glow/WorldGlow 的亮度是"遮挡查询结果 × 距离衰减"，且查询带淡入淡出平滑**：默认 `fadeTime=0.0625s`（`PIXELVIS_DEFAULT_FADE_TIME`，`c_pixel_visibility.h:15`），淡入速率再 ×0.5（`:401-409`）。
5. 着色器（`materialsystem\stdshaders\sprite_dx9.cpp`）：
   - `:117-152`：`SetSpriteCommonShadowState` 负责纹理采样/顶点格式（`SHADER_USE_VERTEX_COLOR` 时启用 `VERTEX_COLOR`）/静态着色器；深度、混合由各 case 分别设置；
   - `:253-265`：`case kRenderGlow:` 与 `case kRenderWorldGlow:` 共用一个 case：`EnableDepthWrites(false)`（:257）+ **`EnableDepthTest(false)`**（:258）+ `BlendFunc(SRC_ALPHA, ONE)`（:260）+ `FogToBlack()`（:262）+ `SetSpriteCommonShadowState(SHADER_USE_VERTEX_COLOR)`（:264）；
   - `:325-348`：`case kRenderTransAdd:`：`EnableDepthWrites(false)`（:334）+ `BlendFunc(SRC_ALPHA, ONE)`（:336）+ `FogToBlack()`（:338）+ 默认并入 `SHADER_USE_VERTEX_COLOR`（:327-331，除非 `IGNOREVERTEXCOLORS`）——**没有 `EnableDepthTest(false)`** → Additive 仍做 z 深度测试，会被前方几何遮挡（正确的空间遮挡）；Glow/WorldGlow 不做 z 遮挡，改用像素可见性查询（见上）；
   - `:272` 起为 `kRenderTransAlpha` 等分支；`:449-455` 把 `color[3]=1.0f` 等送像素着色器；`:468-470` `default:` 只 `ShaderWarning` 不画；
   - 像素着色器 `sprite_ps2x.fxc:36,40,49-59`：`sample *= i.color; sample *= g_Color; … FinalOutput` → **顶点色 alpha（来自 DrawModel 的 alpha）直接参与乘法**；alpha=0 输出 0（SRC_ALPHA 加法混合下完全不可见）。
6. 材质分发：`spritemodel.cpp:221-363` 建各模式材质时跳过 `kRenderNone/kRenderEnvironmental`（:304、:326）；`GetMaterial`（:454-487）对 `kRenderNone/kRenderEnvironmental` 直接 `return NULL`（:456-457），材质缺失也 `return NULL`（:474-478）→ `DrawSpriteModel` 中止不画。

### 2.4 关于 "rendermode=9 WorldGlow 不可见" 的完整因果（对旧结论的修正）

源码视角没有"WorldGlow 在开阔/室外不画"的专门分支；任何"看不见"都可归到下列（可能叠加）：

| 因子 | 触发条件 | 适用模式 | 证据 |
|---|---|---|---|
| A. alpha/brightness=0（**最强**） | `rendercolor` 3 分量无第 4 位 alpha 且无 `renderamt`（或 `renderamt` 写在 `rendercolor` 之前）；或 VScript `SetPropInt(m_clrRender, 0x00RRGGBB)` 把 alpha 写 0 | **全部**（含 5 Additive） | `strtools.cpp:2530-2544`、`baseentity_shared.cpp:323-336`、`sprite.cpp:257,834`、`sprite_fx2x:36` |
| B. 遮挡查询为 0 | `m_flGlowProxySize`(默认 2.0) probe 球被几何/灯柱包住；或 `r_dopixelvisibility=0`/无 fastqueries 时 trace 被挡 | 仅 3 Glow / 9 WorldGlow | `c_sprite.cpp:152-156,210-216`、`c_pixel_visibility.cpp:533-600,790-861` |
| C. 距离衰减 | `dist > 1200` 起 `(1200/dist)^2` 平方衰减（dist≈2400→0.25；≈4000→0.09；≈8000→0.02 → 视觉上基本消失） | 仅 3 / 9 | `c_sprite.cpp:168-170,183` |
| D. 不做屏幕等大放大 | WorldGlow 的 `pscale` 不乘 `dist/200` → 远处按世界尺寸缩小；Glow(3) 则保持屏幕尺寸；Additive(5) 也是世界尺寸但无 C | 仅 9（Glow 无 D） | `c_sprite.cpp:172-181` |
| E. spawnflags/命名 | 有 `targetname` 但 spawnflags 缺 `1` → TurnOff → EF_NODRAW | 全部 | `sprite.cpp:222-230` |
| F. 材质无效 / 非法模式 | VMT/模型不存在、`rendermode∈{6,10}` | 全部 | `c_sprite.cpp:380-384`、`spritemodel.cpp:304,326,456-457,474-478` |

→ **旧 R656/R586/R661/R686 "WorldGlow 开阔场景不显形"**：更可能就落在 A（当时缺 renderamt / VScript 改色把 alpha 清 0，后经 `r656h` 改 alpha=255+brightness=255 才可见）以及 C/D（远处很小很淡）；若仅凭那轮实机就断言"rendermode 9 不能在开阔场景用"，证据不足。**工程裁定建议（给主代理）**：地形/天空/远景 beacon 统一 `rendermode=5` + `renderamt=255`(在 rendercolor 后) + `scale` 实值；3/9 仅在贴近灯光模型、且 GlowProxySize 覆盖到几何外表面时使用，或在验证过 C/D 观感后再用。

### 2.5 GlowProxySize 的真实作用域

- 仅在 `CSprite::GlowBlend` 被使用 → 模式 3/9；且实机仅当 `m_hwCanTestGlows` 为真时生效（为假时退回 trace，proxy 大小无关）。
- Additive(5) 不经过 `GlowBlend` → **`GlowProxySize` 对 Additive 无作用**（写 10 无害）；旧记录中"看到 Additive 不显形靠 GlowProxySize 解决"的因果链应改为"alpha/brightness 修正解决了显形"。

### 2.6 生成器写入规范（env_sprite 静态 gate 建议）

1. `rendermode` 白名单：最稳 `5`；若用 `3/9` 必须同时给足 `GlowProxySize`（> sprite 中心到外露表面的距离，建议 ≥ max(scale*纹理尺寸/2, 8)，且 ≤64）并接受 1200u 距离衰减；禁止 `6/10`。
2. 必写 `renderamt`（1..255），且**务必排在 `rendercolor` 之后**；或把 `rendercolor` 写成 4 个数 `"r g b 255"`。静态检查：解析 VMF 键序，若 `rendercolor` 只有 3 个数字且之后（或全文件）无 `renderamt` → 报错；若 `renderamt` 在 `rendercolor` 之前 → 报错。
3. 有 `targetname` → `spawnflags` 必含 `1`（或干脆不给 targetname）。
4. `scale` ∈ (0,64]；`GlowProxySize` ∈ (0,64]；`renderfx` 不用 `NoDissipation`（会让 Glow/WorldGlow 的亮度改由 alpha 决定，见 `c_sprite.cpp:163-166`）。
5. `model` 必须在 VPK/物料清单中存在（`sprites/light_glow03.spr` 之类），否则 `IsValid()==false` 不画。
6. VScript 改色：`m_clrRender` 是 color32（r|g<<8|b<<16|a<<24，见 `color32.h`/“Init(r,g,b) 不改 A”，`networkvar.h:368-380`）；写值时保留 `0xFF000000` 或同步设 `m_nBrightness`。

---

## 3. 与既有记录的核对

| 既有结论（出处） | 本轮源码核对 | 处理 |
|---|---|---|
| R661 规则：`weapon_*_spawn` 必须写 count 且加 Must Exist(2) | 成立（§1.2、§1.6） | 确认 |
| "Must Exist 防导演改刷点" | 成立但只在非 Scavenge/Survival 模式（`director_itemmanager.cpp:413-455`） | 补充边界 |
| R691 审计规则：`weapon_gascan_spawn` "自身 Spawn 置 1（安全）" | **不成立**：无置 1；bucket=5 → UTIL_Remove | 修正口径 |
| R691 审计 31 risky / 15 mustexist missing | 数值复核一致（§1.7） | 确认 |
| R656 "rendermode 9 WorldGlow 开阔场景不显形"、改 5+renderamt 后可见 | **部分成立**：现象可复现解释，但归因应为"alpha=0 为主 + C/D 衰减为辅"，非"9 号模式被引擎禁画" | 修正归因（仅推断，未实机对照） |
| R686/R691 "Additive 加 GlowProxySize=10 以防不显形" | 对 Additive 无作用（§2.5） | 注释注明；无害保留 |
| R686 §2.3 "WorldGlow 不缩放、默认 GlowProxySize=2.0" | 成立（`c_sprite.cpp:172-181`、`sprite.cpp:181`） | 确认 |
| "缺 spawnflags Start On 的命名 sprite 会变 NODRAW"（R691 规则 2） | 成立但只对**有 targetname**的 sprite（`sprite.cpp:222`） | 补充精确条件 |
| "env_sprite 缺 renderamt 会不可见"（R691 规则 1a） | 成立，**但根因是 rendercolor 3 分量把 alpha 清 0**；只写 `renderamt` 时（无 rendercolor）本来默认 255 也可见；反之只写 3 分量 rendercolor 不写 renderamt 才不可见；顺序也关键 | 精确化 |

---

## 4. 验证方案（供后续轮次实际开游戏时使用；本学习线未执行）

- **V1 静态核对（无需游戏，立刻可做）**：对 9 包 27 图重跑 `audit_spawn_count_r691.mjs`（修正 gascan 分类后）+ 新增 `env_sprite` 审计：检查每块 `env_sprite` 的 `rendermode∈{0,2,3,4,5}`、`renderamt` 存在且键序在 `rendercolor` 后（或 rendercolor 4 分量）、有 targetname ⇒ spawnflags&1、有 3/9 模式 ⇒ GlowProxySize∈(0,64] 且记录其值；预期：修复后 risky=0、must_exist_missing=0。
- **V2 实机 A/B（需主代理开游戏）**：同一墙面挂 4 个同 scale 的 `env_sprite`：
  - A `rendermode 5, renderamt 255, rendercolor "255 255 255 255"` → 预期可见；
  - B `rendermode 9, renderamt 255, GlowProxySize 16` → 预期近距可见、随距离迅速变淡变小（C/D）；
  - C `rendermode 9, rendercolor "255 160 48"`（3 分量，无 renderamt）→ 预期**不可见**（A 因子）；
  - D `rendermode 5, rendercolor "255 160 48"`（3 分量，无 renderamt）→ 预期**同样不可见**（证明 alpha=0 与模式无关）。
  - 若 C/D 可见或 A 不可见 → 回查 `ent_text` 的 `m_nBrightness`/`m_clrRender` 与本记录。
- **V3 实机武器刷点（需主代理开游戏）**：在测试图放 `weapon_molotov_spawn`（无 count）与（count=1）各一；VScript `NetProps.GetPropInt(ent,"m_itemCount")`、`NetProps.GetPropInt(ent,"m_fEffects")`（EF_NODRAW=32）验证：无 count → `m_itemCount=0`、`m_fEffects & 32 != 0`；count=1 → 0 且可拾取。再放 `weapon_grenade_launcher_spawn` 无 count → 预期 `m_itemCount==1` 但 `m_fEffects&32!=0`（证顺序坑）。再放 `weapon_gascan_spawn` 无 count → 预期实体不存在（UTIL_Remove）。
- **V4 Must Exist（需主代理开游戏）**：co-op 下放两个 `weapon_pipe_bomb_spawn`（其一加 `spawnflags 2`）、`count=1`，进入导演人口完成后的地图检查二者存留；进入 scavenge 模式检查二者均被人口系统接管。

---

## 5. 边界与不确定（必须如实告知主代理）

1. **实体内存零初始化**：`m_itemCount` 构造函数未赋值（源码确认）；引擎实体分配器不在给定源码树内。"缺 count=0"依赖 Source 引擎惯例与既有实测现象，未做 V3 实机硬证（本轮学习线禁止启动游戏）。
2. **旧实机结论的归因修正属推断**：A 因子（alpha=0）可从代码链完整推导，但 R656 当轮具体 VMF 键序/VScript 行为是否正好是 3 分量 rendercolor，需回看那份临时 VMF 或做 V2 对照才能定论。
3. `HasFastQueries()` 与 `r_dopixelvisibility` 的默认值未在本轮逐行核；不同机器（无 occlusion query 支持）会走 trace 分支，行为差异已在 §2.3 注明。
4. `weapon_melee_spawn` 的 `melee_weapon` 字符串解析与无效则删除路径（:1035-1049、:1050+）只读了前半，未逐行展开；`weapon_rifle_m60` 的脚本文件名在 `pak01_dir.vpk` 的 `scripts/weapon_*.txt` 清单里未见（可能通过 melee/其它清单或不同命名），其槽位按 FGD/C++ 的 GL+M60 特判（:929-932）与既有 R661 认知视为主武器槽，未直接读到 m60 脚本 bucket（信心中等）。
5. 本轮 read 工具输出多处被截断后重读核对，凡写入本文/AI JSON 的行号均为最后一次打印核实；如与仓库后续提交产生行偏移，以符号名搜索为准。
6. 只读约束遵守情况：除本目录 2 个交付文件 + 1 个只读探针（`read_weapon_scripts_probe.mjs`，仅读 VPK）外未写任何文件；未触碰门禁/锁/repo。

---

## 6. 信心指数

- 源码行号与行为逻辑：9.5/10（逐行核对，且两处子类顺序坑与审计口径错误为直接可见代码）
- 审计数据复核（31/15 等数字）：9.5/10（来自 `spawn_count_audit_r691.json` 原样聚合）
- 旧实机结论再解释 / "缺省 0"惯例：8/10（有完整代码链，但缺一次对照实机）
- 工程规则建议（写 count≥1、MustExist=2、rendermode=5+renderamt 255 且后置、GlowProxySize 仅 3/9 有意义）：9/10
- **整体：9.0/10**