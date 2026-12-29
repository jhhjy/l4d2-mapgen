# R681：metro 官方检查点真实键鼠走图收口与四项实机缺陷修复

> 轮次：R681（自动巡航）　日期：2026-12-29　环境：本机 Windows（门禁 token `d1c977581603`）
> 主代理裁定：质量优先；不设时间/额度上限；本轮所有技术修复由主代理直接裁定并实机复验，不逐项请示。
> 证据根目录：`D:\L4D2_Work\_r681_work\`、`D:\L4D2_Work\_r681_study\`。本报告所有数字均可从文中引用的日志/JSON 复核。

---

## 0. 结论速览

1. **真实碰撞/键鼠走图全链 PASS（第 6 轮）**：`r681_walk_probe.py` 用真实客户端输入（W 前进 + 鼠标转向 + E 键开门/关门，非传送、非脚本瞬移）连续走完 **metro_c1 → metro_c2 → metro_c3**：
   - c1 走图 59.0s（64/66 路点，真实 E 开起点门）、全员入屋 3.8s、主机真实 E 关终点门 23.3s → `THINK_START map=metro_c2`，c2 到达 4.7s；
   - c2 走图 67.6s（72/73 路点，真实 E 开起点门）、全员入屋 1.4s、真实 E 关终点门 22.9s → `THINK_START map=metro_c3`，c3 到达 3.5s；
   - 两次跨图状态继承均 5/5：`host_hp=73`、`weapon_rifle`、`bots=3`、BOT 血量多重集 `66,61,56`、`survivors=4`；
   - 总耗时 217.8s，`walk_result_r681.json`：`ok=true, reason=real_walk_c1_to_c2_to_c3_ok, script_errors=[], checkpoint_warnings=[], bot_relocated_lines=0`；
   - `walk_console_r681.log`（3,132 行）中 `negative flow` / `NAV ERRORS` / `Map is unplayable` / `Error reading map` / `FATAL` / `Host_Error` 均为 **0** 条（残余 1 条启动前 `Unable to load plugin "addons/metamod/bin/win64/server"` 为既有第三方加载提示，探针预检口径已排除）。
2. **通过实机走图连续定位并修复 4 个既有真实地图缺陷**（生成器 1 文件 4 处代码 + 三图实体/NAV 定点补丁，三图不重编译几何、只改 ENTITIES 与目标 NAV area）：
   - ① 检查点门 `returndelay=-1`（原缺省会约 0.1s 自动回弹，BOT 被锁门外）；
   - ② 安全屋 `func_nav_attribute_region` 四边内缩墙厚 `th`，并清除门外擦边 NAV area 的 `0x2800`（原 BOT 走到门外 1u 重叠小 area 就被判定“到终点”停住）；
   - ③ 旧链末关 metro_c3 增加 `info_target` `nav_flow_target`（原 `FindGoalArea()` 三路全空 → `m_goalArea=NULL`、flow 无效，`-dev` 弹 “NAV ERRORS / Map is unplayable!” 且 `info_survivor_rescue` 报 negative flow）；
   - ④ 3 个 `info_survivor_rescue` 从地板下 20u（`z=-768`）抬到地板顶面 +4（`z=-740`），消除 c1 两个救援点选到层下孤立 nav 小岛 410/3460 的 negative flow。
3. **最终候选与正式包**：`out_r681/metro/metro_campaign.vpk` **110,046,949 B / 88 条目 / SHA256 `a716c5a8a5464d186f0458a4064f92c7a1eee16f90947c52b2d3a5de825c0bb7`**；`vpk_audit_r681.json all_ok=true`；`final_packages/metro_campaign.vpk`、`SHA256SUMS.txt`、`README.md` 已更新，9 包复核 `mismatch=[]`；旧 R680 包备份 `_r681_work/original/metro_campaign_r680.vpk`。
4. **静态审计 43/43 PASS**（c1 14/14、c2 14/14、c3 15/15）：门 returndelay=-1（VMF/BSP 双证）、属性区实体=0、c3 `nav_flow_target` 存在且 c1/c2 无、9 个救援点全 `z=-740`、c1/c2 `info_changelevel` 配对、c3 `game_end=1`/`checkpoint_landmark` 保留、NAV 头 `bsp_size==BSP`、擦边 area 的 `0x2800` 已清、检查点 area 数/属性分布符合预期。
5. **R681-A（`z_checkpoint_debug 1` overlay 实机目检）未完成，已如实披露**：本地安装版 L4D2 server 执行该命令 4 次均返回 `Unknown command "z_checkpoint_debug"` / `Unknown command: z_checkpoint_debug`，控制台无此 ConVar（本地 2009 源码有 `checkpoint.cpp:25`），无法生成真实 overlay 文本；旧 `overlay_metro_c1_{start,end}.png` 为 853×480 坏图，**不可作验收证据**。本轮不对 overlay 实机目检宣称通过；只读学习线（`reports/r681_study_metro_overlay_attr_walk.md`）给出源码路径、6 个 zone 预期文本与遗留边界，后续需换支持该 ConVar 的服务端/调试构建补测。
6. **本轮改动源码**：仅 `repo/tool/coord2map.mjs`（+30/−3，全中文注释）4 处——门 `returndelay:"-1"`、属性区盒四边内缩 `th`、旧链末关 `nav_flow_target`、救援点 `z0+28`。三图补丁脚本全部留在 `_r681_work/`（未入库），补丁审计 JSON 全部 `ok=true`。
7. **后续队列（主代理裁定）**：city/highrise 等既有官方检查点地图在本轮修复前生成，存在同款“缺 returndelay / 属性区外沿擦门外 area”隐患（R680 探针曾用脚本强改 `m_flAutoReturnDelay=-1` 掩盖）；新建 **R682 READY**（P1，先只读审计再按需补丁重走图），原 R682 官方 finale 评估顺延为 **R683 TODO**；R634 历史 BLOCKED 保留。

---

## 1. R681-A：`z_checkpoint_debug 1` overlay 实机目检（未完成，原因与已有证据）

| 项目 | 事实 | 证据 |
|---|---|---|
| 目标 | metro 三图 c1/c2/c3 起点/终点共 6 个 checkpoint zone 的 overlay 文本/白框/门色实机目检 | QUEUE R681 判据① |
| 源码依据 | `ConVar ZombieCheckpointDebug("z_checkpoint_debug","0")`；每帧 `TerrorNavMesh::Update→UpdateCheckpoints→Checkpoint::Update` 画门中心十字、门红/绿框、zone 白框与文本 | `l4d2_src\...\checkpoint.cpp:25,375-438,839-846`（见学习报告 §1） |
| 实机尝试 | 探针 `r681_overlay_probe.py` 以 `+z_checkpoint_debug 1` 启动并先后经控制台/VScript/`point_servercommand` 发送 4 次；控制台均报 `Unknown command "z_checkpoint_debug"` / `Unknown command: z_checkpoint_debug` | `logs/overlay_result_metro_c1.json`（`cvar_unknown_lines` 4 条，`ok=false, reason=overlay_capture_incomplete`） |
| 截图 | `shots/overlay_metro_c1_start.png`、`overlay_metro_c1_end.png` 均为 853×480 坏图（无 overlay），**不作验收证据** | 文件尺寸 384,037 / 393,024 B；主代理目检确认不可用 |
| 判定 | **未完成（环境限制，不虚报）**。静态审计（R680 90/90 PASS + R681 学习线复算）只给“应有文本”：c1 起点 `UNUSED NO ZOMBIES`、终点 `UNUSED NO ZOMBIES OUTWARD`；c2 同；c3 起点 `UNUSED NO ZOMBIES`、终点（R680 基线）`UNUSED NO ZOMBIES` 无 `OUTWARD`；起点全员离开后翻 `UNUSED OPEN TO ALL`。R681 清除 c3 擦边 3798 后 c3 只剩起点 1 个 `0x2880` zone（14 area），不再有终点 zone | 学习报告 `reports/r681_study_metro_overlay_attr_walk.md` §1–§2 |

> 主代理裁定：不因安装版缺 `z_checkpoint_debug` 伪造 overlay 截图或改验收口径为“通过”；该项在报告中保留为未实机验证边界（信心 6.5/10 以下），后续队列在可用调试服务端补测。

---

## 2. R681-B：真实碰撞/键鼠走图 6 轮迭代与最终结果

### 2.1 走图方式与门禁

- 探针：`_r681_work/r681_walk_probe.py` + `r681_walk_probe.nut.tmpl`；真实启动 L4D2（`-insecure +sv_lan 1 -console -windowed 1280x720 -dev +sv_cheats 1 +map metro_c1 coop`），VScript 只读状态/注入 `logic_script`，**不使用 `setpos`/`noclip`/瞬移**；用 Windows `SendInput` 真实 W 键、鼠标相对位移与 E 键闭环走图；每轮启动前必须通过 `console.log` 预检（无 `Host_Error|FATAL|Engine Error|Error reading map|Unable to load map|Executing command failed`），旧 console 另存 `logs/console_pre_walk_r681_*.log`。
- 路线：`waypoints_metro_c{1,2,3}.json` 由 `r681_make_waypoints.py` 依据 R680/R681 NAV 生成（c1 66 点、c2 73 点、c3 不要求走完终点门，c3 仅验证到达与画面无弹窗）。
- 成功归档：结束时 `finally` 把游戏目录 staged loose BSP/NAV/VScript 移入 `game_loose_archive`；无残留编译/游戏进程。

### 2.2 6 轮迭代事实表

| 轮次 | 结果 | 观察到的真实缺陷/报错 | 根因与修复 | 证据 |
|---|---|---|---|---|
| 第1轮 | FAIL | c1 走图成功，但主机按 E 开门后约 0.1s 门自动回弹关闭，BOT 被锁在门外 | 生成器 `prop_door_rotating_checkpoint` 缺 `returndelay`，引擎缺省按 0 自动返回；官方 VMF 显式 `returndelay=-1`。修：`coord2map.mjs` 加 `returndelay:"-1"`；`patch_metro_door_returndelay.py` 对三图 6 扇门 VMF 插键 + BSP ENTITIES 加键 + NAV 头对齐 | `logs/patch_door_returndelay_r681.json`（ok=true） |
| 第2轮 | FAIL | 门保持打开，但 BOT 停在门外不进屋 | 安全屋 `func_nav_attribute_region` 盒外沿与门外 area 411 仅重叠 1.01u，运行期 `PostLoad` 把门外 area 411/1287/3573/1568/3798 误打 `0x2800`，BOT 站上门外 area 即被判定到达 checkpoint；修：`coord2map.mjs` 两盒四边内缩墙厚 `th`；`patch_metro_attr_bleed_r681.py` 删三图 12 个属性区实体并清 5 个擦边 area 误打（c1 `{411:0x2800}`、c2 `{1287:0x2880,3573:0x2800}`、c3 `{1568:0x2880,3798:0x2800}`）后重对齐 NAV | `logs/patch_attr_bleed_r681.json`（ok=true）；三图 `func_nav_attribute_region=0` |
| 第3轮 | FAIL（加载被截断） | c1 89.3s 走图+全员入屋+真实 E 关门成功，console 出现 `THINK_START map=metro_c2`、`Creating dictionary metro_c2`，但探针在门关 18s 后误判 `door_closed_but_no_changelevel` 并 terminate | 跨图加载 >18s，探针阈值过短。修：`r681_walk_probe.py` `closed_since` 18s→50s，`close_exit_door` 超时 35s→65s（中文注释） | `logs/walk_console_r681_fail.log`（该轮失败日志保留） |
| 第4轮 | FAIL（画面缺陷） | 转场与状态继承全 true，但 c3 到达截图出现红色弹窗 **“NAV ERRORS / Map is unplayable!”** | metro_c3 旧链无 `info_changelevel`（无 outward checkpoint）、无 `trigger_finale`/`SPAWN_FINALE`，`FindGoalArea()` 三路径全空 → `m_goalArea=NULL`、flow 无效；修：`coord2map.mjs` 对 `isRescue && !finaleRescue && !(checkpointChangelevel && _clHasNext)` 的旧链末关放 `info_target targetname=nav_flow_target`；`patch_metro_c3_flow_r681.py` 在 c3 VMF/BSP 插 `nav_flow_target`（origin `4558.77 3137.06 -740`）并重对齐 NAV | `logs/patch_metro_c3_flow_r681.json`（ok=true）；备份 `backup_r681_pre_flow_c3/` |
| 第5轮 | FAIL（验收口径） | c3 已无 negative flow/弹窗，c1/c2/c3 走图、转场、状态继承全 true；但 c1 加载时仍报 2 条 `info_survivor_rescue ... negative flow`（`(4559.98,2938.99,-768)`、`(4649.98,3078.99,-768)`），探针判定 `console_errors_present` | 救援点写在 `z0+4=-768`（地板顶 `-747.97` 下 20u），`GetRescueNavArea()` 在 c1 选到 `z=-768..-764` 的层下孤立 area 410/3460（主连通图外 flow=-1）；修：`coord2map.mjs` 改 `z0+28=-740`；`patch_metro_rescue_z_r681.py` 将三图 9 个救援点 z 统一 +28 并校验仅 ENTITIES lump 变化、NAV 头 bsp_size 一致 | `logs/patch_metro_rescue_z_r681.json`（ok=true，三图均 3 个点，仅 `BSP_LUMPS.ENTITIES` 变化，other_entity_changes=0） |
| **第6轮** | **PASS** | 全链干净：`ok=true`，`script_errors=[]`、`checkpoint_warnings=[]`、`bot_relocated_lines=0`、console `negative flow/NAV ERRORS/Map is unplayable` 全 0 | 最终候选打包并验证 | `logs/walk_result_r681.json`、`logs/walk_console_r681.log`、`logs/walk_run_r681_stdout.log`、`shots/walk_r681_c*.png` |

### 2.3 第 6 轮最终走图指标

| 阶段/图 | 指标 | 数值 |
|---|---|---|
| 环境 | 前台/鼠标校准 | `foreground_ok=true`，`mouse_yaw_slope=-0.2486`，`calib_dx=120` |
| c1 起点 setup | HP / 武器 / BOT / 人数 / 位置 / area | `73` / `weapon_rifle` / `3`（血量 `66,61,56`）/ `4` / `(-903,-1708,-747)` / area `13` |
| c1 走图 | ok / 耗时 / 路点 / 真实 E / 卡顿事件 | `true` / `59.0s` / `64/66` / 1 次 `tap_e_open_door` / `stuck_events=1` |
| c1 全员入屋 | ok / 耗时 / 位置 | `true` / `3.8s` / `(4704,2847,-747)` area `3940`，`inroom=4` |
| c1 关门转场 | ok / 耗时 / 方式 / E 次数 | `true` / `23.3s` / `via=transition_seen` / `e_presses=1`，`THINK_START map=metro_c2` |
| c2 到达 | ok / 耗时 / HP/武器/BOT/人数 / 位置 / area | `true` / `4.7s` / `73` / `weapon_rifle` / `3`（`66,61,56`）/ `4` / `(-1244,-1371,-747)` / `12` |
| c2 走图 | ok / 耗时 / 路点 / 真实 E / 卡顿事件 | `true` / `67.6s` / `72/73` / 1 次 `tap_e_open_door` / `stuck_events=1` |
| c2 全员入屋 | ok / 耗时 / 位置 | `true` / `1.4s` / `(3141,4412,-747)` area `13`，`inroom=4` |
| c2 关门转场 | ok / 耗时 / 方式 / E 次数 | `true` / `22.9s` / `via=transition_seen` / `e_presses=1`，`THINK_START map=metro_c3` |
| c3 到达 | ok / 耗时 / HP/武器/BOT/人数 / 位置 / area | `true` / `3.5s` / `73` / `weapon_rifle` / `3`（`66,61,56`）/ `4` / `(-1359,-1184,-747)` / `14` |
| 状态继承 c1→c2 | `persistence_c1_to_c2.ok` + 5 项 | `true`：`host_hp_same / host_weapon_same / bots_count_same / bot_hp_multiset_same / survivors_4` 全 true |
| 状态继承 c2→c3 | `persistence_c2_to_c3.ok` + 5 项 | `true`：同上全 true |
| 总结果 | ok / reason / elapsed / 错误 | `true` / `real_walk_c1_to_c2_to_c3_ok` / `217.8s` / `script_errors=[]`、`checkpoint_warnings=[]` |

### 2.4 实拍目检（主代理已 Read 三张 1280×720 原图）

- `shots/walk_r681_c1_start.png`：c1 起点安全屋内真实 HUD（HP 73、3 名 BOT 血条 66/61/56、M16 50/360），屏幕左上 VScript 调试行，无报错弹窗。
- `shots/walk_r681_c2_arrival.png`：c2 到达安全屋内，左侧为安全屋铁门（WRONG WAY / DEAD END 标识），HUD 仍 73/66/61/56 与 3 BOT，无换图失败/无错误弹窗。
- `shots/walk_r681_c3_arrival.png`：c3 到达画面正常，**无第 4 轮的 “NAV ERRORS / Map is unplayable!” 红色弹窗**；HUD 仍 73/66/61/56、3 BOT；左上 VScript 调试行仅见常规 `SCRIPT PERF WARNING`（引擎既有性能提示，非脚本错误）。

---

## 3. 四项修复落点与审计

### 3.1 生成器源码（`repo/tool/coord2map.mjs`，+30/−3，全中文注释）

| # | 位置（约） | 修改 | 依据 |
|---|---|---|---|
| 1 | 旧链末关 landmark 后（约 7514–7529 行） | `const _clNeedFlowTarget = isRescue && !opt.finaleRescue && !(opt.checkpointChangelevel && _clHasNext);` 成立时生成 `info_target targetname="nav_flow_target"` at `(sx, sy, z0+32)`，并记 `stats.flowTargetOldChain` | 本地源码 `terrornav.cpp:3380-3394`（`FindEntityByName(NULL,"nav_flow_target")→GetNearestNavArea(...,0,200)`）；实机第 4 轮 c3 弹 NAV ERRORS |
| 2 | 安全屋属性区两盒（约 7572–7589 行） | `func_nav_attribute_region` checkpoint/nomobs 两盒由 `[sx±half, sy±half]` 改为 `[sx-half+th, sy-half+th]–[sx+half-th, sy+half-th]`，只覆盖室内净空 | 实机第 2 轮 c1 门外 area 411 与盒底仅 1.01u 重叠被误打 `0x2800`，BOT 停门外 |
| 3 | 检查点门实体（约 7641–7645 行） | `prop_door_rotating_checkpoint` 新增 `returndelay: "-1"` | 官方 VMF `l4d_deadline01.vmf`/`tutorial05_complete.vmf` 均显式 `returndelay=-1`；源码 `props.cpp:4844`、`basepropdoor.h:184` 缺省自动返回；实机第 1 轮门 0.1s 回弹 |
| 4 | 救援重生点（约 7676–7682 行） | `info_survivor_rescue` origin 由 `z0+4` 改 `z0+28`（地板顶面 `z0+24` +4） | 实机第 5 轮 c1 两个 rescue 点 z=-768 选到层下孤立 area 410/3460 报 negative flow |

> 说明：本次三图不重编译 geometry/lighting（`world` 刷体、材质、光照、cubemap 未动），只通过补丁脚本同步 VMF/BSP 的 ENTITIES 与 NAV 目标 area；所有补丁均做“仅目标实体变更/仅目标 area 变更”的逐项断言。

### 3.2 三图候选文件（`out_r681/metro/`）

| 文件 | 字节数 | SHA256（短） |
|---|---:|---|
| `metro_c1.bsp` | 15,124,478 | 见 `static_audit_r681.json` |
| `metro_c2.bsp` | 15,668,134 | 同上 |
| `metro_c3.bsp` | 15,674,267 | 同上 |
| `metro_c1.nav` | 1,419,664 | 同上 |
| `metro_c2.nav` | 1,364,196 | 同上 |
| `metro_c3.nav` | 1,700,412 | 同上 |
| `metro_campaign.vpk` | **110,046,949** | `a716c5a8a5464d186f0458a4064f92c7a1eee16f90947c52b2d3a5de825c0bb7` |

三图 NAV：areas 1,635 / 1,576 / 1,773；检查点 area 数 29 / 17 / 14；属性分布 c1 `{0:1606, 10240:15, 10368:14}`、c2 `{0:1559, 10240:7, 10368:10}`、c3 `{0:1756, 10368:14, 65536:3}`（`static_audit_r681.json`）。

### 3.3 静态审计与 VPK 审计

- `logs/static_audit_r681.json` **43/43 PASS，all_ok=true**（c1 14/14、c2 14/14、c3 15/15）：检查项含 VMF/BSP 门 returndelay=-1 双证、`func_nav_attribute_region=0`、c3 唯一 `nav_flow_target` 与 origin 一致、9 个 rescue z=-740、c1/c2 changelevel-landmark 配对、c3 game_end/checkpoint_landmark 保留、NAV 头 bsp_size 与 BSP 等长、擦边 area 0x2800 清除、NAV 检查点数量/属性分布。
- `audit_vpk_r681.mjs` → `logs/vpk_audit_r681.json`：`all_ok=true`，88 条目全 CRC 通过、三关 3 BSP+3 NAV 与磁盘逐字节 SHA256 一致、`missions/metro.txt` 与 `addoninfo.txt` 存在、`issues=[]`。
- 打包：`repack_metro_vpk_r681.mjs` → `logs/repack_metro_vpk_r681.json`：旧 R680 包 110,048,366 B / 88 条 / SHA `4c91a2...`，新包 110,046,949 B / 88 条 / 6 条 BSP/NAV 替换、82 条不变已核、`issues=[]`、`ok=true`。

### 3.4 final_packages 更新

- `logs/final_packages_update_r681.json`：`all_ok=true`；旧 `final_packages/metro_campaign.vpk`（R680，110,048,366 B / `4c91a229...`）备份到 `_r681_work/original/metro_campaign_r680.vpk`；复制新包后 SHA=`a716c5a8...`；`SHA256SUMS.txt` 对应行替换 1 行，9 包全量复核 `mismatch=[]`；`README.md` 标题改 “2026-12-29 R681 后” + 说明段追加 R681 + metro 行更新为 R681。

---

## 4. 学习线（R681-C）

- 只读 OrganizerAgent 产出原始目录 `D:\L4D2_Work\_r681_study\`：`r681_study_report.md`（53,485 B）、`audit_metro_r681.py`（53,914 B）、`metro_study_r681.json`（607,093 B）、`_run_stdout.txt`。未改仓库/autopilot/STATE/QUEUE、未启动游戏、未编译、未提交。
- 报告副本已放入仓库：`reports/r681_study_metro_overlay_attr_walk.md`（与原稿同字节）。
- 核心内容：① overlay 源码调用链/绘制内容/可见条件与三图 6 zone 预期文本；② 属性区擦边 6 个 area 的精确距离与“不会早触发换图”的门碰撞带推导（含 c2 end area 3573 距 changelevel 1.97u 的边界分析）；③ 三图 NAV Dijkstra 预判路线（c1 65 hops/10492.8u、c2 74 hops/10830.9u、c3 71 hops/10318.2u）与 BOT/门/楼梯风险；④ 基于 R680 基线的 c3 终点 attr 顶 z 低 0.03125u 发现（后由 R681 清除属性区实体 + 加 flow target 解决）。
- 披露：该学习报告基于 **R680 基线**（20:10 完成，早于 R681 第 2–6 轮修复），其中 c3 “end zone 仅 area 3798”等描述是修复前快照；最终态以本报告第 3 节 `out_r681` 审计为准。

---

## 5. 边界、未实机验证与低信心（<7 分项加粗）

| 项目 | 状态/信心 | 说明 |
|---|---|---|
| c1→c2→c3 真实键鼠走图 | 9.0/10 | 第 6 轮探针真实输入/碰撞、两次换图、两次状态继承 5/5、console 0 报错；三张实拍已目检。探针由脚本驱动鼠标/键盘而非人工手操，仍有探针自动化不确定性。 |
| c1/c2/c3 全图到达画面 | 8.5/10 | c1/c2 均真实走完 64/66、72/73 路点（最后 1–2 点为房内定位点）；c3 只验证到达安全屋/画面无弹窗，未走 c3 整关。 |
| **R681-A overlay 实机目检** | **未完成（6.0/10 以下）** | 安装版 server 无 `z_checkpoint_debug` 命令，无法实机核对 6 zone overlay 文本/白框；仅保留源码与静态推导，不能当作实机通过。 |
| c3 旧链终局 | 8.0/10 | 本轮只验证 c3 到达、无 NAV ERRORS/negative flow、`game_end`/`checkpoint_landmark` 静态保留；未重走 c3 全程/触发终局（R680 旧链冒烟 PASS 沿用）。 |
| 全类型地图同款缺陷排查 | **7.0/10 以下（待 R682）** | 本轮只定位并修复 metro 三图；city/highrise 等既有包存在同款 `returndelay`/属性区擦边隐患，尚未审计/修补。 |

---

## 6. 下一步（队列更新）

- **R682 READY（P1）**：对 city/highrise 等既有官方检查点地图（以及六类三关）只读审计：`prop_door_rotating_checkpoint` 是否缺 `returndelay=-1`、`func_nav_attribute_region` 是否擦到门外 NAV area、旧链末关是否需要 `nav_flow_target`、`info_survivor_rescue` 是否嵌入地板/落孤立 area；按质量优先决定是否补丁重编译、重走图与重打包。
- **R683 TODO（原 R682）**：metro_c3 终局是否升级官方 `trigger_finale` 链的主题专项评估（先学后做，不直接改图）。
- **R681 遗留**：在有 `z_checkpoint_debug` 的调试服务端上补做三图 overlay 实机目检（或确认 Windows 安装版永久无此 cvar 后用静态审计作为替代验收口径，需用户在后续轮次明确）。
- R634 历史 BLOCKED 保留。

---

## 7. 隐私扫描、本地提交与信心指数

- 隐私扫描：`_r681_work/logs/privacy_scan_r681.json`；扫描 4 个待提交文件（`tool/coord2map.mjs`、本报告、stats JSON、学习报告副本），模式：Windows 用户路径、ASUS 路径、主机名、GitHub 用户名、env_id、密钥样式；首次扫描命中本报告页眉主机名 1 处，已删除该主机名并复扫 **0 命中 / all_ok=true**。
- 本地提交：本轮提交文件为 `tool/coord2map.mjs`、`reports/r681_metro_checkpoint_realwalk.md`、`reports/r681_metro_checkpoint_realwalk_stats.json`、`reports/r681_study_metro_overlay_attr_walk.md`；不 push；不 `git add -A`（不碰既有未跟踪 reports/navgen_*.json 与 r148_*.json）。
- **综合信心指数：8.4/10**。扣分项：R681-A overlay 实机目检未完成（环境缺 cvar，低于 7）；走图为脚本驱动键鼠而非人工手操；c3 仅到到达画面未重走终局；学习报告为 R680 基线快照。
