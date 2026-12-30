# R698 只读学习线：bridge 三关「风险回报守点机关」调研记录

- 轮次：R698（只读学习线，不启动游戏、不编译、不改仓库、不碰主代理锁）
- 日期：2026-12-31
- 独立目录：`D:\L4D2_Work\_r698_study\`
- 研究输入：`D:\L4D2_Work\repo\tool\make_bridge_alone.py`（生成器）、`D:\L4D2_Work\repo\tool\vscripts\bridge_gameplay.nut`（已写入的桥类脚本）、`D:\L4D2_Work\_r691_work\out_r691\bridge\bridge_c{1,2,3}.vmf|route.json|shots.json`（R691 正式构建产物）、`D:\L4D2_Work\_r691_work\vpk_stage_bridge\`（R691 成品 VPK 清单）、`D:\L4D2_Work\repo\reports\r661_metro_gameplay_balance.md` / `r691_weapon_spawn_and_env_sprite.md` / `r696_city_holdout_mechanism.md` / `r697_outdoor_holdout_mechanism.md`、`D:\L4D2_Work\_r696_study\study.md`、`D:\L4D2_Work\_r697_study\study.md`、本机 L4D2 源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main\`、本机游戏目录 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\`。

> 重要时间线说明：本次检索时，`make_bridge_alone.py` 已出现主代理同日写入的 R698 实现（L128–155 常量、L857–1020 `r698_holdout_mechanism()`、L1225–1226 调用、L1291–1295 脚本同步、L1323–1324 侧车），`tool\vscripts\bridge_gameplay.nut` 也已存在（10,899 B）。本学习记录**同时**给出（A）独立现状调研与（B）对已写入常量的只读复核。凡标「未确认」的条目都未经实机/编译验证。

---

## 1. bridge 三关当前玩法 / 物资 / 机关 / 结构现状

### 1.1 机关层现状（改动前）

| 项 | c1「引桥+桥头堡」 | c2「主跨」 | c3「断桥」 |
|---|---|---|---|
| 生成器配置（L88–126） | total 8704、ground −96、ramp_len 1536、arena_x 4608–6656、gap=None、style beam | total 9216、ground 0、towers 2048/7168 高 780、wind、maint、arena_x 1024–8192 | total 9216、ground −96、ramp_len 768、gap 4608–4832、arena_x 7168–8704 |
| 既有机关 | crescendo（`bridge_cresc_*`，x=5632，触发盒 5552–5712）、tank_trigger（x=int(0.80×total)=6963）、exit_door/changelevel（x≈8608）、角色终点 | creshendo（x=4608，触发盒 4528–4688）、tank_trigger 7372、exit door（9120）、桥塔/缆索、桥下检修道（512–8704，z −64..−56，y 486..516）、上层桁架走道（1280–7936，z=330，y 206–326，坡道 960–1280 / 7936–8256） | crescendo（x=8384，触发盒 8304–8464）、tank_trigger 7372、exit（9120，`game_end` 保留）、断口 4608–4832 + 危害黄黑条 4512–4608 / 4832–4928（8u 高）+ 北侧钢梁 y 462–510 |
| 随机点 / 是否已有守点 | 无 `weapon_item_spawn`；**无 VScript、无守点** | 同左 | 同左 |
| 实体清单（VMF 探针） | 60 实体 / 304 刷体；含 logic_auto×1、point_template×1（`bridge_arm_tpl`）、env_entity_maker×1（`bridge_arm_maker`）、trigger_multiple×3（cresc/tank/exit）、logic_relay×1（cresc） | 78 实体 / 387 刷体；多 env_wind、34 个 info_zombie_spawn | 75 实体 / 257 刷体；31 个 info_zombie_spawn |
| R691 成品 VPK | 23 个条目：`addoninfo.txt`、maps（3×bsp+3×nav+credits.bsp）、14 个 coord2map 材质、`missions\bridge.txt` —— **没有任何 scripts/vscripts 条目**（加脚本后应变为 24 条，打包 staging 需含 `scripts/vscripts/bridge_gameplay.nut`） | | |

**口径口径提醒**：c1/c2/c3 都已有一个 `point_template`+`env_entity_maker`+`logic_auto(OnMapSpawn→ForceSpawn)` 链路（`bridge_arm_tpl`/`bridge_arm_maker`，L718–736），用于开图强制实例化 6 把真实枪（smg/pistol/pumpshotgun/shotgun_chrome/rifle/hunting_rifle）。**R698 的守点模板必须另起 `bridge_mech_tpl`/`bridge_mech_maker`，绝不能把奖励挂进 `bridge_arm_tpl` 或让 `logic_auto` 触发守点奖励**，否则奖励开图即出现（本实现已遵守：L917–920、L983–986）。来源：`make_bridge_alone.py` L128–155 / L718–736 / L857–1020；VMF 探针 `probe_bridge_r698.json`。

### 1.2 物资现状（VMF 只读统计，见 `probe_bridge_r698.json` / `anchor_design_r698.json`）

| 指标 | c1 | c2 | c3 |
|---|---|---|---|
| weapon_* 总数（基线） | **20**（ammo 5、molotov 2、pipe 2、first_aid 3、pills 1、adrenaline 1、真实枪 6） | **23**（ammo 6、molotov 3、pipe 3、first_aid 3、pills 1、adrenaline 1、真实枪 6） | **23**（同 c2 构成） |
| 512u 最大聚集（基线，2D） | **6**（worst：ammo @ (4448,472)，即 4080–4640 那一段 6 件贴线） | **6**（worst：ammo @ (640,472)，640–216 一带 6 件贴线） | **4** |
| 出生 600u 内件数 / 占比（+4 后） | 3 / 0.125 | 5 / 0.185 | 4 / 0.148 |
| 路线长（route 折线） | 8644u | 9156u | 9156u |
| 件数密度（+4 后，件/1000u） | 24 → **2.78** | 27 → **2.95** | 27 → **2.95** |
| 对照密度 | city 2.58–3.97、outdoor 2.50–4.07、metro 23 件/图 | | |

结论：bridge 三关基线数量 20/23/23，补给贴护栏内侧（y=472）+ 中段武器缓存（y=224，`weapon_cache` L751–763：枪 + ammo + 第三件，间隔 96u）+ 起点/终点急救包簇；**随机点 0**。c1/c2 基线 512u 聚集已贴线 6（R655/R666 遗留），本轮不可在 4080–4640（c1）和 200–832（c2）附近再加任何补给。红线口径来自 `r661_metro_gameplay_balance.md` L36（23 补给、随机 0、512u 聚集 ≤6、出生 600u 占比 ≤0.25），R696/R697 边界口径见 `_r697_study\study.md` §5。

### 1.3 结构特征与「哪里适合守点/风险回报」

桥面几何（生成器常量，L47–85、L363–403、L775–789、L1065–1165）：
- 桥面净宽 500u + 两侧 16u 护栏 = 总宽 532u（`DECK_W=532`，`DECK_TH=32`，护栏高 43+8 压顶）；**可走带 y 16..516**；南侧掩体占 y 40..140（集装箱 240×96×96，车 176×100×64+车顶 28），北侧掩体占 y 272..372；**y=196–272 是全程不被掩体占用的「安全带」**（源码 L754–755 亦如此注明）。
- 掩体带 `cover_row` 每 240u 一个、南北交替（集装箱每 4 个、沙袋每 3 个，L775–789）：c1 4608–6656（9 组）、c2 320–8896（36 组）、c3 7168–8704（7 组）。

| 空间 | 特征 | 是否适合做守点 | 风险/回报判断 |
|---|---|---|---|
| **c1 桥头堡硬仗场地东半**（x 5700–6500，掩体带+arena 东段） | 集装箱/汽车掩体密集（南 6048–6224 车、北 6288–6464 车），已有 crescendo 在 5632（触发盒 5552–5712，距 6272 约 560u） | **适合**（首选） | 掩体在圈缘可直接用；crescendo 在最西边 5552–5712，走完硬仗再过守点，事件不重叠；tank_trigger 6963 在守点东 691u，守完继续前压才触发坦克 → 风险回报节奏顺 |
| **c2 主跨跨中**（双塔之间，x 4608–5100） | 正上方 z=330 有 120u 宽上层桁架走道（x 1280–7936），正下方偏北 y 486..516 是检修道；crescendo 触发盒 4528–4688 正好横在跨中 | **适合，但必须避开 4528–4688** | 跨中开敞、掩体规律交替；圈不能压 crescendo 盒（我在独立方案取 4820 时圈西缘 4700 距盒 12u；主代理实现取 4920，圈西缘 4800 距盒 112u，均不重叠）；上层走道玩家 z≈366 比桥面玩家 z≈36 高 330 > 容差 100，**不会误判入区**（但信标被走道压在下方，见 §4.4） |
| **c3 断桥缺口以东开敞桥面**（x 4930–7000，断口后约 100–2200u） | 4932–7168 之间 **完全没有掩体**；断口 224u + 危害条到 4928；断口前后各有一簇补给（4308–4500 / 5132–5324） | **适合**（主题最鲜明） | 高风险高回报：先过 224u 断口（北侧钢梁可走），再在无掩体桥面守 16s 两波；背后是断口（Charger 冲撞可把玩家推回缺口方向），压力最大；西侧 5324 补给簇与锚点 5700 距离 450u（3D），加入 4 件后 5324 处聚集 6 贴线（见 §2.4） |
| 起点/终点坡道（c1 640–2176、c3 384–1152） | 坡面 z 随 x 变化、无掩体 | 不适合 | 坡上 floor z 不是 0，会引入贴地/容差复杂度；靠近出生/出口 |
| 桥塔脚与横梁（c2 x≈2048、7168） | z=120..160 有横梁横跨桥面，塔腿在护栏外 | 不适合 | 净空 120u、视觉混杂；信标易被横梁遮挡 |
| 检修门架（toll_gantry，c1 8144 / c2 8656 / c3 8976）与出口门 | 门架立柱在 y 18..36 / 496..514；出口触发在 total−96 一带 | 不适合 | 离出口太近，守完即撤离，无风险回报；立柱在圈缘会挡奖励 |
| 桥下检修道（c2 y 486..516，z −64） | 30u 宽格栅，位于北护栏内侧下方 | 不适合 | 与桥面 z 差 ≈100u，若锚点 y 靠近北侧会被 ±100 容差误算入区（取 y=224–250 中线时 dy≥236 > 120，安全） |

---

## 2. 设计方案：「桥面检修闸应急守点」（bridge 主题，风险回报守点）

设计原则：机制骨架沿用 R696/R697 已实机验证的口径（半径/时限/波次/复位/4 件套/信标/贴地），**只做点实体 + 外层 VScript，零世界刷体改动**；主题（名称/文案/位置/信标）专门针对桥面做区分（§3）。

### 2.1 参数（与已写入实现一致，经代码核对）

| 参数 | 值 | 依据 |
|---|---|---|
| 守点区 | 圆形 r = **120u**（XY 平面），z 容差 **±100u**（相对 floor_z，玩家原点≈脚底上方 36u） | `bridge_gameplay.nut` L14–15；`make_bridge_alone.py` L133 |
| 守点时长 | **16 s**（圈内计时，离圈暂停/清零） | L135；脚本 L16 |
| 波次 | 守点开始后 **第 1 s、第 8 s** 各 1 次 `director.ForcePanicEvent`（强制尸潮，不依赖 NAV 属性） | L138；脚本 L273–288 |
| 复位 | 全员离区连续 **6 s** → RESET（保留 RESET 计数），复位后 **8 s** 冷却才能再触发 | L136–137；脚本 L17–18 |
| 奖励 | **4 件套一次**：`weapon_autoshotgun`（真武器实体）+ `weapon_ammo_spawn` + `weapon_first_aid_kit_spawn` + `weapon_pipe_bomb_spawn`（后三件 `spawnflags=2, count=1`） | L141–152 |
| 奖励落位 | 锚点 y=安全带，沿 X 偏移 **−84 / −28 / +28 / +84**（最大散布 **84u ≤ 120u**），z = 0 − hull_min.z + 0.25 → 2.54 / 1.41 / 0.43 / 5.15 | L134、L139、L921–939 |
| 奖励基线验证 | 统计半径 360u、z 区间 floor−80..floor+200；DONE 时 `delta = total − base_reward` 必须 = 4 | 脚本 L19、L224 |
| 实体数 | 9 个机关点实体（info_target/ambient_generic×2/env_shake/point_servercommand/env_sprite/point_template/env_entity_maker/logic_script）+ 4 个奖励模板实体 = 13，**全部无碰撞** | L962–990；参照 R697 §5 |
| 贴地公式 | `origin.z = 顶面 z − hull_min.z + 0.25`（hull_min 见 `urban_supplies.mjs` L33–55：autoshotgun −2.29、ammo −1.16、firstaid −0.18、pipe −4.90） | R669/R696/R697 已实机 |
| VScript | `tool/vscripts/bridge_gameplay.nut`（10,899 B，三图共用；坐标运行时从 `bridge_mech_zone` 读，不写死关卡）；`logic_script targetname=bridge_mech_script, vscripts=bridge_gameplay` | 脚本 L1–3；L988–990 |

### 2.2 桥面锚点（三关）

**（A）仓库当前实现（主代理已写入，L128–155）**：`R698_ANCHOR_X = {1: 5100, 2: 4920, 3: 5700}`，`R698_ANCHOR_Y = 224`，`anchor_z = 36`，floor_z = 0。

**（B）我的只读复核（`check_impl_r698.py` → `check_impl_r698.json`）**：

| 图 | 锚点 (x,y) | 基线 512 聚集 | 加 4 件后最大聚集 | 最近既有补给（3D） | 掩体/断口/触发器避让 | 判定 |
|---|---|---|---|---|---|---|
| c1 | (5100, 224) | 6（worst 4448,472） | **6** | 450.0u | 0 掩体冲突；距 cresc 触发盒净距扣 r 后 **+332u**；距 tank 触发 **+1703u** | 通过（红线内） |
| c2 | (4920, 224) | 6（worst 640,472） | **6** | 430.0u | 0 掩体冲突；距 cresc 触发盒净距扣 r 后 **+112u**；距 tank **+2292u** | 通过 |
| c3 | (5700, 224) | 4（worst 200,472） | **6**（worst 5324,472：基 5132/5228/5324 + 奖励 5616/5672/5728） | 450.4u | 0 掩体冲突；距断口危害条（止于 4928）扣 r 后 **+652u**；距 cresc +2484u；距 tank +1512u | 通过（贴线 6） |

（A）与（B）均满足：**512u 聚集 ≤6、奖励散布 ≤120、避让既有补给 ≥118u（实际 ≥430u）、不改世界碰撞**。注意 c1/c2 基线本来已是 6（c1 段在 4080–4640、c2 段在 200–832），本机制的 4 件都不在这些贴线段附近，最大聚集没有变坏；c3 由 4 变 6 是「基线 3 + 贴站奖励 3」，仍在红线内。

**（C）我独立扫描得到的备选锚点（`probe_bridge_r698.py` 全桥 64u 步长扫描 + `probe_anchor_r698.py` 复算，y=250、各自偏移不同）**，当主代理若要留更大余量/换位置时可用：

| 图 | 备选锚点 (x,y) / frac | 候选理由 | 4 件奖励落点（x,y） | 加 4 后最大聚集 | 最近补给 | 备注 |
|---|---|---|---|---|---|---|
| c1 | **(6272, 250)** / 0.7206 | 桥头堡 arena 东半，圈内自带北车掩体角（6288–6392×272–370） | autoshotgun (6272,250)、ammo (6212,190)、firstaid (6352,170)、pipe (6352,240) | **6**（基线最坏仍是 4448 段） | 530.6u | 离 cresc 触发盒 560u，离 tank 691u |
| c2 | **(4820, 250)** / 0.523 | 主跨跨中偏西，避开了 4528–4688 cresc 盒（圈西缘 4700，留 12u） | autoshotgun (4820,250)、ammo (4800,190)、firstaid (4830,175)、pipe (4760,200) | **6** | 530.6u | 圈内可蹭北车（4880–4940×272–370）掩体角；注意 12u 余量很薄 |
| c3 | **(5824, 250)** / 0.6319 | 断口以东 896u 开敞桥面，零掩体 | autoshotgun (5824,250)、ammo (5764,190)、firstaid (5890,200)、pipe (5824,140) | **5** | 547.1u | 比现实现（5700）距西侧 5324 补给簇更远，聚集只到 5 |

**建议（学习线建议，非主代理裁定）**：若想给 c3 留余量，可把 c3 锚点从 5700 移到 5820–5900（例如 5824），并把奖励 X 偏移改到「锚点 ±84 且不越过 5880」；c1/c2 现实现已通过红线，维持即可。另建议生成期把「锚点到最近既有补给 ≥150u」也写成硬闸门（R697 §4.4 建议，现实现只硬卡了奖励点 ≥118u，锚点 430–530u 实际远高于 150，但换位置时需要闸门保护）。

### 2.3 平衡红线核对（学习线口径）

| 红线 | 要求 | 现实现复核 | 结果 |
|---|---|---|---|
| 512u 聚集 | ≤6（含新奖励） | 6 / 6 / 6（基线 6 / 6 / 4） | 通过（c1/c2 贴线、c3 贴线；不得再往这几段加补给） |
| 奖励散布 | ≤120u | 84u | 通过 |
| 避让既有补给 | 生成器硬闸门 ≥118u（建议锚点 ≥150u） | 奖励点最近 ≥430u；锚点 ≥430u | 通过 |
| 出生 600u 占比 | ≤0.25（R661-10） | 0.125 / 0.185 / 0.148 | 通过 |
| 随机池 | 0 | 0（无 `weapon_item_spawn`，未引入随机） | 通过 |
| 件数/密度 | 参考 metro 23 件、city 22–23、outdoor 21；bridge 24/27/27 | 密度 2.78 / 2.95 / 2.95 件/1000u（低于 city 最密 3.97、island_c1 4.07） | 可接受；c2/c3 比 metro 多 4 件属基线本身 23 件，建议在报告中单列说明，不裁 |
| 不改世界碰撞 | 只加点实体 + VScript | 13 点实体 + logic_script；无 box/brush 新增；NAV 可复用（仅补 bspSize 头） | 需重建后复核（未确认） |

### 2.4 风险点（未确认，待实机）

1. c3 锚点 5700 与西侧补给簇（5132–5324）的 512u 关系贴线：5324 处聚集 =6，若未来主代理调整 5324 簇的任一位置/新增物品就会破线。
2. c2 上层桁架走道 z=330 正压在锚点(4920,224)上方：玩家在上层走道 z≈366、桥面玩家 z≈36，z 差 330 > 容差 100 → 不会误触；**但信标灯放在 anchor_z+160 = 196，正好在走道下方 134u**：从正下方抬头拍不到（被 330 格栅挡），需要从东/西侧平视拍；见 §4.4。
3. c2 锚点 (4920,224) 对应 cover_row 位置：北车 4880–5056×272–372、南车 4640–4816×40–140，锚点与 4 件奖励（y=224）均在南北车之间空隙，无掩体冲突（已复核 cover_hit=0）；但圈 r=120 会覆盖北车西南角（可当掩体用，属设计正收益）。
4. c3 守点区在断口以东 772u（圈西缘 5580 距危害条末端 4928），不会与断口跳落区重叠；但玩家被波次逼退到断口方向存在「被推回缺口」风险——属主题风险而非 bug，必须实机确认 BOT 不会在断口失足。
5. 未确认项见 §5。

---

## 3. 与既有 city / island（outdoor）守点模板的主题区分

既有模板（来源：`_r696_study\study.md`、`_r697_study\study.md`、`r696/r697` 报告、`urban_supplies.mjs` L780–960、`outdoor_gameplay.nut`）：

| 维度 | metro（R661） | city（R696） | outdoor/island（R697） | **bridge（R698，本文建议）** |
|---|---|---|---|---|
| 机制点实体前缀 | `metro_mech_*`（另有专用 metro 逻辑） | `city_mech_*` | `outdoor_mech_*` | **`bridge_mech_*`**（已实现：zone/alarm/bell/shake/cmd/beacon/tpl/maker/script/reward_1..4） |
| 脚本文件 / 全局前缀 | metro_gameplay.nut | city_gameplay.nut | outdoor_gameplay.nut / `R697_` | **bridge_gameplay.nut / `R698_`** |
| 日志前缀 | `[R661][METRO]` | `[R696][CITY]` | `[R697][OUTDOOR]` | **`[R698][BRIDGE]`**（已实现） |
| HUD 文案（say） | — | city 文案（信号塔） | `[OUTDOOR] ...` | **`[BRIDGE] ...`**：待机/激活 `Maintenance lock armed! Hold the deck for 16s for the emergency cache.`；复位 `Lock signal lost. Bay resets in 8s - return to retry.`；波次 `Horde on the deck! Stay inside the maintenance bay.`；完成 `Lockdown cleared! Emergency cache unlocked.`（已实现） |
| 主题名 | 应急供电闸 | 应急信号塔 | 野地应急气象站 | **桥面检修闸 / 桥面检修锚（Maintenance Lock）** |
| 位置（每图锚点） | metro 站台/地下 | city 街面，frac 0.84/0.83/0.55 一带 | outdoor 路面空地，frac≈0.50–0.51 | **c1 桥头堡硬仗场地（5100 ≈ 桥头堡 arena 中段）、c2 主跨跨中（4920，双塔之间）、c3 断桥缺口以东开敞桥面（5700）** —— 全部 y=224 桥面中央安全带 |
| 信标（env_sprite） | 毒气/门控各自 | 琥珀→红→绿（255,160,48 / 255,72,48 / 96,255,120），`sprites/light_glow03.vmt`，scale 1.5，anchorZ+160 | 同 city 口径 | **当前已实现与 city 完全相同（配色、模型、scale、高度、`ambient/alarms/alarm1.wav` + `level/timer_bell.wav`）→ 主题区分不足**。建议（未确认、未改仓库）：待机冷青蓝 `64,160,255`、守点红 `255,48,32`、完成青绿 `64,255,200`；激活音 `ambient/alarms/klaxon1.wav`（「桥梁检修警报/道口警铃」），完成音 `ambient/machines/hydraulic_1.wav`（绞盘/闸机，或 `ambient/alarms/train_crossing_bell_loop1.wav`）；后三者本机游戏目录 `left4dead2\sound\` 下实测文件存在（loose 文件） |
| 特效/震屏 | — | 同口径 | 同口径 | 同口径（amplitude 7、freq 85、dur 1.4、radius 1100） |

结论：bridge 已实现的主题区分落在**名称（bridge_mech_*）、脚本名、日志/文案前缀、三处桥梁地标位置（桥头堡/主跨跨中/断口东段）**；**信标配色与音效当前沿用 city 口径**，若主代理认可用「桥梁检修闸」主题，建议改配色/音效（见上表），否则需在报告中说明「配色三战役统一」的口径。

---

## 4. 验收判据与实机探针步骤

### 4.1 静态/生成器闸门（无游戏）
1. 生成 `bridge_c{1,2,3}.vmf` 后：13 个 `bridge_mech_*` 实体齐全、11 个奖励/机关实体无碰撞（只点实体）；`logic_script vscripts=bridge_gameplay`；`point_template.bridge_mech_tpl` 有 `Template01..04`，`env_entity_maker.bridge_mech_maker.EntityTemplate=bridge_mech_tpl`；**不与 `bridge_arm_tpl`/`bridge_arm_maker`/`logic_auto` 有任何绑定**。
2. 侧车 `bridgeHoldoutMechanism`：anchor=(5100/4920/5700,224,36)、floor_z=0、zone r=120、hold 16、leave 6、cd 8、waves [1,8]、rewards 4 件 z=2.54/1.41/0.43/5.15、`clusters.post_512_max ≤6`、`reward_scatter_max=84≤120`、`min_dist_to_baseline ≥118`。
3. 世界几何 0 变更：world lump 与 R691 基线逐刷体比对（`compare_bsp_geometry_r697.py` 可复用）；NAV 复用 R691 基线 + 头 `bspSize` 对齐（或重新 navgen 双遍）。
4. 成品 VPK：条目从 23 → 24，新增 `scripts/vscripts/bridge_gameplay.nut`（R691 包内原无 scripts 目录）；`missions\bridge.txt` 不改。
5. 控制台静态文字检查：console 无 `Couldn't find script`、无 `SCRIPT ERROR`。

### 4.2 实机探针判据（沿用 R697 `run_probe_r697.py` 口径）
日志判据（`[R698][BRIDGE]` 行，三关至少 c2、c3 必测；建议三关都跑）：
- `script_loaded` 出现 1 次；`state=IDLE ready=1 center=<anchor x>,<anchor y>,0 hold=16 base_reward=0`（基线 360u 内无既有补给，预期间 0）；`state=DISABLED` 不得出现。
- 首次入圈：`state=ACTIVE hold=0 waves=0`；`wave=1 fired hold≈1`（±0.5s）；`wave=2 fired hold≈8`（±0.8s）；两波后 6s 采样 `wave=1/2 infected=` 大于 0（尸潮实际刷出）。
- 中途全员离区：`state=RESET reason=left_zone resets=1`；8s 冷却后二次入圈：再次 `state=ACTIVE hold=0 waves=0`、`wave=1 fired`（active_count ≥2、wave1 fired ≥2、wave2 fired ≥1）。
- 守满：`state=DONE hold≈16.0 waves=2` 只 1 次；`reward_spawn_requested=1 reward_entities=4 nearby_total=4 result=PASS`。
- `no_script_error`（console 无 SCRIPT ERROR / ERROR）、`no_fatal`（无 Engine Error / crash）。
- 图像帧：`hold1`、`hold2`、`done`、`beacon_up`（信标颜色：蓝→红→绿，或按最终裁定配色）；守点帧需能看到桥面与信标；`done` 帧 4 件奖励可见。
- 奖励拾取验证：可复用 R691/R697 的 EF_NODRAW 检查口径确认 4 件均可拾取（`weapon_pedestal`/`weapon_awp` 等 NODRAW 坑不适用，但 spawner 缺 `count=1` 会 NODRAW，须核）。**未确认**：本实现 4 件同样给 `spawnflags=2 count=1`。
- 探针完妆：`console.log` 检查在键控前（用户偏好）；残留进程=0；addons 归档/恢复；shots 归档到本轮目录；屏幕尺寸帧后核信标未被上层走道遮挡（c2）。

### 4.3 探针步骤（建议顺序）
1. 读 `console.log` 尾部确认上一轮无未清错误；确认 L4D2 进程 0 个。
2. map `bridge_c1`（或 cp）→ 等 `[R698][BRIDGE] state=IDLE ready=1 ... base_reward=0`（时间窗 ~15s）→ 全队传送进圈（VScript `SetOrigin` 逐幸存者偏移 28u）→ 8s 内确认 `ACTIVE` + `wave=1` → 保持站圈（若 BOT 离圈可循环拉回）→ 等 `DONE ... result=PASS` → 截 hold/done 帧 → 全队移出 280u → 等 `RESET` → 8s 后回圈 → 等第二 `ACTIVE` → 用 `SetOrigin` 把全队移出并保持 7s 确认 `RESET resets=2` 或退出（可选）→ `AimBeacon` 截信标帧（c2 平视拍摄，见 §4.4）→ 退图。
3. 同法 map `bridge_c2`、`bridge_c3`。c3 进图先确认断口可走（BOT 是否经钢梁过缺口）再跑守点；c1 可顺带确认 crescendo 是否在守点前已触发（c1 cresc 5632 圈外，互不干扰）。
4. 探针实现参照 `_r697_work\run_probe_r697.py`（实体传送、日志等待、截图、归档、清理），`_r697_work\run_console_retest_r697.py`（启动级复测）、`_r697_work\audit_r697_static.py` 改造为 `bridge_*`。

### 4.4 探针特有坑
- **c2 信标拍摄**：`bridge_mech_beacon` 在 (4920,224,196)，其正上方 z=330 是上层桁架走道（y 206–326，x 1280–7936），从正下方抬头（pitch 很大）会被格栅挡住 → `AimBeacon` 要站在锚点东/西 350–450u、y≈224 的桥面平视略抬（pitch 约 +10~20°）拍；或在 c1/c3（无上层走道）做信标特写。
- **c2 上层走道误判**：容差固定 100，不要越界调整；若有人把 `R698_ZONE_TOL` 调到 ≥300，走道玩家会被算入圈内（z 差 330）。
- **c3 断口**：圈（5700±120=5580–5820）距危害条/缺口 652u；探针传送时不要直接把 BOT 传到缺口内（`SetOrigin` 到缺口会掉进 GORGE 死掉）；跨缺口用沿桥走的路线点。
- **c1 已有 crescendo/tank/exit 三个 trigger_multiple**：探针用 VScript 传送时若经过 5552–5712 会提前触发 crescendo（属正常游戏事件，不影响守点日志，但会让探针帧混乱）→ 传送点直接从 x≥5800 附近开始。

---

## 5. 常见坑清单（VScript/实体/工具链）

1. **`Entities.FindByClassname(null, "player")` 含特感（team=3）**：必用 `GetTeam()==2` 过滤幸存者，且 `GetTeam()` 调用放 try/catch（R697 §5 实机踩过；脚本 L95–97 已按此实现）；否则 Charger/Spitter 站位会被当作「有人在圈内」，导致永不 RESET/计时错乱。
2. **`SetAbsOrigin` 在 L4D2 VScript 不存在**：用 `SetOrigin(Vector(...))`；`setpos` 控制台只移动主机→BOT 仍在圈内 → RESET 永不触发；探针必须遍历 `player`（team=2）逐个 `SetOrigin` 并错开 28u，日志 `TELE_ALL`/`PLAYER_POS` 便于复核（R697 `run_probe_r697.py` L135–147 已实现）。
3. **`DontMerge`：本地源码未找到同名键/接口（置信度 <7，未确认）**。在 `l4d2_src\l4d2_src-main\game\server` 全量 grep `DontMerge/dontmerge/dont merge` 为 0 条；`point_template.cpp` / `env_entity_maker.cpp` 里也没有。若主代理所指是「模板本体与 ForceSpawn 实例重复/合并」，对应口径是 `point_template` 的 spawnflags：`0x1 SF_POINTTEMPLATE_DONTREMOVETEMPLATEENTITIES`（保留模板实体）、`0x2 SF_POINTTEMPLATE_PRESERVE_NAMES`（保留名字）——**本机关必须留空 spawnflags**（模板原体在开图时被移除，仅 ForceSpawn 时生成 1 份）；并在探针里用 `base_reward` 基线差验证：DONE 前 `nearby_total=base_reward`（预期 0），DONE 后 =base+4。若主代理另有所指，请以主代理口径为准并回告我修正。
4. **`env_sprite` 颜色**：`rendercolor` 必须是 4 分量且 `renderamt=255`，VBSP 实体键按字母排序（`renderamt` 先于 `rendercolor`）3 分量会被清 alpha；运行时不能用 `ColorRedValue` 等输入（会把 alpha 清零，R656 实机结论，脚本 L44–73 已用 NetProps 直接写 `m_clrRender` 整数打包 + `m_nBrightness=255`）；待机色必须在首帧 `IDLE` 日志前重设一次（因 VMF 键排序清除）。
5. **`ForceSpawn`/`ForcePanicEvent`**：`EntFire` 需 5 个参数（`null` 结尾）；`director.ForcePanicEvent` 是官方 info_director 输入（相比 console `director_panic` 更可靠）；波次 1/8s 与守点 16s 的关系要防「DONE 同帧再判 wave」（脚本用 CHECK 时间戳）。
6. **`spawnflags=2` + `count=1`**：`weapon_*_spawn` 缺 `count=1` 在 `itemweaponspawn.cpp:145–155` 会给投掷物加 EF_NODRAW（可见不可拾取）——R691 才修的坑，新奖励 4 件必须带齐（L147–152 已带）。
7. **bridge 已有模板名冲突**：`bridge_arm_tpl`/`bridge_arm_maker` 被 `logic_auto OnMapSpawn` 调 `ForceSpawn`（6 把开图枪）；守点模板另起名字（`bridge_mech_tpl/maker`），且**开图逻辑绝不能挂到守点 maker**，否则 4 件套开图即刷。
8. **VScript 共用与坐标不写死**：三图共用 `bridge_gameplay.nut`，首帧从 `bridge_mech_zone` 读 (x,y,z)，`floor_z = zone.z − 36`；`R698_WAIT_START` 超时（zone 未装配）→ `state=DISABLED reason=missing_zone`（脚本 L162–195），这个分支在正常图不应出现。
9. **floor/坡道与 z**：桥面水平段 z=0；生成器侧 `R698_DECK_SPANS` 已限定 c1 (2176,8704)、c2 (0,9216)、c3 (4832,9216) 且 y 136–272 ± 24 边距（L153–154、L873–880），锚点/奖励都远离坡道。
10. **NAV/bspSize**：只加点实体后 BSP entities lump 变长、NAV 头里 `bspSize` 需同步补丁（R696/R697 同口径，脚本 `r512_nav_patch_bspsize.mjs` 类工具），否则导航加载报错；本机已验证「只加点实体」不改 world lump。
11. **自动测试前置**：先读 `console.log` 确认无报错再开始键控（用户偏好）；探针使用 `-novid -condebug -nopause -nocef -nogameoverlay` 与 `-console`；残留进程为 0 才跑（R697 `active_processes()` 拒绝机制）；结束后恢复/归档 addons。
12. **c2 检修道与上层走道**：锚点 y=224 时与检修道(y 486–516) dy=262 > r=120、与上层走道 z 差 330 > 100；若换 y=224→(y 240+) 或把 r 加到 >262 会碰到检修道，红线不能动。
13. **声音文件**：`ambient/alarms/alarm1.wav`、`level/timer_bell.wav` 已在本机游戏目录确认存在（当前实现用）；备选 `ambient/alarms/klaxon1.wav`、`ambient/machines/hydraulic_1.wav`、`ambient/alarms/train_crossing_bell_loop1.wav` 也在 `left4dead2\sound\` loose 文件列表中确认存在。
14. **`trigger_multiple` 触发半径**：crescendo 触发盒 x±80、y40..460、z0..160；c2 现实现锚点 4920 → 圈西缘 4800 距盒东缘 4688 = 112u；备选 4820 仅 12u，若再往西就重叠（玩家入圈前会先碰 crescendo，产生双事件）。

---

## 6. 未确认 / 待验证清单

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| U1 | 实机运行 `bridge_gameplay.nut` | **未确认** | 学习线不启动游戏、不编译；只读核对了脚本逻辑与常量，未验证真实触发/日志/奖励落点 |
| U2 | 主代理是否采纳「bridge 专属信标配色 + klaxon1/hydraulic_1 音效」 | **未确认** | 当前 `make_bridge_alone.py` L964–982 与 city 同色同音效；本文 §3 为建议 |
| U3 | `DontMerge` 确切含义 | **未确认（置信度 <7）** | 本地源码未找到同名词；按 §5-3 的「模板本体重复」口径给建议 |
| U4 | 重建后 NAV 复用/重生成 与 bspSize | **未确认** | 本轮只读，未跑 nav；按 R696/R697 口径推断可复用 |
| U5 | 实机探针（三关 `state=IDLE→ACTIVE→wave1/2→RESET→ACTIVE→DONE result=PASS`） | **未确认** | 需主代理按 §4 执行 |
| U6 | c2 上层走道是否被 BOT/玩家当作绕行路线（绕过守点圈） | **未确认** | 走道 z=330 不在容差内；若 BOT 走上去则不会触发守点（不卡关，仅 BOT 不计数） |
| U7 | c3 断口 BOT 通行（钢梁/跳跃） | **未确认** | 需实机/NAV 探针确认 BOT 能过断口；R691 正式包已有 NAV（`probe_bridge_r698.py` 只读 VMF 未解析 NAV） |
| U8 | 现有 c1/c2 基线 512 聚集 6 是否要在本轮顺手留余量 | **未确认（不在 R698 范围）** | 属 R655/R666 遗留；本次不裁，仅记录 |
| U9 | `R698_ANCHOR_X` 是否还会被主代理调整 | **未确认** | 我读取时文件带 2026-12-31 01:10 写入的 R698 实现；若之后改动，以新值为准，复跑 `check_impl_r698.py` 即可复核 |

---

## 7. 本线产物（均在 `D:\L4D2_Work\_r698_study\`）

- `study.md`（本文件）
- `sources.json`（来源清单、行号、置信度与未确认项）
- 只读探针（可复跑，不改仓库）：
  - `probe_bridge_r698.py` → `probe_bridge_r698.json`：VMF 只读解析（实体计数/补给落点/掩体笔刷/64u 候选扫描/route）
  - `probe_anchor_r698.py` → `anchor_design_r698.json`：我的备选锚点（c1 6272 / c2 4820 / c3 5824，y=250）4 件套复算，`all_pass=true`
  - `check_impl_r698.py` → `check_impl_r698.json`：只读复核仓库已写入常量（c1 5100 / c2 4920 / c3 5700，y=224，偏移 −84/−28/28/84），三图 `pass_=true`（聚集 6/6/6，最近补给 450.0/430.0/450.4u，掩体冲突 0，触发器净距均 >0）
- 复跑命令（PowerShell）：`cd D:\L4D2_Work\_r698_study; py -3 probe_bridge_r698.py; py -3 probe_anchor_r698.py; py -3 check_impl_r698.py`

---

## 8. 核心结论（一句话版）

bridge 三关当前只有 crescendo/tank/exit 三种触发类机关、无 VScript 无守点，基线补给 20/23/23 件（c1/c2 的 512u 聚集已贴线 6）、桥面中线 y≈196–272 是全程无掩体的安全带；R698 在这个安全带里做一个「桥面检修闸」16s/两波(1s,8s)/离区 6s 复位/8s 冷却/4 件套（自动霰弹+弹药+急救包+管雷）的守点机关，锚点三处分别落在桥头堡硬仗场地（c1 5100）、主跨跨中（c2 4920）、断桥缺口以东开敞桥面（c3 5700），只加点实体 + 独立 `bridge_gameplay.nut`，零世界碰撞改动；我用只读 VMF 探针独立复核：加 4 件后 512u 聚集 6/6/6 ≤6、散布 84u ≤120u、距既有补给 ≥430u、掩体/断口/crescendo/tank 触发盒全避让，红线全部通过；主题区分落在 `bridge_mech_*` 命名、`[BRIDGE]` 文案、三处桥梁地标位置，信标配色/音效当前仍与 city 相同（建议换蓝/红/青 + klaxon1/hydraulic_1，未确认采纳）；最大未确认项是实机探针与 c2 信标被上层走道（z=330）遮挡的拍摄方式。
