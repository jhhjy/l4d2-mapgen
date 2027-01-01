# R729 学习笔记：L4D2 nav 网格覆盖审计 —— 为 metro / city 生成器设计「可站立面 vs nav 可达」自动审计方案

> **轮次性质**：只读学习线。本轮**没有**启动游戏、**没有**编译、**没有**改动 `D:\L4D2_Work\repo` 与 autopilot 任何文件；全部探针脚本写在 `D:\L4D2_Work\_r729_study\probe\`，证据 JSON 写在 `D:\L4D2_Work\_r729_study\evidence\`。
> **证据等级**（全文标注格式为 `[Lv4]` 等）：
> - **5** = 本机实测可复现（脚本 + 落盘 JSON）
> - **4** = 引擎源码原文（本机源码快照 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\`，行号可复核）
> - **3** = 本仓库既有代码 / 文档（可读可查，本轮未逐条复跑）
> - **2** = 公开文档 / 社区资料（本轮或前序轮抓取，未经本机复核）
> - **1** = 推断 / 经验 / 传闻（如实标注，未验证）
>
> **配套文件**：`sources.json`（每条来源含 id / path / line / claim / quote / level）。文中引用的 `SRC-*` 即其 id。

---

## 0. 一页结论（TL;DR）

1. **「bug 点」在代码上是可判定的**：`CBaseCombatCharacter::UpdateLastKnownArea` 只用
   `GetNearestNavArea(this, GETNAVAREA_CHECK_GROUND | GETNAVAREA_CHECK_LOS, 50.0f)` 找脚下 nav，**找不到就直接 `return`**（保留上一次的旧区域）`[Lv4 SRC-MESH-06]`。
   因此「站在哪儿都找不到 nav」= 引擎内的**失联点**，与 R728 视频里"站上去小僵尸/特感丢目标、Tank 气死"的现象同源（现象→机制的因果属推断 `[Lv1]`）。
2. 由源码可把失联点定义成三层：`GetNavArea` 精确命中（2D 矩形内含 + `z∈[pos.z-120, pos.z+5]`）→ 否则 `GetNearestNavArea` 3D 距离 ≤ 50u 兜底 → 都失败 = **lost**
   `[Lv4 SRC-MESH-02/03/04/06]`。本轮原型即按此复刻（**未**复刻 ground/LOS 迹线，属乐观下界）。
3. **本机只读链路已跑通**：`py -3` + `srctools.bsp.BSP` 读 BSP 几何、`tool\nav_parser.py` 读 `.nav`（r721 六份全部解析成功且末位对齐）`[Lv5 SRC-OWN-02]`。
4. **实测（r721 打包 staging，非游戏内验证）**：
   - `metro_c1`：可站立面 524,269 个 5u 采样（8,455.93 m²）；**失联点 19,809（3.78%）**，其中落在「可走通走廊」里的只有 **589 点 = 9.50 m²（占可站立面 0.11%）**、9 个簇，最大簇 2.82 m² `[Lv5 SRC-OWN-03]`。
   - `city_c1`：可站立面 5,306,122 采样（85,582.44 m²）；失联点 1,020,678（19.24%），其中**走廊内 72,580 点 = 1,170.64 m²（1.37%）**、**175 个簇**，最大簇 **272.58 m²**（650u×650u 整块方板，位于 (-1200,1200)，z=2332 与 z=2044 两层同形）`[Lv5 SRC-OWN-04]`。
   → **城市图存在「整层楼板有几何、没人 nav」的成规模失联区**，metro 只有"擦 50u 兜底半径外缘"的小簇。
5. **建议的审计口径**：两层判定（L1 贴合 `tight` 只做质量参考；L2 引擎 `exact/near/lost` 做门禁）+ 走廊归属（几何走通分量 / 与主 nav 连通块交叉）+ 连通块审计（沿用 r494 口径）。门禁指标建议用 **`corridor_lost_ratio ≤ 0.25%` 且 `最大走廊失联簇 ≤ 4 m²`**（metro_c1 过、city_c1 不过），`tight_hole_ratio` 只记录不设门禁（metro 21.33% / city 30.43%，背景层噪声太大）。
6. **挂载点**：`gate.ps1` 的 nav 段（L255-281，`-Nav` 与 `-Bsp` 两个参数都已在，`-Bsp` 现被 luma 判据用着 `[Lv3 SRC-REPO-05/08]`）→ `nav_generate_map.ps1` 收尾（L1010-1045 / L1232）→ `build_type_campaign.ps1` NavGenerate 段（L1422-1475）→ `pack_campaign_vpk.ps1` 头部校验处（L111-126）。详见 §4。
7. **最大的验证缺口**：本机**没有官方地图的 bsp/nav**（游戏目录 `left4dead2\maps` 只有 `*_exclude.lst` 与测试 BSP；各 `pak01_dir.vpk` 里也没有 c2m1 的 bsp/nav）`[Lv5 见 §2.3 说明]`，所以「官方 No Mercy 屋顶也有洞」这类基线**不能实测**，只能引用仓库旧文档数字（`[Lv3]`，未复核）。

---

## 1. 问题定义：R728「八个点」在代码里对应什么

### 1.1 引擎由「站位」求「nav 区域」的完整链路（源码级）

| 步 | 位置 | 行为 | 等级 |
|---|---|---|---|
| ① | `basecombatcharacter.cpp:3412-3415` | 更新 `m_lastNavArea`：`CNavArea *area = TheNavMesh->GetNearestNavArea(this, GETNAVAREA_CHECK_GROUND \| GETNAVAREA_CHECK_LOS, 50.0f); if (!area) return;` —— **找不到就不更新**（旧值被保留） | 4 |
| ② | `nav_mesh.cpp:994-1008` | 实体重载：转调 `GetNearestNavArea(pEntity->GetAbsOrigin(), false, maxDist, bCheckLOS, bCheckGround)` | 4 |
| ③ | `nav_mesh.cpp:818-836` | 形参 `(pos, anyZ, maxDist, checkLOS, checkGround, allowBlocked)`；`closeDistSq = maxDist*maxDist`；只有 `!checkLOS && !checkGround` 才走 `GetNavArea(pos)` 快速路径（UpdateLastKnownArea 带了两个检查，**不走**快速路径） | 4 |
| ④ | `nav_mesh.cpp:616-661` | `GetNavArea(pos, beneathLimit=120)`：`testPos = pos + (0,0,5)`；`area->IsOverlapping(testPos)` 纯 2D 矩形；`z = area->GetZ(testPos)`；`if (z > testPos.z) continue;`、`if (z < pos.z - beneathLimit) continue;`；**取 z 最高者** | 4 |
| ⑤ | `nav_area.cpp:1925-1932` | `IsOverlapping(pos, tolerance=0)`：`pos.x + tol >= nw.x && pos.x - tol <= se.x && …`，**默认零容差** | 4 |
| ⑥ | `nav_mesh.cpp:925-928` | 环形搜索里 `areaPos` 取自 `GetClosestPointOnArea`，`distSq = (areaPos - pos).LengthSqr()`（**3D 距离**），`distSq >= closeDistSq` 即剪枝 → 阈值 50u | 4 |
| ⑦ | `nav_area.cpp:2219-2233` | `GetClosestPointOnArea`：x/y 先夹到矩形，`z = GetZ(x,y)`（双线性） | 4 |
| ⑧ | `nav_generate.cpp:2786-2811` | `CNavArea::GetZ`：按 `nw→ne` 线性插值 northZ、`sw→se` 插值 southZ，再按 v 插值 | 4 |
| ⑨ | `nav_mesh.h:235` | `GetNavArea(pos, beneathLimit = 120.0f)` 默认值 | 4 |

**推论（分析，非直接引用）**：若某个可站立点 `p`，对所有 2D 覆盖它的 area 都有 `GetZ - p.z ∉ [-120, +5]`，且 3D 最近距离 > 50u，则 `UpdateLastKnownArea` 这一帧**保持旧值**；若玩家此前不在任何 area（或旧值已被清），`m_lastNavArea == NULL` —— 之后一切依赖 `GetLastKnownArea()` 的 AI 判断（找目标、寻路、冲锋）都没有落脚点。R728 的"站上去小僵尸/特感丢目标、Tank 气死"与此吻合，但**具体行为分支本轮未逐行追**（标记 `[Lv1]` 推断）。

另外两条 R728 结论本轮**没找到代码级证据**，只能标 `[Lv1]`：
- "nav 空洞里的特感能看见同样在空洞的玩家" → 推测特感的视线/攻击判定走射线（`CheckVisibility`/LOS trace）而不是走 `GetLastKnownArea`，故空洞对"能看见"无效；**未验证**。
- "bug 点不防 Smoker" → 推测 Smoker 舌头靠 trace 命中而不要求 nav；**未验证**。
- "修 nav 后怪量上升" → 推测刷怪扫描依赖 nav 区域（`SPAWN_NO_MOBS`/`SPAWN_CHECKPOINT` 等属性，见 §2.2）；**未验证**。

### 1.2 所以审计要回答的两个问题

| 问 | 名称 | 判定依据 |
|---|---|---|
| Q1 | **可站立表面上有没有「引擎找不到 nav」的点？** | 复刻 ①②③④ → `lost`（§3.5） |
| Q2 | **nav 区域自身有没有「存在但从主连通块走不到」的孤岛？** | 无向连通块 + 出生点可达（§3.6） |

R728 的 bug 点属于 Q1；r494 闸门管的是 Q2。**两者互不覆盖**：r494 只读 `.nav`（不管几何，所以"有 nav 但 nav 没盖住地面"它看不见 `[Lv3 SRC-REPO-03/04]`）；本轮补的是 Q1。

---

## 2. L4D2 `.nav` 文件结构与本机只读工具

### 2.1 文件布局（源码 + 解析器 + VDC 三方对照）

`.nav` 是**小端二进制**，读序（`tool\nav_parser.py:165-211`，并声明"末尾必须刚好读到文件末"作自检）`[Lv3 SRC-REPO-01]`：

| # | 字段 | 类型 | 说明 / 来源 |
|---|---|---|---|
| 1 | `magic` | u32 | 必须 `0xFEEDFACE`（`nav.h:48` `[Lv4 SRC-NAV-05]`；写入点 `nav_file.cpp:1154`） |
| 2 | `version` | u32 | 必须 16（nav_parser 硬校验） |
| 3 | `sub_version` | u32 | L4D2 实测全为 **14**（r721 六图）`[Lv5 SRC-OWN-02]`；`subVersion>=8` 才有 L4D 专有段 |
| 4 | `bsp_size` | u32 | 生成时那张 BSP 的字节数；`pack_campaign_vpk.ps1:116-119` 用它与实际 BSP 长度比对，不等即 throw `[Lv3 SRC-REPO-09]` |
| 5 | `analyzed` | u8 | `nav_file.cpp:1190` `fileBuffer.PutUnsignedChar( m_isAnalyzed )`；六图实测均为 1 `[Lv5]` |
| 6 | `places` 目录 | u16 数量 ×（u16 长度 + 字节串） | `nav_parser.py:74-81` |
| 7 | `has_unnamed_places` | u8 | — |
| 8 | （sub≥12）`zombie_population` | cstring | 以 `\0` 结尾 |
| 9 | （sub≥8）`fog_places` 目录 | 同 6 | — |
| 10 | `area_count` + `area[]` | u32 + N 条记录 | 见 §2.1.1 |
| 11 | `ladder_count` + `ladder[]` | u32 + N 条 | r721 六图**全是 0**（没有梯子）`[Lv5]` |
| 12 | （sub≥7）`nav_max_view_distance` | f32 | 尾部 |

VDC 的 `NAV (file format)` 页给出同构的伪代码（magic/version/subVersion/saveBspSize/isAnalyzed/places/areaCount/ladders）`[Lv2 SRC-WEB-01]`（该页自注 "reverse engineered data"）。

#### 2.1.1 单条 area 记录（`nav_parser.py:84-149`）`[Lv3 SRC-REPO-02]`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | u32 | 区域 ID |
| `attr` | i32 | `NavAttributeType` 位（已按 `NAV_MESH_SAVED_ATTRIBUTES` 掩码） |
| `nw` / `se` | vec3 ×2 | 矩形两角（**矩形是轴对齐的**，`IsOverlapping` 只用 x/y `[Lv4 SRC-MESH-07]`） |
| `ne_z` / `sw_z` | f32 ×2 | 隐式两角高度（→ 双线性 `GetZ` `[Lv4 SRC-MESH-13]`） |
| `connect` | 4 组（north/east/south/west）各 `u32 n + n×u32 id` | **有向连接**（单向连接是合法状态） |
| `hiding` | 数量 + 每项 (u32 id, vec3, u8 flags) | 掩体点 |
| `encounter` | 数量 + 若干定长字段 | 遭遇路径（解析器读完即丢） |
| `place` | u16 | places 目录下标 |
| `ladder_conn` | **2 组**（UP/DOWN）各 `u32 n + n×u32` | 解析器特别注明"按 4 方向读会冲出文件末" |
| `earliest` / `light` | f32×2 / f32×4 | 最早占领时间 / 四角光照 |
| `spawn_attr` | u32 | `SpawnAttributeType` 位（`TerrorNavArea::Save`，`terrornavfile.cpp:146`） |
| `fog_place` | u16 | 雾天气 place |
| `visible` / `inherit_vis` | 数量+项 / u32 | 可见性集合 |

写入侧的锚点：`nav_file.cpp:224 void CNavArea::Save( CUtlBuffer &fileBuffer, unsigned int version ) const`；`terrornavfile.cpp:146 TerrorNavArea::Save(...)`（在 `CNavArea::Save` 之后追加 L4D 专有字段）。

### 2.2 属性位（flag 值）速查

**A. `NavAttributeType`（`nav.h:68-99`）`[Lv4 SRC-NAV-06]`**

| 位 | 值 | 备注（源码注释） |
|---|---|---|
| `NAV_MESH_CROUCH` | 0x00000001 | must crouch |
| `NAV_MESH_JUMP` | 0x00000002 | only used during generation |
| `NAV_MESH_PRECISE` | 0x00000004 | do not adjust for obstacles |
| `NAV_MESH_NO_JUMP` | 0x00000008 | — |
| `NAV_MESH_STOP` / `RUN` / `WALK` | 0x10 / 0x20 / 0x40 | — |
| `NAV_MESH_AVOID` / `TRANSIENT` | 0x80 / 0x100 | — |
| `NAV_MESH_DONT_HIDE` / `STAND` / `NO_HOSTAGES` | 0x200 / 0x400 / 0x800 | — |
| `NAV_MESH_STAIRS` | 0x00001000 | 楼梯（不能跳/爬，直接走） |
| `NAV_MESH_NO_MERGE` | 0x00002000 | 不与相邻合并 |
| `NAV_MESH_OBSTACLE_TOP` | 0x00004000 | 障碍物顶爬点 |
| `NAV_MESH_CLIFF` | 0x00008000 | 邻接 ≥ CliffHeight(300) 落差 |
| `NAV_MESH_FIRST_CUSTOM` / `LAST_CUSTOM` | 0x00010000 / 0x04000000 | 供 app 自定义（L4D 用它） |
| `NAV_MESH_FLOW_BLOCKED` | 0x08000000 | 不落盘（被掩码排除） |
| `NAV_MESH_OUTSIDE_WORLD` | 0x10000000 | 不落盘 |
| `NAV_MESH_MOSTLY_FLAT` | 0x20000000 | 大部分是平地 |
| `NAV_MESH_HAS_ELEVATOR` | 0x40000000 | 在电梯路径里 |
| `NAV_MESH_NAV_BLOCKER` | 0x80000000 | 不落盘 |
| `NAV_MESH_SAVED_ATTRIBUTES` | `~(FLOW_BLOCKED \| NAV_BLOCKER \| OUTSIDE_WORLD)` | **落盘时掩掉三位** |

**B. `TerrorNavAttributeType`（`terrornav.h:107-113`）`[Lv4 SRC-NAV-07]`**
`NAV_TANK_ONLY 0x00010000`、`NAV_MOB_ONLY 0x00020000`、`NAV_PLAYERCLIP 0x00040000`、`NAV_BREAKABLEWALL 0x00080000`。
VDC 的 L4D 属性页给的位号一致（`TANK_ONLY 1<<16`、`MOB_ONLY 1<<17`、`PLAYERCLIP 1<<18`、`BREAKABLEWALL 1<<19`、`FLOW_BLOCKED 1<<27`、`OUTSIDE_WORLD 1<<28`、`MOSTLY_FLAT 1<<29`、`HAS_ELEVATOR 1<<30`）`[Lv2 SRC-WEB-02]`。

**C. `SpawnAttributeType`（`terrornav.h:116-156`）`[Lv4 SRC-NAV-08]`** —— 注意 **这是 `spawn_attr` 字段**，不要与 `attr` 混淆：

| 名 | 值 | 备注 |
|---|---|---|
| `SPAWN_EMPTY` | 0x00000002 | never spawn wandering enemies |
| `SPAWN_STOP_SCAN` | 0x00000004 | — |
| `SPAWN_GENERATOR` / `SPAWN_TRIGGER` | 0x08 / 0x10 | OBSOLETE |
| `SPAWN_BATTLESTATION` | 0x00000020 | — |
| **`SPAWN_FINALE`** | **0x00000040** | finale 用 |
| **`SPAWN_PLAYER_START`** | **0x00000080** | 玩家出生区 |
| `SPAWN_BATTLEFIELD` | 0x00000100 | — |
| `SPAWN_IGNORE_VISIBILITY` | 0x00000200 | — |
| `SPAWN_NOT_CLEARABLE` | 0x00000400 | — |
| **`SPAWN_CHECKPOINT`** | **0x00000800** | 检查点（僵尸在幸存者到之前进不去） |
| `SPAWN_OBSCURED` | 0x00001000 | — |
| `SPAWN_NO_MOBS` | 0x00002000 | 不刷小僵尸 |
| `SPAWN_THREAT` | 0x00004000 | — |
| `SPAWN_RESCUE_VEHICLE` / `RESCUE_CLOSET` | 0x8000 / 0x10000 | — |
| `SPAWN_ESCAPE_ROUTE` / `SPAWN_DOOR` | 0x20000 / 0x40000 | 生成、不落盘（仅可视化） |
| `SPAWN_NOTHREAT` | 0x00080000 | — |
| `SPAWN_LYINGDOWN` | 0x00100000 | — |
| `SPAWN_DIRECTION_INFO` | 0x07000000 | 方向 0–7 |
| `SPAWN_DEBUG` | 0x80000000 | — |

**r721 实测直方图（抽样，`[Lv5 SRC-OWN-02]`）**
- `metro_c1` `attr`：`0x0`×952、`0x20000000`(MOSTLY_FLAT)×374、`0x20006000`(MOSTLY_FLAT|NO_MERGE|OBSTACLE_TOP)×197、`0x2000`(NO_MERGE)×61、`0x6000`×26、`0x1000`(STAIRS)×19、`0x20000001`(MOSTLY_FLAT|CROUCH)×4、`0x1`×2。
- `metro_c1` `spawn_attr`：`0x0`×1606、`0x2800`(NO_MOBS|CHECKPOINT)×15、`0x2880`(=上面+PLAYER_START)×14 → 出生区 14 个区域；`metro_c3` 另有 `0x40`(FINALE)×156、`0x8040`×15；`city_c3` 有 `0x40`×234。**生成器直出图属性可为 0（r494 文档说法 `[Lv3]`）**，所以连通块主块识别不能只靠 spawn 属性，要回退"最大块"（`nav_prune_orphans.py` 同口径）。

### 2.3 本机可用只读工具 / 库（本轮实测）

| 能力 | 位置 | 本轮实测 |
|---|---|---|
| BSP 读（faces / brushes / bmodels / ents） | `py -3` 的 `srctools 2.7.0`（`srctools.bsp.BSP`） | ✅ 读了 `metro_c1.bsp`、`city_c1.bsp` `[Lv5]` |
| `.nav` 解析（area/连接/梯子/头） | `D:\L4D2_Work\repo\tool\nav_parser.py`（`parse_nav`） | ✅ r721 六份全部解析，末位自检通过 `[Lv5]` |
| 无向连通块审计 | `repo\tool\r494_nav_conn_audit.py`（`components/audit_one`） | 未复跑，本轮直接用 `parse_nav` 另写 20 行同口径函数（结果与 nav_stats 一致 `[Lv5]`） |
| nav 闸门判定 | `repo\tool\r494_nav_gate.py`（`judge`：`main_share ≥ 0.95`、`components ≤ 8`） | 读代码 `[Lv3 SRC-REPO-04]` |
| 整合闸门（含 nav 段） | `repo\tool\gate.ps1`（`-Nav` L20、`-Bsp` L21、`nav_main_ratio` L38、nav 段 L255-281、luma 段 L294-354） | 读代码 `[Lv3 SRC-REPO-05..08]` |
| 孤岛剪枝 | `repo\tool\nav_prune_orphans.py`（按 spawn 属性洪泛找主块，退化为最大块） | 读头部 `[Lv3 SRC-REPO-13]` |
| 其他历史工具 | `repo\tool\r435_nav_lint.py`、`r517_measure.py`（16u 网格 walk_density 先例）、`_bsp_probe.py`、`tools\crabby\...\nav.rs`（Rust 解析） | 仅登记，未读 |

**实测踩到的 API 坑（写审计必须知道，`[Lv5]`）**
- `srctools.bsp.BSP.bmodels` 是 `WeakKeyDictionary`（key=Entity，value=BModel 有 `.faces`），**不能按索引取**；世界刷体要遍历找 `ent.get("classname") == "worldspawn"`。`bsp.ents` 是 VMF 对象，实体列表在 `.entities`。
- **`Face.edges` 的绕序叉积法线是 `face.plane.normal` 的反向**（实测 nav 地板面全部 `plane.normal.z > 0` 且 `same_dir_as_plane == False`，两者完全反相关）。判「朝上」必须用 `face.plane.normal.z`，不要信 `same_dir_as_plane` 的名字。
- **官方地图 BSP/NAV 本机不存在**：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps` 只有 `*_exclude.lst` 与测试用 `.bsp`；`left4dead2`、`left4dead2_dlc1..3`、`update` 的 `pak01_dir.vpk` 里都没有 `c2m1` 的 bsp/nav（前序 vpk 探针枚举结论）→ **官方基线不可实测**。

---

## 3. 可执行审计规格（v1 建议稿）

> 本节=规格；实测数字见 §5。参考实现：`probe\nav_coverage_audit_proto.py`（v3，CLI：`py -3 -B nav_coverage_audit_proto.py <bsp> <nav> <out.json> [--fine 5] [--ztol 8] [--max-clusters 25]`）`[Lv5 SRC-OWN-01]`。

### 3.1 输入与前置校验（不通过直接拒审，避免"拿旧 nav 审新 bsp"）

1. `BSP`：`srctools.bsp.BSP` 能打开，`worldspawn` 模型存在。
2. `NAV`：`parse_nav` 通过（magic `0xFEEDFACE`、version 16、读到文件末对齐）。
3. **`nav.header.bsp_size == os.path.getsize(bsp)`**（与 `pack_campaign_vpk.ps1:119` 同判据）`[Lv3 SRC-REPO-09]`；不等 → `verdict = "stale_nav"`，不产出指标。
4. `sub_version == 14`、`analyzed == 1` 建议只警告不拒（r721 全部满足）。

### 3.2 「可站立面」定义（纯几何、离线）

| 步 | 规则 | 依据 |
|---|---|---|
| A1 | 取 **worldspawn 模型的全部 face**（不取实体刷体面：`func_brush/func_door/func_door_rotating/trigger*/func_elevator/...`）；实体刷体面数量单独计数上报（metro_c1 169 面、city_c1 204 面 `[Lv5]`） | proto；风险见 §6-R6 |
| A2 | 丢弃 `tools/*` 里的非实体类材质：`toolsplayerclip / toolsnpcclip / toolsgrenadeclip / toolsclip / toolstrigger / toolsblockbullets / toolsblocklight / toolsblock_los / toolsareaportal / toolsoccluder / toolsskybox / toolsfog / toolsinvisible / toolsinvisibleladder / toolsorigin`。**`toolsnodraw` 不丢**（metro 壳底板就是 nodraw，丢了就看不出"壳底被 navgen 当可走面"这个已知病灶 `[Lv3 SRC-REPO-14]`） | proto |
| A3 | 面法线 `nz = face.plane.normal.z`；`abs(nz) < 1e-4` 的垂直面丢弃；其余按扇形三角化投影，平面方程 z = (d − nx·x − ny·y)/nz | 实测规避点（§2.3） |
| A4 | **可站立 = 朝上坡面 `nz ≥ 0.7`**（`nav_slope_limit`，`nav_generate.cpp:35` `[Lv4 SRC-MESH-09]`）**且净空**：同一 (x,y) 竖列里，区间 `(z+0.5, z+55)` 内没有任何面（净空高度取 `HumanCrouchHeight = 55`，与 `NavTraceMaxs.z` 一致 `[Lv4 SRC-NAV-04 / SRC-MESH-11]`） | proto |
| A5 | 同列允许多层可站立面（metro 实测层高 −200/−364/−384/−544/−564/−724/−768 等），逐层分别判定 | `[Lv5]` |
| A6 | **nav 区域 z 与几何面 z 有偏差**：实测 area `z=-363.96875` 对几何面 `z=-364.0`，差 `+0.03125` → z 容差至少 1u | `[Lv5]` |

> 未做（需在 v2 补）：displacement 地形（`face.disp_info` 存在时应标 `unsupported`，否则平面近似会把坡面算成平的）、实体刷体可站立面、`func_brush` 开关态。

### 3.3 采样：两套网格

| 网格 | 定义 | 用途 | 依据 |
|---|---|---|---|
| 5u 细网格 | 格心 `((ix+0.5)·5, (iy+0.5)·5)` | 面积/形状度量、聚类定位 | 引擎编辑器细网格档也是 5u（`nav_edit.cpp:114-128`：默认 25 / 档 2 为 5 / 档 3 为 1）`[Lv4 SRC-MESH-15]` |
| 25u 引擎晶格 | 坐标取 25 的整数倍 | 「引擎本应在此生成节点吗」 | `GenerationStepSize = 25`（`nav.h:21`）、`RoundToUnits`（`nav.h:385-389`）`[Lv4 SRC-NAV-01/09]` |

### 3.4 判定 A（L1 贴合口径，`tight`）—— 质量参考，不做门禁

对采样点 `p=(x,y,z)`，取所有 **2D 矩形覆盖 (x,y)** 的 area（`IsOverlapping` 零容差，`[Lv4 SRC-MESH-07]`），算 `az = area.GetZ(p)`（双线性，`[Lv4 SRC-MESH-13]`），

```
tight_covered(p) ⇔ ∃ area :  is_overlapping(area, p)  ∧  -ztol ≤ (az - z) ≤ +5
默认 ztol = 8u
```

- **z 容差取值依据**：`+5` 是 `GetNavArea` 的 `testPos = pos + (0,0,5)` `[Lv4 SRC-MESH-02]`；`-8` 是「几何与 nav 对齐偏差 0.03125 `[Lv5]` + 楼梯/斜坡双线性误差」的工程余量。
- 用途：**面积口径**的覆盖度量 + 回归对比；**不能**当"bug 点"判据（背景层、细缝都会算 hole：metro 21.33%、city 30.43%）。

### 3.5 判定 B（L2 引擎口径，`exact / near / lost`）—— 门禁判据

对每个可站立采样点 `p`：

```
exact(p) ⇔ ∃ area :  x∈[nw.x, se.x] ∧ y∈[nw.y, se.y]  ∧  -120 ≤ (area.GetZ(p) - z) ≤ +5
near(p)  ⇔ ¬exact ∧ min_over_area  |GetClosestPointOnArea(area, p) - p| ≤ 50      （3D 距离）
lost(p)  ⇔ ¬exact ∧ ¬near
```

| 参数 | 值 | 来源 |
|---|---|---|
| `beneathLimit` | 120 | `nav_mesh.h:235` `[Lv4 SRC-MESH-01]` |
| 上方偏置 | +5 | `nav_mesh.cpp:631` `[Lv4 SRC-MESH-02]` |
| `maxDist` | 50 | `basecombatcharacter.cpp:3413` `[Lv4 SRC-MESH-06]` |
| 距离量纲 | 3D `(areaPos - pos).LengthSqr()`，`areaPos = GetClosestPointOnArea` | `nav_mesh.cpp:925` `[Lv4 SRC-MESH-04]` + `nav_area.cpp:2219-2233` `[Lv4 SRC-MESH-08]` |
| 「取最高 area」等价性 | 引擎在 2D 覆盖者里取 z 最高且 `z ≤ testPos.z` 的 area；**若存在任一覆盖 area 使 dz∈[-120,+5]，则被选中的最高 area 必也在该区间**（因为比它高的候选要么 ≤ testPos.z 且更高 ⇒ 仍 ≥ pos.z−120，要么 > testPos.z 被 continue 且不参与比较，而我们的"存在"判定是 ∃，所以与引擎选中等价）——此等价是**分析推导**（`[Lv1]`），建议用 §7 的引擎对照实验复验 | 推导 |
| **未复刻** | `checkGround`（`GetGroundHeight` 重新落地）与 `checkLOS`（`MASK_ZOMBIESOLID_BRUSHONLY` 迹线） | proto 注释；后果见 §6-R4：原型 `lost` 是**乐观下界**，真引擎可能把一部分 `near` 也判失联 |

一句话：**`lost` = R728 视频里「站上去 AI 丢目标」的可计算代理量**。

### 3.6 判定 C（图级）：nav 连通与可达

1. **无向连通块**（与 r494 同口径）：4 方向连接 + `ladder_conn` 双向；产出 `nav.components`、`nav.main_share`（最大块面积占比）、`nav.outside_main`（= areas − 主块）。
2. **有向可达（v1 新增建议，本轮未实现）**：连接是有向的（`north` 邻接只允许从本区走向北侧区，单向连接合法）。建议做两次 BFS：
   - 种子集 = `spawn_attr & SPAWN_PLAYER_START(0x80)` 或 `& SPAWN_CHECKPOINT(0x800)` 的 area；为空（生成器直出图 `attr/spawn_attr` 可全 0）→ 退化为「最大无向连通块」`[Lv3 SRC-REPO-13]`；
   - `reachable_from_start` = 沿有向连接从种子可达；`can_reach_start` = 沿反向可达；
   - 输出：`unreachable_areas`（∉ reachable）、`dead_end_areas`（reachable 但反向不可达，可能单向陷阱）、`unreachable_area_bbox` 与最近主块距离；
   - 「A* 不可达」在 nav 里的等价物就是「沿有向连接 BFS 不可达」——**不要**直接用无向连通当可达（会漏掉单向陷阱）。

### 3.7 聚类、走廊归属与指标

| 概念 | 定义 | 备注 |
|---|---|---|
| 几何走通图 | 5u 采样格 4 邻接，`|Δz| ≤ step_dz`（proto 取 **24** = `StepHeight`（`#ifdef INFESTED_DLL` 的 L4D2 值 24，`nav.h:27-28` `[Lv4 SRC-NAV-02]`））→ 并查集 | 校准风险见 §6-R9：24u/5u 允许 ~78° 陡坡，是**宽口径** |
| `in_corridor` | 「被覆盖采样数最多」的走通分量（proto 口径） | 推荐 v1 改成：**种子 = `exact` 命中且其 area ∈ 主 nav 连通块的采样**，沿走通图洪泛可达的采样才算 corridor（本轮未改，按 proto 口径出数） |
| 失联簇 | `lost` 采样 8 邻接且 `|Δz| ≤ 48` 的连通块；字段：`samples / area_m2 / centroid / bbox / z_span / dist_to_nav_min / in_corridor / in_corridor_frac / samples_xyz` | 8 邻接+48u 可把楼梯上下两段合成一簇 |
| 面积换算 | `1 个 5u 采样 = 25 in² = 0.016129 m²`（1 in = 0.0254 m） | — |

**指标公式**

```
standable_area_m2          = N5 × 0.016129
tight_hole_ratio           = (N5 − tight) / N5
engine_lost_ratio          = lost / N5
corridor_lost_ratio        = lost∩corridor / N5          ← 主门禁
corridor_lost_area_m2      = lost∩corridor × 0.016129
max_corridor_lost_cluster  = max(area_m2 | 簇∈corridor)
lattice_lost_ratio         = lattice_lost / lattice_total
nav.main_share / outside_main / components               ← r494 口径
```

### 3.8 阈值建议（用 §5 实测校准）

| 判据 | 建议 | 理由（metro_c1 / city_c1 实测 `[Lv5]`） |
|---|---|---|
| `corridor_lost_ratio` | **PASS ≤ 0.25%**；WARN ≤ 0.5%；> 0.5% FAIL | metro_c1 0.112%（过）；city_c1 1.368%（不过，差 5 倍） |
| 最大走廊失联簇 | **PASS ≤ 4 m²**；> 4 m² FAIL | metro_c1 最大 2.82 m²；city_c1 最大 272.58 m² |
| 走廊失联簇数 | 记录，> 20 时 WARN | metro 9；city 175 |
| `lattice_lost_ratio` | 记录，> 5% WARN | metro 3.53%；city 19.59% |
| `tight_hole_ratio` | **不设门禁**，仅入报告 | 21.33% / 30.43%，背景层噪声占绝大多数 |
| `nav.main_share` | 沿用 gate `≥ 0.95`（既有） | metro 0.9865-0.9904；city 0.9674-0.9774（六图全过）`[Lv5 SRC-OWN-02]` |
| `nav.components` | 沿用 r494 严口径 `≤ 8`（未进门禁） | metro 8-13；city 76-85 —— **city 都远超**，若启用会全红，建议只在报告里单列 |

> 阈值是**初始值**，只有 metro_c1 / city_c1 两张图实测；标定需要 metro/city 六图全跑（§7-6）。

### 3.9 输出 JSON 字段规范（单图一文件）

```jsonc
{
  "schema": "nav_coverage_audit/1",
  "file": {"bsp": "...", "nav": "...", "bsp_bytes": 0, "nav_bytes": 0},
  "inputs": {"magic": "0xFEEDFACE", "version": 16, "sub_version": 14, "analyzed": 1,
             "nav_bsp_size": 0, "bsp_size_match": true},          // false ⇒ verdict=stale_nav
  "params": {"fine": 5.0, "ztol": 8.0, "clear_h": 55.0, "slope_min": 0.7,
             "step_dz": 24.0, "gen_step": 25.0, "beneath": 120.0, "near_max": 50.0},
  "geom": {"tris": 0, "floor_tris": 0, "entity_brush_faces_skipped": 0, "tools_mat_top": []},
  "nav": {"areas": 0, "ladders": 0, "components": 0, "main_area_count": 0,
          "main_area_share": 0.0, "outside_main": 0,
          "unreachable_areas": null, "dead_end_areas": null,       // 3.6.2 有向可达（v1 建议新增）
          "spawn_seed_areas": 0},
  "fine_grid": {"standable_samples": 0, "standable_area_m2": 0.0,
                "tight_covered": 0, "tight_hole_samples": 0, "tight_hole_area_m2": 0.0,
                "tight_hole_ratio_pct": 0.0,
                "engine_exact": 0, "engine_near": 0, "engine_lost_samples": 0,
                "engine_lost_area_m2": 0.0, "engine_lost_ratio_pct": 0.0,
                "engine_lost_in_corridor_samples": 0, "engine_lost_in_corridor_area_m2": 0.0,
                "corridor_lost_ratio_pct": 0.0,                      // 新增：走廊失联点 / 全部可站立采样
                "walk_components": 0, "lost_clusters": 0, "lost_clusters_in_corridor": 0,
                "top_lost_clusters": [], "top_lost_clusters_in_corridor": []},
  "engine_lattice": {"standable_lattice_pts": 0, "tight_covered": 0, "engine_exact": 0,
                     "engine_near": 0, "engine_lost": 0, "engine_lost_in_corridor": 0,
                     "lost_ratio_pct": 0.0, "lost_in_corridor_sample": []},
  "verdict": {"pass": false,
              "criteria": [{"id": "corridor_lost_ratio", "op": "<=", "limit": 0.25, "value": 1.368, "ok": false},
                           {"id": "max_corridor_lost_cluster_m2", "op": "<=", "limit": 4.0, "value": 272.58, "ok": false},
                           {"id": "nav_main_share", "op": ">=", "limit": 0.95, "value": 0.9674, "ok": true}],
              "reasons": ["..."]},
  "timing_s": {"bsp": 0, "nav": 0, "raster": 0, "probe": 0, "walkgraph": 0, "clusters": 0, "lattice": 0}
}
```

字段类型：计数 `int`；面积 `float`（m²，2 位小数）；比率为 `float`（`*_pct` 0–100）；簇对象字段固定为
`samples:int, area_m2:float, centroid:[x,y,z], bbox:[x0,y0,x1,y1], z_span:[z0,z1], dist_to_nav_min:float(无则 1e9), in_corridor:bool, in_corridor_frac:float, samples_xyz:[[x,y,z]...]`（取样 ≤6 个供人工复核）。

**报告（给人看的 `.md` / 终端摘要）字段**：`文件、verdict、corridor_lost_ratio、最大走廊失联簇（含 centroid 与 z）、Top-10 走廊失联簇表、nav components/main_share、耗时、阈值表与每项 PASS/FAIL`。

---

## 4. 现有 metro / city 生成器与打包流程里该在哪里挂审计（只读建议，不改代码）

### 4.1 现状事实（读代码所得 `[Lv3]`）

- `gate.ps1`：参数已有 `-Nav`（L20）与 `-Bsp`（L21）；`-Bsp` 当前被 `light.brush_luma` 判据使用（L294-354）；`THRESH.nav_main_ratio = 0.95`（L38）；nav 段（L255-281）只调 `r494_nav_gate.py`，**只判 `nav.main_ratio`**。
- `nav_generate_map.ps1`：引擎侧 navgen 的封装（内存/单实例/console 闸门），收尾做 NAV 头校验（L1010-1045），失败 `exit 2`（L1232）。
- `build_type_campaign.ps1`：`-NavGenerate` 阶段（L1407-1475）逐关 `Start-Process` 调 `nav_generate_map.ps1`，成功判据只有 `Exit == 0 且 nav 字节 > 0`（L1461、L1473）；之后打包阶段把 `bsp` 复制进 `stageRoot\maps\`（L1583-1585）。
- `pack_campaign_vpk.ps1`：打包前核对 `nav` 存在（L114）与 `nav.BspSize == bsp 长度`（L119），再复制 `bsp/nav` 进 stage（L162-163）。
- `coord2map.mjs` 注释里已记录两处与 nav 覆盖直接相关的病灶：
  - L6019-6020：metro 外壳底板顶面（z≈−1054）是壳内唯一大平面，navgen 把它当可走地面，在壳内虚空里生成一整片独立分量（`metro_c1 131 area / z=-1054 单层，占非主分量约 20%`）`[Lv3 SRC-REPO-14]`；
  - L10155-10158：城市加密填充在 metro 会被整栋扎进地下隧道层"把走廊 nav 切碎（metro_c1 实测走廊 x475..675 被 blend_sidewalk_01/brick 的 378u 高墙横穿 → rank3/5/10 三段孤立）"，因此 metro 跳过该填充 `[Lv3 SRC-REPO-15]`。
  → 这两条说明**"几何有、nav 没有 / nav 有、几何不该有"的问题在生成器侧是真实存在的**，正是本审计的射程。

### 4.2 建议的 5 个挂点（按成本从低到高）

| # | 挂点 | 具体位置 | 建议做法 | 成本（r721 实测 `[Lv5]`） |
|---|---|---|---|---|
| **H1** | 打包前最后一道（**最强，建议首选**） | `pack_campaign_vpk.ps1` L119 之后、L162 复制之前 | 该处 `$bsp`/`$nav` 同目录同名齐备；跑 `nav_coverage_audit.py`，`verdict.pass == false` → `throw`（附 reasons） | city_c1 全量 5u 约 320 s（raster 121 + probe 167 + 其它 33）；metro_c1 约 37 s；**仅 25u 晶格**则 12 s / 1.5 s |
| **H2** | 整合闸门 | `gate.ps1` L255-281（nav 段内，`-Nav` 与 `-Bsp` 都给了才跑） | 新增 `Add-Result "nav.coverage_lost_in_corridor<=0.25%" ...`；**不需要新参数**（`-Bsp` 已在 L21） | 同上；建议 gate 默认只跑 **25u 晶格**（快），全量留给 `-Full` |
| **H3** | navgen 收尾（**最早发现**） | `nav_generate_map.ps1` L1045 之后（NAV 头校验通过之后） | 把 coverage 摘要写进该脚本的汇总 JSON（L1151 `nav_header_patched` 附近新增 `nav_coverage` 块）；不直接 exit 2，只落字段，由调用方决定 | 同上 |
| **H4** | 类型战役编排 | `build_type_campaign.ps1` L1459 附近（`$navResults += …`） | 把 `coverage=@{pass;corridor_lost_ratio;max_cluster}` 并入 `$navResults`；`nav_ok`（L1473）加一条 coverage | 同上；此脚本已按图串行，天然合适 |
| **H5** | 孤岛剪枝后复检 | `r627_nav_prune_run.ps1` + `nav_prune_orphans.py` | 剪枝会删区域 → **必须复跑审计**并断言 `corridor_lost` 不上升（剪掉的孤岛若正好盖着可走地面，剪枝本身会造新洞） | 同 H1 |

**不建议挂的**：
- `coord2map.mjs` 生成器直出 VMF 阶段做覆盖审计 —— 此时还没有 BSP 刷体切片、没有 nav，能做的只是"几何规则体检"（例如断言 metro 不生成地上城市楼、壳内不得留大平面）；真要预检，等编译后立刻跑审计（= H3/H1）更准。
- 把全量 5u 网格塞进 `gate.ps1` 默认路径 —— city 单图 5 分钟起，会拖慢每次闸门。

---

## 5. 实测结果（r721 staging：`metro_c1`、`city_c1`）

输入（`[Lv5]`，磁盘实测）：
`D:\L4D2_Work\_r721_work\vpk_stage_metro_r721\maps\metro_c1.bsp` 16,618,770 B / `.nav` 1,419,664 B；
`D:\L4D2_Work\_r721_work\vpk_stage_city_r721\maps\city_c1.bsp` 66,652,928 B / `.nav` 16,239,841 B。

### 5.1 六图 NAV 现状（`evidence\nav_stats_r721.json` `[Lv5]`）

| 图 | areas | components | main_share | outside_main | ladders | sub_ver | analyzed |
|---|---|---|---|---|---|---|---|
| metro_c1 | 1635 | 8 | 0.9865 | 22 | 0 | 14 | 1 |
| metro_c2 | 1576 | 10 | 0.9873 | 20 | 0 | 14 | 1 |
| metro_c3 | 1773 | 13 | 0.9904 | 17 | 0 | 14 | 1 |
| city_c1 | 6585 | 85 | 0.9674 | 215 | 0 | 14 | 1 |
| city_c2 | 8752 | 76 | 0.9774 | 198 | 0 | 14 | 1 |
| city_c3 | 6955 | 81 | 0.9728 | 189 | 0 | 14 | 1 |

（解析耗时 metro 0.27-0.33 s、city 3.25-6.61 s；无向连通块审计 0.28-7.22 s。）

### 5.2 metro_c1 覆盖审计（`evidence\cov3_metro_c1.json` `[Lv5]`）

| 指标 | 5u 细网格 | 25u 晶格 |
|---|---|---|
| 可站立采样 | 524,269（8,455.93 m²） | 20,595 |
| `tight_covered` | 412,434 | 19,588 |
| `tight_hole` | 111,835（1,803.79 m²，**21.33%**） | — |
| `engine_exact` | 413,798 | 19,592 |
| `engine_near` | 90,662 | 277 |
| `engine_lost` | 19,809（319.50 m²，**3.78%**） | 726（3.53%） |
| **`engine_lost ∧ in_corridor`** | **589（9.50 m²，0.112% of standable）** | **23（0.11%）** |
| 失联簇总数 / 走廊内 | 169 / **9** | — |
| 耗时 | bsp 0.2 / nav 0.1 / raster 26.3 / probe 8.4 / walkgraph 1.0 / clusters 0.0 / lattice 1.4 s | — |

走廊内失联簇（前 8，`centroid, area, dmin`）：
`(1692.5, 1412.5, -724) 2.82 m² d=52.5`；`(1687.7, 1425.0, -544) 2.48 m² d=50.6`；`(1682.9, 1462.8, -364) 1.85 m² d=50.6`；
`(526.2, 1504.9, -544) 0.63 m² d=51.7`；`(1201.2, 2004.9, -724) 0.63 m² d=51.7`；`(475.0, 2285.0, -364) 0.39 m²`；`(575.0, 2285.0, -364) 0.39 m²`；`(4840.5, 3333.5, -724) 0.24 m² d=50.6`。
→ **全部 dmin 落在 50.6–52.5**：刚刚超出 `GetNearestNavArea(50u)` 的兜底半径，是「nav 边界/楼梯口/电梯口旁 1–2 格（5–10u 宽）的窄条」，属于**擦线型**（真正的 bug 点尺寸得人工在图里确认）。同一 (x,y) 在 −724/−544/−364 三层都有簇，形态像竖向井道/楼梯间。

非走廊 Top：`(-2128, -2786.4, -568.5) 19.71 m² d=154.9`、`(1034.2, -176.6, -568.5) 18.65 m² d=53.2`、`(60, -2.5, 72) 14.68 m² d=∞`（1000 万=无近邻）、`(2774, 1869, -568.5) 14.55 m²`、`(-4630, -2905, 0) 10.65 m² d=677`。→ 属背景层/上层街面（metro 的 y≈−568 层等），**不是**玩法地面。

### 5.3 city_c1 覆盖审计（`evidence\cov3_city_c1.json` `[Lv5]`）

| 指标 | 5u 细网格 | 25u 晶格 |
|---|---|---|
| 可站立采样 | 5,306,122（85,582.44 m²） | 212,904 |
| `tight_covered` | 3,691,629 | 159,528 |
| `tight_hole` | 1,614,493（26,040.16 m²，**30.43%**） | — |
| `engine_exact` | 3,696,827 | 159,666 |
| `engine_near` | 588,617 | 11,538 |
| `engine_lost` | 1,020,678（16,462.52 m²，**19.24%**） | 41,700（19.59%） |
| **`engine_lost ∧ in_corridor`** | **72,580（1,170.64 m²，1.368% of standable）** | **4,036（1.90%）** |
| 失联簇总数 / 走廊内 | 636 / **175** | — |
| 耗时 | bsp 0.4 / nav 1.5 / raster 120.7 / probe 167.3 / walkgraph 13.2 / clusters 4.3 / lattice 11.7 s | — |

走廊内失联簇 Top（`centroid, area, z`）：

| # | centroid | z | area | dmin | 形态 |
|---|---|---|---|---|---|
| 1 | (-1200, 1200) | 2332 | **272.58 m²** | 52.5 | bbox 645×645 → 整块方楼板 |
| 2 | (-1200, 1200) | 2044 | **272.58 m²** | 52.5 | 同形，下一层 |
| 3 | (-1556.9, 726.6) | 2044 | 61.26 m² | 50.6 | 不规则 |
| 4 | (-3794.0, -3400.2) | 420 | 46.74 m² | 50.6 | — |
| 5 | (-1200, 1422.0) | 1468 | 41.10 m² | 52.5 | 同塔 |
| 6 | (-1200, 1422.0) | 1180 | 41.10 m² | 52.5 | 同塔 |
| 7 | (-1200, 991.1) | 748 | 36.90 m² | 52.5 | 同塔 |
| 8 | (3225.7, -469.2) | 440.2 | 33.81 m² | 50.1 | — |

非走廊 Top：`(-2862.5, 3857.5, 476) 528.4 m² d=56.5`、`(1600, 1600, 1052) 332.84 m² d=586`、`(-3400, 1400, 1068) 306.13 m² d=602` …（天台/屋顶层，dmin 远大于 50）。

### 5.4 解读

1. **metro_c1**：走廊失联 9.50 m² / 9 簇，全部 dmin 50.6–52.5（擦线），集中在 (1690,1420)（三层）与 (475–575, 2285) 等处 —— 量级小、可人工核对，**归为"边缘窄条"类**。
2. **city_c1**：走廊失联 1,170.64 m² / 175 簇；最大 272.58 m² 是 **650u×650u 整块方板**、且在 (-1200,1200) 这一列出现 z=2332/2044 两层整板，加上 (-1200,1422) 的 1468/1180 与 (-1200,991) 的 748 —— **同一栋塔楼多层楼板、整块没有 nav**，且 dmin=52.5（只比 50u 兜底半径多 2.5u → 恰好够不着）。同时该图 nav 连通块 85 个、main 0.9674 `[Lv5]`。
3. **为什么"在走廊里"**：走廊归属来自几何走通图（5u 格、|Δz|≤24u），也就是说这些楼板在几何上与主可走面连成一体（楼梯/斜坡 ≤24u/5u），玩家**物理上能走上去**，nav 却没盖 → 这才是 R728「八个点」那一类。**但本轮未在游戏里验证**（只读约束），语义上标 `[Lv5 数值 / Lv1 玩法结论]`。
4. **背景噪声必须过滤**：不筛走廊时 metro 21.33% / city 30.43% 的 `tight_hole` 与 city 19.24% 的 `engine_lost` 主要来自楼顶/天台/外壳层，**直接当门禁会全红**；`in_corridor`（或 v1 的种子洪泛）是必需的闸门。

---

## 6. 风险与误报来源清单

| # | 风险 | 方向 | 证据/量化 | 缓解 |
|---|---|---|---|---|
| R1 | **背景/装饰面**（楼顶、雨棚、天台、外壳层）本来就无 nav、也不该有 | 假阳性（大） | city 非走廊失联 Top 为 528 / 332 / 306 m² 的天台层，dmin 56–602 `[Lv5]` | 只看 `in_corridor`；报告里两类分开列 |
| R2 | **细缝/边界**：2D 边界 1–3u 的细缝 | 假阳性（小） | metro 走廊簇 dmin 50.6–52.5（刚好在 50u 外）`[Lv5]`；探针 `p7_query.py` 看到 2.5–3u 距离的点（未落盘） | 引擎 50u 兜底已过滤掉 <50u 的细缝；剩余的"擦线簇"人工看图确认 |
| R3 | **楼梯/斜坡**：`GetZ` 双线性对折角楼梯有偏差 | 只污染 `tight`（L1） | — | L1 只做参考不做门禁；楼梯格属 `NAV_MESH_STAIRS(0x1000)` 可单独统计（metro_c1 19 个 `[Lv5]`） |
| R4 | **未复刻 `checkGround` / `checkLOS`** | 假阴性（原型 lost 偏少） | `nav_mesh.cpp:994-1008` 的 `bCheckGround/bCheckLOS` `[Lv4]` | v2 用 BSP brush 做 `MASK_ZOMBIESOLID_BRUSHONLY` 迹线；当前结论表述为「乐观下界」 |
| R5 | **一列多层时 `GetNavArea` 取"最高的 in-range area"** | 理论偏差 | §3.5 已证"存在 ⇔ 被选中"（Lv1 推导） | §7-5 用引擎 `nav_debug`/对照实验复验 |
| R6 | **实体刷体面被跳过**（func_brush / func_door / func_elevator / trigger）→ 电梯轿厢、可动平台这类可站立面不计入 | 假阴性 | metro_c1 169 面、city_c1 204 面 `[Lv5 geom.entity_brush_faces_skipped]` | 报告中列该计数；若 > 0 且涉及可动平台，需人工确认 |
| R7 | **displacement 地形**（srctools face 顶点=平面边界，坡面会失真） | 假阳性/假阴性 | metro/city 未用位移；island 等用 | 检测 `face.disp_info` 存在即标 `unsupported` 并跳过 |
| R8 | **`toolsnodraw` 壳底板**被当可站立面（metro 壳底 z≈−1054 就有 131 area 的 nav 孤岛 `[Lv3 SRC-REPO-14]`） | 假阳性（背景） | coord2map 注释 | 归入非走廊；报告里单独列 `shell` 类（|z−壳底|<40） |
| R9 | **走通图 `step_dz=24`（每 5u 格）过宽**：允许 ~78° 陡坡，把实际走不动的坡连进"走廊" | 假阳性（保守估计偏移） | 探针校准：`step_dz=6` 时主分量只剩覆盖采样的 13%，`step_dz=24` 时 95%（前序实测，未落盘） | v1 改为「种子 = exact 且 area∈主 nav 块」+ 分别报 `strict(6u)` / `loose(24u)` 两档 |
| R10 | **无官方基线** | 无法标定绝对阈值 | 本机无 c2m1 bsp/nav `[Lv5]` | 阈值用 metro/city 六图自身分布标定（§7-6）；官方数字只引旧 docstring `[Lv3]` |
| R11 | **采样分辨率**：5u 漏掉 <5u 死角；25u 晶格漏掉 1–2 格宽的窄走廊 | 假阴性 | — | 两套都报；25u 只作趋势 |
| R12 | **性能**：city_c1 全量 5u 约 320 s（raster 121 s + probe 167 s） | 门禁变慢 | `timing_s` `[Lv5]` | gate 默认 25u（12 s）；全量留给打包前/离线；可 numpy 向量化 |
| R13 | **`nav.header.bsp_size` 与 BSP 不一致**（nav 过期） | 全盘失真 | `pack_campaign_vpk.ps1:119` 已有拦截 | §3.1 前置硬校验 |
| R14 | **单图样本**：覆盖审计只跑了 metro_c1 / city_c1 两张 | 阈值不确定 | — | §7-6 补跑其余四张 |

---

## 7. 验证清单（按顺序执行，每步都有通过判据）

| # | 项 | 方法 | 通过判据 |
|---|---|---|---|
| V1 | 解析器健康 | `nav_parser.parse_nav` 跑 r721 六份 | 六份都通过（末位对齐）；已做 `[Lv5]` |
| V2 | 确定性 | 同一 BSP+NAV 跑两遍 proto | JSON 数值一致 |
| V3 | **正样本（真 bug 点）** | 取 metro_c1 的 (1692,1412,−724) 与 city_c1 的 (−1200,1200,2332)/(−1200,1200,2044)：进图（仅测试用，非本轮）走到该点，`nav_show_areas 1` 或看 `UpdateLastKnownArea` 是否为空 | 引擎确实"无 nav area" |
| V4 | 引擎对照 | 游戏内 `nav_trouble_report`（`terrornavchecker.cpp:1231` `[Lv4 SRC-REPO-16]`）逐项：Floating/interpenetrating world、Tiny nav area、Overlap、Non-walkable connections、Long vertical connection… | 与我们的字段无系统性冲突；**注意引擎 checker 里没有"可站立面 vs nav 覆盖"这一项** —— 正是本审计补的空白 |
| V5 | 语义复验（§3.5 等价性） | 选一列有 ≥2 层 area 的点，比 `GetNavArea` 手算与引擎 `nav_debug` 输出 | "存在⇔被选中"成立 |
| V6 | 阈值标定 | metro_c1..c3、city_c1..c3 六张全跑 5u+25u | 得到六图分布后回填 §3.8 |
| V7 | 回归 | 每次改生成器/navgen 后对同图跑审计，diff JSON | `corridor_lost_*` 单调不升，或上升处有解释 |
| V8 | 剪枝回归 | 跑 `r627_nav_prune_run.ps1` 前后各一次审计 | 剪枝后 `corridor_lost` 不上升 |
| V9 | 假阴性抽查 | 对 `tight_hole` 里随机 20 个点核对是否背景 | 抽查无"按理该有 nav"的洞 |

---

## 8. 本轮产出、复现与局限

**产出文件（全部在 `D:\L4D2_Work\_r729_study\`）**

| 文件 | 内容 |
|---|---|
| `study.md` | 本文 |
| `sources.json` | 来源清单（id / path / line / claim / quote / level，含 URL 条目） |
| `probe\nav_coverage_audit_proto.py` | v3 原型（只读 BSP+NAV → JSON） |
| `probe\p3_nav_stats.py`、`p0…p7_*.py`、`s1…s3_*.py` | 内省 / 统计 / 调试 / 汇总脚本 |
| `evidence\nav_stats_r721.json` | 六图 NAV 统计 |
| `evidence\cov3_metro_c1.json`、`evidence\cov3_city_c1.json` | 两张图的覆盖审计结果 |
| `evidence\cov_metro_c1.json`、`cov2_metro_c1.json` | v1/v2 旧版结果（已被 v3 取代，仅留档） |

**复现命令**

```powershell
# 环境：本机 Windows，py -3 = Python 3.12（含 srctools 2.7.0）
py -3 -B D:\L4D2_Work\_r729_study\probe\nav_coverage_audit_proto.py `
  D:\L4D2_Work\_r721_work\vpk_stage_metro_r721\maps\metro_c1.bsp `
  D:\L4D2_Work\_r721_work\vpk_stage_metro_r721\maps\metro_c1.nav `
  D:\L4D2_Work\_r729_study\evidence\cov3_metro_c1.json --fine 5 --ztol 8
# city_c1 同法（约 320 s）；六图 NAV 统计：py -3 -B probe\p3_nav_stats.py
```

**局限（必须随结论一起引用）**
- 只跑了 metro_c1 / city_c1 两张图；阈值未在六图上标定。
- 未复刻 LOS/ground；`lost` 是乐观下界。
- 未做有向可达（§3.6.2）与种子洪泛走廊（§3.7 推荐口径）—— 都是 v1 建议新增，原型仍按"最大走通分量"口径。
- 走廊归属来自几何走通图（宽口径），**不是**游戏内验证；"这就是 bug 点"属推断。
- 官方地图无 BSP/NAV，所有官方基线数字只来自旧文档 `[Lv3]`，未复核。

---

## 附录 A：来源索引（详见 `sources.json`）

| id | 位置 | 一句话 |
|---|---|---|
| SRC-NAV-01 | nav.h:21 | GenerationStepSize = 25 |
| SRC-NAV-02 | nav.h:22,27-28 | StepHeight 18 / L4D2(INFESTED_DLL) 24 |
| SRC-NAV-03 | nav.h:35-37 | DeathDrop 400 / ClimbUpHeight 200 / CliffHeight 300 |
| SRC-NAV-04 | nav.h:40-44 | HalfHumanWidth 16 / HalfHumanHeight 35.5 / HumanHeight 71 / HumanCrouchHeight 55 |
| SRC-NAV-05 | nav.h:48 | NAV_MAGIC_NUMBER 0xFEEDFACE |
| SRC-NAV-06 | nav.h:68-99 | NavAttributeType（含 STAIRS 0x1000 / NO_MERGE 0x2000 / CLIFF 0x8000 / MOSTLY_FLAT 0x20000000 / HAS_ELEVATOR 0x40000000 / NAV_BLOCKER 0x80000000 / SAVED 掩码） |
| SRC-NAV-07 | terrornav.h:107-113 | TANK_ONLY 0x10000 / MOB_ONLY 0x20000 / PLAYERCLIP 0x40000 / BREAKABLEWALL 0x80000 |
| SRC-NAV-08 | terrornav.h:116-156 | SpawnAttributeType（FINALE 0x40 / PLAYER_START 0x80 / CHECKPOINT 0x800 / NO_MOBS 0x2000 / SAVED 掩码） |
| SRC-NAV-09 | nav.h:385-389 | RoundToUnits |
| SRC-MESH-01 | nav_mesh.h:235 | GetNavArea beneathLimit 默认 120 |
| SRC-MESH-02 | nav_mesh.cpp:616-661 | GetNavArea 实现（testPos+5 / IsOverlapping / z>testPos.z skip / beneath skip / 取最高） |
| SRC-MESH-03 | nav_mesh.cpp:818-836 | GetNearestNavArea 形参 + closeDistSq = maxDist² + 快速路径条件 |
| SRC-MESH-04 | nav_mesh.cpp:925-928 | distSq 为 3D 距离；≥ closeDistSq 剪枝 |
| SRC-MESH-05 | nav_mesh.cpp:994-1008 | 实体重载：结算 checkLOS/checkGround 标志 |
| SRC-MESH-06 | basecombatcharacter.cpp:3412-3415 | UpdateLastKnownArea: GetNearestNavArea(..., 50.0f)；找不到 return |
| SRC-MESH-07 | nav_area.cpp:1925-1932 | IsOverlapping 精确矩形、默认零容差 |
| SRC-MESH-08 | nav_area.cpp:2219-2233 | GetClosestPointOnArea（2D 夹取 + GetZ） |
| SRC-MESH-09 | nav_generate.cpp:35 | nav_slope_limit 0.7 |
| SRC-MESH-10 | nav_generate.cpp:42 | nav_area_max_size 50（×25 = 1250u 上限） |
| SRC-MESH-11 | nav_generate.cpp:45-46 | NavTraceMins(-0.45,-0.45,0) / NavTraceMaxs(0.45,0.45,HumanCrouchHeight) |
| SRC-MESH-12 | nav_generate.cpp:606-607 | 连接判定 toleranceZ=5 / tolerance2DSqr=GenerationStepSize² |
| SRC-MESH-13 | nav_generate.cpp:2786-2811 | CNavArea::GetZ 双线性 |
| SRC-MESH-14 | nav_generate.cpp:3996-3998 | zTolerance 50.0f（某处生成容差） |
| SRC-MESH-15 | nav_edit.cpp:114-128 | 编辑器网格档 25 / 5 / 1 |
| SRC-FILE-01 | nav_file.cpp:224 / 1154 / 1190 | CNavArea::Save / magic 写入 / m_isAnalyzed 写入 |
| SRC-FILE-02 | terrornavfile.cpp:146 | TerrorNavArea::Save（L4D 专有段） |
| SRC-REPO-01 | tool/nav_parser.py:165-211 | parse_nav 段序与末位自检 |
| SRC-REPO-02 | tool/nav_parser.py:84-149 | parse_area 字段 |
| SRC-REPO-03 | tool/r494_nav_gate.py:1-24 | 闸门说明与阈值（含 c2m1 官方数字，未复核） |
| SRC-REPO-04 | tool/r494_nav_gate.py:34-56 | judge：main_share、components 两条 |
| SRC-REPO-05 | tool/gate.ps1:20-21 | -Nav / -Bsp 参数 |
| SRC-REPO-06 | tool/gate.ps1:38 | nav_main_ratio 0.95 |
| SRC-REPO-07 | tool/gate.ps1:255-281 | nav 四数字段（只判 main_ratio） |
| SRC-REPO-08 | tool/gate.ps1:294 | -Bsp 已被 luma 段使用 |
| SRC-REPO-09 | tool/pack_campaign_vpk.ps1:111-126 | nav 存在性 + BspSize 匹配校验 |
| SRC-REPO-10 | tool/pack_campaign_vpk.ps1:162-163 | bsp/nav 复制进 stage |
| SRC-REPO-11 | tool/build_type_campaign.ps1:1407-1475 | -NavGenerate 阶段（只看 exit/字节） |
| SRC-REPO-12 | tool/nav_generate_map.ps1:1010-1045/1232 | 收尾 NAV 头校验 / exit 2 |
| SRC-REPO-13 | tool/nav_prune_orphans.py:2,345 | 孤岛剪枝（spawn 属性洪泛 → 退化最大块） |
| SRC-REPO-14 | tool/coord2map.mjs:6019-6027 | metro 壳底板被 navgen 当可走面（131 area 孤岛） |
| SRC-REPO-15 | tool/coord2map.mjs:10155-10158 | 城市楼把 metro 走廊 nav 切碎 |
| SRC-REPO-16 | terrornavchecker.cpp:827/848/962/1231 | 引擎 nav_trouble_report 检查项（无"覆盖"项） |
| SRC-OWN-01 | probe/nav_coverage_audit_proto.py | v3 原型 |
| SRC-OWN-02 | evidence/nav_stats_r721.json | 六图 NAV 统计 |
| SRC-OWN-03 | evidence/cov3_metro_c1.json | metro_c1 覆盖审计 |
| SRC-OWN-04 | evidence/cov3_city_c1.json | city_c1 覆盖审计 |
| SRC-WEB-01 | VDC NAV (file format) | 二进制结构伪代码（自注 reverse engineered） |
| SRC-WEB-02 | VDC Left 4 Dead Navigation Meshes | L4D 属性位号 |
| SRC-WEB-03..07 | VDC Nav Mesh Editing / List of L4D2 Script Functions / L4D Level Design-Nav Meshes / Nav_fix_playerclips / Zh Nav console commands | 参考入口，本轮未抓正文 |
| SRC-WEB-08 | kaitai nav 格式 gist | 第三方解析定义，未复核 |
| SRC-WEB-09 | AlliedModders L4DHooks（L4D_GetNearestNavArea maxDist） | 社区签名，未复核 |
