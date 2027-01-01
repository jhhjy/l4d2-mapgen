# R737 学习记录：L4D2 第三方图机制设计与特感/刷怪平衡规范（含 metro 现状盘点与可测判据）

- 时间：2027-01-01（UTC+8）｜类型：只读学习线（未启动游戏、未编译、未跑 git、未改 `D:\L4D2_Work\repo` 与 `D:\L4D2_Work\autopilot`）
- 全部产出只写 `D:\L4D2_Work\_r737_study\`：`study.md`、`sources.json`、`tools\`（可复跑脚本）、`data\`（扫描与体检结果）、`sub_entity\`、`sub_balance\`（两路网络调研原始笔记与来源）
- 标签约定：**【事实·官方源码】**=本机 `l4d2_src` 源码或官方 VDC 文档；**【事实·官方实测】**=本机扫描官方 c6–c13 32 张 BSP 实体 lump；**【事实·社区】**=社区帖子/配置/攻略；**【推论】**=本调研归纳；**【建议】**=给 metro 的落地建议。数字一律带来源编号（见 `sources.json`）。
- 证据分级：`5`=本机一手（本机源码 / 官方 BSP 实体扫描 / 生成器源码 / 工具产物）；`4`=官方文档或官方源码（网络）；`2`=社区二手；`1`=推论。
- 来源总量：75 条（本机一手 11、官方/官方源码 37、社区 27；可回查 http 53 条），见 `sources.json` 的 `stats`。

---

## 0. 摘要（先给结论）

1. **官方机关实现是「实体 I/O 为主 + VScript 补时序/状态」**【事实·官方源码】：按钮（`func_button.OnPressed`，spawnflag 1024=+USE）、中继/定时/分支/计数（`logic_relay`/`logic_timer`/`logic_case`/`math_counter`）、门（`func_door` 2048 锁定 + 256 +USE）、电梯（`func_elevator.MoveToFloor` + `info_elevator_floor`）、警报/尸潮（`info_director.PanicEvent/ForcePanicEvent`）、终局与搜刮计数（`trigger_finale` + `math_counter`）、奖励（`point_template` + `env_entity_maker`）。见 E01–E29、L03–L08。
2. **导演层有硬节流与硬上限**【事实·官方源码】：`StartPanicEvent` 有 **3.0s 重启节流**（3s 内第二发直接丢弃并打 `ERROR: It is too soon to restart a PanicEvent.`）；普通 `PanicEvent` 另有 **90s 冷却**，`ForcePanicEvent` 绕过 90s 但**不绕过 3s**（L02）。coop 默认：特感重生间隔 45s、common 上限 30、panic 总怪 50、普通尸潮 10–30 只、Tank 离开安全屋 15s 内不刷（L01、V01、E03）。
3. **社区对三方图机关的高频差评**【事实·社区】：堆 Tank/堆特感抬难度、无限尸潮无休息、无预警陷阱一击致死、机关软锁/第二波不刷、缺引导与进度提示（G01–G12、C01–C03、D01–D11）。
4. **官方规范 vs 官方实体统计的张力**：VDC 明确要求 panic/自定义事件配 Instructor 屏幕提示（V03/V04），但官方 32 图实体层只有 **2/32** 使用 `env_instructor_hint`（c6m3 8 个、c13m2 1 个，实测 L10）——提示多由任务文件/脚本承担。因此「屏幕提示」判据在本文只定为 **WARN 级**，不作为 FAIL。
5. **metro 三关（r721 BSP 实测）现有机关**（L09、L11）：`info_director`（targetname=director）✓、三停电梯 1 部 + 6 按钮 ✓、锁钥门 2 组 ✓、毒气 `trigger_hurt` 1 段 ✓、奖励模板链 1 套 ✓、VScript 守点 1 个（16s、第 1/8 秒两波 `ForcePanicEvent`）✓；终端 c3 有 `trigger_finale`（type=0）✓；输出连线无悬空目标 ✓。
6. **metro 最硬缺口（4 项 FAIL，三关一致）**：`weapon_item_spawn=0`、`weapon_spawn=0`、`weapon_melee_spawn=0`、`upgrade_spawn=0`（官方分别 32/32、32/32、32/32、26/32；L10）。即**没有任何随机补给池，全部是固定点武器实体**，直接对应 2026-12-27 用户批评的「其他地图武器/物资分布布置也没到位」。
7. **metro 次硬缺口（7 项 WARN）**：无 `logic_timer`/`logic_case`（无时间/条件分流层）；`logic_relay` 仅 2–4 个（官方中位 8.5）；无 `func_breakable`（官方 29/32）；无 `info_game_event_proxy`（官方 32/32）；无屏幕提示实体；每图 72 个 `info_zombie_spawn`（官方仅 10/32 图使用、最大 58）；实体总数 493–525，低于官方 p25=733（官方中位 1055）。
8. **metro 的 nav 属性现状**：用了 CHECKPOINT(2048)/PLAYER_START(128)/NO_MOBS(8192)/FINALE(64)/RESCUE_VEHICLE(32768)，**未用 BATTLEFIELD(256)/BATTLESTATION(32)**（L06、L09）；官方 32 图中有 7 处 `func_nav_attribute_region` 标 BATTLEFIELD（L10 复核脚本输出）。
9. **可测判据**：已写成 23 条自动体检 `C01–C23`（`tools/check_metro_criteria.mjs`），当前结果：PASS 8 项、WARN 7 项、FAIL 4 项、INFO 1 项（`data/metro_criteria_result.json`）。判据均可对任意新 BSP 复跑。

---

## 1. 机关实现规范（实体 / VScript）

> 依据：E01–E30（VDC 官方文档 + 本机源码核对）、L03–L08（本机源码与生成器）。每条给出「官方组合 → 关键键值/连线 → 坑 → 可测判据」。

### 1.1 按钮 / 开关
- **组合**：`func_button`（变体 `func_rot_button`/`weight_button`/`func_button_timed`/`point_script_use_target`）→ 输出 `OnPressed` → 目标实体输入。**【事实·官方源码】** 源码宏 `SF_BUTTON_USE_ACTIVATES 1024`＝玩家 +USE 触发（L04）；不开此位可能被射击/挤压触发（E24 类源码语义）。未证实存在独立 `prop_button` 类（E / 附录）。
- **坑**：`OnPressed` 是「按下瞬间」，复位时序要配 `OnOut` 或 relay 延时；`point_script_use_target` 的 `OnUseStart` 钩子有已知 Bug，应走 `ConnectOutput("OnUseStarted")`（E11）。
- **可测判据**：每个功能按钮 `spawnflags & 1024`；`OnPressed` 目标存在且可解析；目标输入在源码注册表内（`tools/check_metro_criteria.mjs` C15/C16/C21）。

### 1.2 逻辑中继 / 定时 / 分支 / 计数
- **组合**：`logic_relay`（`Trigger`/`Enable`/`Disable`/`CancelPending`，flag1 只触发一次、flag2 快速重触发，E05）；`logic_timer`（`RefireTime`/`OnTimer`，随机区间用 `UseRandomTime`+上下界，E26）；`logic_case`（`InValue` 分支，常接导演怒气，E17）；`logic_auto`（`OnMapSpawn` 载入即发，切换关重开图部分导演输入失效时改用 `OnGameplayStart` 链）；`math_counter`（`Add`→`OnHitMax`，只改值不发输出用 `SetValueNoFire`，E26）。
- **坑**：VDC 明确警告 **禁止对 relay 自身发 `CancelPending`**（会损坏服务队列致卡死/崩溃，E05）；`logic_timer` 间隔低于 `LOGIC_TIMER_MIN_INTERVAL` 会被钳制（E26 源码核对）。
- **可测判据**：存在 ≥1 个计时或分支实体（C11，官方 23/32、30/32）；`logic_relay` 数量对照官方中位 8.5（C12）。

### 1.3 门（锁钥门 / 检查点门）
- **锁钥门**：`func_door` spawnflags `2048`(初始锁定)+`256`(+USE 开)（L03），输入 `Unlock`→`Open`；被锁时 +USE 只发 `OnLockedUse`（做敲门音，E24）。metro 的 `spawnflags=2304` 正是 2048+256（L08、L09）。**【事实·官方源码】**
- **检查点门**：`prop_door_rotating_checkpoint` + `info_changelevel` + `info_landmark` + nav `CHECKPOINT`（E18；本机缓存 VDC《Checkpoints》一致）。
- **可测判据**：非终局图 `info_changelevel==1` 且有 checkpoint 门（C02）；锁门带 2048 位且存在 `Unlock` 输出（C16）。

### 1.4 电梯
- **组合**：`func_elevator`（键值 `top`/`bottom`/`speed`/`acceleration`；输入 `MoveToFloor <楼层名>`；输出 `OnReachedTop`/`OnReachedBottom`）+ `info_elevator_floor`（中间停靠层，输出 `OnReachedFloor`）；厅门用 `func_door` 接 `OnReachedTop/Bottom/OnReachedFloor`→`Open`（E04、E25）。
- **坑**：终点最后几单位可能「跳一下」（VDC Bug，E04）；水平移动要挂 `func_door` 子级而不是电梯本身（E04）。
- **metro 对照**：三停（b1/b2/b3）+ 6 按钮（厅/轿厢各 3）+ 4 门（3 厅门 + 1 轿门），6 条 `OnPressed→MoveToFloor` 全部接线（C15 PASS；L09）。

### 1.5 灌油 / 收集计数（含社区阈值）
- **官方搜刮终局标准链**（E07、E28）：`trigger_finale`(Type=Scavenge) + `game_scavenge_progress_display` + `math_counter`（命名 `scav_counter`，min=0、max=所需桶数）+ 喷嘴 use 目标 `OnUseFinished → scav_counter.Add 1` → `OnHitMax → trigger_finale.FinaleEscapeVehicleReadyForSurvivors` + `Enable` 逃生车 `trigger_multiple`（`OnEntireTeamStartTouch`→`FinaleEscapeForceSurvivorPositions`+`FinaleEscapeFinished`）。
- **油桶实体**：搜刮油桶点 `weapon_scavenge_item_spawn`；普通油桶 `weapon_gascan`/`weapon_gascan_spawn`；**源码未见 `info_gascan` 类**（E28）；`weapon_vomitjar_spawn`（胆汁罐）**不计入**收集物（E28）。
- **社区吐槽**：16 罐被批「ridiculous」，>20 罐常见；好评对照是「only a few gas cans so that it doesn't feel like a chore」（B 侧 §3.2 快照）。**【事实·社区】**
- **metro 对照**：无灌油/收集计数（`math_counter=0`、`weapon_scavenge_item_spawn=0`、`game_scavenge_progress_display=0`，L09）。

### 1.6 警报 / 尸潮触发（crescendo、终局）
- **`info_director`**（E01、E20、E22）：输入 `PanicEvent`、`ScriptedPanicEvent`、`ForcePanicEvent`、`BeginScript`/`EndScript`；输出 `OnGameplayStart`、`OnPanicEventFinished` 等；`panic_event_reason_t` 有 DEFAULT/CAR_ALARM/GENERIC_ALWAYS_ALLOW(ForcePanicEvent)/SCRIPTED 四类（L02）。
- **节流与冷却**（L02）：`StartPanicEvent` 固定 3.0s 重启节流；`ForcePanicEvent` 绕过 90s 冷却但仍吃 3s 节流；crescendo 默认初始延迟 `RandomFloat(1,2)` 秒，wave 数按 maparc（`<2` 一波，否则两波）。
- **crescendo**（E10、E22、L06）：`IsACrecendoEvent()` = 幸存者在 nav `BATTLEFIELD`/`FINALE` 区域且模式允许；nav 属性：`BATTLEFIELD` 尸潮只在其内刷、`BATTLESTATION` 守点位、`FINALE` 终局区、`NO_MOBS` 不刷尸潮（`func_nav_attribute_region` 位：BATTLESTATION 0x20、FINALE 0x40、PLAYER_START 0x80、BATTLEFIELD 0x100、CHECKPOINT 0x800、NO_MOBS 0x2000、RESCUE_VEHICLE 0x8000；L06）。
- **`trigger_finale`**（E02）：Finale Type `0 Standard / 1 Gauntlet / 2 Custom / 4 Scavenge`；输入 `ForceFinaleStart`（全队进 nav FINALE 区域才生效）、`FinaleEscapeFinished` 等；官方 8 张终局图实测 type 为 1/2/4（无 0；L10）。
- **可测判据**：`info_director` 存在且 targetname=director（C01）；终局图 `trigger_finale==1`（C03）；非终局图 checkpoint 链完整（C02）。连续 ForcePanicEvent 间隔必须 >3.0s（脚本级规则，metro 用 3.05s，L07）。

### 1.7 无限尸潮的开启与关闭
- **开启**（E22、E：本机源码）：`director_panic_forever 1` 是 **cheat cvar**（`FCVAR_CHEAT`）；脚本侧优先读 Director 脚本值 `PanicForever`（`ShouldPanicForever()`）；官方 DirectorOptions 表**未见 `InfiniteHorde` 键**——社区「无限尸潮」用 `PanicForever`+短 `MobSpawnMinTime/MaxTime`+大 `MobMaxSize` 组合（E03、E22）。
- **关闭/限流**：脚本值 `NoMobSpawns=1` 只阻止新 mob 尝试（不清计时器、pending 仍出，E03）；cvar `director_no_mobs`/`director_no_specials`/`director_no_bosses`；`PanicForever` 在 Gauntlet 终局仅特定阶段生效（L02 注释 @HACK）。
- **坑**：cheat cvar 在非 `sv_cheats` 服无效；已激活的尸潮阶段不会因改回默认立刻消失（推论，证据 1）。
- **metro 对照**：未使用 `PanicForever`/`director_panic_forever` → 无「开启即需关闭」缺口（C23 INFO）。

### 1.8 刷怪导演与 VScript 接口
- **上限与间隔**（E03、E21、L01）：`SpecialRespawnInterval` 战役 45s / 对抗 20s（cvar `director_special_respawn_interval`=45）；`MaxSpecials` 源码先按难度×章节查表（4 行×5 列 `{1,1,1,2,2}/{1,2,2,3,3}/{1,2,3,3,3}/{3,3,3,3,3}`），再被脚本 `MaxSpecials` 覆盖；VDC Director Scripts 记 coop 默认 `MaxSpecials=2`（V01/E03）。两说法的关系：**脚本值覆盖引擎表**；难度枚举与表行的逐行对应本轮未在源码里点名核对 → 标「细节未证实」。
- **其他官方默认**（L01、V01）：`z_common_limit 30`、`z_mega_mob_size 50`、`z_mob_spawn_min_size 10 / max 30`、`director_panic_wave_pause_min 5 / max 7`、`director_special_initial_spawn_delay 30–60`、`z_ghost_delay 20–30`、`director_tank_min_interval 350 / max 500`、`tank_checkpoint_interval 15`、尸潮间隔 Normal/Hard/Expert 90–180s、Easy 120–240s；`ShouldAllowMobsWithTank=false`、`ShouldAllowSpecialsWithTank=false`（Tank 在场默认不叠自然尸潮/特感，V01）。
- **`info_zombie_spawn`**（E08、E23）：输入是 `SpawnZombie`/`StartleZombie`（不是 ForceSpawn）；有「Spawn Spitter/Jockey 出普通感染者皮」Bug；VDC 建议默认交给导演，只用于脚本定点事件。
- **`logic_director_query`**（E17）：`HowAngry`→`OutAnger`（`minAngerRange`–`maxAngerRange` 重映射），官方仅 c6m1_riverbank 用了 7 个（L10）。
- **VScript**（E06、E09、E29）：`ZSpawn(table)`、`SpawnEntityFromTable`、`EntFire/DoEntFire`、`ConnectOutput`、`AddThinkToEnt`、`OnPostSpawn()`；CDirector 只暴露 `ResetMobTimer/ForceNextStage/GetCommonInfectedCount/GetPendingMobCount/GetClosestActivePipeBomb` 等，**没有** `SpawnMob/SpawnSpecial/ForceSpawn`（那是插件层 native，E30）。
- **奖励链**（E14、E15）：`point_template`（`Template01..16`，flags 1 保留模板/2 不改名）+ `env_entity_maker`（`EntityTemplate`，`ForceSpawn`/`ForceSpawnAtEntityOrigin`）；metro 当前 1 套模板 4 件（步枪+弹药+急救包+燃烧瓶，L07/L08）。
- **`trigger_hurt`**（E13、L05）：每 0.5s 结算；spawnflags 位 `0x01` players、`0x02` NPCs、`0x04` pushables、`0x08` physics、`0x40` ALL（E27）；启用时阻挡 72 单位内 nav（E13）；metro 毒气 `damage=4 damagetype=1048576 spawnflags=1` ≈ 8 HP/s 仅玩家（C17、L05/L09）。

---

## 2. 特感 / 刷怪平衡阈值（官方默认 vs 竞技配置 vs 社区）

> 来源：官方 VDC 与源码（V01–V05、E03、L01）、ZoneMod 竞技 cfg（C01–C03）、社区（A01/A02/D01–D11/G01–G12）。

| 项目 | 官方 coop 默认 | 竞技配置 ZoneMod | 备注/来源 |
|---|---|---|---|
| 特感同时在场 MaxSpecials | 脚本默认 2（引擎表另按难度×章节 1–3） | 竞技另配 | V01/E03/L01（表行对应未征实，见 §1.8） |
| 单类特感上限 | 各 1；DominatorLimit=2 | — | V01 |
| common 上限 | 30 | 30 | V01/L01/C01 |
| panic event 总怪 MegaMobSize | 50 | 50 | V01/C01 |
| 普通尸潮规模 | 10–30 | 15（固定） | V01/L01/C01 |
| 普通尸潮间隔 | 90–120s 起 / 180–240s 止（随难度） | 3600s（≈关随机） | V01/L01/C01 |
| 特感重生/鬼魂延迟 | 重生 45s；鬼魂 20–30s；终局 20s | 重生 20s；鬼魂 16s | L01/C02/A02 |
| 出安全屋后特感延迟 | 30–60s（`special_initial_spawn_delay`） | — | L01/V01 |
| Tank 离开安全屋最短间隔 | 15s（`tank_checkpoint_interval`） | — | L01 |
| Tank 间隔 | 350–500（`director_tank_min/max_interval`） | Boss 仅 20%–85% flow | L01/C02 |
| Tank 在场 | 不刷自然尸潮/特感 | 禁自然尸潮 + 移除贴救援点 Tank | V01/C02 |
| panic wave 间隔 | 5–7s | — | L01 |
| 终局刷怪安全距离 | — | 普通 600 / Tank 1200 | C02 |
| 难度梯度（未复核） | 特感上限 1→2→3→3、common 伤害 1/2/5/20 | — | D01（信心 6） |

**公平性清单（社区 + 官方 AI 行为）**【事实·社区】：① 特感/Tank 优先在前方/侧前方、有视线与反应距离（D02）；② 出场有低吼/预警音/UI（D02/D04）；③ 不在安全屋、救援点、不可达位置刷（C02、G05）；④ 波次与 Boss 时点可预告（G12）；⑤ 陷阱有可见标牌（G01/V04）；⑥ 强制位移前给自保工具（G12）；⑦ 脚本事件显式锁 SpecialLimit，防终局叠到 4 只同种重复（D05）。

**节奏阈值（含证据缺口）**【事实·官方】：crescendo 是单关最高冲击事件，finale 是全战役最高强度；战斗段过长会枯燥，应换敌人组合/武器/机关/节拍而不是拉长（D07）。**【推论·证据 1】**：每关 1 个主事件（crescendo 级）+ 若干小触发/支线；单段守点不宜长于一个波次循环；**本轮未检索到官方/成体系的「每关机关数、守点秒数、压力峰间隔」量化表**（§6）。

**奖励箱结构（延续 r734）**：模板 3–4 件 = 1 枪 + 1 弹药堆 + 1 治疗 + 1 投掷；不堆超模自制武器；高风险支路更丰厚；守点区附近有弹药堆（L12、B 侧 §5）。metro 当前奖励 = 步枪+弹药+急救包+燃烧瓶，正好 4 件（L07）。

---

## 3. 社区对机关与难度的批评（原文要点）

- **堆 Tank/特感抬难度**：同关 3 只 Tank、第 4 关双 Tank 同场、击杀即续 Tank（G01/G05/G07）。
- **无限尸潮/无休息**：「Zombies keep coming like there's no rest」（G02）；「后面几乎是无限尸潮，只是 CD 时间长点」（G11；中文实况）。
- **无预警陷阱/无标牌**：警车、冰淇淋车无任何警示（G01）；安全屋旁地雷踩了刷 Tank（G05）；陷阱一击致死（G08）。
- **软锁/波次不触发**：终局第二波不出现导致无法通关（G02）；bot 爬不了梯（G08）。
- **只堆按钮没反馈/缺引导**：缺补给与线索（G03）；官方规范要求自定义事件给屏幕进度（V04）。
- **补给两头差评**：缺弹药/安全屋没医疗与 T2（G07）；或过于简单（r734 §3）。胆汁/投掷物：胆汁云约 15–20s（D10），空地扔胆汁会凭空招尸潮（D08），胆汁应作聚怪/脱身（D08/D09）。

---

## 4. metro 现状盘点（r721 最新 BSP 实测）

> 口径：`D:\L4D2_Work\_r721_work\vpk_stage_metro_r721\maps\metro_c{1,2,3}.bsp`；扫描工具 `tools/scan_bsp_entities.mjs`；结果 `data/metro_scan/*.json`、`data/mechanism_summary.json`、`data/reference_profiles.json`。

### 4.1 现有机关清单（三关逐图）

| 机制 | 实体/脚本 | c1 | c2 | c3 | 来源 |
|---|---|---|---|---|---|
| 导演本体 | `info_director` targetname=`director` | 1 | 1 | 1 | L09/C01 |
| 三停电梯 | `func_elevator`1 + `info_elevator_floor`3 + `func_button`6（全 1024 位） + `func_door` 厅门3+轿门1 | ✓ | ✓ | ✓ | L08/L09/C15 |
| 门禁卡锁钥门 | `func_door`×2（spawnflags 2304=LOCKED+PUSE）+ `trigger_once`→`logic_relay`（`Unlock`→`Open`→`Kill` 卡/灯→`Disable` 触发→`PlaySound`） | 2 组 | 2 组 | 2 组 | L08/L09/C16 |
| B2 应急供电闸（VScript 守点） | `logic_script metro_gameplay` + `point_template` + `env_entity_maker` + `env_sprite` 信标 + `point_servercommand` say | ✓ | ✓ | ✓ | L07/L08 |
| 毒气惩罚 | `trigger_hurt` damage=4 damagetype=1048576 spawnflags=1 | 1 | 1 | 1 | L09/C17 |
| 终局 | `trigger_finale` type=0（hamradio）+ `FinaleRelay` + `trigger_multiple TruckCheck` + `env_outtro_stats` | 0 | 0 | 1 | L09/C03 |
| 检查点 | `prop_door_rotating_checkpoint`×2 + `info_changelevel`1（c1/c2） | ✓ | ✓ | 终局 | L09/C02 |
| nav 属性区 | `func_nav_attribute_region`×4：CHECKPOINT(2048) / CHECKPOINT+PLAYER_START(2176) / NO_MOBS(8192)；c3 另有 FINALE(64)、RESCUE_VEHICLE(32768) | ✓ | ✓ | ✓ | L06/L09 |
| 静态感染者 | `info_zombie_spawn` 72/图（无 population/输出） | 72 | 72 | 72 | L09/C18 |
| 逻辑层 | `logic_relay` 2/2/4；`logic_auto` 1/1/2；`logic_script` 2（metro_gameplay + urban_random） | — | — | — | L09 |

### 4.2 与官方基线对照（缺口即差距）

| 类名 | 官方 32 图（有图数 / 中位 / 最大） | metro 三关 | 判定 |
|---|---|---|---|
| `weapon_item_spawn` | 32/32 / 50 / 288 | 0 | **FAIL** |
| `weapon_spawn` | 32/32 / 10 / 76 | 0 | **FAIL** |
| `weapon_melee_spawn` | 32/32 / 13 / 35 | 0 | **FAIL** |
| `upgrade_spawn` | 26/32 / 7 / 33 | 0 | **FAIL** |
| `logic_timer` / `logic_case` | 23/32 / 2 / 15；30/32 / 6 / 47 | 0 / 0 | WARN |
| `logic_relay` | 32/32 / 8.5 / 62 | 2/2/4 | WARN |
| `func_breakable`（+`_surf` 3/32） | 29/32 / 12.5 / 133 | 0 | WARN |
| `info_game_event_proxy` | 32/32 / 3 / 17 | 0 | WARN |
| `env_instructor_hint` | 2/32（共 9） | 0 | WARN（社区/规范级） |
| `info_zombie_spawn` | 10/32 / 0 / 58 | 72×3 | WARN |
| 实体总数 | 中位 1055 / p25 733 / min 367 | 494/493/525 | WARN |
| `prop_car_alarm` | 12/32 | 0 | INFO（可选） |
| `func_button` | 20/32 / 1 / 9 | 6×3 | 超出官方中位但属电梯结构（合理） |

**最相近官方对照**（`data/reference_profiles.json`，L10）：c8m2_subway 实体 1777、`logic_relay`5、`logic_timer`2、`logic_case`9、`trigger_once`13、`func_breakable`96、`func_breakable_surf`14、`weapon_item_spawn`89、`weapon_spawn`34、`weapon_melee_spawn`31、`upgrade_spawn`7、`prop_car_alarm`1、`info_game_event_proxy`2、`info_zombie_spawn`0。 metro 三关除电梯/锁钥门/守点外，其余全部为 0。

### 4.3 现有机关实现细节与风险点（只读源码审阅）

1. **守点时序**（L07）：`R661_HOLD_NEED=16s`；第 1s、第 8s 各一发 `EntFire("director","ForcePanicEvent")`；两发间隔 7s > 3.0s 节流；脚本另设 `R719_WAVE_GAP=3.05` 与「第 2 波未落地则延后结算」逻辑；0x40 危险区盒点检（c3）防止在 FINALE nav 区域内触发 `Empty spawn area set`。**【事实·源码审阅】**
2. **防软锁**：离开守点区连续 6s 复位、8s 重试冷却、奖励只发一次、锚点缺失 10s 自动 DISABLED（L07/C22 PASS）。**【事实·源码审阅】**
3. **反馈渠道**：仅 `say` 文本（走 `point_servercommand`）+ 警铃 `PlaySound` + `env_shake` + 信标 `env_sprite` 变色（L07/L08）。**没有** `env_instructor_hint`/`game_text`/`vgui_screen` HUD 倒计时（C06 WARN），也无 `info_game_event_proxy`（C04 WARN）。**【事实】**
4. **脚本未写回 DirectorOptions**：`metro_gameplay.nut` 没有设置 `MaxSpecials`/`CommonLimit`/`SpecialRespawnInterval`/`MobSpawn*` 或 `NoMobSpawns`（L07 文本检索无这些键）→ 守点结束后无「停刷窗口」的显式控制，依赖导演自然节拍。**【事实·源码审阅 + 推论】**
5. **`trigger_finale` type=0（Standard）**：VDC 定义合法（E02），但官方 c6–c13 的 8 张终局图实测为 type 1/2/4、均配 `Script File` 或多种输出（L10）——metro c3 无终局 `.nut` 脚本；**本轮只读，未实机验证终局流程，标为待确认观察项**（非缺陷判定）。
6. **`info_zombie_spawn` 72/图**：均为无键值静态点（L09 抽查），只有 `origin`/`angles`/`hammerid`。官方 10/32 图用此实体、最大 58（L10）；VDC 提示手动 spawn 建议只用于脚本定点事件且有 Spitter/Jockey 皮模 Bug（E08）。**【事实 + 推论】**
7. **`logic_relay` 悬空检查**：metro 全部输出目标均可解析（C21 PASS），锁钥门链 `trigger_once→relay→Unlock/Open/Kill/Disable/PlaySound` 自洽（L09）。

---

## 5. 可测判据（C01–C23，自动体检）

> 工具：`tools/check_metro_criteria.mjs`（读 `data/metro_scan` + `data/official_scan` + `repo/tool/vscripts/metro_gameplay.nut` 只读文本）→ `data/metro_criteria_result.json`。每次 metro 出新 BSP 只要重跑 `scan_bsp_entities.mjs` + 本工具即可回归。

| ID | 判据（阈值） | 依据级别 | 现状 |
|---|---|---|---|
| C01 | `info_director` 存在且 targetname=`director` | 官方规范 32/32 | PASS |
| C02 | 非终局图 `info_changelevel=1` + checkpoint 门≥1 | 官方规范（VDC Checkpoints） | PASS（c3 NA） |
| C03 | 终局图 `trigger_finale=1` | 官方规范（8/8 终局图） | PASS（c3） |
| C04 | `info_game_event_proxy≥1` | 官方基线 32/32（中位3） | WARN（0） |
| C05 | `ambient_generic≥1` | 官方基线 32/32 | PASS（8） |
| C06 | 屏幕提示实体（env_instructor_hint/game_text/env_hudhint/vgui_screen）≥1 | 官方规范（V03/V04）+ WARN 级 | WARN（0） |
| C07 | `weapon_item_spawn≥1` | 官方基线 32/32 | FAIL（0） |
| C08 | `weapon_spawn≥1` | 官方基线 32/32 | FAIL（0） |
| C09 | `weapon_melee_spawn≥1` | 官方基线 32/32 | FAIL（0） |
| C10 | `upgrade_spawn≥1` | 官方基线 26/32 | FAIL（0） |
| C11 | `logic_timer+logic_case≥1` | 官方基线 23/32、30/32 | WARN（0） |
| C12 | `logic_relay≥8.5`（官方中位） | 推断级 | WARN（2/2/4） |
| C13 | `func_breakable≥1` | 官方基线 29/32 | WARN（0） |
| C14 | `prop_car_alarm≥1` | 官方基线 12/32（可选） | INFO（0） |
| C15 | 电梯：`func_elevator≥1`、`info_elevator_floor≥2`、`func_button.OnPressed→MoveToFloor` | 官方规范+连线自洽 | PASS（1/3/6 全接线） |
| C16 | 锁钥门：`func_door` 带 2048 位且有 `Unlock` 输出 | 源码 doors.h | PASS（2 门/2 连线） |
| C17 | `trigger_hurt` 存在且 damage>0、damagetype 已设 | 官方 25/32 + 源码 0.5s 周期 | PASS（4/1048576/1） |
| C18 | `info_zombie_spawn ≤ 官方单图最大 58` | 官方基线（统计级） | WARN（72） |
| C19 | 实体总数 ≥ 官方 p25 733 | 官方基线（推断级） | WARN（494/493/525） |
| C20 | `point_template≥1` 且 `env_entity_maker≥1` | 官方 27/32、12/32 | PASS（1/1） |
| C21 | 输出连线无悬空目标 | 工程自洽 | PASS |
| C22 | 守点脚本含离开复位/重试冷却/奖励一次/ForcePanicEvent/ForceSpawn | 源码文本 | PASS |
| C23 | 无限尸潮开关：未启用即 NA；启用须有关闭路径 | 源码/社区 | INFO（未启用） |

**判定汇总**：PASS 8（C01,C05,C15,C16,C17,C20,C21,C22）；WARN 7（C04,C06,C11,C12,C13,C18,C19）；FAIL 4（C07–C10）；INFO 1（C23）。

---

## 6. 给 metro 的建议（按优先级；区分事实/推论/建议）

> 用户要求：2026-12-27 起精修优先补「玩法机关与平衡、科学布置武器/物资、现代建筑结构学习」。以下建议是学习线结论，具体排期由主代理裁定。

- **P0（直接命中 4 项 FAIL）【建议】随机补给池**：把当前固定 `weapon_rifle/weapon_smg/...` 实体改为 `weapon_spawn`/`weapon_item_spawn`/`weapon_melee_spawn`/`upgrade_spawn` 随机池（官方 32/32、32/32、32/32、26/32，L10；密度与摆放沿用 r734 L12）；保留安全屋固定基线，防首图无枪（G03）。
- **P1（体验与可读性）【建议】**：
  - 守点加屏幕进度：官方规范要求自定义事件给屏幕进度（V03/V04）；可用 `env_instructor_hint` + 现成 `env_sprite` 信标变色 + `logic_timer` 秒级脉冲（顺带补 C06/C11）。
  - 补 `info_game_event_proxy`（如警报/波次事件音）与 1–2 段 `logic_timer/logic_case` 时序/分支，把「1s/8s 两波」从写死改成导演事件驱动（C04/C11）。
  - 守点结束设「停刷窗口」：脚本写 `NoMobSpawns=1`/恢复或 `director_no_mobs` 短窗口，避免社区诟病的「无限尸潮无休息」（E03、G02/G11）。
  - 显式锁 `MaxSpecials`/`CommonLimit`/`SpecialRespawnInterval`（官方默认 2/30/45s），防终局叠到 4 只同种重复（V01、D05、L01）。
- **P1（机制多样性）【建议】**：每关至少再补 1 类低成本机关，按官方常见度排序——`func_breakable` 破墙/破门（29/32）、`logic_case` 分支事件（30/32）、`prop_car_alarm` 警报（12/32）、`math_counter` 收集计数（官方 4/32 但搜刮终局标准链 E07）；若要「灌油/收集」就按 E07 完整链做（`trigger_finale(Scavenge)`+`game_scavenge_progress_display`+`math_counter`+喷嘴 `OnUseFinished`），不要自造半套。
- **P2（nav 属性与刷怪布局）【建议】**：守点区可评估加 nav `BATTLEFIELD`(256)（官方 32 图 7 处实体用法，L10），让尸潮在战场区内刷；复核 `info_zombie_spawn` 72/图是否都是需要的静态尸（官方最大 58，且 VDC 提醒 Spitter/Jockey 皮模 Bug，E08），或改由导演自然刷。
- **P2（复核项，非缺陷）【推论】**：c3 `trigger_finale` type=0 无官方 c6–c13 样例、无终局脚本；实机验收终局链路（`FinaleEscapeStarted→FinaleRelay→TruckCheck→FinaleEscapeFinished→OuttroStats`）是否正常，再决定是否补 `.nut`。
- **不做**：不为凑数堆 Tank/特感（G01/G07）；不在安全屋旁放高伤陷阱（G05）；不把胆汁罐当收集物（E28）。

---

## 7. 证据缺口与未证实项（直说）

1. **量化节奏表缺口**：未检索到官方/成体系社区的「每关机关数、单次守点秒数、压力峰间隔」量化标准；§2 的「每关 1 主事件 / 守点 ≤1 个波次循环」属推论（证据 1）。
2. **`MaxSpecials` 难度表行对应**：源码表 4 行×5 列存在（L01），但与 Easy/Normal/Advanced/Expert 的逐行对应本轮未在源码点名字段核对；VDC 记 coop 脚本默认 2（V01）→ 实际 coop 生效值以脚本覆盖后的 2 为准。
3. **未证实实体/命令**：`prop_button`、`info_gascan`、`trigger_script` 独立类、`director_force_panic` 控制台命令、`InfiniteHorde` DirectorOptions 键——本机源码与官方 FGD/cvar 清单均未见（E 侧附录）。
4. **网络抓取受限**：部分 VDC 页面被 Anubis 验证拦截，相关细节改以本机源码为准并标注；部分 Steam 讨论短链失效，仅作为定性旁证（B 侧 §7）。
5. **metro c3 终局与 c1/c2 实测行为**：本轮只读未启动游戏，终局链路与 72 个 `info_zombie_spawn` 的实际观感未实机复核。
6. **本轮未做**：未编译、未跑 git、未触碰 `repo`/`autopilot`；metro BSP 取自 r721 最新已编译产物（若主代理已有更新构建，重跑 `tools\scan_bsp_entities.mjs` + `check_metro_criteria.mjs` 即可刷新判据）。

---

## 8. 工具与复跑

| 文件 | 作用 |
|---|---|
| `tools\scan_bsp_entities.mjs` | 解析 VBSP v20/v21 实体 lump（兼容 8/12 偏移），输出类名计数、`name_to_class`、机关实体 KV 与输出连线；`node scan_bsp_entities.mjs --out <目录> a.bsp ...` |
| `tools\summarize_mechanisms.mjs` | 官方 32 图 vs metro 三关的机关类对照（`data\mechanism_summary.json`） |
| `tools\probe_entity_classes.mjs` | 按正则统计类名有图数/合计/最大，`--maps` 列逐图分布 |
| `tools\reference_profiles.mjs` | c8m1–c8m5 与 metro 三关对照档案（`data\reference_profiles.json`） |
| `tools\check_metro_criteria.mjs` | C01–C23 判据体检（`data\metro_criteria_result.json`） |
| `tools\merge_sources.mjs` | 合并两路子代理来源与本机一手证据（L01–L12）→ `sources.json` |

复跑一条链（在 `D:\L4D2_Work\_r737_study\tools` 下）：`node scan_bsp_entities.mjs --out ..\data\metro_scan <三个 metro BSP>` → `node summarize_mechanisms.mjs` → `node reference_profiles.mjs` → `node check_metro_criteria.mjs`。

## 9. 信心评分

- 总体信心：**8/10**（官方源码/官方 BSP 实测与 metro 扫描数据均本机复核，证据 5；社区阈值两路来源齐全，证据 2–4）。
- 扣分项：量化节奏阈值缺官方表（推论）；`MaxSpecials` 难度表行对应未逐名核对；c3 终局与静态尸群观感未实机复核；部分 VDC 页被拦截改以源码替代；个别社区链接失效仅作旁证。
- 任一条目若标「证据 1」或 confidence ≤6，均已在正文标注，引用前请复核。
