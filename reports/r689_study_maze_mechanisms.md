# R689 只读学习：L4D2 maze 机关实体引擎机制与可观察判据

- 轮次：R689（只读学习线）
- 日期：2026-12-30
- 范围：`func_rotating`、`logic_timer`、`logic_relay`、`trigger_hurt`
- 原则：只读；不修改 repo/autopilot，不编译，不启动游戏。
- 主来源：本机源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main`（L4D2/source 分支）。

## 0. 来源完整性与命名校正

1. **本机源码树内没有找到 `.fgd` 文件**，因此 Hammer 编辑器显示名、spawnflag 文本、KV 默认值提示无法从本机资料核实；本文只以 C++ 源码的数据描述（DATADESC）与实现为准。
2. 任务提示中的 `game/shared/util.h` 实际应为 **`game/server/util.h`**；`func_rotating` 的公共 spawnflag 定义在该文件 522-532 行。
3. 任务提示中的 `CLogicTimer` 在本机源码实际类名为 **`CTimerEntity`**，通过 `LINK_ENTITY_TO_CLASS( logic_timer, CTimerEntity )` 绑定（`game/server/logicentities.cpp:265-308`）。本文按实际类名 `CTimerEntity` 记录。
4. `func_rotating` 的部分 spawnflag 不在 `util.h`，而在 `bmodels.cpp` 本地定义（`SF_BRUSH_ACCDCC=16`、`SF_BRUSH_HURT=32`、`SF_ROTATING_NOT_SOLID=64`，`game/server/bmodels.cpp:19-21`）。

---

## 1. `func_rotating`（`CFuncRotating`）

### 1.1 关键 KeyValue 与 spawnflag

| 名称 | 值/含义 | 源码位置 |
|---|---:|---|
| `SF_BRUSH_ROTATE_START_ON` | `1` | `game/server/util.h:524` |
| `SF_BRUSH_ROTATE_BACKWARDS` | `2` | `game/server/util.h:525` |
| `SF_BRUSH_ROTATE_Z_AXIS` | `4` | `game/server/util.h:526` |
| `SF_BRUSH_ROTATE_X_AXIS` | `8` | `game/server/util.h:527` |
| 默认轴（Y 轴） | 0；未设 Z/X 时走 Y 轴 | `game/server/util.h:523`，`game/server/bmodels.cpp:660-671` |
| `SF_BRUSH_ACCDCC` | `16`；加速/减速开关 | `game/server/bmodels.cpp:19,1157-1196` |
| `SF_BRUSH_HURT` | `32`；按转速伤害触碰者 | `game/server/bmodels.cpp:20,723-726,796-805` |
| `SF_ROTATING_NOT_SOLID` | `64`；加 `FSOLID_NOT_SOLID` | `game/server/bmodels.cpp:21,686-695` |
| `maxspeed` | KV，`m_flMaxSpeed`；未设或为 0 时回退 `100`（度/秒） | `game/server/bmodels.cpp:470,702-709,875` |
| `fanfriction` | KV，`atof(value)/100`；为 0 时回退 `1` | `game/server/bmodels.cpp:594-596,650-655` |
| `solidbsp` | KV，`m_bSolidBsp`；Spawn 末尾为真则 `SetSolid(SOLID_BSP)` | `game/server/bmodels.cpp:476,738-742` |
| `dmg` / `message` | KV，`m_flBlockDamage` / 运行音效 `m_NoiseRunning` | `game/server/bmodels.cpp:471-472` |

### 1.2 默认是否静止、Start ON 的首次启动

- **默认静止**：`Spawn()` 末尾显式 `m_flSpeed = 0`（`game/server/bmodels.cpp:728-731`）。
- **Start ON 位（1）**：不是立即旋转，而是给实体挂 `SUB_CallUseToggle` 并设 `SetNextThink( curtime + 0.2 )`，即约 **0.2 秒后** 再走一次 Use/Toggle 启动（`game/server/bmodels.cpp:712-718`）。
- `RotatingUse` 忽略 `useType`：当前 `m_flSpeed != 0` 则 `SetTargetSpeed(0)`，否则 `SetTargetSpeed(m_flMaxSpeed)`（`game/server/bmodels.cpp:1209-1225`）。
- `Start` 输入直接 `SetTargetSpeed(m_flMaxSpeed)`；`Stop` 设为 0；`SetSpeed` 的值是 **0~1 的比例**，会乘 `m_flMaxSpeed`（`game/server/bmodels.cpp:1243-1260,1287-1291`）。
- 未设 `SF_BRUSH_ACCDCC(16)` 时，`SetTargetSpeed()` 直接 `UpdateSpeed()` 瞬时到达目标速度（`game/server/bmodels.cpp:1154-1161`）；设了 16 才进入加速/减速函数，每 `0.1s` 一步（`GetNextMoveInterval()` 默认 `0.1f`，`game/server/bmodels.cpp:859-866,958-992,1000-1053,1140-1198`）。加速步长 `+0.2*maxspeed*fanfriction`，减速步长 `-0.1*maxspeed*fanfriction`。

### 1.3 Solid / `solidbsp` 行为

- `Spawn()` 先 `SetSolid(SOLID_VPHYSICS)`，随后根据 `SF_ROTATING_NOT_SOLID(64)`：
  - 命中 64：`AddSolidFlags(FSOLID_NOT_SOLID)`，`MOVETYPE_PUSH`；
  - 未命中：`RemoveSolidFlags(FSOLID_NOT_SOLID)`，`MOVETYPE_PUSH`（`game/server/bmodels.cpp:681-695`）。
- `CreateVPhysics()` 仅在非 NOT_SOLID 时 `VPhysicsInitShadow(false,false)`（`game/server/bmodels.cpp:754-761`）。
- 若 `solidbsp` KV 为真，Spawn 末尾再把 Solid 设为 `SOLID_BSP`（`game/server/bmodels.cpp:736-742`）。源码顺序上此步在 `CreateVPhysics()` 之后；若同时写了 `SF_ROTATING_NOT_SOLID(64)` 与 `solidbsp=1`，`FSOLID_NOT_SOLID` 位不会被清掉，实际碰撞语义会互相抵消，机关制作时应避免混用。

### 1.4 速度限幅与方向细节

- `UpdateSpeed()` 始终把速度钳制到 `[-m_flMaxSpeed, +m_flMaxSpeed]`，并把 `m_vecMoveAng * m_flSpeed` 写入局部角速度（`game/server/bmodels.cpp:872-875,951`）。
- `SF_BRUSH_ROTATE_BACKWARDS(2)` 通过把轴向 `m_vecMoveAng` 取反来反向，而非改 `m_flSpeed` 符号（`game/server/bmodels.cpp:673-679`）。
- `InputToggle` 只判断 `m_flSpeed > 0`；若通过 `StartBackward` 或负 `SetSpeed` 使内部 `m_flSpeed` 为负，`Toggle` 不会停机（会继续走反向分支），机关控制应优先用明确的 `Stop`/`StartForward`（`game/server/bmodels.cpp:1243-1250,1276-1281,1318-1328`）。

### 1.5 可观察判据（不发命令、观察即可判断）

1. 未设 START_ON 且未收到 Start 输入：出生 1 秒后角度与角速度不变，`m_flSpeed=0`。
2. 设 START_ON：出生后前约 0.2 秒仍静止，随后开始转动（无 16 时几乎瞬时到 `maxspeed`；有 16 时约 `0.5/fanfriction` 秒爬满，按 0.1 秒步进离散）。
3. `maxspeed` 不填或填 0：观察转速应被限制为 `100 度/秒` 级别，而不是 0 或无限快。
4. 去掉 `FSOLID_NOT_SOLID` 后可见实体阻挡玩家/可碰撞；加 64 后玩家可穿过；仅加 `solidbsp=1` 而不加 64 时是 BSP 实体碰撞。
5. 开启 `SF_BRUSH_HURT(32)` 后触碰伤害按 `当前角速度长度/10` 计算 `DMG_CRUSH`（`game/server/bmodels.cpp:796-805`），不是固定 `dmg` 值；`Blocked()` 才直接使用 `m_flBlockDamage`（`game/server/bmodels.cpp:1335-1338`）。

---

## 2. `logic_timer`（实际类 `CTimerEntity`）

### 2.1 关键字段与 KV

- `StartDisabled` → `m_iDisabled`（整数），`RefireTime` → `m_flRefireTime`（浮点秒）（`game/server/logicentities.cpp:314-315`）。
- 输入：`RefireTime`、`FireTimer`、`Enable`、`Disable`、`Toggle`、`AddToTimer`、`ResetTimer`、`SubtractFromTimer`；输出：`OnTimer`、`OnTimerHigh`、`OnTimerLow`（`game/server/logicentities.cpp:319-337`）。
- `SF_TIMER_UPDOWN = 1`，`LOGIC_TIMER_MIN_INTERVAL = 0.01f`（`game/server/logicentities.cpp:261-262`）。

### 2.2 StartDisabled=0 时首次开火时机

- `Spawn()`：
  - 非随机模式下，若 `RefireTime < 0.01` 会先被钳到 `0.01`（`game/server/logicentities.cpp:348-351`）。
  - 若 `!StartDisabled` 且（`RefireTime > 0` 或 `UseRandomTime` 为真），调用 `Enable()`；否则 `Disable()`（`game/server/logicentities.cpp:353-360`）。
- `Enable()` 设 `m_iDisabled=FALSE` 并 `ResetTimer()`（`game/server/logicentities.cpp:393-397`）；`ResetTimer()` 设置 `SetNextThink( curtime + m_flRefireTime )`（随机模式则先随机取值）（`game/server/logicentities.cpp:376-387`）。
- 因此 **`StartDisabled=0` 时首次 `OnTimer` 在约 `RefireTime` 秒后触发，不是立刻触发**；`RefireTime` 缺省/为 0 会被钳成 `0.01s`，形成极高频定时器，制作机关必须显式给正数周期。
- 触发后 `Think → FireTimer`：先 `FireOutput`，再 `ResetTimer()` 排下一次（`game/server/logicentities.cpp:367-370,427-457`）。周期从实际开火时刻起算，会有不超过一帧的漂移累积。

### 2.3 运行期输入细节

- `Disable` 设 `m_iDisabled=TRUE` 并 `SetNextThink(TICK_NEVER_THINK)`（`game/server/logicentities.cpp:403-407`）。
- `Enable` 重新从 `now + RefireTime` 开始，不会立即开火（`game/server/logicentities.cpp:393-397`）。
- `FireTimer` 输入仅在未禁用时立即触发一次并重置下一次（`game/server/logicentities.cpp:427-457,488-491`）。
- `RefireTime` 输入把新值钳到至少 `0.01`；仅当新值与原值不同才赋值并 `ResetTimer()`（`game/server/logicentities.cpp:499-513`）。
- `AddToTimer`/`SubtractFromTimer` 直接改 `NextThink`；前者要求启用，后者把下界钳到 `curtime`（`game/server/logicentities.cpp:531-562`）。
- `UseRandomTime` 为真时 `ResetTimer` 在 `[LowerRandomBound, UpperRandomBound]` 随机取周期（`game/server/logicentities.cpp:329-331,381-384`）。

### 2.4 可观察判据

1. `StartDisabled=0, RefireTime=2`：出生后约 2s 看到第一次输出，随后约每 2s 一次；期间无第 0 秒突跳。
2. `Disable` 后输出停止；再 `Enable` 后需再过约 `RefireTime` 才恢复首次输出。
3. `RefireTime=0` 且未设随机：输出间隔应接近 0.01s（几乎每帧），用这一点反证默认钳制。
4. `FireTimer` 输入应立即产生一次输出。
5. 设 `SF_TIMER_UPDOWN` 后输出在 `OnTimerHigh`/`OnTimerLow` 间交替（`game/server/logicentities.cpp:434-445`）。

---

## 3. `logic_relay`（`CLogicRelay`）

### 3.1 状态与输入输出

- KV：`StartDisabled` → `m_bDisabled`（`game/server/logicrelay.cpp:31`）。
- 输入：`Enable`、`EnableRefire`（私有，不在 FGD）、`Disable`、`Toggle`、`Trigger`、`CancelPending`；输出：`OnTrigger`、`OnSpawn`（`game/server/logicrelay.cpp:33-43`；`EnableRefire` 私有见 `game/server/logicrelay.h:28`）。
- spawnflag：`SF_REMOVE_ON_FIRE=0x001`，`SF_ALLOW_FAST_RETRIGGER=0x002`（`game/server/logicrelay.cpp:22-23`）。

### 3.2 Trigger 连锁与防连发

- `InputTrigger` 仅当 `!m_bDisabled && !m_bWaitForRefire` 时执行 `m_OnTrigger.FireOutput(inputdata.pActivator, this)`（`game/server/logicrelay.cpp:141-160`）。
- `FireOutput` 不是同步直接调用目标：它遍历所有输出动作，以 `ev->m_flDelay + fDelay` 调用 `g_EventQueue.AddEvent(...)`（`game/server/cbase.cpp:253-278`）；事件进入优先队列，由 `ServiceEvents()` 在 `fireTime <= curtime` 时取出并 `AcceptInput`（`game/server/cbase.cpp:813-882,898-936`）。
- 因此一次 relay 的 `OnTrigger → 目标输入` 是**排队后执行**，即使输出 Delay=0 也要等事件队列服务；多级 relay 链路会逐跳排队并累加各段 Delay。
- 防连发：若未设 `SF_REMOVE_ON_FIRE` 且未设 `SF_ALLOW_FAST_RETRIGGER`，触发后设 `m_bWaitForRefire=true`，并排队 `EnableRefire` 在 `m_OnTrigger.GetMaxDelay() + 0.001` 秒后（`game/server/logicrelay.cpp:147-159`；`GetMaxDelay` 取所有输出 Delay 最大值，见 `game/server/cbase.cpp:215-230`）。
- 设了 `SF_ALLOW_FAST_RETRIGGER(2)` 时不会进入等待锁，可立即再次触发（`game/server/logicrelay.cpp:151-159`）。若同时做成“无延迟自触发 + AllowFastRetrigger”，会在事件队列同帧形成自激事件风暴，maze 机关应避免。
- `Enable`/`Disable`/`Toggle` 只改 `m_bDisabled`（`game/server/logicrelay.cpp:93-135`）。
- `CancelPending` 取消本实体发出的所有排队事件，并清 `m_bWaitForRefire`（`game/server/logicrelay.cpp:111-117`）。
- `OnSpawn`：`Activate()` 看到 `m_OnSpawn` 有动作就 `SetNextThink(curtime + 0.01)`（`game/server/logicrelay.cpp:60-68`），`Think()` 直接发射 `OnSpawn`（不检查 `m_bDisabled`）；若带 `SF_REMOVE_ON_FIRE` 则随后自删除（`game/server/logicrelay.cpp:75-87`）。即 **StartDisabled 不会阻止 OnSpawn 输出**。
- `RemoveOnFire` 在 `Trigger` 输出后 `UTIL_Remove(this)`（`game/server/logicrelay.cpp:147-150`）。

### 3.3 可观察判据

1. `StartDisabled=1` 时外部 `Trigger` 无输出；`Enable` 后下一次 `Trigger` 正常出 `OnTrigger`。
2. 在输出 Delay=1 的配置下，连续快速触发两次：第一次输出正常，第二次在约 `1.001s` 后等待锁解除前被丢弃（未设 flag 2 时）。
3. 设 `SF_ALLOW_FAST_RETRIGGER=2` 后同样连点两次：两次均被接受。
4. 配置 `OnSpawn → 某目标` 且 `StartDisabled=1`：出生约 0.01s 后仍会看到 `OnSpawn` 输出（反直觉点）。
5. 用 relay 输出接目标延迟 0：目标输入在同帧事件队列服务阶段执行，而不是 `Trigger` 函数内同步执行；观察调试历史先后顺序可验证。

---

## 4. `trigger_hurt`（`CTriggerHurt`）

### 4.1 继承的启停语义（`CBaseTrigger`）

- `StartDisabled` 是 `CBaseTrigger` 的 KV，写入 `m_bDisabled`（`game/server/triggers.cpp:104-110`）。`trigger_hurt` 的 `Spawn()` 调用 `BaseClass::Spawn()` 后调用 `InitTrigger()`（`game/server/triggers.cpp:677-681`）。
- `InitTrigger()`：若 `m_bDisabled` 为真则移除 `FSOLID_TRIGGER`，否则添加 `FSOLID_TRIGGER`（`game/server/triggers.cpp:323-349`）。因此 `StartDisabled=1` 时没有触发体积，不会 Touch。
- 输入：`Enable`/`Disable`/`Toggle` 等（`game/server/triggers.cpp:112-119`）：
  - `Enable()`：`m_bDisabled=false`，启用物理碰撞，添加 `FSOLID_TRIGGER` 并 `PhysicsTouchTriggers()`（`game/server/triggers.cpp:207-221`）。
  - `Disable()`：`m_bDisabled=true`，禁用物理碰撞，移除 `FSOLID_TRIGGER` 并 `PhysicsTouchTriggers()`（`game/server/triggers.cpp:255-269`）。
  - `Toggle()` 仅切换 `FSOLID_TRIGGER` 与 `PhysicsTouchTriggers()`，**不修改 `m_bDisabled`**（`game/server/triggers.cpp:544-556`）；对 `trigger_hurt` 不要用 Toggle 作为主控，优先 `Enable`/`Disable`，否则 `NavThink` 等仍按旧 `m_bDisabled` 判断。

### 4.2 伤害频率与数值语义

- 周期常量：`TRIGGER_HURT_PERIOD 0.5f`（`game/server/triggers.cpp:611`）。
- `damage` → `m_flDamage`，`damagecap` → `m_flDamageCap`，`damagetype` → `m_bitsDamageInflict`，`damagemodel`、`nodmgforce`、`damageforce`、`thinkalways` 均为 KV（`game/server/triggers.cpp:621-628`）。
- 头文件明确注释：`m_flDamage` 是 **Damage per second**，`m_flDamageCap` 是 **Maximum damage per second**（`game/server/triggers.h:200-202`）。
- `Spawn()` 默认把 Think 置空并 `TICK_NEVER_THINK`；仅 `DMG_RADIATION` 类型挂 `RadiationThink`（`game/server/triggers.cpp:677-697`）。
- 首次接触：`Touch()` 在无 Think 时挂 `HurtThink` 并 `SetNextThink(curtime)`，即 **进入当帧立即结算第一次**（`game/server/triggers.cpp:914-921`）。
- `HurtThink()` 每轮调用 `HurtAllTouchers(TRIGGER_HURT_PERIOD)`；若本轮伤害到至少 1 个实体，下一次 Think 设为 `curtime + 0.5`（`thinkalways` 为真则 +0）；否则清除 Think（`game/server/triggers.cpp:819-830`）。
- `HurtAllTouchers(dt)`：`fldmg = m_flDamage * dt`，正常 dt=0.5，所以 **每 0.5 秒一跳、每跳伤害 = damage 值的一半**；总 DPS 约等于 `damage` 值（`game/server/triggers.cpp:855-879`）。
- `EndTouch()`：若离开者通过了过滤器但不在 `m_hurtEntities` 中（即上次结算后未受过伤），补一次 `m_flDamage * 0.5`，防止极短擦碰完全无伤（`game/server/triggers.cpp:832-844`）。
- `HurtEntity()`：只对 `m_takedamage` 且通过过滤的实体生效；`damage < 0` 改为 `TakeHealth(-damage)`（治疗）；正伤害构造 `CTakeDamageInfo` 调 `TakeDamage`；对玩家发 `OnHurtPlayer`，非玩家发 `OnHurt`（`game/server/triggers.cpp:770-817`）。
- `m_flDamageCap` 在构造函数默认 **20.0**（`game/server/triggers.h:177-180`）。

### 4.3 `damagecap` 与 `damagemodel` 的精确行为

- `damagecap` **只在 `m_damageModel == DAMAGEMODEL_DOUBLE_FORGIVENESS`（枚举值 1）时使用**；普通模型 `0` 不参与夹紧（`game/server/triggers.h:212-216`，`game/server/triggers.cpp:881-909`）。
- 在 DOUBLE_FORGIVENESS 模型下，`HurtAllTouchers()` 的结算顺序是：
  1. 先用当前 `m_flDamage` 计算本跳 `fldmg = m_flDamage * dt`（dt 通常 0.5）并实际造成伤害（`game/server/triggers.cpp:856-879`）；
  2. 若本跳 `hurtCount > 0`，再执行 `m_flDamage *= 2.0f`，超过 `m_flDamageCap` 则夹到 cap，并把 `m_flDmgResetTime` 设为 `curtime + 3.0`（`game/server/triggers.cpp:881-907`）；
  3. 若本跳 `hurtCount == 0` 且 `curtime > m_flDmgResetTime`，把 `m_flDamage` 重置回 `m_flOriginalDamage`（`game/server/triggers.cpp:883-890`）。
- 关键推论：
  - **翻倍从下一跳才生效**：第 1 跳使用设计者原始 `damage` 的一半；随后每跳翻倍，直到 `m_flDamage` 被 cap 限制，再以 `cap * 0.5` 每跳结算。例：`damage=5, cap=20` → 各跳分别约 `2.5, 5, 10, 10...` HP（每 0.5 秒）。
  - **cap 是每秒上限，不是每跳上限**：默认 cap=20 时，翻倍后的稳态每跳约 10 HP（即 20 DPS）。
  - **首跳不受 cap 预夹紧**：若设计者 `damage` 本身就大于 `cap`，第 1 跳仍按原始值的一半造成伤害，之后才被翻倍并夹到 cap。
  - `m_flOriginalDamage` 在 Spawn 时记录初始值（`game/server/triggers.cpp:683`）；输入 `SetDamage` 直接写 `m_flDamage` 但不更新 `m_flOriginalDamage`（`game/server/triggers.cpp:635`），因此在 DOUBLE_FORGIVENESS 模型下用 `SetDamage` 改的伤害在宽限重置后会被还原成地图初始值。
  - `TRIGGER_HURT_FORGIVE_TIME = 3.0f`（`game/server/triggers.cpp:855`）。
- `thinkalways=1`：`HurtThink` 成功后设 `SetNextThink(curtime + 0.0)`（`game/server/triggers.cpp:828`），但传递给 `HurtAllTouchers` 的 dt 仍是常量 `TRIGGER_HURT_PERIOD=0.5`（`game/server/triggers.cpp:822`）。结果是按帧重复结算“半秒伤害量”，实际 DPS 远高于设计值；maze 常规持续伤害区不要开 `thinkalways`。
- 辐射类型 `DMG_RADIATION` 走 `RadiationThink`：每 0.25s 检查一次，距上次结算 `dt >= 0.5` 才调用 `HurtAllTouchers(dt)`，并按真实经过的 dt 结算（`game/server/triggers.cpp:740-763`）。

### 4.4 可观察判据

1. `StartDisabled=0, damage=10`：玩家站入后当帧立刻掉一次约 5 HP，之后约每 0.5s 掉 5 HP；总 DPS≈10，而不是每跳 10。
2. 快速穿过 `damage=10` 的触发区：若进入后未到下一跳就离开，`EndTouch` 仍补约 5 HP。
3. `StartDisabled=1`：站入无掉血；发 `Enable` 后站入恢复正常节拍；发 `Disable` 后立刻停止碰撞触发。不要用 `Toggle` 判断启停，因为 `Toggle` 只切 `FSOLID_TRIGGER`，不改 `m_bDisabled`。
4. `damagemodel=1, damage=5, damagecap=20`：连续站立观察掉血应呈 `2.5 → 5 → 10 → 10...` 每跳递增，约 2s 后到达 cap 稳态；离开超过 3s 再进，序列重新从 5 开始。
5. `damagemodel=0` 时无论 `damagecap` 填多少，掉血保持每跳 `damage/2`，证明 cap 未启用。
6. `thinkalways=1`：站在区域内掉血频率明显变成每帧级别，可用于反证不要误开该开关。
7. 负 `damage`：站入应回血，且 `OnHurtPlayer`/`OnHurt` 仍会触发（`game/server/triggers.cpp:775-813`）。

### 4.5 通用输入/输出补充

- `trigger_hurt` 继承 `CBaseEntity` 的 `FireUser1..4` → `OnUser1..4` 转发能力（`game/server/baseentity.cpp:7162-7194`），也继承 `CBaseTrigger` 的 `Enable`/`Disable`/`Toggle` 等输入（`game/server/triggers.cpp:112-119`）。实际机关设计中，`trigger_hurt` 自身的常用输出是 `OnHurt`/`OnHurtPlayer`（`game/server/triggers.cpp:638-639`）。

---

## 5. 对 maze 机关落地的直接建议（基于以上源码）

1. `func_rotating`：固定写 `maxspeed`（避免回退 100）；要“延迟启动/可预判”保留 `START_ON=1` 的 0.2s 延迟特性，若需平滑加速再加 `16` 并设置合适 `fanfriction`；实体碰撞默认 `SOLID_VPHYSICS`，不要的非实体扇叶加 `64`，且不要与 `solidbsp=1` 混用。
2. `logic_timer`：`StartDisabled=0` 时必须显式给 `RefireTime`，否则 0.01s 高频；需要可控倒计时用 `Enable` 后等待一个完整 `RefireTime`，不要假设 Enable 立即开火。
3. `logic_relay`：多级 Trigger 连锁有事件队列跳数和延迟累积；默认防连发窗口 = 最大输出 Delay + 0.001s，需要连发时再开 `2`；不要做无延迟自触发 + `2`。
4. `trigger_hurt`：把 `damage` 当“每秒伤害”设计，每 0.5s 结算一半；普通伤害区保持 `damagemodel=0`、不要开 `thinkalways`；仅在需要“越站越疼”的惩罚区用 `damagemodel=1` 并配合 `damagecap`（默认 cap 20 DPS，首跳后生效）。
5. 所有涉及启停的机关：`trigger_hurt` 用 `Enable`/`Disable`；`logic_timer`/`logic_relay` 也用明确 `Enable`/`Disable`，避免 `Toggle` 的边角语义。

---

## 6. 证据与信心

- 本文件所有结论均可追溯到 `R689_来源清单.json` 中列出的本地源码绝对路径与行号区间。
- FGD 在 `D:\L4D2_Work\l4d2_src\l4d2_src-main` 内未找到，因此未声称任何 Hammer 显示文本/默认 UI 值。
- 信心指数：**9/10**（核心机制均有本机源码行级证据；扣 1 分因 FGD/Hammer 默认值与部分字段零初始化行为未能本机验证）。