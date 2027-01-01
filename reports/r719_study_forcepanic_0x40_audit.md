# R719 只读学习线：守点机关 `ForcePanicEvent` 的 `0x40`(SPAWN_FINALE) 暴露审计、盒表与通用精确闸设计

> 轮次：2027-01-01（UTC+8）｜性质：**只读学习线**（不启动游戏、不编译、不改 `repo/`、不改 `autopilot/`、不改地图与正式包；唯一写入目录 `D:\L4D2_Work\_r719_study\`）
> 运行环境：本机 Windows `client:582478:3446342790182602`（LAPTOP-U7V51QTV），PowerShell 7.6.4 + Python
> 引用约定：**Qxx** = 本目录 `sources.json` 的 `quotes[]` 引文段（带文件 sha256 与 1 基行号）；**`evidence/xxx.json` 的字段名** = `tools/evidence/` 下的机器可读证据；正式包指纹见 `tools/evidence/scan_r719.json` 的 `vpk_sha256` 与各图 `bsp.sha256`/`nav.sha256`。
> 上游基线：R718（cruise 闸与 `trigger_finale` 开关、199 个 0x40 区、81 盒）〔Q54–Q58〕；R716（0x40 四类硬影响、NavMesh 脚本 API 清单、失败日志签名）〔Q59–Q61〕；R698（`player` 类名含 team=3 特感）〔Q62〕。

---

## 0. 结论前置（按重要性排序）

1. **按 16s 守点窗口算，没有任何一张图的队友能在「两波发放时刻（hold=1s / 8s）」步行抵达 0x40 区（已设闸的 cruise_c3 是唯一例外，对照）。**
   13 张含 0x40 的正式地图（含 cruise_c3）中，**除已设闸的 cruise_c3 外 12 张**里，守点区→最近 0x40 区的**有向最短路**（区中心 3D 折线，Dijkstra）最短是 city_c3 / highrise_c3 的 **2655.3u / 23 跳**（220u/s→12.07s，264u/s→10.06s）；最慢 25.20s（island_c3）；wheat_c3 的两个 0x40 区与起点不连通（不可达）。**这 12 张里 11 张可达（wheat_c3 孤岛为 0 张可达），在 8s（220 与 264 两档速度）全部不可达**；≤16s（220u/s）的只有 city_c3、highrise_c3、bridge_c1、bridge_c3、island_c1、island_c2、wheat_c1 这 7 张（其中 city/highrise 最快）；cruise_c3 为 636.6u / 8 跳 / 2.89s（220）、2.41s（264），是唯一 8s 内可达的地图（R718 已为它设闸）。→ `evidence/exposure_r719.json` 各图 `summary.reachable_within_wave2_8s_*`、`reachable_within_hold_16s_*`。
2. **真正的暴露面是「开局前就分兵」而不是「守点期间跑过去」：** 只要**提前出发的队友在 hold=1s / 8s 时已经站在 0x40 区里**（人类玩家先跑去终局屋、另一名玩家随后踩进守点区），引擎判定 `IsAnySurvivorInBattlefieldOrFinaleArea()` 是**全局**的（任一存活幸存者命中 0x40|0x100 即真，与谁触发机关无关）〔Q01〕〔Q02〕，该次 panic 就会走进 final 刷怪集；若这张图没有可用的 0x40 刷怪区（或被 `IsCompletelyVisibleToSurvivorTeam` 过滤光），就打印 `Empty spawn area set` 并让 pending 卡死 → **整关停刷**〔Q06〕〔Q57〕。
3. **最强暴露族 = city_c3 / highrise_c3（两图 NAV 与实体完全同构）：** 243 个 0x40 区（可覆盖整个终局街区，面积 1,990,625 u²，132 盒），其中 230 个与守点区有向连通（13 个不连通）；最近 0x40 中心距锚点 2208.5u（区 14），有向最短路只需 12.07s（220）；守点路径上**没有任何门/屏障**；`trigger_finale` 位于 (4646.41, 3009.11, 483)、距锚点 3632.5u，就在 0x40 覆盖内——玩家「自然往终局走」就会踩进 0x40。→ §5 给了它的最小实机探针。
4. **其余 11 张图的暴露等级更低但并非为零：** bridge 三图路径终点必须穿 `func_door bridge_exit_door`（spawnflags=0，非锁定，movedir 0 0 1 speed 120）〔Q53〕，门后 59–64u 即 0x40 区（即终点安全屋的医疗柜区）；island_c1/c2、wheat_c2 的路径要穿 `checkpoint_entrance`（spawnflags=8192=`SF_DOOR_USE_CLOSES`，**不含** 2048=`SF_DOOR_LOCKED`，非锁定）〔Q22〕〔Q23〕；wheat_c3 的两个 0x40 区**在 NAV 图上与起点完全不连通**（有向/无向都不可达，孤岛 13 区，z≈508），按不暴露处理。
5. **逐图 0x40 盒表已按 R656 同口径（`[x0,x1,y0,y1,zlo,zhi]`，z 容差 −24/+72）重新生成并双层校验：** 16 张含 0x40 的图，**5u 同层网格 0 漏 0 多**（合计 1,066,791 个格点）；VScript 站立原点谓词下 **100% 命中全部 0x40 区中心、0 误命中非 0x40 区中心**。规模：city_c3/highrise_c3 **132 盒**、cruise_c3 **85 盒**、metro_c3 **69 盒**、bridge 1/2/3 盒、island 1/3/2 盒、wheat 2/1/2 盒、maze 2/2/2 盒。→ `evidence/boxes_r719.json`、`evidence/boxes_check_r719.json`、可直接粘贴的 Squirrel 文本 `evidence/boxes_r719_squirrel.txt`。
6. **纠错 R718：现役 cruise 闸（`mechanisms.mjs` `R656_FINALE_BOXES`，81 条）经本轮逐条复核是「0 漏但过覆盖」：** 5u 网格漏 0、199 个 0x40 区中心漏 0，但**多覆盖 681 个格点 = 17,500 u²（占 8,530,000 的 0.205%）**，根因是把 3 组上下相邻的 z 带矩形并成了跨空隙的大矩形（例：`[575,675,-125,50,304,368]` 吞掉了原图没有的 y∈[-75,-25] 通道）。→ 安全（不会漏放），精度可用 R719 的 **85 盒精确表**替换（留待 cruise 工作线，不在本轮改动范围）。`evidence/r718box_audit_r719.json`。
7. **运行期「读 NAV 区 spawn 属性」在源码快照里没有脚本绑定，按不可用对待：** `vscript_server.cpp` 只 `RegisterInstance(TheNavMesh,"NavMesh")`〔Q12〕；`nav_mesh.cpp` 只绑了 `UnblockRescueVehicleNav` 等（无属性 getter）〔Q11〕；`GetSpawnAttributes`/`HasSpawnAttributes` 是 `TerrorNavArea` 的 C++ 内联〔Q16〕〔Q18〕、`m_spawnAttributes` 私有〔Q18〕；R715–R718 实机日志里也从未出现该 API 的输出。→ **推荐静态盒表**；R719 探针里仍带一个只读 `R719AreaSpawnAttr()` 作为顺带证实/证伪（返回 −1 即不可用）。
8. **四个守点脚本的缺口清单（本轮新审计，逐行核对当前文件）：**
   - **team 过滤**：city（`R696_PlayerInZone` L84-103，〔Q25〕）与 metro（`R661_PlayerInZone` L83-101，〔Q30〕）**没有** team 过滤；outdoor/bridge 已有 `GetTeam()!=2`〔Q36〕〔Q40〕；cruise 的 `R656_CruisePlayerInZone`〔Q44〕、`R656_CruiseAllOutsideFinale`〔Q45〕与 skyisle `R656_SkySealHasPlayer`〔Q47〕也**没有**。
   - **0x40 安全闸**：只有 cruise 有〔Q45〕〔Q46〕；city/metro/outdoor/bridge 四脚本直接 `hold>=1/8 → EntFire ForcePanicEvent`，**无任何闸**〔Q28〕〔Q34〕〔Q38〕〔Q43〕。
   - **两波节流 + 奖励顺延**：只有 cruise 有 `R656_WAVE_GAP=3.05`、`else-if` 单波、`16+3.05s` 才结算奖励〔Q45〕〔Q46〕；其余四个脚本都无节流、无顺延（闸一旦压波到 hold≥8，两波会同 tick 连发 → 第二波被导演 3s 节流吞掉）。
   - **metro 独有缺口**：缺锚点时无限 `return 0.15`，没有 city/outdoor/bridge 那样的「10s 超时 → DISABLED」兜底〔Q32〕〔Q27〕〔Q42〕；状态机也只有 IDLE/ACTIVE/DONE〔Q29〕；DONE 自证直接用半径 160u 内的**总数** `n>=4` 判 PASS，**无基线**（附近原本就有补给会假 PASS）〔Q31〕〔Q33〕；city/outdoor 用 `delta = total − BASE_REWARD`〔Q63〕〔Q37〕，bridge 用 `bridge_mech_reward_1..4` 点名〔Q41〕（其 `delta` 同口径）。
9. **通用精确闸设计建议（§6 给可直接照抄的 Squirrel 结构）：** 逐图盒表 + 「锚点选图 / `trigger_finale` 快速短路」双保险 + `IsSurvivor()`（源码绑定已确认〔Q10〕）team 过滤 + `WAVE_GAP=3.05` 两波节流 + `16+3.05s` 奖励顺延 + 压波期间照常发奖励。city/highrise 132 盒、metro 69 盒、bridge≤3 盒、island/wheat≤3 盒，开销可忽略（每 tick ≤ 4 玩家 × 132 盒 = 528 次 AABB 包含测试）。
10. **实机探针（设计稿，未跑）：** city_c3 最小 positive/leak 两场景，站位已静态核对（§5），模板 `probes\r719_city_c3_probe.nut.tmpl`。断言判据沿用 R718/R716 日志签名（`Staring 1/2 wave panic event`、`Empty spawn area set`、`wave=N infected=`）。

> 信心指数（见 §8）：距离/跳数量化 8.5/10；盒表与校验 9/10；R718 现役盒表审计 9/10；运行期 API「不可用」判定 8/10（未实机证实）；脚本审计 9/10；闸设计 8/10（未实机）；探针设计 7.5/10（未实跑）。综合 **8.5/10**（≥7，不触发低信心标注）。

---

## 1. 任务、输入与只读边界

### 1.1 本轮要回答的 5 个主题

| # | 主题 | 交付 |
|---|---|---|
| ① | 其余守点机关（city/highrise/metro c3、bridge/island/wheat、maze）守点区→最近 0x40 区的欧氏距离、NAV 路径跳数/长度、16s 内能否步行抵达、门/屏障/终点锁 | §3 + `evidence/exposure_r719.json/.txt` |
| ② | 逐图 0x40 区合并轴对齐盒表（带 z 段，R718 方法可复用）+ 运行期 NavMesh 取 spawn attributes 是否可行（源码绑定） | §4 + `evidence/boxes_r719.json`、`boxes_check_r719.json`、`r718box_audit_r719.json` |
| ③ | 四套守点脚本：团队过滤、两波间隔/奖励顺延缺口 | §4.5（审计矩阵）+ §4.6 |
| ④ | 可落地的通用精确闸设计建议（盒表 + 地图选择 + 3.05s 节流 + 奖励顺延） | §6 |
| ⑤ | 最强暴露族的最小实机探针站位/场景 + 静态落区核对 | §5 + `evidence/probe_points_r719.json`、`probes\r719_city_c3_probe.nut.tmpl` |

### 1.2 只读边界（已遵守）

- 只读：`final_packages\*_campaign.vpk`（9 套）、`repo\tool\**`、`l4d2_src\l4d2_src-main\game\**`、`_r718_study\`、`_r716_study\`、`_r698_study\`、`_r718_work\logs\`。
- 只写：`D:\L4D2_Work\_r719_study\`（`tools\`、`tools\evidence\`、`tools\_nav_cache\`、`probes\`、`sources.json`、`study.md`）。临时 `tools\_tmp_nav_r719.nav` 仅作 NAV 解包中转。
- 未启动游戏、未编译、未改 repo/autopilot/地图/正式包；未触发 `guard.ps1` 锁（本线不占锁、不干扰主代理）。

### 1.3 工具链（`tools\`，全部带中文注释，可独立复跑）

| 脚本 | 作用 | 输出 |
|---|---|---|
| `r719_scan.py` | 只读解析 9 套 VPK → 逐图 BSP 实体 + NAV 头（区数、属性位直方图、0x40/0x8000/0x800 区、连接边/不对称边）+ 正式包/文件指纹 | `evidence/scan_r719.json`、`scan_r719.txt`、`scan_r719_stdout.txt` |
| `r719_navcache.py` | 把 27 图的 NAV 解析结果缓存成 JSON（区 id/attr/bbox/center/neighbors） | `tools\_nav_cache\{map}.json`（27 个）、`evidence/navcache_r719.json` |
| `r719_exposure.py` | 按四向**有向**连接做 BFS 跳数 + Dijkstra（边权=区中心 3D 距离）；按 220 / 264 u/s 换算时间；门/屏障扫描 | `evidence/exposure_r719.json`、`exposure_r719.txt` |
| `r719_boxes.py` | 每图 0x40 区按同层矩形并集合成轴对齐盒 `[x0,x1,y0,y1,zlo,zhi]`，面积对账；输出 Squirrel 文本 | `evidence/boxes_r719.json`、`boxes_r719_squirrel.txt` |
| `r719_boxes_check.py` | 双层校验：A=同层 5u 网格 0 漏 0 多；B=VScript 站立原点谓词（±24/+72）对全部区中心 | `evidence/boxes_check_r719.json` |
| `r719_r718box_audit.py` | 抽出 `mechanisms.mjs` 现役 81 盒，与 R719 的 85 盒/原始 0x40 做网格与谓词对比 | `evidence/r718box_audit_r719.json` |
| `r719_probe_static.py` | city_c3 探针站位静态落区（区 ID、盒命中、半径、z 高度） | `evidence/probe_points_r719.json` |
| `r719_anchor_sep.py` | 各主题守点锚点两两 3D 间距（锚点选图阈值余量） | `evidence/anchor_sep_r719.json` |
| `r719_sources.py` | 生成 `sources.json`（29 个文件的 sha256/字节/mtime + 63 段带行号原文引文 + 3 组正则检索 + 9 套包指纹 + 产物清单） | `sources.json` |
| `r719_quotes_check.py` | 引文自检：断言 token 是否真的落在抽出的原文里（60/60 命中） | 标准输出 |
| `probes\r719_city_c3_probe.nut.tmpl` | city_c3 最小实机探针模板（设计稿，占位符 `__MODE__`=positive/leak） | — |

复现命令（任一步可单独跑）：

```powershell
Set-Location 'D:\L4D2_Work\_r719_study\tools'
python r719_scan.py; python r719_navcache.py; python r719_exposure.py
python r719_boxes.py; python r719_boxes_check.py; python r719_r718box_audit.py
python r719_probe_static.py; python r719_sources.py; python r719_quotes_check.py
```

---

## 2. 事实基线

### 2.1 引擎判定链（为什么 0x40 是硬风险，且判定是全局的）

- `director_scriptedevents.cpp`：`StartPanicEvent` 内 `if (IsACrecendoEvent())`（即**任一存活幸存者**所在 NAV 区 `HasSpawnAttributes(SPAWN_BATTLEFIELD | SPAWN_FINALE)`，见 `NoSurvivorInBattlefieldOrFinaleScan` 与 `IsAnySurvivorInBattlefieldOrFinaleArea`）且 `m_hasBattlefieldBeenUsed==false` 时，走 final 刷怪集分支并打印 `Staring 1/2 wave panic event`〔Q01〕〔Q02〕。因此一次 `ForcePanicEvent` 会因**队友位置**而改变走向，与谁触发机关无关。
- 0x40 误触发后：该分支使用的刷怪集若为空（本图无 SPAWN_BATTLEFIELD，或 0x40 区被可见性过滤光），`zombiemanager.cpp` 打印 `Empty spawn area set`〔Q06〕，pending 不清 → 整关卡刷怪（R718 §4.1 故障链〔Q57〕；R716 日志签名〔Q61〕）。
- 终局相关口径：`SurvivorsInFinaleScan` 要求全员存活且 `HasSpawnAttributes(SPAWN_FINALE)`〔Q04〕；`CFuncNavAttributeRegion::InputApplyNavAttributes` 按区 AABB 重叠把 `m_spawnflags` OR 进区的属性位〔Q17〕〔Q19〕。
- 特感实体类名：AI 特感由工厂表 `CreateNextBotHunter/Spitter/Jockey/Charger` 以 NextBot 创建（`zombiemanager.cpp:1685-1688`）〔Q05〕〔Q07〕〔Q08〕；只有 `CTerrorPlayer` 链接 `player` 类名〔Q09〕。但 R698 学习记录实机踩到 `FindByClassname(null,"player")` 返回 `team=3` 玩家实体（`_r698_study\study.md`〔Q62〕）→ 现有四个脚本对 `player` 的遍历必须按团队过滤（§4.5）。
- 脚本侧可用接口：`IsOnASurvivorTeam` 被绑定成 `IsSurvivor()`（`terrorplayer.cpp:377`）〔Q10〕，R718 探针日志 `sv=1` 证明实机可用；`GetTeam()` 在本源码快照未找到 VScript 绑定，但 R697 起 outdoor/bridge 已在用 `try{GetTeam()}catch{=2}`〔Q36〕〔Q40〕且 R275 实机验证过——两者都存在「源码/实机」证据不对齐，建议统一以 `IsSurvivor()` 为主、`GetTeam()==2` 兜底。

### 2.2 9 套正式包 27 图扫描（`evidence/scan_r719.json`）

- 包：bridge / city / cruise / highrise / island / maze / metro / skyisle / wheat（各 `*_campaign.vpk`，sha256 见 `scan_r719.json` 的 `vpk_sha256`）。
- **0x40（SPAWN_FINALE）区数**（`nav.finale_count`）：city_c1/c2、highrise_c1/c2、metro_c1/c2、cruise_c1/c2、skyisle c1–c3 = **0**；city_c3 = highrise_c3 = **243**；metro_c3 = **171**；cruise_c3 = **199**；bridge c1/c2/c3 = **1/3/4**；island c1/c2/c3 = **1/3/2**；wheat c1/c2/c3 = **2/1/2**；maze c1/c2/c3 = **2/2/2**。
- **`trigger_finale`（BSP 实体）只在 city_c3、highrise_c3、metro_c3、cruise_c3**（各 1 个，targetname=`FinaleTrigger`，startdisabled=0，model=hamradio；origin 见 2.3 表）。
- **`func_nav_attribute_region`（spawnflags=64）只在 city/highrise c3 与 metro c3**：城市 `attr_finale_room` = `[ex−900, ey−900, z0, ex+240, ey+900, z0+600]`〔Q49〕，即 city/highrise c3 `[3746.41, 2109.11, 459] – [4886.41, 3909.11, 1059]`、metro c3 `[3658.77, 2237.06, −772] – [4798.77, 4037.06, −700]`；bridge/island/wheat/maze 的 0x40 来自 **NAV 补丁**（`nav_patch_spawn_attr.py`，默认 `--attr 0x40`），BSP 里既无 sf=64 属性区也无 `trigger_finale`。
- **`func_nav_blocker` / nav_blockers = 0**（全部 13 张含 0x40 的图），不存在隐藏的 NAV 阻断器；门的分布见 §3.4。
- **maze、skyisle 无 `*_mech_zone` 锚点**（`bsp.zones` 为空）→ maze（无守点机关、无 ForcePanicEvent 调用点）与 skyisle（无 0x40）不在本审计的暴露面内；maze 的 2 个 0x40 区（每关）仍给出了盒表（2 盒/图）备用。

### 2.3 守点锚点与守点区形状（`evidence/exposure_r719.json` 的 `anchor` / `zone_shape` / `start_area`）

| 图 | 锚点（entity origin） | 锚点来源 | 起点 NAV 区 | 守点区形状（脚本常量） |
|---|---|---|---|---|
| city_c3 / highrise_c3 | (1241.49, 1743.79, 499) | `city_mech_zone` | 351（中心 1250, 1750, 483.031） | 圆 r=120, tol=100（`city_gameplay.nut:14-15`〔Q24〕） |
| city_c1 / c2 | (2701.45, −302.15, 456) / (3035.65, 2571.98, 516) | 同上 | — | 同上（c1/c2 无 0x40） |
| metro_c3 | (1258.78, −44.66, −508) | `metro_mech_zone` | 172（1275, −12.5, −543.969） | 矩形 半宽 120×110, tol=70（`metro_gameplay.nut:13-15`〔Q29〕） |
| bridge c1/c2/c3 | (5100,224,36) / (4920,224,36) / (5700,224,36) | `bridge_mech_zone` | 14 / 13 / 15 | 圆 r=120, tol=100〔Q39〕 |
| island c1/c2/c3 | (2.77,−45.58,772.14) / (−406.42,1489.29,737.82) / (−334.1,1611.86,700.52) | `outdoor_mech_zone` | 182 / 304 / 796 | 圆 r=120, tol=100〔Q35〕 |
| wheat c1/c2/c3 | (236.69,−535.51,411.85) / (−305.11,1161.55,346.59) / (373.08,622.23,369.48) | `outdoor_mech_zone` | 72 / 87 / 327 | 同上 |
| cruise_c3（对照） | 固定中心 (0,0,208)，玩家原点 z=244 | `R656` 硬编码 | 3858 | 矩形 120×72, tol=60 |
| maze / skyisle | 无锚点 | — | — | 不适用 |

---

## 3. 主题①：守点区 → 0x40 区的暴露量化

### 3.1 方法（全部可复算）

- **图模型**：直接读正式包 `.nav`。`nav_file.cpp` 存 NORTH/EAST/SOUTH/WEST 四向连接〔Q13〕；`CNavArea::ConnectTo` 是**单向**建立的（含落差阈值）〔Q14〕。因此本轮用**有向**邻接做 BFS（跳数）与 Dijkstra（边权 = 相邻区中心 3D 欧氏距离，路径长度 = 区中心折线长度）。
- **速度档**：`SURVIVOR_RUN_SPEED = 220`（`shared\terror\terrorshared.h:24`）〔Q20〕；`survivor_speed_boost_factor = 1.2`（`shared\terror\sharedterrorplayer.cpp:73`）〔Q21〕→ 264 u/s（肾上腺素/加速上限档，作为激进下界）。
- **暴露判据**：`walk_time = path_len / speed` 与 hold 窗口（wave1=1s、wave2=8s、守满=16s）比较；`reachable=true` 表示至少存在一个 0x40 区在窗口内可由一名全程奔跑的幸存者到达。
- **同时报告**三种距离：中心→0x40 区 bbox 的 2D 欧氏（`d2_center_to_bbox`）、区边缘→bbox（`d2_zone_edge_to_bbox`）、以及欧氏最近 ≠ 路径最近的例子（city 区 14）。
- 局限（如实标注）：路径按「区中心折线」近似（真实行走贴多边形边、拐弯更短，但不改变量级）；匀速 220/264 不含开门、上梯（全部 27 图 ladders=0）、被感染者阻挡；**静态 NAV 图无动态门锁/触发式障碍**，门锁需另行按实体审计（§3.4）。

### 3.2 量化总表（`evidence/exposure_r719.json`；单位 u=HU）

| 图 | 0x40 区 | 起点可达/总 | 最近 0x40（中心→bbox） | 区边缘→bbox | **有向最短路（跳/长度 u/终点区）** | 220u/s | 264u/s | ≤8s? | ≤16s(220)? |
|---|---|---|---|---|---|---|---|---|---|
| **city_c3** | 243 | 230/243 | 2208.5（区 14） | 2088.5 | **23 跳 / 2655.3 / 区 888** | **12.07s** | 10.06s | 否 | **是** |
| **highrise_c3** | 243 | 230/243 | 2208.5（区 14） | 2088.5 | 23 跳 / 2655.3 / 区 888 | 12.07s | 10.06s | 否 | 是 |
| metro_c3 | 171 | 171/171 | 3259.8（区 4101） | 3097.9 | 26 跳 / 5072.3 / 区 4101 | 23.06s | 19.21s | 否 | 否 |
| bridge_c1 | 1 | 1/1 | 3075.0（区 12） | 2955.0 | 14 跳 / 3413.9 / 区 12 | 15.52s | 12.93s | 否 | 是 |
| bridge_c2 | 3 | 3/3 | 3980.0（区 11） | 3860.0 | 25 跳 / 4461.8 / 区 11 | 20.28s | 16.90s | 否 | 否 |
| bridge_c3 | 4 | 4/4 | 3100.0（区 17） | 2980.0 | 13 跳 / 3423.1 / 区 17 | 15.56s | 12.97s | 否 | 是 |
| island_c1 | 1 | 1/1 | 2780.1（区 8019） | 2660.1 | 23 跳 / 3190.4 / 区 8019 | 14.50s | 12.08s | 否 | 是 |
| island_c2 | 3 | 3/3 | 2994.5（区 862） | 2874.5 | 22 跳 / 3487.9 / 区 862 | 15.85s | 13.21s | 否 | 是 |
| island_c3 | 2 | 2/2 | 3886.6（区 1174） | 3766.6 | 39 跳 / 5543.9 / 区 1174 | 25.20s | 21.00s | 否 | 否 |
| wheat_c1 | 2 | 2/2 | 3109.3（区 856） | 2989.3 | 7 跳 / 3349.9 / 区 287 | 15.23s | 12.69s | 否 | 是 |
| wheat_c2 | 1 | 1/1 | 3532.7（区 196） | 3412.7 | 19 跳 / 4267.0 / 区 196 | 19.40s | 16.16s | 否 | 否 |
| wheat_c3 | 2 | **0/2** | 2933.3（区 169） | 2813.3 | **不可达（有向/无向均不通）** | — | — | — | 否 |
| cruise_c3（对照） | 199 | 199/199 | 0.0（区 5） | 0.0 | 8 跳 / 636.6 / 区 3241 | 2.89s | 2.41s | **是** | 是 |

（字段：`summary.min_path_hops / min_path_len_u / min_path_target / min_path_walk_s_220 / min_path_walk_s_264 / reachable_within_wave2_8s_220 / reachable_within_wave2_8s_264 / reachable_within_hold_16s_220`；`nearest_by_d2[0]`、`nearest_by_zone_edge[0]`、`nearest_by_path[0]`。）

### 3.3 判读（把「能不能跑到」讲清楚）

1. **两波窗口（hold=1s、8s）内没人跑得到（cruise_c3 除外）。** 除 cruise 外 12 张含 0x40 的图中 11 张可达（wheat_c3 孤岛），最快 10.06s（city/highrise@264）> 8s；其余更远。所以**不存在「守点开始后队友跑过去刚好撞上第二波」的路径**。
2. **但 16s 窗口内「守满前已有人到 0x40」对 7 张图成立**（city/highrise、bridge_c1/c3、island_c1/c2、wheat_c1）。在现有脚本里最后一波在 hold=8s 已发完，**守满前抵达不会再有 ForcePanicEvent**；真正会咬人的是**机制被另一个队友在 1s/8s 之后才触发**（例如：玩家 A 先在终局区，玩家 B 于 t=0 踩进守点区 → hold=1s 时 A 在 0x40 内 → 第一波即中招）。因此静态结论是：**风险大小 ≈ 「队友提前在 0x40 区滞留」的概率 × 「该图 0x40 是否在自然行进路线上 / 是否广阔」**，与「守点期间到达时间」只有弱相关。
3. **欧氏最近 ≠ 路径最近（city 区 14 的典型非对称）**：区 14 中心欧氏仅 2208.5u（同层 z=463），但**有向**跳数 37、路径 6147.2u、27.94s（`nearest_by_d2[0]`）；反向无向只有 15 跳（`hops_undirected=15`）。同一张图里真正最短的是区 888（23 跳 / 2655.3u），与区 14 中心欧氏差 306u，但路径差 2.3 倍。→ **判暴露必须用有向图最短路，不能用直线距离**；用无向/直线会低估（如本次选探针诱饵时，选区 888 作为「最快到」、区 14 作为「看起来最近实际绕」）。
4. **不对称边普遍存在**：27 图 NAV 连接的不对称边数记录在 `scan_r719.json` 各图 `nav.edge_asym`（单向下落/跳台造成），故有向 BFS 结果整体偏保守（跳数更大）。
5. **wheat_c3 的两个 0x40 区是孤岛**：与起点区 327 在 NAV 上完全不通（有向/无向 hop 均为 null；`finale_reachable_count=0`），z≈508（起点区 z≈335），且其中心 z 比守点带（z0=333.48，tol=100 → 上界 469.48）高 38.6u（`z_gap_to_zone_band=38.6`）→ 既走不到、也判不进守点带，**不构成暴露**；仅作为盒表覆盖保留。
6. **cruise_c3 对照**：区 5 与起点区直接重叠（d2=0），8 跳 636.6u、2.89s → 印证 R718「只有 cruise 的距离达到 8s 窗口内可达」的判断〔Q55〕。

### 3.4 门 / 屏障 / 终点锁（`exposure_r719.json` 的 `doors*`、`nav_blockers_n` 与 `sources.json` Q22/Q23/Q53）

| 图 | 守点→0x40 最短路上的门 | 门属性 | 距离 | 是否阻挡 |
|---|---|---|---|---|
| bridge c1 / c2 / c3 | `func_door "bridge_exit_door"`（各 1） | spawnflags=**0**，`movedir "0 0 1"`，speed 120，wait −1，lip 0（`make_bridge_alone.py:865-867`）〔Q53〕 | 距最短路 bbox 59.1 / 64.0 / 64.0 u；距 0x40 bbox 同值 | **否**：非锁定（无 2048=LOCKED，`doors.h:34`〔Q22〕、`CBasePropDoor::Spawn` 只在 SF_DOOR_LOCKED 时置 `m_bLocked`〔Q23〕），向上开启的普通门；门后即 0x40 区（终点安全屋） |
| island_c1 / c2、wheat_c2 | `prop_door_rotating_checkpoint "checkpoint_entrance"` | spawnflags=**8192** = `SF_DOOR_USE_CLOSES`（`doors.h:36`〔Q22〕）；**未置** 2048 | 距最短路 52.7 / 54.1 / 57.8 u；距 0x40 248 / 289 / 69.7 u | 否：checkpoint 门常规未锁（引擎只在全员进安全屋后由逻辑锁门，与本题路径无关） |
| city_c3 / highrise_c3 | 路径上 **0 个门**（`doors_on_path_corridor=[]`） | — | `checkpoint_entrance`(4618.41, 2817.11, 535.67) 距 0x40 仅 53u，但距最短路径 878u（不在路径上） | 否（且无门） |
| metro_c3 | 路径上 **0 个门** | 门类 10 个均为电梯/控制室门，均在别处 | — | 否 |
| 全部 13 图 | `nav_blockers_n = 0` | — | — | 无 NAV 阻断器 |

**终点锁**：三张 c3 地图（city/highrise/metro）的 0x40 覆盖到终局屋与 `trigger_finale`（§4.2）；没有任何脚本/实体在 hold 期间锁门或屏障 0x40 区（四个守点脚本只做 `EntFire` 音效/震屏/Fade/ForceSpawn，无 `Lock`/`Break`/`Kill` 动作〔Q28〕〔Q34〕〔Q38〕〔Q43〕）→ **「靠门挡人」不成立**，只能靠脚本闸判定。

---

## 4. 主题②：逐图 0x40 盒表 + 运行期 API 可行性

### 4.1 R719 盒表方法与 R718 的差别

- 口径与 R656 完全一致：盒 `[x0,x1,y0,y1,zlo,zhi]`，判定 `o.z ∈ [zlo−24, zhi+72]`（`R656_Z_TOL_DOWN=24`、`R656_Z_TOL_UP=72`〔Q45〕）。盒的 xy 取整到 0.5u 网格，z 取该层 0x40 区 bbox 的 `zlo/zhi`（floor z 归一到 0.5u 与 1e-5 精度，如 0.03125）。
- 合并算法：按 `floor(round(zlo,1))` 分层 → 同层把 0x40 区 bbox 矩形做「同 x 区间同 y 轨道」的 run 合并（先把 x 边界切成基本列，同一列里跨相邻 y 轨道的连续段合并成盒），再做贪心二次合并（若两个盒共享一条边、且合并后不越出原始覆盖 → 合并）。`merge_runs` 已修 R718 的空行跳行缺陷。
- 面积对账：`area_orig == area_boxes`（按 bbox 矩形面积求和，含层间 2D 重叠重复计）。**cruise_c3 由 R718 的 81 盒（8,547,500）变为 85 盒（8,530,000 = 原面积，精确 0 多 0 漏）**。

### 4.2 盒表总表与双层校验（`evidence/boxes_r719.json` + `boxes_check_r719.json`）

| 图 | 0x40 区 | **盒数** | 原始面积 u² | 盒面积 u² | 面积对账 | 5u 网格点数 / 漏 / 多 | 谓词：0x40 区中心命中 | 谓词：非 0x40 中心误命中 |
|---|---|---|---|---|---|---|---|---|
| city_c3 | 243 | **132** | 1,990,625 | 1,990,625 | = | 213,671 / **0 / 0** | 243/243 | **0** |
| highrise_c3 | 243 | 132 | 1,990,625 | 1,990,625 | = | 213,671 / 0 / 0 | 243/243 | 0 |
| cruise_c3 | 199 | **85** | 8,530,000 | 8,530,000 | = | 440,512 / 0 / 0 | 199/199 | 0 |
| metro_c3 | 171 | **69** | 1,273,125 | 1,273,125 | = | 157,901 / 0 / 0 | 171/171 | 0 |
| bridge_c1 | 1 | 1 | 213,750 | 213,750 | = | 9,114 / 0 / 0 | 1/1 | 0 |
| bridge_c2 | 3 | 2 | 59,375 | 59,375 | = | 3,339 / 0 / 0 | 3/3 | 0 |
| bridge_c3 | 4 | 3 | 126,875 | 126,875 | = | 7,719 / 0 / 0 | 4/4 | 0 |
| island_c1 | 1 | 1 | 15,625 | 15,625 | = | 784 / 0 / 0 | 1/1 | 0 |
| island_c2 | 3 | 3 | 14,375 | 14,375 | = | 983 / 0 / 0 | 3/3 | 0 |
| island_c3 | 2 | 2 | 6,875 | 6,875 | = | 414 / 0 / 0 | 2/2 | 0 |
| wheat_c1 | 2 | 2 | 77,500 | 77,500 | = | 3,553 / 0 / 0 | 2/2 | 0 |
| wheat_c2 | 1 | 1 | 97,500 | 97,500 | = | 4,284 / 0 / 0 | 1/1 | 0 |
| wheat_c3 | 2 | 2 | 88,750 | 88,750 | = | 4,234 / 0 / 0 | 2/2 | 0 |
| maze_c1 / c2 / c3 | 2 | 2（每图） | 36,875 | 36,875 | = | 2,204（每图） / 0 / 0 | 2/2 | 0 |

合计校验格点 1,066,791（16 张含 0x40 的图：12 张守点相关图 + cruise_c3 + maze 3 图 + 逐层网格包含外扩一圈），**全部 0 漏 0 多、谓词 0 误命中**。可直接粘贴的 Squirrel 文本在 `evidence/boxes_r719_squirrel.txt`（每图 `R719_BOXES_<MAP> <- [ ... ];` 形式，含英文短名）。city 与 highrise 的 132 盒逐条相同（两图完整同构：NAV 区数 6955、0x40 243、锚点/触发点坐标一致）→ **一张盒表两图共用**。

### 4.3 R718 现役 81 盒审计（`evidence/r718box_audit_r719.json`）

| 项目 | R718 现役（`mechanisms.mjs:137-219`〔Q44〕） | R719（本轮） |
|---|---|---|
| 盒数 | 81 | 85 |
| 5u 网格 vs 原始 0x40 矩形并集（345,754 点） | **漏 0**，多 681（层 z=304：+189；z=368：+378；z=400：+114） | 漏 0，多 0 |
| 199 个 0x40 区中心谓词 | 命中 199/199（漏 0） | 199/199 |
| 非 0x40 中心误命中 | 0 | 0 |
| 面积 | 8,547,500（比原多 17,500 = **+0.205%**） | 8,530,000（=原） |
| 根因 | 把 3 组「同层相邻 y 带」错并成跨空隙大盒：`[575,675,-125,50,304,368]`（应为 `[-125,-75]`+`[-25,50]` 两盒）、`[675,775,-125,125,368,416]`（应为 3 盒）、`[750,775,-50,100,400,416]`（应为 2 盒） | 逐轨合并，无跨空隙 |

**结论**：R718 现役闸**安全（不漏放）**，但精度不如本轮 85 盒；建议 cruise 工作线后续用 `boxes_r719_squirrel.txt` 的 85 盒替换（本轮只读不改）。同时 `mechanisms.mjs` 注释里写的「81 个」「5u 网格 158100 点」是旧口径，替换时应同步更新注释〔Q44〕。

### 4.4 运行期 API：能否用 `NavMesh.GetNavArea(pos).GetSpawnAttributes()` 直接代替盒表？

| 检查项 | 证据 | 结论 |
|---|---|---|
| `NavMesh` 脚本实例注册 | `vscript_server.cpp:1526` 只 `RegisterInstance(TheNavMesh,"NavMesh")`〔Q12〕 | 只有 `TheNavMesh`（`CNavMesh` 域）暴露为全局 `NavMesh` |
| `CNavMesh` 的脚本方法 | `nav_mesh.cpp:2981-2987` 仅有 `UnblockRescueVehicleNav` 等 DEFINE_SCRIPTFUNC〔Q11〕 | 没有「返回区属性」的方法 |
| `TerrorNavArea` 的 `GetSpawnAttributes`/`HasSpawnAttributes` | `terrornav.h:158-159` 声明、`519-527` 内联实现〔Q16〕〔Q18〕；`m_spawnAttributes` 私有成员〔Q18〕 | C++ 内联，无 `DEFINE_SCRIPTFUNC`/`ScriptRegisterFunction`；Squirrel 拿到的 `HSCRIPT` 区对象（R715/R716 已验证可调的 `GetID()` 等）在本快照没有对应绑定 |
| 实机证据 | R716 §3 列出的可用清单只有 `NavMesh.GetNavArea(pos,0)`、`GetNearestNavArea`、`GetNavAreaCount`、`UnblockRescueVehicleNav`，`GetRescueVehicleArea()` 不可用〔Q60〕；R718 两份探针日志无任何属性 API 字段 | **未证实 → 按不可用对待** |
| 万一实机可用（备用路线） | R719 探针 `R719AreaSpawnAttr()` 用 `try{ area.GetSpawnAttributes() }catch{ return -1 }` 会如实记录 | 若实机返回非 −1，可改用 `(attr & 0x40)!=0` 的单行判定，零盒表维护 |

→ **设计以静态盒表为准**（零 API 风险，R718 已在 cruise 上实机跑通同构路径）。

---

## 4.5 主题③：四个守点脚本审计（逐行核对当前 `repo\tool\vscripts\*.nut`，sha256 见 `sources.json`）

| 维度 | city（R696，city/highrise） | metro（R661） | outdoor（R697，island/wheat） | bridge（R698） | cruise（R656，对照，`mechanisms.mjs`） |
|---|---|---|---|---|---|
| 遍历 `player` 的 team 过滤 | **无**（仅 `hp<=0 continue`）〔Q25〕 | **无**〔Q30〕 | 有 `GetTeam()!=2 continue`（try/catch 兜底 2）〔Q36〕 | 有，同左〔Q40〕 | **无**（`CruisePlayerInZone`〔Q44〕、`CruiseAllOutsideFinale`〔Q45〕）；skyisle `SkySealHasPlayer` 也无〔Q47〕 |
| 0x40 安全闸 | **无**〔Q28〕 | **无**〔Q34〕 | **无**〔Q38〕 | **无**〔Q43〕 | 有：`trigger_finale` 开关 + 盒表〔Q45〕 |
| 两波间隔节流（WAVE_GAP） | **无**（hold≥1 与 ≥8 各自直接 `EntFire`）〔Q28〕 | **无**〔Q34〕 | **无**〔Q38〕 | **无**〔Q43〕 | 有 `R656_WAVE_GAP=3.05` + `else-if` 同 tick 只发一波〔Q45〕〔Q46〕 |
| 奖励顺延（压波时等第二波/顺延结算） | **无**：`hold>=16` 立即 DONE〔Q28〕 | **无**〔Q34〕 | **无**〔Q38〕 | **无**〔Q43〕 | 有：`r656WaitWave2` 最多等到 `16+3.05`，否则照发奖励〔Q46〕 |
| 锚点缺失兜底 | 10s 超时 → `DISABLED`〔Q27〕 | **缺**：无超时、无 DISABLED 状态，永远 `return 0.15`〔Q29〕〔Q32〕 | 10s → DISABLED〔Q35〕+§Q42 同构 | 10s → DISABLED〔Q42〕 | 固定坐标（无需锚点） |
| 奖励自证口径 | `delta = total − BASE_REWARD`（ready 帧采基线）〔Q27〕〔Q63〕 | **无基线**：半径 160u 内 6 类补给总数 `n>=4`〔Q31〕〔Q33〕 | `delta = total − BASE`〔Q37〕 | 按 `bridge_mech_reward_1..4` 点名 + `delta`〔Q41〕〔Q42〕 | 半径内 6 类补给（R656_CruiseCountReward；本轮未逐行审 cruise 奖励基线口径，不作断言） |
| 守点常量 | ZONE_R=120 / TOL=100 / HOLD=16 / LEAVE_RESET=6 / RETRY_CD=8 / REWARD_R=360〔Q24〕 | HALF_X=120 / HALF_Y=110 / TOL=70 / REWARD_R=160〔Q29〕 | 同 city〔Q35〕 | same〔Q39〕 | BOX 120×72 / TOL=60 |

**缺口汇总（按危险度）**

1. **[高] 无 0x40 安全闸**（4 个脚本）：只要开波瞬间任一存活幸存者在 0x40 区，就进入 R718/R716 描述的「空刷怪集 → 整关停刷」链〔Q57〕〔Q06〕。触发场景见 §3.3 第 2 条。
2. **[中] 无 WAVE_GAP**（4 个脚本）：一旦补上闸，就会出现「hold≥1 时被压、到 hold≥8 两条件同时满足 → 同 tick 连发两波 → 第二波撞导演 `StartPanicEvent` 3s 节流被静默吞掉」的次级缺口（R718 正是为此加的 3.05s 节流并实机验证：gated 日志 wave1 `hold=10.8667`、wave2 `hold=14`，间隔 3.133s，奖励 4 件 PASS，见 `sources.json` 的 `greps.G01` 引文）。
3. **[中] 无奖励顺延**（4 个脚本）：若首波被压到 hold≥14.95，则 `hold≥16` 时第二波可能刚过不到 3.05s 窗口 → 直接 DONE 会少一波；需以 `16+3.05` 为硬上限顺延结算。
4. **[中] team 过滤缺失**（city、metro、cruise、skyisle）：R698 实机证明 `player` 类名会返回 `team=3` 特感 player 实体〔Q62〕→ 特感闯进守点圆会被当成玩家（阻止 6s 离区 RESET、或误把机关从 IDLE 拉进 ACTIVE）。
5. **[低] metro 缺 10s DISABLED 兜底**：锚点实体若丢失，metro 机关永远停在 `!READY` 静默空转，日志里连 `DISABLED` 都没有（city/outdoor/bridge 都有）。
6. **[低] metro 奖励自证无基线**：附近原有步枪/弹药/急救包会让 `n>=4` 假 PASS；建议抄 city 的 `BASE_REWARD` 差值口径（或抄 bridge 的点名口径）。

---

## 5. 主题⑤：最强暴露族（city_c3 / highrise_c3）最小实机探针设计

> 状态：**设计稿**。本轮只写模板与静态核对，未部署、未跑游戏。高亮：city_c3 与 highrise_c3 的 NAV 完全同构（区号、锚点、0x40 区、触发点坐标一致），探针与站位两图通用；本轮只在 city_c3 出模板。

### 5.1 为什么选 city_c3

- 0x40 覆盖整个终局街区（243 区、1,990,625 u²、132 盒），含 `trigger_finale`(4646.41, 3009.11, 483；距锚点 3632.5u)；玩家向终局自然行进即进入 0x40。
- 守点路径上 0 个门、0 个 nav_blocker；最快可达 12.07s（220）/10.06s（264），是所有图里最短的 → 最容易在实机复现「另一名队友先到 0x40」。
- 现有 city 脚本无 0x40 闸、无节流、无 team 过滤 → **当前版本就会暴露**，正好作为「现状 = 暴露」的基线证据；同一探针的 positive 场景可作为后续加闸后的回归基线。

### 5.2 站位（`evidence/probe_points_r719.json`，全部由 NAV 缓存静态核对）

| 角色 | 位置（玩家站立原点，z=区地面+36） | 所属 NAV 区 | 距锚点 xy | 落区/盒核对 |
|---|---|---|---|---|
| 锚点 `city_mech_zone` origin | (1241.49, 1743.79, **499.00**) | — | 0 | **注意**：锚点 z 比其下 NAV 区 351 地面 z=483.031 高 15.97u；探针站立 z 必须用 483.031+36=519.03，不能直接用 499 |
| HOST | **(1241.49, 1743.79, 519.03)** | 351（bbox x[1150,1350] y[1650,1850]） | 0（in_zone） | 0x40 盒命中 0 |
| 安全 BOT×3 | (1281.49, 1743.79, 519.03) / (1201.49, 1743.79, 519.03) / (1241.49, 1788.79, 519.03) | 351 / 351 / 351 | 40 / 40 / 45（≤R=120） | 盒命中 0 |
| 诱饵 A（leak 用，推荐） | 区 888 中心 → **(3737.5, 2437.5, 537.03)** | 888（bbox 3675..3800 × 2375..2500，z=501.031） | — | 0x40，`box_hit_count=1`，`in_hold_zone=false`；23 跳 / 2655.3u / 12.07s@220 |
| 诱饵 B（备选） | 区 14 中心 → (3787.5, 1775.0, 499.03) | 14（3450..4125 × 1425..2125，z=463.031） | — | 0x40，盒命中 1；37 跳 / 6147.2u / 27.94s@220（欧氏最近但绕路） |

### 5.3 场景与断言判据（模板 `probes\r719_city_c3_probe.nut.tmpl`）

| 场景 | 布置 | 期望（现状） | 断言（Python 驱动在 `console.log` 中匹配） |
|---|---|---|---|
| **positive** | HOST+3 BOT 全钉在区 351（守点圆内） | 正常守点：hold=1s 发第一波、8s 发第二波、16s DONE，奖励 4 件 | `[R696][CITY] wave=1 fired`、`wave=2 fired`、`wave=1 infected=` 且 `infected>0`、`wave=2 infected>0`、`reward_entities=4`...`result=PASS`；且 `Staring \d wave panic event` 计数 0、`Empty spawn area set` 计数 0 |
| **leak** | HOST+2 BOT 在区 351；BOT#3 钉在区 888 中心 (3737.5,2437.5,537.03) | 现状**无闸** → hold=1s 与 8s 照发 `ForcePanicEvent`；因任一存活者在 0x40，导演进入 final 分支 → 期望出现 `Staring 1 wave panic event`/`Staring 2 wave panic event` 与（若刷怪集为空）`Empty spawn area set`，`wave=1 infected=0`、`wave=2 infected=0` | 断言：`[R719] PIN_OK` 里 BOT#3 `botAreas=[...888...]`（确认落进 0x40 区）、`wave=1 fired`、导演出现 `Staring` 且 `infected=0` → **暴露成立**；若 `Staring` 不出现或 `infected>0` → 如实记录（证伪同样有价值，可能意味着 city 的 0x40 刷怪集非空） |

**探针技术细节（照抄 R718 成功流程）**：`SetOrigin` 钉位（容差 20u/45u 拉回）+ 满血 `SetHealth(100)/SetHealthBuffer(99)` + `sv_cheats 1; director_no_bosses 1; director_no_specials 1; nb_stop 1`（防 BOT 自主寻路把钉位拉开）；阶段 0 等 `NavMesh.GetNavAreaCount()>50` 与 4 名幸存者齐 → 打 `[R719] READY/PIN_OK`（含 `tf=1`、`attr_regions` 数、`propAtHost`/`propAtStray` = `R719AreaSpawnAttr` 探针值，用于顺带验证 4.4 的 API 可用性）；阶段 1 每 2s 打 `[R719] POS`（位置+区 ID+属性 API），28s 观察窗（16s 守点 + 6s 波次采样 + 0.8s 奖励校验 + 余量）后打 `[R719] DONE`。部署方式与 R718 相同：复制 `city_c3.bsp` → srctools 追加一个 `logic_script`（vscripts=r719_city_c3_probe）→ `r512_nav_patch_bspsize.mjs` 对齐 NAV bspSize → loose 放 `vscripts\`。**跑前必须先读 console.log 确认无报错再键控**（用户既定要求）。

**风险与注意**：① 钉位 BOT 被远程/近战感染者打倒也由 `R719KeepAlive` 兜；② `leak` 里 BOT#3 站在终局区可能吸引导演刷怪，导致 `infected>0` 不必然说明「未暴露」，因此判据以 `Staring`/`Empty spawn area set` 这两条引擎日志为主、`infected` 为辅；③ 探针自带 `logic_script` 与地图自带 `city_gameplay` 并存，不冲突（不同 vscripts 文件名）；④ 本模板不改 `city_gameplay.nut`，只读地打日志。

---

## 6. 主题④：通用精确闸设计建议（可落地）

### 6.1 设计原则

1. **正确性优先**：宁可多压波（玩家在 0x40 时暂缓放波、守点计时照走）也不误放；压波导致的少波不惩罚玩家（守满照发奖励并如实记 `waves`）。
2. **零 API 风险**：只用 ① 字符串/类名查找（`Entities.FindByClassname`）、② 玩家 `GetOrigin()`、③ `IsSurvivor()`（源码绑定已确认〔Q10〕）。不依赖 `GetSpawnAttributes`（未证实）。
3. **每张图只在「本图确实有 0x40」时启用闸**，避免 c1/c2 误压（c1/c2 的 0x40=0，若拿 c3 盒表在 c1/c2 上判定，可能把路过的正常玩家误判）。
4. **和 cruise 同构**：同一套 `WAVE_GAP=3.05`、`Z_TOL −24/+72`、`trigger_finale` 开关语义，便于代码审阅与回归。

### 6.2 选图（为何不能只靠 `trigger_finale`）

- `trigger_finale` 存在 ⇔ 0x40 存在，只在 city_c3、highrise_c3、metro_c3、cruise_c3 成立（§2.2），这 3 张 c3 用 `Entities.FindByClassname(null,"trigger_finale") != null` 做开关即可（R718 Q1 结论〔Q54〕）。
- **但 bridge/island/wheat 也有 0x40（1–4 区，NAV 补丁打位），却没有 `trigger_finale`。** 这几张图也有暴露（队友提前进终点安全屋的采光/医疗柜区），不能只靠 `trigger_finale` 跳过。
- 这三套主题的 c1/c2 同样没有 0x40，但**共用一个 `.nut`**（同一 `*_mech_zone` 三图各有锚点，见 §2.3）→ 需要一个「当前是哪张图」的选择器。源码快照未见 VScript 的 `GetMapName` 绑定（在 `game/server`、`game/shared` 全量检索未见 `"GetMapName"`/`Script_GetMapName`），因此用**锚点签名**选表：
  - 各主题脚本在 ready 帧已经读到锚点 `BX/BY/FLOOR_Z`（来自本图 `*_mech_zone`）；把 3（city/ metro/bridge）或 6（outdoor）个已知锚点写死成表，取 3D 最近者，误差 < 16u 判命中，命中哪张图就用该图盒表；都不命中 → 不启用闸并打一行 `gate=OFF anchor_unmatched` 日志（fail-open 但可观测）。
  - 锚点两两 3D 间距（`evidence/anchor_sep_r719.json`，由 `scan_r719.json` 的 `bsp.zones.*.origin` 计算）：city/highrise 最近 1976.2u（c2–c3）、最远 2894.1u（c1–c2）；metro 最近 680.1u（c1–c2）、最远 2374.0u；bridge 最近 **180.0u**（c1–c2）、最远 780.0u；outdoor 6 点最近 **147.1u**（island_c2–c3）、最远 2240.6u。→ 阈值取 **≤16u**（3D，含 `FLOOR_Z`）时最小余量 147.1/16≈9.2×、bridge 180/16≈11×，足够区分同主题三图；命中后打 `[GATE] anchor_match=<map> d=<距离>` 日志便于实机核对。
- 备选（不推荐，但更省事）：既然 bridge/island/wheat 的 0x40 盒只位于终点安全屋（离锚点 2700–5500u），也可以「不选图、直接对 3~6 个盒全图判」：c1/c2 的玩家在几何上落在这些盒里的概率极低，但**无法静态证明为 0**，因此不如锚点选图严谨。

### 6.3 逐图盒表规模（粘贴清单）

| 主题脚本 | 需内置盒表 | 盒数 | 备注 |
|---|---|---|---|
| city（city/highrise 共用） | `R719_BOXES_CITY_C3`（= highrise 同表） | **132** | 只用于 c3（`trigger_finale` 短路 + 锚点选图）；c1/c2 放行 |
| metro | `R719_BOXES_METRO_C3` | **69** | metro c3 专用（`trigger_finale`/锚点选图） |
| bridge | c1:1、c2:2、c3:3 | ≤3/图 | 无 `trigger_finale` → 锚点选图 |
| outdoor | island c1:1、c2:3、c3:2；wheat c1:2、c2:1、c3:2 | ≤3/图 | 同上 |
| cruise（已有） | 现 81 盒 → 建议换 85 盒 | 85 | 替换点：`mechanisms.mjs:137-219`〔Q44〕 |

文本直接取 `evidence/boxes_r719_squirrel.txt`（含 `<MAP>` 占位与数组结尾分号，格式即 `[[x0,x1,y0,y1,zlo,zhi], ...]`）。

### 6.4 代码结构（伪代码，Squirrel；与 cruise 现役同构）

```squirrel
// ====== 公共常量（每个主题脚本一份，前缀按脚本改 R696_/R661_/R697_/R698_）======
R696_WAVE_GAP <- 3.05;          // 导演 StartPanicEvent 3.0s 节流 + 0.05s 余量（mechanisms.mjs R656_WAVE_GAP）
R696_Z_TOL_DOWN <- 24.0;        // 向下容差（下台阶/落边）
R696_Z_TOL_UP <- 72.0;          // 向上容差（跳跃/空中原点抬升）
R696_BOX_TABLES <- { "c3": [...132 盒...] };   // 逐图盒表，来自 boxes_r719_squirrel.txt
R696_ANCHORS <- { "c1": Vector(...), "c2": Vector(...), "c3": Vector(...) }; // 锚点选图（3D）
R696_BOXES <- [];               // 本图生效盒表；空 = 闸关闭
R696_LAST_WAVE_AT <- -100.0;

// ====== 是否在 0x40 危险区（含任一盒即危险；口径 = R656_PointInFinaleBox）======
function R696_PointInFinaleBox(o) {
    local n = R696_BOXES.len();
    for (local i = 0; i < n; i++) {
        local b = R696_BOXES[i];
        if (o.x >= b[0] && o.x <= b[1] && o.y >= b[2] && o.y <= b[3]
            && o.z >= b[4] - R696_Z_TOL_DOWN && o.z <= b[5] + R696_Z_TOL_UP) return true;
    }
    return false;
}

// ====== 全员安全：所有「存活幸存者」都不在 0x40（team 过滤用 IsSurvivor，源码绑定已确认）======
function R696_AllOutsideFinale() {
    if (R696_BOXES.len() == 0) return true;               // 本图无 0x40（c1/c2）→ 直接放行
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null) {
        local sv = true;
        try { sv = p.IsSurvivor(); } catch (e1) {                       // 主口径（terrorplayer.cpp:377）
            local tm = 2; try { tm = p.GetTeam(); } catch (e2) { tm = 2; }
            sv = (tm == 2);                                             // 兜底口径（R697 实机验证过）
        }
        if (!sv) continue;
        local hp = 100; try { hp = p.GetHealth(); } catch (e3) { hp = 100; }
        if (hp <= 0) continue;
        if (R696_PointInFinaleBox(p.GetOrigin())) return false;         // 任一存活幸存者在 0x40 → 压波
    }
    return true;
}

// ready 帧（读到 *_mech_zone 锚点后）选择本图盒表：
//   1) trigger_finale 存在 → 该图是 c3，直接取 c3 表（city/metro 用；bridge/outdoor 无此实体，走 2）
//   2) 否则用锚点 3D 最近匹配：误差 ≤16u 命中即取该图盒表，未命中 R696_BOXES=[] 并 log gate=OFF
function R696_SelectGate() {
    if (Entities.FindByClassname(null, "trigger_finale") != null) { R696_BOXES = R696_BOX_TABLES["c3"]; return; }
    local a = Vector(R696_BX, R696_BY, R696_FLOOR_Z);
    local best = ""; local bd = 1e9;
    foreach (k, v in R696_ANCHORS) { local d = (v - a).Length(); if (d < bd) { bd = d; best = k; } }
    R696_BOXES = (bd <= 16.0) ? R696_BOX_TABLES[best] : [];
    printl("[GATE] anchor_match=" + best + " d=" + bd.tostring() + " boxes=" + R696_BOXES.len().tostring());
}

// ====== 两波：3.05s 节流 + 同 tick 只发一波（R718 已验证写法）======
local safeNow = R696_AllOutsideFinale();
local gapOk = (now - R696_LAST_WAVE_AT) >= R696_WAVE_GAP;
if (safeNow && gapOk) {
    if (R696_WAVES < 1 && R696_HOLD >= 1.0) { R696_WAVES = 1; R696_LAST_WAVE_AT = now; EntFire("director","ForcePanicEvent","",0,null); /*…*/ }
    else if (R696_WAVES < 2 && R696_HOLD >= 8.0) { R696_WAVES = 2; R696_LAST_WAVE_AT = now; EntFire("director","ForcePanicEvent","",0,null); /*…*/ }
}

// ====== 奖励顺延：最多等到 16+3.05s 把第 2 波按节流间隔送出后再结算 ======
if (R696_HOLD >= R696_HOLD_NEED) {
    local waitWave2 = (R696_WAVES == 1 && (now - R696_LAST_WAVE_AT) < R696_WAVE_GAP && R696_HOLD < R696_HOLD_NEED + R696_WAVE_GAP);
    if (!waitWave2) { /* STATE="DONE"; EntFire(maker,"ForceSpawn"); 记录 waves 数 */ }
}
```

### 6.5 性能与语义

- **开销**：每次 `AllOutsideFinale` ≤ 4 名幸存者 × 132 盒 = 528 次 AABB 包含测试（每盒 4 次浮点比较），只在「有波次待放」的 tick（`WAVES<2` 且 `hold` 已过 1s 门槛）以及 `gapOk` 判定成立前调用；波次发完（`WAVES==2`）或进入 DONE 后不再调用。相对同 tick 已有的 `FindByClassname(player)` 遍历与 `GetOrigin` 可忽略（R718 §3.3 对 81 盒量级的估算同结论〔Q56〕）。
- **语义**：`WAVES` 是「真正发出的波数」；压波只推迟，不取消奖励；守点计时（HOLD）照常按区内有人累计（`PlayerInZone` 不受闸影响）。
- **team 过滤**：`PlayerInZone` 与 `AllOutsideFinale` 都要用同一套 `IsSurvivor()` 过滤；city/metro/cruise/skyisle 四处的 `PlayerInZone` 属于必须补的项（§4.5 缺口 4）。
- **顺带建议（同批改，低风险）**：
  - metro：补 10s 超时→`DISABLED`（抄 city L169-177〔Q27〕）；状态机加 `DISABLED`；奖励自证改用 `delta = total − BASE_REWARD`（ready 帧采基线，抄 city〔Q63〕）或点名口径（抄 bridge〔Q41〕）。
  - cruise：81 盒→85 盒（§4.3），同步改注释里的「81 个/158100 点」。
  - skyisle：`R656_SkySealHasPlayer` 补 `IsSurvivor()`（无 0x40，但同属 team 过滤缺口〔Q47〕）。

### 6.6 落地与验收（下一轮主代理可直接排任务；本轮未做）

1. **只读预检**：把 `boxes_r719_squirrel.txt` 的逐图盒表贴入草稿脚本；用 `r719_boxes_check` 同款校验器对所有 132/69/≤3 盒再跑一遍（0 漏 0 多、谓词 0 误命中）。判据：与 `evidence/boxes_check_r719.json` 完全一致。
2. **静态选图自检**：把 `R696_ANCHORS` 与 `exposure_r719.json` 的 `anchor` 逐一对账（误差 ≤ 16u）；断言 city/highrise/metro c3 `trigger_finale!=null` 走短路，c1/c2 盒表为空。
3. **实机 A（positive）**：city_c3 全员在守点圆 → 两波按时发出、`Staring=0`、`Empty spawn=0`、奖励 4 件 PASS。
4. **实机 B（leak，加闸后）**：BOT#3 钉在区 888（0x40）→ 期望 `wave` 日志被压（`safeNow=false` 计数>0），若直到 16+3.05 仍未放则记 `waves=1` 且奖励照发；全程 `Staring=0` 与 `Empty spawn=0`。
5. **实机 C（回归）**：同 B 但 BOT#3 站回守点圆外非 0x40 区 → 两波正常。
6. **实机 D（bridge_c1 代表 outdoor/bridge 族）**：BOT 钉在终点安全屋 0x40 区（盒 1 个）→ 同上压波断言；同时确认 c1/c2 不误压（锚点选图 `gate=OFF` 日志）。

---

## 7. 未证实 / 待实机确认清单（禁止当结论引用）

| 项 | 现状 | 证据 | 下一步 |
|---|---|---|---|
| `area.GetSpawnAttributes()` 在 VScript 是否可调 | **未证实（源码无绑定，按不可用）** | §4.4（Q11、Q12、Q16、Q18、Q60） | R719 探针 `R719AreaSpawnAttr`（`propAtHost`/`propAtStray` 日志）；返回 −1 = 不可用 |
| `player.GetTeam()` 的 VScript 绑定 | 源码快照未见；但 R697 起 outdoor/bridge 在用且 R275 实机验证过（R698 study 佐证） | Q36、Q40、Q62 | 统一以 `IsSurvivor()` 为主（Q10 + R718 实机 `sv=1`） |
| city_c3 在任意存活幸存者位于 0x40 时 `ForcePanicEvent` 是否真的走 final 集并空刷 | 静态推导成立（Q01、Q02、Q06），R718 在 cruise 上实机见过同链 | Q57、Q61、G01 | §5 leak 探针（主判据：`Staring` / `Empty spawn area set`） |
| `GetMapName()` 类 VScript 接口 | 源码快照检索未见 | 本轮检索（`game/server`、`game/shared`） | 若未来确认可用，可把 §6.2 的锚点选图换成 map 名选表（更直观） |
| 路径长度精确度 | 区中心折线近似；未计开门/被挡 | §3.1 | 实机可用命令/脚本测速标定（不入本轮） |

---

## 8. 信心指数（用户对话原则要求每次回答后打分）

| 结论块 | 分数 | 依据/扣分点 |
|---|---|---|
| ① 距离/跳数/路径/步行时间与门审计 | **8.5/10** | 数字全部来自正式包 `.nav` 与 BSP 实体，脚本可复算、逐项有 JSON 字段；扣分：路径为区中心折线近似，速度取常量（220/264），未实机测速 |
| ② 逐图盒表 + 双层校验 + R718 81 盒审计 | **9/10** | 面积精确对账、5u 网格 0 漏 0 多、谓词 0 误命中；R718 审计直接读源码字面量；扣分：网格校验用「同层 bbox 矩形并集」口径而非 NAV 多边形 |
| ② 运行期 API 不可用判定 | **8/10** | 源码快照全量检索未发现绑定，R715–R718 实机记录无此 API；扣分：未实机证伪（R719 探针已留扣） |
| ③ 四脚本审计 | **9/10** | 逐行读当前文件并写入 `sources.json`（含 sha256），引文自检 60/60 命中 |
| ④ 通用精确闸设计 | **8/10** | 结构 1:1 复刻 R718 实机验证过的 cruise 写法，盒表与开关有数据支撑；扣分：未编译/未实机；锚点选图在 bridge 三图锚点间距 180u 需 16u 阈值（阈值余量 10×，但实机应打日志核对） |
| ⑤ 探针设计 | **7.5/10** | 站位静态核对到区号与盒命中；模板沿用 R718 已验证 API（SetOrigin/GetNavArea/GetID/IsSurvivor/nb_stop）；扣分：未实跑，BOT 钉位在终局区可能被导演刷怪干扰（已设 `director_no_specials/no_bosses`，仍待实测） |
| **综合** | **8.5/10** | ≥7，不触发低信心标注 |

---

## 9. 产物清单（全部在 `D:\L4D2_Work\_r719_study\`）

```
study.md                              本文件
sources.json                          29 文件 sha256/字节/mtime + 63 段行号原文引文 + 3 组检索 + 9 套 VPK 指纹 + 产物清单
tools\r719_scan.py                    → tools\evidence\scan_r719.json / scan_r719.txt / scan_r719_stdout.txt
tools\r719_navcache.py                → tools\_nav_cache\{27 图}.json、tools\evidence\navcache_r719.json
tools\r719_exposure.py                → tools\evidence\exposure_r719.json / exposure_r719.txt
tools\r719_boxes.py                   → tools\evidence\boxes_r719.json / boxes_r719_squirrel.txt
tools\r719_boxes_check.py             → tools\evidence\boxes_check_r719.json
tools\r719_r718box_audit.py           → tools\evidence\r718box_audit_r719.json
tools\r719_probe_static.py            → tools\evidence\probe_points_r719.json
tools\r719_anchor_sep.py              → tools\evidence\anchor_sep_r719.json
tools\r719_sources.py                 → sources.json
tools\r719_quotes_check.py            引文 token 自检（60/60 HIT）
probes\r719_city_c3_probe.nut.tmpl    city_c3 最小实机探针模板（positive / leak）
```
