# R727 学习记录：把 R726「instructor hint / ClientPrint」报告按 2020 源码快照 + 本机现网二进制逐条复核

- 轮次：R727（只读学习线；**未启动游戏、未编译、未改 repo / autopilot / _r703_watch**）
- 时间：2027-01-01（UTC+8）
- 输入：`D:\L4D2_Work\repo\reports\r726_study_instructor_hint_clientprint_flip.md`、`D:\L4D2_Work\_r726_study\`（仅只读引用其 evidence）、
  源码快照 `D:\L4D2_Work\l4d2_src\l4d2_src-main`（下文 `S:\` 即此目录）、本机安装版只读字符串扫描（见 `evidence\binary_scan.txt`）
- 产出目录：`D:\L4D2_Work\_r727_study\`（study.md / sources.json / evidence\binary_scan.txt）

> 证据强度约定：**A=源码+二进制双边核实**；**B=单边源码核实**；**C=推断/待实机**。每条结论后附信心（0-10）。
> 重要前提：源码快照是 **2020 泄漏的 L4D2 代码**，现网是 **2026-11-25 的 client.dll / server.dll**；二者可能已有差异，凡只靠快照的结论都需实机再确认一次。

---

## 0. 一句话结论

1. **R726 判 `game_text` 死刑的核心论据是错的**：L4D2 的 client.dll **确实编译并注册了 `CHudMessage`，并且 hook 了 `HudMsg` / `HudText` / `GameTitle`**（源码、vpc、现网 client.dll 字符串三方一致）。所以「HudMsg 没有接收方」不成立。
   但 **R725 实机仍不出字**，本轮只读无法定因；给出一个可验证的候选原因（`hud.cpp:452` 字体 `CenterPrintText` 可能取不到）与一次性的实机复测清单。信心：**机制存在 8/10；实机为何不显 4/10（未证实）**。
2. **`ShowMessage` 走的不是 `HudMsg`，而是 `HudText`**（`vscript_server.cpp:1443` → `UTIL_ShowMessageAll` → `UTIL_ShowMessage` → usermessage `"HudText"`），客户端 `MsgFunc_HudText` → `MessageAdd(name)` → 查 `titles.txt` 表项；L4D2 可读到的那份 `scripts/titles.txt` 里 0 条 textmessage 条目 → **仍是死路，但原因不是"没人接"，而是"没有表项"**。信心 8/10。
3. **`env_instructor_hint` 的两个「新能力」**（此前 R726 未写）：
   - **不同 `hint_name` 可以同时显示多条**（默认 `hint_instance_type=2` 只在**同名**时替换；`priority=0` 是 NoPriority，不互相顶）；静态图标在准星下方**竖排堆叠**，上限 10 槽。
   - **同一 `hint_name` 反复 `ShowHint` = 原地替换/刷新**（新机会 `TakePlaceOf` 旧机会，继承 locator handle 与起始时间 → 文案当帧更新、不重新入场）→ 可做「带图标的动态倒计时/进度文案」。信心：代码 8/10，实机表现 6/10。
4. **`env_hudhint` / `KeyHintText` 已由源码定性为不可用**：`CHudHintKeyDisplay::SetHintText` 第一句就是 `g_pVGuiLocalize->Find(text)`，明文 → 返回 NULL → 面板隐藏；必须传本地化 token。信心 9/10。
5. **`hint_caption` 的两个坑**：① 传空字符串会踩**未初始化栈缓冲 UB**（`SetCaptionText`+`UTIL_ReplaceKeyBindings` 早退）；② `hint_color` 默认全 0（黑字+黑描边=看不见），必须显式设置；且 `hint_shakeoption=3` 会撞上 `LOCATOR_ICON_FX_STATIC(0x100)` 位。信心 8/10。
6. 快照内 **无 `ClientPrint` 的 VScript 绑定**（`vscript_server.cpp` 全文 0 命中），现网 `server.dll` 有 `Script_ClientPrint`/`ClientPrint` 字符串（各 1/2 次）→ R726「2020 没、现网有」维持。信心 8/10。

---

## 1. R726 结论逐条复核表

| # | R726 的说法 | 本轮复核 | 依据 | 信心 |
|---|---|---|---|---|
| 1.1 | 快照内 VScript 无 `ClientPrint` 绑定 | ✔ 成立（`vscript_server.cpp` 对 `ClientPrint` 0 命中） | S:\game\server\vscript_server.cpp（全文 grep） | 9 |
| 1.2 | `ShowMessage` = `UTIL_HudMessageAll` 走 `HudMsg`，无人接 → 死路 | ✘ **机制写错，结论仍对**：`ShowMessage`→`UTIL_ShowMessageAll`→`"HudText"`；接收方 `CHudMessage::MsgFunc_HudText`→`MessageAdd`→`TextMessageGet(name)`，L4D2 可读 `titles.txt` 无条目 | S:\game\server\vscript_server.cpp:1443；S:\game\server\util.cpp 的 `UTIL_ShowMessage`（`UserMessageBegin(..., "HudText")`）；S:\game\client\message.cpp:771-776、:717-731；S:\...\pak01_dir\scripts\titles.txt（grep 0 条） | 8 |
| 1.3 | L4D2 客户端「从不 hook HudMsg、没有接收方」→ `game_text` 永久死路 | ✘ **不成立**：`client_left4dead2.vpc` 包含 `client_base.vpc`，后者编入 `message.cpp`；`CHudMessage` 由 `DECLARE_HUDELEMENT` 全量创建并 `HOOK_HUD_MESSAGE(HudMsg)`；现网 client.dll 里能找到 message.cpp 的整块字符串表 | S:\game\client\client_left4dead2.vpc:11；client_base.vpc:307；message.cpp:169-172、206-210；hud.cpp:377-396；cdll_client_int.cpp:1333；client.dll strings（evidence\binary_scan.txt [1]） | 8 |
| 1.4 | （R725 实机）`game_text` 两种触发都不上屏 | ✔ 现象仍记录在案；本轮**只读无法定因**，给出候选原因 H1（字体）+ 复测清单（§5） | R725 报告 + S:\game\client\hud.cpp:452、message.cpp:446/496/518 | 现象 9；原因 4 |
| 1.5 | 「同一时刻只能挂 1 条 instructor hint」 | ✘ **需修正**：默认 `FIXED_REPLACE(2)` 仅**同名**替换（`c_gameinstructor.cpp:1116-1147`，`fixed_instances_max` 默认 1，`c_baselesson.cpp:302`）；不同名共存；静态图标竖排堆叠（locator.cpp:952,1478）；优先级 0=NoPriority 不互斥（c_baselesson.cpp:23,123-125；c_gameinstructor.cpp:482） | 同左 | 8 |
| 1.6 | 建议每条 hint 用「唯一 hint_name」 | ⚠ **可简化**：同名重复 `ShowHint` 会走 `TakePlaceOf` 原地替换（新文案当帧生效、继承 locator 与起始时间），更省 locator 槽；唯一名只适合"同时要多条"的场景 | c_gameinstructor.cpp:1116-1147；c_baselesson.cpp:756-777（`CIconLesson::TakePlaceOf`） | 代码 8 / 实机 6 |
| 1.7 | `hint_static` = flags bit 8 → 静态屏上（本地玩家）图标 | ✔ 成立，且补全机制：lesson 模板 `flags has bit 8` 分支把 `icon_target` 设为 `player local_player`；客户端 `UpdateLocatorTarget` 见 `icon_target==local player` 才 `AddIconEffects(LOCATOR_ICON_FX_STATIC)` | instructor_lessons.txt（R726 evidence 103-167 行）；c_baselesson.cpp:864-872；locator.cpp:1384,1408 | 9 |
| 1.8 | `hint_display_limit>0` 会被"学会"后永久不再显示 | ✔ 成立：`IsLearned()` 当 `m_iDisplayLimit>0 && count>=limit`；计数持久化到 `save/game_instructor_counts.txt` | c_baselesson.cpp:166-175,271-279；c_gameinstructor.cpp:816-821,1000-1017,1441 | 8 |
| 1.9 | 空 `hint_target` / 目标无效 → 画面不显示 | ✔ 成立且有更硬的停点：`CIconLesson::Start()` 里 `icon_target` 为空/无效/`EF_NODRAW` 未允许 → `CloseOpportunity(...)` 整条机会被关 | c_baselesson.cpp:449-477,553-569 | 8 |
| 1.10 | `env_hudhint` 需要本地化文件 | ✔ **升级为源码确证**：`g_pVGuiLocalize->Find(text)` 为 NULL 直接 `return false` → 面板 `KeyHintMessageHide`；另 `CHudHintDisplay(MsgFunc_HintText)` 同样是 token + `%var%` 解析 | hud_hintdisplay.cpp:63,85,258,293-297,448-468,743-770 | 9 |
| 1.11 | `scr_centertime` 默认 5s（PC） | ✔（源码 `#if` 两支：5 / 2，PC 取 5）；顺带：中心字用的字体是 `Default`（与 `CHudMessage` 用 `CenterPrintText` 不同！） | vgui_centerstringpanel.cpp:25-27,119,128-130 | 8 |

---

## 2. 本轮新发现（R726 未覆盖）

### 2.1 `env_instructor_hint` KeyValue/输入完整清单与默认值（A）
`S:\game\server\env_instructor_hint.cpp:21-42` 的 22 个 keyfield（R726 报告提到 15 个，未提到的 7 个是：`hint_replace_key`、`hint_icon_offset`、`hint_pulseoption`、`hint_alphaoption`、`hint_shakeoption`、`hint_binding`、`hint_suppress_rest`）：

| KeyValue | 类型 | 备注 |
|---|---|---|
| `hint_replace_key` | string | 实体里存了但 **ShowHint 发事件时没用到**（未见事件字段）→ 无实际作用 |
| `hint_pulseoption` / `hint_alphaoption` / `hint_shakeoption` | char 0..N | 位运算 `0x1<<(n-1)`、`0x8<<(n-1)`、`0x40<<(n-1)`（:106-108）。**shakeoption=3 ⇒ 0x100 ⇒ 撞 `LOCATOR_ICON_FX_STATIC`**（:50-53）。建议保持 0 |
| `hint_static` | bool | → 0x100 位（:109） |
| `hint_suppress_rest` | bool | → 客户端 `LOCATOR_ICON_FX_DONT_REST`（取消"先在屏幕中央停一下再飞过去"的入场，c_baselesson.cpp:506-518） |
| `hint_auto_start` | bool | Spawn 时挂 VisibilityMonitor（range>0 用 range，否则 1000，:72-75）。**VScript 造 hint 必须保持 0**，否则会出现"玩家靠近自动弹"的意外 |
| `hint_name` | string | 空则回退 targetname（:111-114）；两者都空 → `hint_name=""`，客户端会建名为 "" 的 root。**务必显式给名** |
| `hint_instance_type` | int | **构造函数默认 2（FIXED_REPLACE）**，`hint_display_limit` 默认 0（:55-60）——即使 VMF/VScript 不写也是 2/0 |
| `hint_timeout` | int | 透传 `hint_timeout`（秒，客户端 `IsTimedOut`）。0=不超时 |
| `hint_color` | color32 | 事件里格式化成 **`"%.3d,%.3d,%.3d"`（逗号）**（:102）；默认 0 → 黑字黑描边看不见，**必须显式设色**（客户端 `SetCaptionColor` 按逗号解析，locator.cpp:237-255） |
| 其余 | | `hint_target/hint_display_limit/hint_icon_onscreen/offscreen/hint_caption/hint_icon_offset/hint_range/hint_nooffscreen/hint_forcecaption/hint_binding/hint_allow_nodraw_target`（与 R726 表一致） |

其他：`ShowHint` 是 **FIELD_STRING** 输入（值被忽略，:44）；**析构函数里自动 `EndHint`**（:62-66）——VScript 里 `hintEnt.Kill()` 就会连带发 `instructor_server_hint_stop`，不必手动先发 EndHint（发两次也无害：stop 事件按 `hint_name`+`hint_entindex` 匹配关子机会，c_baselesson.cpp:1433-1441 + 模板 close 段）。

`userid`：`activator` 是玩家 → 该玩家 userid；**不是玩家（或空 activator）→ 0 = 全客户端可见**（:116-117；客户端 :1474-1478 也只对 `userid>0` 过滤）。所以 `DoEntFire(..., null, null)` 反而等价于"所有人可见"。

### 2.2 客户端 lesson 全流程（B）——把 R726 的"黑盒"补成白盒
1. `CScriptedIconLesson::FireGameEvent`（c_baselesson.cpp:1444-1504）：收到 `instructor_server_hint_create` → 若没有名为 `hint_name` 的 root → `CreateServerHintRoot`，**从 `Serverside Hint` 模板逐变量拷贝**（:1406-1442，`LESSON_VARIABLE_FACTORY` 宏列 935-957 行）；随后只处理与自身同名的 event。
2. `ProcessOpenGameEvents`（:1506-1560）：跑模板 open 段元素（按其二分支：`flags has bit 8` → `icon_target=player local_player`；否则 `icon_target=entity hint_target`），全部满足 → `new CScriptedIconLesson(GetName(), ... , true /*open opportunity*/)` → `OpenOpportunity`（:1542-1556）。
3. `OpenOpportunity`（c_gameinstructor.cpp:1042-1147）：
   - 玩家死亡且 `can_open_when_dead` 未设 → 拒（模板没写此键 → 默认 0 → 死亡时 hint 不开）；
   - `SINGLE_OPEN(1)` 同名 → 拒；`FIXED_REPLACE(2)` 同名且已有 `fixed_instances_max`(=1) 条 → `pLesson->TakePlaceOf(旧)` + `CloseOpportunity(旧)`（:1116-1146）；
   - `MULTIPLE(0)` → 不替换；`SINGLE_ACTIVE(3)` → 不在此处处理（在 Update 里做全局单活）。
4. `Update`（:449-525）：`priority 0` 视为 NoPriority，`(pLesson->GetPriority() >= m_iCurrentPriority || NoPriority || locked)` 恒真 → 永不被优先级挡、也不抬 `iCurrentPriority`（:482,493）。**⇒ 多条同存互不排挤**。
5. `UpdateActiveLesson` → `CIconLesson::Start`（c_baselesson.cpp:449-528）：`icon_target` 有效 → `Locator_AddTarget()`（10 槽，locator.h:15；满了 → 关机会 "Too many targets in use!" :500-504）→ 设 `LOCATOR_ICON_FX_STATIC` 等 effect → `UpdateLocatorTarget` 写 caption/caption_color/icon 名 → 每帧刷新。
6. 关闭路径：`instructor_server_hint_stop` 匹配 `hint_name`+`hint_entindex`（模板 close 段）；`CloseOpportunity` → `MarkDisplayed` → `IncDisplayCount`（仅 `display_limit>0` 才会计数/落盘，:1441、1000-1017）。

### 2.3 屏幕位置/外观（A，供美术与可读性判断）
- 静态图标：`m_staticIconPosition = ScreenHeight()/6`（locator.cpp:952）→ 每帧从 `ScreenHeight()/2 + m_staticIconPosition` 开始（= 屏高 2/3 处，准星下方），**每条往下叠**：`+iconTall + iconTall/4`（:1478；多行再 +iconTall/4，:1481-1484）。`iconTall = ScreenWidth()*ICON_SIZE`。
- 版式：`iconWide + ICON_GAP + captionWide` 居中（:1440-1442），caption 在图标右侧、`CAPTION_FONT_HANDLE`、先画黑色阴影再画文字（:1569-1583）。
- 若 caption 宽 > `ScreenWidth()*locator_split_maxwide_percent` 且 `m_iShouldWrapStaticLocators>0`（locator.res 条件化）→ 按空格折两行（:1430-1438,1595-1610）。

### 2.4 caption 文本路径与三个坑（A）
`CLocatorTarget::SetCaptionText`（locator.cpp:199-235）：
- `pszParam`（模板 `caption_param`，本模板未用）为空 → `g_pVGuiLocalize->ConstructString(buf, sizeof(buf), pszText, NULL)`：走 **(const char*, KeyValues*) 重载**，`FindIndex` 查不到 token 时按"原样转 Unicode"返回（vgui2/src/localizedstringtable.cpp 的 `ConstructString` 重载，1025+ 行）→ **明文 caption 可用**。
- **坑①**：`pszParam` 非空时走 `ConstructString(..., g_pVGuiLocalize->Find(pszText), 1, ...)` → 明文 caption 的 `Find()` 返回 NULL → `ConstructString` 输出空（localizedstringtable.cpp 里 `if(!formatString)` 分支）→ 字全没了。**别用 caption_param**（除非 caption 以 `#` token 给出）。
- **坑②（UB）**：`wchar_t outbuf[256];` 未初始化；若 caption 是空串，`ConstructString(buf, ..., "", NULL)` 后 `UTIL_ReplaceKeyBindings(buf,...,outbuf,...)` 里 `if(!inbuf || !inbuf[0]) return;` 直接返回（cdll_util.cpp:795-798）→ 接着 `wcslen(outbuf)` 读未初始化栈（locator.cpp:231）→ 垃圾 caption 甚至崩。**绝不传空 hint_caption**（模板默认值 "No Caption Specified" 就是非空，因为引擎作者也回避了空串）。
- `%单词%` 会被 `UTIL_ReplaceKeyBindings` 当按键绑定替换（cdll_util.cpp:812-838，如 `%attack%`→`MOUSE1`，找不到 → `< not bound >`）→ **文案里别用 `%`**。
- 缓冲 256 wchar（含结尾）→ 代码层上限 **255 宽字符**（另：game event 字符串另有长度约束，未在快照内确认；VDC 的"~100 字"不是这段代码的限制，保守仍按 ≤100 字写）。

### 2.5 其它候选通道的源码定性（本轮新增）
| 通道 | 服务端出口 | 客户端接收 | 判定 | 信心 |
|---|---|---|---|---|
| `ShowMessage`（VScript） | `UTIL_ShowMessageAll` → usermessage **"HudText"** | `CHudMessage::MsgFunc_HudText` → `MessageAdd(name)` → `TextMessageGet(name)`（engine 表，来自 `scripts/titles.txt`） | ✘ 死路；L4D2 可读 `titles.txt` 0 条 textmessage（1097 行全是 `.res` 面板文本） | 8 |
| `game_text` → `HudMsg` | C++ `UTIL_HudMessage*`（util.cpp:1095-1147）；`game_text` 在 server.dll 有 CGameText | `CHudMessage::MsgFunc_HudMsg`（message.cpp:817-865）→ `TextMessageGet("__NETMESSAGE__k")` → engine 表（engine.dll 有 6 个 `__NETMESSAGE__`） | ⚠ **通道两头都在，但实机 R725 不出字**；候选原因 H1 见 §5 | 机制 8 / 结果 4 |
| `env_hudhint` → `KeyHintText` | envhudhint.cpp → `UserMessageBegin(filter,"KeyHintText")` | `CHudHintKeyDisplay::MsgFunc_KeyHintText` → `SetHintText` → `g_pVGuiLocalize->Find(text)`，NULL → 隐藏 | ✘ 要 loc token；且是"按键提示"风（右侧） | 9 |
| 脚本化 HUD：`HUDSetLayout/HUDPlace/HUDManageTimers/HUDReadTimer` | vscript_server.cpp:840-862,1499-1502 → `TheDirector->GetChallengeMode()->GetScriptHud()` | **快照内无客户端实现**（只有 server/terror/scripthud.*）；语义属 mutation/脚本化模式 HUD | ⚠ 不建议当主通道（不确定，风险高） | 3 |
| VScript `Say` | vscript_server.cpp:1020,1466 | 聊天栏 SayText2 | ✔ 可行（R726 A1 通道） | 8 |
| `ClientPrint`（现网 server.dll 有绑定名） | 不在 2020 快照；现网 `Script_ClientPrint`=1、`ClientPrint`=2 | TextMsg（`HUD_PRINTCENTER` → CCenterPrint，字体 `Default`，屏高 35%，`scr_centertime` 5s） | ✔ 按 R726 方案用；实机首次跑仍需看是否报参数错 | 7 |

---

## 3. 对 R726 方案的可执行细化（源码级参数表，全部标注"待实机"）

### 3.1 方案 A（instructor hint 静态，主通道）
生成（VScript，`SpawnEntityFromTable` 之后 `DoEntFire`）：

```
h = SpawnEntityFromTable("env_instructor_hint", {
    targetname            = "R_<唯一前缀>",      // 同时也当作 hint_name（hint_name 空时回退 targetname）
    hint_name             = "R_<唯一前缀>",      // 建议同名显式写
    hint_static           = 1,                    // 0x100 → 屏幕 2/3 高、准星下方居中（可多行堆叠）
    hint_instance_type    = 2,                    // 默认值即 2；同名 ShowHint 会"原地替换"
    hint_display_limit    = 0,                    // 必须 0（>0 会被"学会"并写 save/game_instructor_counts.txt）
    hint_auto_start       = 0,                    // 必须 0
    hint_timeout          = 0,                    // 0 = 不超时
    hint_caption          = "目的地：安全屋（保持推进）",  // 非空！≤100 字更稳；不要含 %
    hint_color            = "255 255 255",        // 必须显式设；建议 VMF 空格写法（逗号被服务端发出，键值解析未在快照内）
    hint_icon_onscreen    = "icon_info",          // 空/非法图标名 → 只是不画图标，caption 仍会画
    hint_pulseoption      = 0,
    hint_alphaoption      = 0,
    hint_shakeoption      = 0,                    // 千万别 3（撞 STATIC 位）
    hint_suppress_rest    = 0,                    // 0=保留入场动画；1=去掉"先在屏幕中央停一下再飞走"
    hint_target           = "",                   // 静态分支用不到（static 时图标目标是本地玩家）
    hint_replace_key      = "",                   // 服务端 ShowHint 未使用（死键）
})
```

- **开始**：`DoEntFire(hint_name, "ShowHint", "", 0, null, null)`（activator 为 null → userid 0 → 所有客户端可见）。
- **结束**：`hintEnt.Kill()` 即可（析构自动发 stop）；或 `DoEntFire(name,"EndHint","",0,null,null)`。
- **倒计时/刷新**：保持同一个 `hint_name`，每跳一次再 `DoEntFire(name,"ShowHint")` → 客户端同名 FIXED_REPLACE → 新子机会 `TakePlaceOf` 旧机会（文案当帧更新、不重新入场）。**前提实机确认**。
- **多条同存**：要同时显示 2 条 → 两个不同 `hint_name`（各自一个实体），静态会竖排堆叠；注意 10 槽上限。
- **玩家死亡**：`can_open_when_dead` 模板未设（0）→ 玩家死亡时新 hint 会被拒开；已有 hint 是否关？不确认，实机看。
- **VScript 造实体非空**：`SpawnEntityFromTable` → `ParseTable`（vscript_server.cpp:582-621）→ `KeyValueFromString/Int/Vector`；`FIELD_FLOAT` 走 `KeyValueFromInt`（:601-602，浮点在这里会被截断/转整），所以 **`hint_icon_offset` / `hint_range` 给整数 0 即可**；`hint_color` 给字符串；`hint_static`/`hint_auto_start` 给 0/1 整数（bool 走 int 也行 :607-608）。随后 `Precache(); DispatchSpawn(); Activate()`（:655-657）→ Spawn 里会检查 `m_bAutoStart`（0 → 不挂 monitor）。另外 `ScriptCreateEntityFromTable` 会调 `TheDirector->GetChallengeMode()->RecordScriptSpawnedEntity(pEntity)`（:643）——`m_pChallengeMode` 在 `game\server\terror\director.cpp:846` 由 `new CDirectorChallengeMode` 无条件创建（本轮已核实），所以战役模式下非空、无空指针风险。

### 3.2 方案 B（`say` / `ClientPrint`：聊天栏+居中字）
按 R726 不变（现网 `ClientPrint` 绑定存在，快照没有，参数/行为仍以实机为准）。

---

## 4. 与 R726 的差异清单（给主代理做裁定用）

1. **删掉** R726 的「L4D2 客户端从不 hook HudMsg / game_text 无接收方」这个论据（错）。
2. **改** `ShowMessage` 的机制描述：`HudText`≠`HudMsg`，死因是 titles 表无条目。
3. **改** "同一时刻只显示一条"：默认实例类型只按同名替换；不同名可并存；静态图标堆叠（10 槽）。
4. **加** 同名重复 ShowHint 的"原地刷新"用法（可能替代"每次唯一名"）。
5. **加** 三个坑：空 caption 的 UB、必须设色、shakeoption=3 撞 STATIC 位；外加"别用 caption_param"、"文案别含 %"。
6. **加** `hint_auto_start` / `hint_suppress_rest` / `hint_instance_type` 默认 2 等默认值。
7. **加** `env_hudhint` 的源码硬拒（`Find()` 为 NULL 就隐藏）。
8. **降级** `game_text` 从「9.5/10 永久死刑」改为「机制通路存在但 R725 实测失败，原因待查（H1）；不建议在没复测前投入」。

---

## 5. 未确认 / 待实机（诚实清单）

- **H1（game_text 不出字的候选原因，4/10）**：`CHudMessage` 绘制用的 `g_hFontTrebuchet24 = pScheme->GetFont("CenterPrintText", true)`（hud.cpp:452）；本轮可读到的 `left4dead2\pak01_dir\resource\clientscheme.res`（40,131 B，24 个字体）里**没有** `CenterPrintText`，全部 .res 与全部 .vpk 明文里也 grep 不到这个串（evidence [5]）。若运行时字体为 INVALID_FONT → `GetFontTall=0` → 字画不出来（与"centerprint 能显示、game_text 不显示"的现象吻合，因为 CCenterPrint 用 `Default` 字体）。**但该 clientscheme.res 可能是解包不全的版本**（它同样缺 InstructorTitle 等，而 .res 面板在用它），所以不能下结论。
- 若真要给 `game_text` 翻案，**只需一次只读实机探针**（不改 repo）：
  1) 控制台设 `developer 1` / 或 `-condebug`，开一张已放 `game_text`（`message="TEST"`, 颜色 255 255 255，effect 0，holdtime 5，fadein/out 0.5）的测试图，`trigger_multiple` 或 `ent_fire game_text Display` 由玩家触发；
  2) 看控制台有没有 `Font ... not found` / `CHudMessage` 相关警告；
  3) `gameinstructor_verbose 3` 对 instructor hint 也顺便验（见下）。
  4) 还可试着把 `hint_*` 之外最简单的对照 `say`/`ClientPrint` 同屏看。
- **待实机验 instructor hint 的三件事**：① 同名重复 ShowHint 是否真的原地刷新文案；② 不同名两条是否真的同时显示（静态堆叠）；③ L4D2 现网 `hint_color` 键值字符串用空格还是逗号、VScript spawn 传 `"255 255 255"` 是否被解析（快照缺 `KeyValueFromString` 的基类实现，查不到）。
- 快照↔现网差异：`msg` 级别命令如 `gameinstructor_verbose` 的值域、`ic` 之类新通道未核对。
- 由于只读、未跑游戏，**本轮任何"能被看到"的结论都仍是代码推理，不是实测**。

---

## 6. 引用（文件:行，均在 `D:\L4D2_Work\l4d2_src\l4d2_src-main\` 下，除注明者）

- `game\server\env_instructor_hint.cpp`：:17, :21-42, :44-45, :50-53, :55-60, :62-66, :68-76, :93-139, :102, :106-109, :111-117, :143-154
- `game\server\vscript_server.cpp`：:483-514 (DoEntFire), :582-621 (ParseTable), :639-660 (SpawnEntityFromTable), :840-862 (HUD*), :1020/:1466 (Say), :1443 (ShowMessage), :1499-1502 (HUD* 注册)
- `game\server\util.cpp`：`UTIL_ShowMessage`/`UTIL_ShowMessageAll`（"HudText"）、`UTIL_HudMessage*`（"HudMsg"）、`UTIL_ClientPrintFilter`
- `game\client\message.cpp`：:33-38, :99-101, :161, :169-172, :179, :206-210, :446/:496/:518, :597-601, :606+, :717-731, :771-776, :817-865
- `game\client\hud.cpp`：:102, :185, :377-396, :452, :836-859
- `game\client\cdll_client_int.cpp`：:1314-1345（:1333 `GetHud().Init()`）
- `game\client\client_left4dead2.vpc`：:11；`game\client\client_base.vpc`：:307
- `game\client\hud_element_helper.h/.cpp`：`DECLARE_HUDELEMENT` / `CreateAllElements`
- `game\client\c_baselesson.cpp`：:23, :123-125, :166-175, :271-291, :300-302, :449-528, :506-518, :531-544, :708-725, :756-777, :828-897（:864-872 STATIC）, :905-957, :1406-1442, :1444-1504, :1506-1560
- `game\client\c_gameinstructor.cpp`：:449-525（:461,:482,:493-498）, :816-821, :1000-1017, :1042-1147（:1062-1075 dead, :1092-1114 SINGLE_OPEN, :1116-1146 FIXED_REPLACE）, :1434-1441
- `game\client\terror\hud\locator.cpp`：:199-235, :237-255, :624-646, :935-1093（:952 起始位）, :1408-1486（:1478 堆叠）, :1555-1614
- `game\client\terror\hud\locator.h`：:15 (MAX_LOCATOR_TARGETS 10)
- `game\client\hud_hintdisplay.cpp`：:62-63, :85, :258, :293-297, :368-369, :389, :448-468, :743-770
- `game\client\vgui_centerstringpanel.cpp`：:25-27, :119, :128-130
- `game\client\cdll_util.cpp`：:795-838 (UTIL_ReplaceKeyBindings)
- `vgui2\src\localizedstringtable.cpp`：`ConstructString` 两个重载 / `FindIndex`（明文 token 回退路径）
- `vgui2\src\scheme.cpp`：:1447-1451（GetFont → 别名表）
- 快照外只读取证：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\...\client.dll / server.dll / engine.dll / pak01_dir\scripts\titles.txt / pak01_dir\resource\clientscheme.res`（详见 `evidence\binary_scan.txt`）
- R726 及其 evidence：`D:\L4D2_Work\repo\reports\r726_study_instructor_hint_clientprint_flip.md`、`D:\L4D2_Work\_r726_study\evidence\update__scripts_instructor_lessons.txt`（:103-178 "Serverside Hint" 模板）

---

## 7. 自评信心

| 项 | 信心 |
|---|---|
| §2.1 envinstructor_hint 清单/默认值/位运算 | 9/10（逐行读过） |
| §2.2/2.3/2.4 lesson→locator 流程（含 TakePlaceOf、堆叠、UB 坑） | 8.5/10（逐行读过，实机未验） |
| §1.3 CHudMessage 存在于现网 client.dll | 8/10（vpc+源码+二进制字符串三方，但未实机） |
| H1 字体缺失假说 | 4/10（快照外资源不全，不能证明） |
| 脚本化 HUD 不建议 | 3/10（快照缺客户端实现，纯保守） |
| 本轮未跑游戏 → "上屏效果"类结论 | 5～6/10 |

（总体自评 8/10：代码/二进制度量均给可复核路径；未实测的部分已单独标注。）
