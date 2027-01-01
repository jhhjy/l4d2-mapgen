# R726 只读学习线：L4D2 可上屏目标/教学提示与守点倒计时的可行机制——对 R725「env_instructor_hint / game_text 不上屏」的翻案核查

- 轮次：R726（自动巡航学习线·只读）
- 日期：2027-01-01（UTC+8）
- 范围约束：**全程只读**——未改 `D:\L4D2_Work\repo`、`autopilot`、`final_packages`、`_r703_watch`；未启动游戏、未编译、未结束他人进程；产出只写 `D:\L4D2_Work\_r726_study\`（`study.md`、`sources.json`、`evidence\`、3 个只读探针脚本）。
- 证据口径：
  - 本机 L4D2 安装（`D:\SteamLibrary\steamapps\common\Left 4 Dead 2`，`steam.inf` PatchVersion=**2.2.4.3**，`server.dll`/`client.dll` 构建时间 2026-11-25）的 **FGD / pak 内文本 / DLL 字符串**（本轮只读提取，原始文件落在 `evidence\`）。
  - 本机 `D:\L4D2_Work\l4d2_src\l4d2_src-main`（L4D2 源码快照，早于 2.2.4.3，即「2020 泄露版」）的 **C++ 源码逐行查证**（file:line 引用）；与当前二进制的差异以 DLL 字符串复核。
  - 仓库既有报告与视频笔记：`r725_study_holdout_countdown_asset_gate.md`、`r706_video_watch_notes_p4d.md`、`_r706_study\tools\evidence\official_hint_blocks.txt`、`make_maze_alone.py:2225-2237`、四份 `*_gameplay.nut`。
  - 公开文档（VDC：`env_instructor_hint`、`L4D2_Level_Design/Instructor_Hints`、`Left_4_Dead_2/Script_Functions` 及 `.../ClientPrint`；src-ents `env_instructor_hint`；Steam 论坛贴）——URL 见 `sources.json`。
  - **本轮没有实机验证**；凡"实机表现"结论均标注证据强度与信心。

---

## 0. 一句话结论（翻案判定表）

| 机制 | R725 旧结论 | R726 核查结论 | 判定 |
|---|---|---|---|
| **`game_text`** | 实测不上屏（两种触发都失败） | **维持**：机制性死路。L4D2 服务端 `CGameText::InputDisplay→Display()` 走 `UTIL_HudMessage()`，发出的是 usermessage **`HudMsg`**；而 L4D2 客户端只 hook 了 `SayText / SayText2 / TextMsg`（`hud_chat.cpp:21-23`），**从不 hook `HudMsg`** → 没有任何接收方，屏上永远无字，跟 activator、spawnflags、谁触发都无关。VScript 侧的 `ShowMessage` 在 VDC 也标注 "Bug: Non-functional"。 | 旧结论正确，永久放弃 |
| **`env_instructor_hint`** | "L4D2 没有对应的图标/提示资源，屏上同样什么都没有"→ 归为"未经翻案的实机不可用" | **翻案（机制可用，但旧写法大概率不成立）**：a) 官方现役地图在用（`c6m3_port` 8 个、`c13m2_southpinestream` 1 个，R706 扫描的原始 KV 见 `official_hint_blocks.txt`）；b) 当前 2.2.4.3 的 `server.dll` 有 `CEnvInstructorHint / InputShowHint / InputEndHint / hint_caption / hint_static / hint_icon_onscreen`，`client.dll` 有 `C_GameInstructor / gameinstructor_enable / vgui/hud/iconsheet`；c) pak 内有 `scripts\instructor_lessons.txt` 的 "Serverside Hint" 模板与 `scripts\mod_textures.txt` 里一整套 `icon_info/icon_tip/icon_alert/icon_skull/...`（iconsheet 精灵表）——**"没有图标/提示资源"这一条被直接推翻**；d) 旧失败的成因几乎肯定在**用法参数**（见 §2），不是资源缺失。 | **部分翻案**：可上屏，但必须按官方用法（`hint_static` 或 `hint_target` 二选一 + 正确 activator + 正确图标名） |
| **`point_worldtext`** | 推断 L4D2 无此实体（7/10 信心） | **维持并升级为 9/10**：当前 `base.fgd` 无此条目；`server.dll`/`client.dll` 全量 ASCII 字符串扫描无 `point_worldtext`/`worldtext`；5 个 pak 无相关资源。 | 不投入 |
| **VScript `ClientPrint(player, 4, text)`（新发现）** | R725 未列出 | **纯 VScript 的居中上屏文字通道**：走 `TextMsg`（HUD_PRINTCENTER=4）→ `CHudChat::MsgFunc_TextMsg` → `GetCenterPrint()->Print()`（白字、屏幕 y≈35%、时长 `scr_centertime` 默认 2 或 5 s）。VDC 有函数文档；当前 `server.dll` 有 `Script_ClientPrint` 字符串。**未实机**。 | 新增候选，**需探针** |
| `say`（聊天栏） | 一定可见（已实测） | 维持（四图在生产使用） | 保留为兜底 |

> **综合信心指数：8.5/10**（机制链路由官方现网地图 + 当前版本 DLL 字符串 + 源码逐行 + pak 内数据四路互证；扣分项：本轮未实机、源码为 2020 快照、`ClientPrint` 与运行时 `SpawnEntityFromTable` 生成 hint 未实测）。

---

## 1. 四条上屏通道的机制链路（源码级）

### 1.1 `env_instructor_hint`（Instructor / Lesson 系统）——可用，是"官方风格提示"的正解

1) **服务端实体**（`game\server\env_instructor_hint.cpp`）
   - `LINK_ENTITY_TO_CLASS( env_instructor_hint, CEnvInstructorHint )`（`:17`）；keyfield 清单 `:21-42`（`hint_target/hint_timeout/hint_display_limit/hint_icon_onscreen/hint_icon_offscreen/hint_caption/hint_color/hint_static/hint_nooffscreen/hint_forcecaption/hint_instance_type/hint_auto_start/hint_name/...`）。
   - 输入只有两个：`ShowHint`、`EndHint`（`:44-45`）。
   - `InputShowHint`（`:93-139`）：**每次调用时现场读取字段**并 FireEvent `instructor_server_hint_create`，带 `hint_name`（未设 `hint_name` 时退回实体 targetname，`:111-114`）、`hint_caption`（原文）、`hint_icon_onscreen`、`hint_flags`、`userid`（`:116-117`，`activator` 不是玩家则 `userid=0`）。
   - 标志位 `:50-53`：`LOCATOR_ICON_FX_STATIC 0x00000100`（= `hint_static=1` 时 `iFlags |= 0x100`，`:109`）。
   - `hint_auto_start=1` 时用 `VisibilityMonitor_AddEntity` 在"玩家首次看到"时自动 ShowHint（`:72-76, 78-88`）。

2) **客户端接收**（`game\client\c_baselesson.cpp`）
   - `FireGameEvent` 处理 `instructor_server_hint_create`（`:1471`）：**`userid > 0` 时只给该 userid 的本地玩家；`userid == 0` 按注释"show to everyone"**（`:1473-1478`）。
   - 新 name 时 `CreateServerHintRoot(event)`（`:1406-1442`）：从 lesson **"Serverside Hint"** 复制一份根 lesson，再转发该事件 → 也就是说 `env_instructor_hint` 是把 `hint_caption/hint_timeout/hint_icon_*` 灌进内置 "Serverside Hint" 模板。

3) **lesson 模板**（`scripts\instructor_lessons.txt`，提取自 `update\pak01_dir.vpk`，`evidence\update__scripts_instructor_lessons.txt:103-178`）
   - `"Serverside Hint"` 的两个 open 分支（`:122-168`）**以 `hint_flags` 的第 8 位（`1<<8 = 0x100`，即 `hint_static`）分流**：
     - `"flags has bit" "int 8"` → `"icon_target set" "player local_player"`（**HUD 固定位**）——对应 `hint_static=1`；
     - `"flags !has bit" "int 8"` → `"icon_target set" "entity hint_target"`（**跟随目标实体**）——对应 `hint_static=0`，此时**必须有 `hint_target` 指向一个客户端可见实体**（VDC 建议 `info_target_instructor_hint` 或开了 "transmit to client" 的 `info_target`，否则不显示）。
   - 位运算语义已在源码确认：`case LESSON_ACTION_HAS_BIT` → `iTemp2 = (1 << fParam)`（`c_baselesson.cpp:2364-2366`）。
   - 其余字段按名字逐项 copy：`caption←hint_caption`、`timeout←hint_timeout`、`display_limit←hint_display_limit`、`onscreen_icon←hint_icon_onscreen`、`no_offscreen/force_caption/instance_type/...`（`:131-144`）。

4) **图标资源确实存在**（推翻旧结论"没有图标/提示资源"）
   - `scripts\mod_textures.txt`（`update\pak01_dir.vpk`，`evidence\update__scripts_mod_textures.txt`）定义了整套 instructor 图标，全部取自同一张精灵表 `vgui/hud/iconsheet`（`c_gameinstructor.cpp:27-28` 有 `PRECACHE( MATERIAL, "vgui/hud/iconsheet" )`）：
     `icon_info`(128,192) `icon_tip`(448,64) `icon_alert`(384,128) `icon_alert_red`(384,64) `icon_skull`(320,192) `icon_no`(192,0) `icon_shield`(0,0) `icon_medkit`(384,0) `icon_interact`(448,0) `icon_door`(0,64) `icon_button`(64,64) 等（行号 L827–L1057）。
   - 客户端按名字取图：`locator.cpp:1153 / 1187` → `HudIcons().GetIcon(name)` → `hud.cpp:1195-1205`（在 `scripts/hud_textures` + `scripts/mod_textures` 载入的字典里按名查找，查不到返回 NULL）；`locator.cpp:574-577` 用 `InstructorTitle/InstructorButtons` 字体画 caption。
   - 全局开关：`gameinstructor_enable` 默认 **1**、`sv_gameinstructor_disable` 默认 **0**（`c_gameinstructor.cpp:50, 87, 210-211`）。

5) **官方现网用法（最可信模板）**：`_r706_study\tools\evidence\official_hint_blocks.txt`
   - `c6m3_port.bsp` 8 个 `env_instructor_hint`（`l4d1_temp_text*`）统一：`hint_static "1"`、`hint_auto_start "0"`、`hint_timeout "0"`、`hint_range "0"`、`hint_icon_onscreen "icon_info"`、`hint_icon_offscreen "icon_info"`、`hint_color "255 255 255"`、`hint_caption` **直接写明文**（如 `"LOUIS: Hey, you made it!"`）或本地化 token（`"L4D_Instructor_explain_c6m3_cover"`）；无 `hint_target`、无 `hint_name`（靠 targetname）。
   - `c13m2_southpinestream.bsp` 的 `water_current`：`hint_static "0"` + `hint_target "target_current"`（一个 `info_target`）+ `hint_forcecaption "1"` + `hint_icon_onscreen "icon_skull"` + `hint_caption "#L4D_Instructor_explain_DLC3currents"`（带 `#` 走本地化）。
   - 另配合 `info_game_event_proxy`（官方 34 图统计 166 个）触发 `explain_*` 事件，命中 `instructor_lessons.txt` 里 240 条带 `#` token 的预置 lesson（如 `"Explain acid spit"` 用 `icon_alert`+`#L4D2_Instructor_explain_acid_spit`，caption 在 `:12496`；`#L4D_Instructor_defibrillator_usage`+`icon_defibrillator` `:6835`；`#L4D_Instructor_adrenaline_usage`+`icon_adrenaline` `:6640`）。

### 1.2 `ClientPrint`（VScript → HUD_PRINTCENTER 居中文字）——纯脚本、零实体

- 文档：VDC `Left_4_Dead_2/Script_Functions` 列出 `void ClientPrint(CTerrorPlayer player, int destination, string message)`；`player=null` 发给全体；`destination` 用 `DirectorScript.HUD_PRINT*`；`HUD_PRINTCENTER = 4`（VDC ClientPrint 子页："Prints the message to the center of the screen"，并标注"formatting is almost unreadable, and the message fades quickly"）。
- 当前 `server.dll` 字符串含 `Script_ClientPrint`、`ClientPrint`（`evidence\dll_strings_scan.txt`）——说明 2.2.4.3 已注册该脚本函数（2020 源码快照里没有，故只能靠文档 + 二进制字符串佐证，**未实机**）。
- 服务端落点：`ClientPrint` → `TextMsg` usermessage（`HUD_PRINTCENTER=4`，`shareddefs.h:124-128`）。
- 客户端落点：`CHudChat::MsgFunc_TextMsg`（`hud_chat.cpp:108-172`）→ `case HUD_PRINTCENTER: GetCenterPrint()->Print(...)`（`:151-154`）；**先过 `cl_showtextmsg`**（`:146-147`，默认 1，`hud_basechat.cpp:43`）。
- 渲染：`vgui_centerstringpanel.cpp`——`scr_centertime` 默认 **5** 或 **2**（`:25-27` 条件编译，L4D2 取哪个未实测）；`SetPos(0, h*0.35 - 高/2)`（`:119`）；`CCenterPrint::Print` 固定白字 `(255,255,255,255)`（`:240-246`），时长 `scr_centertime + curtime`（`:154`）。

### 1.3 `game_text`——机制性死路（为什么旧实测必然无字）

- `game\server\maprules.cpp:291` `LINK_ENTITY_TO_CLASS( game_text, CGameText )`；`InputDisplay`（`:345-348`）→ `Display(activator)`（`:350-373`）：`MessageToAll()`→`UTIL_HudMessageAll`，否则单人给本地玩家 / 多人给 activator（`:355-371`）。
- `game\server\util.cpp:1095-1129` `UTIL_HudMessage`：`UserMessageBegin( filter, "HudMsg" )`（`:1110`）——**发的是 `HudMsg`**。
- L4D2 客户端只声明/挂钩 `SayText`、`SayText2`、`TextMsg`（`hud_chat.cpp:21-23`，宏 `hud_macros.h:16` 用 `HookMessage(#x, ...)` 按名注册），**全树找不到 `HudMsg` 的 hook**；`client.dll` 里 `MsgFunc_*` 符号只剩 `MsgFunc_KeyHintText`。
- 结论：`game_text` 在 L4D2 里不是"参数没调对"，而是**通道末端没有接收方**——旧实测两种触发都失败（`make_maze_alone.py:2226-2231`）与源码完全吻合；官方 34 图 `game_text=0` 也吻合。VScript 的 `ShowMessage` 同样被 VDC 标注不工作。

### 1.4 `point_worldtext` / `env_hudhint` / `point_message`

- `point_worldtext`：FGD 无、DLL 字符串无、pak 资源无 → **L4D2 无此实体**（信心 9/10）。
- `env_hudhint`（`base.fgd:2154-2162`，`server.dll` 有 `CEnvHudHint`）：`message` 是 `valve_english.txt` 里的**按键提示本地化串**（"%+zoom% ZOOM VIEW" 风格），展示的是"按键绑定提示"，不是目标句；R725 未评估，本轮也不推荐（要本地化文件，且属按键 hint 通道）。
- `point_message`（`base.fgd:2597-2616`）：世界内 3D 文本（需 developer 模式或仅近距离），非 HUD，不推荐。

---

## 2. R725 旧实测为什么失败（对照 `make_maze_alone.py:2225-2237`）

旧注释只有结论、**没有留下当年的 VMF 片段/参数/console 日志**，所以无法"复原"具体是哪一项配置杀死了显示；但按源码可以逐条排除/定位：

| 旧注释里的说法 | 源码核对 | 结论 |
|---|---|---|
| "server.dll 里 hint_caption/hint_timeout/… 字段都在" | 字段确实在（`env_instructor_hint.cpp:21-42`），说明当时用了 `logic_auto/OnMapSpawn` 或某触发器给 `ShowHint` | 说明实体维度没问题 |
| "实体也确实生成了…但屏上同样什么都没有" | 实体存在 ≠ 显示。若 **既没设 `hint_static=1`，也没设 `hint_target`** → lesson 走 `flags !has bit 8` 分支，`icon_target = hint_target`（空）→ 无目标，不显示（`c_baselesson.cpp:520` 附近 `pLocatorTarget` 挂不上 / `locator.cpp:1146-1149` 的 DevWarning 路径）。这是最可能的头号原因 | 高概率 |
| "L4D2 没有对应的图标/提示资源" | **错**：`vgui/hud/iconsheet` + `mod_textures.txt` 的 `icon_info/icon_tip/…` 都在；除非当时填了一个不在表里的图标名（`HudIcons().GetIcon()` 返回 NULL） | 被推翻 |
| "找不到对应资源" 的另一种可能 | 若当年用 `logic_auto` 或 `!activator` 触发，`userid` 规则：activator=玩家→只给该玩家；activator 非玩家→userid=0→"show to everyone"（`c_baselesson.cpp:1473-1478`）。理论上逻辑自动触发也应显示；如果没显示，就更指向 `hint_static/hint_target` 与图标名 | 中概率 |
| 若当年是 `hint_icon_onscreen` 留空/填错 | 默认 FGD 值 `icon_tip` 存在；但若 VMF 里显式写了空串则 `GetIcon` 返回 NULL | 中低概率 |

**判定**：R725 把 `env_instructor_hint` 归为"实机不可用"是**以偏概全**——用错参数得到的失败不能证明机制不可用；官方现网地图（同一个 2.2.4.3 引擎分支的 `c6m3_port`）就在用它画目标/对白文字。正确表述应为：**"`env_instructor_hint` 机制在 L4D2 可用，但必须：① `hint_static=1`（HUD 固定位）或 `hint_static=0` + 有效 `hint_target`（世界锚点）；② `hint_caption` ≤100 字符；③ `hint_icon_onscreen` 用 `mod_textures.txt` 里存在的名字（推荐 `icon_info`）；④ 显式 `hint_auto_start=0`、`hint_display_limit=0`；⑤ 多人时对每名幸存者分别 ShowHint（或 activator=null 走 userid=0）；⑥ `hint_name` 给唯一名，方便 EndHint。"**

### 2.1 社区视频里那些上屏提示最可能是什么（对照 R706 p4d 跨视频结论 #3）

| 画面例子（R706 p4d） | 最可能机制 | 判断依据 | 信心 |
|---|---|---|---|
| `ⓘ 尝试避免接触有毒物质！`（RMS Titanic 06:08/08:48） | **instructor hint**（图标+caption 的典型外观，图标应是 iconsheet 的 `icon_info` 一族） | L4D2 上屏"图标+句"只有 instructor 通道（`locator.cpp` 用 HudIcons 画 icon）；ClientPrint 居中字无图标 | 8/10 |
| 拉扎尔城堡 20:55/38:22/40:08 官方风格教学提示（使用止痛药/电击器/胆汁） | 官方 **instructor lessons**（`#L4D_Instructor_defibrillator_usage`/`_adrenaline_usage`/`_pills*` 等 token + `icon_defibrillator/icon_adrenaline/icon_painpills`），地图用 `info_game_event_proxy` 复用或自定义 env_instructor_hint 复刻 | `instructor_lessons.txt:6640,6835` 等条目形如"使用电击器/止痛药"；官方 token 随语言本地化，正是中文提示 | 8/10 |
| `Pull the switch to unlock watertight door`（RMS Titanic 简介/画面）、`Open the decontamination chamber`(11:15)、`Find the new way to clear a path…`(14:11)、`Get to the chopper!`(魔鬼山)、`Shut Off The Alarm` | 两种都可能：**env_instructor_hint（hint_static=1）** 或 **ClientPrint/插件居中字**；不能从视频分辨 | 白字句无图标时更接近 ClientPrint（`vgui_centerstringpanel` 白字）；但 instructor 的 `icon_none`/小图标也可能不显眼 | 6/10（未验证） |

> 说明：社区图（尤其 coop 服）也可能走 SourceMod 的 `PrintCenterText/PrintHintText`（同样吃 `TextMsg/HUD_PRINTCENTER` 或 `KeyHintText`），这属于服务器插件而非地图本身；我方地图不能依赖插件。

---

## 3. 对 metro / city 的可落地规格（本轮只出规格，不实施）

前置：R725 的首选 **A（每 4 s `say` 报剩余秒）+ B1（现有单信标分段变色）** 继续有效，作为"必达"底线；本轮新增的是**上屏通道升级包**。

### 方案 A：纯 VScript，**不改 VMF / BSP / NAV / 0x40 闸 / 打包闭包中除 `.nut` 外的一切**（首选）

**A1｜居中倒计时/短句：`ClientPrint`（新增，替代"只能聊天栏"）**

- 用 `ClientPrint(null, 4, text)`（4 = HUD_PRINTCENTER；也可 `DirectorScript.HUD_PRINTCENTER`，若 `DirectorScript` 不存在则直接写 4）。发给全体、零实体、零网络对象。
- 与 `say` 并列（双通道）：`say` 保底 + 居中白字抓眼；不需要改 `R661_MetroSay` 的既有调用。
- 节奏沿用 R725：`hold ≥ 4 → "12s left"`、`≥8 → "8s left"`、`≥12 → "4s left"`；另可加"复位冷却到点 ready"一句；文案保持 ASCII、单句 ≤ 40 字符（`ClientPrint` 单行、过长折行难看，VDC 明说格式粗糙、消失快）。
- 必须 `try { ... } catch (e) { }` 包裹并 `printl` 一条诊断（如 `[R726][METRO] clientprint_unavailable`），避免 2.2.4.3 上函数缺失/异常把状态机打断（与 R720 的 try/catch 惯例一致）。

**A2｜目标句/完成句：VScript 运行时生成 `env_instructor_hint`（可选，带图标，更"官方味"）**

- L4D2 VScript 有 `SpawnEntityFromTable(classname, table)`（`vscript_server.cpp:649-660, 1455` 注册）与 `DoEntFire(target, action, value, delay, activator, caller)`。
- 每次要弹提示时生成一个**唯一 targetname** 的 hint，例如：
  `SpawnEntityFromTable("env_instructor_hint", { targetname="metro_hint_1", hint_static="1", hint_icon_onscreen="icon_info", hint_icon_offscreen="icon_info", hint_color="255 255 255", hint_caption="[METRO] Hold B2 relay zone: 16s", hint_timeout="4", hint_display_limit="0", hint_auto_start="0", hint_allow_nodraw_target="1", hint_nooffscreen="0", hint_forcecaption="1", hint_instance_type="2" })`
  然后**对每名存活幸存者**（或 `activator=null` 走 userid=0 全体，二选一走探针定论）`DoEntFire("metro_hint_1", "ShowHint", "", 0, player, null)`；超时后 `EndHint` + `Kill`（或 `hint_timeout` 自理 + 0.5 s 后 Kill）。
- 适用：入区句、完成句、复位句这类"一句话目标"（不需要刷新数字）；**不要用 instructor 做每秒/每 4 s 倒计时**——同一时刻只显示 1 条（src-ents 注 + lesson priority），且事件/lesson 更新有额外复杂度。

**A 的风险**：均未实机；`SpawnEntityFromTable` 运行时生成 hint 的图标预载/客户端同步未知；`ClientPrint` 的 `destination` 常量与 `scr_centertime` 取值未实测；中文 caption/caption 是否支持 UTF-8 未知（先 ASCII）。

### 方案 B：需要 VMF 实体时的最小改动（仅当 A 探针失败才用）

- 在 metro 机关实体段（`metro.mjs` 约 2917-3000 行区，`stats.metroMechanicHoldout` 附近）或 city 对应段，新增 **1 个点实体**（无 brush → 不影响几何/NAV/0x40 盒表）：
  ```
  "classname" "env_instructor_hint"
  "targetname" "metro_mech_hint"
  "hint_static" "1"
  "hint_icon_onscreen" "icon_info"
  "hint_icon_offscreen" "icon_info"
  "hint_color" "255 255 255"
  "hint_caption" "[METRO] Hold B2 relay zone for 16s"
  "hint_timeout" "0"
  "hint_display_limit" "0"
  "hint_auto_start" "0"
  "hint_allow_nodraw_target" "1"
  "hint_nooffscreen" "0"
  "hint_forcecaption" "1"
  "hint_instance_type" "2"
  ```
  VScript 侧：`for p in 存活幸存者: DoEntFire("metro_mech_hint", "ShowHint", "", 0, p, null)`；完成时 `EndHint`。**注意**：`env_instructor_hint` 没有任何"改字"输入（FGD 输入只有 `ShowHint/EndHint`，`env_instructor_hint.cpp:44-45`）→ 该静态实体只能承载**一条固定文案**；要换句只能再放一个实体，或运行时 `SpawnEntityFromTable`（A2）或 `AddOutput hint_caption …`（未验证，列为探针项）。
- 若要做"世界锚点"提示（指向 B2 闸机位置而不是 HUD 固定位）：`info_target_instructor_hint`（`base.fgd:7092-7094`）+ `hint_target` + `hint_static "0"`（官方 `water_current` 用法，`hint_forcecaption "1"`）。
- 代价：改生成器 → 重生成 VMF → **必须重编译该图并重打包**（点实体不重烘 NAV，但属于整轮构建）；建议**绑定到下一轮全量重编**，不要为它单独开重编。

### 方案选择建议

| 目标 | 首选 | 备选 |
|---|---|---|
| 16 s 守点倒计时（12/8/4 s） | **A1 `ClientPrint(null,4,...)` + R725 的 `say` 双通道** | 仅 `say`（R725 原案） |
| 目标句/进入/完成/复位一句话 | A2 运行时生成 `env_instructor_hint`（`icon_info`、`hint_static=1`） | B：VMF 放 1-2 个静态 hint 实体 |
| 指向世界的教学提示（如"打这里"） | B：`info_target_instructor_hint` + `hint_target`（`hint_static=0`） | 无（A 做不了世界锚点） |
| 保留旧聊天栏文案 | 不改（四图 `*Say` 原样保留） | — |

### 伪代码（草案，带中文注释，未落地）

```squirrel
// ===== R726 草案：metro/city 通用「居中上屏」helper（仅示意，本轮不写进 repo）=====
// 居中白字（HUD_PRINTCENTER=4）；失败时静默并只打一次诊断，绝不打断守点状态机
R726_CP_OK <- true;
function R726_CenterSay(text)
{
	if (!R726_CP_OK) return;
	try { ClientPrint(null, 4, text); }   // null=全体；4=DirectorScript.HUD_PRINTCENTER
	catch (e) { R726_CP_OK = false; printl("[R726][WARN] clientprint_unavailable"); }
}

// 生成一条 instructor hint（icon_info + HUD 固定位），对每名存活幸存者各发一次 ShowHint
// 返回唯一 targetname，供 EndHint/Kill 使用
R726_HINT_SEQ <- 0;
function R726_ShowHint(hintText, timeoutSec)
{
	R726_HINT_SEQ++;
	local nm = "metro_hint_" + R726_HINT_SEQ.tostring();
	local h = null;
	try
	{
		h = SpawnEntityFromTable("env_instructor_hint", {
			targetname = nm, hint_static = "1",
			hint_icon_onscreen = "icon_info", hint_icon_offscreen = "icon_info",
			hint_color = "255 255 255", hint_caption = hintText,
			hint_timeout = timeoutSec.tostring(), hint_display_limit = "0",
			hint_auto_start = "0", hint_allow_nodraw_target = "1",
			hint_nooffscreen = "0", hint_forcecaption = "1", hint_instance_type = "2"
		});
	}
	catch (e) { printl("[R726][WARN] hint_spawn_failed"); return null; }
	if (h == null) return null;
	// 多人 coop：逐个幸存者发（ShowHint 的 activator 决定 userid；未验证 userid=0 全体是否仍成立）
	local p = null;
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		if (!R720_IsLiveSurvivor(p)) continue;
		DoEntFire(nm, "ShowHint", "", 0, p, null);
	}
	// 超时后收尾，防止 hint 残留
	DoEntFire(nm, "EndHint", "", timeoutSec + 0.1, null, null);
	DoEntFire(nm, "Kill", "", timeoutSec + 0.6, null, null);
	return nm;
}
```

---

## 4. 风险、限制与未验证项（全部需下一轮探针定论）

| # | 项 | 现状/依据 | 风险等级 | 缓解 |
|---|---|---|---|---|
| 1 | `ClientPrint` 在 2.2.4.3 是否真能用、居中字外观/时长 | 仅 VDC 文档 + `Script_ClientPrint` 字符串；未实机 | 高 | 探针 P1；失败直接退回 `say`（零成本） |
| 2 | `hint_caption` 100 字符上限 | VDC `env_instructor_hint` 页写明 | 中 | 文案控制 ≤ 60 字符；探针 P3 |
| 3 | 同一时刻只显示一条 instructor hint | src-ents 注 + lesson 设计（priority/instance_type）；官方地图也是"一条一条弹" | 中 | 倒计时不用 instructor（用 ClientPrint）；只给"一句话目标"用 |
| 4 | 客户端会累计显示次数（`save/game_instructor_counts.txt`） | VDC `info_game_event_proxy` 页 + `c_gameinstructor.cpp` 里 `WriteSaveData` / `MarkDisplayed` | 中 | `hint_display_limit "0"`（无限），探针 P3 验证重进图仍显示 |
| 5 | `hint_auto_start` 缺失时的实际默认 | FGD 默认 1，但运行时由 KeyValues 决定；我们 VMF/VScript 都显式写 `"0"` | 低 | 显式写 0 |
| 6 | 多人 coop 可见性 | 源码 `userid>0` 只给该玩家、`userid=0` 全体（`c_baselesson.cpp:1473-1478`）；需实机确认 2.2.4.3 仍如此 | 中 | 逐个幸存者 ShowHint（伪代码已按此写）；探针 P2 同时测 userid=0 路径 |
| 7 | 运行时 `SpawnEntityFromTable` 生成 hint 是否可见（图标未 precache / 同步问题） | 未实机 | 中 | 探针 P2；失败改方案 B（VMF 静态实体，地图加载时已 precache） |
| 8 | 中文/UTF-8 文案 | say 走控制台已约定 ASCII；hint_caption / ClientPrint 的编码未验证（社区图里的中文提示可能是官方本地化 token 或自带 language 文件） | 中 | 先 ASCII；中文列探针 P2 子项 |
| 9 | 客户端开关：`cl_showtextmsg=0` 吞 ClientPrint；`gameinstructor_enable=0` / `sv_gameinstructor_disable=1` 禁 instructor | `hud_chat.cpp:146-147`、`c_gameinstructor.cpp:50,87,210-211` | 低-中 | 双通道（say 永远兜底）；探针 P0 记录默认值 |
| 10 | `ClientPrint` 单行太长/换行丑陋 | VDC："formatting is almost unreadable" | 低 | 短句 ≤ 30-40 字符、不含换行 |
| 11 | VScript 异常打断状态机 | `ClientPrint`/`SpawnEntityFromTable` 若不存在会抛错 | 中 | try/catch + 一次性诊断日志（伪代码已写） |
| 12 | 0x40 安全闸 / NAV / 打包闭包 | 方案 A 只改 `.nut`（需同步进各图 `.assets` 并重打 VPK，R725 已列）；方案 B 新增 1 个点实体不改几何 | 低 | 沿用现有打包/审计流程 |
| 13 | 源码快照时效 | `l4d2_src` 早于 2.2.4.3；关键符号已用当前 DLL 字符串复核（`CEnvInstructorHint`、`InputShowHint/InputEndHint`、`hint_caption/hint_static/hint_icon_onscreen`、`instructor_lessons.txt`、`gameinstructor_*`、`Script_ClientPrint`、`CCenterPrint`、`TextMsg`、`cl_showtextmsg`、`Scroll...`） | 低 | 结论以"符号仍在"为前提；实机探针兜底 |

---

## 5. 只读实机验证探针建议（**本轮不实施**，供下一轮排期；全程不改 repo）

> 纪律：先读 `console.log` 确认无报错再键控；测试 fixture 放 `_r7xx_work\` 临时目录；不动 repo/autopilot/final_packages；不结束他人进程；实拍取景禁用 `setpos`。

**P0（前置取值，1 分钟）**：启动后控制台记录 `gameinstructor_enable`、`sv_gameinstructor_disable`、`cl_showtextmsg`、`scr_centertime`、`gameinstructor_verbose 1` 的默认值，写入日志。

**P1（ClientPrint 居中字）**：在地图临时加 `logic_script`（或复用现有 `*_mech_script` 的探针版本，放 `_r7xx_work`）执行：
`ClientPrint(null, 4, "R726 P1 NULL4"); ClientPrint(player, 4, "R726 P1 PLAYER4"); ClientPrint(null, 3, "R726 P1 TALK3");` 以及 `say`。
- 通过判据：① `NULL4`/`PLAYER4` 在屏幕上方居中出白字，肉眼可读、持续时间 ≥2 s；② console 无 Squirrel 报错；③ `TALK3` 仅聊天栏；④ 记录实际位置/字号（截图 1 张即可）。

**P2（env_instructor_hint 参数矩阵）**：用**临时测试 VMF**（1 个地图/或使用现有测试图副本）放 4 个 `env_instructor_hint`：
- H1: `hint_static=1`, `icon_info`, caption 明文 ASCII, `hint_auto_start=0`, `hint_display_limit=0`, `hint_timeout=5`, `hint_name=h1` → `ShowHint` activator=玩家本人；
- H2: 同 H1 但 `ShowHint` activator=null（测 userid=0 全体路径）；
- H3: `hint_static=0` + `hint_target`→`info_target_instructor_hint`（世界锚点）+ `hint_forcecaption=1`；
- H4: 同 H1 但**故意不设 hint_static/hint_target**（复现 R725 旧写法）→ 预期**不显示**（验证旧失败归因）；
- 另加 H5：`hint_caption` 填中文 `"[测试] 中文提示"`、H6：`hint_caption` >100 字符。
- 通过判据：H1 出现"图标+caption"且 5 s 后消失；H2 若能全体显示则记录（否则记"需逐个玩家发"）；H3 在目标点上方世界锚定；H4 不显示（证明旧失败原因）；记录 `gameinstructor_verbose 1` 的 `GAME INSTRUCTOR:` 行（显示/关闭原因）；H5/H6 只记录现象。
- 加测：H1 在**重进图第 2 次**是否仍能显示（验证 display_limit/计数持久化）。

**P3（VScript 运行时生成）**：在临时 `.nut` 里 `SpawnEntityFromTable("env_instructor_hint", {...})`（表同 A2）+ 逐个幸存者 `DoEntFire(name,"ShowHint","",0,p,null)`；再 `EndHint`/`Kill`。
- 通过判据：与 H1 同等可见；`EndHint` 后立即消失；`Kill` 后 console 无报错；连续弹 3 次不死机（验证"同一时刻只显示 1 条"的覆盖行为）。

**P4（可选，coop 2 人）**：P1 的 `ClientPrint(null,4,…)` 与 P2-H1（逐个发）在 2 人房间下双方都看到；记录是否有 userid 过滤副作用。

**P5（结论封档）**：若 P1/P2/P3 任一通过 → 把 R725 报告 §1.2/§1.3 的 C/D 行改写为本报告结论，并把 R725 §1.4 的"倒计时方案"升级为"`say` + ClientPrint 双通道 +（可选）instructor 目标句"；若全部失败 → R725 原案不动，只保留 `say` + B1。

---

## 6. 对 R725 报告需要修订的点（供主线采纳）

1. R725 §1.2(2)/(3) 与 §1.3 方案 C/D 行：`env_instructor_hint` 不应再写"不经翻案不可用 / 没有图标资源"。应改为："**机制在 L4D2 2.2.4.3 可用（官方 c6m3_port/c13m2 在用；iconsheet 图标与 lessons 模板均在 pak 内）；旧实测失败最可能是缺 `hint_static`/`hint_target` 与 activator 用法不当；落地前需实机探针**"。
2. R725 §1.3 方案表应新增一行 **"F. VScript `ClientPrint(null,4,text)` 居中文字"**：纯 .nut、零实体、零 VMF、零 NAV 影响；单行白字、时长受 `scr_centertime`、受 `cl_showtextmsg` 管；未实机。
3. R725 §1.4 "首选 A + B1" 可升级为 "**A(`say`) + A1(`ClientPrint` 居中倒计时) + B1(信标分段) ，目标句可选 A2/B(instructor + icon_info)**"；B2（新增 env_sprite 灯带）仍为下一轮重编顺带项。
4. R725 §2（材质门禁）本轮未评估，保持原样。

---

## 7. 关键证据速查表（file:line）

**游戏安装（2.2.4.3）**
- `base.fgd:6965-7090` `env_instructor_hint`（全部 keyvalue + `ShowHint/EndHint`）；`:7092-7094` `info_target_instructor_hint`；`:2556-2590` `game_text`；`:2154-2162` `env_hudhint`；`:2597-2616` `point_message`。**无 `point_worldtext`**。
- `server.dll` 字符串：`CEnvInstructorHint`、`InputShowHint`、`InputEndHint`、`hint_caption/hint_static/hint_icon_onscreen`、`instructor_server_hint_create`、`instructor_server_hint_stop`、`scripts/instructor_lessons.txt`、`CGameText`、`game_text`、`CEnvHudHint`、`env_hudhint`、`Script_ClientPrint`、`Script_SpawnEntityFromTable`、`HudMsg`、`TextMsg`、`KeyHintText`；**无 point_worldtext/worldtext**（`evidence\dll_strings_scan.txt`）。
- `client.dll` 字符串：`C_GameInstructor`、`CGameInstructor::FireGameEvent`、`gameinstructor_enable`、`sv_gameinstructor_disable`、`scripts/instructor_lessons.txt`、`vgui/hud/iconsheet`、`InstructorTitle/InstructorButtons`、`CCenterPrint`、`CenterPrintText`、`cl_showtextmsg`、`MsgFunc_KeyHintText`。
- pak 资源：`scripts/instructor_lessons.txt`（base 306,812 B / update 344,240 B，"Serverside Hint" `:103-178`）；`scripts/mod_textures.txt`（`icon_info` L1033 等）；`scripts/hud_textures.txt`；`materials/vgui/hud/iconsheet` 被 `c_gameinstructor.cpp:28` precache。

**L4D2 源码（2020 快照）**
- `game\server\env_instructor_hint.cpp:17, 21-42, 44-45, 50-53, 68-88, 93-139, 143-154`。
- `game\client\c_baselesson.cpp:1406-1442, 1471-1490, 2364-2366, 520`。
- `game\client\c_gameinstructor.cpp:27-28, 50, 87, 210-211, 1459-1481`。
- `game\server\maprules.cpp:291, 345-373`；`game\server\util.cpp:1095-1129`（`:1110` `"HudMsg"`）。
- `game\client\hud_chat.cpp:21-23, 108-172`（`:146-147` `cl_showtextmsg`；`:151-154` HUD_PRINTCENTER）；`game\shared\shareddefs.h:124-128`（HUD_PRINTCENTER=4）。
- `game\client\vgui_centerstringpanel.cpp:25-27, 119, 150-164, 240-246, 301-305`。
- `game\client\hud.cpp:1111-1126, 1195-1205`；`game\client\terror\hud\locator.cpp:574-577, 1123-1155, 1187`。
- `game\server\vscript_server.cpp:649-660, 1020, 1455, 1466`（`SpawnEntityFromTable`、`Say` 注册；`ClientPrint` 不在该快照内，由当前 DLL 字符串 + VDC 补证）。

**项目仓库**
- `tool\make_maze_alone.py:2222-2252`（旧 HUD 实测结论 + 现行 `say` 目标提示）。
- `tool\vscripts\metro_gameplay.nut:41-44, 377, 404, 431, 458`；`city_gameplay.nut:41-43, 440, 467, 494, 521`（现行 `*Say` 通道）。
- `_r706_study\tools\evidence\official_hint_blocks.txt`（官方 hint KV 原文）。

---

## 8. 置信度与局限

| 结论 | 信心 |
|---|---|
| `game_text` 在 L4D2 必然不上屏（HudMsg 无客户端 hook） | **9.5/10**（源码链路闭合 + 旧实机实测 + 官方 0 使用 + VDC ShowMessage 不工作） |
| `point_worldtext` 在 L4D2 不存在 | **9/10** |
| `env_instructor_hint` 机制可用、图标/lessons/模板齐全、官方在用 | **9/10**（官方现网地图 + 当前 DLL 字符串 + pak 文本） |
| 旧失败"就是" `hint_static/hint_target` 缺失导致 | **7.5/10**（推理链强但无法复原当年 VMF/日志，只能列为首要嫌疑） |
| `env_instructor_hint` 在 metro/city 落地后在实机一定出字 | **7/10**（未实机；需 P2/P3 探针） |
| `ClientPrint(null,4,text)` 在 2.2.4.3 可用 | **7.5/10**（VDC 文档 + `Script_ClientPrint` 符号；未实机） |
| 社区视频"ⓘ 提示"归属 instructor、教学提示归属官方 lessons | **8/10**（外观与资源吻合；不能 100% 排插件） |
| 方案 A/B 的改动面与风险判断 | **8/10**（基于代码现状与 R725 既有结论） |

**综合信心指数：8.5/10。**

### 局限（如实转述）
1. 本轮**未启动游戏、未跑任何探针**；所有"上屏表现"均为源码/资源/文档推断。
2. `l4d2_src` 是早于 2.2.4.3 的源码快照：`ClientPrint` 的 VScript 绑定不在快照里（当前 DLL 有 `Script_ClientPrint` 字符串）；`instructor_lessons.txt` 与 `mod_textures.txt` 是从本机 `pak01_dir.vpk` 现场提取的（`update` 覆盖 `base`），与游戏版本一致。
3. 旧测试（`make_maze_alone.py:2225-2237`）未保存 VMF 片段/console 日志，**失败原因只能推断**（首要嫌疑：`hint_static/hint_target` 缺失）。
4. `locator.cpp` 的图标绘制、`HudIcons` 名字解析已核对，但"`icon_tip` 等图标在 instructor 里是否和 `icon_info` 一样可见"未实机确认（名字都在 `mod_textures.txt` 里，理论同源同表）。
5. 未检索 `_r703_watch`、未重跑 R706 视频；社区画面归属结论仅基于 R706 p4d 笔记的文字描述。
6. 本轮仅在 `D:\L4D2_Work\_r726_study\` 写入：`study.md`、`sources.json`、`evidence\`（官方资源提取 + DLL 字符串扫描 + 图标清单）、3 个只读 probe 脚本（`probe_vpk_instructor.mjs`、`probe_extract_instructor.mjs`、`probe_icon_entries.mjs`、`probe_hud_textures.mjs`）。
