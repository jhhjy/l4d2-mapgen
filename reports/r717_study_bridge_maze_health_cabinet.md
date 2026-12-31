# R717 只读学习线：bridge / maze 六图官方急救站 prop_health_cabinet 落位、朝向、HealthCount 与 NAV 属性可行方案

- 生成时间：2027-01-01 06:32（Asia/Shanghai），R717 巡航轮学习线
- 性质：**只读研究**。未启动游戏、未编译、未修改 repo / autopilot / final_packages / 地图文件，未触碰主代理锁；唯一写入目录 `D:\L4D2_Work\_r717_study\`
- 读取对象：本机 L4D2 源码 `l4d2_src\l4d2_src-main`、`final_packages\bridge_campaign.vpk` / `maze_campaign.vpk`、最新构建输出 `_r699_work\out_r699\bridge` 与 `_r695_work\out_r695\maze`、当前生成器 `repo\tool\make_bridge_alone.py` / `make_maze_alone.py`（只读快照）、前几轮学习线 `_r713_study` / `_r714_study` / `_r702_study`
- 重要时点说明：学习期间观察到主代理已在 2027-01-01 06:26:09 / 06:26:10 给两份生成器写入了 R717 柜位段（下文称为“现行 R717 候选”）。**本次评估针对该快照**；正式包与 out 目录 VMF/BSP/NAV 仍是 R717 之前（2026-12-31 11:39 / 2026-12-30 21:15）的基线，二者构成“基线几何 + 现行候选”组合，正好可做静态核验。

---

## 0. 一句话结论

1. **六图现状干净**：bridge_c1/c2/c3、maze_c1/c2/c3 正式包里 `prop_health_cabinet=0`、`func_nav_attribute_region=0`、`point_nav_attribute_region=0`、`info_changelevel=0`、`trigger_finale=0`；六张 `.nav` 的 `spawn_attr` 非零区数均为 **0**（没有 CHECKPOINT，也没有 FINALE）。
2. **换关链路决定 NAV 属性只能用 FINALE**：c1/c2 是 `trigger_multiple` → `point_servercommand "changelevel <下一关>"`，c3 是 `EndGame`，没有官方 `info_changelevel`。因此 `Checkpoint` 永远为空、`IsOutwardFacing` 恒假；按 `prophealthcabinet.cpp` L116-129，若补 CHECKPOINT，过图后首帧会把柜子判为“已用”并清空。**本组六图只补 `SPAWN_FINALE(0x40)`，不补 `SPAWN_CHECKPOINT(0x800)`。**
3. **主代理现行 R717 候选六图静态全通过**：bridge `exit_door()` 落位 (total-73, 160, 0) yaw 180；maze 出口房东墙 (2170, 4080, 0) yaw 180。依据 srctools 真实刷体 `point_inside`：柜体旋转 hull 6×7×5 采样 0 命中、背墙命中、正面空、地板实、站位 capsule 0 穿模、不压扳机体、不压出口触发体；最近点实体为桥上的门框模型（87.8u）和迷宫顶部光源（58.4u）。
4. **不补 FINALE 就只会出药丸**：这六图当前 nearest area 无 FINALE 位，柜子开箱会进 `isPills=true` 支路出 `weapon_pain_pills_spawn × HealthCount`。要出急救包，必须把下表的区打上 0x40：

| 地图 | 现 3D 最近区 | 柜脚 40u 贴地候选区 | 建议补丁区集合（并集） |
|---|---|---|---|
| bridge_c1 | 12 | 12 | **{12}** |
| bridge_c2 | 11 | 11, 1805, 1804 | **{11, 1804, 1805}** |
| bridge_c3 | 17 | 17, 45, 539, 538 | **{17, 45, 538, 539}** |
| maze_c1 | 376 | 85, 206, 376 | **{85, 206, 376}** |
| maze_c2 | 1503 | 97, 214, 1503 | **{97, 214, 1503}** |
| maze_c3 | 1037 | 99, 197, 1037 | **{99, 197, 1037}** |

5. **HealthCount=2 合理、可保持**：六图各删除 1 颗终点/出口静态急救包，换成 HC=2 柜（净 +1 包，+25%~+33%），符合 R714 对“避免叠加膨胀”的结论，也不与 R713 的 HC=3 规范冲突（R713 是“换掉 1 颗静态包并补终点需求”的净 +2 口径，本轮主代理取更保守的净 +1）。若主代理希望严格照抄 R713 口径可改 3，但学习线建议维持 2。
6. **备选点位**：桥北门垛 (total-73, 420, 0) yaw 180 六图可用；桥 c1 起点安全屋西墙 (-287, 480/60, -96) yaw 0 与南墙 (100, -127, -96) yaw 90 可用；**桥 c3 没有起点安全屋墙体**（起步是露天岸台，背墙未命中），不可照搬；迷宫出口西墙、入口安全屋东/南/西墙五图均通过（c2/c3 全部，c1 同几何；本文给出坐标）。

---

## 1. 源码语义复核（本机 L4D2 源码）

> 源码根：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game`，所有行号以本机文件为准，取自 `tools\evidence\source_quotes.txt` 与定点 Read。

### 1.1 prop_health_cabinet 本体（`shared\terror\prophealthcabinet.cpp` / `.h`）

| 要点 | 源码 | 说明 |
|---|---|---|
| 实体类 | cpp L55 `LINK_ENTITIES_BY_NAME` | 类名 `prop_health_cabinet`，继承 `CDynamicProp`（prop_dynamic 家族），必须有 `model` |
| 唯一自定义 KV | cpp L55 `HealthCount`（整数，进 `m_pillCount`） | 未写时默认值由 datadesc 初值给（0/未设 → clamp 到 1）；写入 1..4 最稳 |
| 内容数量 | cpp L194 `m_pillCount = clamp(HealthCount, 1, 4)` | 超过 4 会被截成 4；**HealthCount=2 有效** |
| 开箱输出 | cpp L57 `OnHealthCabinetOpened` | 供脚本/机关联动，可不接 |
| 监听事件 | cpp L68 `ListenForGameEvent("round_start_post_nav")` | 每张图开图导航加载完成后生成内容 |
| 事件处理 | cpp L83-95 `FireGameEvent` → `SpawnItems()` | 另有 `director_itemmanager.cpp` L318-334：新图首存 revisit 状态前会强制对所有柜子 `SpawnItems()`，`m_hasCreatedContents` L74 保证只跑一次 |
| 生成内容判定 | cpp L98-214 `SpawnItems()` | 见 1.2 伪代码 |
| 物理形态 | cpp L217-229 `Spawn()`：`SOLID_VPHYSICS \| FSOLID_TRIGGER`、`MOVETYPE_NONE`、`EF_NOSHADOW`、`UseTriggerBounds(true, 24)`、碰撞组 `COLLISION_GROUP_NONE` | 不挡路，无刚体；24u 触发包围盒只影响用+HUD/交互判定 |
| 使用规则 | cpp L233-254 `Use()`：仅 survivor 队、`m_isUsed` 一次性、设 `ACT_DOOR_OPEN`（L243）、音效 `Doors.Medkit_Cabinet`、`m_bEnabled=false` | 开一次终身锁定（本局内） |
| 交互方式 | h L33-39 `FCAP_IMPULSE_USE \| FCAP_USE_IN_RADIUS`、`FCAP_MASTER` | 半径内按 +USE 即可，无需精确对准 |
| 物品挂点 | cpp L195-212：`GetAttachment("item1..item4")` 随机 4 选 `m_pillCount` 个，`SetItemCount(1)`、`SF_PHYSBOX_MOTIONDISABLED`、`SF_ITEM_MUST_EXIST` | 依赖模型自带 `item1`~`item4` 挂点（官方 `models/props_interiors/medicalcabinet02.mdl` 具备，R711~R714 实机已验） |

### 1.2 `SpawnItems()` 分支（决定出包还是出药丸）

```
checkpoint = TheTerrorNavMesh()->GetCheckpoint(GetAbsOrigin())        // L114
if (Versus && 下半场) return;                                          // L109-112
if (TheDirector->IsTransitioned() && !IsTransitionScenarioRestart() && !IsMapRestart()) {   // L116
    if (checkpoint && !checkpoint->IsOutwardFacing()) {               // L121
        area = TheTerrorNavMesh()->GetNearestNavArea(WorldSpaceCenter());  // L123
        if (area && area->HasSpawnAttribute(SPAWN_CHECKPOINT)) {      // L124
            m_isUsed = true; ACT_DOOR_OPEN; 设交互碰撞组; return;     // L125-128  ← ⚠过图首帧空柜支路
        }
    }
}
isPills = true;                                                        // L130
if (checkpoint) {                                                      // L131
    ext = checkpoint->GetExtent(); ext.Expand(150,150,150);            // L133-134
    if (ext.IsOverlapping(CollisionProp()->WorldSpaceAABB())) isPills = false;  // L135 → 出急救包
}
if (isPills) {                                                         // L147
    area = TheTerrorNavMesh()->GetNearestNavArea(WorldSpaceCenter());  // L149
    if (area && area->HasSpawnAttribute(SPAWN_FINALE)) isPills = false;// L150 → 出急救包
}
if (Versus && isPills) { area=...; if (area->Has(SPAWN_CHECKPOINT)) isPills=false; } // L156-163
classname = isPills ? "weapon_pain_pills_spawn" : "weapon_first_aid_kit_spawn";        // L165-166
```

结论：
- **只要 nearest area（WorldSpaceCenter 3D 最近区）带 `SPAWN_FINALE`，出包**（L147-154）。
- 带 `SPAWN_CHECKPOINT` 在“过图（IsTransitioned）且非重启”时**若同时存在非朝外 Checkpoint 且该区带 CHECKPOINT** → 柜子被标已用并空柜（L116-129）。本级六图无 info_changelevel → `IsOutwardFacing()` 必为 false（`checkpoint.cpp` L186 / `checkpoint.h` L67, L72-75），所以 **CHECKPOINT 是雷，FINALE 才是安全解**。
- 另注意 `WorldSpaceAABB()` 使用带 24u 触发膨胀的碰撞包围盒（1.1 L221），但只在 checkpoint 存在时影响；本组无 checkpoint，无影响。

### 1.3 Checkpoint 从哪来（为何无 info_changelevel 就一定没有 checkpoint）

- `checkpoint.cpp` L154-156：只有 `SPAWN_CHECKPOINT` 的 NAV 区会被 `CCheckpointCollector` 收集（`L747-758`），`CCheckpoints::Checkpoint`（L779-807）据此构造；没有任何 CHECKPOINT 区 → `GetCheckpoint`（L864-886：从 100u 起、扩到 1000u 的包围盒查询）恒返回 null。
- 即使强行补 CHECKPOINT，因为本组图没有 `info_changelevel` 实体，checkpoint 的 `m_outwardFacing` 恒 false（L186），过图必走空柜支路。

### 1.4 NAV 属性两条施加路径（FINALE 怎么加上去）

| 路径 | 机制 | 源码 | 适用/代价 |
|---|---|---|---|
| A. 静态 `.nav` 字节补丁（本仓 R711~R714 已验证管线） | 直接改 NAV 区 `spawn_attr` 位 | `repo\tool\nav_patch_spawn_attr.py`（`--area-ids` 或 `--rect/--z` + `--attr 0x40`） | 与既有报告口径一致；需在 NAV 复用（仅补 bspSize）之后执行，并纳入静态验收 |
| B. 官方实体 `func_nav_attribute_region` / `point_nav_attribute_region` | `m_spawnflags` 即属性位掩码；`Spawn()` 若 NAV 已加载即 `SetSpawnAttributes(原值 \| m_spawnflags)`；读图时 `terrornav.cpp` L4809-4821 再遍历实体 `AcceptInput("ApplyNavAttributes")` | `terrornav.cpp` L6033-6144（L6086-6094 Spawn 施加、L6126 按位 OR、L6099-6144 InputApplyNavAttributes） | 不改 `.nav`，无需重新 nav_generate；但要在 VMF 里加刷体（`spawnflags=64` 覆盖目标区包围盒），且现有仓库验收脚本目前只认 NAV 字节，建议 R717 仍用 A（若主代理想减少 NAV 再加工可在后续轮次切 B，并同步验收脚本） |

> 两种路径都不需要重烘 NAV；`prop_health_cabinet` 是点实体，不产生刷体，世界几何不变，NAV 复用判定与 R713/R714 相同（仅 `bspSize` 头字段变化由 patch 工具处理）。

### 1.5 SPAWN_FINALE 的客户端/导演副作用（给风险清单用）

| 消费者 | 行为 | 对本组六图的影响 |
|---|---|---|
| `zombiemanager.cpp` L3551-3557 | 非 finale 时不把 FINALE 区用于刷怪；finale 时只用 FINALE 区 | 被标区不刷普通感染者（出口小房间/门前) 无实质损失 |
| `director.cpp` L6817 | FINALE 区跳过 threat | 同上，仅出口局部 |
| `director_itemmanager.cpp` L1161 / L1826 / L2511 | FINALE 区按 finale 规则/跳过常规 item 放置 | 出口小区域，不影响主图物资 |
| `vocalizer.cpp` L683 / L713 | 进入 FINALE 区且 flow>1000 会播“临近终局”语音 | 出口 flow 必 >1000，会多一句台词；R713/R714 已实机接受 |
| `props.cpp` L1304 / `func_break.cpp` L863 | FINALE 区部分可破坏物不再被小僵尸/坦克拆 | 候选 24u 内无可破坏物 |
| `terrorplayer.cpp` L4668 / L4736 | 渗透者 scrimmage 防线从 FINALE 区回退 | 仅靠出口数米的极小区域，可忽略 |
| 幸存者 Bot（`survivorbots` legs battlestations/stayclose） | 把 FINALE 区当 final 防守点 | R713 实机 6/6 通过；本轮建议实机抽查确认无异常 |
| `itemweaponspawn.cpp` L413 | 武器点生成时避开附近有未被推开的急救柜 | 候选点附近无 weapon spawn 点（已核） |

---

## 2. 六图现状快照（final_packages 真源）

体检脚本：`tools\inspect_pkg_r717.py` → `tools\evidence\inspect_pkg_r717.{txt,json}`；几何/NAV 脚本：`tools\analyze_candidates_r717.py` → `tools\evidence\candidates_r717.{txt,json}`。

### 2.1 正式包与构建输出一致性

- `final_packages\bridge_campaign.vpk`（52,152,043 B，mtime 2026-12-31 11:39:36）内 `maps/bridge_c{1,2,3}.bsp/.nav` 与 `_r699_work\out_r699\bridge\` 同名文件**逐字节一致**（`same_bsp=true, same_nav=true`）。
- `final_packages\maze_campaign.vpk`（106,221,203 B，mtime 2026-12-30 21:15:20）内 `maps/maze_c{1,2,3}.bsp/.nav` 与 `_r695_work\out_r695\maze\` 同名文件**逐字节一致**。
- 因此以 out 目录 VMF 做刷体几何核验、以 out 目录 NAV 做区 id 推导，对正式包有效。

### 2.2 实体与 NAV 基线（R717 之前）

| 地图 | 世界刷体/固体总/扳机刷体 | 实体数 | NAV 区 / 分量 / 出生分量(区数) | spawn_attr 非零区 | 柜 / 属性区 / info_changelevel / trigger_finale | 出口方式（VMF 实际 outputs） |
|---|---|---|---|---|---|---|
| bridge_c1 | 304 / 305 / 3 | 73 | 125 / 11 / 0(110) | 0 | 0 / 0 / 0 / 0 | `bridge_exit_trig`→`bridge_exit_cmd:Command "changelevel bridge_c2"` |
| bridge_c2 | 387 / 388 / 3 | 91 | 483 / 33 / 0(319) | 0 | 0 / 0 / 0 / 0 | `"changelevel bridge_c3"` |
| bridge_c3 | 257 / 258 / 3 | 88 | 177 / 8 / 0(167) | 0 | 0 / 0 / 0 / 0 | `bridge_exit_trig`→`bridge_game_end:EndGame` |
| maze_c1 | 1006 / 1168 / 16 | 409 | 495 / 9 / 0(478) | 0 | 0 / 0 / 0 / 0 | `maze_exit_trigger`→`maze_exit_cmd:Command "changelevel maze_c2"` |
| maze_c2 | 1334 / 1526 / 15 | 382 | 683 / 11 / 0(664) | 0 | 0 / 0 / 0 / 0 | `"changelevel maze_c3"` |
| maze_c3 | 2455 / 2790 / 21 | 440 | 484 / 12 / 0(459) | 0 | 0 / 0 / 0 / 0 | `maze_exit_trigger`→`maze_game_end:EndGame` |

- 六图出生点：bridge_c1 (-160,266,-56，地面 -96)、bridge_c2 (120,266,40，桥面 0)、bridge_c3 (-160,266,-56，地面 -96)；maze_c1/c2/c3 均为 (1920,-200,32)。
- 六图出生区均属分量 0，候选区亦都在分量 0（可到达，无孤岛）。
- 读数补充：maze_c1 是夜雨图，VMF 中有 `func_precipitation targetname=maze_rain`（材质 `TOOLS/TOOLSTRIGGER` 的降雨体积，**非碰撞体**）。测量脚本必须剔除，否则会把全图误判为实心（本学习线首跑即暴露此坑，已在 `analyze_candidates_r717.py` 的 `NON_SOLID_KEYS` 中剔除并注释）。
- maze 的 `.nav` 在 out 目录存在 `.bak-*` 轮转（2026-12-30 20:34~21:06 生成期），最终 nav 与正式包一致，不影响结论。

---

## 3. 现行 R717 生成器改动核对（只读快照）

| 项 | bridge (`repo\tool\make_bridge_alone.py`, 85,439 B, mtime 2027-01-01 06:26:09, sha256 `251aecf8…`) | maze (`repo\tool\make_maze_alone.py`, 259,363 B, mtime 2027-01-01 06:26:10, sha256 `89882f2b…`) |
|---|---|---|
| 落位代码 | `exit_door()` L850-887；R717 段 L869-879：`origin (x+23) 160 z`、`angles "0 180 0"`、`model models/props_interiors/medicalcabinet02.mdl`、`HealthCount 2`、`targetname bridge_health_cabinet_end` | L2531-2544：`origin EX1-25 = 2170, Y0+W+240 = 4080, 0`、`angles "0 180 0"`、同模型、`HealthCount 2`、`targetname maze_health_cabinet_end` |
| 墙面数学 | 门垛墙 box `(x+24, 0, z)~(x+48, stub=238, z+160)`，内立面 x=total-72；柜背 local x=-1 → origin.x = 墙面-1 = x+23 ✅ | 出口房东墙 box `(EX1-24=2171, Y0+W, 0)~(EX1, Y0+520, H)`，内立面 2171；origin.x=2170=墙面-1 ✅ |
| 被替换静态包 | 三关各删 1 颗终点静态包 `b.medkit(total-260, 0)`：c1 (8444,472,8)、c2 (8956,472,8)、c3 (8956,472,8)；注释 L1145/L1191/L1261 | 出口静态包 `_r691_supply_spawn("weapon_first_aid_kit_spawn", origin=EX0+80=1725, W+260=4100, 8)` 已删，三关同位置 |
| 起始/终点关系 | 柜位于终点点火门旁（南门垛背墙），c1/c2 过图门、c3 EndGame 门 | 柜位于出口决战房东墙中段（y=4080），距出口触发体北端 y=4300 约 201u、距三台发电机（y=4168~4252）与开关（y=4260）无交集 |
| 备注 | bridge 的 out VMF 实际把 c3 写成 `bridge_game_end:EndGame`、c1/c2 写 changelevel，与现行 `exit_door()` nextmap 传参一致；bridge c1/c3 起步有安全屋（L1109-1114），c2 无安全屋，c3 也无安全屋（L1204-1269 未建墙） | 迷宫三关主题不同但出口房几何同一坐标；台阶/装饰刷体在 c1/c2/c3 均未侵入候选 hull |

---

## 4. 落位逐项核验（现行 R717 候选 + 备选）

### 4.1 判定口径（与 R713 静态验收一致）

- 柜体 hull（`medicalcabinet02.mdl` studiohull，R714 已从游戏 VPK 提取）：本地 x∈[-1.00, 11.62]、y∈[-19.02, 19.02]、z∈[0, 66.07]；朝向 `yaw=180` 时本地 +X → 世界 -X（柜门朝桥面/房间内）。模型朝向约定：yaw 0 朝 +X、90 朝 +Y、180 朝 -X、270 朝 -Y。
- 采样：旋转后内缩 0.5u，6×7×5 = 210 点，用 srctools 真实刷体 `point_inside`（world + func_detail + func_door 等实体固体；`func_precipitation`/`trigger_*` 非碰撞体不入固体表）。
- 背墙点 = origin - 朝向前进 1.5u（即柜背后 0.5u）需命中固体；正面点 = origin + 朝向 1.0u 需为空；地板点 = 正面中点前移 5u 的 z-1 实 / z+1 空。
- 站位 = 正面 48u 处，玩家 capsule（±16，高 71）3×3×3 采样零命中、不在任何 trigger 刷体内。
- 柜体全 AABB 不与任何 `trigger_*`/`info_changelevel` 刷体相交；点实体邻近（水平到 AABB <60u 或 3D <120u）清单。
- NAV：`nearest_area(WorldSpaceCenter)` 3D 最近区 + 柜脚 40u 内贴地候选区（区各角 z 与 origin.z 差 ≤2.5u）+ AABB+150 内 CHECKPOINT 区扫描。

### 4.2 现行 R717 候选结果（六图全部 PASS）

| 地图 | origin / angles | 背墙实体/材质 | 地板材质 | 旋转 AABB | 210 采样命中 | 3D 最近区（dist / dh / dz） | 柜脚 40u 贴地候选区 | 站位区 | 最近点实体 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|
| bridge_c1 | (8631, 160, 0) / 0 180 0 | worldspawn `concrete/concretewall040a` | `concrete/concrete_floor_01` | [8619.38,140.98,0]~[8632,179.02,66.07] | 0 | 12 (33.01 / 0.69 / 33.0) | 12 | 12 | prop_dynamic `checkpoint_doorframe_02.mdl` @ (8644,266,0) dh=87.8 | **PASS** |
| bridge_c2 | (9143, 160, 0) / 0 180 0 | 同上 | 同上 | [9131.38,140.98,0]~[9144,179.02,66.07] | 0 | 11 (35.36 / 12.69 / 33.0) | 11, 1805, 1804 | 11 | 门框模型 @ (9156,266,0) dh=87.8 | **PASS** |
| bridge_c3 | (9143, 160, 0) / 0 180 0 | 同上 | 同上 | [9131.38,140.98,0]~[9144,179.02,66.07] | 0 | 17 (35.36 / 12.69 / 33.0) | 17, 45, 538, 539 | 17 | 门框模型 @ (9156,266,0) dh=87.8 | **PASS** |
| maze_c1 | (2170, 4080, 0) / 0 180 0 | worldspawn `concrete/cinderwall02` | `concrete/blend_blacktop_02` | [2158.38,4060.98,0]~[2171,4099.02,66.07] | 0 | 376 (36.13 / 14.69 / 33.0) | 85, 206, 376 | 206 | light @ (2100,4060,180) dh=58.4 | **PASS** |
| maze_c2 | (2170, 4080, 0) / 0 180 0 | worldspawn `nature/blendrockcavewall` | `nature/dirt_ext_04` | 同上 | 0 | 1503 (36.13 / 14.69 / 33.0) | 97, 214, 1503 | 214 | light @ (2100,4060,180) dh=58.4 | **PASS** |
| maze_c3 | (2170, 4080, 0) / 0 180 0 | worldspawn `metal/metalwall074a` | `metal/metalfloor001a` | 同上 | 0 | 1037 (36.13 / 14.69 / 33.0) | 99, 197, 1037 | 197 | light @ (2100,4060,180) dh=58.4 | **PASS** |

补充读数（均来自 `candidates_r717.json`）：
- 桥：柜 AABB y 140.98~179.02 落在南门垛墙面 y=0~238 内（距门洞边缘 y=238 约 **59u**）；出口触发体 `bridge_exit_trig` 位于 y=238~294，**柜 AABB 与站点点均不在触发体内**，站点点 (c1 8583,160,0) 距触发体 y 向 ≥78u。门垛墙面高 160u（门楣下沿 z=112），柜顶 66.07u 有余量。
- 桥：c2/c3 的柜脚 40u 候选区里 1804/1805、538/539 是门板东侧（x 9175~9200）的窄条 NAV，贴地同高、与出生同分量；按 R713“候选区全补”的验收口径一并打 0x40，副作用仅为这些小条不刷怪，可接受。
- 迷宫：exit 房内可走面被 NAV 划成 3 块（东窄条 2125~2150、中条 2050~2125、南块 1975~2150×3875~4075），因此 3D 最近区（东窄条，如 376/1503/1037）≠ 站位区（中条 206/214/197），**3 块都要补**；出口触发体 `maze_exit_trigger` x=1705~2135、y=4300~4333，柜 AABB 最北 y=4099.02，距触发体 **201u**，最近点实体为顶灯（58.4u），发电机（体块 x 2052~2148, y 4168~4252）与开关（y=4260）均在 69u 外。
- 六图 `checkpoint_within_aabb150` 均为 **0**（基线本来就没有 CHECKPOINT）。
- c1/c2/c3 的 `func_detail`、`func_door` 等实体刷体均未侵入 210 采样点；桥/迷宫出口区无 prop_static 道具挡在柜前。

### 4.3 备选点位（若主代理要挪位/换风格）

| 地图 | 候选 | origin / angles | 背墙/结果 | 备选结论 |
|---|---|---|---|---|
| bridge c1/c2/c3 | 终点门北垛西立面 | (total-73, 420, 0) / 0 180 0 | concretewall040a；y 400.98~439.02 在 294~532 内，距北护栏内沿 516 余 77u | 六图 PASS |
| bridge_c1 | 起点安全屋西内墙 x=-288（中上段） | (-287, 480, -96) / 0 0 0 | concretewall040a，地板 ground=-96；210 采样 0、站位区 0 号分量 | PASS（仅 c1；c3 同坐标背墙未命中=无安全屋墙） |
| bridge_c1 | 起点安全屋西内墙（南段） | (-287, 60, -96) / 0 0 0 | 同上 | PASS（仅 c1） |
| bridge_c1 | 起点安全屋南内墙 y=-128 | (100, -127, -96) / 0 90 0 | 同上 | PASS（仅 c1） |
| bridge_c3 | 起点“安全屋”三点 | (-287,480,-96)/(-287,60,-96)/(100,-127,-96) | **背墙未命中**（露天岸台，无墙） | **不可用**（证实 c3 起步无墙） |
| maze_c1/c2/c3 | 出口房东墙偏南 | (2170, 3980, 0) / 0 180 0 | 材质同主候选 | 三图 PASS |
| maze_c1/c2/c3 | 出口房西墙 | (1670, 4080, 0) / 0 0 0 | 内立面 1669，面朝 +X | 三图 PASS |
| maze_c1/c2/c3 | 入口安全屋东墙 | (2370, -260, 0) / 0 180 0 | 内立面 2371；距 `maze_hint_trig` x≤2220 有 138u | 三图 PASS |
| maze_c1/c2/c3 | 入口安全屋南墙 | (1920, -595, 0) / 0 90 0 | 内立面 -596，出生点背后 | 三图 PASS |
| maze_c1/c2/c3 | 入口安全屋西墙（长武器柜北侧上方） | (1470, -60, 0) / 0 0 0 | 内立面 1469；武器柜占 y -520~-100 | 三图 PASS |

> 备选不是必需；现行候选已全部通过且更贴近“终点/出口”设计语义（R711~R714 惯例：柜放出口/终点房，起点的医疗供给由原有静态包承担）。

---

## 5. NAV 补丁执行方案（FINALE=0x40）

### 5.1 为什么选 FINALE 而不是 CHECKPOINT

- 六图无 `info_changelevel`、无 CHECKPOINT 区；若新增 CHECKPOINT：
  - 过图（`changelevel` 触发后 `IsTransitioned()` 为真）且 checkpoint 非朝外 → L116-129 命中，柜子 **首帧被标已用、清空**，而且该区还带 CHECKPOINT 会让 `GetCheckpoint` 返回非空，把“离 checkpoint 150u”的 2 级支路也激活，语义混乱。
- 仅补 FINALE：
  - 无 checkpoint → L131-145 不触发；`nearest area` 有 FINALE → L150 `isPills=false` → 生成 `weapon_first_aid_kit_spawn × HealthCount` 到模型 item1~4 挂点。
  - 过图与重启都无副作用（L116 分支要求 checkpoint 存在）。

### 5.2 精确到区 id 的补丁表（必须与重建后的 NAV 区编号一致）

| 地图 | 现 3D 最近区 (WorldSpaceCenter) | dist/dh/dz | 站位落区 | 柜脚贴合候选 | **补丁区（0x40）** | 补丁后预期 spawn_attr |
|---|---|---|---|---|---|---|
| bridge_c1 | 12 | 33.01 / 0.69 / 33.0 | 12 | 12 | **12** | FINALE |
| bridge_c2 | 11 | 35.36 / 12.69 / 33.0 | 11 | 11,1805,1804 | **11, 1804, 1805** | FINALE |
| bridge_c3 | 17 | 35.36 / 12.69 / 33.0 | 17 | 17,45,539,538 | **17, 45, 538, 539** | FINALE |
| maze_c1 | 376 | 36.13 / 14.69 / 33.0 | 206 | 85,206,376 | **85, 206, 376** | FINALE |
| maze_c2 | 1503 | 36.13 / 14.69 / 33.0 | 214 | 97,214,1503 | **97, 214, 1503** | FINALE |
| maze_c3 | 1037 | 36.13 / 14.69 / 33.0 | 197 | 99,197,1037 | **99, 197, 1037** | FINALE |

- 依据：R713 落位规范 v1 的“3D 最近区 ∪ 柜脚 40u 内贴地候选区”并集口径；因为引擎实际调 `GetNearestNavArea(WorldSpaceCenter())`（L123/L149），其 3D 选择在 R713 曾与外部 3D 最近区不一致，所以补全区集合留冗余。
- 若主代理重建 NAV（不推荐，重烘成本高且可能改区 id）：重建后必须重新跑 `analyze_candidates_r717.py` 取新 id 并重打补丁。
- 机器可读清单：`tools\evidence\patch_plan_r717.json`（含 origin/angles/HC/区 id/预期产出）。

### 5.3 操作顺序建议（给主代理的落地管线）

1. 用现行生成器重建六图 VMF/BSP（桥 c1/c2/c3 对应 `make_bridge_alone.py`，迷宫三关对应 `make_maze_alone.py`；注意 c3 的 nextmap/结局链路沿用现有导出规则）。
2. NAV 复用：沿用仓库既有 `nav_decide/nav_patch`（仅 bspSize）流程；因新增柜是点实体，世界刷体不变，预期 `REUSE_NAV`。
3. 对复用的 `.nav` 执行 `nav_patch_spawn_attr.py --area-ids <上表> --attr 0x40`（六图分别执行；该脚本现成支持 `--area-ids`）。
4. 静态验收：断言每图 `prop_health_cabinet=1`；目标区 `spawn_attr & 0x40 != 0`；AABB+150 内无 CHECKPOINT 区；柜体 210 采样 0 命中；`weapon_first_aid_kit_spawn` 计数 = 基线 -1（桥 c1/c2/c3: 3；迷宫 c1: 3、c2: 2、c3: 3）；无新增 `trigger_finale`/`info_changelevel`。
5. 实机探针（下一轮或主代理）：spawn 控制台检查 `ent_fire <targetname> ...` 不行就按既有 R711/R713 探针口径：开图后 `ent_find prop_health_cabinet` → 看 `m_hasCreatedContents=1`、近柜有 2 颗 `weapon_first_aid_kit_spawn`（非 pills）、按 +USE 后 `m_isUsed=1`、`sequence` 为开门动作、`OnHealthCabinetOpened` 触发；过图后（从 c1 changelevel 进 c2）确认 c2 的柜仍未被标已用、内容完整（验证 FINALE 路线免疫 L116-129）。

---

## 6. HealthCount 与平衡影响

| 地图 | 基线静态急救包（包 spawn 数） | R717 删除的包位置 | R717 后静态包 | 柜 HealthCount | 开柜可获包 | 合计可获包（静态+柜） | 相对基线 | 药丸 | 肾上腺素 | 弹药点 |
|---|---|---|---|---|---|---|---|---|---|---|
| bridge_c1 | 4 | (8444, 472, 8) = total-260 | 3 | 2 | +2 | 5 | **+1** | 1 | 1 | 6 |
| bridge_c2 | 4 | (8956, 472, 8) | 3 | 2 | +2 | 5 | **+1** | 1 | 1 | 7 |
| bridge_c3 | 4 | (8956, 472, 8) | 3 | 2 | +2 | 5 | **+1** | 1 | 1 | 7 |
| maze_c1 | 4 | (1725, 4100, 8) | 3 | 2 | +2 | 5 | **+1** | 4 | 1 | 10 |
| maze_c2 | 3 | (1725, 4100, 8) | 2 | 2 | +2 | 4 | **+1** | 4 | 1 | 9 |
| maze_c3 | 4 | (1725, 4100, 8) | 3 | 2 | +2 | 5 | **+1** | 4 | 1 | 10 |

- 对照 R713/R714 口径：cruise 被批“静态 2+模板 1 → 3 颗，若 HC=3 则总量 6、+100% 膨胀”；island/wheat 取 HC=3；skyisle 取 HC=2。本轮主代理取 **HC=2 替换 1 颗 → 净 +1（+25%~+33%）**，风险最低，学习线**建议保持 HC=2**，不建议改为 3。
- 柜是 +USE 一次性、开柜才出包，且位于终点/出口，拿包本身带来“停下来交互”的成本，平衡上比静态包更温和。
- pills/肾上腺素/弹药基线未被本轮改动；桥 c2/c3 弹药 7、迷宫 c1/c3 10 属既有设计，不在本轮讨论范围。

---

## 7. 风险清单与验收开关

| # | 风险 | 证据/触发条件 | 规避 |
|---|---|---|---|
| R1 | 过图首帧空柜 | 仅当存在 CHECKPOINT 区且该区带 CHECKPOINT（L116-129） | **不打 0x800**；AABB+150 内保持 0 个 CHECKPOINT（现为 0） |
| R2 | 不开 FINALE → 出药丸 | nearest area 无 FINALE 时 L150 不命中 | 严格按 §5.2 六图区 id 集合打 0x40；含 c2 的 1804/1805、c3 的 45/538/539 |
| R3 | 引擎 3D 最近区与外部计算不一致 | R713 实测过 engine 选到“非 3D 最近”的贴地区 | 取并集（3D 最近 ∪ 柜脚 40u 贴地），并把站位区一并覆盖（maze 206/214/197 已含在并集内） |
| R4 | NAV 未随 BSP 复用校验 | BSP entity lump 变了，`bspSize` 必须 patch | 走既有 nav_patch（仅 bspSize）流程，勿裸拷旧 nav |
| R5 | maze_c1 雨体积误判 | `func_precipitation maze_rain` 覆盖整图（TOOLS/TOOLSTRIGGER 材质） | 验收/脚本把 func_precipitation 当非碰撞体积剔除（`NON_SOLID_KEYS` 已含） |
| R6 | 位置被墙饰/道具侵入 | 主题 c1 城市/ c2 洞穴/ c3 机械各自刷体不同 | 重建后重跑 210 采样；当前三主题均干净 |
| R7 | 模型/挂点/键名错误 | 依赖 `medicalcabinet02.mdl` 的 item1~4、`HealthCount`、类名 | VMF 用 `model models/props_interiors/medicalcabinet02.mdl`、`HealthCount 2`（现生成器已对） |
| R8 | FINALE 副作用 | 出口区域不刷怪/台词/物品放置变化（§1.5） | 补丁集合限定在出口内 2~4 个小区；实机抽查 c1/c2 过图与 c3 终局体验 |
| R9 | 命名不一致（可选） | 现行 c3 也用 `_end` 后缀 | 若讲究与 R711/R713 一致，可给 c3 用 `_finale`；仅命名，无功能差 |
| R10 | 平衡膨胀 | 若后续再加静态包/增大 HC | 保持“替换 1 颗静态包 + HC=2”，总量净 +1 |

### 7.1 静态验收断言（建议主代理写进校验脚本）

1. 每图 `prop_health_cabinet` 恰 1 个，`origin/angles/HealthCount=2/targetname` 与 `patch_plan_r717.json` 一致。
2. 世界刷体几何与基线一致（或 `nav_decide` 判 REUSE_NAV）；NAV 复用后目标区 `spawn_attr & 0x40` 全为真。
3. AABB+150 内 `SPAWN_CHECKPOINT` 区数 = 0（全 nav 也建议断言 0）。
4. 210 采样 0 命中、背墙 1、正面 0、地板实空正确、站位 capsule 0、站位不在 trigger 内、柜 AABB 与 trigger 刷体无交。
5. `weapon_first_aid_kit_spawn` 计数 = 基线-1；`weapon_pain_pills_spawn` 不变；弹药/汽油不变。
6. 无新增 `trigger_finale`/`info_changelevel`；`point_servercommand` 的 changelevel/EndGame 链路不变。
7. 实机探针（若有）：开图后柜旁为 2 颗 `weapon_first_aid_kit_spawn`、无 pills；+USE 后 `m_isUsed=1`；过图到下一关后下一关柜完好。

---

## 8. 局限与未覆盖

- 未实机、未编译、未导航重建；所有结论为静态（VMF 刷体 + BSP 实体 + NAV 字节）与源码推导。特别是 R3（引擎实际选哪个区）只有实机才能 100% 盖棺，所以按 R713 口径做了冗余补丁。
- 模型碰撞包围盒中心按模型 studio hull 假定（z≈33.035），未读引擎运行时 `CollisionProp()` 实际值；R711~R714 同假定实机已验，如实机探针能打印 `WorldSpaceCenter` 请回填。
- maze 主题装饰细节（func_detail 之外的贴图/贴花/光源）不影响碰撞；点实体邻近清单已列最近实体（灯 58.4u、门框 87.8u），未见 24u 内遮挡物。
- 现行 R717 生成器快照可能在主代理后续编辑中继续变化；若候选坐标/HC/模型字段变化，请以 `patch_plan_r717.json` 的坐标与区 id 为准并重跑 `analyze_candidates_r717.py` 复核。

---

## 9. 证据与脚本索引

| 路径 | 用途 |
|---|---|
| `D:\L4D2_Work\_r717_study\tools\inspect_pkg_r717.py` / `evidence\inspect_pkg_r717.{txt,json}` | 正式包 vs out 字节比对、实体计数、出口链路、NAV 属性直方图 |
| `D:\L4D2_Work\_r717_study\tools\analyze_candidates_r717.py` / `evidence\candidates_r717.{txt,json}` | 六图 × 全部候选的 210 采样/背墙/地板/站位/扳机/邻近实体/NAV 分析 |
| `D:\L4D2_Work\_r717_study\tools\evidence\patch_plan_r717.json` | 机器可读落位 + FINALE 区 id 补丁清单 |
| `D:\L4D2_Work\_r717_study\tools\evidence\source_quotes.txt` | 源码行号引用汇总（283 行） |
| `D:\L4D2_Work\_r717_study\tools\evidence\sources_meta.json` | 全部引用文件 bytes/sha256/mtime |
| `D:\L4D2_Work\_r717_study\tools\evidence\candidates_run.log` | 脚本运行日志（exit 0） |

> 信心指数：8/10（静态几何与源码语义为硬证据；NAV 引擎实际选区的唯一不确定性已按并集口径对冲；未实机验证扣分）。
