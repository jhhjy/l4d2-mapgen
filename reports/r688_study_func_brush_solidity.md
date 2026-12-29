# R688 学习记录：`func_brush` Solidity 与 VBSP / NAV / BOT 碰撞验证

- 日期：2026-12-30
- 性质：**只读学习线**。本轮不启动游戏、不编译、不改仓库 / `STATE.md` / `QUEUE.md` / autopilot 锁；所有写入仅在 `D:\L4D2_Work\_r688_study\`。
- 服务目标：给 R688 地图重建（wheat 优先，后续 metro / island / maze）提供可复用的 `func_brush` 碰撞判定、静态审计与实机 spot check 方案。
- 证据口径：核心结论以本机 L4D2 源码和已落盘报告为准，公开资料只作交叉佐证；所有编号对应 `R688_来源清单.json`。

---

## 0. 摘要（先看结论）

1. **`Solidity` 只有 0/1/2 三个有效值**：`0=Toggle`、`1=Never Solid`、`2=Always Solid`；`func_brush` 上写 `solid "0"` 是无效键，运行时被忽略 [S01][S17][S18]。缺 `Solidity` 键时 `m_iSolidity` 零初始化为 `0`（Toggle），启用态出生即实心 [S29][S20]。
2. **`Solidity=1` 确实从引擎层关闭碰撞，不只是“看起来不挡”**：`CFuncBrush::Spawn()` 只在 `m_iSolidity==1` 时加 `FSOLID_NOT_SOLID` [S02]；`IsSolid()` 返回 false [S05][S06]；实体不进 `PARTITION_ENGINE_SOLID_EDICTS` [S04]；引擎 trace 枚举时再次用 `IsSolid()` 过滤 [S07]；VPhysics `ShouldCollide()` 对带 `FSOLID_NOT_SOLID` 的对象直接返回 0 [S03]。因此玩家、幸存者 BOT、Tank/NextBot、子弹与物理道具都不会被它挡住。
3. **`solidbsp=1` 不会把 `Solidity=1` 变回实心**：`Spawn()` 末尾只把 solid type 改成 `SOLID_BSP`，不会清除 `FSOLID_NOT_SOLID` [S02][S04]。但纯装饰件不应写 `solidbsp=1`；该键语义是给“玩家要站上去的移动刷”用的 [S17]。
4. **VBSP 不负责修 `Solidity`**：VBSP 把 brush 几何和 contents 编译进 BSP，实体键原样进实体块；R685 的 `solid "0"` 在编译后 BSP 中仍原样存在，全文件 `Solidity` 计数为 0 [S20][S28]。所以必须在 **VMF + BSP** 两处都审计，不能只看 VMF 或只看源码。
5. **`nav_generate` 对 `func_brush` 的判定与物理碰撞并不完全等价**：主导航可行走性 trace 用 `MASK_ZOMBIESOLID` + `CTraceFilterWalkableEntities(... WALK_THRU_EVERYTHING)`，其中 `IsEntityWalkable()` 明确把 `func_brush` 的 `NEVER(1)` 视为可走、`ALWAYS(2)` 视为阻挡、`TOGGLE(0)` 在 `WALK_THRU_TOGGLE_BRUSHES` 下也视为可走 [S08][S09][S10]。结果是：
   - `Solidity=0` 的实心 brush：**NAV 主可行走面可能照样铺过去**，但玩家/BOT 物理上会撞墙 → 典型“NAV 说能走、人走不过去”；
   - `Solidity=1`：NAV 与物理都不挡，正常；
   - `Solidity=2`：NAV 与物理都挡，正常（用于真正障碍）。
   另有少量梯子/跳跃辅助 trace 不传 walkable filter，仍会被实体碰撞挡住 [S09]。
6. **BOT 路径规划看 NAV，物理移动看碰撞，两者要分别验证**：幸存者 BOT 与真人共用 `MASK_DEFAULTPLAYERSOLID` [S14][S15]；Tank/NextBot 的 `ILocomotion::IsEntityTraversable()` 也显式处理 `func_brush`：`NEVER`/`TOGGLE` 返回 true、`ALWAYS` 返回 false [S12][S13]。因此 `Solidity=0` 实心件不仅挡路，还会让 Tank 误判“可穿越”而顶墙；`Solidity=1` 则连 trace 都不会命中，问题才真正消失。
7. **只改 `Solidity=1` 不等于 NAV 一定已修好**：如果旧 NAV 是在该 brush 为 `ALWAYS(2)`、或曾被世界实体占据、或经过人工编辑时生成的，NAV 足迹里可能有洞；`Solidity=1` 只移除物理碰撞，不会凭空补 NAV area。必须同时查 `.nav` 是否覆盖目标足迹，必要时重新 `nav_generate` [S19]。
8. **推荐验收组合**：静态 `VMF/BSP/NAV` 审计（脚本已落地，R687 稳定样例 10/10 导视 PASS）→ 实机 VScript `TraceLine` 射线穿刷测试 → `CommandABot` 真实跨刷走图（R672 已验证框架），严禁用 `setpos/noclip` 代替物理穿越 [S20][S21][S22][S23][S27]。
9. **R687 稳定样例的额外发现**：`metro_c3` 共 13 个 `func_brush`，10 个导视全部 `Solidity=1` 且 BSP/NAV 对齐；但 `metro_keycard_alley`、`metro_keycard_control`、`metro_alley_warnstrip` 仍是**缺 `Solidity` + `solid "0"`**，按源码出生即实心 [S02][S27]。R687 报告已把这些列为“legacy 无效键”，若其设计意图确实是纯视觉，仍是待修项 [S21]。

---

## 1. `func_brush` Solidity 的源码语义

### 1.1 键与枚举

- `func_brush` 编辑器 FGD：`Solidity` 默认 1，选项 `0 Toggle / 1 Never Solid / 2 Always Solid`；`solid` 是 `prop_static/prop_dynamic` 的键，不在 `func_brush` 字段表里 [S17]。
- 服务端枚举：`BRUSHSOLID_TOGGLE=0`、`BRUSHSOLID_NEVER=1`、`BRUSHSOLID_ALWAYS=2` [S01]。
- 数据字段绑定：`DEFINE_KEYFIELD( m_iSolidity, FIELD_INTEGER, "Solidity" )` [S02]。
- 注意：FGD 默认 1 只影响 Hammer 新建实体时的编辑器默认值；**VMF 缺键时运行不会自动补 1**。`CBaseEntity::operator new` 用 `calloc(1, size)` 清零 [S29]，因此缺键实体 `m_iSolidity=0`；R686 已用 R685 编译 BSP 实证 [S20]。

### 1.2 出生 / 开关状态矩阵

按 `CFuncBrush::Spawn()`、`TurnOff()`、`TurnOn()` 源码整理 [S02]：

| `Solidity` | `StartDisabled=0` 出生 | `StartDisabled=1` 出生 | 之后 `TurnOff()` | 之后 `TurnOn()` |
|---|---|---|---|---|
| `0`（Toggle） | 可见 + **实心** | 不可见 + 非实心 | 不可见 + 非实心 | 可见 + **实心** |
| `1`（Never Solid） | 可见 + **非实心** | 不可见 + 非实心 | 不可见 + 非实心 | 可见 + **非实心** |
| `2`（Always Solid） | 可见 + **实心** | **不可见 + 实心** | **不可见 + 实心** | 可见 + **实心** |
| 缺键（按 0 处理） | 可见 + **实心** | 不可见 + 非实心 | 不可见 + 非实心 | 可见 + **实心** |

关键源码事实：

- `Spawn()` 先 `SetSolid(SOLID_VPHYSICS)`，仅当 `m_iSolidity == BRUSHSOLID_NEVER(1)` 才 `AddSolidFlags(FSOLID_NOT_SOLID)` [S02:45-51]。
- `StartDisabled` 非零会调用 `TurnOff()`；`TurnOff()` 对非 `ALWAYS` 加 `FSOLID_NOT_SOLID`，并统一加 `EF_NODRAW` [S02:55-56, 175-187]。
- `TurnOn()` 对非 `NEVER` 移除 `FSOLID_NOT_SOLID`，并移除 `EF_NODRAW`；对 `NEVER` 只恢复可见，不动碰撞 [S02:193-204]。
- `EF_NODRAW` 即不可见；`ent_text` 会显示 `Effects : ... (EF_NODRAW=...)`，可用于实机确认视觉件有没有被 `StartDisabled=1` 隐藏 [S02:207-210；`baseentity.cpp:1339`]。

**结论**：纯装饰件要写 `"Solidity" "1"` 且 **不要** `StartDisabled 1`；若需要“隐藏但仍实心”的机关，才用 `Solidity 2 + StartDisabled 1`，绝不能误用 `Solidity 1 + StartDisabled 1` 期待它可见。

### 1.3 为什么 `Solidity=1` 真的不挡玩家 / BOT

五段证据链：

1. **实体形态**：`Spawn()` 加 `FSOLID_NOT_SOLID` [S02:48-51]。
2. **碰撞判定**：全局 `IsSolid(solidType, flags)` 对 `FSOLID_NOT_SOLID` 直接返回 false [S05:221-223]；`CCollisionProperty::IsSolid()` 调用它 [S06]。
3. **空间分区**：`UpdateServerPartitionMask()` 只在 `bIsSolid` 为真时插入 `PARTITION_ENGINE_SOLID_EDICTS`；非 solid 只进 `NON_STATIC_EDICTS` [S04:1386-1408]。
4. **射线/扫掠**：`CTraceListData::EnumElement()` 对列表元素检查 `IsSolid(...)`，非 solid 不进入 trace 列表 [S07:1581-1607]；引擎 trace 看不到它，玩家移动、BOT 移动、子弹、AI LOS 都不会命中。
5. **VPhysics**：`ShouldCollide()` 在任一方带 `FSOLID_NOT_SOLID` 时（除 trigger 特例外）直接 `return 0` [S03:642-652]。`CFuncBrush::CreateVPhysics()` 仍会调用 `VPhysicsInitStatic()` 创建一个静态物理对象 [S02:77-101]，但它不会与任何对象发生碰撞；**“存在 physics object”不等于“会挡人”**。

### 1.4 `solidbsp=1` 的边界

- `Spawn()` 末尾 `if (m_bSolidBsp) SetSolid(SOLID_BSP)` [S02:64-68]；`SetSolid()` 只改 `m_nSolidType` 并 `UpdateServerPartitionMask()`，不会清除 `FSOLID_NOT_SOLID` [S04:524-577]。
- 对 `Solidity=1` 的 brush，`solidbsp=1` 后仍 `IsSolid()==false`，不会进 `SOLID_EDICTS`。
- 但 `solidbsp=1` 的原意是让玩家能稳定站在移动刷上（QPhysics/BSP 碰撞）[S17][S18]；纯视觉装饰件写它没有收益，反而增加审计噪音。静态审计把 `solidbsp=1` 列为 warning [S27 脚本逻辑]。

### 1.5 常见误区

| 写法 | 实际效果 | 建议 |
|---|---|---|
| `solid "0"` | 对 `func_brush` **无效键**；缺 `Solidity` 时按 0=Toggle，启用态实心 | 改为 `"Solidity" "1"`；删除 `solid` [S17][S20] |
| 缺 `Solidity` | `m_iSolidity=0`，启用态实心 | 显式写 `"Solidity" "1"`（视觉）或 `"2"`（障碍） [S20][S29] |
| `Solidity 2` + `StartDisabled 1` | 不可见但**仍然挡人挡 BOT** | 若想隐藏且不挡，用 `Solidity 1` 或删除实体 |
| `excludednpc "player"` | 只在 `CAI_MoveProbe::ShouldBrushBeIgnored()` 对部分 NPC 生效；不关闭玩家/BOT/NextBot 物理碰撞 [S16] | 不要用它替代 `Solidity=1` |
| `Solidity 0` 当“纯视觉” | 出生实心，且 NextBot 认为可穿越 → 易卡 Tank/BOT | 纯视觉统一 `Solidity 1` |

---

## 2. VBSP / NAV / BOT 的职责边界

### 2.1 VBSP：编译几何与实体块，不修键

- VBSP 按 brush side 的 contents/surface 计算几何内容；缺可见内容/夹子内容的 side 会补 `CONTENTS_SOLID` [S28:3015-3034]。
- 公开资料和 R686 实证都表明：`func_brush` 的 `Solidity` 是服务器实体运行时字段，VBSP 不会因为 VMF 缺 `Solidity` 或写了 `solid "0"` 就替它改成 `Never Solid`；R685 编译产物中 `solid "0"` 原样保留，`Solidity` 计数为 0 [S20][S28]。
- 所以 **VBSP 产物中的 brush 模型通常仍带 `CONTENTS_SOLID`**；是否挡人由服务器 `CFuncBrush::Spawn()` 之后的 `FSOLID_NOT_SOLID` 决定。不能用“BSP 模型有 solid 几何/有 bump”推断它会挡人，也不能用“VMF 写了 `solid 0`”推断它不挡人。

### 2.2 `nav_generate`：主可行走性判定对 0/1/2 的差异

- `nav_generate` 是服务器控制台命令，在地图加载、实体 Spawn 后运行 [S19；`nav_mesh.cpp:2459-2466`]。
- 主导航可行走性 trace 构造 `CTraceFilterWalkableEntities(NULL, ..., WALK_THRU_EVERYTHING)`，mask 用 `MASK_ZOMBIESOLID`（或 `MASK_ZOMBIESOLID_BRUSHONLY`） [S09:622 等；S10]。
- `WALK_THRU_EVERYTHING = WALK_THRU_DOORS | WALK_THRU_BREAKABLES | WALK_THRU_TOGGLE_BRUSHES` [S08:396-401]。
- `IsEntityWalkable()` 对 `func_brush` 分支 [S08:419-431]：
  - `BRUSHSOLID_ALWAYS(2)` → `false`（**阻挡 NAV**）；
  - `BRUSHSOLID_NEVER(1)` → `true`（**忽略，视作可走**）；
  - `BRUSHSOLID_TOGGLE(0)` → 若 flags 含 `WALK_THRU_TOGGLE_BRUSHES` 则 `true`（**忽略，视作可走**）。

因此得到非常重要的两条推论：

1. **`Solidity=0` 但启用（实心）的 brush 是“NAV 与物理不一致”的来源**：主 NAV 生成可能直接穿过它铺 area，但玩家/BOT 实际移动会碰撞；Tank/NextBot 的 `IsEntityTraversable()` 还会认为 `TOGGLE` 可穿越，于是顶墙卡住 [S08][S12][S13]。
2. **`Solidity=2` 会被 NAV 正确视为阻挡**：若之后把 `2` 改成 `1` 却没有重新 `nav_generate`，旧 NAV 可能仍在 brush 足迹处留有洞；物理虽已通透，BOT 仍不会规划穿过。因此 `Solidity` 修复和 NAV 重建/验证必须成对进行。

**边界**：不是 `nav_generate` 里每一条 trace 都带 walkable filter。梯子方向/净空和部分跳跃连接判定使用 `NULL` filter（例如 `nav_generate.cpp:194-252、532-556、4063`）[S09]，这些辅助 trace 仍会被实心 `func_brush` 挡住。因此准确说法是：

> 主可行走面/主连通性判定忽略 `func_brush` 的 `0/1`，只有 `2` 阻挡；少数梯子/跳跃辅助 trace 仍可能受实心 `0` 影响。

### 2.3 玩家 / BOT / Tank 各自怎么撞

| 对象 | 寻路/判定 | 物理碰撞 mask | 对 `Solidity=1` 的结果 |
|---|---|---|---|
| 真人玩家 | 玩家输入 + 引擎移动 | `MASK_DEFAULTPLAYERSOLID`（0x0201400B） [S11][S14] | trace 与 VPhysics 都不命中 → 直接穿过 |
| 幸存者 BOT | 走 NAV 路径；移动用玩家 legs/GameMovement | 与真人相同；`PlayerSolidMask()` 注释明确 TERROR 中 bots 与 humans **不**分 mask [S14][S15] | NAV 有路则穿过；NAV 无路则仍不会规划 |
| Tank / NextBot | 走 NAV；locomotion hull trace；`ILocomotion::IsEntityTraversable()` | 自己的 `GetSolidMask()`（玩家 body 为 `PlayerSolidMask`） [S15] | `Solidity=1`：trace 不命中，且 `IsEntityTraversable` 返回 true；`Solidity=0`：trace 命中但 `IsEntityTraversable` 仍返回 true → 可能顶墙；`Solidity=2`：返回 false |
| 普通感染者（NextBot） | 同上 | 同上 | 同上逻辑 |

### 2.4 对 R686 的一处纠偏

R686 学习报告第 219 行称“`TankLocomotion::IsEntityTraversable` 只忽略可破坏物/可推物理道具/脆物，不会忽略 `func_brush`” [S20]。**这一点不准确**：

- `TankLocomotion::IsEntityTraversable()` 末尾 `return ILocomotion::IsEntityTraversable(obstacle, when);` [S13:109]；
- `ILocomotion::IsEntityTraversable()` 对 `func_brush` 明确 switch `m_iSolidity`：`ALWAYS→false`、`NEVER→true`、`TOGGLE→true` [S12:349-363]。

所以正确结论是：**Tank 对 `Solidity=0` 的实心 `func_brush` 会误判可穿越而尝试顶过去（可能卡住）；对 `Solidity=1` 则 trace 都不命中，正常通过。** 这反而加强了“纯装饰必须 `Solidity=1`”的结论。

---

## 3. 静态审计：怎么做、怎么判 PASS

### 3.1 必须同时审计的三层

| 层 | 检查内容 | 失败示例 | 证据 |
|---|---|---|---|
| VMF（源） | 目标 `func_brush` 存在；`Solidity` 键存在且值为 `"1"`；不存在无效键 `solid`；`StartDisabled` 不为 1；有 brush 几何；bbox 符合设计 | `solid "0"`、缺 `Solidity`、`Solidity 2`、`StartDisabled 1` | [S17][S20][S27] |
| BSP（编译产物） | 实体块中同一 targetname/同名多 brush 全部保留 `Solidity "1"`；`solid` 无效键清零；bbox 与 VMF 一致；`StartDisabled` 不为 1 | VMF 改了但 BSP 还是旧版；VBSP 后仍只有 `solid "0"` | [S20][S27] |
| NAV（可行走面） | 目标足迹与 NAV area 有 XY 重叠（落地目标至少 1 个 area）；必要时核对连接/主块 BFS；改 `2→1` 后是否重烘 | 物理已通但 NAV 仍留洞；或 Nav area 根本不在目标地面层 | [S08][S09][S21] |

### 3.2 已落地脚本：`audit_funcbrush_solidity_r688.py`

- 路径：`D:\L4D2_Work\_r688_study\audit_funcbrush_solidity_r688.py`
- 解释器：`python`（该环境带 `srctools`；系统默认 Python 3.13 没有 `srctools`）。
- 依赖：`srctools` 解析 VMF 与 L4D2 压缩 BSP；`repo\tool\nav_parser.py` 解析 `.nav`（可选）。
- 只读保证：只读 `--vmf` / `--bsp` / `--nav`，只写 `--out` JSON；不写回、不改名、不触发编译/游戏/autopilot。
- 关键逻辑：
  - 按 `CFuncBrush::Spawn/TurnOff/TurnOn` 推断 `solidity_name`、`spawn_solid`、`spawn_visible`；
  - 统计 `missing_solidity`、`invalid_solid_key`、`spawn_hidden`、`error_findings`；
  - `--expect-never-solid` 指定必须为 `Solidity=1` 的 targetname 或前缀；同时核对 VMF/BSP 数量、键值、bbox；带 `--nav` 时核对足迹 area 重叠；
  - `--fail-on-global-errors` 可让任意 `missing/invalid Solidity` error 也使退出码非零；
  - 退出码：目标验收失败、或启用 `--fail-on-global-errors` 且存在全局 error 时为 1；否则 0。

**注意**：不加 `--fail-on-global-errors` 时，退出码只反映 `--expect-never-solid` 目标；全局 3 个 legacy 问题不会让退出码变 1，必须看 `summary` 或加该开关。

### 3.3 样例实测：R687 稳定 `metro_c3`

输入（只读）：
- `D:\L4D2_Work\_r687_work\out_r687\metro\metro_c3.vmf`（SHA256 `8092d1bd…`）
- `D:\L4D2_Work\_r687_work\out_r687\metro\metro_c3.bsp`（SHA256 `e0b26fae…`）
- `D:\L4D2_Work\_r687_work\out_r687\metro\metro_c3.nav`（SHA256 `1a46ef3a…`，1,773 areas）
- 三个哈希与 R687 报告第 46-48 行一致 [S21][S24][S25][S26]

命令：

```powershell
& 'python' `
  'D:\L4D2_Work\_r688_study\audit_funcbrush_solidity_r688.py' `
  --vmf 'D:\L4D2_Work\_r687_work\out_r687\metro\metro_c3.vmf' `
  --bsp 'D:\L4D2_Work\_r687_work\out_r687\metro\metro_c3.bsp' `
  --nav 'D:\L4D2_Work\_r687_work\out_r687\metro\metro_c3.nav' `
  --expect-never-solid 'metro_finale_guide_' `
  --out 'D:\L4D2_Work\_r688_study\logs\sample_r687_metro_c3_audit.json'
```

结果（`sample_r687_metro_c3_audit.json` [S27]）：

| 项 | VMF | BSP | 说明 |
|---|---:|---:|---|
| `func_brush` 总数 | 13 | 13 | 与 R687 报告第 52 行一致 [S21] |
| `Solidity=1`（Never Solid） | 10 | 10 | 全部是 `metro_finale_guide_*` |
| 缺 `Solidity`（按 0 Toggle） | 3 | 3 | `metro_keycard_alley`、`metro_keycard_control`、`metro_alley_warnstrip` |
| 带无效键 `solid` | 3 | 3 | 上述 3 个都是 `solid "0"` |
| `spawn_solid=true` | 3 | 3 | 按源码这 3 个启用态出生即实心 |
| `spawn_hidden=true` | 0 | 0 | 无 `StartDisabled=1` |
| 目标 `metro_finale_guide_*` 验收 | PASS | PASS | 10/10，VMF/BSP bbox 对齐，NAV 足迹重叠：环带 16+16，其余 1×8 |

**结论**：
- 10 个导视件已达到“静态 Solidity=1 + BSP 落盘 + 可见 + NAV 足迹覆盖”的静态 PASS；这是 R687 修复有效的直接证据。
- 其余 3 个 legacy 小件仍是“缺 `Solidity` + `solid "0"`，启用态实心”。R687 报告已把它们列为待修项 [S21]；若它们的设计意图是纯视觉（钥匙卡展示小件、侧巷警告条），就仍需改为 `"Solidity" "1"` 并重编/重烘后复验。
- 本样例同时验证了“只看 `Target_CHECK: PASS` 不够”：加 `--fail-on-global-errors` 后脚本因这 3 个 error 返回 1；因此正式验收既要目标 PASS，也要全局 error=0（或确认剩余 error 是刻意实心件）。

### 3.4 应用到 R688 / 后续重建的模板

以 R688 wheat 为例（R687 报告列出的纯视觉 paddy 实体前缀为 `farm_paddy_` [S21]；若 R688 实际命名不同，以 VMF 为准替换）：

```powershell
& 'python' `
  'D:\L4D2_Work\_r688_study\audit_funcbrush_solidity_r688.py' `
  --vmf 'D:\L4D2_Work\_r688_work\out_r688\wheat\wheat_c2.vmf' `
  --bsp 'D:\L4D2_Work\_r688_work\out_r688\wheat\wheat_c2.bsp' `
  --nav 'D:\L4D2_Work\_r688_work\out_r688\wheat\wheat_c2.nav' `
  --expect-never-solid 'farm_paddy_' `
  --fail-on-global-errors `
  --out 'D:\L4D2_Work\_r688_study\logs\audit_r688_wheat_c2.json'
```

验收规则：

- 退出码必须 0；
- `target_check.passed == true`（目标 VMF/BSP 数量一致、全部 `Solidity="1"`、无 `solid`、无 `StartDisabled=1`、bbox 对齐）；
- 若带 `--nav`：每个目标 `nav_overlap.count >= 1`；
- `summary.*.missing_solidity == 0`、`invalid_solid_key == 0`、`spawn_hidden == 0`；
- 任一目标在 VMF 或 BSP 中缺失 → FAIL（不允许只改源不重编，或只重编未保存 VMF）。

---

## 4. 实机 spot check：只设计，本轮不执行

> 原则：静态审计只能证明“键写对 + BSP 落盘 + NAV 足迹在”；**不能证明引擎运行时真的不挡**。最终必须至少做一次实机 spot check。本轮按只读学习线约束不启动游戏；以下方案全部复用 R672/R681 已验证的框架与项目口径。

### 4.1 前置条件（缺一不可）

1. **测试前先读 `console.log`**：确认 `Host_Error|FATAL|Engine Error|Error reading map|Unable to load map|Executing command failed` 等为 0，再开始键控/注入；这是项目硬规则 [S23]。
2. **用探针 BSP，不用正式包直接改**：复制地图 BSP/NAV 为 `_r688_spot_*`，通过 `logic_script` 注入 VScript 探针；测试结束恢复 `maps/`、`addons/`，不残留进程（沿用 R672/R687 模式）[S22][S21]。
3. **禁止 `setpos` / `noclip` 作为穿越证明**：可以用 `SetOrigin` 做测试摆位把玩家/BOT 放到起点（R672/R687 允许测试摆位），但跨越障碍的过程必须由真实 `CommandABot` 或 W 键行走完成；`setpos` 只证明能穿模，不证明碰撞已关 [S22]。
4. **防 BOT 静默传送**：`sb_stop 0`、`sb_unstick 0`、`sb_enforce_proximity_range 100000`、`sb_debug_apoproach_wait_time 60`；不要对走图探针用 `sb_stop 1` 或 `DisableTriggers()` [S22]。
5. **单游戏实例、窗口化、`-novid -condebug`**；启动前读 console，运行后再读 console [S23]。

### 4.2 Level A：VScript 运行时 `TraceLine`（最快，先排除静态/坐标错误）

L4D2 服务端 VScript 提供 `TraceLine`：输入 `start, end, mask, ignore`，输出 `pos, fraction, hit, enthit, startsolid` [S17 源码列表；`vscript_server.cpp:1174-1215`]。

对目标 `func_brush` 的 bbox 中心做三条水平射线（玩家 hull 宽 32u，中心 + 左右各偏 16u），从刷前 40u 射到刷后 40u：

```squirrel
// 伪代码：在 logic_script 的探针 Think 中执行（只读检测，不移动实体）
// 坐标由静态审计 JSON 的 bbox 计算：center=(mins+maxs)/2，方向沿穿越轴
local mask = 0x0200400B; // MASK_SOLID = SOLID|WINDOW|GRATE|MOVEABLE|MONSTER
local r = {};
r.start <- startPos;
r.end <- endPos;
r.mask <- mask;
r.ignore <- null;
TraceLine(r);
Msg("R688_TRACE hit=" + r.hit + " frac=" + r.fraction
    + " ent=" + (r.enthit == null ? "null" : r.enthit.GetName()) + "\n");
```

判读：

- 期望：`hit == true`（毕竟刷后通常有墙/地）且 `enthit != targetBrush`，或 `hit == false`（射线一路无阻挡）；关键是**不能出现 `enthit == targetBrush` 或 `fraction` 停在 brush 表面**。
- 若 `enthit == targetBrush`：运行时仍实心（检查是否实际加载了旧 BSP、目标 entity 是否被别的同名实体替代、是否 `Solidity` 仍为 0/2/旧键）。
- 若三条射线都“穿过”：仍建议做一次 hull trace（`TraceHull` 未在 VScript 标准函数中注册；可用 BOT 实走替代），因为线 trace 不能覆盖 32u 宽 hull 的边缘。
- Mask 数值依据 [S11]：`MASK_SOLID = 0x1|0x2|0x8|0x4000|0x02000000 = 0x0200400B`；`MASK_DEFAULTPLAYERSOLID = 0x0201400B`；`MASK_NPCSOLID = 0x0202400B`。若 VScript 环境提供常量名，优先用引擎常量，避免手算误差。

### 4.3 Level B：`CommandABot` 真实跨刷走图（金标准，建议必做）

复用 R672 已验证的 waypoint 链方案 [S22:116-220]：

1. 在 brush 前后各取一个安全地面点：`A`（刷前 60u）、`B`（刷后 60u），高度取 NAV area z + 玩家脚高；`M` 为 brush 中心在地面的投影。
2. 探针固定 host 在起点（只测试摆位，禁用于实拍），`KillInfected()` 周期清怪，`director_stop`、`director_no_specials 1`、`director_no_bosses 1`。
3. 取第一个存活幸存者 BOT，用 `CommandABot({cmd=1, pos=A, bot=bot})` 令其到 A；到点后下发 `CommandABot({cmd=1, pos=B, bot=bot})`（`cmd=1` 即 `BOT_CMD_MOVE`）。
4. 每 0.25s 记录 `pos/area/当前 waypoint/距目标/血量`；单 tick 位移 >350u 判 `TELEPORT`；同一 waypoint 超时（普通 15s、窄段/刷区 25s）判 `STALL` [S22:180-220]。
5. **PASS 条件**：
   - BOT 从 A 侧跨过 brush 中心线到 B 侧，最终距 B ≤60u（水平）且 `|dz|≤70u`；
   - `teleports == []`、`stall == 0`、`script_errors == []`；
   - 若 BOT 在刷前停滞：先用 `NavMesh.GetNavAreasFromBuildPath(a, b, ...)` 记录 `build_ok`：
     - `build_ok=false`：NAV 本身没有连通路径（需修 NAV/重烘，不是物理问题）；
     - `build_ok=true` 但位置卡在刷面：物理碰撞未关（或旧 BSP 仍在）。
6. 可选加做玩家 W 键实走：从 A 侧面向 B 按住 W 2~4s，记录 `cl_showpos`/脚本坐标跨过中心线；不要求精度，只作玩家侧交叉验证。

### 4.4 Level C：可见性回归

- 用 `ent_text <targetname>` 确认目标还可见：`Effects` 行不应出现 `EF_NODRAW`（`EF_NODRAW=0`）[S02]；或沿用 R687 的 `point_viewcontrol` 机位抓一张近景，确认视觉件仍在原位置、没有因 `StartDisabled=1` 消失 [S21]。
- 注意 `ent_text` 只显示 `Effects/Flags/Position`，**不显示 `Solidity`**；不要用 `ent_text` 证明碰撞已关（见 `baseentity.cpp:1253-1362`）。

### 4.5 负对照与验收清单

负对照（必须有，否则“射线没命中”可能是坐标/ mask 错）：

- 选一处已知 `Solidity=2` 的 `func_brush`（或一堵 world 墙），用同一 `TraceLine` 配置应命中 `enthit != null` 且 `fraction < 1`；
- 若目标刷前有旧版本 BSP（`Solidity 0` 或缺键），也应命中目标实体；新旧 BSP 对比都通过后再解释结果。

验收清单：

- [ ] 静态：`--expect-never-solid` TARGET_CHECK PASS；`--fail-on-global-errors` 退出码 0（或剩余 error 经确认是刻意实心件）。
- [ ] 静态：BSP 中每个目标都有 `Solidity="1"`；无 `solid`；无 `StartDisabled=1`；bbox 与 VMF 一致。
- [ ] 静态：目标足迹 `nav_overlap >= 1`；若从 `Solidity 2` 改为 `1`，必须确认 NAV 已重烘或本来就有覆盖。
- [ ] 实机 A：VScript 三条 `TraceLine` 均不以目标 `func_brush` 为 `enthit`。
- [ ] 实机 B：BOT 从 A 侧到 B 侧；`teleports=[]`、`stall=0`；失败时能区分 `build_ok=false`（NAV 断）还是物理卡住。
- [ ] 实机 C：目标仍可见（无 `EF_NODRAW`），截图/`ent_text` 记录。
- [ ] 负对照：已知 `Always Solid` 或 world 墙能被同配置命中/挡住。
- [ ] 全程：测试前 `console.log` 无错；测试后 `console.log` 无新增脚本错误；`setpos_used=false`、`noclip_used=false`；正式包/BSP 未被探针改写。

---

## 5. 结论落地建议（按优先级）

1. **R688 若重建 wheat**：先查 `farm_paddy_*` 的源生成器和 VMF；全部改/确认 `"Solidity" "1"`，不要写 `solid "0"`；编译后跑 3.4 命令，要求目标 + 全局 error 均为 0；再按 4.2/4.3 做稻田区 spot check（BOT 走图优先于纯截图）。
2. **metro / island / maze 后续轮次**：同一脚本直接复用；`metro_keycard_*` / `metro_alley_warnstrip`、`island_sea`、`maze_spikes_*` 前缀均可作为 `--expect-never-solid` 目标（按实际命名调整）[S21]。
3. **生成器层面加防回归**：输出 `func_brush` 时只允许 `solidity:"1"` 或 `"2"`，禁止 `solid` 键；静态审计作为编译后门禁，失败不打包；文档中不再把 `solid "0"` 当“无碰撞”。
4. **NAV 与碰撞成对验收**：凡 `Solidity 2→1` 或曾用 `2` 烘 NAV 的地图，重建后必须重烘 NAV 并检查目标足迹/连通；仅做 `0/缺键→1` 且原 NAV 主可行走面已覆盖的，可先查 `nav_overlap`，但不替代 BOT 实走。

---

## 6. 证据、局限与信心

- **强证据（源码级，9.5/10）**：0/1/2 枚举、缺键=0、Spawn/TurnOff/TurnOn 状态、`FSOLID_NOT_SOLID`→`IsSolid=false`→分区/trace/VPhysics 全链路、`nav_generate` 的 `IsEntityWalkable` 分支、Tank/NextBot 的 `IsEntityTraversable` 分支、玩家/BOT 共用 `MASK_DEFAULTPLAYERSOLID`。
- **静态实测（9/10）**：R687 稳定 `metro_c3` 的 VMF/BSP/NAV 只读审计：10 导视 PASS、3 legacy 缺键且 `spawn_solid=true`；哈希与 R687 报告一致。
- **实机 spot check（未执行，方案 8/10）**：`CommandABot` 防传送 cvar、waypoint 稳定阈值、失败区分逻辑均来自 R672 已落盘学习线与 R681 实走口径 [S22][S23]；但本轮按只读学习线约束不启动游戏，因此“目标刷在实机中确实不挡 BOT”仍需主代理在重建轮实测确认，不能把本报告当作已实测结论。
- **局限**：
  - `audit_funcbrush_solidity_r688.py` 的 NAV 检查只做 XY 足迹重叠 + 高度容差，不替代 NAV 连通块/BFS/实走；对空中/墙面装饰件（无地面 NAV 覆盖）不应要求 `nav_overlap>=1`。
  - 脚本依赖本机 Python 3.12 + `srctools`；若后续环境变更，需先确认 `srctools` 可用。
  - 实机 `TraceLine` 伪代码未在本轮执行，实际字段名/常量是否可直接在 `script` 控制台使用需按当时 VScript 环境微调；优先走 R672/R687 已验证的 `logic_script` 探针注入。
  - 本轮未修改任何主代理文件；R688 工作目录中的在制产物未作为审计输入，样例仅使用已完成的 R687 稳定产物。

**总体信心指数：8.7/10**（高于 7；扣分项：实机 spot check 未在本轮执行、NAV 仅做足迹重叠未跑连通性/实走）。

---

## 7. 本次产出文件

| 文件 | 作用 |
|---|---|
| `D:\L4D2_Work\_r688_study\r688_study_func_brush_solidity.md` | 本学习记录 |
| `D:\L4D2_Work\_r688_study\R688_来源清单.json` | S01-S29 来源清单（路径/行号/URL/支持结论） |
| `D:\L4D2_Work\_r688_study\audit_funcbrush_solidity_r688.py` | 可复用只读静态审计脚本（VMF+BSP+NAV） |
| `D:\L4D2_Work\_r688_study\logs\sample_r687_metro_c3_audit.json` | 对 R687 稳定 `metro_c3` 的样例审计输出 |