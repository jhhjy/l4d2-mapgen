# R722 只读学习线：Jockey 骑乘/父节点语义 × cruise R656 安全稳定窗（0.5s）时序测量与验收判据设计

- 产出时间：2027-01-01（UTC+8）
- 性质：**只读研究线**。本轮未启动游戏、未编译、未运行任何自动化脚本、未改动 `repo/autopilot/final_packages` 与 `D:\L4D2_Work\_r721_work`，全部落盘仅写 `D:\L4D2_Work\_r722_study\`（本文件 + `sources.json`）。
- 引文约定：`Sxx` = 证据文件（SHA256 见 `sources.json`），`Qxx` = 行号引文（见 `sources.json`）。`S04` 是 R722 工作线在 `_r722_work` 的在编草案快照（仅只读观测，非本轮依赖）。
- 角色标注：本文“判据/建议”均为**学习线建议**，不是主代理裁定；采纳与否由主代理/工作线按“质量优先”裁定。

---

## 0. 结论摘要（关键发现）

1. **骑乘=真父节点**：Jockey 扑中幸存者后 `OnLeptOnSurvivor` 只登记 `SetJockeyVictim/SetJockeyAttacker` 并起 0.4s 软附着计时（`S05 L14249-14253, L14322-14323`，抛 `jockey_ride` 事件 `L14326-14331`）；0.4s 后 `UpdateLeap` 一次性执行 `SetAbsOrigin(theirOrigin) → SetParent(pVictim) → SetMoveType(MOVETYPE_NONE)`（`S07 L918-926`），此后每 tick 不再重写 Jockey 原点（仅混合阶段 `L906-915` 逐帧写）。`OnRideEnded` 则 `SetParent(NULL) + MOVETYPE_WALK`（`S05 L14389-14393`）。
2. **`GetOrigin` / `SetOrigin` 在父节点态下不对称（核心陷阱）**：`GetOrigin` = `GetAbsOrigin()`（`S08 L2348`）= 父变换 × 局部原点（`S08 L6396-6427`，世界坐标）；`SetOrigin` = `ScriptSetOrigin`（`S09 L1993`）→ `Teleport → TeleportEntity → UTIL_SetOrigin → SetLocalOrigin`（`S08 L5075-5088 / L5007-5010 / S12 L1439-1441 / S08 L6711-6737`），写入的是**局部原点**。因此骑乘中的 Jockey 用 `SetOrigin(tgt − hostOrigin)`（host 朝向归零时）可把其**绝对坐标**精确摆进 0x40 盒内，而宿主仍在守点区；R721 探针 `R721Hold` 已实现该换算（`S03 L115-125`），历史 `HOLD_NOEFF ... parent=1` 行（`S25 L843`）正是这套语义的实机证据。
3. **骑乘 Jockey 的天然 abs 原点 ≈ 宿主原点**（`SetAbsOrigin(theirOrigin)` 后 `SetParent` 会把 local 化为 `parent⁻¹·theirOrigin`，`S08 L1507,1518` + `L6554-6576`）→ 想构造“Jockey 在盒内、幸存者全在盒外”的判别性负例，**必须**用第 2 条的局部坐标写入；这不需要 `z_spawn_const_pos`。
4. **不依赖 `z_spawn_const_pos` 的生成路径存在**：VScript 全局 `ZSpawn({type=5, pos=Vector(...)})`（`ZOMBIE_JOCKEY=5`，`S21 L156-163`；实现 `S13 L482-554`；注册 `S10 L1470`）。Jockey bot 的扑击条件：能力就绪 + 距离 ≤ `z_jockey_leap_range`=200 + 可见（`S16 L30, L240-247`；起跳反应 0.1~0.33s `S17 L42-56`），所以“把 Jockey 生成在宿主 120~180u 同层可见处、不冻结，等它自己跳上来”是可控的。
5. **R721 B 批（Boomer/Hunter/Jockey）失败可归因于 `z_spawn` + 落点被挤占后的重定位与“冻结失效”**：`ZSpawnCore` 在落点 `tr.startsolid || tr.fraction<1.0` 时会把生成点改到“最近 NAV 区随机点”（`S13 L334-346`，common 路径的同型兜底在 `L459-465`），B 批日志显示 Jockey 实际落在 (4362,4920,1020) 并持续游走（`S27 L849-894`），终局 `done_ns_inside_0x40=2/3`、`all_ns_inside_0x40=false`（`S26`）；而单只 Jockey 的 J 批成功（`S28`：`done_ns_inside_0x40=1/1`）。**推测**（非实证）：45u 间距小于玩家 hull 直径导致后生成的特感被重定位；且多特感批次里 `FL_FROZEN + nb_stop 1` 未能压住 Jockey 位移。列为待确认项。
6. **`R720_IsLiveSurvivor` 与引擎真闸口径一致**：脚本口径 = `hp<=0 → false`，否则 `IsSurvivor()`（= `IsOnASurvivorTeam` = `IsASurvivorTeam(GetTeamNumber())`，`S06 L2759-2762`、`S20 L53-56`、绑定 `S05 L377`）；引擎口径 `NoSurvivorInBattlefieldOrFinaleScan` = `IsAlive() && GetTeamNumber()==TEAM_SURVIVOR && lastKnownArea 带 SPAWN_BATTLEFIELD|SPAWN_FINALE`（`S15 L1852-1860`）。Jockey 是 `TEAM_ZOMBIE`，**无论是否骑乘/是否带父节点，`sv=0` 恒成立**（骑乘不改队伍）。
7. **R721 历史日志里已有一次“骑乘 + 盒内 + 两波全过”的意外实证**：`S25 L843` 记录 Jockey `parent=1 parent_pos=1241,1743,483`，`L836/852/857` 显示其 abs 坐标被钉在 (3770,2425,537)（0x40 盒 `[3675,3800]×[2400,2500]`，`S01 L284`，z 容差 24/72，`S01 L170-171`）；同回合 `wave=1 fired hold=1`（`L830`）、`wave=2 fired hold=8`（`L875`）、`DONE hold=16 waves=2`（`L883`）、奖励 `delta=4 PASS`（`L885`）。但该回合：①带 Tank 一起、②无 parent/sv 全程断言、③Jockey hp 从 325 掉到 1（`L873-879`）→ **只能算旁证，需按 §2.5 正式化**。
8. **高优先坑（直接影响 R722 工作线）**：`S04`（`r722_cruise_probe.tmpl.nut`）用裸标识符读 `R656_HOLD / R656_SAFE_SINCE / R656_STATE / 调 R656_CruiseAllOutsideFinale()`（`S04 L138-171`），在 VScript 里**必然全部抛异常**：每个 `logic_script` 实体执行脚本时 `this` = 自己的私有 scope 表（`S08 L7385-7401, L8263-8295` → `S10 L1688-1721` → `S22 L636-639, L852-865`），scope 的 delegate 只是 roottable（`S22 L671-717`、`S23 L342-359`），而 `R656_*` 是用顶层 `<-` 写在 cruise 脚本自己的 scope 表里、不在 roottable。结果 `R722Num` 恒返回 `-999`、`R722State` 恒 `"?"`、`R722Gate` 恒 `-1`。历史实证：R718 报告已记录“探针调 `R656_CruiseAllOutsideFinale()` 因独立作用域返回 -1”（`S34 L44`）。**修复**：`Entities.FindByName(null,"cruise_mech_script").GetScriptScope()`（`S08 L2392` 绑定、`L7340-7343` 实现；实体名见 `S31 L40`、`S32 L1492`）后按表键只读槽位；或完全退回“probe 自己打时间戳 + 解析 console 里 director 的 `StartPanicEvent( 0 )` 行”。
9. **cruise_c3 的 R721 只做了加载冒烟**：`S31` 只有 `script_loaded … r721_fix=1`（L41，**没有 `settle=0.5` 标记**，对比 city `S01 L361` 有）与 `state=IDLE ready=1 … base_reward=0`（L54），**没有任何动态波次/稳定窗实测**；R718 的延迟补发实测（`S35`、`S34 L27`：释放 hold=10.8667 → 第 2 波 hold=14.0，间隔 3.1333s）是在**还没有 0.5s 稳定窗**的版本上做的。→ R722 必须重新测 0.5s 窗 + 3.05s 间隔。
10. **时序测量口径**：`Time()` 是 `gpGlobals->curtime` 浮点（`S10 L454-457`），日志请用 `format("%.3f", t)`；导演真值时间戳在 console 的 `%3.2f: Director::StartPanicEvent( 0 ): Panic event started.`（`S15 L1917`），节流拒绝会打 `ERROR: It is too soon to restart a PanicEvent.`（`L1913`，节流窗口 3.0s `L1919`）；`ForcePanicEvent` 输入走 `PANIC_EVENT_GENERIC_ALWAYS_ALLOW` 跳过 90s 冷却（`S14 L8220-8222` → `S15 L2029-2033`）。**验收要用 director 行数=2 且 too_soon=0，不能只信脚本自己的 `R656_WAVES`**（脚本自增后不等回执，R718 已知边界 `S34 L16, L41`）。
11. **期望时序窗（推导见 §3.2）**：释放时刻 `t_rel` → 第一波 `t_w1`：`t_w1−t_rel ≥ 0.50`（硬下界），典型 0.60~0.85，sanity 上界 1.05；两波间隔 `t_w2−t_w1 ∈ [3.05, 3.25]`（R718 实测 3.1333 与 0.15s think 量化吻合）；`RELEASE_AT≈8.6s` 时预期 hold：第 1 波 ≈9.1~9.6、第 2 波 ≈12.3~12.8、DONE ≈16.0~16.1（不进 `r656WaitWave2` 顺延分支）。
12. **ACTIVE/RESET 清 `R656_SAFE_SINCE` 在 console 上不可判别**（因为 hold≥1.0 > 0.5s，清与不清第 1 波都落在 hold≈1.0）；只能用 scope 直读（`sc.R656_SAFE_SINCE == -1.0`）或接受“静态审定 + 状态行 `state=RESET`/`state=ACTIVE` 存在”作为弱判据。

**信心指数：8.5 / 10**（分项：源码语义 9.5；作用域隔离结论 9.5；R721 日志归因 8；R722 判据可落地性 8.5；时序数值区间 7.5——尚未实机回放校准）。

---

## 1. 证据与方法

- 源码：本机 `D:\L4D2_Work\l4d2_src\l4d2_src-main`（Source 2013/L4D2 泄漏树）：`terrorplayer.cpp/.h`、`terrorplayerthinks.cpp`、`baseentity.cpp/.h`、`vscript_server.cpp/.h`、`vsquirrel3.cpp`、`init.nut`、`ivscript.h`、`util.cpp`、`zombiemanager.cpp`、`director.cpp`、`director_scriptedevents.cpp`、`jockeyattack.cpp`、`jockeyleap.cpp`、`basecombatcharacter.cpp`、`player.cpp`、`terrorshared.cpp/.h`。
- 脚本：`D:\L4D2_Work\_r721_work\candidate_scripts\city_gameplay.nut`（S01，22512 B，SHA256 `2ea5fe47…f4e2`，与 R721 收口报告一致）、`cruise_gameplay_mech.nut`（S02，19256 B，`83099cd4…cdec8`）、`r721_city_probe.tmpl.nut`（S03）。
- 日志：`_r721_work\logs\` 下 `console_before_city_specials7_J_r721.log`（S25，骑乘旁证）、`city_specials7_B_probe_r721.json`（S26）+ `_console.log`（S27）、`city_specials7_J_probe_r721.json`（S28）、`city_danger_suppress_probe_r721.json`（S29）、`city_zone_filter_probe_r721.json`（S30）、`console_cruise_c3_r721.log`（S31）。
- 报告：`repo\reports\r718_cruise_finale_guard_scope.md`（S34，作用域 -1 实证 + 3.1333s 实测）、`r721_guard_residuals_closure.md`（S35）。
- 草案：`D:\L4D2_Work\_r722_work\r722_cruise_probe.tmpl.nut`（S04，快照 SHA256 `be5b59fc…5562`，观测时未变）。
- 所有文件的 SHA256、行号引文原文集中在 `sources.json`（`files[]` / `quotes[]`）。

---

## 2. 主题一：Jockey 骑乘/扑击源码语义 与 `R720_IsLiveSurvivor` 口径

### 2.1 骑乘生命周期（时间轴）

| 阶段 | 发生什么 | 源码 |
|---|---|---|
| 决策扑击 | 能力就绪 且 `IsRangeLessThan(m_victim, 200)` 且 可见 → `SuspendFor(new JockeyLeap)` | `S16 L240-248`（`z_jockey_leap_range`=200，`S16 L30`） |
| 起跳反应 | Normal 难度 `m_leapTimer` 0.1~0.33s | `S17 L42-56` |
| 扑中 | `OnLeptOnSurvivor(pVictim)`：拒绝 pounce/pummel 受害者；`SetJockeyVictim(pVictim)`、`pVictim->SetJockeyAttacker(this)`；`m_fSpecialAttachTime=0.4f`、`m_specialAttachTimer.Start(0.4f)`；发 `jockey_ride` 事件（userid=骑手，victim=受害者） | `S05 L14213-14253, L14322-14332` |
| 0.4s 软附着 | `UpdateLeap` 每 tick `SetAbsOrigin(插值)`，无父节点 | `S07 L906-915` |
| 牢固附着（一次性） | `SetAbsOrigin(pVictim->GetAbsOrigin())` → `SetParent(pVictim)` → `SetMoveType(MOVETYPE_NONE)`（置 `m_bSpecialFirmAttach=true`） | `S07 L918-926` |
| 骑乘中 | 仅受害者一侧 `IsJockeyVictim() → SetMoveType(MOVETYPE_WALK)`；骑手侧不再写原点（只有 stagger/damage 逻辑） | `S07 L887-890`、`L929+` |
| 结束 | 受害者 `IsIncapacitated()`、被推/被救、或骑手死亡/超时 → `OnRideEnded`：`jockey_ride_end` 事件、`SetJockeyVictim(NULL)`、`SetParent(NULL)`、`SetMoveType(MOVETYPE_WALK)` | `S07 L896-900`、`S05 L14344-14393` |
| 状态恢复路径 | `CopyFrom`（快照/转场恢复）也按 `m_jockeyAttacker->SetJockeyVictim(player); SetAbsOrigin(...); SetParent(player)` 复原 | `S05 L3313-3322` |

要点：协议字段 `IsJockeyAttacker()=GetJockeyVictim()!=NULL`（骑手）、`IsJockeyVictim()=GetJockeyAttacker()!=NULL`（受害者）。VScript 没有 `IsJockey`/队伍接口，能直接观测的只有：`GetMoveParent()`（进入父节点态=已牢固附着）、`GetOrigin()`、`IsSurvivor()`、`GetHealth()`。

### 2.2 关键 API 在“父节点态”的语义对照

| VScript API | 绑定/实现 | 父节点态行为 |
|---|---|---|
| `p.GetMoveParent()` | `DEFINE_SCRIPTFUNC_NAMED( ScriptGetMoveParent, "GetMoveParent", … )`（`S08 L2381`）；`ScriptGetMoveParent(){ return ToHScript(GetMoveParent()); }`（`S08 L7347-7350`） | 骑乘后返回宿主（CTerrorPlayer 也是 player 类）；未附着返回 null |
| `p.GetOrigin()` | `DEFINE_SCRIPTFUNC_NAMED( GetAbsOrigin, "GetOrigin", "" )`（`S08 L2348`） | 取 `m_vecAbsOrigin` = 父世界变换 × 局部原点（`S08 L6396-6427`），是**世界坐标**，随父移动 |
| `p.SetOrigin(v)` | `DEFINE_SCRIPTFUNC_NAMED( ScriptSetOrigin, "SetOrigin", "" )`（`S08 L2349`）；`ScriptSetOrigin(v){ Teleport(&v,NULL,NULL); }`（`S09 L1993`）→ `Teleport`（`S08 L5075-5088`）→ `TeleportEntity` 自己分支 `UTIL_SetOrigin(pTeleport,*newPosition)`（`S08 L5007-5010`）→ `SetLocalOrigin`（`S12 L1439-1441`、`S08 L6711-6737`） | 写入 `m_vecOrigin`（**局部原点**）；父节点下绝对坐标 = 父变换 × v。`SetLocalOrigin` 只标脏（`InvalidatePhysicsRecursive(POSITION_CHANGED)`），绝对坐标在随后一次 `CalcAbsolutePosition` 才刷新（同帧/下一 tick 可见） |
| `p.SetParent(victim)`（C++） | `S08 L1445-1518`：`localOrigin = matrix.WorldToLocal(GetLocalOrigin()); … UTIL_SetOrigin(this, localOrigin)` | Jockey 挂载前刚 `SetAbsOrigin(theirOrigin)`（无父 → 局部=绝对，`S08 L6554-6576`），挂载时 local 化为 `parent⁻¹·theirOrigin` ≈ 0 → **骑乘中 Jockey 的 abs 原点 ≈ 宿主原点** |
| `p.GetScriptScope()` | `DEFINE_SCRIPTFUNC( GetScriptScope, … )`（`S08 L2392`）；实现 `return m_ScriptScope;`（`S08 L7340-7343`） | 访问**别的实体**脚本作用域的唯一公开入口（见 §3.4） |
| 其它可用件 | `GetHealth/SetHealth`（`S08 L2332-2333`）、`SetAngles`（`S08 L2374`）、`IsSurvivor`（`S05 L377`）、`ZSpawn`（`S10 L1470`） | — |

**推论（本轮最重要的几何结论）**：
- 骑乘中（无外部干预）`Jockey.GetOrigin() ≈ Host.GetOrigin()`，二者不可能一个在 0x40 盒内一个在盒外；
- 想在同一场里做出“**非幸存者在盒内、4 名幸存者全在盒外**”的判别性负例，只能让探针在父节点态写局部坐标（合法语义，不是伪造状态：parent、sv、hp 全是真实值），即 `Jockey.SetOrigin(tgt − Host.GetOrigin())`（要求 `Host.SetAngles(0,0,0)`）。

### 2.3 R721 实测复盘（为什么 R721 的 J/B 两批不能当“骑乘验收”）

1. `S03 L115-125`：`R721Hold` 若 `GetMoveParent()!=null` 就写 `tgt - parentOrigin`。注释（L116）说“主机角度已在 READY 归零”，**但 S03 全文件没有 `SetAngles` 调用**（只 `L263 host.SetOrigin(...)`）。⇒ R721 的换算只在“主机实际 yaw≈0”时成立；若宿主朝向被骑乘拖转，会重现 `HOLD_NOEFF`。**R722 必须显式每 tick `host.SetAngles(Vector(0,0,0))`**。
2. `S25 L843`：`HOLD_NOEFF model=…jockey.mdl pos=3612,2854,537 target=3770,2425,537 parent=1 parent_cls=player parent_pos=1241,1743,483` —— 即“骑乘态 parent=1、宿主在守点区 (1241,1743,483)、Jockey 因补偿未对齐而一度在盒外 (3612,2854)”。随后 `L836/852/857-879` 显示 Jockey abs 已被钉到 (3770,2425,537)（盒内），`sv=0`，同回合两波与奖励全过（`L830/875/883/885`），`Empty spawn area` 与 `too soon` 均 0 行。Jockey hp 325→1（`L873-879`）＝**推断**为守点区 3 名 BOT 开枪所致（日志无攻击者字段，非直接证据），说明**骑乘测试必须给 Jockey 回血**，否则骑乘有被击杀打断的风险。
3. `S26/S27`（B 批）：Jockey 落点 (4362,4920,1020) 且持续移动，`done_ns_inside_0x40=2/3`。与 `ZSpawnCore` 的“落点被占则 relink 到最近 NAV 区随机点”（`S13 L334-346`）以及 `R721_DANGER_POS` 间距仅 45u（`S03 L11-18`）吻合（推测，不是日志直接证据）。
4. J 批最终版（`S28`）改成 `z_spawn_const_pos` 后 Jockey 钉在盒内通过，但**那一版 Jockey 是被 `FL_FROZEN` 定住的“不会跳的 Jockey”**，没有进入骑乘/父节点态——所以“骑乘态 sv=0 不被误计”仍未正式验收。

### 2.4 `R720_IsLiveSurvivor` 与引擎真闸的口径对照

| 对象 | `IsSurvivor()`（脚本） | `R720_IsLiveSurvivor` | 引擎 `NoSurvivorInBattlefieldOrFinaleScan`（`S15 L1852-1860`） |
|---|---|---|---|
| 存活幸存者 | true | true（hp>0） | 计入（IsAlive && TEAM_SURVIVOR） |
| 倒地幸存者 | true | true（hp>0，通常=1） | 计入（IsAlive 仍为真） |
| 已死幸存者 | true（团队不变，`S20 L53-56`） | **false**（`hp<=0` 先挡，`S01 L94`） | 不计（`IsAlive()==false`） |
| Jockey / 任意特感 / Tank | **false**（TEAM_ZOMBIE） | false | 不计（队伍≠TEAM_SURVIVOR） |
| 骑乘中的 Jockey | **false**（骑乘不改队伍，`S05 L14249-14253`） | false | 不计 |
| 被骑乘的宿主 | true | true | 计入 |

> 结论：脚本口径与引擎口径在“Jockey 是否算幸存者”上无分歧；`R720_IsLiveSurvivor` 对 Jockey 的排除**只可能**来自 `IsSurvivor()==false`（hp=325>0 不会被 hp 分支挡掉），因此判据里要同时记录 `sv=0` 与 `hp>0`，才能证明是“过滤生效”而不是“被 hp 分支顺带排除”。

### 2.5 验收设计：city_c3「Jockey 骑乘宿主」负例（不依赖 `z_spawn_const_pos`）

**目标（判别性）**：在同一回合、同一时刻同时满足——
- 4 名真幸存者全在 0x40 盒外（守点区），`R719_AllSurvivorsOutsideDanger()==true`；
- 1 只**骑乘态、带父节点**的 Jockey，`sv=0`、`hp>0`，其 `GetOrigin()` 落在 0x40 盒内（`S01 L284` 的 `[3675,3800]×[2400,2500]`，z∈[477.031,573.031]）→ 若过滤失效（旧 R719 无过滤/误计），闸必 false → 两波被压（0 波或只有 1 波）；过滤生效则两波照发、奖励照发。
- 全程不使用 `z_spawn_const_pos`。

**布阵与流程（供工作线实现的模板要点）**

| 步骤 | 动作 | 关键约束 / 依据 |
|---|---|---|
| P0 READY | 收集 host+bots；`host.SetAngles(Vector(0,0,0))`；`director_no_specials 0`、`nb_stop 0`（**不要** `FL_FROZEN`、不要 `nb_stop 1`，否则 Jockey 不会扑） | R721 未归零主机角度是遗留缺口（§2.3-1）；leap 需 AI 活动（`S16 L240-247`） |
| P1 PIN（盒外起步） | 4 名幸存者先钉在**守点区之外**的安全点（例如 camp 出生位或 ZONE 外侧的 `camp`），`R722KeepAlive` 每 tick `SetHealth(100)+SetHealthBuffer(99)`；此阶段**不要**进守点区（否则 ACTIVE 立即触发、wave1 在 hold≈1.0s 就发，来不及骑乘） | city ACTIVE/`hold` 计时从进区当 tick 起（`S01 L441-484`）；R721 的 `PIN_OK`=进区（`S03 L263,290`） |
| P2 SPAWN | `ZSpawn({type=5, pos=jockeySpawnPos})`，`jockeySpawnPos` 取 host 同层、水平距 host 120~180u（<200 的 leap 门限 `S16 L30`）、无遮挡的 NAV 点；落点 `startsolid` 会自动重定位（`S13 L334-346`），所以选点要空且与其它实体 ≥64u | 不用 `z_spawn_const_pos`；`ZSpawn` 不走主机视线（对比 `z_spawn` 的 `tr.fraction!=1` 会不生成，`S13 L622-648`） |
| P3 等骑乘 | 每 tick 读 Jockey 的 `GetMoveParent()`、`GetOrigin()`、`IsSurvivor()`、`GetHealth()`；`parent != null && parent == host` 即“牢固附着完成”（`S07 L918-926`）。同时每 tick `jockey.SetHealth(325)`（防 BOT 枪杀打断骑乘，§2.3-2）。超时（建议 45s）未见骑乘 → FAIL-fast（**不要**退回 `z_spawn_const_pos`） | 可选旁证：注册 `jockey_ride` 游戏事件回调记录事件时间（事件抛出点 `S05 L14326-14331`；VScript 侧事件回调收集见 `S10` 的 `CollectGameEventCallbacksInScope` 声明 `S11 L26-32`，具体回调函数命名需工作线按本机 vscripts 约定确认） |
| P4 入区 + 盒内定位（同一 tick，mount 成立后首个 tick） | ① `host.SetOrigin(ZONE_POS[0])`，bots 依次 `SetOrigin(ZONE_POS[1..3])`（沿用 `S03 L10`）；② `host.SetAngles(Vector(0,0,0))`；③ `local ho=host.GetOrigin(); jockey.SetOrigin(DANGER_POS[0] − ho)`（host yaw=0 时 abs 精确等于 `DANGER_POS[0]`=(3705,2425,537.03)，`S03 L13-18`）；④ 记录 `J_RIDE` 行（parent/sv/hp/pos） | ④ 前先记一条“挂载瞬间 `|jockey.GetOrigin() − host.GetOrigin()| ≤ 24u`”的 `RIDE_COINCIDE` 证据，证明骑乘态 `GetOrigin` 跟随父节点（§2.2） |
| P5 维持（每 tick 直到 DONE） | `host.SetOrigin(ZONE_POS[0])`（容差收紧到 8u，配 `SetVelocity(0)`；骑乘方会拖拽宿主移动，`S07 L887-890`）；`bots[i].SetOrigin(ZONE_POS[i+1])`；`host.SetAngles(0,0,0)`；**重算** `jockey.SetOrigin(DANGER_POS[0] − host.GetOrigin())`（host 原点会随重力/拖拽微动）；`jockey.SetHealth(325)`；`R722KeepAlive(survivors)`；每 1s 打 `POS`（含 parent/sv/hp/pos） | 骑乘中 Jockey 自身 MOVETYPE_NONE 且引擎不再写它原点（`S07 L918-929`），所以局部写入可稳定保持；若宿主原点漂移，重算保证 abs 不漂 |
| P6 结束 | 等脚本自身 `[R696][CITY] state=DONE hold=16 waves=2` + `reward_spawn_requested=1 reward_entities=4 nearby_total=5 result=PASS`；再等 `reward` 行后 ≤1s 收尾 | 判据见下表 |

**判据表（city_c3 Jockey 骑乘负例，全部从 console.log / probe 行判定）**

| 编号 | 判据 | 期望值 | 数据来源 | 失败含义 |
|---|---|---|---|---|
| J1 | 脚本加载标记 | `[R696][CITY] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1 r721_fix=1` | `S01 L361` | 脚本不是 R721 版 |
| J2 | 骑乘成立（probe 证据） | probe `RIDE_OK` 行：`parent=1 parent_cls=player parent_is_host=1 sv=0 hp>0`；且挂载瞬间 `RIDE_COINCIDE` `|dOrigin|≤24u` | `S03` 现有 diag 口径扩展（加 parent/is_host）；`S08 L2381/7347` | 没进入父节点态（Jockey 没跳上/被打断） |
| J3 | 骑乘持续 | 从 `RIDE_OK` 到 `DONE` 的所有 `POS` 行：jockey `parent=1`、`sv=0`、`hp>0` | 同上 | 中途下马/死亡 → 回合作废（需重跑，不算判据失败） |
| J4 | 盒内同时幸存者全在盒外 | 所有 `POS` 行：jockey `|pos − (3705,2425,537.03)| ≤ 5u`；host/bots 均在 `ZONE_POS`（距 `(1241.5,1743.8,499)` ≤22u，z≈483）；即无任何 `sv=1` 落在 0x40 盒 | `S01 L284, L170-171`；`S03 L10-18`；probe 自算 `box` 标记 | 布阵不成立（骑乘塌了/写偏） |
| J5 | 负例核心：两波未被压 | 恰 1 行 `wave=1 fired hold=h1`，`h1∈[0.95, 1.50]`；恰 1 行 `wave=2 fired hold=h2`，`h2∈[7.90, 8.60]` | `S01 L488-504`；参考 `S25 L830/875`（1 / 8） | 只 0 波或 1 波 ⇒ Jockey 被误计/闸失效（正是要抓的 bug） |
| J6 | DONE 对账 | `state=DONE hold=16 waves=2`（hold 容差 16.0~16.3） | `S01 L523`；`S25 L883` | waves≠2 说明第 2 波被吞/延后 |
| J7 | 奖励自证 | `state=DONE reward_spawn_requested=1 reward_entities=4 nearby_total=5 result=PASS` | `S01 L422`；`S25 L885` | 奖励箱/半径异常 |
| J8 | 引擎侧无误触 | 窗口内 `Director::StartPanicEvent( 0 ): Panic event started.` 恰 2 行；`ERROR: It is too soon to restart a PanicEvent.` = 0 行；`Empty spawn area set` = 0 行；`SCRIPT ERROR` = 0 行 | `S15 L1913/1917/1919`；`S13` "Empty spawn area set"（R720/R721 均以 0 行为准） | 波次被判成 crescendo/battlefield 或节流吞波 |
| J9 | 过滤诊断 | `[R720][WARN] survivor_filter_fallback` = 0 行（IsSurvivor 主路径生效） | `S01 L100-104` | IsSurvivor 接口不可用，结论无效 |
| J10 | 反向自证（可选） | probe 在 `RIDE_OK` 后任意 1 tick 打印一条 `GATE_SIM box_non_survivor=1 survivor_in_box=0`（由 probe 自己按 `R721` 同样口径枚举算），证明“当下若误计必压波” | probe 自算 | 无此项则 J5 的判别性只能靠推理 |

**失败模式与处置（提前约定，避免误判）**
- Jockey 不跳（被墙挡/距离 >200/能力冷却）→ P3 超时 45s FAIL-fast，日志标 `RIDE_TIMEOUT`，不算“负例失败”，属探针/布阵问题；可把 spawn 点按 8 个方位各试一次（同层 NAV 点），仍不跳再 FAIL。
- Jockey 被 BOT 打死（R721 已见 hp 325→1，`S25 L873-879`）→ 已用每 tick `SetHealth(325)` 兜底；若仍出现 `parent=0` 提前掉马 → 该回合判 `INVALID_RERUN`。
- 宿主被拖拽出守点区（`R721Hold` 容差 22u 太重）→ 收紧到 8u + `SetVelocity(0)`，并用 `host.SetAngles(0,0,0)` 每 tick 归零视角（防骑乘拖视角破坏 §2.2 的平移换算）。
- 骑乘后 Jockey 的 `SetOrigin` 若被引擎覆写（理论上不会，`S07 L918-929` 牢固附着后不再写原点）→ 观察 J4 是否漂移；若漂移，改用 `R721Hold(jockey, DANGER_POS[0], 22)` 同一换算兜底并记录 `JOCKEY_HOLD_NOEFF` 计数（应 0）。

---

## 3. 主题二：cruise_c3 `R656_SAFE_SETTLE=0.5` 动态测量与判据

### 3.1 相关代码（S02）

| 行 | 内容 |
|---|---|
| L18 | `R656_SAFE_SETTLE <- 0.5;` |
| L29 | `R656_SAFE_SINCE <- -1.0;` |
| L227 | `R656_WAVE_GAP <- 3.05;` |
| L252-263 | `R656_CruiseAllOutsideFinale()`：无 `trigger_finale` 直接 true；遍历 player，`R720_IsLiveSurvivor` 过滤后判 `R656_PointInFinaleBox(GetOrigin())` |
| L230-241 | `R656_PointInFinaleBox(o)`：85 盒，`z∈[b4−24, b5+72]`（`L225-226`） |
| L325 | `local now = Time();`（float curtime，`S10 L454-457`） |
| L374 | ACTIVE 入口：`R656_SAFE_SINCE = -1.0;` |
| L402 | RESET 分支：`R656_SAFE_SINCE = -1.0;` |
| L415-423 | 每 tick：safe→`if (SAFE_SINCE<0) SAFE_SINCE=now`；unsafe→`SAFE_SINCE=-1.0` |
| L424 | `r656Settled = r656SafeNow && SAFE_SINCE >= 0.0 && (now - SAFE_SINCE) >= R656_SAFE_SETTLE;` |
| L425 | `r656GapOk = (now - R656_LAST_WAVE_AT) >= R656_WAVE_GAP;` |
| L426-446 | `if (settled && gapOk)`：`WAVES<1 && HOLD>=1.0` 发第 1 波；`else if WAVES<2 && HOLD>=8.0` 发第 2 波；每次 `LAST_WAVE_AT=now`，`EntFire("director","ForcePanicEvent","",0,null)`，printl `wave=N fired hold=` |
| L453 | 16s 结算前 `r656WaitWave2` 顺延条件 |
| L319 | `script_loaded r718_guard=0x40boxes boxes=85 wave_gap=3.05 r720_survivor=1 r721_fix=1`（**缺 settle 标记**） |
| L381 / L466 | think 间隔 0.15s（IDLE 路径 0.15，末尾 return 0.15） |

引擎侧真值：`ForcePanicEvent` → `OnMapInvokedPanicEvent(…, PANIC_EVENT_GENERIC_ALWAYS_ALLOW)`（`S14 L8220-8222`），跳过 90s 冷却分支（`S15 L2029-2033`）→ `StartPanicEvent(0)`：3.0s 节流未到则打 `ERROR: It is too soon…` 并 return（`L1910-1915`、`L1919`）；放行时打 `%3.2f: … Panic event started.`（`L1917`）并进入 `STAGE_INITIAL_DELAY`（`L1924-1927`）。`IsAnySurvivorInBattlefieldOrFinaleArea` 只看存活幸存者的 `GetLastKnownArea()` 是否带 `SPAWN_BATTLEFIELD|SPAWN_FINALE`（`S15 L1852-1860`）；`lastKnownArea` 在 `CBasePlayer::PreThink` 每 tick 刷新（`S19 L3903, L3964`），并受 `z_last_area_update_tolerance=4.0` 的“移动才重算”监视器影响（`S18 L71, L3392-3410`）。这正是 0.5s 稳定窗要盖住的不确定性来源。

### 3.2 可测时间窗推导（0.15s think 量化）

记 `t_rel` = 探针把压制幸存者挪出 0x40 的 `Time()` 时刻；`t1` = 脚本第一次看到 safe 的 tick 时刻；`T=0.15`。

1. `t1 − t_rel > 0`，且 `t1 − t_rel ≤ T + 真帧滞后`。真帧滞后来自 `SetOrigin→SetLocalOrigin` 只标脏、`GetAbsOrigin` 要等下一次 `CalcAbsolutePosition`（`S08 L6711-6737, L6396-6427`），保守取 `≤ 2T`（0.30s）→ `t1 − t_rel ≤ 0.45`（R718 实测无 settle 版本为同 tick 生效，说明滞后通常 0~1 tick，`S34 L27`）。
2. 第 1 波要求 `now − t1 ≥ 0.50`，下一个 tick 才满足 → `t_w1 − t1 ∈ [0.50, 0.65)`（0.15 网格上典型 0.60）。
3. ⇒ **`t_w1 − t_rel ∈ [0.50, 1.10)`，硬下界 0.50，典型 0.60~0.85，sanity 上界 1.05~1.10**。
4. 第 2 波：`now − t_w1 ≥ 3.05` → `t_w2 − t_w1 ∈ [3.05, 3.20)`；R718 实测 3.1333（`S34 L27/41`）与此一致。director 行 `%3.2f` 舍入 ±0.005 → 判据下界取 3.04（留 0.01），上界 3.30。
5. 若 `RELEASE_AT=8.6`（相对进区）：预期 `h1≈9.1~9.6`、`h2≈12.3~12.8`、`DONE≈16.0~16.1`；不进 `r656WaitWave2`（`h1+3.05 < 16`）。若想覆盖顺延分支（可选 P2）：`RELEASE_AT≈12.6` → `h1≈13.2~13.7`、`h2≈16.3~16.9`，`DONE` 由 `r656WaitWave2` 顺延到第 2 波后（`L451-453`），`DONE` 行 `waves=2`、`hold>16`。
6. 退出条件：`hold ≥ 16` → `state=DONE`（`L451`）；奖励校验 `R656_VERIFY_AT` 后 `state=DONE reward_spawn_requested=1 …`（`L352-360`）。

### 3.3 判据表（settle 模式，cruise_c3）

| 编号 | 判据 | 期望 | 数据源/依据 |
|---|---|---|---|
| G1 | 脚本标记 | `script_loaded r718_guard=0x40boxes boxes=85 wave_gap=3.05 r720_survivor=1 r721_fix=1`（实测 `S31 L41`）；若工作线补了 settle 标记则以新标记为准 | `S02 L319` |
| G2 | 初始 | `state=IDLE ready=1 center=0,0,208 hold=16 base_reward=0`（c3 无既有奖励物） | `S31 L54` |
| G3 | 进区激活 | `state=ACTIVE hold=0 waves=0` 恰 1 行 | `S02 L379` |
| G4 | 压制期（释放前） | 在 `t_rel`（probe `RELEASE` 行 `now=`）之前**没有** `wave=1 fired`；且到 `t_rel` 时 hold ≥ 8（说明 hold 早已过 1.0 与 8.0，仍被闸压住） | `S02 L424-426`；R718 gated 参考 `S34 L27` |
| G5 | 0.5s 稳定窗下界 | `t_w1_dir − t_rel ≥ 0.50`（允许 0.005 舍入：≥0.495） | `S15 L1917` 的 curtime；probe `RELEASE now=` |
| G6 | 稳定窗上界（sanity） | `t_w1_dir − t_rel ≤ 1.10` | §3.2 |
| G7 | 第 1 波 hold | `h1 − h_rel ∈ [0.45, 0.95]`（`h_rel` = RELEASE 行 `hold=` 读数；等价于 `t_w1−t_rel` 的 hold 口径） | probe `RELEASE` 行 + `wave=1 fired hold=` |
| G8 | 两波间隔 | `t_w2_dir − t_w1_dir ∈ [3.04, 3.30]` | `S15 L1917` 两行 curtime 差；`S02 L227/425` |
| G9 | 导演真值 | 窗口内 `Director::StartPanicEvent( 0 ): Panic event started.` 恰 **2** 行；`too soon` 0 行；`Empty spawn area set` 0 行 | `S15 L1913/1917`；`S34 L16/L41` 旧教训 |
| G10 | 感染实证 | `wave=1 infected=n1`、`wave=2 infected=n2` 均 ≥ 20（R718 参考 32/33，`S34 L27-28`） | `S02 L341-350` |
| G11 | DONE/奖励 | `state=DONE hold=16 waves=2`（或顺延变体 hold>16）、`reward_spawn_requested=1 reward_entities=4 nearby_total=4 result=PASS`（c3 base_reward=0，nearby_total 应≥4，以实测为准） | `S02 L359, L463` |
| G12 | 无错 | `SCRIPT ERROR` 0 行；`[R720][WARN] survivor_filter_fallback` 0 行 | `S01 L100-104` |

| 编号 | scope 直读判据（需 §3.4 的修复，能拿到精确数字） | 期望 |
|---|---|---|
| S1 | `sc["R656_SAFE_SETTLE"] == 0.5` | 0.5（弥补 G1 缺标记） |
| S2 | 第 1 波当 tick：`sc["R656_LAST_WAVE_AT"] − sc["R656_SAFE_SINCE"]` | ∈ [0.50, 0.65] |
| S3 | `t_w1 − sc["R656_SAFE_SINCE"]` | ∈ [0.50, 0.65] |
| S4 | 第 2 波当 tick 的 `R656_LAST_WAVE_AT − 上一波 LAST_WAVE_AT` | ∈ [3.05, 3.25] |
| S5 | 释放前 `sc["R656_SAFE_SINCE"] == -1.0` 且 `R656_STATE=="ACTIVE"`、`R656_WAVES==0` | 精确 |

**positive 模式（baseline，全在守点区、Jockey 不参与）**：`state=ACTIVE` → `wave=1 fired hold=h1 (0.95~1.35)` → `wave=2 fired hold=h2 (7.9~8.5)` → `DONE waves=2` → 奖励 delta=4 PASS；`StartPanicEvent(0)` 2 行、`too soon` 0。用以证明“加了 0.5s 窗后正常路径不受影响”。

### 3.4 关键坑：探针跨脚本读 `R656_*` 必失败（对 S04 的直接修正意见）

**源码链（已核实行号）**
1. `CBaseEntity::RunScriptFile(pszScriptFile, bUseRootScope)`：非 world 实体走 `VScriptServerRunScript(pszScriptFile, m_ScriptScope, true)`（`S08 L7385-7401`）；`ValidateScriptScope` 给每个实体 `m_ScriptScope.Init(STRING(m_iszScriptId))` 建私有 scope，失败就打印 `FAILED to create private ScriptScope`（`S08 L8263-8295`、`L7389`）。
2. `VScriptServerRunScript` 最后 `g_pScriptVM->Run(hScript, hScope)`（`S10 L1688-1721`）→ `CSquirrelVM::Run(HSCRIPT,HSCRIPT)` → `ExecuteFunction(…, hScope, …)`（`S22 L636-639`）。
3. `ExecuteFunction` 在 `hScope != null` 时 `sq_pushobject(scope)`（否则 `sq_pushroottable`）（`S22 L852-865`）→ 脚本以 **scope 表为 `this`** 执行 → 顶层 `<-` 写进该 scope 表。
4. `CreateScope` 的 parent 恒为 roottable（`S22 L671-717`）；`VSquirrel_OnCreateScope` 只做 `outer[name] <- {…}; result.setdelegate(outer)`（`S23 L342-359`）→ scope 能沿 delegate 读到 roottable 的全局（`Entities/Time/NetProps/ZSpawn…`），但**看不到另一个 scope 表里的槽**。
5. ⇒ `S04 L138-171` 在 probe 自己的 scope 里裸引用 `R656_HOLD/R656_SAFE_SINCE/R656_LAST_WAVE_AT/R656_WAVES/R656_RESET_COUNT/R656_STATE/R656_CruiseAllOutsideFinale()`，运行时抛 `the index '…' does not exist`，被各自的 `try/catch` 吞掉 → 恒得 `-999` / `"?"` / `-1`。**这不是“接口偶尔不可用”，是 100% 必然**（R718 已实证 `gate_new_at_pin=-1`，`S34 L44`）。

**修正方案（二选一，建议 A+B 同时留）**
- **A. 通过 `GetScriptScope()` 只读访问**（不动正式脚本）：
  ```
  // 顶层（probe 自己的 scope 槽）
  R722_SC <- null;
  function R722BindScope() {
      local e = Entities.FindByName(null, "cruise_mech_script");   // console 已证 debug name（S31 L40；生成器 S32 L1490-1492）
      if (e != null) { try { R722_SC = e.GetScriptScope(); } catch (err) { R722_SC = null; } }
  }
  function R722Num(name) {   // 只读数值槽，缺失返回不同哨兵便于定位
      if (R722_SC == null) return -999.0;
      if (!(name in R722_SC)) return -998.0;
      local v = R722_SC[name];
      return (typeof v == "float" || typeof v == "integer") ? v.tofloat() : -997.0;
  }
  // 若必须调用闸函数：用方法语法保证 this=R722_SC（函数体里才会沿 cruise scope 找 R720_IsLiveSurvivor/R656_PointInFinaleBox）
  // local g = ("R656_CruiseAllOutsideFinale" in R722_SC) ? (R722_SC.R656_CruiseAllOutsideFinale() ? 1 : 0) : -1;
  ```
  依据：`GetScriptScope` 绑定 `S08 L2392`、实现 `L7340-7343`；`FindByName`/调试名见 `S31 L40` 与 `S32 L1490-1492`；同类实体名 `city_mech_script` 见 `S33 L938`。**注意**：探针只读，不写 `R722_SC` 里的任何槽。
- **B. 不依赖跨作用域，全部用 console 真值**：probe 只记录自己的 `Time()`（`format("%.3f", now)`）时刻（`RELEASE/LEAVE_ALL/…`），波次时刻取 director 行 `%3.2f` curtime（`S15 L1917`）。这条路径即使 A 失效也能完成 G4~G11 的全部主判据（只是拿不到 S2~S5 这种精确内部值，也观测不了 RESET 清零）。

**顺带修**：`S04` 的 `R722Log` 里 `now.tostring()` 对 float 可能输出长小数或截断，建议统一 `format("%.3f", now)`；`S04 L318-324` 的 `DONE ok=1` 在超时分支也写 `ok=1`，应区分 `ok=1(verify)` / `ok=0(timed_out)`，否则读日志容易误判（在 `R722Num==-999` 现状下必然走超时分支却打印 `ok=1`）。

### 3.5 ACTIVE / RESET 清零的可观测性

- 代码：ACTIVE 入口 `S02 L374`、unsafe 分支 `L422`、RESET 分支 `L402` 三处 `R656_SAFE_SINCE = -1.0`；`OnPostSpawn L311` 初值 -1。
- console 可判别的部分：`state=RESET reason=left_zone resets=1` 行存在（`L406`）且 `t_reset − t_leave ∈ (6.00, 6.30]`（离开后首 tick 记 `OUTSIDE_SINCE`，`L392-396` 需再 ≥6.0）；`state=RESET` 后 `t_retry` 冷却 8s（`L401`）→ 重进区 `state=ACTIVE` 时间 ≥ `t_reset+8.0−ε`。
- **不可判别**：`SAFE_SINCE` 到底有没有清零——因为 hold≥1.0 > 0.5s，清与不清第 1 波都在 `hold≈1.0` 发出（`S01 L484` 同构；city 的 R721 版也是同样的不可观测性）。所以该点只能用 S5（scope 直读）或静态审计（读脚本行）来验收，不要在动态判据里硬塞。

### 3.6 风险与不确定

1. 0.5s 窗的“下界”依赖 probe `RELEASE` 时刻与脚本 `Time()` 同源（都是 `gpGlobals->curtime`，`S10 L454-457`），跨脚本一致；但 console 行 `%3.2f` 舍入带来 ±0.005。
2. 宿主/队友在 0.15s think 网格上可能刚好跨过 hold 阈值（8.0），`h1/h2` 会有 ±0.15 抖动；判据已留容差。
3. cruise_c1/c2 无 `trigger_finale` → 闸恒 true（`S02 L254`），settle 讨论只对 **c3** 有意义；R722 探针只需跑 c3。
4. `S04` 里的 `R722_STRAY_POS=(1040,0,644)` 落在 `S02 L208` 的盒 `[925,1675]×[-75,75] z[640.031,656.031]`（容差后 z∈[616.031,728.031]）内，判据成立；但需实测该点能站稳（R718 的 gated 模式用过 `(1040,0,644)`，`S34 L27`，可复现）。
5. `R656_CruiseAllOutsideFinale()`/`R720_IsLiveSurvivor` 均在 cruise 脚本 scope 内；A 方案调用时务必用方法语法（让 `this` 落在 cruise scope），否则仍会抛异常（见 §3.4 注释）。

---

## 4. 主题三：结合 R721 材料/候选脚本的只读改进建议（按优先级）

| 优先级 | 建议 | 依据 | 验收方式 |
|---|---|---|---|
| **P0** | R722 cruise 探针不要把 `R656_*` 当本作用域变量读：改用 `GetScriptScope()`（§3.4 A）或退回 console 真值（§3.4 B）；并显式处理 `-999/-998` 哨兵，见哨兵即日志 `SCOPE_READ_FAIL` | `S22 L852-865`、`S23 L342-359`、`S08 L7385-7401`、`S34 L44`；`S04 L138-171` | 探针日志出现真实 hold/safe_since/last_wave（非 -999）或 G 判据全由 director 行完成 |
| **P0** | settle 判据用 `t_w1_dir − t_rel ≥ 0.50` 与 `Δw2−w1 ∈ [3.04,3.30]`，以 `StartPanicEvent( 0 )` 行数=2 + `too soon`=0 为真值，不以脚本 `R656_WAVES` 自证 | `S15 L1913-1919`、`S34 L16/L41` | 判据表 §3.3 |
| **P1** | city_c3 Jockey 骑乘负例：`ZSpawn(type=5)` 替代 `z_spawn_const_pos`；先骑乘后进区；骑乘后每 tick `host.SetAngles(0,0,0)` + `jockey.SetOrigin(DANGER_POS[0]−host.GetOrigin())` + `jockey.SetHealth(325)` | §2.5；`S13 L482-554`；`S09 L1993`；`S07 L918-926`；`S03 L115-125` 缺 `SetAngles`；`S25 L843` 旁证 | J1~J10 |
| **P1** | `R721Hold` 的“主机角度已在 READY 归零”注释与代码不符：要么在 R722 模板每 tick 真的 `host.SetAngles(Vector(0,0,0))`，要么把换算改成按宿主 `GetAngles()` 旋转后再写局部坐标；否则骑乘拖视角会再次产出 `HOLD_NOEFF` | `S03 L115-125`（无 `SetAngles`）、`S25 L843` | `JOCKEY_HOLD_NOEFF` 计数=0；`|jockey.GetOrigin()−target|≤5u` |
| **P1** | 探针每 2s 的 `diag` 增加 `parent（0/1）、parent_is_host、parent_cls` 三字段，避免像 R721 那样只有 `HOLD_NOEFF` 单次行才有 parent 信息 | `S03 L152-155` 只在失败行打 parent | POS 行可直接断言 J2/J3 |
| **P1** | cruise 脚本 `script_loaded` 补 `settle=0.5` 标记（对齐 city `S01 L361`），或至少不 rely 静态审计；否则 console 无法自证 cruise 包已启用 0.5s 窗 | `S02 L319` vs `S01 L361` | G1 |
| **P2** | R721 B 批类“多特感同批”失败复现：把同批特感 spawn 间距放大到 ≥64u（或改 `ZSpawn` 指定点 + 落点 `startsolid` 检测重试），并把“被重定位到远处”写进日志（`pos != requested`）以便归因 | `ZSpawnCore` 落点 hull 检查失败改随机点 `L334-346`；`S26`；`S27 L849-894` | 三只特感终局均在盒内（`done_ns_inside_0x40==done_ns`） |
| **P2** | 若想覆盖 `r656WaitWave2` 顺延路径，加一个 LATE 变体（`RELEASE_AT≈12.6`），验证 `DONE` 行 `hold>16 waves=2` 且 director 2 行 | `S02 L451-453`；R718 旧边界 `S34 L42` | `DONE` 顺延且 `waves=2` |
| **P2** | 时序日志统一 `format("%.3f", now)`，别用 `.tointeger()`/`tostring()` 混用（`S03` 用 `t=(now-t0).tointeger()` 已把精度丢了，driver 只能从 dior 行取真值） | `S10 L454-457`；`S03` | 日志可解析到毫秒 |
| **说明** | 上面所有“改脚本”类条目（如 `script_loaded` 补标记）属 **R722 工作线/主代理裁定**范围；本学习线只提建议，未改任何文件 | — | — |

---

## 5. 信心指数与不确定项

| 结论 | 信心 | 说明 |
|---|---|---|
| Jockey 骑乘=父节点、0.4s 软附着后 `SetParent` + `MOVETYPE_NONE`、`OnRideEnded` 解父 | 9.5/10 | 源码逐行（`S05`/`S07`/`S08`） |
| `GetOrigin`=世界 abs、`SetOrigin`=局部、父节点下不对称 | 9.5/10 | 绑定+实现链完整（`S08/S09/S12/S22`） |
| VScript 每 `logic_script` 私有作用域、裸读 `R656_*` 必抛异常 | 9.5/10 | 源码链 + R718 实证 `S34 L44` |
| R720 过滤对骑乘 Jockey `sv=0`（hp>0 时仅靠 IsSurvivor 排除） | 9/10 | 源码 `S05 L377`、`S20 L53-56`、`S06 L2759-2762`；尚未实机跑骑乘判据 |
| R721 B 批失败的根因（落点被占重定位 + 多特感下冻结失效） | 7/10 | 现象确凿（`S26/S27`），机理为**推断**，未单独复现 |
| §3.2 时序窗数值（[0.50, 1.10)、gap [3.05,3.30]） | 7.5/10 | 由代码阈值 + 0.15s tick + R718 实测 3.1333 推得，待 R722 实机回放校准 |
| city Jockey 骑乘负例可落地（E2E 一次通过） | 8/10 | 布局/时序/回血/朝向都要做对；漏一项会 INVALID/超时（已列失败模式） |
| cruise settle 判据可落地 | 8.5/10 | 修复作用域读后，G 判据全可从 console 判定；S 判据需 A 方案 |

**总体信心指数：8.5 / 10**（仅“R721 B 批根因机理”与“时序数值未实测”两项低于 8 分，已在表内标注；未达 9 分主要因为本轮严格只读、未做实机回放）。

---

## 6. 文件清单

- 本文件：`D:\L4D2_Work\_r722_study\study.md`
- 证据与引文：`D:\L4D2_Work\_r722_study\sources.json`（`files[]`: 35 个文件路径+SHA256+字节数；`quotes[]`: 关键行号引文原文）
