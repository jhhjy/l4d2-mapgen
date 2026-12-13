# r523 legE_p0seq 零键控 nav 链注入报告（P0.2）

时间：2026-12-13 ｜ 范围：离线注入模块 + 门控判读 + 校验脚本；未启游戏、未编译、未碰 PID 37076 实例、原 VMF 只读。

## 〇、结论先行

1. 确定能过（源码直接证据 + 实机旁证）：
   - nav_generate：FCVAR_CHEAT，admin 门控，无 nav_edit 要求；r535 会话零拒绝完成生成并落盘（console.log L3145/L3149）。
   - nav_save：FCVAR_CHEAT，admin 门控，无 nav_edit；r517 v2 零拒绝落盘（console.log L676）。
   - psc 本体（point_servercommand）内部无 sv_cheats/admin 检查，engine->ServerCommand 入服务器命令缓冲（client.cpp:675-681）。
2. 未验证（不写成已通过）：
   - engine->ServerCommand 下发的 FCVAR_CHEAT 命令是否受 sv_cheats 闸门拦截属引擎层，本地源码不含；r535 会话启动参数未留证，sv_cheats 来源（命令行前置 vs 链内 sv_cheats 1）未隔离。
   - nav_analyze 未经 psc 实机跑过；源码门控要求 nav_edit=1，否则静默空转。
   - nav_edit 1 经 psc 置位实机未单独隔离验证。
3. 本链只挂：sv_cheats 1 → nav_generate → nav_edit 1 → nav_analyze → nav_save；nav_delete 门控死、不进链。

## 一、§1 门控判读（源码：D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\）

### 1.1 已确定（源码行号直接证据）

1. nav_generate —— nav_mesh.cpp:2466 注册 `static ConCommand nav_generate(... FCVAR_GAMEDLL | FCVAR_CHEAT)`；壳 CommandNavGenerate 2459-2465：先 `if (!UTIL_IsCommandIssuedByServerAdmin()) return;` 再 BeginGeneration，无 nav_edit 判断。完成后自动 Save（nav_generate.cpp:3896-3900 `if (Save()) Msg("Navigation map '%s' saved.\n")`）。
2. nav_analyze —— nav_mesh.cpp:2491 注册 FCVAR_GAMEDLL|FCVAR_CHEAT；壳 CommandNavAnalyze 2481-2490：admin 后 `if (nav_edit.GetBool()) TheNavMesh->BeginAnalysis();`，nav_edit=0 时不进分支，静默空转。
3. nav_save —— nav_mesh.cpp:2186 注册 FCVAR_GAMEDLL|FCVAR_CHEAT；壳 CommandNavSave 2171-2185：admin 门控后 TheNavMesh->Save()，无 nav_edit。
4. nav_edit —— nav_mesh.cpp:37 `ConVar nav_edit("nav_edit","0", FCVAR_GAMEDLL|FCVAR_CHEAT,...)`，开关 cvar 本身即 FCVAR_CHEAT。
5. nav_delete —— nav_mesh.cpp:1559 注册 FCVAR_GAMEDLL|FCVAR_CHEAT；壳 CommandNavDelete 1552-1558：`if (!UTIL_IsCommandIssuedByServerAdmin() || !nav_edit.GetBool()) return;`，双门控且依赖高亮区，不进链。
6. psc 本体 —— client.cpp:675-681 `CPointServerCommand::InputCommand`：`if (!inputdata.value.String()[0]) return; engine->ServerCommand(UTIL_VarArgs("%s\n", ...));`，函数体无 sv_cheats、无 admin 判断。
7. admin 判定 —— util.cpp:663-674 `UTIL_IsCommandIssuedByServerAdmin`：issuingPlayerIndex 为 0（服务器/rcon/控制台）或 1（监听宿主）通过，>1 或专用服带玩家拒绝。

### 1.2 未验证（本地源码不含引擎层，需实机 console.log 判据）

1. FCVAR_CHEAT 的 sv_cheats 拦截发生在引擎命令分发层，server 源码无对应字符串；r535 会话全日志 `Can't use cheat command` = 0、`Unknown command` = 0，但启动行未留证，不能据此宣称"psc 绕过 sv_cheats"。
2. nav_analyze 经 psc 实机：无日志证据（本批未跑 analyze）；源码只保证 nav_edit=1 时进 BeginAnalysis。
3. nav_edit 1 经 psc 置位：未单独隔离。
4. nav_generate 时长：r535 该图实测 20.9s（L3145），链上 180s 为占位，实机按日志校准。

## 二、基线核证（r535_navhook.vmf，不重建平行实验）

1. 编译：r535_vbsp.log 与 r535_navhook.log 均 error=0、leak=0；唯一 Warning 为既有 `Fell out of small block heap!`（与基线 c32 同源，非本次引入）。
2. 实体：id 9001 point_servercommand `navcmd`；id 9002 logic_timer `navhook_timer`（StartDisabled 0，RefireTime 25），OnTimer 原串 `sv_cheats 1; nav_generate; echo NAVHOOK_FIRED`（VMF L146192）。
3. 编译级保留：srctools 读 r535_navhook.bsp（440 实体），OnTimer 输出未被 vbsp 丢弃（Output OnTimer -> navcmd Command）。
4. 实机旁证（只读 console.log，未起新实例）：L1748 Host_NewGame r535_navhook；L2139/L3127/L7579 三次 `Generating Navigation Mesh...` 与 NAVHOOK_FIRED；L3145 `Generation complete! 20.9 seconds elapsed.`；L3149 `Navigation map '...r535_navhook.nav' saved.`（盘上 2,406,039 B，mtime 21:00:25）。全日志 cheat command 拒绝 0、Unknown command 0。
5. 基线 SHA256（未改）：84E95155E8F9B89F91797E7F1C203862B0DA7E30E93AFB0F3DB810E58D197D55。

## 三、注入产物（D:\L4D2_Work\_r523\legE_p0seq\）

链图（timer OnTimer 改接 r523_s1，首步即 Disable 防 25s 重触发）：

- s1：echo NAVSEQ_START → navhook_timer.Disable → sv_cheats 1 →(2s) s2
- s2：echo NAVGEN_START → nav_generate →(180s 占位) s3
- s3：echo NAVANALYZE_PRE → nav_edit 1 → echo NAVANALYZE_START → nav_analyze →(120s 占位) s4
- s4：echo NAVSAVE_START → nav_save →(10s) s5
- s5：echo NAVHOOK_FIRED → navhook_timer.Disable（双保险）

文件：
- r523_p0_seq2.vmf（新 VMF，SHA256 10539322020756D129AF9787490BAE73BB6399946806AC5870BF9432448EBC02）
- r523_p0_seq2.manifest.json（注入清单：每 relay 的 name/目标/命令/delay）
- tool\r523_p0seq_build.py（-In/-Out/-Manifest/--DryRun/--Apply/--Gap* 参数化，全中文注释）
- tool\r523_p0seq_verify.py（离线解析 entity lump，PASS/FAIL 退出码）

设计约束落实：每条命令单独一行 psc 输出，不拼分号长串，不撞控制台缓冲；白名单命令外不进链；时序累计 0→2→182→302→312s 严格递增。

## 四、校验结果（离线，未编译）

r523_p0seq_verify.py 退出码 0，PASS：注入实体齐全、注入实体无重名、OnTimer 改接成功、旧直连串不残留、relay 顺序与命令参数对齐 manifest、累计时序单调、navcmd 命令全在白名单、6 个 grep 标记齐全。

## 五、实机跑法（只写步骤，不执行）

1. 闸门：确认单实例，PID 37076 光档线不碰不杀。
2. 编译留待主代理决定：vbsp 编 r523_p0_seq2.vmf，BSP 放可用 maps 搜索路径（不动现有 maps）。
3. 启动行示例（-homedir 独立目录、-condebug 落 console.log；+sv_cheats 1 前置 +map 为 r517 实证有效路径）：
   left4dead2.exe -console -condebug -novid -homedir <dir> +sv_cheats 1 +map r523_p0_seq2
4. console.log 判据：
   - 通道活：NAVSEQ_START → NAVGEN_START → NAVANALYZE_PRE → NAVANALYZE_START → NAVSAVE_START → NAVHOOK_FIRED 依次出现。
   - nav_generate 成功：`Generating Navigation Mesh...` → `Generation complete! X seconds elapsed.` → `Navigation map '...r523_p0_seq2.nav' saved.`
   - analyze 生效：nav_edit 1 已在 s3；独立 analyze 日志特征需本次实机标定后回写本报告。
   - 判负：出现 `Can't use cheat command` / `Unknown command` 原文即拒，整段抄回。

## 六、失败回退

1. NAVSEQ_START 不出现：timer 未触发或 OnTimer 未接，回 r535_navhook.vmf 核对实体。
2. nav_generate 被拒：sv_cheats 未生效，检查启动行 +sv_cheats 1 是否前置 +map。
3. analyze 空转：确认链上 nav_edit 1 在（s3 已含），看日志有无 BeginAnalysis 痕迹。
4. 重复生成：timer 未 Disable（s1/s5 双保险），核对输入名 Disable（源码 logicentities.cpp:323）。
5. 链路整体不通：回退 r535 单条 nav_generate 基线，先单独验 psc 通道，再逐步加挂。

## 七、纪律留证

未启 left4dead2、未跑 vbsp/vrad、未删改原 VMF（基线哈希见二.5）、未建定时任务、PID 37076 未触碰；全部代码中文注释。
