# R686 只读学习报告：终局 Tank 入环观察探针 & 站台导视可见性/朝向

- 日期：2026-12-29（Asia/Shanghai）
- 学习线声明：本报告只做只读学习。**未启动游戏、未编译、未改地图/脚本、未改 `D:\L4D2_Work\autopilot` 锁与仓库文件**；只读取本机 L4D2 源码/FGD、R685 VMF/BSP、R686 现有探针与工具脚本，只在 `D:\L4D2_Work\_r686_study\` 写本报告与来源 JSON。
- 总体信心：**8.6 / 10**。源码与静态文件证据为 9.5/10；未实机运行，运行时渲染/碰撞/观察窗表现按 7.5–8/10 标注。

## 0. 结论摘要（先看这里）

1. **`Director.IsTankInPlay()` 的语义是“场上存在已进入非 NEUTRAL 唤醒状态的 Tank”，不是“存在 Tank 实体”**。终局里 Tank 一出生就进入 `TankAttack` 并把 arousal 设为 `INTENSE`，所以它通常会立刻变 true；非终局 Tank 在 `TankIdle` 阶段可以是 false。`FINALE_FINAL_BOSS` 是官方双 Tank 终局的第二个 Tank 阶段；**只要 Tank 还活着/仍在 play，Director 就停在 `FINALE_FINAL_BOSS`，不会进入 `FINALE_HORDE_ESCAPE`**。因此“不杀 Tank 观察”与“完整跑完逃生”在同一个 run 里互斥，必须分两轮或接受在 FINAL_BOSS 结束。
2. **Tank 寻路只认部分 NAV 规则**：`NAV_TANK_ONLY` 放行，`NAV_MOB_ONLY` 拒绝，`IsBlocked(TEAM_ZOMBIE)` 拒绝；`InfectedPathCost` 还会拒绝 `NAV_MESH_CROUCH` 区、拒绝高差 > `GetMaxJumpHeight()`（Tank 为 200u）的链接，并对 `NAV_BREAKABLEWALL` 乘 10 成本。`ChasePath` 无有效路径时会退化为 `Approach(victim origin)` 直接朝幸存者走，所以 **“在环带盒内”不等于“在 NAV 上”**，必须分开记录。
3. **当前 R686 Tank 探针把 4 名幸存者全钉在终局屋，Tank 的追击目标是终局屋，不是站台环带**。除非出生点路径恰好穿过环带，否则 Tank 没有理由“入环”。要检验“Tank 踏入环带”，至少要让 1 名存活 bait 位于环带内/对侧，并保持其存活、可见或最近；否则“未入环”结果不可归因于寻路。
4. **P0 静态坑（新发现）：R685 导视实体把 `func_brush` 的 `Solidity` 写成了 `solid "0"`**。`func_brush` 的 key 是 `Solidity`，`1` 才是 Never Solid；源码只在 `m_iSolidity == BRUSHSOLID_NEVER(1)` 时加 `FSOLID_NOT_SOLID`。`solid "0"` 在编译后的 BSP 实体块里原样存在，整张 BSP 的 `"Solidity"` 计数为 0；`CBaseEntity::operator new` 用 `calloc` 清零，故 `m_iSolidity` 实际为 0（Toggle），Spawn 时 `SetSolid(SOLID_VPHYSICS)` 且不加 NOT_SOLID → **导视柱/灯带/地贴环当前是实心的**。12×12×150 的导视柱可能真的挡玩家/Tank，并污染 Tank 入环实验。
5. **P1 朝向问题**：两座出口牌都用 `angles "0 180 0"`。按项目既有约定 `exit_sign001.mdl` 薄面法线朝 ±X、yaw 0 朝 +X、90 朝 +Y、180 朝 −X、270 朝 −Y；两座牌在环带南沿左右两端，却都朝 −X。按环带中心 `(4075,2719)` 计算：西牌当前朝向点积 **−0.878（背面）**，东牌 +0.878；建议分别改为约 **28.6° / 151.4°**（朝向环带中心），或若要求统一朝北则 90°（但两侧视角都较斜）。
6. **P1 可见性隐患**：R686 导视柱的 `env_sprite` 没有写 `rendermode`（同图其它 `env_sprite` 用 `rendermode 5`），且 `GlowProxySize "6"` 小于 14×14 灯柱半宽 7u，代理球完全包在灯柱几何内，按 FGD 规则可能被可见性测试剔除；`light` 原点也在灯柱内部。建议 `rendermode 5`、`spawnflags 1`、`GlowProxySize >= 8–10` 或把 sprite/light 移到灯柱表面外。
7. **探针建议口径**：`T0 = IsTankInPlay 0→1 上升沿`（并以 console `Final Tank has spawned` / `FINALE_FINAL_BOSS` 对账，官方 metro 用 `seq==2`）；观察窗 **30s**（25–45s 可调，默认 < 60s 防 60s 无可见自杀），采样 **0.1–0.2s**；判据分开 `in_ring_box` / `on_nav` / `sustained` / `spawn_in_ring`；存活保障用 `z_tank_health 20000`、自杀计时器调大、host `god 1`、bots 每 tick 刷 99 缓冲血；**探针不得对 Tank 调 Kill/TakeDamage/FireKill**。

---

## 1. 主题①：终局 Tank 寻路、仇恨与只读探针

### 1.1 `IsTankInPlay` 与 `FINALE_FINAL_BOSS` 的准确语义（事实）

- VScript 注册：`DEFINE_SCRIPTFUNC( IsTankInPlay, "Returns true if any tanks are aggro on survivors" );`（`director.cpp:584`）。
- 每帧统计 Tank 时，只有 `player->IsAlive() && ( !bot || !bot->GetBodyInterface()->IsArousal( IBody::NEUTRAL ) )` 才 `++m_tankCount`（`director.cpp:3592-3612`）。所以 `IsTankInPlay` 是“活跃/已激怒 Tank”，不是实体存在。
- 终局中 `TankBehavior::InitialContainedAction()` 在 `TheDirector->IsFinale() || ShouldAdvanceOnSurvivors()` 时直接返回 `new TankAttack`（`tankbehavior.cpp:22-35`）；`TankAttack::OnStart()` 立刻 `body->SetArousal( IBody::INTENSE )`（`tankattack.cpp:72-88`）。因此终局 Tank 通常出生后很快 `IsTankInPlay()==true`；非终局 Tank 在 `TankIdle` 时可能为 false，直到被看见/受伤/触发推进。
- 官方终局阶段：`FINALE_HALFTIME_BOSS` ↔ “Halftime Tank has spawned.”（`director_scriptedevents.cpp:1095-1119`）；`FINALE_FINAL_BOSS` 在 `FINALE_HORDE_ATTACK_2` 后生成第二只 Tank，日志 `Finale state = FINALE_FINAL_BOSS` 与 `Final Tank has spawned.`（`director_scriptedevents.cpp:1184-1227`）。
- **关键**：`FINALE_FINAL_BOSS` 只有在 `!IsTankInPlay() && !IsAnySurvivorInCombat()` 且延迟计时结束后才会进入 `FINALE_HORDE_ESCAPE`（`director_scriptedevents.cpp:1230-1256`）。不杀 Tank 的 run 会停在该阶段，这是设计使然，不是探针失败。

### 1.2 寻路与可行走性约束（事实）

- `TankLocomotion::IsAreaTraversable()`：`NAV_TANK_ONLY` 直接 true；`NAV_MOB_ONLY` false；`area->IsBlocked(TEAM_ZOMBIE)` false；其余 true（`tanklocomotion.cpp:45-65`）。
- `InfectedPathCost::operator()` 对 mover 可通行区域继续计算；`deltaZ > m_mover->GetMaxJumpHeight()` 返回 −1（`infected.h:487-493`）；`m_player && area->HasAttributes(NAV_MESH_CROUCH)` 返回 −1（`infected.h:555-560`）；`NAV_BREAKABLEWALL` 成本乘 10（`infected.h:563-567`）；同队密度加成本（`infected.h:580-593`）。
- Tank 最大跳跃高度 `200.0f`（`tanklocomotion.h:35-38`）；`PlayerLocomotion` 基础 step height `18.0f`、run speed `230.0f`（`nextbotplayerlocomotion.h:132-153`）。所以 3u 高的地贴条在脚步高度内，不会像 150u 柱那样直接挡路；但 150u 实心柱是硬障碍。
- `TankAttack::Update()` 追击条件：与 victim 距离 > 30u 或 `!IsPotentiallyTraversable(me->origin, victim->origin)` 时调用 `m_chasePath.Update(me, m_victim, cost)`；若 `!m_chasePath.IsValid()` 则 `m_locomotion->Approach(m_victim->GetAbsOrigin())` 直接朝目标走（`tankattack.cpp:333-372`）。**结论：无 NAV 路径时 Tank 仍可能穿过环带盒，但脚下无 NAV；判据必须拆开“在盒内”和“在 NAV 上”。**

### 1.3 仇恨、目标选择与投石（事实）

- `ChooseVictim()` 每 0.3s 最多重选一次（`bosszombieplayerbot.cpp:243-249`）；优先找最近可见幸存者并忽略救生载具上的人（`:266-277`）；若找不到可见者，会退回 `GetClosestSurvivor(...)` 忽略可见性（“see through walls”，`:279-289`），除非 flags 含 `MUST_SEE_VICTIM`；若所有人倒地/在载具或最近可见者 >500u，且 flags 未忽略倒地，会改为最近倒地者（`:291-309`）。
- 切换目标：当前目标倒地/被控而新目标可动；或新目标近 200u 以上且可见；或新目标可见而当前不可见（`:323-367`）。小炮台（minigun）使用者会被 Tank 优先攻击（`tankattack.cpp:338-344`）。
- 终局中 `TryToThrowRock()` 没有“简单/普通难度前 10s 抑制投石”的等待（`tankattack.cpp:113-125`）；当 victim 可见、距离 > `tank_throw_allow_range`（默认 250）且能力就绪时会投石（`tankattack.cpp:199-212`；ConVar 默认值见 `:30-34`）。投石冷却 `tank_throw_min_interval` 默认 8s（`:33`），期间 Tank 仍会追击。
- **对探针的含义**：bait 若在环带内且可见，Tank 会朝它走；但 250u 外可能先停下投石，再继续追。观察窗要覆盖“投石—再追击”，不能看到 250u 处停下就判失败。

### 1.4 “不杀 Tank”的硬约束与 AI 自杀风险（事实）

- `TankAttack::Update()` 的 failsafe 会在以下情况让 Tank **自杀**（不是探针杀，但结果同样是 Tank 死亡）：stasis 超过 `tank_stasis_time_suicide`（默认 30s）；stuck 超过 `tank_stuck_time_suicide`（默认 10s）且从未见幸存者或超过 `tank_stuck_visibility_tolerance_suicide`（默认 15s）；超过 `tank_visibility_tolerance_suicide`（默认 60s）没见幸存者（`tankattack.cpp:36-42, 257-305`）；`OnMoveToFailure` / `OnStuck` 会启动 stuck 计时（`:388-412`）。
- 若 stuck 但幸存者仍可见（`timeSinceSurvivorsVisible < 5s`），2s 后只会清目标/路径重选，不会自杀（`:275-283`）。
- 所以“不杀 Tank”的探针必须同时防：① 探针自己/清场逻辑误杀；② 幸存者 BOT 把 Tank 打死；③ Tank 因 stuck/无可见 AI 自杀。三者要分别监控（Tank HP、`Tank committing suicide` 日志、`Tank` 实体是否仍有效）。

### 1.5 只读探针设计（建议）

#### 1.5.1 观察对象与阶段门

- 用 `IsTankInPlay()` 的 **0→1 上升沿**作为 `T_AGGRO`，不要用“首次发现 Tank 实体”当 `T_AGGRO`；实体首次出现单独记 `T_SPAWN`。终局中两者差通常很小，但语义上必须分开。
- `FINAL_BOSS` 识别：
  - VScript 侧：`IsFinale()` 后对 `IsTankInPlay()` 上升沿计数 `tank_seq`；官方 metro 双 Tank 终局，`seq==2` 视为 FINAL_BOSS，记录 `TANK_PHASE seq=2`。
  - Driver 侧：以 `console.log` 的 `Director: Finale state = FINALE_FINAL_BOSS` 与 `Director: Final Tank has spawned.` 为权威对账；若 `seq` 与日志不一致，以日志为准并标 `PHASE_MISMATCH`。
  - 排除：`Director.IsFinaleEscapeInProgress()` 为 true、`IsFinaleVehicleReady()` 为 true 时出现的 Tank 不是 FINAL_BOSS 观察对象。
- `IsTankInPlay()` 单独不足以识别 FINAL_BOSS（HALFTIME_BOSS 也是 true）；必须用 `seq==2` 或日志。

#### 1.5.2 观察窗

- 默认 **W = 30s**，从 `T_AGGRO` 起算；可配 25–45s。
- 依据：路径 lead 速度 230u/s（`nextbotplayerlocomotion.h:150-153`），30s 上限约 6900u；metro 终局地图尺度远小于此，正常几秒到十几秒即可到环；留出投石/绕路/被门/柱卡一下的余量。
- 若 Tank failsafe 未禁用，**W 不应超过 60s**；更推荐把自杀计时器调到 999 或 `tank_stuck_failsafe 0`，这样即使 Tank 卡住也能观察满窗，而不是被 AI 自杀截断。
- 早停：Tank 死亡/失效；或 `sustained` 判据已满足且额外确认 1s（避免只是擦边）。不要在窗口结束调用 Kill；非杀 run 的结束方式是由 driver 停止/退出服务端，或探针只打 `TANK_WINDOW_END` 后停更。

#### 1.5.3 判据（建议分开，不要合成一个布尔）

1. `in_ring_box`：Tank 脚点 `GetOrigin()` 位于 `TruckCheck`/环带盒（当前 metro：X 3850..4300，Y 2600..2838，Z −760..−680；与 R686 探针 `R679_RING_MIN/MAX` 一致）。
2. `on_nav`：`NavMesh.GetNavArea(origin, 0) != null`；并记录 `area.GetID()`、`area.GetCenter()`、`area.IsBlocked()`、`area.IsCrouch()`、`area.IsFlat()`。若 `GetNavArea` 为 null，只能记 `off_nav`，不要用 `GetNearestNavArea` 的结果冒充 on_nav。
3. `ring_nav_set`：启动时按 32u 网格在环带盒内采样 `NavMesh.GetNavArea(Vector(x,y,platZ), 0)`，收集 area ID 集合；`area_id in ring_nav_set` 才算“站在环带 NAV 上”。（避免只靠 area 中心在盒内的近似。）
4. `spawn_in_ring`：`T_AGGRO` 后首个样本已在盒内则置 1，并输出 `SPAWN_IN_RING`；**不要把它计为“走入”**。Tank 出生区可能包含 0x40 环带/站台内部，若不排除会产生假阳性。
5. `enter_first`：`!spawn_in_ring && in_ring_box && (now - T0) >= 0.5`，且从首个样本到当前样本的平面位移 > 64u（或路径累计 > 120u）。
6. `enter_sustained`：连续 2 个样本（0.2s 间隔）`in_ring_box` 或累计在盒内 ≥ 0.5s；这是“踏入”的强判据。
7. 输出 `ENTER_NAV`（`enter_sustained && on_nav && area in ring_nav_set`）和 `ENTER_OFFNAV`（`enter_sustained && !on_nav`）两种结果；后者是 NAV 空洞/退化证据，不是简单“失败”。
8. `tank_alive_end`：窗口结束时 `e.IsValid() && e.GetHealth() > 0`，且 console.log 无 `Tank committing suicide at`；否则标 `TANK_LOST`，结果作废或降级。

#### 1.5.4 存活保障（Tank 不死）

- **探针不杀**：移除 R686 现有 `R679FireKill(t, "tank")`（`r686_tank_probe.nut.tmpl:787-800`）以及 phase 4 的 `R679FireKill(et, "esctank")`（`:856-860`）；`R679KillSpecials()` 必须继续排除 Tank（现有 `R679IsTankEntity` 已处理 `tank`/`m_zombieClass==8`/高血量，`:446-482`）。
- **防 BOT 打死**：开战前 `SendToConsole("z_tank_health 20000")`（基础 `z_tank_health` 默认 4000，见 `director.cpp:261`；`GetTankHealth()` 会乘难度系数，`:7358-7381`）。20k 足以让 30s 内 BOT 火力打不死；同时 host `god 1`，bots 每 tick `SetHealthBuffer(99)`（现有 R686 已有，`:639-642, 715-719`）。
- **防 AI 自杀**：`SendToConsole("tank_stuck_failsafe 0")`，或保留 failsafe 但把 `tank_stuck_time_suicide 999`、`tank_visibility_tolerance_suicide 999`、`tank_stasis_time_suicide 999`（默认值见 `tankattack.cpp:36-42`）。这会改变 Tank 在卡死时的兜底，但不会改寻路，适合“量它到底能不能走到”的实验。
- **保持幸存者存活**：host `god 1`；bots 每 tick 刷 99 缓冲血；不要在本轮做 `point_hurt` 边界实验；Tank 近身会打断但不应击倒/击杀全部幸存者。
- **监控**：每 0.2s 记 Tank `GetHealth()`；`GetHealth() <= 0` 或 `!IsValid()` 立即 `TANK_LOST`；console.log 搜 `Tank committing suicide` 区分“AI 自杀”与“BOT 击杀”。如果不想解析日志，至少记录 `hp` 从 >0 到 0 的时间与 `IsTankInPlay` 是否掉 0。

#### 1.5.5 让 Tank 真正“有理由入环”：bait 设计（关键）

- 当前 R686 phase 3 把 host 钉在 `R679_FINALE_HOST (4470,3060)`、bots 钉在 `R679_FINALE_BOTS`（`r686_tank_probe.nut.tmpl:714-719`），都在终局屋；Tank 的 `ChasePath` 目标是终局屋，不是环带。**这是当前探针最大的实验设计问题**。
- 建议至少把 1 名存活 bait 放到环带内（例如 `R679_BOARD_HOST (3925,2625,-723.97)`，现有常量在 `r686_tank_probe.nut.tmpl:20`；或环带中心附近 `(4075,2719,-723.97)` 的 NAV 点），其他幸存者可留在终局屋。`ChooseVictim` 会优先最近可见者；若 bait 在环内且可见/最近，Tank 会朝它走，从而真正把“入环”变成仇恨驱动的结果。
- 让 bait 保持 `god 1` / 99 缓冲血；不要让它离开环带，否则 Tank 又改追。若 bait 在环内会承受 Tank 近战，host `god 1` 即可；若是 BOT bait，需要每 tick 刷缓冲血并确认不会倒地。
- 建议同时记录 bait 的 `GetOrigin()` 和 `AreAllSurvivorsInFinaleArea()`；如果环带内点位导致该标志变 false，记录但不硬断言（终局已触发后的行为需以实机为准）。
- 如果不想加 bait，也可以把 4 名幸存者放在环带对侧（Tank 出生侧到幸存者侧必须穿环），但这样会改变终局屋/电台流程，风险更大；优先 1 名 bait 方案。

#### 1.5.6 日志协议（建议，便于 Python 解析）

```text
[R686_RO] TANK_SPAWN seq=1 t=... pos=x,y,z hp=...
[R686_RO] TANK_AGGRO seq=1 t=... isTankInPlay=1 dir={...}
[R686_RO] TANK_SAMPLE seq=1 t=... pos=x,y,z hp=... area=ID on_nav=1 blocked=0 in_ring=0 ring_nav=0 spawn_ring=0
[R686_RO] TANK_ENTER seq=2 t=... first=1 sustained=1 on_nav=1 ring_nav=1 spawn_ring=0
[R686_RO] TANK_WINDOW_END seq=2 t=... alive=1 reach=1 reason=window_elapsed probe_kills_tank=0
```

- `seq` 从 `IsFinale()` 后每个 `IsTankInPlay` 上升沿 +1；官方 metro `seq=2` 是 FINAL_BOSS。
- 所有日志带 `[R686_RO]`，避免与 R686 现有 `[R686_TK]` 混淆；driver 同时 grep `Final Tank has spawned`。
- `probe_kills_tank=0` 由静态审计（代码中无 `Kill`/`TakeDamage`/`R679FireKill` 对 Tank 调用）和运行日志共同声明。

#### 1.5.7 参考伪代码（Squirrel，带中文注释；只示意关键逻辑）

```squirrel
// 只读观察核心：不写地图、不改 NAV、不杀 Tank。
TANK_SEQ <- 0;
prev_tankin <- 0;
T0 <- -1.0;
T_SPAWN <- -1.0;
spawn_in_ring <- -1; // -1=未采样，0/1=首样本是否已在环带盒
prev_in_ring <- 0;
sustained <- 0;
probe_kills_tank <- 0;

// 环带盒（metro_c3；与 R679_RING_MIN/MAX 一致）
RING_MIN <- Vector(3850.0, 2600.0, -760.0);
RING_MAX <- Vector(4300.0, 2838.0, -680.0);

function InRing(o)
{
    // 脚点是否在环带盒内
    return (o.x >= RING_MIN.x && o.x <= RING_MAX.x
        && o.y >= RING_MIN.y && o.y <= RING_MAX.y
        && o.z >= RING_MIN.z && o.z <= RING_MAX.z);
}

function SampleTank(t, now)
{
    // 只读采样：坐标、生命、NAV 区、是否在盒内
    local o = t.GetOrigin();
    local a = null;
    try { a = NavMesh.GetNavArea(o, 0); } catch (e) { a = null; }
    local on_nav = (a != null) ? 1 : 0;
    local aid = -1;
    local blocked = -1;
    if (on_nav)
    {
        try { aid = a.GetID(); } catch (e2) {}
        try { blocked = a.IsBlocked() ? 1 : 0; } catch (e3) {}
    }
    local inr = InRing(o) ? 1 : 0;
    if (spawn_in_ring < 0) spawn_in_ring = inr; // 记录首样本
    // 连续 2 个样本在盒内 → sustained（0.2s 采样）
    if (inr && prev_in_ring) sustained = 1;
    prev_in_ring = inr;
    // ... 输出 TANK_SAMPLE；首次满足 !spawn_in_ring && inr && elapsed>=0.5 输出 TANK_ENTER ...
}

function Think()
{
    local now = Time();
    local tin = Director.IsTankInPlay() ? 1 : 0;
    if (tin == 1 && prev_tankin == 0)
    {
        TANK_SEQ++;
        T0 = now;
        // 终局双 Tank：seq==2 为 FINAL_BOSS；仍建议与 console.log 对账
        Msg("[R686_RO] TANK_AGGRO seq=" + TANK_SEQ + " t=" + now + "\n");
    }
    prev_tankin = tin;
    // ... 只在 TANK_SEQ==2（或日志确认 FINAL_BOSS）时采样；窗口 30s；不调用 Kill/TakeDamage ...
    return 0.1;
}
```

- 真实落地时 `SendToConsole("z_tank_health 20000")`、`tank_stuck_time_suicide 999` 等放在终局启动前/触发后、Tank 生成前；`god 1` 在终局开始后即可开。
- 如果探针只读要求严格到“不写任何 convar/玩家状态”，则只能观察但不能保证 Tank 不被 BOT/自杀带走；建议接受“只读地图/仓库，允许测试态 convar/玩家保护”的折中，并在日志中明确声明。

### 1.6 失败模式表

| 失败模式 | 日志/现象 | 根因 | 处置 |
|---|---|---|---|
| 把 HALFTIME Tank 当 FINAL_BOSS | `seq=1`、`TANK_REACH` 出现在第一只 | 只看 IsTankInPlay，没分阶段 | 用 `seq==2` + console `Final Tank has spawned` 对账 |
| 观察窗包含 pre-aggro 空闲 | `T_SPAWN` 早于 `T0` 很久，位置不动 | 用实体出现而非 IsTankInPlay 上升沿 | `T0` 改为上升沿；记录 `T_SPAWN` |
| Tank 生在环内，误报“走入” | 首个样本 `in_ring=1`，位移≈0 | 0x40 环带/站台区允许 Tank 出生 | 置 `spawn_in_ring=1`，不计 `enter_first` |
| Tank 被 BOT 打死 | HP 掉到 0，`IsTankInPlay` 掉 0，无 suicide 日志 | 默认 `z_tank_health 4000` 不够 | `z_tank_health 20000`，监控 HP，记录击杀来源 |
| Tank AI 自杀 | console `Tank committing suicide at ...` | stuck 10s 无可见 / 60s 无可见 / stasis 30s | 调大三个 suicide 计时器或 `tank_stuck_failsafe 0`；W<60s |
| Tank 一直不动/卡住 | 位置样本重复、area 不变；无 `TANK_ENTER` | 无 NAV 路径（MOB_ONLY/blocked/crouch/高差>200）、门/柱阻挡、NAV 空洞 | 开 `nb_debug BEHAVIOR PATH`（仅诊断时）看 `ChasePath`/stuck；修 NAV；先修实心导视柱 |
| Tank 在 250u 外停下投石 | 位置停滞但 `TryToThrowRock`/投石动画，8s 后再追 | 默认投石距离 250u、冷却 8s | 观察窗覆盖投石周期；不要据此判死；bait 可放远侧 |
| Tank 不朝环带走 | 走向终局屋，轨迹不进环 | 幸存者全在终局屋，bait 缺失 | 放 1 名 bait 在环内/对侧；见 1.5.5 |
| 在盒内但 `GetNavArea` 为 null | `in_ring=1 on_nav=0` | 无有效 NAV，Tank 走 `Approach` 直穿/贴边 | 分开报 `ENTER_OFFNAV`，作为 NAV 缺陷而不是探针失败 |
| 窗口结束仍等待逃生 | 卡在 FINAL_BOSS，vehicle 不 ready | 不杀 Tank 时 Director 不退出 FINAL_BOSS | 非杀 run 不等待逃生；要跑完逃生另开一轮允许击杀 |
| `func_brush` 实心柱干扰 | Tank 在环角被挡/绕行 | `solid "0"` 不是 `Solidity 1`，柱实心 | 先按 2.1 修正为 `"Solidity" "1"` 再重跑 Tank 探针 |

### 1.7 对现有 R686 Tank 探针的具体修改建议

- `r686_tank_probe.nut.tmpl:742-800`：把 `tank_present = tankin_now || tank_cnt>0` 改为以 `IsTankInPlay` 上升沿启动计时；`tank_seen` 增加 `seq` 语义；输出 `TANK_SPAWN` 与 `TANK_AGGRO` 分开。
- `r686_tank_probe.nut.tmpl:787-800`：删除窗口结束的 `R679FireKill(t, "tank")`；只写 `TANK_WINDOW_END`，让 driver 结束/退出。若 driver 需要继续跑后续阶段，则另开一轮“允许击杀”的 run，不要把非杀观察和逃生混在同一轮。
- `r686_tank_probe.nut.tmpl:714-719`：把 1 名 bait 改放到 `R679_BOARD_HOST` 或环带中心 NAV 点；host 有 `god 1`，可优先把 host 作为 bait；bots 留终局屋或也做保护。记录 bait 坐标和 `AreAllSurvivorsInFinaleArea()`。
- `r686_tank_probe.nut.tmpl:765-785`：采样周期 0.4s 可缩到 0.2s；`R679InRing` 外增加 `on_nav`、`area_id`、`area.IsBlocked()`、`ring_nav_set`、`spawn_in_ring`、`sustained` 字段；`TANK_REACH` 拆成 `TANK_ENTER_NAV` / `TANK_ENTER_OFFNAV`。
- `r686_tank_probe.nut.tmpl:461-482`：`R679Tanks` 已兼容 `tank` classname 与 `m_zombieClass==8`，保留；`R679KillSpecials` 继续排除 Tank，避免误杀。
- `r686_tank_probe.nut.tmpl` 顶部增加 convar：`z_tank_health 20000`、`tank_stuck_time_suicide 999`、`tank_visibility_tolerance_suicide 999`、`tank_stasis_time_suicide 999`；`god 1` 已有。

---

## 2. 主题②：导视柱/出口灯箱/地贴环的可见性与朝向检查

### 2.1 `func_brush`：`solid "0"` 是当前最大静态坑（事实 + 影响）

**事实链：**

- L4D2 FGD 的 `func_brush` 关键字段是 `Solidity`，默认 1，选项 `0 Toggle / 1 Never Solid / 2 Always Solid`（`base.fgd:1437-1442`）。
- 源码字段也绑定 `"Solidity"`：`DEFINE_KEYFIELD( m_iSolidity, FIELD_INTEGER, "Solidity" )`（`modelentities.cpp:28`）；枚举 `BRUSHSOLID_TOGGLE=0, NEVER=1, ALWAYS=2`（`modelentities.h:46-48`）。
- `CFuncBrush::Spawn()`：`SetSolid(SOLID_VPHYSICS)`；只有 `m_iSolidity == BRUSHSOLID_NEVER` 才 `AddSolidFlags(FSOLID_NOT_SOLID)`（`modelentities.cpp:41-56`）。`TurnOff()` 才加 `EF_NODRAW` +（非 ALWAYS 时）NOT_SOLID；`TurnOn()` 时若 `m_iSolidity != NEVER` 会重新去掉 NOT_SOLID（`modelentities.cpp:175-204`）。
- `CBaseEntity::operator new` 用 `calloc(1, size)`，**所有字段零初始化**（`baseentity.cpp:3851-3861`）。所以 VMF 缺 `Solidity` 时 `m_iSolidity = 0 (Toggle)`。
- R685 生成器对 `metro_finale_guide_ring / post_w / lamp_w / post_e / lamp_e` 写的是 `solid: "0"`（`coord2map.mjs:8719-8726, 8736-8745`），不是 `Solidity: "1"`。
- R685 的 VMF 实体块确实是 `"solid" "0"`、`"spawnflags" "0"`、`"disableshadows" "1"`（`metro_c3.vmf:233683-233691`；`234130-234160`）。
- 对 R685 编译产物 `metro_c3.bsp` 的实体 lump 做只读检查：`"Solidity"` 全文件计数 **0**；guide ring/posts 的实体键仍是 `"solid" "0"`。也就是说 VBSP 没有替它补 `Solidity`。
- 结论：`m_iSolidity=0`，Spawn 时 `SetSolid(SOLID_VPHYSICS)` 且不加 `FSOLID_NOT_SOLID`，`m_iDisabled=0` 不触发 TurnOff → **这些 `func_brush` 当前是实心的，而不是注释说的“不参与碰撞”**。`solid "0"` 是 `prop_static/prop_dynamic` 的 `Collisions` 键（`base.fgd:5630-5635, 5668-5673`），对 `func_brush` 无效。

**影响（建议按 P0 处理）：**

- 导视柱 12×12×150（西柱 x3836..3848, y2586..2598；东柱 x4302..4314, y2586..2598）是 150u 高的实心柱，位于环带南沿外侧 2u；Tank/玩家贴边时可能被挡、卡、绕行。`TankLocomotion::IsEntityTraversable` 只忽略可破坏物/可推物理道具/脆物，不会忽略 `func_brush`（`tanklocomotion.cpp:72-110`）。
- 地贴环四条 6u 宽、3u 高（z −723.5..−721）的 `func_brush` 也是实心；3u < step height 18u，通常能迈过，但它仍是碰撞体，可能造成脚步/贴边微顿，且与“纯视觉”意图不符。
- **在修正 `Solidity` 之前，Tank 入环探针的结果会被实心导视柱污染**：若 Tank 在环角被挡，不能直接判定“NAV/寻路不行”。

**正确写法（建议）：**

```text
"classname" "func_brush"
"targetname" "metro_finale_guide_post_w"
"Solidity" "1"          // 1 = Never Solid；不是 "solid" "0"
"StartDisabled" "0"     // 不要用 StartDisabled=1 隐藏；TurnOff 会加 EF_NODRAW
"spawnflags" "0"
"disableshadows" "1"
```

- 若还要防 shadow：`vrad_brush_cast_shadows "0"`（默认 0）；不要用 `StartDisabled 1` 当“关碰撞”，那会同时 `EF_NODRAW` 隐藏。
- 若希望“可切换显隐/碰撞”，才用 `Solidity 0`（Toggle）+ `StartDisabled 0`；纯装饰必须 `Solidity 1`。

### 2.2 `prop_dynamic` 出口牌朝向（事实 + 计算）

- `prop_dynamic` 的 `solid "0"` 是正确 key（`base.fgd:5668-5673`；0=Not Solid），当前出口牌用 `solid "0"` 没问题；`disableshadows "1"` 也没问题。
- 项目既有约定：`exit_sign001.mdl` hull 26×17u，薄面法线朝 ±X；`yaw 0` 朝 +X、`90` 朝 +Y、`180` 朝 −X、`270` 朝 −Y（`metro.mjs:188-196`）。该约定也被同文件其它出口牌的 yaw 使用（`:1318-1331`）。
- 当前 R685 两座导视牌：西牌 `(3842,2592,-570)`，东牌 `(4308,2592,-570)`，都是 `angles "0 180 0"`（`metro_c3.vmf:234130-234140`；东牌同构）。法线都是 `(-1,0)`。
- 环带盒 3850..4300 / 2600..2838，中心 `(4075,2719)`。按坐标计算从牌指向环带中心的 yaw：西牌 `atan2(127,233)=28.59°`，东牌 `atan2(127,-233)=151.41°`。

| 牌 | 当前 yaw | 当前法线 | 指向环带中心点积 | 建议 yaw（朝环心） | 建议后点积（环心） |
|---|---:|---|---:|---:|---:|
| 西牌 (3842,2592) | 180° | (−1, 0) | **−0.878（背面）** | **28.6°** | 1.000 |
| 东牌 (4308,2592) | 180° | (−1, 0) | +0.878 | **151.4°** | 1.000 |

- 从 `platform_wide` 机位 `(3925,2625)` 看：西牌建议值点积 0.993，东牌建议值 0.916；当前东牌 0.996 但西牌在相机后方/背面。结论：**两牌都 180° 只适合“统一朝西”的墙牌，不适合环带南沿左右对称的两座柱牌；至少西牌是背面**。
- 如果产品意图是“统一朝北（环内）”，两牌都设 90° 也可读，但从西/东近景看只有 0.2–0.3 点积，几乎侧视；**优先按各自到环心/主观察点计算 yaw**。如果模型实际正面是 −X，则整体 +180°；必须用实拍确认。
- 若还要照顾从南侧进场的人，建议每柱做双面牌（前后各一块，yaw 差 180°）或另加一块朝南；不要用一块牌同时服务南北。

### 2.3 `env_sprite` / `light`（事实 + 影响）

**当前 R685 导视柱的 sprite/light：**

- VMF：`env_sprite` 在 `(3842,2592,-604)`，`model "sprites/glow01.vmt"`，`rendercolor "255 176 64"`，`renderamt "190"`，`scale "3.0"`，`GlowProxySize "6"`；**无 `rendermode`、无 `spawnflags`**（`metro_c3.vmf:234141-234151`）。
- 同图其它 `env_sprite`（如 `metro_keyglow_*`）使用 `rendermode "5"`、`spawnflags "1"`、有 `targetname`（`metro_c3.vmf:228216-228224`）。
- 灯柱 `func_brush` 盒子 `x±7, y±7, z+92..+138`（`coord2map.mjs:8741-8745`）；sprite 在 `x,y,z+120`，即灯柱中心。到 x/y 面距离 **7u**；`GlowProxySize "6"` **小于 7u**，代理球完全在灯柱几何内部。
- `light` 在 `(3842,2592,-600)`，即 `z+124`，也在灯柱内部；`_light "255 176 72 70"`、`_distance "340"`（`metro_c3.vmf:234152-234160`）。

**源码/FGD 依据：**

- `env_sprite` 的 `GlowProxySize` FGD 明确：“Must be larger than the distance from the sprite center to empty space. So if this glow is inside geometry (like a light bulb), set this value to be bigger than the bulb's radius. Any time a sphere of this radius would be visible (poking through any nearby geometry), the glow will be rendered.”（`base.fgd:2376`）。当前 6 < 7，球不“poking through”，有被可见性测试剔除的风险。
- `env_sprite` 的 `Spawn()`：只有“有 targetname 且未设 Start on 位”才 `TurnOff()`，否则 `TurnOn()`（`sprite.cpp:222-230`）。当前 sprite 无 targetname，所以即使无 `spawnflags 1` 也会开；但加 `spawnflags 1` 更明确、避免以后加 name 后突然不亮。
- 透明/发光渲染：VDC 指出 `env_sprite` 只在 Glow/Additive/Additive Fractional Frame/World Space Glow/Alpha Add 等渲染模式下保留透明；默认 Normal 可能不按预期。当前 R685 没写 `rendermode`，建议显式 `rendermode "5"`（Additive，同图既有用法）。
- `env_sprite_oriented` 的 `Spawn()` 会把 yaw +180（`sprite.cpp:883-891`），若以后改用 oriented sprite，不能直接套 `env_sprite` 的 yaw 公式；本方案仍用普通 camera-facing `env_sprite`，不需要 angles。
- `light` 是 omnidirectional；`spawnflags 1` = Initially dark（FGD `light` block），当前未设，正常亮；但原点在实心灯柱内部，建议移到灯柱表面外或上方 4–8u，避免光照被几何遮挡/只漏到一侧。`_light` 70 偏暗，实拍若看不清需提到 100–150 或改 `light_spot`。

**建议改法（二选一）：**

1. 保留 sprite 在灯柱中心：`GlowProxySize "10"`、`rendermode "5"`、`spawnflags "1"`、`HDRColorScale "0.7"`；10 > 7，球会从四面穿出，保证可见性测试能过。
2. 把 sprite 移到灯柱北面外侧 `(p.x, p.y + 9, p.z+120)` 或灯柱顶上方 `(p.x, p.y, p.z+146)`，`GlowProxySize "8"`；同时把 `light` 移到同侧外 4–8u（如 `y+10`）。

- 另外：`func_brush` 灯带材质 `coord2map/neon_tube_amber.vmt` 是 `UnlitGeneric` 自发光（`repo/materials/coord2map/neon_tube_amber.vmt`），所以灯带本体可见性不依赖 `light`；`light` 主要影响周围环境亮度，不要因为“灯带亮”就认为 light 没问题。

### 2.4 观察机位与实拍方法（建议）

现有 `r686_guide_visual_probe.nut` 已有 5 个机位（`gv_views`/`gv_targets`，`:16-30`）并提供 `SetOrigin` 摆位、`GvPoseLog` 记录 origin/yaw/eye angles（`:90-123`），适合做静态目检。建议补强：

1. **机位**：保留现有 5 个（ring_south、ring_north、west_post、east_post、platform_wide）；再加：
   - `approach_south`：在环带南侧外（如 `(4075,2470,-723.97)`，若可站/有 NAV）朝北看两柱，验证南侧进场；
   - `closeup_west/east`：距牌面 80–120u、正对法线，检查文字/灯箱/贴图是否镜像；
   - `ring_corner`：在环带西南/东南角近距离看地贴环与柱脚，检查实心柱阻挡/穿插。
2. **相机眼高**：玩家 `GetOrigin()` 是脚点，眼睛约 +64u；计算瞄准/点积时用 `eye = origin + (0,0,64)`，不要直接拿脚点当相机。现有 `GvPoseLog` 已记录 origin 与真实 eye angles，Python 闭环鼠标瞄准可继续用，但自动判据里要按 eye 计算。
3. **画面设置**：实拍前 `r_drawviewmodel 0`、`cl_drawhud 0`（或 `r_drawvgui 0`）、`cl_crosshairalpha 0`、`developer 0`、`mat_fullbright 0`（保留真实光照/雾）；传送后等 1–2s 让光照/贴图稳定；使用固定 1280×720 或 1920×1080，记录 FOV。
   - 小细节：现有 `GvPoseLog` 的 `west_post/east_post` 目标 z 为 `-615`，而牌中心 origin z 为 `-570`；牌会偏画面中上方，粗看可用，但近景验收建议把目标 z 改到 `-570`（牌中心）或 `-575`，避免牌顶被裁。
4. **朝向自动判据**：对每块牌记录 `GetAngles()` 与 `GetForwardVector()`（或按 `metro.mjs` 约定用 yaw 计算 `normal=(cos yaw, sin yaw)`）；对每个观察机位计算 `dot = normalize(eye - signOrigin) · normal`：
   - 主观察机位要求 `dot >= 0.5`（60° 以内，牌面可读）；
   - 辅助/广角允许 `dot >= 0.25`；
   - 若 `dot <= 0`，直接判“背面/不可读”，不用等人工看图。
5. **遮挡检查**：对牌中心到 eye 做可见性 trace（若 VScript 有 `TraceLine`；否则用截图局部像素/人工复核）；至少检查牌不被灯柱、sprite 或地贴遮挡。
6. **实拍判读**：每种机位抓 2 张（1 张正常、1 张稍偏 10–15° 斜视）；人工看牌面文字是否镜像、灯箱是否可读、sprite 是否成方块/过曝、地贴环是否连续无 z-fighting。

### 2.5 验收清单（建议直接做成静态 gate + 实机 gate）

**A. VMF/BSP 静态 gate（构建后立即跑，不启动游戏）**

- [ ] 所有 `targetname` 以 `metro_finale_guide_` 开头的 `func_brush`：**存在 `"Solidity" "1"`**；不存在 `"Solidity" "0"` / 缺失；不存在 `"StartDisabled" "1"`；`"solid"` 不用于 `func_brush`（若出现 `"solid"` 判 FAIL）。
- [ ] 导视柱/灯带 brush 的 `disableshadows "1"`；`vrad_brush_cast_shadows "0"`（如需）。
- [ ] `prop_dynamic` 出口牌：`model "models/props_urban/exit_sign001.mdl"`；`solid "0"`；无 `StartDisabled "1"`；`angles` yaw 等于按主观察点/环心计算的期望值（误差 ≤2°），西/东不得同向 180（除非是同一墙面）。
- [ ] 若 `exit_sign001.mdl` 正面不是 +X：把期望公式整体 +180°，并在静态 gate 注释中固化，避免以后又反。
- [ ] `env_sprite`：`rendermode "5"`；`spawnflags "1"`（若加 targetname 必须）；`GlowProxySize >= 8`（当前灯柱 14×14 至少 >7，建议 10）；`renderamt` 190±；`scale` 3.0；`model sprites/glow01.vmt`。
- [ ] `light` 原点不在灯柱 solid 盒内（建议在表面外 4–8u）；`_distance 240–340`；`_light` 亮度 ≥100（若实拍偏暗）。
- [ ] 地贴环：4 条 brush 顶面 z 在平台面 +0.5..+3u；`Solidity 1`；材质 `coord2map/neon_tube_amber`（UnlitGeneric）。
- [ ] BSP 实体 lump 复核：`"Solidity"` 在 guide 实体上出现；`metro_finale_guide_*` 的 `func_brush` 不再只有 `"solid" "0"`。

**B. 实机 gate（静态目检/截图）**

- [ ] 5+ 现有/新增机位均出图；每张图无 viewmodel/HUD 遮挡。
- [ ] `ring_south`：南侧地贴环连续、无 z-fighting；`ring_north`：北侧地贴环与列车侧关系清楚。
- [ ] `west_post`：西牌正面文字可读、灯箱/灯带亮、sprite 光晕可见（非方块/不消失）。
- [ ] `east_post`：东牌正面可读、光晕可见。
- [ ] `platform_wide`：官方站位向东看，导视柱/地贴环/列车/出口牌在同一画面中可辨识，无明显遮挡。
- [ ] 新增 `approach_south`：从南侧进场能看见至少一块正面牌；若看不到，追加双面牌或改朝向。
- [ ] 物理检查：玩家从环带走过不被柱/灯带绊住（导视柱应为非实心；地贴环 3u 应可迈过且不卡脚）；如可，记录 `!picker`/碰撞 trace 或实走视频。
- [ ] 与 Tank 探针联动：**先确认导视柱 `Solidity 1` 已生效，再解释 Tank 是否入环**；否则 Tank 结果不可用。

---

## 3. 事实 / 建议 / 信心指数

| 编号 | 结论 | 性质 | 信心 | 依据 |
|---|---|---|---:|---|
| F01 | `IsTankInPlay` = 场上存在非 NEUTRAL 活跃 Tank，不是实体存在 | 事实 | 10 | S01, S24 |
| F02 | 终局 Tank 出生即 `TankAttack`/`INTENSE`；FINAL_BOSS 等 `!IsTankInPlay` 才进 HORDE_ESCAPE | 事实 | 10 | S02, S03, S04 |
| F03 | Tank 可走 TANK_ONLY；拒 MOB_ONLY、TEAM_ZOMBIE block、CROUCH、高差>200；无路径退化为 Approach | 事实 | 10 | S06, S07, S08 |
| F04 | 导视 `func_brush` 写 `solid "0"` 而非 `Solidity "1"`；编译 BSP 无 `Solidity`；calloc 使其为 0/Toggle → 实心 | 事实 | 9.5 | S11, S12, S13, S16, S18, S19 |
| F05 | 两座出口牌 `angles 0 180 0` 同朝 −X；西牌对环心点积 −0.878，东牌 +0.878 | 事实/计算 | 8.5 | S17, S18 |
| F06 | `env_sprite` 缺 `rendermode 5`；`GlowProxySize 6` < 灯柱半宽 7；`light` 在灯柱内 | 事实 | 9 | S14, S16, S18, S28 |
| F07 | 当前 R686 Tank 探针把幸存者全钉终局屋，缺少环内 bait；窗口结束仍 Kill Tank | 事实 | 9 | S20 |
| R01 | Tank 探针应以 `IsTankInPlay` 上升沿为 T0，`seq==2`+console 对账 FINAL_BOSS，窗 30s，采样 0.2s | 建议 | 8.5 | S01-S05, S20 |
| R02 | 探针应放 1 名 host/bot bait 在环带内/对侧，否则 Tank 没有入环动机 | 建议 | 9 | S05, S20 |
| R03 | 存活保障：`z_tank_health 20000`、调大 suicide 计时器、host god、bots 刷缓冲血、不 Kill | 建议 | 8.5 | S03, S20 |
| R04 | 判据拆 `in_ring_box`/`on_nav`/`sustained`/`spawn_in_ring`，输出 ENTER_NAV/ENTER_OFFNAV | 建议 | 9 | S06, S08 |
| R05 | 导视柱/地贴环改 `"Solidity" "1"`；出口牌改 yaw ~29°/151°；sprite 补 `rendermode 5`/proxy 10/移出灯柱；light 移出 | 建议 | 8.5 | F04-F06 |
| R06 | 先修实心导视柱，再重跑 Tank 探针；否则碰撞污染结果 | 建议 | 9 | F04, S06 |

**总体信心：8.6/10**（低于 7 的部分：未实机截图确认 `exit_sign001.mdl` 正面的 ±X 约定与 `env_sprite` 在当前 L4D2 构建的实际渲染模式；这两项需实拍确认，按 7.5/10 处理）。

---

## 4. 来源索引

- [S01] `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\director.cpp:261,584,3592-3612,7358-7381` — `z_tank_health`、`IsTankInPlay`、活跃 Tank 统计。
- [S02] `...\terror\director_scriptedevents.cpp:1079-1119,1184-1205,1220-1256` — HALFTIME/FINAL_BOSS 生成与退出条件。
- [S03] `...\terror\zombieplayerbot\tank\tankbehavior\tankattack.cpp:30-42,72-88,105-125,199-212,257-305,333-372,388-412` — TankAttack 唤醒、投石、自杀、追击。
- [S04] `...\terror\zombieplayerbot\tank\tankbehavior\tankbehavior.cpp:22-35,39-70` — 终局初始 TankAttack、近身攻击。
- [S05] `...\terror\zombieplayerbot\bosszombieplayerbot.cpp:231-370` — ChooseVictim 规则。
- [S06] `...\terror\zombieplayerbot\tank\tanklocomotion.cpp:45-65,72-110` — Tank NAV 可通行与实体可忽略规则。
- [S07] `...\terror\zombieplayerbot\tank\tanklocomotion.h:35-38` — Tank 最大跳跃 200。
- [S08] `...\terror\zombiebot\infected\infected.h:452-565` — InfectedPathCost（CROUCH、高差、BREAKABLEWALL 成本等）。
- [S09] `...\nextbot\player\nextbotplayerlocomotion.h:132-153` — Step 18、Run 230。
- [S10] `...\terror\zombiemanager.cpp:1899-1918,3472-3593` — 终局 Tank 出生区选择与过滤。
- [S11] `...\server\modelentities.cpp:27-28,41-56,175-204` — `func_brush` 的 `Solidity` 键、Spawn、TurnOn/Off。
- [S12] `...\server\modelentities.h:46-48` — BRUSHSOLID 0/1/2。
- [S13] `...\server\baseentity.cpp:3851-3861` — `CBaseEntity::operator new` calloc 清零。
- [S14] `C:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd:1437-1442,2364-2376,5626-5673` — func_brush Solidity、env_sprite、GlowProxySize、prop solid。
- [S15] `...\l4d2_src-main\game\shared\sprite.cpp:222-241,883-891` — env_sprite StartOn、yaw/roll、oriented +180。
- [S16] `D:\L4D2_Work\repo\tool\coord2map.mjs:8719-8766` — R685 导视柱/地贴环/sprite/light 生成代码。
- [S17] `D:\L4D2_Work\repo\tool\lib\metro.mjs:188-199,1318-1331` — exit_sign001 薄面 ±X 与 yaw 约定。
- [S18] `D:\L4D2_Work\_r685_work\out_r685\metro\metro_c3.vmf:233683-233691,234130-234160` — R685 VMF 实体键。
- [S19] `D:\L4D2_Work\_r685_work\out_r685\metro\metro_c3.bsp` 实体 lump（只读解析）— `"Solidity"` 计数 0；guide 实体仍有 `"solid" "0"`。
- [S20] `D:\L4D2_Work\_r686_work\r686_tank_probe.nut.tmpl:20,461-482,714-719,742-800` — 当前 R686 Tank 探针。
- [S21] `D:\L4D2_Work\_r686_work\r686_guide_visual_probe.nut:16-30,90-123` — 当前导视实拍探针。
- [S22] `D:\L4D2_Work\repo\tool\r254_nav_query.nut:11,33` — `NavMesh.GetNavArea` / `GetNavAreasFromBuildPath` 实机用法。
- [S23] `D:\L4D2_Work\repo\tool\r277_navprobe.nut:19-22,50-53` — `GetNavArea`、`GetNearestNavArea`、`IsBlocked/IsCrouch/IsFlat`。
- [S24] https://developer.valvesoftware.com/wiki/Left_4_Dead_2/Script_Functions/en — L4D2 VScript 函数表；`IsTankInPlay` 说明。
- [S25] https://developer.valvesoftware.com/wiki/Func_brush — func_brush Solidity 0/1/2 与 StartDisabled 行为。
- [S26] https://developer.valvesoftware.com/wiki/Env_sprite — env_sprite 始终面向玩家、Start On、GlowProxySize、渲染模式。
- [S27] `D:\L4D2_Work\_r685_work\out_r685\metro\metro_c3.vmf:228216-228224` — 同图既有 env_sprite 的 `rendermode 5` / `spawnflags 1`。
- [S28] `D:\L4D2_Work\repo\materials\coord2map\neon_tube_amber.vmt` — UnlitGeneric 自发光材质。