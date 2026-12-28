# R671 学习报告：highrise / city c3 出生房地面 NAV 未采样缺口

> 只读学习线产出（不启动游戏、不编译、不修改 repo 工程文件、不碰门禁锁）。
> 产出日期：2026-12-29（UTC+8）。证据根目录：`D:\L4D2_Work\_r671_study\`（本报告）、`D:\L4D2_Work\_r669_work\logs\nav_reachability_r669.json`、`D:\L4D2_Work\_r668_work\out_r668\highrise\`、`D:\L4D2_Work\_r667_work\out_r667\city\`、`D:\L4D2_Work\l4d2_src\l4d2_src-main\`。

---

## 0. 结论摘要（先看这一段）

1. **缺口是真的，而且只在 c3**：R669 日志 `highrise_c3` 行 `areas=6940, components=83, main_comp_size=6752 (97.29%)`，`spawn_room_nav_gaps=4`（4 件起点补给全部 `nav_reachable=false / spawn_adjacent_only`）；`highrise_c1`（`max_abs_dz=2.8`）和 `highrise_c2`（`max_abs_dz=17.54`）没有这个缺口。
2. **出生房里唯一的地面级 NAV area 不存在**：按出生房内框 `x∈[-1270.9,-902.9], y∈[-1692.75,-1324.75]` 逐 area 求交，`highrise_c3` 与 `city_c3` 都**只有 1 个 area 相交**——`area 118`，`375×375, z=667.03`，即**顶板上表面**；`z∈[470,510]` 区间内的 area 数为 **0**。离出生点最近的 area 也是 118（水平距 0，高度差 172.03u / R669 记录 `dz=136.03`，口径差异见 §5）。
3. **直接肇事者是出生房内那块 0.8u 厚的旋转 `func_detail` 人行横道覆盖层（crosswalk，top z=489，solid id 35455 / 父实体 id 34453）**：L4D2 `TerrorNavMesh::AddWalkableSeeds` 只用 `weapon_ammo_spawn` 与 `info_landmark` 做种子；出生房这枚 `info_landmark` 在 `(-1086.9,-1508.75,463)`，SnapToGrid 后落到 `(-1075,-1500)`，`FindGroundForNode` 向下打的就是 crosswalk 顶面 **489**，不是世界地面 483。于是种子节点落在 489，483 只在不被 crosswalk 覆盖的西侧窄带里靠 6u 落差旁生，整房 483/489 两层**都长不出能被 `TestArea` 接受的 area**（离线复现详见 §1.3、§2）。
4. **`city_c3` 与 `highrise_c3` 完全同源同缺**：两份 VMF **字节完全相同**（MD5 均为 `7321AA277C22735505AC42ECCF48A002`，12,647,803 字节），NAV 都是 6940 个 area、出生房 footprint 内都只有 area 118（z=667.03）。**修一次两边一起好**。
5. **修复首选不改几何碰撞、只消掉 489 这层"多余的顶面"**：把出生房里那块 crosswalk 覆盖层做成"顶面与世界地面 483 齐平"（或直接去掉房内那几块覆层，改用贴花/overlay），重新 `nav_generate` 即可恢复 483 地面 area；只把 `func_detail` 改成 world brush（路径 A）**对 NAV 采样零效果**（碰撞面不变）。
6. **合规面片修复（手补 .nav）只作兜底**：NAV 版本 L4D2 subversion 14，头里带 `bsp_size`、area 列表按 id 有序、四向连接用相对偏移；手补一旦漏改链接或 id 顺序会静默坏寻路，且下次 `nav_generate` 会被覆盖。**不建议作为首选**。

---

## 1. 事实（代码与数据可复核）

### 1.1 R669 审计日志（原始数据）

来源：`D:\L4D2_Work\_r669_work\logs\nav_reachability_r669.json`（`z_tol=32.0, xy_tol=1.0, spawn_near=96.0`）。

| map | areas | components | main_comp_size | main_share | max_abs_dz | spawn_room_nav_gaps |
|---|---|---|---|---|---|---|
| highrise_c1 | 6588 | 86 | — | 0.9666 | 2.8 | 0 |
| highrise_c2 | 8766 | 77 | — | 0.976 | 17.54 | 0 |
| highrise_c3 | 6940 | 83 | 6752 | 0.9729 | 184.03 | **4** |

`highrise_c3` 4 件起点补给（全部 `spawn_dist_xy=80.0`、`spawn_adjacent=true`、`reachable_from_start=true`、`nav_reachable=false`、`on_nav=false`）：

| 类别 | x | y | surface_z | area_id | area_z | dz |
|---|---|---|---|---|---|---|
| weapon_smg_spawn | -1166.9 | -1508.75 | 483 | 118 | 667.03 | 184.03 |
| weapon_pumpshotgun_spawn | -1006.9 | -1508.75 | 489 | 118 | 667.03 | 178.03 |
| weapon_pistol_spawn | -1086.9 | -1588.75 | 483 | 118 | 667.03 | 184.03 |
| weapon_first_aid_kit_spawn | -1086.9 | -1428.75 | 489 | 118 | 667.03 | 178.03 |

`start_areas`：`info_player_start=(-1086.9,-1508.75,495)`，最近 area 为 `118`（`area_z=667.03, dz=136.03, dist_xy=0`）；汇总 `supplies_total=56, nav_verified_total=52, spawn_adjacent_only_total=4, spawn_room_nav_gap_maps=["highrise_c3"]`。

### 1.2 出生房几何（VMF / BSP 实读）

来源：`highrise_c3.vmf` / `city_c3.vmf`（两者 MD5 相同）、`highrise_c3.bsp`、`city_c3.bsp`；脚本 `analyze_spawn_room.py`、`scan_spawn_floor_surfaces.py`、`dump_bsp_seed_entities.py`，输出 `highrise_c3_spawn_room.json`、`city_c3_spawn_room.json`。

- 出生点 `info_player_start = (-1086.9, -1508.75, 495)`；出生房内框 `x∈[-1270.9,-902.9]`、`y∈[-1692.75,-1324.75]`。
- 世界地面（world brush，`concrete_floor_01` 三块）顶面 = **483**。
- 墙 `z∈[459,651]`；顶板 `651..667`，顶面 = **667**（材质 `ground_sidewalk_a`）→ 这就是 area 118。
- 北墙门洞 `x∈[-1114.9,-1058.9]`，门楣 `587..651`，门实体 `prop_door_rotating_checkpoint` 在 `(-1114.9,-1700.75,535.67)`；门外有顶面 **501** 的 `func_detail` 台阶与 world 483 地面。
- 房内地面之上覆着一块旋转 `func_detail` 覆盖层（crosswalk）：solid id `35455`，父实体 id `34453`，**顶面 489，厚 0.8（488.2..489）**，四边形顶点约 `(-971.79,-1584.49) (-867.84,-1426.5) (-1098.07,-1275.03) (-1202.02,-1433.02)`，材质 `coord2map/ground_crosswalk`。
- `func_nav_attribute_region` 两处（z 459..483，spawnflags 2048/8192）：源码 `CFuncNavAttributeRegion::Spawn` 有 `AddSolidFlags(FSOLID_NOT_SOLID)`，`InputApplyNavAttributes` 期间临时去 NOT_SOLID、结束又加回 → **不是碰撞阻挡**。
- `trigger_once` 同理非实体阻挡。
- 房间附近 BSP 实体：`info_landmark` 3 个，其在出生房的为 `(-1086.9,-1508.75,463)`（checkpoint_landmark）；`weapon_ammo_spawn` 4 个：`(-589.13,-597.52,471)`、`(-125.78,170.43,471)`、`(1131.72,1632.36,471)`、`(3457.13,2567.15,471)`；`info_player_start` 不参与种子（见 §1.4）。

### 1.3 离线采样复现（`sim_nav_sample.py`）

脚本按 `nav_generate.cpp` 语义实现：种子 xy SnapToGrid(25) → `FindGroundForNode`（从 `z+55-0.1` 向下打 hull，mins(-0.45,-0.45,0)、maxs(0.45,0.45,55)，落点 `z` 到 `z-400`）→ `SampleStep` 四向 25u 步进、StepHeight=24、ClimbUpHeight=200、`StayOnFloor`、节点同一性按 `CNavNode::GetNode` 的 `|dz| < 0.45*25 = 11.25` 容差。

实测输出（复跑命令 `python D:\L4D2_Work\_r671_study\sim_nav_sample.py`）：

- 种子 `src=(-1086.90,-1508.75,463.00)` → `snap=(-1075.0,-1500.0)` → `ground ok=True pos=(-1075.00,-1500.00,489.00)`；**落点是 489，不是 483**。
- 总节点 2185；出生房 footprint 内 454 个节点，z 分布 `{483:96, 489:74, 501:28, 667:256}`。
  - 483 只长在不被 crosswalk 覆盖的西侧（`x ≤ -1100` 那一窄带，约 2~4 格宽）；
  - 489 长在 crosswalk 覆盖的中/东半部；
  - 501 是门外台阶（门洞处进入）；
  - 667 是顶板上表面，由门外 501 经 ClimbUpHeight≤200 的台阶式抬升长出来。
- ASCII 图层留档：483 覆盖 `y∈[-1675,-1425]` 且 `x∈[-1250,-1100]` 的西侧梯形；489 覆盖中/东侧平行四边形；667 铺满 375×375 整面。

### 1.4 引擎源码（本地 `l4d2_src-main`，可检索复核）

- `game\server\terror\terrornav.cpp:5662` `TerrorNavMesh::AddWalkableSeeds()`：种子实体只有 `weapon_ammo_spawn` 与 `info_landmark`；取 `GetAbsOrigin()` 后 `SnapToGrid(x/y)`，再 `FindGroundForNode()`，成功才 `AddWalkableSeed`。
- `game\server\nav_generate.cpp:3977` `CNavMesh::AddNode()`：先 `CNavNode::GetNode(destPos)`，已有同位置节点就复用（`useNew=false`，当前节点不变）；`CNavNode::GetNode`（`nav_node.cpp:412`）同 xy 且 `|dz| < 0.45 * 25 = 11.25` 判为同一节点。
- `nav_generate.cpp:2966-3118` `TestArea`：逐 nodes 检查 crouch/属性一致、`IsCovered()`、`IsClosedCell()`、`CheckObstacles`，多节点 area 还要满足 `offPlaneTolerance = 5.0`（`DotProduct(pos, normal)+d ≤ 5`）。
- `nav_generate.cpp:2860-2869`：`node->m_isBlocked[SOUTH_EAST]` 为真则直接拒绝建面；`nav_node.cpp:279-332` `TestForCrouchArea` 打不到蹲姿空间时 `m_isBlocked[cornerNum] = true`。
- 生成常量：`GenerationStepSize=25`、`StepHeight=24`、`ClimbUpHeight=200`、`DeathDrop=400`、`MaxTraversableHeight=24`（`nav_generate.cpp` / `nav.h`）；`MASK_ZOMBIESOLID_BRUSHONLY`（`game\shared\terror\terrorshared.h:27-28`）。
- `terrornav.cpp:6066` / `6099`：`func_nav_attribute_region` 是 `FSOLID_NOT_SOLID`，`InputApplyNavAttributes` 只是给 area 打 spawn attributes（`SetSpawnAttributes` / `PRECISE` / `CROUCH` / `STAIRS`），**不会删除或关闭 area**。

### 1.5 city_c3 对照（本次新做，脚本 `check_city_c3_spawn_nav.py`，输出 `nav_spawn_check_r671.json`）

| 指标 | city_c3 | highrise_c3 |
|---|---|---|
| nav 路径 | `D:\L4D2_Work\_r667_work\out_r667\city\city_c3.nav`（19,821,512 B） | `D:\L4D2_Work\_r668_work\out_r668\highrise\highrise_c3.nav`（19,827,577 B） |
| area 总数 | 6940 | 6940 |
| 最近出生点 area | 118 | 118 |
| 该 area 矩形 / z | nw(-1275,-1700,667.03125) se(-900,-1325,667.03125) | 同左，完全一致 |
| 出生房 footprint 内相交 area 数 | 1（仅 118） | 1（仅 118） |
| z∈[470,510] 的房内 area | 0 | 0 |
| z∈[650,680] 的房内 area | 1 | 1 |
| VMF MD5 | `7321AA277C22735505AC42ECCF48A002` | 同左（字节相同，12,647,803 B） |

→ **city_c3 与 highrise_c3 同源同缺**（同一份 VMF 字节流 + 同样只有 667 顶板的 area 118）。c3 出生房这套几何是两张图共用的模板，修复应落在生成器模板层，一次改两张图同时生效。

### 1.6 已排除的嫌疑

- `func_nav_attribute_region`：`FSOLID_NOT_SOLID`，只打属性，不阻挡、不删 area（§1.4）。
- `trigger_once`：非碰撞。
- `nav_generate` 日志本身：R668/R669 两份日志 sampling 正常（`navgen_highrise_r669_highrise_c3.log`、`repo\reports\navgen_highrise_c3_20261228-230822.log`，358.8s），没有报错可归因。
- `info_player_start` 不产种子：L4D2 种子只吃 `weapon_ammo_spawn` 与 `info_landmark`（§1.4）；且 4 枚 `weapon_ammo_spawn` 都在别的房间/屋顶，出生房这枚 `info_landmark` 是唯一能往房内播种的源，而它被 crosswalk 顶面截走了。

---

## 2. 机理判断（哪些是定论，哪些是推断）

### 2.1 定论（高置信）

1. 出生房 483 地面与 489 crosswalk 顶面在 6u 内叠了两层水平面，而 **种子必然落在 489**（种子 xy 正好在 crosswalk 平行四边形内，`FindGroundForNode` 自上而下取第一个可站面）。
2. 房内「地面级」area 一个都没有（6940 个 area 中房内 footprint 只有 667 顶板的 118），而 667 是**顶板外侧上表面**，正常游玩根本走不上去；bots 在房内等于「无 NAV 可用」。
3. `city_c3` 同源同缺（字节同一 VMF）。

### 2.2 推断（中等置信，需实机验证）

- **为什么 483 和 489 都没能成面**：按 §1.3 离线复现，节点是长出来了的（483 96 个、489 74 个），所以问题出在「节点 → area」这步被 `TestArea` 拒了。最可能的拒因组合：
  1. **平面容差**：同 xy 的 483 节点与 489 节点被 `GetNode` 视作同一节点（差 6 < 11.25），跨边界的闭合格子出现 483/489 混高，多节点 area 要求 `offPlaneTolerance=5.0`，6u 直接超差；
  2. **crouch/blocked 一致性**：crosswalk 0.8u 薄板立边紧贴节点，`TestForCrouchArea` 的角向矩形可能擦到板边 → `m_isBlocked[corner]`/`m_crouch` 置位，`TestArea` 要求面内全部节点 crouch 一致且非 crouch 时 `m_isBlocked` 全假；
  3. 剩下 483 的 96 个节点全在西侧窄带，`IsClosedCell()` 需要 2×2 双向闭合格子，条带宽度不足（复现里 483 条带最宽约 4 格，但贴着 crosswalk 边界的那一半格子都是混高格子）。
- **为什么 667 成了**：门外 501 台阶 → 经 `ClimbUpHeight≤200` 的台阶式抬升探到 667 顶板，667 是一整块 375×375 平顶、无遮挡无双层，`TestArea` 一路通过，于是 118 被建成并连到 501/580 外围 area。这是"副产品"，不是给玩家用的。

> 该推断未实机验证（本轮为只读学习线）。离线模拟已尽量贴近源码（hull 尺寸、StepHeight、ClimbUpHeight、GetNode 的 11.25 容差），但仍未复现出「节点有、area 无」，说明真实拒绝点落在 `TestArea` 内部细节或我简化的碰撞集合上。

---

## 3. 四种修复路径比较

| 路径 | 做法 | 是否能恢复房内 483 地面 area | 风险 | 结论 |
|---|---|---|---|---|
| **A. func_detail → world brush** | 把 crosswalk 覆盖层所在 `func_detail` 实体改成 world 几何 | **不能**。`func_detail` 在 BSP 里仍是实体碰撞面（编译时并入 world，只是不切 vis/不封口），`nav_generate` 的 trace 走的是同一套碰撞面，489 顶面照样在，种子照旧落 489 | 无（但白干；VDC 明确 func_detail 只影响可见性/切割，不影响碰撞） | 否决（本轮判据） |
| **B. 调整房内地面采样几何**（首选） | 让房内只剩一个水平面：① 把 crosswalk 覆层压到与 world 地面齐平（顶面 483，厚度收进地面内），或②直接删掉房内这几块 crosswalk 覆盖层（改用 `info_overlay` / 贴花，或挪到房外地面），或③把房内覆层整体上移/下移出采样区 | **能**。地面恢复成单一 483 平面 → 种子 `FindGroundForNode` 落 483 → 整房闭合格子 `TestArea` 通过 | 低。需同步核对两处：4 件起点补给 `surface_z` 中 2 件从 489 变 483（R669 审计有 ±32 容差，仍通过）；`func_nav_attribute_region`（z 459..483）与新 483 面贴合是否要 +1u fudge（源码 `areaExtent.hi.z += 1.0f` 已有） | **推荐** |
| **C. nav 重采样 / 加种子** | 不改几何，只重跑 `nav_generate`；或往房内加 `weapon_ammo_spawn`（种子实体）迫它从 483 播种 | **半成**。几何没变，重跑结果确定复现；加种子只能在不被 crosswalk 覆盖的西侧窄带播出一个条带 483 area，489 覆盖区仍分裂且连通质量差 | 中：改生成器出口让种子实体进地图，改了玩法实体分布；且要避开 crosswalk 覆盖 xy 否则又落 489 | 不推荐（除非不敢动模板几何） |
| **D. 合规面片修复（手补 .nav）** | 按 `NAV (file format)` 手写/脚本注入房内 483 area，并补四向 connection、保持 area id 有序、更新头 `bsp_size` 等 | **能但不持久**：下次 `nav_generate` 就被覆盖；且 L4D2 subversion 14 字段多（place/attrs/hiding spots/encounter paths/ladders），漏项就是静默坏寻路 | 高：格式风险 + 被重生成覆盖 + 无法进生成器主干 | 仅兜底 |

**修复落点建议（给主代理的裁定输入）**：改生成器模板里 c3 出生房那块 crosswalk 覆盖层（顶面 489 的 `func_detail` solid 35455 / 实体 34453），做成「与 483 地面齐平」或「房内不铺覆层」，然后对 highrise_c3 与 city_c3 各自重跑一次 `nav_generate`；不要做 A 和 D，不要只加种子（C）。

---

## 4. 验证方案与验收阈值

### 4.1 可信脚本化逐件拾取验证（优先、可 CI 化）

复用仓库现成工具：`tool\r494_nav_conn_audit.py`（连通块审计）、`tool\r435_nav_lint.py`（orphan lint）、`tool\r462_nav_gate.py`（NAV 证据闸门思路）；本轮同口径审计用 `D:\L4D2_Work\_r669_work\audit_nav_reachability_r669.py` + `D:\L4D2_Work\_r671_study\check_city_c3_spawn_nav.py`。

验收阈值（全部达标才算修好）：

1. `spawn_room_nav_gaps = 0`（R669 脚本输出）；4 件起点补给 `on_nav=true` 且 `nav_reachable=true`。
2. 出生点最近 area 的 z 与 483 差值 `≤ 8u`（对齐 c1 的 2.8u 量级）；`start_areas[0].dist_xy = 0`。
3. 出生房 footprint 内 `z∈[470,510]` 的 area 数 `≥ 1`（当前 0）；房内 area 的 NW/SE 多边形覆盖出生点与 4 件补给 xy。
4. 这 4 件补给到出生点 area 的 `|dz| ≤ 32u`（对齐 R669 的 Z_TOL），且在同一连通分量（`start_comps[0]`）。
5. 连通性不退化：`main_share ≥ 0.97`（c3 当前 0.9729），`components` 不增加（当前 83）；`r435_nav_lint` 新增 orphan 为 0。
6. 规模合理：新 nav 的 `areas` 与 6940 差值 `≤ ±3%`，`nav 文件 BSP size match=true`。

### 4.2 BOT 整关实走 / 实机验证（第二层）

- **触发 nav_generate 不靠焦点**：用 `tool\r511_make_navharness.ps1` 给 VMF 注入 `logic_auto → point_servercommand : "sv_cheats 1;nav_generate"` 夹具编译（夹具 BSP 只用来产 nav，不进发布包；产物 nav 用头里 `bsp_size` 对齐正式 BSP，见 `tool\r512_nav_patch_bspsize.mjs`）。
- **BOT 走位**：沿用现有 bot 夹具与自动脚本套路（`tool\r195_bot_fullroute.ps1` 的键控+截图、`tool\r253_bot_test.py` + `bot_probe.nut` 的 `NavPath` 查询、`tool\r603_navharness_inject.py` 的 navharness 注入、`tool\capture-game.ps1` 截图）。
- 验收阈值（实机）：
  1. 进图后 `nav_generate` 日志无 error，产出的 nav 通过 §4.1 全部脚本阈值；
  2. 从 `info_player_start` 向 4 件补给各查一次 `NavPath`：路径长度 `≤ 400u`（直线 80u，留余量），路径终点与补给 xy 距离 `≤ 32u`；
  3. 放 3 个 survivor bot 在出生房内：`≤ 5s` 内有 bot 起步走到补给旁、`≤ 15s` 内 4 件被拾取（截图取证，逐件记录）；
  4. 整关实走（若跑 fullroute）：不卡在出生房门口，能走出门洞上 501 台阶。

### 4.3 防回归

- 生成器侧加静态门：生成 c3 后自动跑 §4.1，不达标不让进发布包（类似 `r462_nav_gate.py` 退出码分流）。
- 在生成器模板注释里写明：**出生房地面禁铺高于地面的 detail 覆层（≥1u 就可能吃种子）**；`ground_crosswalk` 覆盖层若要保留，必须顶面与地面齐平。

---

## 5. 不确定项

1. **`TestArea` 的具体拒因未实机证实**：离线复现给出「483:96 / 489:74 节点存在但无 area」，说明拒绝发生在建面阶段（`offPlaneTolerance=5.0` + crouch/blocked 一致性最可能），但我没有在真实引擎里打 `nav_show_nodes`/`nav_test_node` 验证（本轮不启动游戏）。→ 修 B 路径后若有异常，第一时间用 `nav_show_nodes 1` 看房内节点层。
2. **R669 的 `start_areas.dz=136.03` 与我的口径 `667.03-495=172.03` 不一致**（补给行 184.03/178.03 两边一致）。136.03 可能来自 R669 对 area 的 z 取了别的插值口径，需主代理核对 `audit_nav_reachability_r669.py` 的 `area_z_at` 用法；不影响结论（都指向 667 顶板）。
3. 离线模拟是「简化碰撞」（只取 solid 的 AABB/贴面），没有包含 `prop_door_rotating_checkpoint` 等活动实体与 `Readability` 等过滤；这可能是复现不出「无 area」的原因之一。
4. 本报告未做 web 检索以外的外部资料佐证，外部来源只用于「格式/命令/工具概念」（见 `sources_r671.json`），结论以本地源码与实读文件为准。

---

## 6. 信心指数

- 「出生房 483/489 无 area、只有 667 的 118、4 件起点补给 nav_reachable=false」：**9/10**（三重证据：R669 JSON、VMF/BSP 几何、nav_parser 独立复核）。
- 「肇事者是 0.8u 厚 crosswalk `func_detail`（top 489）截走种子」：**8/10**（种子落点 489 已复现；489/483 双层导致建面失败为强推断）。
- 「city_c3 与 highrise_c3 同源同缺」：**9.5/10**（VMF MD5 字节相同 + nav 完全相同计数与 area 118）。
- 「四种修复路径优劣排序 B > C > D > A（A 无效）」：**7.5/10**（A 无效由 VDC + 碰撞面实测支撑；B/C 的收益依赖 §2.2 推断成立）。
- 「TestArea 具体拒因（offPlaneTolerance/crouch/blocked 哪条占主导）」：**5.5/10（低于 7，标注：未实机验证，属推断）**。

---

## 7. 来源

### 7.1 本地源码（只读引用）
- `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\nav_generate.cpp`（`AddNode` 3977、`TestArea` 2860/2966、`SampleStep` 4248、`TraceAdjacentNode` 4145、`StayOnFloor` 4120、`FindGroundForNode` 约 4080、`CreateNavAreasFromNodes` 3247、`UpdateGeneration` 3575）
- `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\nav_node.cpp`（`TestForCrouchArea` 279、`IsClosedCell` 476）
- `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\terrornav.cpp`（`AddWalkableSeeds` 5662、`CFuncNavAttributeRegion::Spawn` 6066、`InputApplyNavAttributes` 6099）
- `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\nav.h`（`RoundToUnits` 385、`MASK` 396-401、`IsEntityWalkable` 403）
- `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\shared\terror\terrorshared.h`（27-28 `MASK_ZOMBIESOLID_BRUSHONLY`）

### 7.2 工程证据与产出
- `D:\L4D2_Work\_r669_work\logs\nav_reachability_r669.json`
- `D:\L4D2_Work\_r668_work\out_r668\highrise\highrise_c3.{vmf,nav,bsp}`
- `D:\L4D2_Work\_r667_work\out_r667\city\city_c3.{vmf,nav,bsp}`
- `D:\L4D2_Work\_r671_study\analyze_spawn_room.py` / `highrise_c3_spawn_room.json` / `city_c3_spawn_room.json`
- `D:\L4D2_Work\_r671_study\scan_spawn_floor_surfaces.py`
- `D:\L4D2_Work\_r671_study\dump_bsp_seed_entities.py`
- `D:\L4D2_Work\_r671_study\sim_nav_sample.py`
- `D:\L4D2_Work\_r671_study\check_city_c3_spawn_nav.py` / `nav_spawn_check_r671.json`
- `D:\L4D2_Work\repo\tool\nav_parser.py`、`r494_nav_conn_audit.py`、`r435_nav_lint.py`、`r462_nav_gate.py`、`r511_make_navharness.ps1`、`r512_nav_patch_bspsize.mjs`、`r195_bot_fullroute.ps1`、`r253_bot_test.py`、`r603_navharness_inject.py`、`capture-game.ps1`

### 7.3 外部来源（访问日期 2026-12-29）
- Valve Developer Community — `func_detail`：https://developer.valvesoftware.com/wiki/Func_detail
- Valve Developer Community — `NAV (file format)`：https://developer.valvesoftware.com/wiki/NAV_(file_format)
- Valve Developer Community — `Nav Mesh`（L4D2 subversion 14）：https://developer.valvesoftware.com/wiki/Nav_Mesh
- Valve Developer Community — `Navigation Mesh Editing`：https://developer.valvesoftware.com/wiki/Nav_Mesh_Editing
- Valve Developer Community — `Console commands`（nav_generate / nav_mark_walkable 等）：https://developer.valvesoftware.com/wiki/Nav_generate_fixup_jump_areas
- Valve Developer Community — `L4D Level Design/Nav Meshes`：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes