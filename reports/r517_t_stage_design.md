# r517 T 阶段设计（仅设计，不执行）

> 依据：`reports\r517_phase_gate_roadmap.md` §3（行 135–158）；判据唯一来源 `reports\r517_criteria.json`（本设计不改判据）。
> **本文数字有效期：2026-12-13**（机位口径已被裁定 50/51 改为 36 点位 × 6 向 = 216 张/图；外观见 `reports\r517_cams_exec_design.md`）。
> 执行底座：**零键控**（裁定40/41），全程不出现「启动后人工打键 / 守屏 / 现场找点」。
> 本文件是施工图设计，不含任何实机执行动作。

---

## 0. 范围与总原则

- 目标：15 图全量回归，产出 `reports\r517_test_report.md`（roadmap 行 158）。
- 单实例：`并行上限.游戏实例=1`（criteria.json L98），整批串行编排，不抢第二实例（裁定39①，handoff L205）。
- 每图独立成段：单图失败只记失败、不阻塞整批；每图独立 `echo` 段；失败重试 ≤2（见 §5、§6）。
- 编译三件套调用：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe / vvis.exe / vrad.exe`（Test-Path 已核实存在）；vvis 单线程内存峰值高，崩溃即判该图 FAIL 单独重跑（roadmap 行 145）。

---

## 1. 零键控执行底座（先于一切图跑通）

### 1.1 实体三件套（沿用 `reports\r517_cams_exec_design.md` §3 与 `D:\L4D2_Work\_r517\reports\r517_p0_bypass_prep.md` §八 实证链）

- `point_servercommand`（targetname=`r517_srv`）：所有控制台命令的执行落点，输入 `Command <命令>`。
- `logic_auto`：`OnMapSpawn → r517_relay_main,Trigger,,<delay>,-1`，图载入即发，零键控。
- `logic_relay r517_relay_main`（及分段 relay）：`OnTrigger` 多条 output 自带 `delay` 字段串接，不靠 `+exec` 的 `wait`（已证实为 no-op，handoff L200；progress_report L137）。

### 1.2 output delay 串（工程占位秒数，判据只认顺序不认秒数）

```text
OnTrigger → r517_srv,Command,<环境命令>,<env_t>,-1        // 环境块：sv_cheats 1 / cl_drawhud 0 / mat_setvideomode 1280 720 1
OnTrigger → r517_srv,Command,<本图段首 echo>,<t0>,-1     // 切段起点标记
OnTrigger → r517_srv,Command,nav_generate,<t1>,-1       // 引擎内导航生成（FCVAR 待验，见 §7 前置第4条）
OnTrigger → r517_srv,Command,nav_analyze,<t2>,-1
OnTrigger → r517_srv,Command,nav_save,<t3>,-1
OnTrigger → r517_srv,Command,<本图段尾 echo>,<t4>,-1     // 切段终点标记
```

- 命令时序由 relay output delay 保证；**禁止**人工按键、禁止守屏等待、禁止 `SendKeys/SendInput`（裁定40 三通道失败结案，receipt v3 L1/L6；裁定41 废弃，ledger L7）。
- 切图：下一张图由外层编排器（PowerShell 驱动）在本段尾 echo 落盘后 `Start-Process +map <next>`，图间不靠引擎内 `changelevel` 自动连跳；每张图起图前由编排器写一行 `echo R517_MAP_<map>_BEGIN`、段尾写 `echo R517_MAP_<map>_END`。

### 1.3 console.log 切段存证（watcher）

- 独立 watcher 脚本按行尾增量读 `left4dead2\console.log`，以 `R517_MAP_<map>_BEGIN / END` 两对标记切段，每图一段落盘 `reports\logs\r517_<map>_console.txt`；段内必须能数到：环境块回显、`nav_generate/nav_analyze/nav_save` 回显、段尾 echo。
- 切段缺失、`Unknown command`、FCVAR/权限拒绝、无回显 → 该图判通道 FAIL，原文抄回，不盲改判据（cams_exec_design L94–L96）。

### 1.4 启动参数（每图一致）

`-console -condebug -novid -homedir <独立目录> +map <map>`；独立 `-homedir` 避免污染主目录（p0_bypass_run.json L7–L9）；不带第二实例。

---

## 2. 流水线（固定顺序，不许跳；每步：输入 / 处理 / 输出 / 判定闸门）

### 步1 vbsp
- 输入：本图 VMF（或已产出 BSP 的上游产物）；编译器 `…\bin\vbsp.exe`。
- 处理：世界几何体编译，生成带打包的 BSP。
- 输出：`left4dead2\maps\<map>.bsp` + vbsp 日志。
- 判定闸门 G1（编译清洁）：vbsp 输出 `0 error / 0 leak`，无 leak pointfile。
  - 判定脚本：无独立脚本，读 vbsp 日志尾部计数（待建 `tool\r517_build_log_audit.py` 时并入）。
  - 数据来源：`hard_gates_每图.vbsp`（criteria.json L20，`0 error / 0 leak`）。

### 步2 vvis
- 输入：步1 BSP；编译器 `…\bin\vvis.exe -fast`。
- 处理：可见性预处理；单线程，崩溃即该图 FAIL 单独重跑（roadmap 行 145）。
- 输出：优化后 BSP + vvis 日志。
- 判定闸门 G2（vvis 完成）：进程退出码 0、日志无 error；不另设阈值（roadmap 行 139 为 `-fast`）。
  - 数据来源：roadmap §3.1 行 139（非 criteria 数值门）。

### 步3 vrad
- 输入：步2 BSP；编译器 `…\bin\vrad.exe -fast -both`。
- 处理：光照烘焙。
- 输出：带光照 BSP + vrad 日志。
- 判定闸门 G3（vrad 完成）：退出码 0、日志无 error。
  - 数据来源：roadmap §3.1 行 139。

### 步4 nav_generate（引擎内，零键控链）
- 输入：步3 BSP 进图；relay 链发 `nav_generate → nav_analyze → nav_save`。
- 处理：完整生成（`nav_quicksave 0 + nav_generate 含 nav_analyze`），两遍对齐（DELTA=0、NAV/BSP 双侧哈希一致）。
- 输出：`.nav` 落盘 + console.log 段内回显。
- 判定闸门 G4（navgen 完整）：`must_analyzed=1`、两遍对齐、`nav_save` 防呆通过（areas>0 且 areas ≥ 保存前 areas − 本次选中数）。
  - 判定脚本：`tool\nav_count_areas.py`（Test-Path 已核实在位：`C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\nav_count_areas.py` 382 B，裁定33 P0.3 只读区数守卫；配同目录 `nav_parser.py` 9,484 B）。
  - 数据来源：`navgen.must_analyzed`（criteria.json L10）、`navgen.两遍对齐`（L11）、`navgen.nav_save_防呆`（L12）。

### 步5 读 console.log
- 输入：步4 切段 `reports\logs\r517_<map>_console.txt`。
- 处理：扫硬错（ERROR 计数、`Unknown command`、FCVAR 拒绝、崩溃栈）。
- 输出：清洁/污染结论 + 原文摘录。
- 判定闸门 G5（日志清洁）：无硬错才继续；污染即停该图、登记（roadmap 行 139「无报错才继续」）。
  - 数据来源：roadmap §3.1 行 139；通道口径同 p0_bypass_run.json L26–L31（Unknown=0、FCVAR 拒绝=0）。

### 步6 smoke（能进图、能换关）
- 输入：清洁段；零键控链发 `map <next>` 或由编排器起图。
- 处理：验证图可载入、无引擎错误弹窗、可换关到下一张。
- 输出：载入成功记录（`Map:` 行、无 Engine Error）。
- 判定闸门 G6（smoke 通过）：进程存活、无崩溃、换关/重起图成功（roadmap 行 139）。
  - 数据来源：roadmap §3.1 行 139；退出条件「0 崩溃、0 加载失败、0 换关失败」（roadmap 行 154）。

### 步7 走图（路径连通、不卡死）
- 输入：smoke 通过的图；零键控链按 NAV 主路径顺序触发校验点（或离线复算连通后由编排器比对）。
- 处理：主连通分量可达、无 soft-lock；逐区可达性离线复算。
- 输出：主连通率、可达区数、孤立区清单。
- 判定闸门 G7（主连通）：主连通率 ≥0.95（最大连通分量区数 / 总区数）。
  - 判定脚本：`tool\r494_nav_conn_audit.py`（✅ Test-Path 在位 7,868 B；criteria.json L16 口径点名此脚本）。
  - 数据来源：`hard_gates_每图.主连通率`（criteria.json L16，`>= 0.95`）。

### 步8 24 机位截图（两段式）
- 输入：`reports\r517_shotplan_<map>.json`（24 条离线预算，现仅 sample，待建）；图内已注入 24 个 `point_viewcontrol`（`pvc_D1_01`…`pvc_D6_04`，FOV 75，无 setpos）。
- 处理：quick8=[1,2,3,4,9,10,17,18] 快筛 → 拼 8 格速览 → 判读线确认无整图黑/废 → rest16 补拍；Enable→等2帧→截图→Disable（cams_exec_design §3.3）。
- 输出：24 张 PNG + 6×4 contact sheet + `r517_read_<map>.md`（3–5 条归因）。
- 判定闸门 G8（机位合格）：24 格不减、无重复（夹角<5° 且距<64 u）、≥8 格带高差（俯>15°/仰>10°）、无黑图。
  - 判定脚本：`tool\r518_cams_dupcheck.py`（✅ 在位 14,927 B；criteria.json 观察套件.机位 L64 口径）；L1 平面图 `tool\r518_floorplan.py`（✅ 在位 40,042 B）；离线预算 `tool\r518_cams.py`（✅ 在位 28,666 B）、机位执行 `tool\r518_cams_exec.py`（✅ 在位 18,443 B）。八件均在 `C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\`。
  - 数据来源：`观察套件.每图`（criteria.json L61，24 机位）、`观察套件.机位`（L64，重复/高差口径）、`观察套件.拼版自检`（L66）。

### 步9 全量回归 15 图
- 输入：前 8 步逐图产物汇总；15 图清单见 `reports\r517_nav_inventory_15.md` L22–L25。
- 处理：逐图重复步1–8，汇总每图一行进 `r517_test_report.md`。
- 输出：`reports\r517_test_report.md`（每图一行：编译日志摘要、NAV 连通、闸门判定、截图索引）。
- 判定闸门 G9（整批收口）：对齐 §4 退出条件。

---

## 3. 闸门总表（脚本存在性已 Test-Path 核实）

| 闸门 | 判定脚本（点名） | Test-Path 实测 | 数据来源（criteria.json 键） | 阈值/口径 |
|---|---|---|---|---|
| G1 vbsp 清洁 | （并入待建 build_log_audit） | 待建 | `hard_gates_每图.vbsp`（L20） | 0 error / 0 leak |
| G2 vvis 完成 | 日志退出码核查 | 随驱动脚本 | roadmap 行 139 | 退出码 0、无 error |
| G3 vrad 完成 | 日志退出码核查 | 随驱动脚本 | roadmap 行 139 | 退出码 0、无 error |
| G4 navgen 完整 | `tool\nav_count_areas.py` | ✅ 在位 382 B（配 `nav_parser.py` 9,484 B） | `navgen.must_analyzed`（L10）/`两遍对齐`（L11）/`nav_save_防呆`（L12） | analyzed=1、DELTA=0、防呆通过 |
| G5 日志清洁 | watcher 切段 + 硬错扫描 | 待建（watcher 随底座） | roadmap 行 139；p0_bypass_run.json L26–L31 | Unknown=0、FCVAR 拒绝=0 |
| G6 smoke | 进程存活 + 无 Engine Error | 随驱动脚本 | roadmap 行 139 / 行 154 | 0 崩溃/0 加载失败/0 换关失败 |
| G7 主连通 | `tool\r494_nav_conn_audit.py` | ✅ 在位 7,868 B | `hard_gates_每图.主连通率`（L16） | ≥0.95 |
| G8 机位合格 | `tool\r518_cams_dupcheck.py`；L1 `tool\r518_floorplan.py`；预算 `tool\r518_cams.py`；执行 `tool\r518_cams_exec.py` | ✅ 在位（dupcheck 14,927 B / floorplan 40,042 B / cams 28,666 B / cams_exec 18,443 B） | `观察套件.每图`（L61）/`机位`（L64）/`拼版自检`（L66） | 24 格、重复<5°且<64u、≥8 高差 |
| 密度/Z 复判 | `tool\r517_measure.py` | ✅ 在位 13,900 B | `hard_gates_每图.地面层密度`（L17，50.18–79.59%）/`地形层Z跨度`（L19，≤22.0 m） | 密度区间、Z≤22.0 m |
| 阻塞项（不计绿，须登记） | — | — | `CHECKPOINT覆盖`（L21，pending）/`NO_MOBS`（L22，required） | 口径待统一 / 引擎二次序列化未证 |

> 说明：`tool\` 为任务点名相对路径；八件判定脚本全部在位 `C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\`（此前判缺失系搜索根只写 `D:\L4D2_Work` 所致，已复核更正）。判定不许用目测顶替脚本。

---

## 4. 退出条件（逐条对齐 roadmap 行 154–158）

1. 15 图 **0 崩溃、0 加载失败、0 换关失败**（roadmap 行 154）。
2. NAV 主连通块 **≥95%**、无 soft-lock（roadmap 行 155；criteria.json L16 ≥0.95）。
3. 六道闸门全绿，或每条告警有书面理由（roadmap 行 156）。
4. 每图 **≥3 机位**截图且非出生点（能证走到中段/终局；roadmap 行 157；目标 24 机位见 G8，未批 5 机位前底线 3 机位，roadmap 行 148）。
5. 产出 `reports\r517_test_report.md`：每图一行，含编译日志摘要、NAV 连通、闸门判定、截图索引（roadmap 行 158）。

---

## 5. 15 图回归编排（单图失败不阻塞）

- 队列：按 `reports\r517_nav_inventory_15.md` L22–L25（可用 6 / 空网42B 1 / 缺失 8）；缺失与空网先按 §7 前置第3条补 NAV，不进回归空跑。
- 每图一个 `echo R517_MAP_<map>_BEGIN/END` 段（§1.3），段内独立落 console 切片。
- 单图失败：记入批次台账该图行，**继续下一张**，不中断整批；失败图进入重试队列。
- 重试 ≤2：同一图失败最多重试 2 轮（换重跑或修后重跑），仍败则在 `r517_test_report.md` 该行标 FAIL 并写原因，不带病晋级。
- 整批结束后统一汇总，FAIL 图单独列账，不与 PASS 混算。

---

## 6. 风险与回退

| 风险 | 处置 / 回退 |
|---|---|
| 零键控 nav 链被 FCVAR 拦（echo 已通，nav_generate 序列未验，progress_report L148/L213） | 先单图单命令验 `nav_generate` 过 FCVAR；被拦则原文抄回，退回 B 方案 `+exec` cfg 链（cams_exec_design L84–L86），仍不通则挂起该门、不盲改判据 |
| 单图 vvis 崩溃 / vbsp leak | 该图判 FAIL 单独重跑（roadmap 行 145）；≤2 轮，仍败登记不阻塞整批（§5） |
| 机位 server 上下文 screenshot 不出图 | 先单格验一张；不出图切 B 方案并登记缺口（cams_exec_design L97–L98） |
| 通道出现 `Unknown command` / FCVAR 拒绝 / 无回显 | 原文抄回，停该图，不盲改判据（cams_exec_design L94–L96） |
| 主连通 <0.95（如首图 87.32%） | 不晋级 15 图全量，先修几何断开（handoff L81 高处屋顶集群无坡道），修完复验 |
| maze_c1 旧自测 CRASH 未修 | 先修崩溃再进回归（roadmap 行 150；progress_report §4.3） |
| CHECKPOINT / NO_MOBS 阻塞 | 不计绿、不硬判；按 criteria.json L21/L22 登记待口径统一与引擎二次序列化证明 |

---

## 7. 开跑前前置清单（不齐不开跑）

1. **判定脚本不缺口**：八件全部在位 `C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\`——`r494_nav_conn_audit.py` 7,868 B、`r517_measure.py` 13,900 B、`r518_floorplan.py` 40,042 B、`r518_cams.py` 28,666 B、`r518_cams_dupcheck.py` 14,927 B、`r518_cams_exec.py` 18,443 B、`nav_count_areas.py` 382 B、`nav_parser.py` 9,484 B（此前判缺失系搜索根只写 `D:\L4D2_Work` 所致，已复核更正）。
2. 15 份 `reports\r517_shotplan_<map>.json` 正式离线预算（现仅 sample）。
3. 8 张缺失 NAV + `island_c1` 42B 空网补生成（nav_inventory L23–L24）。
4. 零键控 `nav_generate` 序列过 cheats/FCVAR 未验证（§1.2 链）。
5. maze_c1 CRASH 修复；24 机位实体注入与 server 上下文 screenshot 出图单格验证。
6. CHECKPOINT 三方案口径、NO_MOBS 引擎二次序列化证明（阻塞项，可与回归并行备料，不计绿）。
7. 15 图新 BSP/vpk 编译产物（现 maps 目录 all15 bsp=0，Test-Path 实测）。
