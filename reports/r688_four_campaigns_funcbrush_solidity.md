# R688 精修轮：四战役 `func_brush` 无效 `solid` 键清零 + 实机发现并修复 `trigger_hurt` 触发过滤位（wheat / maze / island / metro）

> 日期：2026-12-30（Asia/Shanghai）；轮次类型：L4D2 精修自动巡航 R688（本地 Windows 执行）；总体信心指数：9.2/10（静态审计与实机探针证据链完整；未做全图 BOT 走图，残余风险见 §5）。

## 0. 角色归属（用户要求 / 主代理裁定 / 子代理建议）

- **用户要求**：按 R687 只读审计，修正四个生成器里 `func_brush` 的无效 `solid` 键（wheat 5 处水田、maze 2 处地刺、island 2 处海面、metro 2 处 keycard/warnstrip）；逐战役独立重建、NAV 生成、静态与实机验证后更新正式包；完成报告/统计/隐私/本地提交/STATE+QUEUE/释放门禁；每轮至少安排一条只读学习线；质量优先，不设时间和额度上限，本地提交不推送。
- **主代理裁定**：
  1. 实机探针发现 `trigger_hurt spawnflags="0"` 会让玩家被触发过滤位全部过滤（伤害恒为 0），判定这是实测暴露的玩法缺陷，R688 一并修正为 `spawnflags="1"`（Clients），并重重建 maze/metro 与重跑其 NAV；不把“掉血失败”留作已知问题。
  2. 四战役全部由当前生成器完整重建，不在旧 canonical 产物上做局部修补；重建相对 R682 canonical 产生的生成器漂移逐项如实列明（§3.4、§5），只要不影响 R688 验收、NAV 主连通与 console 复测即接受为漂移记录。
  3. island c3 的边界属性区 1 个 area 中心在 region 外 5.39u、但重叠 39.2%（19.61u），且 `outside_low_overlap=0`、`grazing=0`，判定为可接受的边界态并列残余观察。
  4. metro c1/c2/c3 `trigger_hurt` 毒气与 maze 全部伤害体同样修复；`wheat`/`island` 无 `trigger_hurt`，不改。
  5. 本轮只本地提交，不推送远端。
- **子代理建议（只读学习线）**：学习线给出 `func_brush` 的 `Solidity` 语义（0 Toggle / 1 Never Solid / 2 Always Solid）、VMF/BSP 成对审计、NAV 独立重生成与碰撞/属性核验、以及“物理碰撞与 NAV 验证分开、优先 BOT 走图”的建议。主代理采纳静态 VMF/BSP 成对审计、VMF 多重集差异、NAV+属性区审计、游戏内 VScript 射线/下落/掉血探针；未在本轮执行全图 BOT 走图，列为残余风险（§5）。

## 1. 范围与结论

本轮共改 3 个生成器源码文件（`tool/coord2map.mjs`、`tool/make_maze_alone.py`、`tool/lib/metro.mjs`），总 diff `+43 / -19`（全部带中文注释，见 git）。

| 项目 | wheat | maze | island | metro | 合计 |
|---|---:|---:|---:|---:|---:|
| `func_brush` 失效实体修正数（VMF/BSP 实测） | 33（仅 c2） | 18（5/4/9） | 297（99×3） | 9（3/3/3） | **357** |
| `func_brush` 残余无效 `solid` 键 | 0 | 0 | 0 | 0 | **0** |
| `func_brush` 非 `solidity=1` 实例 | 0 | 0 | 0 | 0 | **0** |
| 实机探针发现的 `trigger_hurt` 修复实体数 | 0（无） | 20（5/4/11） | 0（无） | 3（1/1/1） | **23** |
| 实机碰撞/伤害/下落探针 | 通过（c2） | 3/3 通过 | 3/3 通过 | 3/3 通过 | **10/10 通过** |
| 12 关 VPK console 复测 | 3/3 PASS | 3/3 PASS | 3/3 PASS | 3/3 PASS | 12/12 PASS |

**核心结论**：

1. R688 原定 357 个 `func_brush` 的 `solid` 无效键已在 VMF 与最终 BSP 两处全部清零，全部为 `solidity=1`（Never Solid，视觉可见但不阻挡移动/子弹）；metro c3 既有的 10 个 guide `func_brush` 同步审计为 `solidity=1`，故全图 13 个全部合规。
2. 实机探针进一步证明：旧生成器给 `trigger_hurt` 写 `spawnflags="0"` 时，`PassesTriggerFilters` 把玩家完全过滤，maze 地刺与 metro 毒气**实际伤害为 0**；修为 `spawnflags="1"`（Clients）并重建后，maze 三关地刺与 metro 三关毒气均实测掉血（100→91/91/94；100→92/92/92），修复覆盖 23 个实体。
3. 四个战役全部从当前生成器独立重建并重产 NAV；静态审计、VMF 差异、NAV 主连通与属性区审计、10 组游戏内探针、12 关 console 复测、VPK 全条目重打包审计、正式包更新与隐私扫描全部通过。

## 2. 源码改动

改动文件（`git diff --stat`：`3 files changed, 43 insertions(+), 19 deletions(-)`）：

| 文件 | R688 改动（均带中文注释） | 调用点 | 命中实体 |
|---|---|---:|---:|
| `tool/coord2map.mjs` | island `island_sea` 2 处（tile 分支 + 整块分支）`solid→solidity:"1"`；wheat `farm_paddy_*` 5 处（levee/mud/water/rack_post/nursery）`solid→solidity:"1"`；同步日志文案 | 7 | 297 + 33 = 330 |
| `tool/make_maze_alone.py` | `maze_spikes`、`maze_rhythm_spikes` 2 处 `solid:"2"→solidity:"1"`；另 3 处 `trigger_hurt`（`maze_hazard_*`、`maze_blade_hurt_*`、`maze_rhythm_hazard`）`spawnflags:"0"→"1"` | 2 + 3 | 18 + 20 |
| `tool/lib/metro.mjs` | `metro_keycard_*` 1 处调用点生成两类卡位 + `metro_alley_warnstrip` 1 处 `solid:"0"→solidity:"1"`；`metro_alley_hazard` 1 处 `trigger_hurt` `spawnflags:"0"→"1"` | 2 + 1 | 9 + 3 |
| **合计** | `func_brush` 调用点 11 处、`trigger_hurt` 调用点 4 处 | **15** | **357 + 23** |

说明：R687 报告统计的 `func_brush` 调用点为 11 处（`coord2map.mjs` 7、`make_maze_alone.py` 2、`metro.mjs` 2，其中 `metro_keycard_*` 一个调用点经循环生成 alley/control 两种卡位），与代码实际一致；本轮新增的 `trigger_hurt` 为 4 个调用点。

### 2.1 实机探针发现并同步修复的 `trigger_hurt` 过滤位缺陷

- **现象**：R688 首次 maze_c1 实机探针中，`maze_hazard_0` 体积内玩家血量 `before=100 / after=100`，`god=0.0`，`flags=129`（`FL_ONGROUND(1)|FL_CLIENT(128)`，无 `FL_GODMODE(0x20000)`），排除无敌与未落地。
- **根因**：L4D2 `CBaseTrigger::PassesTriggerFilters` 对玩家要求 `spawnflags` 含 `1`（Clients）或 `64`（Everything）；`spawnflags="0"` 表示不接受任何过滤类，`HurtEntity` 永远不会被调用。源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\triggers.cpp` 的 `PassesTriggerFilters` 与 `base.fgd` 中 Trigger 基类 `spawnflags` 默认值（1=Clients）一致；`trigger_hurt` 没有 `Hurt` 输入（只有 `SetDamage`），此前探针的 `EntFire(...,"Hurt")` 重试无效，已删除。
- **修复**：maze 3 个生成调用点（`maze_hazard_*`、`maze_blade_hurt_*`、`maze_rhythm_hazard`）与 metro 1 个生成调用点（`metro_alley_hazard`）统一 `spawnflags="1"`；maze `maze_rhythm_hazard` 仍保留 `StartDisabled="1"`，由既有节奏 relay 启停不变。
- **实测证据**：修复并重建后，maze c1/c2/c3 的 `maze_hazard_0` 血量 100→91/91/94，metro c1/c2/c3 的 `metro_alley_hazard` 血量 100→92/92/92；玩家落点分别为 `z=0.03125` 与 `z=-363.969`（均为站立在地板上）。修复前 metro 旧包/旧生成器同样为 `spawnflags="0"`，属 R688 附带修复的既有效果缺陷，不改变本轮 `func_brush` 验收范围。

## 3. 静态审计

所有审计均针对最终 `_r688_work\out_r688\<campaign>\` 下 VMF、BSP、NAV（已含第二轮 maze/metro 重建与 NAV 重生成）；日志在 `_r688_work\logs\`。

### 3.1 VMF / BSP `func_brush` 与 `trigger_hurt` 审计

| 战役 | 关卡 | VMF 字节 | BSP 字节 | VMF 实体 | BSP 实体 | `func_brush` 总数 | 无效 `solid` 键 | `solidity` 分布 | `trigger_hurt` spawnflags | 无效数量 |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---:|
| wheat | c1 | 3,989,146 | 23,923,284 | 801 | 170 | 0 | 0 | — | — | 0 |
| wheat | c2 | 4,410,448 | 42,090,416 | 1,832 | 231 | 33 | 0 | `1`:33 | — | 0 |
| wheat | c3 | 4,264,057 | 24,362,752 | 1,203 | 297 | 0 | 0 | — | — | 0 |
| maze | c1 | 2,149,993 | 18,812,020 | 409 | 303 | 5 | 0 | `1`:5 | `1`:5 | 0 |
| maze | c2 | 2,941,652 | 17,826,748 | 382 | 352 | 4 | 0 | `1`:4 | `1`:4 | 0 |
| maze | c3 | 4,925,025 | 27,720,696 | 449 | 413 | 9 | 0 | `1`:9 | `1`:11 | 0 |
| island | c1 | 9,414,525 | 24,087,800 | 551 | 289 | 99 | 0 | `1`:99 | — | 0 |
| island | c2 | 9,658,791 | 24,710,852 | 746 | 347 | 99 | 0 | `1`:99 | — | 0 |
| island | c3 | 9,359,099 | 23,092,568 | 747 | 354 | 99 | 0 | `1`:99 | — | 0 |
| metro | c1 | 5,184,647 | 16,618,512 | 528 | 492 | 3 | 0 | `1`:3 | `1`:1 | 0 |
| metro | c2 | 5,159,315 | 17,162,160 | 527 | 491 | 3 | 0 | `1`:3 | `1`:1 | 0 |
| metro | c3 | 5,255,960 | 18,113,936 | 562 | 523 | 13 | 0 | `1`:13 | `1`:1 | 0 |

- `func_brush` 无效 `solid` 键定义：实体键中出现 `solid`、`Solidity` 之外不存在有效键、或缺少 `solidity`；VMF 审计按同一规则检查 `solid` 键是否仍存在。四战役 12 张图 VMF 与最终 BSP 均 0 命中。
- metro c3 的 13 个 `func_brush` = 本轮修复 3 个（keycard×2 + warnstrip）+ R686/R687 既有的 10 个 guide 环/柱体，全部 `solidity=1`，无回归。
- 审计日志：`vmf_audit_{wheat,maze,island,metro}_r688.json`、`bsp_audit_{wheat,maze,island,metro}_r688.json`。

### 3.2 NAV 审计（新旧对比）

| 关卡 | 新 areas | 新分量 | 最大分量 | 主占比 | 旧 areas | 旧最大分量 | 旧主占比 | cp(0x800) | nomob(0x2000) | 0x2800 | 0x40 | BSP 大小匹配 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| wheat_c1 | 2,793 | 15 | 2,738 | 0.980308 | 2,793 | 2,738 | 0.980308 | 0 | 0 | 0 | 0 | 是 |
| wheat_c2 | 3,024 | 13 | 2,999 | 0.991733 | 3,027 | 3,002 | 0.991741 | 0 | 0 | 0 | 0 | 是 |
| wheat_c3 | 3,090 | 12 | 3,059 | 0.989968 | 3,090 | 3,059 | 0.989968 | 0 | 0 | 0 | 0 | 是 |
| maze_c1 | 495 | 5 | 482 | 0.973737 | 482 | 482 | 1.000000 | 0 | 0 | 0 | 0 | 是 |
| maze_c2 | 668 | 8 | 649 | 0.971557 | 649 | 649 | 1.000000 | 0 | 0 | 0 | 0 | 是 |
| maze_c3 | 494 | 6 | 479 | 0.969636 | 479 | 479 | 1.000000 | 0 | 0 | 0 | 0 | 是 |
| island_c1 | 2,974 | 8 | 2,951 | 0.992266 | 2,985 | 2,920 | 0.978224 | 0 | 0 | 0 | 0 | 是 |
| island_c2 | 3,689 | 18 | 3,651 | 0.989699 | 3,664 | 3,593 | 0.980622 | 0 | 0 | 0 | 0 | 是 |
| island_c3 | 3,479 | 15 | 3,462 | 0.995114 | 3,472 | 3,446 | 0.992512 | 1 | 1 | 1 | 0 | 是 |
| metro_c1 | 1,635 | 8 | 1,613 | 0.986544 | 1,635 | 1,613 | 0.986544 | 29 | 29 | 29 | 0 | 是 |
| metro_c2 | 1,576 | 10 | 1,556 | 0.987310 | 1,576 | 1,556 | 0.987310 | 17 | 17 | 17 | 0 | 是 |
| metro_c3 | 1,773 | 13 | 1,756 | 0.990412 | 1,773 | 1,756 | 0.990412 | 14 | 14 | 14 | 171 | 是 |

- **maze 新增加的面积全部是孤立小岛**：c1/c2/c3 最大连通分量分别 482/649/479，恰好等于旧 NAV 的总 area 数（482/649/479）；新增 13/19/15 个 area 全为 2–4 area 的孤立区，位于地刺视觉体表面（原实心时不可站立、改 `solidity=1` 后 navgen 在其表面生成孤岛），不与旧主走法连通，主走法 area 数未减少，未污染主连通分量。主占比因分母增加而由 1.0 变为 0.9737/0.9716/0.9696。
- **island**：三关主连通占比均上升（0.9782→0.9923、0.9806→0.9897、0.9925→0.9951），分量数 12→8、23→18、15→15；c3 保留 checkpoint 1 / nomob 1 / 0x2800 1 个；旧 c2 的 2 个 `spawn_rescue_0x10000` 位在新 NAV 中消除（属生成器重建后 spawn 属性漂移，不影响本轮海面 solidity）。
- **wheat**：c1/c3 新旧 area 与分量完全一致；c1 NAV 字节数与旧相同（3,363,528 B），c3 新 4,277,424 B vs 旧 4,277,119 B（+305 B）但 area/分量不变；c2 仅少 3 个主区 area（3027→3024，最大分量 3002→2999），主占比只降 0.000008，来自生成器重建漂移（§3.4），非 R688 solidity 修改导致。
- **metro**：三关 area 数、分量数、最大分量、主占比、checkpoint/nomob 位与旧 R687 完全一致；NAV 文件字节 c1/c3 相同、c2 新比旧小 5 B（1,364,191 vs 1,364,196），结构统计无差异。
- 所有 NAV 头 `bsp_size` 与对应最终 BSP 文件大小一致（`bsp_size_match=true`）；日志：`nav_audit_{wheat,maze,island,metro}_r688.json`。

### 3.3 `func_brush` 属性区（`nav_attr`）审计

| 关卡 | region 数 | spawn_attr 非零 area | 中心落在 region 外 | `outside_low_overlap` | `grazing` | region spawnflags |
|---|---:|---:|---:|---:|---:|---|
| wheat_c1 | 4 | 0 | 0 | 0 | 0 | `2048`, `8192` |
| wheat_c2 | 4 | 0 | 0 | 0 | 0 | `2048`, `8192` |
| wheat_c3 | 4 | 0 | 0 | 0 | 0 | `2048`, `8192` |
| maze_c1/c2/c3 | 0 | 0 | 0 | 0 | 0 | — |
| island_c1 | 4 | 0 | 0 | 0 | 0 | `2048`, `8192` |
| island_c2 | 4 | 0 | 0 | 0 | 0 | `2048`, `8192` |
| island_c3 | 2 | 1 | 1（边界态） | 0 | 0 | `2048`, `8192` |
| metro_c1 | 4 | 29 | 1 | 0 | 1 | `2048`, `2176`, `8192` |
| metro_c2 | 4 | 17 | 0 | 0 | 0 | `2048`, `2176`, `8192` |
| metro_c3 | 4 | 185 | 13 | 0 | 11 | `2176`, `32768`, `64`, `8192` |

- **island c3 边界态**：area id 9353，`spawn_attr=0x2800`，中心 `[2900.0, -300.0, 489.7]`，region `y_min=-294.61`，中心在 region 外 5.39u；但 `overlap_frac=0.392`、`overlap_short=19.61u`，`outside_low_overlap=0`、`grazing=0`，判定为边界可接受并列残余观察。对比旧 R682：旧 c1/c2 的 outside 均 0、旧 c2 曾 2 个 outside/grazing；新 c1/c2 清洁。
- **metro 新与 R687 旧属性统计逐项一致**（c1 29/1/1、c2 17/0/0、c3 185/13/11；flags 集合相同），R688 重生成未引入属性回归。
- **wheat 漂移说明**：当前生成器重建后 attr region `spawnflags` 为 `2048`/`8192`（旧 R682 canonical 曾补丁为 0），但新 NAV 中 attr 盒顶低于可行走面，`spawn_attr` 非零 area 数为 0，功能结果等同；已列入 §5 残余观察。
- 日志：`nav_attr_{wheat,maze,island,metro}_r688.json`；旧对比 `nav_attr_metro_old_r687.json`、`nav_attr_island_old_r682.json`。

### 3.4 新旧 VMF 多重集差异与生成器重建漂移

`diff_multiset_vmf.py` 忽略 id/顺序，比较完整键值多重集：

- **maze（旧 R659 → 新 R688）**：c1 仅 10 个实体变化 = 5 个 `func_brush`（`solid:2→solidity:1`）+ 5 个 `trigger_hurt`（`spawnflags:0→1`）；c2 8 个 = 4+4；c3 20 个 = 9+11。其余实体完全一致（VMF 实体 409/382/449）。
- **metro（旧 R687 → 新 R688）**：每图仅 4 个实体变化 = 3 个 `func_brush`（`solid:0→solidity:1`）+ 1 个 `trigger_hurt`（`spawnflags:0→1`）；其余实体完全一致（VMF 实体 528/527/562）。
- **wheat（旧 R682 canonical → 新 R688 生成器重建）**：VMF 实体 800/1831/1203 → 801/1832/1203（+1/+1/0）。共同变化：起点武器 `weapon_*_spawn` 改为原生 `weapon_smg`/`weapon_pumpshotgun`/`weapon_pistol`；c1/c2 各 +1 `info_target nav_flow_target`；c3 `trigger_once` 3→2（少 1 个空触发）；`info_survivor_rescue` 的 z 比旧补丁值低 4u（c1 564→560、c3 516→512；生成器设计仍为相对地板 z0+28）；attr `spawnflags` 回生成器值 `2048`/`8192`（§3.3）。均非 R688 solidity 修改引入，属生成器源码与 R682 canonical 补丁之间的既存漂移。
- **island（旧 R682 canonical → 新 R688 生成器重建）**：VMF 实体 550/745/755 → 551/746/747（+1/+1/-8）。c1/c2 各 +1 `nav_flow_target` 且武器改原生；c3 `logic_relay` 4→2（少 SurvivorPosForce/SurvivorPosRelease）、`prop_physics` 53→51、`prop_static` 373→370、`trigger_once` 3→2；c3 无 `nav_flow_target` 变化。均属既存生成器漂移，R688 的 99×3 海面刷体 `solidity` 修正同时生效。
- 差异日志：`diff_multiset_{maze,metro,wheat,island}_c{1,2,3}_r688.txt`（island/wheat 旧日志保持），重构后 maze/metro 日志已按最终源码重跑覆盖。

## 4. 实机探针与 console 复测

### 4.1 探针方法

- 脚本 `r688_collision_probe.py`：将 `out_r688\<campaign>` 的当前 BSP/NAV 复制为临时 addons；用 `srctools` 注入只读 `logic_script`（`r688_col_probe.nut`）并重新保存 BSP；用 `r512_nav_patch_bspsize.mjs` 对齐 NAV 头 BSP 大小；启动 `left4dead2.exe -insecure +sv_lan 1 ... +sv_cheats 1`；VScript 只做读状态、`TraceLine`、`SetOrigin`、读 `GetHealth`、`GetListenServerHost`，不按模拟按键、不写地图实体；日志以 `[R688_COL]` 行解析，临时地图文件事后归档到 `game_loose_archive`。
- `ColSetGod` 同时设置 `god` ConVar、发送 `god 0/1`、清 `FL_GODMODE` NetProp；受伤测试结束立即恢复无敌；`trace_ok` 要求所有预期 trace 出现、`okcall=1`、无任何 `func_brush` 命中且至少有 1 条完全无命中；探针均无 `script_errors`、`console_bad`（含 `Missing Hiding Spot`/`Corrupt navigation` 等）。

| 探针 | 结果 | 射线（clean / 其他阻挡 / `func_brush`命中） | 下落（起点 z → 终点 z） | 受伤（前→后；god/flags） | 用时 |
|---|---|---|---:|---|---:|---:|
| wheat_c2 | `ok=true` | 33 / 0 / **0** | 482.5 → 352.332（穿 `paddy_mud`） | — | 23.7s |
| maze_c1 | `ok=true` | 58 / 22（worldspawn 19、func_door_rotating 3）/ **0** | 100 → 0.03125（`spikes_drop`） | 100→91；god=0、flags=129 | 24.2s |
| maze_c2 | `ok=true` | 64 / 0 / **0** | →0.03125 | 100→91；god=0、flags=129 | 24.2s |
| maze_c3 | `ok=true` | 115 / 29（worldspawn 29）/ **0** | →0.03125 | 100→94；god=0、flags=129 | 24.2s |
| island_c1 | `ok=true` | 2 / 0 / **0** | 140 → 0.03125 ×2 | — | 28.0s |
| island_c2 | `ok=true` | 2 / 0 / **0** | 140 → 0.03125 ×2 | — | 27.7s |
| island_c3 | `ok=true` | 2 / 0 / **0** | 140 → 0.03125；140 → -73.9688 | — | 27.7s |
| metro_c1 | `ok=true` | 3 / 0 / **0** | — | 100→92；god=0、flags=129 | 21.9s |
| metro_c2 | `ok=true` | 3 / 0 / **0** | — | 100→92；god=0、flags=129 | 21.9s |
| metro_c3 | `ok=true` | 3 / 0 / **0** | — | 100→92；god=0、flags=129 | 21.7s |

说明：

- wheat_c2 的 33 条 trace 中，29 条竖向穿透 levee/mud/water/nursery/rack，4 条为 `rack_post` 横向穿柱（竖向起点在柱顶外侧会先命中 worldspawn 坡体，改为柱中部高度横穿），全部 clean；`paddy_mud_center_drop` 从 482.5 落到 352.332，穿过旧实心泥面刷体直到下方地面。
- maze 每根地刺柱按 16 条短竖线穿透柱心（c1 5 根共 80、c2 4 根 64、c3 9 根 144）；c1 有 22 条在进入柱心前命中既有 worldspawn 坡体（19）或旋转门（3），c3 有 29 条命中 worldspawn 坡体，均与旧地图既有碰撞一致；**0 条命中 `func_brush`**。`spikes_drop` 落地 `z=0.03125` 证明地刺视觉体可穿过；三关 `maze_hazard_0` 均实测扣血（7/9/6 左右，与 7HP 单次/周期伤害及采样间隔一致），证明 `spawnflags=1` 修复生效。
- island 探针点在 NAV 陆地最远的两个海面瓦片上（各距最近陆地 410–548u、210–342u、112–127u），海面 `func_brush` 体积 `z=-72..40`；射线只从 z=60 穿到 z=35（进入刷体顶面 5u 即止，避开 z≈0 的世界底面），6/6 条全 clean；下落从 z=140 落下穿过旧实心海面顶 z=40，6 个落点均到 z=0.03125 或 -73.9688（c3 第 2 点穿到海面底 z=-72 以下），证明海面不再阻挡。首次探针因射线终点取 -20 命中 z≈0 世界底面导致 `trace_ok=false`，修正终点为 z=35 后重跑通过；落点数据未变。
- metro 每图探针 3 条穿透（`metro_keycard_alley`、`metro_keycard_control`、`metro_alley_warnstrip`）全部 clean；每图在 `metro_alley_hazard` 毒气体积内站立 1.8s，血量 100→92，证明毒气 `spawnflags=1` 修复有效（4HP/0.5s 周期伤害，1.8s 内 2 跳 8HP）。
- 探针 JSON：`collision_probe_{wheat_c2,maze_c1,maze_c2,maze_c3,island_c1,island_c2,island_c3,metro_c1,metro_c2,metro_c3}_r688.json`；控制台日志 `col_r688_<tag>_console.log`。

### 4.2 12 关 VPK console 复测与肉眼复检

`run_console_retest_r688.py` 使用 `out_r688` 四套重打包 VPK，临时保管正式 addons 全部 13 项，逐套只安装当前被测临时 VPK（`-insecure` 载入），每图加载后先读 `console.log` 预检（无 `Missing Hiding Spot`、无 `Corrupt navigation`、无脚本/材质等 bad 行），预检通过后再抓窗口图，并在抓图后再次读 console 确认无新增告警。总结果：`all_pass=true`、`maps=12`、`residual_process=[]`、`addons_held=13`、`addons_restored=13`。

| 战役 | 关卡 | load/pre/post | 缺失隐藏点/Corrupt/bad | 用时 | 截图字节 |
|---|---|---|---:|---:|---:|
| wheat | wheat_c1 | true/true/true | 0 / 0 / `[]` | 34.7s | 2,469,774 |
| wheat | wheat_c2 | true/true/true | 0 / 0 / `[]` | 34.4s | 2,295,117 |
| wheat | wheat_c3 | true/true/true | 0 / 0 / `[]` | 33.6s | 2,320,941 |
| maze | maze_c1 | true/true/true | 0 / 0 / `[]` | 33.4s | 2,362,154 |
| maze | maze_c2 | true/true/true | 0 / 0 / `[]` | 32.7s | 2,595,466 |
| maze | maze_c3 | true/true/true | 0 / 0 / `[]` | 33.2s | 2,441,817 |
| island | island_c1 | true/true/true | 0 / 0 / `[]` | 34.3s | 1,966,546 |
| island | island_c2 | true/true/true | 0 / 0 / `[]` | 34.2s | 1,845,058 |
| island | island_c3 | true/true/true | 0 / 0 / `[]` | 34.2s | 2,052,875 |
| metro | metro_c1 | true/true/true | 0 / 0 / `[]` | 33.1s | 1,693,037 |
| metro | metro_c2 | true/true/true | 0 / 0 / `[]` | 33.1s | 1,693,368 |
| metro | metro_c3 | true/true/true | 0 / 0 / `[]` | 33.0s | 1,668,012 |

全部 12 图 `alive_after=true`、`missing_hiding_spot_final=0`、`corrupt_navigation_final=0`、`console_bad_final=[]`。原始结果 `logs\console_retest_r688.json`，逐关日志 `logs\console_<map>_r688.log`，截图 `shots\<map>_r688.png`。

### 4.3 图像证据人工查看

已人工用 Read 查看 `_r688_work\preview_r688_console_sheet.jpg`（12 图 3×4 缩略拼板，1440×1168），并对照逐张路径 `_r688_work\shots\<map>_r688.png`：

- 第 1 行 wheat c1/c2/c3：红砖墙/田埂与混凝土地面起点视角，第一人称手臂与红瓶补给可见，画面无黑屏、无 UV 条纹；c2 为水田/硬地过渡场景，c3 起点旁有 BOT 队友。
- 第 2 行 maze c1/c2/c3：砖木/旧石墙走廊起点，地面与墙面材质完整，c1/c2/c3 均显示 HUD 幸存者头像与生命条（显示 `+100`），无 Missing Hiding Spot 红字/缺失材质紫黑格。
- 第 3 行 island c1/c2/c3：c1 户外木栈道+红砖塔楼+树木+天空，c2 绿色水田/草地面，c3 木板平台与护栏，三图光照/模型正常；c1 显示 `+100` 生命条。
- 第 4 行 metro c1/c2/c3：白色瓷砖墙+金属边框/扶手的地下站厅起点，材质与光照一致，无黑屏、无条纹、无错误红字；HUD 正常显示。

12 图均无 `Missing Hiding Spot` 屏幕提示或加载异常；与 `console_retest_r688.json` 的 `console_bad_final=[]` 一致。目检信心 9/10（缩略拼板分辨率 480×270/格，未逐张像素级放大；关键异常类型在拼板可辨识且发现即会回看单图）。

## 5. 残余风险与不确定性

1. **wheat/island 生成器漂移（非 R688 引入）**：详见 §3.4。wheat c2 主区少 3 area、wheat c3 少 1 空 `trigger_once`、island c3 少 2 个 survivor 位置 relay 与 5 个街道装饰 prop；这些是当前生成器相对 R682 canonical 的既有漂移，R688 未扩大改动去追平 canonical。console 复测通过（§4.2），仍建议后续单独轮次决定是否回补 canonical 补丁并重新验收玩法。信心 8/10。
2. **island c3 边界属性态**：area 9353 中心超出 region 5.39u、重叠 39.2%，但非低重叠/擦边；未实机验证该区刷出异常，按可接受边界记录。信心 7/10。
3. **metro 既存 guide func_brush 与属性区**：c3 13 个 `func_brush` 全部 `solidity=1`，c1/c2/c3 属性区 outside/grazing 数与 R687 完全一致；本轮未重拍 R687 的 guide 环/柱视觉项（R687 报告与截图仍有效，本次只重建几何等价 BSP 并重打 VPK）。信心 9/10。
4. **探针覆盖边界**：本轮为指定点/柱心射线+下落+伤害探针，不是全图 BOT 走图；maze 的 `maze_rhythm_hazard`（`StartDisabled=1`，需 relay 开启）与 `maze_blade_hurt_*` 未在游戏内逐个触发，仅以静态审计确认其 `spawnflags=1` 且 relay/刀盘逻辑未改。信心 8/10。
5. **wheat attr spawnflags 漂移**：当前生成器 attr 盒为 `2048`/`8192` 但 `spawn_attr` 非零 area=0（盒顶低于行走面），与 R682 补丁（spawnflags=0）功能等同；若未来调整 attr 盒高度需重审。信心 8/10。
6. **总体信心**：9.2/10。所有数字统计均来自落盘 JSON/日志（§8）；没有 7 分以下的结论项。

## 6. VPK 重打包、正式包与提交

### 6.1 四套 VPK 重打包审计

`repack_all_r688.mjs` 对旧正式包做 SHA 基线校验、备份到 `_r688_work\original\`、解包、以 `out_r688\<campaign>\<campaign>_c{1,2,3}.{bsp,nav}` 覆盖、用 `vpk.exe` 重打包，并逐条目审计（CRC、条目集合、6 个地图替换件逐字节、其余条目逐字节、缺失材质检查）：

| 战役 | 旧字节 | 新字节 | 条目数（旧→新） | 未变条目逐字节核对 | 新增条目 | 问题 | 新 VPK SHA256 |
|---|---:|---:|---|---:|---:|---|---|
| wheat | 202,855,746 | 203,364,259 | 74 → 74 | 68 | 0 | `[]` | `e0d5a92da0d25270c7d14dab0f896770663927729854861f341068477da56b50` |
| maze | 95,701,815 | 100,222,180 | 21 → 21 | 15 | 0 | `[]` | `01d2884611902cb23d22e728a0190b1627aff5904bf684c80f5a2412abc20a54` |
| island | 232,114,900 | 232,512,316 | 65 → 65 | 59 | 0 | `[]` | `e84004ddbb43d29bd8a3ea0164fca084c803c59acceffd2c5bd0265ce2694d77` |
| metro | 113,202,985 | 116,191,052 | 92 → 92 | 86 | 0 | `[]` | `75153fc278f403aed028dc72acc226cf5e106cec0ea96e3c7a81cf82894df890` |

旧正式包基线 SHA256（打包前校验值）：wheat `5ed732e4ae5ff4754fe4952314b24dbcbf20e1b5e007146248192f60fe2696e2`；maze `54a159b7be82a828c18ffcd6f77bbd959663f1f3f1be827aa900ca382e7259e3`；island `ff3dee9b474519447653634b460ecc0d34c4cfef5a1bed5a0c77b41a0522be79`；metro `093d82d1c5bc5adb4c28b49a724d638655822f21e417db0e7ce2875ab13578d2`。审计日志 `logs\repack_all_r688.json` 与 `logs\repack_<campaign>_vpk_r688.json`。

### 6.2 正式包更新

12 关 console 复测全部通过后，`update_final_packages_r688.py` 才将四套新 VPK 从 `out_r688\<campaign>\` 复制到 `D:\L4D2_Work\final_packages\`，并校验复制后 SHA256 与 `repack_all_r688.json` 一致；旧正式包已先由重打包脚本备份到 `_r688_work\original\`，旧 README/SHA256SUMS 亦备份为 `README_before_r688.md`/`SHA256SUMS_before_r688.txt`。

| 正式包 | 新字节 | 新 SHA256 | 重打包审计 |
|---|---:|---|---|
| `wheat_campaign.vpk` | 203,364,259 | `e0d5a92da0d25270c7d14dab0f896770663927729854861f341068477da56b50` | `ok=true`、issues `[]` |
| `maze_campaign.vpk` | 100,222,180 | `01d2884611902cb23d22e728a0190b1627aff5904bf684c80f5a2412abc20a54` | `ok=true`、issues `[]` |
| `island_campaign.vpk` | 232,512,316 | `e84004ddbb43d29bd8a3ea0164fca084c803c59acceffd2c5bd0265ce2694d77` | `ok=true`、issues `[]` |
| `metro_campaign.vpk` | 116,191,052 | `75153fc278f403aed028dc72acc226cf5e106cec0ea96e3c7a81cf82894df890` | `ok=true`、issues `[]` |

`final_packages\README.md` 标题更新为 `# L4D2 最新战役 VPK 统一归档（2026-12-30 R688 后）`，第 4 行追加 R688 说明，四行表格按新字节/SHA 更新；`SHA256SUMS.txt` 9 行全部按磁盘文件重算并通过，其余未改战役（city/highrise/skyisle/cruise/bridge）哈希保持不变。审计记录 `logs\final_packages_r688.json`（`all_ok=true`、9 行）与 `logs\repack_all_r688.json`。

### 6.3 隐私扫描与本地提交

- **拟提交文件（7 个，精确 `git add`，不使用 `git add -A`）**：`tool/coord2map.mjs`、`tool/make_maze_alone.py`、`tool/lib/metro.mjs`、`reports/r688_four_campaigns_funcbrush_solidity.md`、`reports/r688_four_campaigns_funcbrush_solidity_stats.json`、`reports/r688_study_func_brush_solidity.md`、`reports/r688_study_func_brush_solidity_sources.json`。仓库内构建产生的 untracked 日志（`reports/navgen_*`、`tool/logs` 等）不纳入提交。
- **隐私扫描**：`privacy_scan_r688.py` 对上述 7 个文件扫描 Windows 用户目录、AppData、本机用户名、设备名、环境 ID、邮箱/账号标识、敏感凭据、记忆地址等模式，结果 `clean=true / hit_count=0`（结果落盘 `logs\privacy_scan_r688.json`；学习归档中出现的本机 Python 解释器绝对路径已替换为 `python` 后重扫）。
- **本地提交**：在 `D:\L4D2_Work\repo` 精确提交上述 7 个文件（中文提交说明，本地提交不 push）；提交哈希、门禁释放结果与下一轮入口写入 `D:\L4D2_Work\autopilot\STATE.md` 与 `QUEUE.md`。因报告不能包含自身提交后的哈希（哈希自引用），最终 commit 哈希只记录在 STATE/QUEUE。

## 7. 只读学习线归档

- 归档文件：`reports\r688_study_func_brush_solidity.md`、`reports\r688_study_func_brush_solidity_sources.json`（由 `_r688_study\` 拷贝）。
- 学习方法：只读，不启动游戏、不编译、不触碰主代理锁与产物；读取 L4D2 源码 `modelentities.cpp`（`CFuncBrush` 的 `m_iSolidity`、Spawn/TurnOff 逻辑）、`triggers.cpp`（`CTriggerHurt` 与触发过滤）、`terrorplayer.cpp`（god/FL_GODMODE 与 `OnTakeDamage`）、`base.fgd`（`func_brush` 与 Trigger 基类 spawnflags）。
- 关键可复用结论：
  1. `func_brush` 有效键为 `Solidity`：0 Toggle、1 Never Solid、2 Always Solid；缺键默认 0；`solid` 不是合法键。
  2. `Solidity=1` 是“永不实心”，要真正隐形需配合显式 `StartDisabled=1` 遮罩；`spawnflags=1` 是 “Ignore +USE”，与 `StartDisabled` 不同键。
  3. `PassesTriggerFilters` 的 spawnflags 过滤位同样适用于 `trigger_hurt`：`spawnflags=0` 不接受玩家，`1`=Clients、`64`=Everything；这与本轮实机发现相互印证。
  4. 物理碰撞与 NAV 验证应分开：引擎 `TraceLine` 与 NAV 生成对 `func_brush` Solidity 的过滤路径不同，建议用 VScript 物理探针 + NAV 审计 +（后续）BOT 走图三层验证。
- 学习线提出的 BOT 走图建议未在本轮执行，列入 §5 残余风险；推荐后续精修轮优先安排一次四战役 BOT 全图走图回归。

## 8. 统计来源与验证矩阵

| 统计/结论 | 数值来源文件（相对 `D:\L4D2_Work\_r688_work\` 或仓库） | 验证方式 |
|---|---|---|
| VMF/BSP `func_brush` 无效 `solid`、`solidity` 分布、trigger_hurt spawnflags | `logs\vmf_audit_<campaign>_r688.json`、`logs\bsp_audit_<campaign>_r688.json` | 独立解析 VMF 实体与 BSP entity lump，规则计数 |
| 357 个修正实体与 23 个 trigger_hurt 修正 | 上述审计 + `logs\diff_multiset_<campaign>_c*_r688.txt` | VMF/BSP 成对 + 新旧 VMF 多重集差异 |
| NAV areas/分量/主占比/cp/nomob | `logs\nav_audit_<campaign>_r688.json` | `nav_parser.py` 解析 + 连通分量 BFS，逐关新旧对比 |
| 属性区 nonzero/outside/grazing | `logs\nav_attr_<campaign>_r688.json`、`logs\nav_attr_metro_old_r687.json`、`logs\nav_attr_island_old_r682.json` | NAV area center 与 VMF region bbox 重叠计算 |
| 10 组实机探针（trace/drop/hurt） | `logs\collision_probe_*_r688.json`、`logs\col_r688_*_console.log` | 游戏内 VScript `TraceLine`/`SetOrigin`/`GetHealth` 日志解析 |
| 12 关 console 复测 | `logs\console_retest_r688.json`、`logs\console_<map>_r688.log`、`shots_r688\` | 便携 Staged VPK 逐套装 addons，读 `console.log` + 抓图 |
| VPK 重打包与字节一致性 | `logs\repack_all_r688.json`、`logs\repack_<campaign>_vpk_r688.json` | `vpk.exe` + 解包逐条目 CRC/逐字节比对 |
| 正式包 SHA256/大小 | `logs\final_packages_r688.json`、`D:\L4D2_Work\final_packages\SHA256SUMS.txt` | 重算正式包 SHA256 并与重打包校验值比对 |
| 隐私扫描与提交 | `logs\privacy_scan_r688.json`、git commit（见 §6.3） | 正则扫 7 个拟提交文件，0 命中后精确 `git add` 本地提交 |
| 汇总统计 JSON | `repo\reports\r688_four_campaigns_funcbrush_solidity_stats.json` | `build_stats_r688.py` 从上述 JSON 汇总并记录本文件 SHA |

**关键产物 SHA256**：

- `tool/coord2map.mjs`：`8332bfba0e3ecc6567e6671bc2f91efa259de7e6b7286f04b601085f4de14018`
- `tool/make_maze_alone.py`：`c4164860abbf8e39baa48ba77d36a32f687322120242bc9ddf35f2ed74488f22`
- `tool/lib/metro.mjs`：`baf2fb94b8a50d2e2d2cd65dc664af53f380aa387bb1e1429d54219de3afff6f`
- `reports/r688_study_func_brush_solidity.md`：`7683540e4752a5ede37969e49cf8cf3fee670c5ace3dc4e19be8180e264a4cae`
- `reports/r688_study_func_brush_solidity_sources.json`：`5c0b542d70cf7560c66ff7518a2d28ec7dd49548e5bb163d06037e89d56e23a0`

四套正式包 VPK SHA256 见 §6.2；全部 12 关 VMF/BSP/NAV 产物、VPK、study 文件与正式包完整 SHA256 清单保存在 `repo\reports\r688_four_campaigns_funcbrush_solidity_stats.json`（本报告与 stats 自身哈希随提交记录在 STATE.md；避免自引用哈希循环，报告内不嵌入自身 SHA）。

## 9. 本轮验收对照

| 验收项 | 结果 | 证据 |
|---|---|---|
| 四生成器 `func_brush` `solid` 键全部清除 | 通过（357 实例，0 残留） | §3.1、§3.4 |
| 四战役独立重建 + NAV 生成 | 通过（四战役 VMF/BSP/NAV 均出全，NAV 头匹配） | §3.1、§3.2；构建/NAV 日志 |
| 实机验证视觉体可穿过且玩法机关有效 | 通过（10/10 探针；maze/metro 伤害实测扣血） | §4.1 |
| 正式包更新 | 通过 | §6.1、§6.2 |
| 12 关 console 复测 | 12/12 PASS | §4.2 |
| 报告/统计/隐私/提交/STATE+QUEUE/释放门禁 | 已完成（本地提交不推送） | §6.3、`STATE.md`、`QUEUE.md` |