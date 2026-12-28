# R661 metro 可玩性 / 风险回报机关与物资平衡规则来源表

- 日期：2026-12-28
- 范围：metro_c1 / metro_c2 / metro_c3
- 主代理裁定：按用户 2026-12-27 批评（机关少、可玩性低、平衡没到位、武器物资布置未到位），本轮先完成学习与基线审计，再落地「一个可重试守点机关 + 一条伤害风险支路 + 四点保底补给」，并清掉地铁随机物资池；质量优先，不于本轮 push。
- 基线证据：`D:\L4D2_Work\_r661_work\logs\gameplay_audit_r660_baseline.json`（由 `tool/r661_metro_gameplay_audit.py` 解析 R660 VMF 得出）。

## 一、外部学习来源（S1–S8）

| 编号 | 来源 | URL | 可采信要点 | 本轮用法 |
|---|---|---|---|---|
| S1 | Valve Developer Community — L4D2 Level Design / Weapon and Item Spawning | https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning?uselang=zh | `weapon_spawn` 允许导演按一级/二级主武器分类随机；安全室武器相对 `info_landmark` 继承；可用 `info_map_parameters` / `director_solve_item_density` 控制密度 | 支持「先定角色与阶段，再决定武器层级」，不把整图交给随机池 |
| S2 | Valve Developer Community — Left4dead2.fgd | https://developer.valvesoftware.com/wiki/Left4dead2.fgd | `weapon_spawn` 有 `spawn_without_director`、`spawnflags` 等参数；`weapon_*_spawn` 有 `count`；`trigger_hurt` 每 0.5 秒造成一次 `damage`，`damagemodel` 0 为固定伤害 | 补给生成器统一 Must Exist(2)+count=1；毒气侧巷用固定每半秒伤害 |
| S3 | Valve Developer Community — Weapon_spawn | https://developer.valvesoftware.com/wiki/Weapon_spawn | `weapon_spawn` 可限制武器选择、`count` 为消失前最多发放次数；默认可能受导演邻近检查影响 | 关键枪械不用生成器，改为真实 `weapon_*` 实体避免隐身/被过滤 |
| S4 | Valve Developer Community — Weapon_item_spawn | https://developer.valvesoftware.com/w/index.php?title=Weapon_item_spawn&printable=yes | `weapon_item_spawn` 从开启的布尔池中随机选一件；实体生成后立即转换为具体 `weapon_*_spawn`，`targetname` 不保留；不同模式需模板控制 | 解释地铁基线 24–26 个通用点为何无法保证武器/医疗角色，R661 全量移除 |
| S5 | Left 4 Dead Wiki — Developer Commentary (Left 4 Dead 2) | https://left4dead.miraheze.org/wiki/Developer_Commentary_(Left_4_Dead_2) | 官方以 `weapon_item_spawn` 让导演决定是否生成及生成种类，但整体节奏仍由关卡设计师布置；官方同时用动态路径/动态警报避免背板 | 随机只做补充，不在关键保底/风险回报点使用随机物资 |
| S6 | Valve Developer Community — Left 4 Dead Design Theory | https://developer.valvesoftware.com/wiki/Left_4_Dead_Design_Theory | 灯光/明暗对比可引导玩家；地图需匹配不同水平玩家；可靠 NAV 与关卡设计同等重要；必须反复实测 | 供电闸用三色信标、侧巷用琥珀警戒带+低瓦数灯、全机关零阻挡几何 |
| S7 | Valve Developer Community — Base.fgd / Left 4 Dead 2 与 Trigger_hurt | https://developer.valvesoftware.com/wiki/Base.fgd/Left_4_Dead_2?uselang=en 、https://developer.valvesoftware.com/w/index.php?title=Trigger_hurt&action=edit | `damagetype` 1048576 为 CHEMICAL（FGD 旧名 ACID）；`trigger_hurt` 默认每 0.5 秒结算；`nodmgforce` 可关闭击退 | 侧巷毒气用 `damage=4`、`damagetype=1048576`、`nodmgforce=1`；不点燃玩家 |
| S8 | Mapcore — [L4D2] Drop Dead Gorges beta | https://www.mapcore.org/topic/14531-l4d2-drop-dead-gorges-beta/ | 成熟三方图把路线做成「快而危险/少物资」与「慢而多物资」的取舍；危险与安全空间要有节奏交替，物资需分路线布置 | 主路保底不断线；控制室（钥匙探索）、毒气侧巷（生命换火力）、B2 守点（守波换补给）三层风险回报 |

补充基线/设计参考（不作为规则强制来源）：
- L4D Wiki — Developer Commentary (Left 4 Dead)，Limited Random Weapon Placement：官方强调二级武器应稳定出现在主路径的若干候选点之一，让玩家有升级目标。对应本轮规则 R661-04：主路径后段仍保底一把二级主武器。
- R655 报告与 R660 报告：本仓库前两轮已确认 metro 基线 45/45/43 个补给实体中随机通用点 26/26/24 个，缺少医疗包与投掷物的确定性供给。

## 二、R661 规则表（R661-01..10）

| 编号 | 规则 | 量化口径 | 依据 |
|---|---|---|---|
| R661-01 | 主路径先保底，再谈风险回报 | 主路径（起点安全屋→首段拐角→枢纽→后段拐角→终点安全屋）始终不依赖钥匙、机关或支路；无单向掉落、无新增阻挡刷体 | S6、S8 |
| R661-02 | 地铁物资全确定性，不走导演随机池 | `weapon_item_spawn` = 0；所有 `*_spawn` 补给必须是 Must Exist(2) 且 `count=1`；四把关键枪用真实 `weapon_*` 实体 | S1、S2、S3、S4 |
| R661-03 | 每图固定 23 个补给实体，按角色分配 | 枪 7（起点 SMG/泵动霰弹/手枪 = T1×2+副武器 1；后段二级 4 = 控制室猎枪、侧巷自动霰弹、守点 M4、拐角沙漠步枪）；弹药 6；急救包 4；止痛药/肾上腺素 3；投掷物 3（管雷 2 + 燃烧瓶 1）；治疗合计 7 | S1、S8 |
| R661-04 | 主路径二级升级不能被概率吞掉 | 枢纽后段隧道拐角必有 `weapon_rifle_desert` + 弹药；即使玩家完全跳过钥匙房/机关，也有 T1→T2 的稳定成长 | S1、S2、官方二级武器主路保底惯例 |
| R661-05 | 防软锁四节点保底 | 起点安全屋 4 件（T1×2+手枪+急救包）；枢纽前隧道拐角 2 件（弹药+管雷）；枢纽后隧道拐角 2 件（二级步枪+弹药）；终点屋门外 2 件（急救包+弹药，沿门向 330u+横向 ±120u，距终屋中心 351u，在 ±300 换图触发区外留 51u）；共 10 件主路保底 | S6、S8；用户对「卡关/缺物资」容忍度为零 |
| R661-06 | 风险回报 A：B2「应急供电闸」守点 | 位置 B2 西南靠西墙/WS 折返梯西沿中点 `(hx−HW+round((HW−K(506))/2), hy−K(230))`，240×220u 供电区距西墙与梯井各留 20u+；原西南长椅南移至 `hy−K(390)` 让位；距 B3 废车厢南车 3 件 ≤300u、北车 1 件 >530u，512u 聚集实测 6；踏入供电区启动；守 16 秒、第 1/8 秒各一发 `director.ForcePanicEvent`；完成 `ForceSpawn` 奖励 4 件（`weapon_rifle`+弹药+急救包+燃烧瓶）；离开 6 秒复位、冷却 8 秒、可无限重试；奖励只发一次；零阻挡笔刷 | S2、S6、S8；沿用 R656 已验证 `ForcePanicEvent`/`ForceSpawn`/信标链路 |
| R661-07 | 风险回报 B：B1「毒气检修巷」伤害支路 | 侧巷东段 `trigger_hurt` 体积北沿缩至 `ry0+8` 避开 c3 墙面海报板：`damage=4`/0.5s = 8 HP/s，`damagetype=1048576` CHEMICAL，`nodmgforce=1`；危险带约 240u，横穿约 1.1–1.5 秒（约 8–16 HP）；停留 6 秒约 48 HP；奖励 `weapon_autoshotgun`+弹药+肾上腺素；西侧常开洞口是零伤害绕行口，北侧钥匙门保持 `wait=-1` 解锁后不关闭 | S2、S7、S8 |
| R661-08 | 钥匙房是探索奖励，不是通关门槛 | 控制室（青卡）：`weapon_hunting_rifle`+弹药+止痛药；侧巷门（琥珀卡）：解锁后可绕行；两门初始锁定但永不反锁；主路完全绕开两门仍可通关 | S6、S8 |
| R661-09 | 机关可读、可验证、可失败重来 | 信标三色：琥珀待机/红守点/绿完成（`rendermode=5` + `renderamt=255`，NetProps 直写防透明）；侧巷琥珀警戒带+低强度警示灯；日志固定前缀 `[R661][METRO]`，完成 0.8 秒后统计奖励实体，≥4 为 PASS | S6、R656 实机经验 |
| R661-10 | 平衡验收红线 | 每图 23 个补给、随机点 0、非 Must Exist 生成器 0、枪 7（T2=4）、弹药 6、急救包 4、治疗 7、投掷物 3、512u 聚集 ≤6、出生 600u 占比 ≤0.25；三关一致 | R655/R660 基线与 R661 设计预算 |

## 三、R660 基线 vs R661 计划（数字口径）

| 指标 | R660 基线 c1/c2/c3（实测 VMF） | R661 目标（三图一致） | 说明 |
|---|---|---|---|
| 补给实体总数 | 45 / 45 / 43 | 23 / 23 / 23 | 含 4 件守点奖励模板；开图可见 19 件，守点完成后 23 件 |
| `weapon_item_spawn` 随机点 | 26 / 26 / 24 | 0 / 0 / 0 | 全部改为明确角色物资 |
| 非 Must Exist 补给生成器 | 10 / 10 / 10 | 0 / 0 / 0 | 包含原 5 步枪 + 3 弹药 + 2 止痛药 |
| 枪支（实际 + 生成器） | 9 / 9 / 9（T2 含 5 个不稳定 rifle_spawn + 猎枪） | 7 / 7 / 7（T2=4，全真实枪实体） | 起点 3 + 控制室 1 + 侧巷 1 + 守点 1 + 后段拐角 1 |
| 急救包 / 治疗合计 | 2 / 7 | 4 / 7 | 急救包保底提升 |
| 投掷物 | 0 确定性 | 3（管雷 2 + 燃烧瓶 1） | 补足清尸潮/守点手段 |
| 512u 最大聚集 | 8 / 7 / 7 | ≤6（实测 6 / 6 / 6） | 守点奖励设于 B2 西南靠西墙/WS 梯之间并南移长椅让位，与北侧废车厢、控制室、毒气侧巷均拉开 >512u |
| 终点补给可领取性 | 终点换图触发罩住整屋（范围 ±300） | 终点屋门外沿门向 330u+横向 ±120u（距中心 351u） | 仍在 ±300 触发区外留 51u，且避开 c2 站厅玻璃隔断墙，避免进屋即换图导致物资不可拿，同时审计仍归 end 区 |

基线数据来自 `r661_metro_gameplay_audit.py --mode baseline` 对 R660 构建 VMF 的解析；R661 目标为严格验收口径，最终实测值以 `gameplay_audit_r661.json` 为准并写入主报告，不预先当成实测。