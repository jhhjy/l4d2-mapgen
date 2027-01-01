# R725 只读学习线：① 守点可读倒计时/进度反馈 ② 成品缺材质（洋红/白线框）自动门禁

- 轮次：R725（只读学习线 / 子代理）
- 日期：2027-01-01
- 范围约束：**不启动游戏、不编译、不改 repo / autopilot / final_packages**；只允许写 `D:\L4D2_Work\_r725_study\`。本目录只产出 `study.md` 与 `sources.json` 两个文件。
- 结论性质：**本文全部为规格草案与建议，本轮不实施任何代码/资源改动**（实施边界见第 ③ 节）。
- 证据口径：
  - 代码侧：逐行通读 `metro_gameplay.nut`(465 行)、`vpk.mjs`(285 行)、`find-materials.mjs`、`auto-material-scan.mjs`、`r631_pack_final_campaigns.py` 第 110–690 行；其余文件定点检索/定点阅读，逐条标 `file:line`。
  - 实机记录：`make_maze_alone.py:2225-2235` 的「11-20 修正 25」是同一台机器、同一 L4D2 版本的实机截图 + console 探针记录（非本轮新测，属**历史实测证据**）；本轮**没有**新跑游戏或探针。
  - 输入文件 SHA-256/字节数/引文全部落在 `sources.json`（21 个文件，含 1 个取样 VMF）。

---

## ① 守点可读倒计时 / 进度反馈

### 1.1 现状盘点（四套 gameplay.nut 同构）

| 事实 | 证据（file:line） |
|---|---|
| 四套脚本是同一个状态机模板，各 5 处 `*Say(` 调用（含 1 处定义），全部是一次性整句，**0 处周期性倒计时** | `metro_gameplay.nut:41-44,377,404,431,458`；`city_gameplay.nut:41-44,440,467,494,521`；`outdoor_gameplay.nut:41-43,357,384,411,438`；`bridge_gameplay.nut:43-45,355,382,409,436`（本轮 Select-String 计数：4 文件各 5 条命中） |
| 提示通道 = `point_servercommand` 的 `Command "say <text>"`，**故意 ASCII 英文**以免控制台编码乱码 | `metro_gameplay.nut:10`（注释）、`:40-44`（`EntFire("metro_mech_cmd","Command","say "+text,0,null)`）；`city_gameplay.nut:41-44`；`outdoor_gameplay.nut:41-43`；`bridge_gameplay.nut:43-45` |
| 守点时长 16 s、离区 6 s 复位、复位冷却 8 s | `metro_gameplay.nut:19-21`；`city_gameplay.nut:19-21`；`outdoor_gameplay.nut:19`；`bridge_gameplay.nut:22` |
| 主循环 `R661_MetroThink` 每 0.15 s tick，`dt=now-R661_LAST` 带掉帧保护（>0.6 s 按 0.2 s 计） | `metro_gameplay.nut:299-335` |
| 状态迁移点：IDLE→ACTIVE（红灯/警铃/震屏/say）| `metro_gameplay.nut:364-380`（374 红灯、375 警铃、376 震屏、377 say） |
| ACTIVE 内：区内有人累计 `R661_HOLD += dt`；离区 6 s → IDLE + 8 s 冷却 + 琥珀灯 + say | `metro_gameplay.nut:384-408`（403 琥珀、404 say、401 `R661_RETRY_AT=now+8`） |
| 第 1/8 秒两波 ForcePanicEvent（受 0x40 安全闸与 3.05 s 间隔约束）| `metro_gameplay.nut:410-443`（429、438 ForcePanicEvent；431 wave1 say） |
| 守满 16 s：DONE + ForceSpawn 4 件 + 铃 + 绿灯 + say | `metro_gameplay.nut:448-462`（455 ForceSpawn、457 绿、458 say） |
| 信标灯是**单个** `env_sprite`：`sprites/light_glow03.vmt`，rendermode 5，VScript 用 `NetProps.SetPropInt(m_clrRender)` 改色 | 生成器 `metro.mjs:2956-2963`（实体）、`metro_gameplay.nut:46-79`（打包 RGBA 写 m_clrRender + m_nBrightness=255）、`:82-85`（Beacon 封装） |
| 四图灯色约定：metro 琥珀(255,160,48)/红(255,72,48)/绿(96,255,120)；bridge 冰青蓝(64,192,255)/检修红(255,48,32)/完成青绿(64,255,200)，且 bridge 的 `R698_BridgeBeacon` 已带 stateTag 日志 | `metro_gameplay.nut:328,374,457`；`bridge_gameplay.nut:85-89,307,352,381,435` |
| 机关实体除信标外还有 `ambient_generic`×2、`env_shake`、`point_servercommand`、`point_template`、`env_entity_maker`、`logic_script`——**全部为点实体，无阻挡几何** | `metro.mjs:2917-3000`（`stats.metroMechanicHoldout = 1` 在 `:2998`） |
| cruise/skyisle 的机关层 `mechanisms.mjs` 复制了同一套 say+单信标模板 | `mechanisms.mjs:88-90,134-136,404,431,460,487` |

结论：**唯一可读反馈 = 左下角聊天栏一次性整句 + 世界内 1 颗变色灯球**；16 s 守点过程对玩家是黑盒（R724 学习线 `:85-88` 的 P0 判断得到代码证实）。

### 1.2 仓库内已有的 HUD/屏幕文字踩坑记录（关键，决定了方案取舍）

1) **`tool\make_maze_alone.py:2225-2235`「11-20 修正 25 · HUD 文本的全部实测结论，别再试第二遍」**（历史实机实测，2560×1440 截图 + console 探针）：
   - ✗ `game_text` + `logic_auto OnMapSpawn → Display`：不显示（activator 不是玩家）。
   - ✗ `game_text` + `trigger_multiple OnStartTouch → Display`（activator=玩家本人）：探针确认触发 4 次（四名幸存者），屏上仍无字；换 `spawnflags=1`（全体）也一样；官方 c1m1/c2m1/c5m1/c4m1 里 `game_text` 数量均为 0。
   - ✗ `env_instructor_hint` + `ShowHint`：server.dll 字段都在、实体也生成了，但 L4D2 没有对应图标/提示资源，屏上同样什么都没有。
   - ✓ 聊天栏 `say`：一定可见（实机截图左下角正常出字）。
   - 结论：`make_maze_alone.py:2235-2237` 明确「目标提示统一走 point_servercommand 发 say，不再用 HUD 文本实体」。

2) **`reports\r706_video_watch_notes_p2.md:47-56` + `_r706_study\study.md:14-15,51,160-171`**（R706 学习线，只读文档/源码研究，**未实机**）：
   - 曾把 `env_instructor_hint` 列「首选」、`game_text` 列「备选」，但同时写明：VDC 标 `game_text`「Bug: Doesn't work in L4D2」；`env_instructor_hint` 有硬限制（`ShowHint` 默认仅 `!activator` 可见、同一时刻只能挂 1 个 hint）；并写明「**必须实机验证**」，建议下一轮先跑实机探针。
   - R706 扫描 35 张官方 DLC/update/SDK 散装 BSP（34 张扫到）留下的证据 `_r706_study\tools\evidence\official_text_entities.json`：本轮汇总 34 张图 → `env_instructor_hint=9`（全部在 `c6m3_port.bsp` 8 个，targetname 为 `l4d1_temp_text*`；`c13m2_southpinestream.bsp` 1 个 `water_current`）、`game_text=0`、`env_hudhint=0`、`point_message=0`、`info_game_event_proxy=166`。
   - R706 同时统计我方 city/highrise/metro 三战役的 `game_text / instructor_hint / hudhint / point_message` 均为 0；现有提示只有 `R696_CitySay` / `R661_MetroSay`（`_r706_study\study.md:160-171`）。

3) **冲突裁定（按证据强度）**：R706 学习线的「首选 instructor_hint」来自源码/VDC 推理，且它自己标了"未实机"；`make_maze_alone.py:2225-2235` 是实机实测且明确失败。因此本草案把 `env_instructor_hint / game_text` 归为「**未经翻案的实机不可用**」，不进入推荐方案；若将来要用，必须先做一次只读实机探针翻案（R706 已提同样要求）。

4) **`point_worldtext`**：本轮在 `tool\lib`、`tool\vscripts`、`tool\scripts`、`docs`、`maps`、`reports`、`tool\maps` 全量检索 `env_instructor_hint|game_text|point_worldtext|instructor_hint|ShowHint|hint_caption` 只命中 3 个报告文件（`r655_supply_balance_audit.md`、`r706_video_watch_notes_p2.md`、`r724_study_metro_city_mechanics_from_watch.md`），**仓库内 0 处 point_worldtext 用法/记录**；R706 的实体表也未收录它；官方 34 图统计为 0。推断它不属于 L4D2 实体集（属 CS:GO/Portal2 系）——**未在 server.dll 实测确认，信心 7/10**。

### 1.3 方案对比（多人 coop + 单机可见性 / 字符限制 / 改动面 / 风险）

| 方案 | 机制 | coop 可见性 | 单机可见性 | 限制 | 是否改 VMF 实体 | 是否需重编地图/重烘 NAV | 是否影响 0x40 安全闸 / 打包闭包 | 结论 |
|---|---|---|---|---|---|---|---|---|
| **A. 每 4 s `say` 报剩余秒** | 沿用现有 `*Say()` | 全玩家可见（服务器 say 广播，现有四图生产文案即走此路；maze 实测 4 人同屏可见） | 可见（同一通道实机截图证实） | 聊天栏左下角、会滚屏；16 s 共 3 条倒计时可接受；英文/ASCII 最稳（`metro_gameplay.nut:10`）；聊天单条长度引擎上限约 255 字符（**未实机验证**，本草案文案 < 80 字符，远低于任何上限） | 否 | 否（只改 .nut） | 否；但改后需把新 `.nut` 同步进各图 `.assets` 并重打 VPK（r631 打包从 `.assets` 收脚本，`r631_pack_final_campaigns.py:358-385`） | **首选（与 B1 并用）** |
| **B1. 现有单信标按段变色/闪** | 同一 `env_sprite`，按 `R661_HOLD` 段阈值写 `m_clrRender` | 全玩家一致（世界实体） | 一致 | 需玩家看得到信标；只能 1 颗灯表达"进度"，靠颜色阶梯+末段闪烁可读 | 否 | 否（纯 VScript） | 否 | **首选（与 A 并用）** |
| **B2. 新增 3–4 颗 env_sprite 灯带** | 生成器把 1 颗信标复制成 N 颗横排/竖排，逐段点亮 | 世界内可见，但比聊天栏更依赖视角 | 一致 | 改生成器 → 重生成 VMF → **需一整轮编译 + 烘焙 NAV + 打包验证**；点实体不影响 NAV 与几何，但属于大改动 | **是**（新增点实体） | **是**（重编/重烘/重整体验） | 不动 0x40 盒表逻辑，但新增实体需进入打包闭包/审计 | **备选（下一轮全量重编时顺带做）** |
| C. `env_instructor_hint` | 实体 + `ShowHint` | R706 记：`ShowHint` 默认仅 `!activator` 可见、同时只能 1 个 | 未验证 | **maze 实机实测不上屏**（`make_maze_alone.py:2232-2233`）；官方 34 图仅 2 张共 9 个（`official_text_entities.json`） | 是 | 是 | 新增实体 | **不推荐（除非实机探针翻案）** |
| D. `game_text` | 实体 + `Display` | 实测不上屏 | 实测不上屏 | maze 两种触发方式都失败（`:2226-2231`）；VDC 标 Bug；官方 34 图 0 使用 | 是 | 是 | 新增实体 | **不推荐** |
| E. `point_worldtext` | 世界悬浮字实体 | 未知 | 未知 | 仓库 0 使用、官方 0 使用、R706 实体表未收录，推断 L4D2 无此实体 | 是 | 是 | 新增实体 | **不推荐（不要投入）** |

> 关于「是否改地图实体或仅改 VScript」的直接回答：**A + B1 只需改 VScript（4 个 `.nut`，可抽公共 helper，但按现行逐图复制惯例最稳妥是四份同构补丁）**；B2/C/D/E 都要改生成器并重编地图。

### 1.4 推荐方案规格（首选 A + B1；备选 B2）

#### 1.4.1 倒计时节奏与文案（逐 seg，ASCII，沿用各图前缀）

状态机不变，只在 ACTIVE 内新增「段阈值 say 一次」的哨兵变量（每回合/复位清零），阈值取 `R661_HOLD`（累计守点秒，不是墙钟），节点对齐既有波形（1 s 第 1 波、8 s 第 2 波、16 s DONE）：

| 触发条件（hold 首次 ≥ 阈值） | 剩余秒 `ceil(16 - hold)` | metro 文案（示例） | city / outdoor / bridge 对应文案 | 备注 |
|---|---|---|---|---|
| 入区 t=0（已有，不改） | 16 | `[METRO] Emergency power relay armed! Hold B2 for 16s for the cache.` | 现有各自入区句 | 保留 |
| hold ≥ 4.0 | 12 | `[METRO] Hold B2: 12s left.` | `[CITY] Hold the signal zone: 12s left.` / `[OUTDOOR] Hold the clearing: 12s left.` / `[BRIDGE] Hold the bridge deck: 12s left.` | 新增 |
| hold ≥ 8.0 | 8 | `[METRO] Hold B2: 8s left.`（同刻 8 s 第 2 波，已有句 `Wave incoming!` 保持不动） | 同构 | 新增；与 wave2 同帧可接受（两行先后） |
| hold ≥ 12.0 | 4 | `[METRO] Hold B2: 4s left.` | 同构 | 新增 |
| hold ≥ 16.0（已有，不改） | 0 | `[METRO] Power restored! Emergency cache unlocked.` | 现有完成句 | 保留 |
| 离区 ≥ 6 s 复位（已有，不改） | — | `[METRO] Relay tripped. Reset in 8s - return to retry.` | 现有复位句 | 保留 |
| 复位冷却到期（新增一次） | — | `[METRO] Relay reset complete - step into B2 to retry.` | 同构 | 仅在 `RESET_COUNT>0` 时发一次；不发则玩家不知道 8 s 到了 |
| （可选 P1）离区提示 | — | `[METRO] Out of zone! Hold paused.` | 同构 | 离区瞬间发一次（`OUTSIDE_SINCE` 由 -1 置位时）；需与 6 s 复位句不重发 |

— 若想更"逐秒"：把 4/8/12 改成每秒 1 条共 13 条（16→4）；**不建议**（聊天栏刷屏、coop 语音被淹）。4 s 步进是上限折中。

#### 1.4.2 信标分段（B1，零新增实体）

以 metro 为例（bridge 沿用其冰青蓝主题，自行替换基色）：

| 状态 / hold 段 | RGBA（r,g,b，alpha 固定 255） | 视觉含义 |
|---|---|---|
| IDLE | (255,160,48) 琥珀（现有） | 待机 |
| ACTIVE 0 ≤ hold < 4 | (255,72,48) 红（现有） | 守点开始 |
| 4 ≤ hold < 8 | (255,150,40) 橙 | 25% |
| 8 ≤ hold < 12 | (255,232,64) 黄 | 50% |
| 12 ≤ hold < 16 | (96,255,180) 亮青绿 + 末段每 0.4 s 在亮度 255/128 间闪（可选） | 75%，冲刺 |
| DONE | (96,255,120) 绿（现有） | 完成 |
| RESET 冷却 | 琥珀（现有） | 待机 |

实现要点：只在**段号变化时**写一次 `NetProps.SetPropInt(m_clrRender)`（避免每 tick 写属性）；颜色必须走现有 `R661_ClampByte` 打包公式 `r+g*256+b*65536-16777216`（`metro_gameplay.nut:50-71`：Color*Value 会把 alpha 清零导致精灵隐身，R656 实机教训）；bridge 的 `R698_BridgeBeacon(r,g,b,stateTag)` 已自带日志，直接复用。

#### 1.4.3 伪代码规格（仅草案，中文注释，未落地）

```squirrel
// —— 新增哨兵（OnPostSpawn 与进入 ACTIVE/复位时清 0）——
R661_NEXT_HINT <- 4.0;      // 下一条倒计时文案的 hold 阈值（4/8/12，16 后停）
R661_RETRY_SAID <- false;   // 冷却到期提示是否已发

// —— ACTIVE 内、累计 R661_HOLD 之后，调用一次（放在波次判断之前，不影响 R719 逻辑）——
function R661_TickCountdown()
{
    local thresholds = [4.0, 8.0, 12.0];          // 对应剩余 12/8/4 秒
    if (R661_NEXT_HINT >= 4.0 && R661_HOLD >= R661_NEXT_HINT)
    {
        local remain = （R661_HOLD_NEED - R661_NEXT_HINT）.tointeger();  // 12 / 8 / 4
        R661_MetroSay("[METRO] Hold B2: " + remain + "s left.");          // 只发一次，不刷屏
        R661_NEXT_HINT = R661_NEXT_HINT + 4.0;                             // 4 -> 8 -> 12 -> 16(停)
    }
    // 分段灯色：按段号写一次颜色（阈值与文案同源，避免文案与灯不一致）
    local seg = （R661_HOLD >= 12.0 ? 3 : （R661_HOLD >= 8.0 ? 2 : （R661_HOLD >= 4.0 ? 1 : 0）））;
    if (seg != R661_SEG)
    {
        R661_SEG = seg;
        local c = [[255,72,48],[255,150,40],[255,232,64],[96,255,180]][seg];
        R661_MetroBeacon(c[0], c[1], c[2]);
    }
}

// —— IDLE 分支里、now >= R661_RETRY_AT 且 RESET_COUNT>0 且 !R661_RETRY_SAID ——
R661_RETRY_SAID = true;
R661_MetroSay("[METRO] Relay reset complete - step into B2 to retry.");
```

（实际实现建议四图同构复制；也可在 `metro_gameplay.nut` 内抽成带前缀参数的通用函数再由四图 `include`，但现行做法是逐图独立脚本，不要引入跨图 include 依赖，避免打包冲突规则变化——`r631_pack_final_campaigns.py:369-382`。）

### 1.5 ①验收判据（可直接写进测试脚本/人工清单）

| # | 判据 | 方法 |
|---|---|---|
| 1 | 进入守点区后 ≤ 4.2 s 内屏上出现「12s left」；此后每 4 s 一条，直到 16 s 完成 | 实机录屏 + `console.log`（`say` 同时进服务器控制台） |
| 2 | 完整 16 s 守点恰发 3 条倒计时（12/8/4），不漏不重（掉帧 dt 钳制不得重复发同阈值）| grep console.log 计数 |
| 3 | 复位后 8 s 冷却满时发 1 条 ready 提示；冷却期间 0 条倒计时 | console.log |
| 4 | 守点期间既有 4 条 say 一句不丢、文案不变（入区/波1/复位/完成）| 与 `metro_gameplay.nut:377,404,431,458` 逐字比对 |
| 5 | 信标颜色按段变化且只在段切换时写 NetProps（日志加 `beacon seg=N` 计数，每回合 ≤ 4 次）| console.log + 画面 |
| 6 | 0x40 安全闸回归：wave=1 / wave=2 日志行数、时刻与改前一致；ForcePanicEvent 仍是 2 次 | console.log 对照基线 |
| 7 | 纯 VScript 改动：重打包后 BSP / NAV / VMT / VTF 的 SHA-256 全不变，仅 `scripts/vscripts/*.nut` 哈希变化 | pack manifest 对比 |
| 8 | coop（≥2 人）+ 单机各走一遍，所有玩家聊天栏都能读到倒计时 | 实机（需主线排期，不在本轮） |
| 9 | NAV 连通/`nav_lint` 不需重跑（未改几何），但发布门禁仍应跑一次确认文件未动 | 已有审计脚本 |

### 1.6 ①风险与未验证项

- 聊天单条长度上限（约 255 字符）与 `say` 在极限频率下的引擎节流：**未实机验证**（信心 7/10）；本方案 16 s 仅 3 条、单条 < 70 字符，安全余量大。
- `maze` 的 4 人实机截图是本地工程历史证据，**本轮未重测**；若担心 L4D2 版本差异，可由主线在下一轮实机顺带确认。
- 倒计时文字用英文 ASCII 是刻意（`metro_gameplay.nut:10`）；若要做中文需走本地化 `#token` 路线，R706 未验证 addon 语言文件加载（`_r706_study\study.md:17,127-128`），本草案不碰。
- B1 的"颜色阶梯"对色弱玩家不友好；备选可在最后 4 s 加闪（亮度切换）弥补，仍属纯 VScript。
- 方案 A 依赖聊天栏有玩家会看；极端依赖战斗视野时不如 B2 沉浸——定 B2 为下一轮全量重编时的顺带升级项。

**① 置信度：方案取舍 8.5/10；代码盘点 9/10；行文文案为设计建议 8/10。**

---

## ② 成品缺材质（洋红/白线框）自动门禁

### 2.1 现状盘点：已有"选材工具"和"打包期闭包校验"，**没有"生成后独立的成品门禁"**

| 现状 | 证据（file:line） |
|---|---|
| `find-materials.mjs` 是手工选材辅助：从 `pak01_dir.vpk` 列 `.vmt`，末尾硬编码 7 个基础材质探针；不扫 VMF、不退出非零 | `find-materials.mjs:1-3,11-24` |
| `auto-material-scan.mjs` 只读扫描 VPK `.mdl` + 磁盘 sound，分类写 `material-pools-auto.mjs`；是"选材入库"，不校验成品 | `auto-material-scan.mjs:1-6,70-83,114-127,162-170` |
| `r631_pack_final_campaigns.py` 打包期**已有**较强闭包校验：① 只取 brush `side{}` 里的 `material`（`side_materials`，注释点出 func_breakable 的 `"material" "1"` 会误当材质）；② 官方索引合并 `GAME.rglob("pak01_dir.vpk")`（本体+dlc1-3+update，≥4 个、≥5000 条）；③ VMT 递归 `$basetexture/$bumpmap/...` 贴图闭包；④ 模型只认 `models/` 前缀并查 `.mdl`（自定义要 6 件套）；⑤ `warnings_clean = 无冲突 && 无 missing_refs/missing_materials/missing_models`，不干净 `main()` 返回 1 | `r631_pack_final_campaigns.py:119-160`（side_materials）、`:183-199`（官方索引）、`:393-443`（材质）、`:445-474`（贴图闭包）、`:481-511`（模型）、`:615-616,679`（退出码） |
| 但 r631 不是独立门禁：① 只在**最终打包**时跑，且输入路径 `map_paths()` 硬编码到历史工作目录（`_r633_work`、`_r635_work` 等，`:202-273`），新生成的 VMF 不会自动经过它；② 不看 `infodecal`/overlay/天空盒/`env_sprite`；③ 模型只查 `.mdl` 存在性；④ 输出混在 manifest 里，不是"失败即清单"的调用式工具 | `r631_pack_final_campaigns.py:202-273,125-126`（仅 `"material"`、`"model"` 两正则） |
| 已有真实缺材/错路径先例（本门禁的动机）：① `city_tower.mjs:64`「【R601-v2】实拍确认 `mall_display_06/06b/06c` 全部在主 VPK 中材质缺失，渲染成纯白线框架」；② R619 审计发现 `models/props_de_prodigy/wood_pallet_01.mdl`（应为 `models/props/de_prodigy/...`）每图引用 22 次，官方 pak 与 loose 均无此路径 | `city_tower.mjs:64,1220-1225`；`reports\r601_r603_city_final.md:33,85`；`reports\r619_city_vpk_audit.md:90-103` |
| VPK 读取库现成可复用：`listVpk()`（v1/v2 解析、18 字节条目）、`openVpk()`（只读目录树，不读数据段） | `tool\lib\vpk.mjs:13-57,155-208` |
| VMF 侧写入口径：brush 面 `"material" "<name>"`，大小写混合（实测取样 `city_c1.vmf`：`TOOLS/TOOLSNODRAW`、`Tools/toolsskybox`、`TOOLS/TOOLSTRIGGER`） | `tool\lib\vmf.mjs:234-259`（`:251` 写 material）；取样 `D:\L4D2_Work\_r712_work\out_r712\city\city_c1.vmf` |
| 取样 VMF 实测统计（`city_c1.vmf`，11,435,233 B）：全文件 `"material"` 命中 37,376 次 / 去重 59 个（其中 coord2map 自定义 51）；`"model"` 命中 1,032 次 / 去重 132 个（131 个 `models/*.mdl` + 1 个 `sprites/light_glow03.vmt`）；`infodecal` 41 个（`"texture"` 形如 `decals/blood1`、`decals/coord2map_tower_emblem`）；`info_overlay` 2 个；`skyname=sky_city_night2_hdr`；模型实体主要 `prop_static=850 / prop_physics=169 / env_sprite=9` | 本轮只读统计（脚本未落盘；可在 `sources.json` 复核文件哈希） |

### 2.2 门禁规格草案：`tool/gate-assets.mjs`（名称可定，**新增、不改现有管线**）

**定位**：生成器产出 `*.vmf` 后的**独立、只读、非零退出**的离线门禁；可手动跑，也可在未来并入打包前钩子（本轮不接）。

**CLI 草案**
```
node tool/gate-assets.mjs --vmf <dir|file> [--vmf ...] [--assets <dir> ...]
                          [--repo D:\L4D2_Work\repo] [--game "<Left 4 Dead 2 根目录>"]
                          [--json <out.json>] [--allow <allowlist.json>] [--no-vmt-closure]
```
- 默认 `--game`：`process.env.L4D2_PATH` 去掉尾部 `\left4dead2`，或 `D:/SteamLibrary/steamapps/common/Left 4 Dead 2`（与 `find-materials.mjs:7` 同口径）。
- 默认 `--vmf` 目录下递归 `*.vmf`；同名 `<name>.assets/` 自动作为附加自定义索引根。

**索引构建（优先级固定，可复核）**
1. `officialIndex`：`<game>/**/pak01_dir.vpk`（本体 + dlc1/dlc2/dlc3 + update；`vpk.mjs openVpk()` 只读目录树）；条目名统一 `lower + "/" + 去前导 ./`；条目数 < 5000 视为环境异常 → 退出码 2（fail-closed，阈值沿用 `r631:197`）。
   - 为何必须全收：metro 列车在 `left4dead2_dlc2`、部分材质在 `update`（`r631:186-187`）；本机实际存在 5 个 `pak01_dir.vpk`（本体 3,798,698 B + dlc1 107,444 + dlc2 427,141 + dlc3 567,741 + update 859,687，本轮只读列举）。只看本体 `pak01_dir.vpk` 会把官方 DLC 资源误报为缺失。
2. `customIndex`：`<repo>/materials/**/*.vmt|*.vtf`、`<repo>/models/**`（mdl/vvd/dx90.vtx/phy/ani）、各 VMF 的 `<name>.assets/**`、`<repo>/tool/generated/**`（最后兜底，优先级同 `r631:397,407-429`）；另外把 `final_packages/*.vpk` / `--addon` 仅作**可选终检**输入（见 2.4 优先级）。
3. `allowlist`：显式白名单（如已知可忽略的非材质伪值、确认为官方但不入 pak 的少数例外），每条须带原因与批准轮次；默认空。

**引用提取规则（VMF）**

| 引用类型 | 提取规则 | 归一化 | 判定 |
|---|---|---|---|
| brush 面材质 | 仅 `side { ... }` 块内 depth==1 的 `"material"`（复用 `r631:130-160` 的 `side_materials` 算法，不要整文件正则） | 去空白 → 小写 → `\`→`/` → 去 `materials/` 前缀 → 去 `.vmt` 后缀 | `materials/<n>.vmt` ∈ customIndex 或 officialIndex |
| 贴花（infodecal） | 实体 `infodecal` 的 `"texture"` 值（取样 41 个） | 同上 | 同上 |
| overlay | 实体 `info_overlay` 的 `"material"`（若有） | 同上 | 同上 |
| 天空盒 | worldspawn `"skyname"` → 展开 6 面 `skybox/<skyname>{bk,dn,ft,lf,rt,up}.vmt`（取样：`sky_city_night2_hdr` → `_r712_work\out_r712\city\city_c1.assets\materials\skybox\sky_city_night2_hdr{bk,dn,ft,lf,rt,up}.vmt`，6 个文件本轮实测存在；VMT 内含无引号键 `$basetexture` 等，见 2.4） | 展开后按材质判 | 6 面全部要存在；其中 `$basetexture` 指 `skybox/sky_l4d_night02_hdr*` 的官方 VTF |
| 精灵材质 | 实体 `"model"` 值以 `.vmt` 结尾（取样：`sprites/light_glow03.vmt`）→ **按材质处理**，绝不拼 `.mdl` | 同材质归一化 | 同材质判定 |
| 模型 | 其余 `"model"` 值；要求 `models/` 前缀并去 `.mdl` 后缀得 stem | 小写、`\`→`/` | 自定义：`customIndex` 有 `<stem>.mdl` 且（可选严格）4 件套 `mdl/vvd/dx90.vtx/phy` 齐；官方：`officialIndex` 有 `models/.../x.mdl`（可加检 vvd/vtx 提示级） |
| 非法值 | 空串、纯数字（如 func_breakable 的 `"material" "1"`/`"4"`）、`[object Object]`、`#...`、`%...%` | — | 记为 skipped 并在报告里计数，不计缺失 |

**VMT 闭包（第二阶段，默认开）**：对 customIndex 里被引用的每个自定义 VMT：用"去 `//` 注释 → 支持**带引号与不带引号**键"的解析器（`reports\r619_city_vpk_audit.md:31` 踩过"无引号天空盒键漏计"的坑），提取 `$basetexture/$bumpmap/$envmapmask/$detail/$hdrcompressedTexture/$blendmodulatetexture/$reflecttexture/$refracttexture/$normalmap/$hdrbasetexture/$hdrbumpmap/$phongexponenttexture/$ssbump`（沿用 `r631:119-122`），跳过 `env_cubemap`/`#`/空；查 customIndex VTF 或 officialIndex `materials/<v>.vtf`；并跟随 VMT 互相 `include`（`r619:27`）。缺失 VTF 与缺失 VMT 同级报 FAIL（缺 VTF 实机也是洋红格子）。

**输出（stdout + 可选 JSON）**
```
[GATE][FAIL] vmfs=3 side_refs=112,608 unique_mats=141 (custom 52 / official 89) models=396 unique (custom 4 / official 130) decals=41 sky=6
missing_material=0 missing_texture=0 missing_model=2 missing_sky=0 skipped=0
-- missing_model (2) --
  models/props_de_prodigy/wood_pallet_01.mdl        x3  [norm: models/props_de_prodigy/wood_pallet_01.mdl]
      used by: city_c1.vmf:prop_static#4712 (L 18233), city_c2.vmf:prop_physics#880 ...
  models/props_de_prodigy/wood_pallet_debris_01.mdl x3
```
JSON 字段：`{generatedAt, game, vmfFiles:[{path,sha256,bytes}], index:{officialVpks:[...],officialEntries:N,customVmt:N,customVtf:N,customModels:N,assetsRoots:[...]}, summary:{...}, missing:[{kind,name,norm,count,uses:[{vmf,classname,id,line}]}], skipped:[...]}`。

**退出码**：`0` 全部解析通过；`1` 存在缺失；`2` 输入/环境错误（找不到 VPK、索引条数异常、VMF 解析不出 worldspawn 等）——**fail-closed**（环境坏不算通过）。

**伪代码（草案，带中文注释，未落盘）**
```
// 1) 建索引
official = Set(); for vpk in glob(game, "**/pak01_dir.vpk"): for e in openVpk(vpk).entries: official.add(norm(e.name))
if official.size < 5000: exit 2
customVmt/customVtf/customModel = walk(repo/materials, repo/models, 每个 *.assets, repo/tool/generated)

// 2) 每个 VMF：流式逐行状态机（避免把 11 MB 整文件读两遍以上）
for vmf in vmfList:
    refs = parseVmf(vmf)   // side_materials + infodecal.texture + info_overlay.material + model + skyname + skipped
    for m in refs.materials: if not (inCustomVmt(m) or official.has("materials/"+m+".vmt")): missing.material.add(m, source=vmf)
    for d in refs.decals:   同材质判定
    for s in refs.sky:      for face in ["bk","dn","ft","lf","rt","up"]: 判 "materials/skybox/"+s+face+".vmt"
    for x in refs.models:
        if x endsWith ".vmt": 按材质判
        elif not x.startsWith("models/"): skipped += {reason:"非 models/ 前缀"}
        else: stem=去掉 .mdl/后缀; if 有自定义四件套 -> 过; elif official.has(stem+".mdl") -> 过; else missing.model
    if vmtClosure: 对引用了的自定义 VMT 递归查贴图闭包

// 3) 输出与退出码
if missing 非空: 按 kind/name 排序打印清单（含 vmf:classname:id:line）; exit 1
else: print PASS 摘要; exit 0
```

### 2.3 为什么"不改现有管线"也能用
- 只读：`openVpk()` 只读目录树（`vpk.mjs:155-208`）；VMF 以文本读取；不 patch 任何现有脚本/生成器/打包脚本。
- 可加为打包前的一次手动调用：`node tool/gate-assets.mjs --vmf D:\L4D2_Work\_r7xx_work\out_r7xx --json reports\rxxx_asset_gate.json`；将来若要让 `r631` 之类打包脚本调用它，属于下一轮实施项（本文不改）。

### 2.4 已知误报源（必须豁免/特殊处理，否则门禁没人信）

| # | 误报源 | 证据 | 规格里的处理 |
|---|---|---|---|
| 1 | VMF 实体的 `"material"` 不是材质名：`func_breakable` 的 `"material" "1"`、`[object Object]` | `r631:130-135` 注释与实现 | 只取 `side{}` 块内 material；纯数字/对象串进 skipped 并计数 |
| 2 | `env_sprite` 的 `"model"` 是 `sprites/*.vmt`（材质命名空间），曾被错拼成 `.vmt.vmt` | `r619_city_vpk_audit.md:31`；取样 `sprites/light_glow03.vmt` | `.vmt` 结尾按材质判定，绝不拼 `.mdl` |
| 3 | 天空盒：`skyname` 要展开 6 面；天空 VMT 是无引号键的 `sky { $basetexture ... }`；官方 `sky_l4d_night02_hdr*` VTF 是外部依赖 | `r619:27,31`；本轮实读 `city_c1.assets\materials\skybox\sky_city_night2_hdrbk.vmt`（223 B，键无引号） | 展开 6 面；VMT 解析支持无引号键；`$basetexture` 走官方索引 |
| 4 | 大小写差异：VMF 写 `TOOLS/TOOLSNODRAW`、`Tools/toolsskybox`，官方 VPK 条目小写 | 取样 `city_c1.vmf`；`r631:196,403` 全小写归一 | 两侧统一小写 |
| 5 | 官方基础材质（`tools/toolsnodraw`、`tools/toolsskybox`、`tools/toolstrigger`、`dev/dev_measuregeneric01b`、`sprites/glow01` 等）不在 addon 里但要判"存在" | `r619:68`（13 个官方 VMT 非自定义）；`find-materials.mjs:21` 探针 | 由 `officialIndex` 认领，不误报 |
| 6 | 官方资源分在多个 pak：本体 + dlc1/2/3 + update（metro 列车在 dlc2、部分材质在 update） | `r631:186-187`；本机实测 5 个 `pak01_dir.vpk` | `officialIndex` 必须合并全部 `pak01_dir.vpk` |
| 7 | **addon 与官方包优先级**：玩家 `addons/` 里的 VPK（含我们自己的 `*_campaign.vpk` 与第三方 addon）会覆盖/补充 pak01；第三方 addon 不应作为"通过"依据；且"repo 有 VMT 但打包没拷进 addon"会造成本地扫得过去、游戏里缺 | `r619_city_vpk_audit.md:17`（旧包把资产放 `maps/*.assets/`，引擎不挂载）；`r631:357-385`（assets 全量入包） | 门禁只认 `officialIndex + 自定义源(repo/.assets)`；要证明"玩家机真的不缺"，终检再加一步：对 `final_packages/*.vpk`（或 `addons/` 里我们的包）跑第二遍扫描，把包内 index 当 official 的补充（不含第三方 addon） |
| 8 | **city_tower 的 `magenta` 是霓虹颜色名，不是缺材质洋红** | `city_tower.mjs:226-245`（`TUBE(c)=coord2map/neon_tube_${c}`、`BAR(c)=coord2map/neon_bar_${c}`）；`:266,272,285,289,292,293` 调 `magenta`；本轮实测 `repo\materials\coord2map\neon_tube_magenta.vmt`(194 B) 与 `neon_bar_magenta.vmt` 均存在；`repo\materials` 共 158 个 `.vmt`（133 个在 coord2map） | 门禁只按引用查文件存在，不做"magenta 关键字"grep；说明文档里明确：Source 缺材质表现是紫黑方格/`ERROR` 材质而非名为 magenta 的材质 |
| 9 | 贴花是独立命名空间（`decals/*`），既有官方也有自定义 `decals/coord2map_tower_emblem` | 取样 `city_c1.vmf` 41 个 infodecal，`texture` 含 `decals/blood1`、`decals/dirt/dirt1`、`decals/coord2map_tower_emblem` | 贴花按 `materials/<texture>.vmt` 判；`repo\materials\decals` 存在（本轮目录列举） |
| 10 | VMF 里 `"model"` 可能是 `sprites/...vmt`（同 #2）；以及 VScript 运行时才调用的 `SetModel`/材质名不在 VMF 里 | 取样；本轮未见 `.nut` 中 SetModel 调用（**未逐行检索**，列为已知盲区） | `.vmt` 归材料；报告里输出 `blindSpots:[vscript-setmodel-not-scanned]` 说明书 |

### 2.5 已知漏报（假阴性）风险——门禁通过 ≠ 实机绝不洋红/白线框

1. **模型存在但模型内嵌材质缺失 → 白线框**（`mall_display_06/06b/06c` 先例，`city_tower.mjs:64`；已替换 `city_tower.mjs:1220-1225`、`r601_r603_city_final.md:33,85`）。VMF 里的 `"model"` 在官方 VPK 存在，门禁会放行，但模型引用的贴图/材质不在包里。缓解（按成本递增）：① 维护"已知坏模型黑名单"（至少 `mall_display_06*`）并在门禁里 WARN/BLOCK；② 二阶段可选：读 `.mdl` 头部（`studiohdr_t` 的 `numtextures`/`texturedir` + `cd`/`cdtextures`）核对内嵌材质与贴图；③ 实机抽帧像素级洋红检测（`#FF0000`+`#00FF00` 组合/紫黑棋盘；属发布前最后一道，不是离线门禁）。
2. **品牌 VPK 只读目录树，不校验数据**：条目存在但 CRC 坏/分卷缺 → `openVpk()` 不读数据（`vpk.mjs:155-208`）。如需更强，加 `--verify-crc` 抽查被引用条目（`readEntry()` 带 CRC 校验，`vpk.mjs:216-274`）。
3. **加法/路径等价**：官方 VPK 里模型文件名可能大小写混合，已统一小写；带 `..`、前导 `/`、反斜杠的脏值要拒绝（与 `r619:66` 的 `bad_paths=0` 口径一致）。
4. **别把 `repo/tool/generated` 当首选**：它是旧兜底源，顺序必须在 `repo/materials` 之后（`r631:397` 注释），否则旧材质会掩盖仓库缺失。
5. **别忽略 VScript / 模板生成物**：本门禁只扫 VMF 的静态引用；`env_entity_maker` 模板里的实体也在 VMF 同文件内所以会被扫到，但运行时字符串拼出的模型/材质扫不到。

### 2.6 ②验收判据（写工具时的自测清单）

| # | 用例 | 期望 |
|---|---|---|
| 1 | 当前最新 `city_c1.vmf`（`_r712_work\out_r712\city`，11,435,233 B） | 应 PASS（若有缺失必须逐条给出 `vmf:classname:id:line` 供人工裁定） |
| 2 | 人为把某 side 的 `TOOLS/TOOLSNODRAW` 改为 `TOOLS/NOTEXIST`（仅在测试副本） | 退出码 1，`missing.material` 含该名，计数正确 |
| 3 | 人为加入 `models/props_de_prodigy/wood_pallet_01.mdl`（R619 真实错路径） | 退出码 1，`missing.model` 命中（对照 `r619:92-97`） |
| 4 | 只有 `env_sprite "model" "sprites/light_glow03.vmt"` 且官方有该 VMT | 不误报为缺模型 |
| 5 | func_breakable 含 `"material" "1"` | 进 skipped，不报缺材质 |
| 6 | 天空盒 `skyname=sky_city_night2_hdr` 且 6 面 VMT 在 `.assets` | `missing.sky=0`；删掉其中 1 面 → 报 1 条 |
| 7 | 自定义 VMT 的 `$basetexture "coord2map/xxx"` 对应 VTF 缺失 | 报 `missing.texture` |
| 8 | `--game` 指向错误目录 / VPK 数量不足 | 退出码 2（fail-closed） |
| 9 | 同一批 VMF 跑两次输出逐字节一致（除 generatedAt） | 确定性 |
| 10 | 全流程只读：运行前后 `git status` 无改动、游戏 `addons/` 未动 | 只读合规 |

**② 置信度：现状与证据 9/10；规格设计 8/10；误报/漏报清单 8/10（VScript SetModel 盲区未穷尽检索，`point_worldtext` 实体存在性未在 server.dll 实测）。**

---

## ③ 明确「仅建议、本轮不实施」清单

本轮**未改** `repo/`、`autopilot/`、`final_packages/`；未编译、未启动游戏、未运行任何生成器/审计脚本；只写 `D:\L4D2_Work\_r725_study\study.md` 与 `sources.json`。以下全部**不实施**：

1. 倒计时 `say`（A）与信标分段（B1）——不改四个 `*_gameplay.nut`、不改 `mechanisms.mjs`。
2. 新增 env_sprite 灯带（B2）——不改 `metro.mjs` / `city_tower.mjs` / outdoor / bridge 生成器。
3. `env_instructor_hint` / `game_text` / `point_worldtext`——不做实体、不做探针（若要翻案由主线另排一轮实机探针）。
4. `tool/gate-assets.mjs`——不新增脚本、不改 `find-materials.mjs` / `auto-material-scan.mjs` / `r631_pack_final_campaigns.py`。
5. 任何 VPK 重打包、`final_packages` 改动、`addons/` 安装。
6. `mall_display_06` 黑名单/模型内嵌材质解析/抽帧洋红检测——仅列为二阶段建议。

---

## ④ 来源索引与置信度

所有输入文件的 SHA-256、字节数、关键引文见同目录 `sources.json`（21 条）。关键引文摘录：
- `metro_gameplay.nut:377` `R661_MetroSay("[METRO] Emergency power relay armed! Hold B2 for 16s for the cache.");`
- `metro_gameplay.nut:41-44` `EntFire("metro_mech_cmd", "Command", "say " + text, 0, null);`
- `make_maze_alone.py:2234` `#   ✓ 聊天栏 say：一定可见（2560×1440 游戏内截图实测，左下角正常出字）。`
- `make_maze_alone.py:2232-2233` `✗ env_instructor_hint + ShowHint：…但 L4D2 没有对应的图标/提示资源，屏上同样什么都没有。`
- `r631_pack_final_campaigns.py:183-188` `读取游戏全部官方 pak01_dir.vpk（本体+DLC1/2/3+update）索引…metro 列车在 left4dead2_dlc2、部分材质在 update`
- `r619_city_vpk_audit.md:96-97` `models/props_de_prodigy/wood_pallet_01.mdl`（官方实际为 `models/props/de_prodigy/...`）
- `city_tower.mjs:64` `【R601-v2】实拍确认 mall_display_06 / 06b / 06c 全部在主 VPK 中材质缺失，渲染成纯白线框架`

**综合置信度：8/10**（现状与踩坑均有 file:line/实机记录支撑；两套方案为设计草案，未实机验证）。

### 局限（须如实转述）
1. 本轮未启动游戏、未运行探针：`say` 可见性、`env_instructor_hint`/`game_text` 不上屏均引自仓库历史实测记录（`make_maze_alone.py`「11-20 修正 25」），非本轮新测。
2. `metro.mjs`/`city_tower.mjs`/`vmf.mjs`/`r631_pack_final_campaigns.py` 未全文逐行通读（r631 读了 110–690 行；其余定点检索/局部阅读），"无 X"类结论均为"本轮检索范围内未命中"。
3. 取样 VMF 只取了 `city_c1.vmf` 一份做引用形态统计；其它 8+ 张图（metro/bridge/island/wheat/highrise/maze/cruise/skyisle）未逐一统计，规格已按多形态（decal/overlay/sky/sprite）通用设计。
4. 聊天单条字符上限、`say` 频率节流、`point_worldtext` 是否存在均未在引擎层实测，对应条目已标信心 ≤ 7/10。
