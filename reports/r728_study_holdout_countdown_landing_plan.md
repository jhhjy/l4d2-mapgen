# R728 只读学习线：metro / city 守点机关「倒计时 + 目标句上屏」可执行落地方案设计（不实施）

- 轮次：R728（只读学习线；**未启动游戏、未编译、未改 `repo` / `autopilot` / `_r703_watch` / `final_packages`**）
- 时间：2027-01-01（UTC+8）
- 产出目录：`D:\L4D2_Work\_r728_study\`（本文件 `study.md`、`sources.json`、`evidence\final_package_scan.txt`）
- 上游输入（全部只读）：
  - `D:\L4D2_Work\repo\reports\r727_study_console_channel_source_recheck.md`（下称 **R727**）
  - `D:\L4D2_Work\repo\reports\r726_study_instructor_hint_clientprint_flip.md`（下称 **R726**）
  - `D:\L4D2_Work\repo\reports\r725_study_holdout_countdown_asset_gate.md`（下称 **R725**）
  - 当前守点机关 VScript：`D:\L4D2_Work\repo\tool\vscripts\metro_gameplay.nut`、`...\city_gameplay.nut`
  - 生成器 / 打包 / 探针：`repo\tool\lib\mechanisms.mjs`、`repo\tool\lib\metro.mjs`、`repo\tool\lib\urban_supplies.mjs`、`repo\tool\coord2map.mjs`、`repo\tool\r661_metro_gameplay_probe.py`
  - 2020 源码快照：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\env_instructor_hint.cpp`、`...\game\server\vscript_server.cpp`（本轮只读这两处原文核对类型/参数）
- 证据强度约定（沿用 R727）：**A = 源码 + 二进制/现网成品双边核实**；**B = 单边源码或单边文件核实**；**C = 推断 / 待实机**。每条结论后附信心（0–10）。

---

## 0. 一句话结论

1. **纠偏（重要）**：metro / city 守点机关（R661 / R696）**不是由 `tool\lib\mechanisms.mjs` 生成的**。`mechanisms.mjs` 只含 `cruiseMechanismNut()`（:26-495，邮轮 R656）与 `skyisleMechanismNut()`（:509-853，天空岛 R656）两份模板；metro / city 是 `tool\vscripts\` 下的**静态源码文件**，由 `coord2map.mjs:12973-12989` 逐字节复制进每张图的 `.assets\scripts\vscripts\`（B，9/10）。⇒ 本方案**只改两个 `.nut` 静态文件**，不碰 `mechanisms.mjs`，也不碰任何 VMF 实体生成器。信心 9/10。
2. **现网现状（B/A）**：metro 4 处生产 `say`（入区 :377 / 复位 :404 / 第 1 波 :431 / 完成 :458）+ 1 个定义（:41-44）；city 4 处生产 `say`（:440 / :467 / :494 / :521）+ 1 个定义（:41-44）；**0 处周期性倒计时**。最终包 `final_packages\metro_campaign.vpk`、`city_campaign.vpk`、`highrise_campaign.vpk`（2027-01-01 11:21 打包）内均能扫到 `r721_fix` / `R719_GUARD_BOXES` / `R661_MetroSay`（或 `R696_CitySay`）标记，说明**成品携带的就是 repo 当前版本**（A：成品字节扫描，见 `evidence\final_package_scan.txt`）。信心 9/10。
3. **倒计时方案（定稿建议）**：`say`（每 4s 一档，hold ≥4/8/12 → 剩余 12/8/4 秒，沿用 R725）+ `ClientPrint(null, 4, text)` 居中白字（同文案并行镜像）双通道；不引入 instructor hint 做倒计时。新增 4 条文案（3 条倒计时 + 1 条冷却到期 ready 句），既有 4 条 `say` **一字不改**。代码证据 B（`ClientPrint` 仅现网 DLL 字符串 + VDC，2020 快照无绑定），实机未验 → 走 try/catch + 一次性诊断 + 失败静默退回 `say`。信心：设计 8.5/10；ClientPrint 实机可用 7/10。
4. **目标句方案**：用 `SpawnEntityFromTable("env_instructor_hint", {...})` 运行时生成 + `DoEntFire(name, "ShowHint", "", 0, null, null)`（activator=null → userid=0 → 全体可见）。**固定逻辑 `hint_name = "metro_mech_hint"` / `"city_mech_hint"`**，每次换句生成一个**新 targetname** 的实体但**复用同一个 hint_name** → 客户端同名单活（FIXED_REPLACE=2）`TakePlaceOf` 原地换字（B：R727 §2.2 已逐行核对，实机 6/10）。`hint_static=1`、`hint_color` 显式、`hint_auto_start=0`、`hint_display_limit=0`、`hint_shakeoption=0`、图标 `icon_info`（警示句可用 `icon_alert`）。信心：代码 8.5/10；实机可见 7/10。
5. **中文字符**：三通道的 UTF-8 中文都**没有实机证据**，且 `metro_gameplay.nut:10` / `city_gameplay.nut:11` 明文规定"游戏内 say 文案用 ASCII 以免控制台编码乱码"。本轮方案**全部游戏内文案保持 ASCII**，中文只进注释；中文渲染单列为 P2 子探针。信心 8/10。
6. **改动面**：只改 `repo\tool\vscripts\metro_gameplay.nut`（三张 metro 图共用）与 `repo\tool\vscripts\city_gameplay.nut`（city+highrise 共六图共用）→ 重生成/重打包时只 `.nut` 哈希变化，BSP/NAV/VMT 全不变（B，8.5/10）。**本轮不实施**。

---

## 1. 现网盘点（①）

### 1.1 脚本归属与入口（纠偏）

| 事实 | 依据（file:line） | 证据 | 信心 |
|---|---|---|---|
| `mechanisms.mjs` 只有 `cruiseMechanismNut`（:26-495）与 `skyisleMechanismNut`（:509-853），全文无 metro/city 守点函数 | `D:\L4D2_Work\repo\tool\lib\mechanisms.mjs`（通读 855 行） | B | 9 |
| metro 机关脚本 = 静态文件 `tool\vscripts\metro_gameplay.nut`，`opt.metro` 时 `copyFileSync` 到 `<assetDir>\scripts\vscripts\metro_gameplay.nut` | `repo\tool\coord2map.mjs:12971-12979`（`metroSrc = resolve("tool","vscripts","metro_gameplay.nut")` :12976） | B | 9 |
| city / highrise 机关脚本 = 静态文件 `tool\vscripts\city_gameplay.nut`，`isCityTheme` 时复制（缺文件直接 throw） | `repo\tool\coord2map.mjs:12980-12989` | B | 9 |
| outdoor（:12990-12999）与 cruise/skyisle（mechanisms.mjs 模板）是同类模板，**不在本轮范围** | `coord2map.mjs:12990-12999`、`mechanisms.mjs:26,509` | B | 9 |
| metro 机关点实体由 `metro.mjs` 生成：`metro_mech_zone`（:2925-2928）、`metro_mech_alarm`（:2935-2940）、`metro_mech_bell`（:2941-2946）、`metro_mech_shake`（:2947-2951）、`metro_mech_cmd`（:2952-2955，point_servercommand）、`metro_mech_beacon`（:2958-2963）、4 件奖励模板（:2964-2987）、`metro_mech_maker`（:2988-2992）、`metro_mech_script`（:2993-2997，`vscripts: "metro_gameplay"`） | `repo\tool\lib\metro.mjs:2917-3000` | B | 9 |
| city 机关点实体由 `urban_supplies.mjs` 生成：`city_mech_zone`（:886-889）、alarm（:898-903）、bell（:904-909）、shake（:910-914）、`city_mech_cmd`（:915-918）、beacon（:920-929）、maker（:930-935）、`city_mech_script`（:937-941，`vscripts: "city_gameplay"`） | `repo\tool\lib\urban_supplies.mjs:885-941`（`anchorZ = H+36` 见 :816） | B | 9 |
| 两个 `.nut` 的当前字节指纹：metro 19,314 B / SHA-256 `7675D3BF…84FC1D`；city 22,512 B / SHA-256 `2EA5FE47…BFF4E2`（2027-01-01 11:16:02 修改） | `repo\tool\vscripts\*.nut`（Get-FileHash，见 evidence） | A | 9 |
| 最终成品核对：`final_packages\metro_campaign.vpk`（2027-01-01 11:21:35）扫描命中 `r721_fix` / `R719_GUARD_BOXES` / `R661_MetroSay`；`city_campaign.vpk`、`highrise_campaign.vpk` 命中 `r721_fix` / `R719_GUARD_BOXES` / `R696_CitySay` / `city_mech_beacon` | `D:\L4D2_Work\final_packages\*.vpk`（只读字节扫描，`evidence\final_package_scan.txt`） | A | 8（扫描计数按 2MB 块，只能证"存在标记"，不等于逐字节等于 repo 文件） |
| **陷阱**：旧 staging `D:\L4D2_Work\_pack_metro_20261229193701\scripts\vscripts\metro_gameplay.nut`（9,076 B）是 R719 之前旧版（无 `R719_GUARD_BOXES`/`r721_fix`） | 该文件只读检查（Get-Content / Select-String） | A | 9 |

> 结论：实施时**唯一源头**是 `repo\tool\vscripts\metro_gameplay.nut` 与 `city_gameplay.nut`；不要从 `_pack_*` 旧 staging 取文件，否则会把 R719/R720/R721 的安全闸修复回退掉。

### 1.2 `metro_gameplay.nut` 现有 `say` 提示位置（逐行）

文件：`D:\L4D2_Work\repo\tool\vscripts\metro_gameplay.nut`（465 行，19,314 B）

| # | 行号 | 所在位置 | 触发条件 | 文案（ASCII） | 备注 |
|---|---|---|---|---|---|
| D | `:40-44` | 顶部 helper `R661_MetroSay(text)` | 被下面各点调用 | —（`:43` `EntFire("metro_mech_cmd", "Command", "say " + text, 0, null);`） | 通道=point_servercommand `metro_mech_cmd` |
| 1 | `:377` | `R661_MetroThink` 的 IDLE→ACTIVE 分支（`:364-381`） | 玩家踏入守点区且 `now >= R661_RETRY_AT` | `[METRO] Emergency power relay armed! Hold B2 for 16s for the cache.` | 同帧还有 beacon 红 `:374`、alarm `:375`、shake `:376`、printl `:378` |
| 2 | `:404` | ACTIVE→RESET 分支（`:395-407`） | 全员离开守点区连续 6s（`R661_LEAVE_RESET`=6.0，`:20`） | `[METRO] Relay tripped. Reset in 8s - return to retry.` | 复位后 `R661_RETRY_AT = now + 8`（`:401`） |
| 3 | `:431` | 第 1 波 ForcePanicEvent 分支（`:425-433`） | `R661_HOLD >= 1.0` 且 0x40 安全闸放行 | `[METRO] Wave incoming! Stay in the relay zone.` | 第 2 波（`:434-442`，`hold>=8`）**无 say**，只 printl |
| 4 | `:458` | DONE 分支（`:448-462`） | `R661_HOLD >= 16.0`（`R661_HOLD_NEED`=16.0，`:19`）且等待第 2 波节流结束 | `[METRO] Power restored! Emergency cache unlocked.` | 同帧 ForceSpawn `:455`、bell `:456`、beacon 绿 `:457` |
| — | `:10` | 文件头注释 | — | "游戏内 say 文案用 ASCII 以免控制台编码乱码" | 现行约定 |

- **0 处周期性/倒计时提示**（与 R725 盘点一致；本轮复核仍为 0）。信心 9/10。
- 相关状态变量：`:25-38`（`R661_READY`、`R661_STATE`、`R661_LAST`、`R661_HOLD`、`R661_OUTSIDE_SINCE`、`R661_RETRY_AT`、`R661_WAVES`、…、`R661_WAIT_START`）；`OnPostSpawn` 重置在 `:277-297`（`:292` `R661_WAIT_START = -1.0;`）。
- 第 1 波 6s 实证采样 `:338-342`；第 2 波采样 `:343-347`；DONE 奖励自证 `:351-362`。
- 0x40 安全闸盒表 `R719_GUARD_BOXES` 在 `:174-244`（本方案不触碰）。

### 1.3 `city_gameplay.nut` 现有 `say` 提示位置（逐行）

文件：`D:\L4D2_Work\repo\tool\vscripts\city_gameplay.nut`（528 行，22,512 B）

| # | 行号 | 所在位置 | 触发条件 | 文案（ASCII） |
|---|---|---|---|---|
| D | `:40-44` | helper `R696_CitySay(text)` | —（`:43` `EntFire("city_mech_cmd", "Command", "say " + text, 0, null);`） | — |
| 1 | `:440` | IDLE→ACTIVE 分支（`:427-444`） | 踏入圆形守点区（`R696_ZONE_R`=120.0，`:17`）且过冷却 | `[CITY] Emergency signal tower armed! Hold the street for 16s for the cache.` |
| 2 | `:467` | ACTIVE→RESET 分支（`:458-469`） | 全员离区连续 6s | `[CITY] Signal lost. Tower resets in 8s - return to retry.` |
| 3 | `:494` | 第 1 波分支（`:488-496`） | `R696_HOLD >= 1.0` 且安全闸放行 | `[CITY] Wave incoming! Stay in the signal zone.` |
| 4 | `:521` | DONE 分支（`:511-525`） | `R696_HOLD >= 16.0` | `[CITY] Signal locked! Emergency cache unlocked.` |

- 第 2 波（`:497-505`，`hold>=8`）同样**无 say**；**0 处倒计时**。
- 状态变量 `:25-38`；`OnPostSpawn` `:342-362`（`:357` `R696_WAIT_START = -1.0;`）；**预留插入点**：IDLE 冷却检查 `:429`、ACTIVE 累计块 `:446-471`（块结束 `:471`，之后 `:473` 进入 R719 安全闸）、ACTIVE 入口清零区 `:431-436`、DONE `:511-525`。
- 文件头 `:11` 同样写明"游戏内 say 文案用 ASCII"。

### 1.4 现有命名 / 日志风格（实施必须对齐，B 9/10）

| 维度 | 现行写法（出处） |
|---|---|
| 函数名 | 全局函数 `R<轮次>_<Pascal>`：`R661_MetroSay`、`R661_SetSpriteRGBA`、`R661_MetroBeacon`、`R720_IsLiveSurvivor`、`R719_AllSurvivorsOutsideDanger`（metro_gameplay.nut:41,60,82,91,263）；city 为 `R696_CitySay`、`R696_CityBeacon`（city_gameplay.nut:41,81） |
| 全局状态 | `R661_UPPER <- 初值;` 每行带中文行尾注释（metro:25-38；city:25-38） |
| 日志 | `printl("[R661][METRO] ...")` / `printl("[R696][CITY] ...")`；关键状态统一 `key=value` 形式，如 `state=ACTIVE hold=0 waves=0`（metro:378）、`state=RESET reason=left_zone resets=`（metro:405）、`state=DONE hold=... waves=...`（metro:460） |
| 警告日志 | 一次性诊断开关 + `[R720][WARN] ...` 形式：`R720_FALLBACK_WARNED`（metro:90,101-105；city:89,100-104） |
| 异常兜底 | `try { ... } catch (eXxx) { ... }` 具名异常变量（metro:94,98,107；city:92,96,105） |
| 注释 | 全中文；改动处常带 `【Rxxx】` 前缀（如 `【R720】`、`【R721】`） |
| 引擎回调 | `OnPostSpawn(...)` / think 函数均写成可变参数（metro:277,300），零参会报参数个数错（vscript.mjs:7-9 / R351 实测） |
| 字体/文本 | 游戏内文本一律 ASCII；注释中文（metro:10、city:11） |
| 同构复制 | metro 三图、city+highrise 六图共用**逐字节同一份**脚本（metro:2、city:2-4；r661_metro_gameplay_probe.py:246-249 校验三图哈希一致） |

---

## 2. 倒计时方案（②）：`say` 每 4s 剩余秒 + `ClientPrint` 居中，双通道

### 2.1 通道参数表（源码级）

| 项 | `say`（聊天栏，兜底·已实机可见） | `ClientPrint`（居中白字，新增·待实机） |
|---|---|---|
| 调用形态 | `EntFire("metro_mech_cmd", "Command", "say " + text, 0, null)`（5 参数，不可多写第 6 个；`vscript.mjs:12`、R351 铁律） | `ClientPrint(null, 4, text)`（`player` 传 `null` = 全体；`4` = `HUD_PRINTCENTER`） |
| 服务端出口 | point_servercommand 执行服务器控制台 `say`（现有 `metro_mech_cmd` / `city_mech_cmd`，metro.mjs:2952-2955 / urban_supplies.mjs:915-918） | VScript 绑定 `Script_ClientPrint`（现网 `server.dll` 含该字符串；2020 源码快照 `vscript_server.cpp` 无此绑定）→ `TextMsg` usermessage（R726 §1.2；R727 §1.1、§2.5） |
| 客户端落点 | 聊天栏（`SayText2`） | `CHudChat::MsgFunc_TextMsg` → `case HUD_PRINTCENTER` → `GetCenterPrint()->Print()`（`hud_chat.cpp:108-172`，`:151-154`；R726 §1.2） |
| 前置开关 | 无 | `cl_showtextmsg`（默认 1；`hud_chat.cpp:146-147`、`hud_basechat.cpp:43`） |
| 外观 / 时长 | 左下聊天栏、随聊天滚屏 | 固定白字 `(255,255,255,255)`、y≈35% 屏高、时长为 `scr_centertime`（PC 分支默认 5s；R727 §1.11 复核 `vgui_centerstringpanel.cpp:25-27,119,128-130,240-246,154`） |
| 文案约束 | ASCII、单句 < 80 字符（R725 §1.3 记聊天上限约 255 字符未实机），不含引号 | ASCII 单行 ≤ 40 字符（VDC 评语"formatting is almost unreadable, and the message fades quickly"；R726 §1.2） |
| 证据强度 / 信心 | 通道 A（现网成品在用 + R725 引历史实机截图 `make_maze_alone.py:2234`）；8.5/10 | B/C（DLL 字符串 + VDC 文档；未实机）；**7/10** |

### 2.2 倒计时节奏与文案（逐阈值；`R661_HOLD`/`R696_HOLD` 累计秒，不是墙钟）

阈值对齐既有波形（1s 第 1 波、8s 第 2 波、16s DONE；`metro_gameplay.nut:19-20`、`city_gameplay.nut:19-20`）：

| 触发条件（hold 首次 ≥ 阈值） | 剩余秒 `HOLD_NEED - 阈值` | metro：`say` 与 `ClientPrint` 同文案 | city：`say` 与 `ClientPrint` 同文案 | 状态 |
|---|---|---|---|---|
| 入区 t=0（**已有，不改**） | 16 | `[METRO] Emergency power relay armed! Hold B2 for 16s for the cache.`（metro:377，仅 say；居中可用短句 `[METRO] Hold B2: 16s`） | `[CITY] Emergency signal tower armed! Hold the street for 16s for the cache.`（city:440） | 既有 |
| hold ≥ 4.0（新增） | 12 | `[METRO] Hold B2: 12s left.` | `[CITY] Hold the signal zone: 12s left.` | 新增 |
| hold ≥ 8.0（新增） | 8 | `[METRO] Hold B2: 8s left.` | `[CITY] Hold the signal zone: 8s left.` | 新增（同刻第 2 波无 say，不撞句） |
| hold ≥ 12.0（新增） | 4 | `[METRO] Hold B2: 4s left.` | `[CITY] Hold the signal zone: 4s left.` | 新增 |
| hold ≥ 16.0（**已有，不改**） | 0 | `[METRO] Power restored! Emergency cache unlocked.`（metro:458） | `[CITY] Signal locked! Emergency cache unlocked.`（city:521） | 既有 |
| 离区 ≥ 6s 复位（**已有，不改**） | — | `[METRO] Relay tripped. Reset in 8s - return to retry.`（metro:404） | `[CITY] Signal lost. Tower resets in 8s - return to retry.`（city:467） | 既有 |
| 冷却到期（新增 1 条） | — | `[METRO] Relay reset complete - step into B2 to retry.` | `[CITY] Tower reset complete - step into the zone to retry.` | 新增（仅 `RESET_COUNT > 0` 时发一次） |

- 刻意**不做**逐秒（16s 会 13 条，聊天栏刷屏、coop 语音被淹；R725 §1.4.1 已否）。4s 步进 = `scr_centertime`(预计 5s) 量级，居中字不会叠得太密。
- 既有 4 条生产 `say` 文案**逐字不动**（验收判据见 §5 P3）。

### 2.3 状态变量与 `OnPostSpawn` 重置（新增，中文注释）

在 metro `:38`（`R661_WAIT_START`）之后追加；city 同理在 `:38` 之后用 `R696_` 前缀：

```squirrel
// ---- 【R728】倒计时 / 目标句上屏（双通道 + 可选 instructor hint）----
R661_NEXT_HINT <- 4.0;      // 【R728】下一条倒计时文案的 hold 阈值（4 -> 8 -> 12 -> 16 后停）
R661_RETRY_SAID <- false;   // 【R728】8s 冷却到期 ready 句是否已发（每回合复位）
R661_CP_OK <- true;         // 【R728】ClientPrint 居中通道本局是否可用（首次抛错后置 false，不再重试）
```

在 `OnPostSpawn`（metro `:292` `R661_WAIT_START = -1.0;` 之后；city `:357` 之后）追加：

```squirrel
	R661_NEXT_HINT = 4.0;      // 【R728】每局开局重置倒计时阈值
	R661_RETRY_SAID = false;   // 【R728】本局尚未发过 ready 句
	R661_CP_OK = true;         // 【R728】每局重新探测一次 ClientPrint（失败仅打一次诊断）
```

在 IDLE→ACTIVE 分支（metro `:371-373` 一带 `R661_OUTSIDE_SINCE = -1.0;` / `R661_WAVES = 0;` 处；city `:434-435`）追加：

```squirrel
			R661_NEXT_HINT = 4.0;      // 【R728】新回合从 12s 档重新开始计
			R661_RETRY_SAID = false;   // 【R728】进入新回合即清掉 ready 哨兵
```

### 2.4 函数草案（metro 完整版；带中文注释）

插入位置：metro `:44`（`R661_MetroSay` 结束大括号）之后、`:46` 注释之前。city 用 `R696_` 前缀同构复制（对照见 §2.6）。

```squirrel
// 【R728】居中白字通道（HUD_PRINTCENTER=4）：TextMsg -> CHudChat::MsgFunc_TextMsg -> CCenterPrint。
// 依据 R726 §1.2 / R727 §2.5：现网 server.dll 有 Script_ClientPrint 绑定，但 2020 源码快照无；
// 用 try/catch 包住并只打一次诊断日志，绝不中断守点状态机（R720 惯例）。
// 参数：text 只能是 ASCII 单行短句（<=40 字符），不含引号与 %；失败时静默跳过，say 兜底仍在。
function R661_MetroPrint(text)
{
	if (!R661_CP_OK) return;
	try { ClientPrint(null, 4, text); }   // null=发给全体；4=HUD_PRINTCENTER
	catch (eCp)
	{
		R661_CP_OK = false;               // 通道不可用，本局不再重试，避免每 4s 刷错误日志
		printl("[R661][WARN] clientprint_unavailable");
	}
}

// 【R728】守点倒计时：hold 首次跨过 4/8/12 秒各发一条（剩余 12/8/4 秒），say + 居中双通道同文案。
// 只读 R661_HOLD，不改任何状态机变量；在 ACTIVE 累计块之后、R719 安全闸之前每 tick 调用一次。
function R661_MetroCountdownTick()
{
	if (R661_NEXT_HINT < 4.0 || R661_NEXT_HINT >= R661_HOLD_NEED) return;   // 4/8/12 三档打完即停
	if (R661_HOLD < R661_NEXT_HINT) return;                                 // 未到阈值
	local remain = (R661_HOLD_NEED - R661_NEXT_HINT).tointeger();           // 12 / 8 / 4
	local line = "[METRO] Hold B2: " + remain.tostring() + "s left.";       // ASCII，<=40 字符
	R661_MetroSay(line);                                                    // 聊天栏兜底
	R661_MetroPrint(line);                                                  // 居中白字
	printl("[R661][METRO] countdown remain=" + remain.tostring() + " hold=" + R661_HOLD.tostring());
	R661_NEXT_HINT = R661_NEXT_HINT + 4.0;                                  // 4 -> 8 -> 12 -> 16(停)，掉帧也不会重发
}
```

调用位置（metro）：`R661_MetroThink` 的 ACTIVE 累计块结束（`:408` 的 `}`）之后、`:410` 的 `// 【R719 安全闸】` 之前插入一行：

```squirrel
	R661_MetroCountdownTick();   // 【R728】倒计时双通道（放在 R719 安全闸之前，不影响波次逻辑）
```

冷却到期 ready 句（metro）：在 IDLE 分支 `:366`（`if (now < R661_RETRY_AT) return 0.2;`）之后、`:367`（`if (R661_PlayerInZone() != null)`）之前插入：

```squirrel
		if (!R661_RETRY_SAID && R661_RESET_COUNT > 0)
		{
			R661_RETRY_SAID = true;   // 【R728】冷却到期只发一次，冷却期间不循环
			local readyLine = "[METRO] Relay reset complete - step into B2 to retry.";
			R661_MetroSay(readyLine);
			R661_MetroPrint(readyLine);
			printl("[R661][METRO] retry_ready resets=" + R661_RESET_COUNT.tostring());
		}
```

边界说明（B，8.5/10）：
- `dt` 已钳制 ≤0.2s（metro `:334`、city `:398`），单 tick `R661_HOLD` 最多涨 0.2 → 不可能一帧跨两档；哨兵单调递增 → 每档恰好发 1 次。
- 第 2 波（hold≥8）同帧先出 `8s left`（倒计时在波次判断之前调用），第 2 波本身无 say，不会两句打架。
- `hold` 在玩家短暂出区（<6s）时**不清零**（metro `:384-408`），倒计时只在阈值首次跨越时发，不会因进出区重复。

### 2.5 中文字符风险（三通道逐一，均无实机证据）

| 通道 | 机制上的字符路径 | 风险 | 证据 | 信心 | 处置 |
|---|---|---|---|---|---|
| `say` | VScript 字符串 → `Command` 输入 → 服务器控制台 `say` → `SayText2` → 聊天栏 | UTF-8 字节过控制台解析，可能按本地 ANSI（GBK）解码 → 乱码/截断；文件头 `metro_gameplay.nut:10` / `city_gameplay.nut:11` 已写明"用 ASCII 以免控制台编码乱码" | B（仓库既有约定 + 源码注释） | 7.5 | **保持 ASCII**；中文只放注释 |
| `ClientPrint` | VScript 字符串 → 绑定（快照缺实现）→ `TextMsg` usermessage → 客户端 `CCenterPrint` 用 `Default` 字体绘白字 | 服务端是否做 UTF-8→UTF-16、客户端字体有无中文字形均未知；可能方框/乱码 | C | 6 | 保持 ASCII；P1 子项测中文只记录现象 |
| instructor `hint_caption` | 事件字符串 → 客户端 `SetCaptionText` → `ConstructString(buf, ..., pszText, NULL)`（按"明文原样转 Unicode"路径） | 转换码页（ANSI 还是 UTF-8）快照未判；VDC 上限 100 字符；`%单词%` 会被按键绑定替换（`cdll_util.cpp:812-838`）；空串会踩未初始化栈缓冲 UB（`locator.cpp:231`） | B（R727 §2.4） | 7 | 保持 ASCII、非空、≤100 字符、不含 `%`；中文列 P2-H5 子探针；官方中文提示走 `#token` 本地化，自定义 addon 的 language 文件加载未验证（R725 §1.6） |

> 本回合**不改** `say` 既有文案与非 ASCII 无关的任何设定；若主线以后想让游戏内出中文，必须先过 P1/P2 的中文探针并另开本地化 token 方案（不在本轮承诺内）。

### 2.6 city 同构对照（改 `city_gameplay.nut` 时逐项替换）

| metro 草案符号 / 文案 | city 对应 |
|---|---|
| `R661_NEXT_HINT` / `R661_RETRY_SAID` / `R661_CP_OK` | `R696_NEXT_HINT` / `R696_RETRY_SAID` / `R696_CP_OK` |
| `R661_MetroPrint` | `R696_CityPrint` |
| `R661_MetroCountdownTick` | `R696_CityCountdownTick` |
| `R661_MetroSay`（已存在） | `R696_CitySay`（已存在） |
| `printl("[R661][WARN] clientprint_unavailable")` | `printl("[R696][WARN] clientprint_unavailable")` |
| `printl("[R661][METRO] countdown remain=...")` | `printl("[R696][CITY] countdown remain=...")` |
| `printl("[R661][METRO] retry_ready resets=" + ...)` | `printl("[R696][CITY] retry_ready resets=" + ...)` |
| `"[METRO] Hold B2: " + remain + "s left."` | `"[CITY] Hold the signal zone: " + remain + "s left."` |
| `"[METRO] Relay reset complete - step into B2 to retry."` | `"[CITY] Tower reset complete - step into the zone to retry."` |
| 插入点：变量 `:38` 后 / 函数 `:44` 后 / `OnPostSpawn` `:357` 后 / IDLE 冷却检查 `:429` 后 / ACTIVE 入口 `:434` 附近 / 倒计时调用 `:471` 与 `:473` 之间 | 同名相对位置 |

---

## 3. 目标句 / 机关提示：`env_instructor_hint` 运行时生成（③）

> 机制依据全部来自 **R727 §2.1-2.4、§3.1**（2020 源码 `env_instructor_hint.cpp` 逐行 + 现网 DLL 字符串 + 官方 `c6m3_port` 用法）；本轮只补核对 keyfield 类型（`env_instructor_hint.cpp:21-42`）与 VScript 侧 `ParseTable` 类型映射（`vscript_server.cpp:582-621`、`:639-660`）。

### 3.1 机制要点（B，8.5/10；实机 6-7/10）

- 服务端只有两个输入：`ShowHint`（FIELD_STRING，值忽略）与 `EndHint`（`env_instructor_hint.cpp:44-45`）；**没有任何"运行中改字"的输入**。
- `InputShowHint`（`:93-139`）每调用一次就现场读字段发一次 `instructor_server_hint_create`：`hint_name`（空则回退 targetname，`:111-114`）、`hint_flags`（`:104-109`，`hint_static` → `0x100`）、`userid`（activator 是玩家→该玩家；**空/非玩家→0=所有客户端**，`:116-117`）、`hint_color` 格式化为 `"%.3d,%.3d,%.3d"`（`:102`）。
- 客户端：`instructor_server_hint_create` → 没有同名 root 才 `CreateServerHintRoot`（拷贝 "Serverside Hint" 模板）→ `OpenOpportunity`；默认 `hint_instance_type=2`（FIXED_REPLACE，构造函数默认 `:58`），同名且已有 1 条时新机会 `TakePlaceOf` 旧机会（原地替换、继承定位槽与起始时间，`c_gameinstructor.cpp:1116-1146`、`c_baselesson.cpp:756-777`，R727 §2.2）。**不同 `hint_name` 可并存**（静态图标在准星下方竖排堆叠，最多 10 槽，`locator.h:15`、`locator.cpp:952,1478`）。
- `hint_display_limit=0` 必须显式（>0 会被"学会"计数落盘 `save/game_instructor_counts.txt` 后永久不再显示，R727 §1.8）。
- 析构自动 `EndHint`（`env_instructor_hint.cpp:62-66`）→ `Kill` 实体即收尾。
- 玩家死亡时新机会会被拒开（模板未设 `can_open_when_dead`，R727 §2.2 第 3 步）→ 死亡视角看不到目标句，可接受；不靠它传关键信息。

### 3.2 `SpawnEntityFromTable("env_instructor_hint", {...})` 参数全表（22 个 keyfield 全覆盖）

VScript 侧类型映射（`vscript_server.cpp:593-616`）：Squirrel 整数 → `FIELD_INTEGER` → `KeyValueFromInt`；字符串 → `FIELD_CSTRING` → `KeyValueFromString`；**浮点 → `FIELD_FLOAT` → 仍走 `KeyValueFromInt`（会被截断）**（`:601-602`）→ 表里**只传整数和字符串**，不要传浮点。

| 键（`env_instructor_hint.cpp` 行） | 引擎类型 | 本方案取值（VScript 表） | 必填/约束 | 依据 |
|---|---|---|---|---|
| `targetname`（基类） | string | `"metro_mech_hint_" + 序号`（每次新句唯一） | VScript 造实体必须给名（EntFire 寻址） | R726 §3.2；`SpawnEntityFromTable` 后靠名字发输入 |
| `hint_name`（:42, :111-114） | string | **固定逻辑名** `"metro_mech_hint"`（city `"city_mech_hint"`） | 必须显式；固定 = 同名单活原地换字 | R727 §2.1、§3.1 |
| `hint_static`（:34, :109） | bool→int | `1` | **必须 1**（0x100 位 → 屏高 2/3 居中固定位，不要求 `hint_target`） | R727 §1.7、§2.3 |
| `hint_instance_type`（:37, :58） | int | `2` | 默认即 2（FIXED_REPLACE）；显式写防将来变化 | R727 §2.1 |
| `hint_display_limit`（:24） | int | `0` | **必须 0** | R727 §1.8 |
| `hint_auto_start`（:41, :72-76） | bool→int | `0` | **必须 0**（否则挂可见性监视器"靠近自动弹"） | R727 §2.1 |
| `hint_timeout`（:23） | int | 常驻目标句 `0`；一次性提示给秒数（如 `6`） | 0=不超时；>0 客户端 `IsTimedOut` 自动关 | R727 §2.1 |
| `hint_caption`（:27） | string | 目标句 ASCII，**非空、≤100 字符、不含 `%`** | 空串触发未初始化缓冲 UB；`%词%` 会被 `UTIL_ReplaceKeyBindings` 替换 | R727 §2.4 |
| `hint_color`（:28, :102） | color32 | `"255 200 64"`（浅琥珀，配地铁警示色；白色可用 `"255 255 255"`） | **必须显式**（默认全 0 = 黑字看不见）；空格写法为 VMF 惯例，逗号写法解析待 P2-H2 验证 | R727 §2.1、§3.1 |
| `hint_icon_onscreen`（:25） | string | `"icon_info"`（警示句可换 `"icon_alert"` / `"icon_tip"`） | 必须是 `mod_textures.txt` 里存在的图标名 | R726 §1.1 图标表；R727 §3.1 |
| `hint_icon_offscreen`（:26） | string | `"icon_info"` | 同上 | 同上 |
| `hint_forcecaption`（:36） | bool→int | `1` | 静态位下保持 1（官方 c6m3 同款） | R726 §1.1 |
| `hint_nooffscreen`（:35） | bool→int | `0` | 保持默认 | R726 §1.1 |
| `hint_allow_nodraw_target`（:40） | bool→int | `1` | 静态位用不到目标，沿用官方模板写法 | R726 §3.1 |
| `hint_pulseoption`（:31, :106） | char→int | `0` | 非 0 会左移位污染 flags | R727 §2.1 |
| `hint_alphaoption`（:32, :107） | char→int | `0` | 同上 | R727 §2.1 |
| `hint_shakeoption`（:33, :108） | char→int | **`0`（严禁 3）** | 3 → `0x40 << 2 = 0x100` 撞 `LOCATOR_ICON_FX_STATIC` | R727 §2.1（:50-53） |
| `hint_suppress_rest`（:38） | bool→int | `0` | 1 = 取消"先在屏幕中央停一下再飞"的入场动画（可选） | R727 §2.1 |
| `hint_range`（:30） | float | **省略**（默认 0；auto_start=0 时不用） | 传浮点会被截断 | R727 §3.1、vscript_server.cpp:601-602 |
| `hint_icon_offset`（:29） | float | **省略**（默认 0） | 同上 | 同上 |
| `hint_target`（:22） | string | **省略**（static=1 分支的 icon_target 固定为本地玩家） | 只有 `hint_static=0` 世界锚点才需要实体 | R727 §1.7 |
| `hint_binding`（:39） | string | **省略** | 按键绑定提示，不用 | R727 §2.1 |
| `hint_replace_key`（:21） | string | **省略** | 服务端 `ShowHint` 未使用（死键） | R727 §2.1 |

### 3.3 「同名刷新」为什么必须"新实体 + 同 hint_name"

- 实体没有改字输入（§3.1），同一实体重复 `ShowHint` 只会反复发同一句旧 caption → **换句必须换实体**。
- 但 `hint_name` 是客户端 lesson 的键：只要新实体也写**同一个 `hint_name`**，客户端就复用同一个 root lesson（`c_baselesson.cpp:1444-1504`），`FIXED_REPLACE` 使新机会 `TakePlaceOf` 旧机会 → 屏上**始终只有 1 条**目标句、换字不重新入场（B：R727 §2.2；实机 6/10）。
- 旧实体怎么收：新实体 `ShowHint` 之后对旧实体发 `DoEntFire(旧名, "Kill", "", 0.1, null, null)`（析构自动 `EndHint`，其 `hint_entindex` 是旧值，不会误关新机会——**该"不误关"假设需 P2-H3 实测**）；若实测误关，改为先 Kill 旧再 ShowHint 新（保守顺序也列入 P2 对照）。
- 备选（不推荐、列为探针项）：对同一实体 `AddOutput` 改 `hint_caption` 后重复 ShowHint（快照未证 keyfield 可被 AddOutput 改写）；或每句一个独立 `hint_name`（会堆叠，需自己管 EndHint 与 10 槽）。

### 3.4 VScript 函数草案（metro 完整版；带中文注释）

插入位置同 §2.4（metro `:44` 之后），状态变量接在 §2.3 之后：

```squirrel
R661_HINT_SEQ <- 0;         // 【R728】目标句实体序号（每次换句新建实体，targetname 唯一防重名）
R661_HINT_CUR <- "";        // 【R728】当前在屏目标句实体的 targetname（""=当前无目标句）
R661_HINT_WARNED <- false;  // 【R728】instructor hint 通道失败诊断只打一次
```

```squirrel
// 【R728】生成并显示一条目标句（env_instructor_hint，HUD 固定位 icon_info）。
// 参数：text = ASCII 目标句（非空、<=100 字符、不含 %）；timeoutSec = 0 常驻，>0 到点自动消失。
// 机制（R727 §2.1/§3.1）：固定 hint_name=metro_mech_hint + 每次新建实体 => 客户端同名 FIXED_REPLACE
// 原地换字；activator 传 null => userid=0 => 全体客户端可见。
function R661_MetroHintShow(text, timeoutSec)
{
	R661_HINT_SEQ++;
	local nm = "metro_mech_hint_" + R661_HINT_SEQ.tostring();   // 实体名唯一
	local h = null;
	try
	{
		// 表值只用整数与字符串：ParseTable 对浮点走 KeyValueFromInt 会截断（vscript_server.cpp:601-602）
		h = SpawnEntityFromTable("env_instructor_hint", {
			targetname = nm,
			hint_name = "metro_mech_hint",     // 固定逻辑名：同名替换 => 屏上最多 1 条
			hint_static = 1,                   // 0x100：屏高 2/3 居中固定位（准星下方）
			hint_instance_type = 2,            // FIXED_REPLACE（默认值，显式写）
			hint_display_limit = 0,            // 必须 0：>0 会被"学会"落盘后永久不再显示
			hint_auto_start = 0,               // 必须 0：不挂可见性监视器
			hint_timeout = timeoutSec,         // 0=常驻；>0 秒后客户端自动超时
			hint_caption = text,               // 非空 ASCII；严禁空串与 %
			hint_color = "255 200 64",         // 必须显式：浅琥珀与地铁警示色一致（默认黑字不可见）
			hint_icon_onscreen = "icon_info",  // 图标名必须存在于 mod_textures.txt
			hint_icon_offscreen = "icon_info",
			hint_forcecaption = 1,
			hint_nooffscreen = 0,
			hint_allow_nodraw_target = 1,
			hint_pulseoption = 0,
			hint_alphaoption = 0,
			hint_shakeoption = 0               // 严禁 3：会撞 STATIC 位 0x100
		});
	}
	catch (eHint)
	{
		h = null;
	}
	if (h == null)
	{
		if (!R661_HINT_WARNED)
		{
			R661_HINT_WARNED = true;
			printl("[R661][WARN] hint_spawn_failed");   // 只告警不中断；say/ClientPrint 仍在
		}
		return;
	}
	// 发 ShowHint：DoEntFire 是 6 参数（target, action, value, delay, activator, caller），不要用 5 参数的 EntFire
	DoEntFire(nm, "ShowHint", "", 0, null, null);      // activator=null => userid=0 => 所有客户端
	if (R661_HINT_CUR != "")
	{
		// 旧实体延后 0.1s 销毁：析构自动 EndHint（其 hint_entindex 为旧实体，不误关新句）
		DoEntFire(R661_HINT_CUR, "Kill", "", 0.1, null, null);
	}
	R661_HINT_CUR = nm;
	printl("[R661][METRO] hint_show seq=" + R661_HINT_SEQ.tostring() + " chars=" + text.len().tostring() + " timeout=" + timeoutSec.tostring());
}

// 【R728】收起当前目标句（状态转 DONE 后定时或复位时调用）
function R661_MetroHintClear()
{
	if (R661_HINT_CUR == "") return;
	DoEntFire(R661_HINT_CUR, "EndHint", "", 0, null, null);   // 立即关机会
	DoEntFire(R661_HINT_CUR, "Kill", "", 0.2, null, null);    // 再销毁实体
	R661_HINT_CUR = "";
	printl("[R661][METRO] hint_clear");
}
```

调用接入点（metro；city 同构换前缀与文案）：

| 状态点 | 现有行 | 建议追加 | 文案（ASCII，字符数 ≤100） | timeout |
|---|---|---|---|---|
| IDLE→ACTIVE | `:377` 之后 | `R661_MetroHintShow("Hold the B2 relay zone for 16s", 0)` | 28 字符 | 0（常驻，直到换句） |
| 第 1 波 | `:431` 之后 | `R661_MetroHintShow("Wave incoming - hold the B2 relay zone!", 0)` | 41 字符 | 0（原地换字） |
| 第 2 波（可选） | `:442` 附近 | 不刷新（保持第 1 波句，少一次实体替换） | — | — |
| DONE | `:458` 之后 | `R661_MetroHintShow("Power restored - emergency cache unlocked", 6)` | 46 字符 | 6（到点自动消失，无需定时器） |
| RESET | `:404` 之后 | `R661_MetroHintShow("Relay tripped - return to B2 within 8s", 8)` | 40 字符 | 8 |
| 冷却到期（ready） | 新 ready 分支内 | 可不再弹 hint（已有 say+居中），或 `R661_MetroHintShow("Relay ready - step into B2", 6)` | 31 字符 | 6 |

city 文案：`"Hold the signal zone for 16s"` / `"Wave incoming - hold the signal zone!"` / `"Signal locked - emergency cache unlocked"` / `"Signal lost - return to the zone within 8s"` / `"Tower ready - step into the zone"`；`hint_color = "255 200 64"` 可沿用以保持一致，或改白色 `"255 255 255"`。

### 3.5 图标选择（B：`mod_textures.txt` 图标表，R726 §1.1 / R727 §3.1）

| 语义 | 推荐 `hint_icon_onscreen` | 备注 |
|---|---|---|
| 通用目标/提示（默认） | `icon_info` | 官方 `c6m3_port` 8 个 hint 全用 `icon_info`，最稳 |
| 建议/教程式 | `icon_tip` | FGD 默认值 |
| 警示（波次 / 复位） | `icon_alert` 或 `icon_alert_red` | 换图标 = 新建体带新图标名，同 `hint_name` 原地替换（待 P2-H3 顺带看图标是否同步刷新） |
| 其它现成可用名 | `icon_skull`、`icon_no`、`icon_shield`、`icon_medkit`、`icon_interact`、`icon_door`、`icon_button` | 出自 `scripts\mod_textures.txt`（同一张 `vgui/hud/iconsheet`） |

### 3.6 为什么不用 instructor hint 做倒计时（否决理由，B/C）

1. 每次改字都要新建实体 + 发一个 `instructor_server_hint_create` 游戏事件（每 4s 一次、一回合 4 次），比 `say`+`ClientPrint` 重；
2. 同名 `TakePlaceOf` 原地刷新只到"代码 8/10、实机 6/10"（R727 §0 #3），失败会让倒计时整条消失，而 `ClientPrint`/`say` 是两条独立通道；
3. R726 §3 的原判"倒计时不用 instructor，只给一句话目标句"仍成立。若实机 P2-H3 证明刷新很稳，下一轮可再把倒计时镜像进 hint（列为可选项，不作为本轮承诺）。

---

## 4. 风险清单（④a）

| # | 风险 | 证据/依据 | 等级 | 缓解 | 信心 |
|---|---|---|---|---|---|
| K1 | `ClientPrint` 在 2.2.4.3 参数/行为与 VDC 不符（null 玩家、destination=4） | 2020 快照无绑定；现网 `server.dll` 有 `Script_ClientPrint`（R727 §1.1、§2.5） | 高 | try/catch + 一次性诊断 `clientprint_unavailable` + `R661_CP_OK` 熔断；失败退回 `say`（零成本）；P1 同时测 `null` 与玩家实体两路 | 7 |
| K2 | `cl_showtextmsg=0` 吞居中字 | `hud_chat.cpp:146-147`（默认 1，`hud_basechat.cpp:43`） | 低-中 | 双通道，`say` 永在 | 8 |
| K3 | `scr_centertime` 实际值不确定（PC 分支 5s / 另一分支 2s；R727 §1.11 取 5） | `vgui_centerstringpanel.cpp:25-27` | 低 | 4s 步进 + 同句 `say`；P0 记录实测值 | 7.5 |
| K4 | 居中字与既有游戏 UI（字幕/武器栏）位置冲突 | 未查 | 低 | P1 截图确认 y≈35% 是否干净 | 5 |
| K5 | 运行时 `SpawnEntityFromTable("env_instructor_hint")` 不可见（图标 precache / 同步） | 快照 `Script_SpawnEntityFromTable` 会 `Precache(); DispatchSpawn(); Activate()`（`vscript_server.cpp:649-660`），但未实机 | 高 | P2-H1/P3 先探；失败退方案 B（VMF 静态 hint 实体，落点 `metro.mjs:2993` 附近 / `urban_supplies.mjs:937` 附近 + 重编） | 6 |
| K6 | 同名 `TakePlaceOf` 原地刷新不成立或旧实体 `Kill` 误关新句 | `c_baselesson.cpp:756-777`、`c_gameinstructor.cpp:1116-1146`（源码）；实机未验 | 中 | P2-H3 测两种顺序（先 Show 新后 Kill 旧 / 先 Kill 旧再 Show 新）；再不行退"每句独立 `hint_name` + 显式 EndHint" | 6 |
| K7 | `hint_color` 键值字符串解析（`KeyValueFromString` 基类实现不在快照） | R727 §3.1 已标"未确认" | 中 | P2-H2 空格 vs 逗号两种写法对照；默认先用空格（官方 VMF 惯例） | 6 |
| K8 | 空 `hint_caption` UB / 含 `%` 被按键替换 / >100 字符 | `locator.cpp:199-235`、`cdll_util.cpp:795-838`（R727 §2.4） | 中 | 代码自检：所有 caption 常量非空 ASCII ≤50 字符无 `%`；`text.len()` 写日志 | 8 |
| K9 | 玩家死亡期间 hint 被拒开 | `c_gameinstructor.cpp:1062-1075`（模板未设 `can_open_when_dead`） | 低 | 目标句非关键信息，`say` 仍在；P2-H9 记录现象 | 7 |
| K10 | 多条不同名 hint 并存占 10 槽 | `locator.h:15`、`locator.cpp:952,1478` | 低 | 固定单一逻辑 `hint_name`，屏上最多 1 条 | 8 |
| K11 | `hint_display_limit` 误写 >0 → 学会后永久不显 | R727 §1.8 | 低 | 硬编码 0；P2-H8 重进图验证 | 8 |
| K12 | 中文字符乱码（三通道） | §2.5 | 中 | 全部 ASCII；中文列 P2-H5 只记录 | 7 |
| K13 | Squirrel 语法/类型坑：字符串拼数字要 `.tostring()`；表值别传浮点；`EntFire` 5 参、`DoEntFire` 6 参；`SetName` 在函数里不可用（R351，`vscript.mjs:57-61`） | 同左 | 中 | 按草案照抄；静态语法自检；P3 看 console 无 `AN ERROR HAS OCCURED` | 7.5 |
| K14 | 误用旧 staging 9,076B 版 .nut 回退 R719-R721 修复 | §1.1 陷阱行 | 中 | 只从 `repo\tool\vscripts\` 改与复制；基线 SHA-256 写进报告 | 9 |
| K15 | 只改 `.nut` 但要重打包才进成品（`r631_pack_final_campaigns.py:358-385` 从 `.assets` 收脚本，R725 §1.3 引） | R725 引用 | 低 | 沿用现有打包流程；重打后核对 BSP/NAV/VMT 哈希不变、仅 `.nut` 变化 | 8 |
| K16 | 三图 / 六图 `.nut` 字节一致性检查 | `r661_metro_gameplay_probe.py:246-249`；`metro_gameplay.nut:2`、`city_gameplay.nut:2-4` | 低 | 源头只有一份静态文件，`coord2map.mjs:12973-12989` 复制，天然一致；打包前再跑探针 | 9 |
| K17 | `SpawnEntityFromTable` 走 `RecordScriptSpawnedEntity`（`vscript_server.cpp:643`） | R727 §3.1 已确认 `m_pChallengeMode` 非空 | 低 | 无 | 8 |

---

## 5. 实机验证清单（④b，分 P0–P3；本轮**不实施**，供主线排期）

> 纪律：先读 `console.log` 确认无报错再键控；测试 fixture 放 `_r7xx_work\` 临时目录；不动 `repo` / `autopilot` / `final_packages`；实拍取景禁用 `setpos`（leaf 空洞全黑）；所有探针结束后清理临时 .nut。

### P0 前置取值与基线（只读，约 2 分钟）
1. 启动游戏进任一 metro / city 图，控制台记录：`gameinstructor_enable`（预期 1）、`sv_gameinstructor_disable`（预期 0）、`cl_showtextmsg`（预期 1）、`scr_centertime`（预期 5，PC 分支）、`gameinstructor_verbose 0` → 记录并设 1 供 P2 用。
2. 基线跑一次现有守点：确认 4 条既有 `say` 仍出现（`console.log` grep `[METRO]` 或 `[CITY]`，应恰好 4 行：入区/复位（若触发）/第 1 波/完成），且无 Squirrel 报错（`grep "AN ERROR HAS OCCURED"` 0 行）。
3. **通过判据**：cvars 取值已记录；基线 4 条 say 与 §1.2/§1.3 文案逐字一致；`console.log` 无报错。

### P1 `ClientPrint` 居中通道（纯 .nut 探针，不改 repo）
用临时探针脚本（放 `_r7xx_work`，挂到一张测试图副本的临时 `logic_script`）在延迟若干秒后依次执行并记录：
- `ClientPrint(null, 4, "R728 P1 NULL4")`
- `ClientPrint(player, 4, "R728 P1 PLAYER4")`（本机玩家实体）
- `ClientPrint(null, 4, "R728 P1 1234567890123456789012345678901234567890")`（40 字符）
- `ClientPrint(null, 4, "[R728] 中文测试")`（子项，只记录现象）
- 同时发一条 `say` 作对照
- **通过判据**：① `NULL4`/`PLAYER4` 至少一种在屏幕上方居中出白字、肉眼可读；② 记录实际持续秒数（对照 `scr_centertime`）与 y 位置；③ `console.log` 无 Squirrel 报错；④ 记录 `cl_showtextmsg 0` 时是否被吞（再设回 1）；⑤ 记录中文是否乱码/缺字；⑥ 截 1 张图存 `evidence\`。

### P2 `env_instructor_hint` 运行时参数矩阵（临时探针脚本，同一图副本）
| 用例 | 参数差异 | 预期/记录 |
|---|---|---|
| H1 基础可见 | `hint_static=1`、`hint_name="probe_h1"`、`hint_color="255 255 255"`、`icon_info`、`auto_start=0`、`display_limit=0`、`timeout=0`、ASCII caption、`DoEntFire(nm,"ShowHint","",0,null,null)` | 屏高约 2/3 居中区出现「图标 + caption」；无报错 → 记通过 |
| H2 颜色写法 | 其余同 H1，`hint_color` 分别 `"255 200 64"`（空格）与 `"255,200,64"`（逗号） | 两组都记录是否上色（决定 §3.2 最终写法） |
| H3 同名刷新 | 先 H1 显示句 A；再新建实体 `hint_name` 相同、caption 句 B、`ShowHint`，随后 `Kill` 旧实体；reverse 顺序也测一次 | 屏上**只有 1 条**且文案变为 B、不重新入场、不叠加；旧实体 Kill 不误关新句 → 记两种顺序结果 |
| H4 异名并存 | 两个不同 `hint_name` 同时 ShowHint | 两条竖排堆叠（验证 10 槽机制；本方案不用但留证据） |
| H5 文案边界 | ①中文 caption ②含 `%attack%` ③>100 字符 ④空串（**最后测、单独测，注意可能崩**） | 只记录现象：是否乱码/替换/截断/崩溃；空串用例可跳过并在文档标"不测 UB" |
| H6 activator | `activator=null`（userid=0） vs `activator=本地玩家实体` | 记录各自谁可见（coop 2 人时：null 应双方可见；玩家实体只本人） |
| H7 shakeoption | 故意 `hint_shakeoption=3` 对照 `0` | 记录 3 是否导致静态位异常（预期异常/不显，证伪坑） |
| H8 display_limit | H1 句反复 Show/Kill 3 次并重进图再 Show | 仍可显示（0=不累计学习） |
| H9 死亡状态 | 玩家死亡时发一条 hint | 记录是否被拒开（预期被拒） |
| 记录 | `gameinstructor_verbose 1` 的 `GAME INSTRUCTOR:` 日志（显示/关闭原因）、`console.log` 无 `AN ERROR HAS OCCURED`、`save/game_instructor_counts.txt` 是否生成 | 一次全部采回 |

- **通过判据（满足才落地 instructor 目标句）**：H1 可见且无报错；H3 两种顺序至少一种稳定原地换字不叠加；H2/H5/H7/H9 现象全部记录。

### P3 集成与回归（按 §6 实施后的验收；仍只在测试用副本上跑）
1. 进 metro 测试图（装 R728 草案 `metro_gameplay.nut`）：踏入守点区 → 16s 内出现 3 条倒计时（12/8/4）且 `console.log` 恰有 3 行 `[R661][METRO] countdown remain=12/8/4`；居中白字同步出现 3 条（若 P1 通过）。
2. 站着不动直到 DONE：完成句不变（与 metro:458 逐字一致）；目标句切到 DONE 句并在约 6s 后消失；`state=DONE ... result=PASS` 行仍在。
3. 离区触发复位：复位句不变（metro:404）；8s 后恰 1 条 ready 句与 1 行 `retry_ready` 日志；冷却期间 0 条倒计时。
4. 0x40 安全闸回归：`wave=1 fired` / `wave=2 fired` 日志行与基线同次数、时刻差 <0.5s；ForcePanicEvent 仍 2 次；`wave=1 infected=`/`wave=2 infected=` 照常。
5. city 图同 1-4 项（前缀 `[R696][CITY]`）。
6. 静态/打包门禁：`r661_metro_gameplay_probe.py` 关键字（`R661_MetroThink`/`ForcePanicEvent`/`ForceSpawn`/`metro_mech_zone`）与三图哈希一致通过；city/highrise 六图 `.nut` 字节一致；重打包后 manifest 对比：BSP/NAV/VMT/VTF 哈希全不变、仅 `scripts/vscripts/*.nut` 变化。
7. coop ≥2 人：双方聊天栏与居中字都能看到倒计时与目标句（若 H6 显示 userid=0 有效，则一次 ShowHint 即可；否则改逐个幸存者循环，逐玩家发 ShowHint）。
8. `console.log` 全程 0 行 `AN ERROR HAS OCCURED` / 0 行 `Unsupported KeyValue type`。

---

## 6. 实施步骤清单（⑤，全部"建议·未实施"；与现有风格一致）

**命名 / 日志风格（必须对齐 §1.4）**
- 新函数：`R661_MetroPrint`、`R661_MetroCountdownTick`、`R661_MetroHintShow`、`R661_MetroHintClear`（city：`R696_City*`）
- 新全局：`R661_NEXT_HINT`、`R661_RETRY_SAID`、`R661_CP_OK`、`R661_HINT_SEQ`、`R661_HINT_CUR`、`R661_HINT_WARNED`（city：`R696_*`）
- 新日志：`[R661][METRO] countdown remain=<n> hold=<x>`、`[R661][METRO] retry_ready resets=<n>`、`[R661][METRO] hint_show seq=<n> chars=<n> timeout=<n>`、`[R661][METRO] hint_clear`；警告 `[R661][WARN] clientprint_unavailable` / `[R661][WARN] hint_spawn_failed`（各只打一次）
- 注释：全中文，改动处首行加 `【R728】`；所有游戏内字符串 ASCII

**步骤（串行）**
1. **冻结基线**：记录两文件 SHA-256（metro `7675D3BF16A181021991F5ACC54FC310CAC28DE7175DDC3C766C45A9ED84FC1D`、city `2EA5FE4750504A1A0FE1D7C8774397B86F247FE4F022105AE2DE96E91CBFF4E2`）与 say 行号（§1.2/§1.3），留作 diff 对照。
2. **改 `repo\tool\vscripts\metro_gameplay.nut`**：
   a. `:38` 后加 3 个倒计时/通道全局 + 3 个 hint 全局；
   b. `:44` 后加 §2.4 两个函数 + §3.4 两个函数；
   c. `OnPostSpawn` `:292` 后加重置；
   d. IDLE 分支 `:366` 后加 ready 句块（带 `R661_MetroPrint`）；
   e. IDLE→ACTIVE `:371-373` 附近加 `R661_NEXT_HINT = 4.0; R661_RETRY_SAID = false;` 并在 `:377` 后加 `R661_MetroHintShow("Hold the B2 relay zone for 16s", 0)`；
   f. ACTIVE 累计块 `:408` 后（`:410` 之前）加 `R661_MetroCountdownTick();`；
   g. `:431` 后加波 1 目标句刷新；`:404` 后加 RESET 目标句；`:458` 后加 DONE 目标句（timeout 6）。
3. **改 `repo\tool\vscripts\city_gameplay.nut`**：按 §2.6 映射表同构改（行号基线：`:38`、`:44`、`:357`、`:429`、`:431-436`、`:440`、`:467`、`:471` 与 `:473` 之间、`:494`、`:521`）。
4. **不触碰**：`mechanisms.mjs`、`metro.mjs`、`urban_supplies.mjs`、`coord2map.mjs`（运行时通道零 VMF 实体；若 P2/P3 证明运行时 spawn 不可见，才退方案 B 并在 `metro.mjs:2923-3000` / `urban_supplies.mjs:885-941` 加一个静态 `env_instructor_hint`，并排进下一次全量重编）。
5. **静态自检**：Squirrel 括号/分号/`.tostring()` 拼接检查；确认未删改 `r661_metro_gameplay_probe.py:218` 要求的 4 个关键字；确认 `R661_MetroSay`/`R696_CitySay` 原 4 条调用与文案未动（diff 逐字核对）。
6. **重生成 + 探针**：跑生成器（`coord2map.mjs:12973-12989` 会把两份静态脚本逐字节复制进各图 `.assets`）→ 跑 `r661_metro_gameplay_probe.py`（≤3 行哈希一致、关键字齐）→ 跑既有 city/highrise 静态审计（若有）。
7. **打包**：沿用 r631 打包流程（从 `.assets` 收脚本）；对比 pack manifest：BSP/NAV/VMT/VTF 哈希不变，仅 `.nut` 变。
8. **实机验证**：按 §5 P0→P1→P2→P3 顺序；**先读 `console.log` 无报错再键控**；P1/P2 结论决定 final 是否保留 `ClientPrint` 与 instructor hint 两段（都失败则只保留 R725 的 `say` 倒计时，代码自动降级，无需回滚）。
9. **报告回写与提交**：把 P0-P3 实测结果回写本轮报告；是否 `git commit / push` 由主线裁定（本轮只读，不动 repo）。

**回滚**：两文件独立可回滚到步骤 1 的 SHA-256；无 VMF/NAV 改动。

---

## 7. 与 R725 / R726 / R727 的差异与待主线裁定项

| # | 项 | 本轮更新 |
|---|---|---|
| 1 | R725「A 每 4s say + B1 信标分段」 | 维持 A 为必达底线；本轮把 A 升级为 `say` + `ClientPrint` 双通道（同文案），B1 信标分段**本轮未设计**（R725 §1.4.2 仍可用，建议与 A 同批实施，代码互不冲突） |
| 2 | R726 §3「A1 ClientPrint 倒计时 / A2 instructor 目标句」 | 补全为可执行规格：精确插入行号、函数草案、参数全表；**修正 A2 的"唯一 targetname 每句一个"→ 固定 `hint_name` + 新 targetname**（利用 R727 的同名替换发现） |
| 3 | R727 §3.1「hint_name 唯一名」 | 本轮按实际用法改为「同名逻辑名 + 每次新实体」，并标注该刷新实机仅 6/10，列 P2-H3 验证 |
| 4 | 本轮纠偏 | metro/city 不在 `mechanisms.mjs`，无需改模板生成器 |
| 5 | 待裁定① | 冷却 ready 句文案是否采用本表（metro/city 各一句） |
| 6 | 待裁定② | 第 2 波（hold≥8）是否补一条 `say`/目标句（现状静默，只震屏） |
| 7 | 待裁定③ | `ClientPrint` 用 `null`（userid=0 全体）还是逐幸存者循环（等 P1/P2-H6 实测后定） |
| 8 | 待裁定④ | 是否同时做 R725 的 B1 信标分段变色（纯 NetProps 改色，与本节零冲突） |

---

## 8. 引用清单（全部为只读文件；路径相对 `D:\L4D2_Work\`）

**本轮直接核对的源码（repo）**
- `repo\tool\vscripts\metro_gameplay.nut`：:1-10, :13-22, :25-38, :40-44, :52-79, :82-85, :90-109, :112-129, :174-244, :277-297, :300-464（:334 dt 钳制、:364-381 IDLE/ACTIVE、:377 say、:384-408 累计/复位、:395-407, :401, :404 say、:410-443 波次、:425-433 波 1/:431 say、:434-442 波 2、:445-462 DONE/:453,455,456,457,458 say/:460 printl）
- `repo\tool\vscripts\city_gameplay.nut`：:1-11, :14-22, :25-38, :40-44, :86-108, :176-309, :342-362, :365-527（:398 dt、:427-444/:429/:432/:440 say、:446-471/:458-469/:460/:464/:467 say、:473-506/:488-496/:494 say/:497-505 波 2、:508-525/:511/:516/:521 say）
- `repo\tool\lib\mechanisms.mjs`：:1-13, :26-495（cruiseMechanismNut，含 :88-91 say helper、:404/:431/:460/:487 say）、:509-853（skyisleMechanismNut，含 :573-576 helper、:716/:781/:799/:818/:846 say）
- `repo\tool\lib\metro.mjs`：:2917-3000（机关实体段，:2925-2928 zone、:2935-2946 音效、:2947-2951 shake、:2952-2955 cmd、:2958-2963 beacon、:2964-2987 奖励、:2988-2992 maker、:2993-2997 logic_script、:2998-2999 stats）
- `repo\tool\lib\urban_supplies.mjs`：:816, :885-941（:886-889 zone、:898-909 音效、:910-914 shake、:915-918 cmd、:920-929 beacon、:930-935 maker、:937-941 logic_script）
- `repo\tool\coord2map.mjs`：:12964-12999（:12967 urban_random.nut；:12973-12979 metro_gameplay.nut 复制；:12980-12989 city_gameplay.nut 复制；:12990-12999 outdoor）
- `repo\tool\r661_metro_gameplay_probe.py`：:28-33（机关点实体清单）、:141-152（vscripts/模板检查）、:210-220（关键字 `R661_MetroThink`/`ForcePanicEvent`/`ForceSpawn`/`metro_mech_zone`）、:245-249（三图哈希一致）
- `repo\tool\lib\vscript.mjs`：:6-16（R351 铁律：回调可变参数、无 EntFireByHandle、EntFire 5 参、OnPostSpawn 时实体未装配）、:57-63（SetName 不可用 + NetProps 改名）

**本轮直接核对的源码快照（`l4d2_src\l4d2_src-main\`）**
- `game\server\env_instructor_hint.cpp`：:17, :21-42（22 个 keyfield）、:44-45（ShowHint/EndHint）、:50-53（FX 位定义）、:55-60（默认 instance_type=2、display_limit=0）、:62-66（析构 EndHint）、:68-76（auto_start 监视器）、:93-139（InputShowHint：:102 颜色 `%.3d,%.3d,%.3d`、:104-109 flags、:111-114 hint_name 回退、:116-117 userid）、:143-154（EndHint）
- `game\server\vscript_server.cpp`：:483-514（`DoEntFire` 6 参 + point_servercommand 主机保护 :495-498）、:582-621（`ParseTable`：:593-616 类型映射，:601-602 浮点走 KeyValueFromInt）、:639-660（`ScriptCreateEntityFromTable` / `Script_SpawnEntityFromTable`：Precache→DispatchSpawn→Activate）

**上游报告（只读引用）**
- `repo\reports\r727_study_console_channel_source_recheck.md`：§0（6 条结论）、§1.7-1.11、§2.1（keyfield 清单/默认值）、§2.2（lesson→locator 全流程）、§2.3（静态图标位置/堆叠 10 槽）、§2.4（caption 三坑/255 宽字符）、§2.5（通道判定表）、§3.1（方案 A 参数表）、§5（待实机）
- `repo\reports\r726_study_instructor_hint_clientprint_flip.md`：§0（翻案判定表）、§1.1（instructor 链路 + 图标表）、§1.2（ClientPrint 链路：`hud_chat.cpp:108-172`、`vgui_centerstringpanel.cpp:25-27,119,240-246`、`scr_centertime`）、§2（旧失败归因）、§3（A1/A2 方案）、§4（风险表）、§5（P0-P5 探针）
- `repo\reports\r725_study_holdout_countdown_asset_gate.md`：§1.1（四脚本 say 盘点）、§1.3（方案对比）、§1.4（倒计时节奏/文案规格/信标分段）、§1.5（验收判据）、§1.6（风险）
- `repo\tool\make_maze_alone.py`：:2222-2252（historically 实测：say 可见，`game_text`/instructor 旧写法失败；R725/R726 引用）

**成品/文件指纹（本轮只读扫描）**
- `final_packages\metro_campaign.vpk`（116,202,123 B，2027-01-01 11:21:35，SHA-256 `C0A9C719…E8AC885`）
- `final_packages\city_campaign.vpk`（475,737,146 B，11:21:17，SHA-256 `59D1AEF3…F57E2C`）
- `final_packages\highrise_campaign.vpk`（475,744,127 B，11:21:28，SHA-256 `237006EE…6EC94C`）
- `repo\tool\vscripts\metro_gameplay.nut`（19,314 B，2027-01-01 11:16:02，SHA-256 `7675D3BF16A181021991F5ACC54FC310CAC28DE7175DDC3C766C45A9ED84FC1D`）
- `repo\tool\vscripts\city_gameplay.nut`（22,512 B，2027-01-01 11:16:02，SHA-256 `2EA5FE4750504A1A0FE1D7C8774397B86F247FE4F022105AE2DE96E91CBFF4E2`）
- 旧 staging `_pack_metro_20261229193701\scripts\vscripts\metro_gameplay.nut`（9,076 B，旧版，无 R719/R721 标记）

---

## 9. 自评信心

| 项 | 证据强度 | 信心 |
|---|---|---|
| §1 归属纠偏（metro/city 不在 mechanisms.mjs） | B | 9/10 |
| §1.2/1.3 say 行号与文案盘点 | A/B（逐行读 + grep） | 9/10 |
| §1.1 成品含当前脚本标记（非逐字节比对） | A（标注局限） | 8/10 |
| §2 倒计时方案（阈值/文案/插入点/函数草案） | B（纯设计，未实机） | 8.5/10 |
| `ClientPrint` 2.2.4.3 可用性 | B/C | 7/10 |
| §2.5 中文字符风险判断 | B/C | 7/10 |
| §3 env_instructor_hint 参数表/同名刷新机制 | B（源码逐行，R727 复核） | 8.5/10 |
| §3 实机一定可见 / 原地刷新一定成立 | C | 6-7/10 |
| §4 风险清单覆盖度 | B | 8.5/10 |
| §5 P0-P3 验证清单 | 设计 | 8/10 |
| §6 实施步骤与插入行号（基线文件 SHA 已锁定） | A/B | 8.5/10 |

**综合信心指数：8/10**（全部结论有 file:line / 文件指纹支撑；扣分项：本轮未启动游戏，所有"上屏效果"均为源码/二进制度量推理；`SpawnEntityFromTable` 运行时 hint、`ClientPrint`、同名刷新三项仍需 P1/P2/P3 实机定论）。
