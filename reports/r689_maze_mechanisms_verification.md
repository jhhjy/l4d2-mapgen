# R689 maze 三图危险机关逐个实机验证与启转收口报告

- 轮次：R689（2026-12-30，L4D2 精修自动巡航）
- 范围：maze 战役三图（maze_c1 / maze_c2 / maze_c3）
- 结论：**验收通过**。15 个普通地刺 + 3 个节奏地刺 + 2 个刀盘伤害体共 20/20 机关实机生效；2/2 个 `func_rotating` 刀盘实测绕 Z 轴旋转；3/3 张图 console 复测无致命错误；maze VPK 已重打并更新正式包。

## 1. 任务目标与验收判据（QUEUE R689）

1. maze 三图 15 个普通地刺、3 个节奏地刺、2 个刀盘伤害体全部实机扣血有效（20/20）。
2. 2 个刀盘确认旋转（旧版实机 `GetAngles` 全 0）。
3. 发现缺陷则修复 `tool/make_maze_alone.py`，仅重建 maze 三图 + NAV + 重探针 + console 3 关 + 重打 maze VPK / 更新正式包。
4. 产出报告 / 统计 / 隐私扫描 / 本地提交，并保留 ≥1 条只读学习线（不改 repo、不编译、不启动游戏）。

## 2. 修复前基线（R688 canonical，缺陷实证）

基线探针产物备份在 `D:\L4D2_Work\_r689_work\logs\baseline_R688\`，静态审计在 `logs\baseline_R688\mechanism_static_audit_r689.json`。

### 2.1 首轮实机失败点（修复前）

| 地图 | 失败机关 | 现象（console 探针证据） | 根因 |
|---|---|---|---|
| maze_c1 | `maze_hazard_2` | 传送到 bbox 中心后落点 z=64（flags=128），100→100 未扣血 | 地刺压在 cell(7,11) 路障闸门实体上，0..32u 触发体低于路障顶面 |
| maze_c1 | `maze_hazard_3` | 落点 z=60.0313（flags=129）站在北侧楼梯，未扣血 | 台地/楼梯避让仅按主路单列±1 生成，3 格宽台面侧列 cell(9,9) 漏出 |
| maze_c3 | `maze_hazard_2` | 落点 z=88.0313（flags=129），站在 `maze_alarm_button`（bbox 2408..2456×1384..1432，top z=88）上，100→100 未扣血 | 普通地刺未避让警报按钮格 |
| maze_c3 | `maze_rhythm_hazard` | 采样 drops=13 但每次仅扣 1 HP，`rhythm_ok=false`；落点 z=60.0313 | 节奏地刺吸附到 cell(5,9) 回字贴左墙侧列，正中 3 格宽台地/楼梯 |
| maze_c3 | `maze_blade_0/1` | 5 个样本 `pitch=0 yaw=0 roll=0`，两秒完全不动 | `func_rotating spawnflags="0"`：既不含 Start ON(1) 也不含 Z 轴(4)，默认绕 Y 轴且不启动 |

> 备注：修复前基线 c2 的探针曾记录 `rhythm_ok=true`，复核发现该次采样期间 `maze_boss_trigger`（横向触发带 y=2440..2680）刷出 Tank 把主机击飞，属于受污染采样；本轮将 Boss 触发器及 Tank/Witch 生成点在探针启动时处决后再做干净复测。

## 3. 源码修复（tool/make_maze_alone.py）

改动统计：`1 file changed, 33 insertions(+), 9 deletions(-)`（本地 diff，未含未跟踪文件）。全部新增代码含中文注释。

### 3.1 台地/楼梯避让补齐 3 格宽实际边界

- 位置：`_QUEST_VERT_AVOID` 构造段（原 1073-1080 行附近，修复后 1077-1090）。
- 旧逻辑只按主路 `_vr` 单列坐标 ±1 生成矩形；实际台面与楼梯是 3 格宽（`_vlo_i.._vhi_i` / `_vlo_j.._vhi_j` 与 `_deck_j0.._deck_j1` / `_deck_i0.._deck_i1`），贴墙侧列漏出。
- 修复：按实际台面边界（y 轴台地用 `_vlo_i.._vhi_i` × `_deck_j0.._deck_j1`，x 轴反之）外扩一格逐格加入 `_QUEST_VERT_AVOID`，保留原主路 ±1 逻辑。

### 3.2 统一危险机关禁区 `_TRAP_FORBIDDEN_CELLS`

- 位置：`TRAP_N` 定义后（修复后 3529 行附近）。
- 集合内容：`_QUEST_VERT_AVOID ∪ _QUEST_VERT_DECK ∪ _QUEST_OBSTACLE_CELLS ∪ _R655_RACK_CELLS ∪ _QUEST_GASCAN_CELLS ∪ {(_alarm_ci,_alarm_cj)} ∪ {_SPAWN_CELL} ∪ {_EXIT_CELL}`。
- 三类选点全部改用该集合：
  1. city 主题固定四个坐标经 `_active_cell_nearest` 吸附后的候选格过滤；
  2. 补足地刺的 `_trap_fill` 候选；
  3. 非 city 主题的 `else` 随机候选；
  4. 节奏地刺 `_haz_cell` 冲突判定与 `_haz_pool` 备选池。

### 3.3 func_rotating 启转与旋转轴修正

- 位置：`THEME == "mechanism"` 旋转刀盘生成段（修复后 3602 行附近）。
- 依据本机 Source 源码 `game/server/bmodels.cpp`（`CFuncRotating`）与 `game/shared/util.h`：
  - `SF_BRUSH_ROTATE_START_ON = 1`：`Spawn()` 仅在此位存在时 SetThink(SpinUp)；
  - `SF_BRUSH_ROTATE_Z_AXIS = 4`：缺省为 Y 轴，置此位才绕竖直 Z 轴水平旋转；
  - `SF_ROTATING_NOT_SOLID = 64`（`bmodels.cpp` 定义 `SF_ROTATING_NOT_SOLID 64`，Spawn 时 AddSolidFlags(FSOLID_NOT_SOLID)）：视觉刀臂不参与碰撞，避免推挤玩家/BOT 或堵路。
- 修复：`spawnflags` 由 `"0"` 改为 `"69"`（1|4|64）。伤害仍由原有 `maze_blade_hurt_*` `trigger_hurt`（spawnflags=1 Clients）承担，视觉与伤害范围一致。

## 4. 重建与静态审计

### 4.1 重建与 NAV 生成

- 产物目录：`D:\L4D2_Work\_r689_work\out_r689\maze\`
- 编译日志：`logs\build_maze_r689.log`（`BUILD_EXIT=0`，三图均 `OK`）。
- NAV 生成：`run_navgen_maze_r689.ps1` 调用 `tool\nav_generate_map.ps1 -Force`，日志 `logs\navgen_r689_maze_c{1,2,3}.log`，`logs\navgen_r689_all.exit=ALL_OK`。

| 地图 | VMF bytes | BSP bytes | NAV bytes |
|---|---:|---:|---:|
| maze_c1 | 2,149,993 | 17,328,060 | 290,272 |
| maze_c2 | 2,941,650 | 16,353,180 | 434,261 |
| maze_c3 | 4,922,894 | 26,102,196 | 205,289 |

### 4.2 机关结构静态审计（`audit_maze_mechanisms_r689.py`）

产物：`logs\mechanism_static_audit_r689.json`、`logs\mechanism_probe_spec_maze_c{1,2,3}_r689.json`。

| 地图 | hazard | rhythm | blade_hurt | func_rotating | spawnflags/StartON | issues | structural_ok |
|---|---:|---:|---:|---:|---|---:|---|
| maze_c1 | 4 | 1 | 0 | 0 | - | 0 | true |
| maze_c2 | 3 | 1 | 0 | 0 | - | 0 | true |
| maze_c3 | 8 | 1 | 2 | 2 | 均为 69 / start_on_bit=true | 0 | true |

三图节奏链均解析完整：`maze_rhythm_timer(RefireTime=6,StartDisabled=0) → OnTimer maze_rhythm_on Trigger → hazard Enable + maze_rhythm_off Trigger(delay=3) + lamp TurnOn → maze_rhythm_off → hazard Disable + lamp TurnOff`。

### 4.3 VMF / BSP / NAV 静态审计

- VMF（`logs\vmf_audit_maze_r689.json`）：三图 `func_brush` 分别 5/4/9 个，`solid` 无效键 0，`solidity=1` 占比 100%；`trigger_hurt` 分别 5/4/11 个，spawnflags 过滤位非法 0（全部含 Clients 位）。
- BSP（`logs\bsp_audit_maze_r689.json`）：三图 `func_brush` 无效 solid 0、缺 solidity 0；`maze_spikes_*` 目标均为 solidity=1；`trigger_hurt` 过滤位非法 0。
- NAV（`logs\nav_audit_maze_r689.json`，对比 R688 旧 NAV）：

| 地图 | 新区数 | 分量 | 最大分量 | 主连通占比 | 旧区数 | header bsp_size 匹配 |
|---|---:|---:|---:|---:|---:|---|
| maze_c1 | 495 | 5 | 482 | 97.37% | 495 | true |
| maze_c2 | 683 | 7 | 668 | 97.80% | 668 | true |
| maze_c3 | 484 | 8 | 463 | 95.66% | 494 | true |

三图无 checkpoint/属性区位（maze 不使用检查点/属性区），NAV 与 BSP 大小匹配。

## 5. 实机机关探针（最终版，无 Boss 干扰）

### 5.1 探针方法

- 驱动：`D:\L4D2_Work\_r689_work\r689_mechanism_probe.py`（基于 R688 的临时 BSP 注入 `logic_script` + NAV patch，不修改正式 BSP）。
- 每个普通/刀盘伤害体：瞬移到 trigger_hurt 中心上方 z=64、落地后关 god 等 1.8s 读 HP 与 `m_flags`，再复原。
- 节奏地刺：站在触发体内连续 14s 每 0.12s 采样，记录每次扣血时间戳与 HP，掉到 ≤40 回血继续测；统计最大无伤间隔（3s 断电窗）与完整性。
- 刀盘：每 0.5s 读 `GetAngles()` 共 5 样本（2s 窗口），检查 pitch/yaw/roll 三轴是否变化。
- **隔离处理**：探针 READY 后执行 `ent_fire maze_boss_trigger kill`、`ent_fire maze_tank_spawn kill`、`ent_fire maze_witch_spawn kill`，避免瞬移扫过地图 Boss 触发带刷 Tank 干扰扣血采样（地图本身不改）。
- **刀盘判定纠偏**：VScript `GetAngles()` 返回 `Vector(pitch, yaw, roll)`，Z 轴水平旋转表现为 `roll` 变化；旧探针只看 `yaw` 会把实测在转的刀盘误判 0°。最终判定检查三轴最大变化。

### 5.2 最终结果（`logs\mechanism_probe_maze_c{1,2,3}_r689.json`）

| 地图 | hurt 通过 | 节奏掉血次数 | 节奏最大无伤间隔 | resets | 刀盘旋转（0.5s 最大角度变化） | script_errors | console_bad | ok |
|---|---|---|---:|---:|---|---:|---|---|
| maze_c1 | 4/4（均 100→91 等） | 14 | 3.000s | 1 | - | 0 | 0 | **true** |
| maze_c2 | 3/3（均 100→91） | 20 | 3.266s | 1 | - | 0 | 0 | **true** |
| maze_c3 | 10/10（8 普通+2 刀盘 hurt） | 23 | 3.167s | 1 | blade_0 / blade_1：roll 轴 40.01°（80°/s） | 0 | 0 | **true** |

- c1：4 个普通地刺 `maze_hazard_0..3` 全部掉血（0..3 分别 100→91/91/91/88）；节奏 14 次扣血、最大间隔 3.000s。
- c2：3 个普通地刺全部掉血（均 100→91）；节奏 20 次扣血、最大间隔 3.266s；探针日志无 Boss 触发。
- c3：8 个普通地刺 + 2 个 `maze_blade_hurt` 全部掉血（普通均 100→91，另 hazard_6 100→67 连续多拍；blade_hurt 均 100→76）；节奏 23 次扣血、最大间隔 3.167s；两刀盘 5/5 样本 `roll` 每次 +40.01° 旋转通过。
- 三图所有探针恢复的玩家落点 z 均为 0.03125（平地），不再出现站在路障 z=64 / 按钮 z=88 / 楼梯 z=60 的抬升现象。
- 汇总：普通地刺 15（4+3+8）+ 节奏地刺 3 + 刀盘伤害体 2 = **20/20 实机生效**；刀盘 **2/2 实转**；三图 `ok=true`。

### 5.3 修复前后对照

| 项目 | 修复前（R688 canonical 基线） | 修复后（R689） |
|---|---|---|
| 普通地刺 15 个 | c1 hazard_2/3 失效、c3 hazard_2 失效（共 12/15 有效） | 15/15 有效 |
| 节奏地刺 3 个 | c3 仅 1HP 拍且无 3s 断电窗；c2 受 Tank 污染 | 3/3 3s 开/3s 关断电间隔 ≥3.0s |
| 刀盘伤害体 2 个 | 伤害有效（100→76） | 2/2 仍有效 |
| 刀盘旋转 2 个 | 0/2（roll 0° 不动） | 2/2（roll 40.01°/0.5s） |
| 探针 Console 致命错误 | 0 | 0 |

## 6. console 三关复测与实机抓图

- 复测器：`run_console_retest_r689.py`（沿用 R688 流程：临时保管 addons/addonlist、只装新 VPK、逐关启动等加载 + 18s 稳定后读 console、预检无错才抓窗口图、不写游戏 screenshots、结束恢复环境）。
- 结果（`logs\console_retest_r689.json`）：`all_pass=true`，maps=3，residual_process=[]，addons_held=13 / addons_restored=13。
  - maze_c1：load_ok=true，precheck_ok=true，postcheck_ok=true，Missing Hiding Spot=0，Corrupt navigation=0，console_bad_final=[]，抓图 `shots\maze_c1_r689.png`（2,362,416 B）成功。
  - maze_c2：load_ok=true，precheck_ok=true，postcheck_ok=true，Missing Hiding Spot=0，Corrupt navigation=0，console_bad_final=[]，抓图 `shots\maze_c2_r689.png`（2,595,204 B）成功。
  - maze_c3：load_ok=true，precheck_ok=true，postcheck_ok=true，Missing Hiding Spot=0，Corrupt navigation=0，console_bad_final=[]，抓图 `shots\maze_c3_r689.png`（2,444,643 B）成功。
- 目检：主代理已 Read 三张 1280×720 实机截图，均为出生屋正常画面（手枪、急救包、队友 HUD、提示文字正常），无黑屏/空洞/紫黑材质/缺材质纹理。

## 7. VPK 重打与正式包更新

- 脚本：`repack_maze_r689.mjs`（以 R688 正式 maze 包为唯一基线，基线 SHA256 `01d2884611902cb23d22e728a0190b1627aff5904bf684c80f5a2412abc20a54` 校验后备份到 `original\maze_campaign_R688.vpk`）。
- 审计（`logs\repack_maze_vpk_r689.json`）：
  - 旧包 21 条 → 新包 21 条，`added=0`、`issues=[]`、`ok=true`；
  - 替换 6 条：`maps/maze_c1.bsp/.nav`、`maps/maze_c2.bsp/.nav`、`maps/maze_c3.bsp/.nav`，逐条与磁盘产物逐字节一致；
  - 其余 15 条逐字节一致（unchanged_entries_checked=15）；
  - 全部条目 CRC 通过；无缺失材质。
- 新包：100,148,173 B，SHA256 `a89922bf4673bb28748672bf5be7393aacb070565e6a78fbc0aa752eff579711`（旧包 100,222,180 B）。
- 正式包更新（`update_final_packages_r689.py`）：已复制到 `D:\L4D2_Work\final_packages\maze_campaign.vpk` 并核对 SHA 一致；同步 `README.md`（标题更新为 R689 后、第 4 行追加 R689 说明、更新 maze 行）与 `SHA256SUMS.txt`（9 个文件重算）；`logs\final_packages_r689.json` 记录 `all_ok=true`。

## 8. 只读学习线摘要

只读学习线由子代理完成，未改 repo、未编译、未启动游戏；产出已同步到 `reports\r689_study_maze_mechanisms.md`（20,859 B）与 `reports\r689_study_maze_mechanisms_sources.json`（16,678 B），来源为本机 `D:\L4D2_Work\l4d2_src\l4d2_src-main` 源码行级证据。核心结论：

1. `func_rotating`（`game/server/bmodels.cpp`）：`SF_BRUSH_ROTATE_START_ON=1` 仅在 Spawn 后约 0.2s 经 Use/Toggle 启转；`SF_BRUSH_ROTATE_Z_AXIS=4` 才绕竖直 Z 轴（缺省为 Y 轴）；`SF_ROTATING_NOT_SOLID=64` 加 `FSOLID_NOT_SOLID` 且不建 VPhysics；`maxspeed` 未设回退 100°/s。R689 的 `spawnflags=69`（1|4|64）+ `maxspeed=80` 与实测 40.01°/0.5s 完全吻合。
2. `logic_timer`（实际类 `CTimerEntity`，`logicentities.cpp`）：`StartDisabled=0` 时首次 `OnTimer` 不是立刻，而是约 `RefireTime` 秒后；`Enable` 也重新等待完整周期；`RefireTime` 过小（<0.01s）会被钳到 0.01s 形成高频。maze 节奏链 `RefireTime=6` 与实测 3s 开/3s 关断电窗一致。
3. `logic_relay`（`logicrelay.cpp`）：`OnTrigger → 目标输入` 经事件队列异步派发（Delay=0 也排队并受 0.001s 级防连发锁影响）；multi-hop relay 延迟逐跳累加。maze 的 `rhythm_on → rhythm_off(3s)` 时序实测有效。
4. `trigger_hurt`（`triggers.cpp/h`）：常数 `TRIGGER_HURT_PERIOD=0.5s`，`damage` 语义为每秒伤害，每 0.5s 跳结算 `damage*0.5`，进入当帧立即第一跳；`damagecap` 仅在 `damagemodel=1`（DOUBLE_FORGIVENESS）下生效，本 maze 机关使用默认 `damagemodel=0` 故 cap 不参与（这不影响固定伤害地刺的持续扣血，且探针实测扣血与 3s 节奏窗吻合）；`StartDisabled=1` 时移除 `FSOLID_TRIGGER`；启停应用 `Enable`/`Disable` 而非 `Toggle`。
5. 学习线给出的可观察判据（未启转静止、Start ON 约 0.2s 起步、maxspeed 回退 100、`thinkalways=1` 会按帧放大 DPS 等）已与本轮实机探针结果互相印证。

## 9. 残余风险与后续建议

1. 本轮实机探针覆盖机关伤害、节奏与刀盘旋转本身，未重新运行 maze 全图 BOT 走图；机关换位后三图 NAV 已重建且 console 无 Corrupt navigation，但后续可在队列中安排 BOT 走图复核路线体感。
2. 探针为隔离 Boss 干扰在 READY 时处决了 `maze_boss_trigger`、`maze_tank_spawn`、`maze_witch_spawn`，该处理仅存在于临时 probe BSP 的 VScript 注入，不改变正式地图与游戏内正常 Boss 触发。
3. 刀盘视觉刀臂使用 `Not Solid` 无碰撞，伤害由方形 236×236u 的 `trigger_hurt` 负责；玩家视觉上可能被刀臂扫过但未触发伤害边界，或反之，后续如需更精确可考虑多段 hurt 体，但当前 2/2 伤害与旋转验收均满足。
4. 其他战役（city R601 收口、metro 等）尚未在本轮处理，按 QUEUE 后续轮次继续推进。

## 10. 本地提交与隐私

- 拟提交文件：`tool/make_maze_alone.py`、`reports/r689_maze_mechanisms_verification.md`、`reports/r689_maze_mechanisms_verification_stats.json`、学习线报告（如已落盘）。
- 隐私扫描：`privacy_scan_r689.py` 扫描拟提交文件，结果见 `logs\privacy_scan_r689.json`；只本地 commit，不 push。

## 11. 信心指数

**9.2/10**。依据：静态审计 VMF/BSP/NAV 全部通过；三图实机探针 20/20 机关扣血、3/3 节奏断电窗、2/2 刀盘旋转、三图 console 3/3 0 报错并目检抓图；VPK 全条目 CRC 与 15 条未改动条目逐字节一致。扣分项：未做 maze 全图 BOT 走图与长时间运行稳定性复测；学习线摘要以子代理落盘为准。