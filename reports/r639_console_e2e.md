# R639 桌面控制台端到端回归报告（L4D2MapGenConsole.exe）

- 日期：2026-12-26（晚）
- 性质：R628 之后生成器经历 R633/R635/R636/R637 多次改动，对用户实际使用的桌面控制台入口做真实 GUI 冷生成 + 编译回归
- 结论：**通过（PASS）**。`--selftest` 退出码 0；修复版 `L4D2MapGenConsole.exe` 经真实窗口填参并点击“启动构建”，`wheat` 类型冷生成/编译三关 **3/3 Status=OK**，GUI 进度 **100% 完成、已用 369 秒**；三关 VMF 13,810,170 B、BSP 83,191,684 B、PRT 7,159,476 B；VBSP 净编译 81/77/65 s（合计 223 s），无 FATAL/leaked；三关 `.assets` 各 42 文件（61,586,860 B），其中 41 个自制材质/模型文件与 1 个 VScript 全部与仓库源文件 SHA256 一致，三关资产集完全相同；4 张 GUI 截屏均经主代理 Read 目检。

## 一、用户要求 / 主代理裁定 / 子代理建议

- **用户要求**：2026-12-26 用户提出“制定计划继续推进”；沿用已授权口径：只在本机 Windows 执行、质量优先、不设时间/额度上限、技术问题主代理直接裁定、所有代码带中文注释、可上传 GitHub（QUEUE 顶部口径）；此前已授权“允许自制的材质上传和使用”。
- **主代理裁定**：
  1. 桌面控制台是用户实际入口，R628 后生成器多次改动，必须用**真实 exe + 真实窗口操作**完成一次冷生成编译三关回归，不以脚本直调代替，列为 **R639**。
  2. 本轮修复控制台默认 Shell 的产品缺陷：`pwsh` 改 `powershell.exe`（详见第二节），源码与 README 随本轮提交；`bin/net48/*.exe` 不入库，按 `build_net48.cmd` 可重建。
  3. GUI 自动化使用 PowerShell user32 HWND 探查 + WinForms 消息（组合框 `CB_SETCURSEL`+`CBN_SELCHANGE`、文本框 `WM_SETTEXT`、按钮 `PostMessage(BM_CLICK)`）；截屏前 `SetProcessDPIAware`，真实 2560×1440；`seed_computer_use` 只能看到另一桌面，不用于最终证据。
  4. 第二次尝试的 `Get-FileHash` 未识别是 agent 工具 shell 注入的非标准 `PSModulePath` 污染子进程，不是控制台缺陷；以规范化 `PSModulePath` 重启重测，不改产品逻辑。
  5. 不并行改同一批文件，只用单实例编译；本轮只验 wheat 一类全链，其余五类由 `--selftest` 与既有脚本/VPK 证据覆盖，如实写入边界。
- **子代理建议**：无（本轮未派子代理）。

## 二、发现并修复的桌面控制台缺陷（主代理裁定）

| 项 | 内容 |
|---|---|
| 现象 | 修复前 exe 在工具 shell 中启动后点击“启动构建”，弹出“输入有误：系统无法访问此文件”，无法开始构建（证据 `_r639_work\logs\probe_now.png`）。 |
| 根因 | `MainForm.cs` 原 `_txtExe.Text = "pwsh"`；本机 `pwsh.exe` 仅为 Microsoft Store 应用执行别名，`BuildLauncher` 以 `UseShellExecute=false` + 重定向 stdio 启动时无法访问该别名目标。 |
| 修复 | `tool/L4D2MapGenConsole/MainForm.cs`：默认 Shell 改 `powershell.exe`，并加中文注释说明 Store 别名坑及 PowerShell 7 应填真实 `pwsh.exe` 路径；`tool/L4D2MapGenConsole/README.md` 同步说明。 |
| 改动量 | `MainForm.cs` +4/−1、`README.md` +3/−1；`git diff --stat`：2 files changed, 7 insertions(+), 2 deletions(-)。全部新增代码带中文注释。 |
| 重编 | `D:\L4D2_Work\repo\tool\L4D2MapGenConsole\build_net48.cmd` 成功（exit 0），日志 `D:\L4D2_Work\_r517\csc_build.log`。 |
| exe | 修复前 41,472 B，SHA256 `48BD71D73499A20406AACD7C7EC500ECC04CC77EB830B7B3D634FBA5DA2EF884`；修复后 **41,984 B**，mtime 2026-12-26 22:12:44，SHA256 `ECC4FD57BE226ACC326DFD0E849D407A58399CA57D958C8D04E7FDF3AF7FE649`。 |

说明：exe 被 `.gitignore` 排除、不入库；仓库文档已说明需要 PowerShell 7 时填真实 `pwsh.exe` 安装路径，不要填仅 Store 别名的 `pwsh`。

## 三、验证方法与环境

- 被测 exe：`D:\L4D2_Work\repo\tool\L4D2MapGenConsole\bin\net48\L4D2MapGenConsole.exe`（源码树新构建，非 `repo\Console\bin` 旧二进制）。
- `--selftest`：用 `Start-Process -Wait -PassThru` 执行，输出 `_r639_work\logs\selftest_r639_final.json`（4081 B）。结果：`exit_code=0`；`repoRoot=D:\L4D2_Work\repo`；`batchScriptExists/singleScriptExists=true`；`mapTypes=6`（island/wheat/maze/highrise/metro/bridge）；`weatherOptions=6`、`timeOptions=5`；`parameterTable=28` 项；默认中心 `22.8170,108.3665`。
- GUI 环境：规范化 `PSModulePath` 后启动控制台（PID 41516），工作区根 `D:\L4D2_Work\repo`，Shell 显示 `powershell.exe`；窗口最大化到 2560×1440。
- 填参：`Type=田类(wheat)`、`Name=r639gui`、`Center=22.8170,108.3665`、`OutDir=D:\L4D2_Work\_r639_work\gui_e2e\wheat`、`Radius=0`、`Weather=晴天(clear)`、`TimeOfDay=白天(day)`、勾选 `Compile`，未勾选 Package/Install/ReuseArtifacts。
- 实际子进程命令行（原文见 `_r639_work\gui_e2e\process_cmdline.txt`，抓取于 22:18:59）：
  - PowerShell：`"powershell.exe" -NoProfile -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type wheat -Name r639gui -Center 22.8170,108.3665 -OutDir D:\L4D2_Work\_r639_work\gui_e2e\wheat -Compile -Weather clear -TimeOfDay day`。
  - Node：`node.exe D:\L4D2_Work\repo\tool\coord2map.mjs --center 22.815018,108.366500 --radius 110 --name r639gui_c1 --out-dir D:\L4D2_Work\_r639_work\gui_e2e\wheat --weather clear --time-of-day day ... --farm --terrain-source random --terrain-style plain --preset dusk --tone-min 0.75 --weather clear --farm-crop-mode wheat --map-shape oval --farm-field-half 6 --next-map r639gui_c2 --compile --light`。
- 尝试记录：
  1. 修复前 exe 启动报应用别名错误（证实产品缺陷），归档 `_r639_work\logs\probe_now.png`，随后改源码重编。
  2. 修复版 GUI 继承工具 shell 的沙箱 `PSModulePath`，子 PowerShell 5.1 报 `Get-FileHash CommandNotFoundException`（c1 已编出 21,224,788 B BSP）；归档 `_r639_work\attempts\gui_attempt1_psmodule\`，不进入统计。
  3. 规范化环境重测：**通过**，证据 `_r639_work\gui_e2e\`。

## 四、GUI 时序与截屏目检（4/4 已 Read）

| 截屏 | 尺寸 / 字节 | 目检要点 |
|---|---:|---|
| `console_main.png` | 2560×1440 / 312,017 | 最大化主界面；工作区根 `D:\L4D2_Work\repo`；Shell `powershell.exe`；左侧六类×三关树 18 项；页签“批量构建 / 单类三关 / R563 直出”。 |
| `console_params_filled.png` | 2560×1440 / 260,764 | 单类三关页：田类(wheat)、Name `r639gui`、Center `22.8170,108.3665`、OutDir `_r639_work\gui_e2e\wheat`、Radius 0、晴天(clear)、白天(day)、Compile 勾选，其余未勾。 |
| `console_running_4s.png` | 2560×1440 / 291,463 | 进度 35%“写出 VMF 文件”、已用 3 秒，参数区禁用；日志区明确显示“**天气 / 时段：晴天（clear）/ 白天（day）**”“天气/水体 无降水 / 水体 0 处”。 |
| `console_done.png` | 2560×1440 / 279,636 | 进度 **100% 完成**，左下“已用 369 秒”；日志区三关进度、报告路径与“完成”；Shell 仍显示 `powershell.exe`。 |

- 构建时序：进程命令行抓取 22:18:59 → 战役报告 `generated_at` **2026-12-26T22:25:03.7509145+08:00**；GUI 自带计时 **369 秒**（含界面准备/收尾，略长于子进程墙钟）。
- 报告由控制台写到 `repo\reports\r148_campaign_r639gui.json`，验收后归档到 `_r639_work\gui_e2e\r148_campaign_r639gui.json`（不携带进提交）。

## 五、三关产物（数字来源：`repo\reports\r639_console_e2e_stats.json`，由 `_r639_work\make_r639_stats.py` 从产物/日志现读）

| 关卡 | 类型定位 | Center | Next | VMF (B) | BSP (B) | PRT (B) | VBSP 耗时 | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| r639gui_c1 | c1 入口 | 22.815018,108.366500 | r639gui_c2 | 4,315,146 | 21,224,788 | 1,807,613 | 81 s | OK |
| r639gui_c2 | c2 推进 | 22.817000,108.366500 | r639gui_c3 | 4,888,442 | 39,845,976 | 3,413,461 | 77 s | OK |
| r639gui_c3 | c3 终局 | 22.818982,108.366500 | （空） | 4,606,582 | 22,120,920 | 1,938,402 | 65 s | OK |
| **合计** | — | — | — | **13,810,170** | **83,191,684** | **7,159,476** | **223 s** | **3/3 OK** |

- 三关 BSP 文件头均为 `VBSP` 魔数；详细 SHA256 见统计 JSON。
- 编译日志（`r639gui_cN.log`）：每关 0 条 FATAL/leaked、0 条 warning；VBSP 非致命提示每关固定为 8 条 `FindPortalSide: Couldn't find a good match...` + 1 条 `*** Suppressing further FindPortalSide errors.... ***` + 1 条 `Cannot build Physics2 data`；三关均以 `Writing ...<name>.bsp` 与 `1 minute, 21/17/05 seconds elapsed` 结束。这些是 VBSP 对局部 portal/物理的提示，不影响 BSP 产出与 Status=OK，不属缺材质/缺模型/编译失败。

## 六、天气/时段透传、自制材质与脚本证据

### 6.1 clear / day 透传闭环

- GUI 运行日志（`console_running_4s.png`）直接输出“天气 / 时段：晴天（clear）/ 白天（day）”，父脚本命令行含 `-Weather clear -TimeOfDay day`，Node 命令行含 `--weather clear --time-of-day day`。
- 三关 VMF worldspawn `skyname` 均为 `sky_l4d_c1_2_hdr`，属 `tool/lib/skybox_catalog.mjs` 的 `SKY_BY_TIME.day` 候选池；三关 `light_environment` 均 `_light="255 212 160 380"`、`_ambient="96 108 132 96"`、`pitch=-14`、`angles="0 180 0"`，命中 `coord2map.mjs` 农场白天分支（`wx.time==="day"` 时 `pitch=-14`；农场固定暖下午光）。
- 三关 VMF 均无 `func_precipitation`（晴天无降水），与 clear 一致；三关农田侧车 `gen.stats.json.farm`：c1 dry（麦 410 / 玉米 72 / 甘蔗 72，2 麦田）、c2 paddy（水稻 1301，3 梯田 9 级）、c3 dry（麦 162 / 玉米 234 / 油菜 162，1 麦田），`paddyWheatCoexist` 均 false（形态随坐标/算法变化，c2 水田是田类合法分支）。

### 6.2 自制材质/模型/VScript 实际装包与引用

- 三关 `.assets` 各 **42 文件 / 61,586,860 B**：13 VMT + 13 VTF + 15 模型文件（5 `.mdl` + 5 `.vtx` + 5 `.vvd`）+ 1 VScript（`scripts/vscripts/urban_random.nut`）。三关合计 126 文件 / 184,760,580 B。
- 每关 **41 个自制材质/模型文件全部与仓库源文件逐一 SHA256 完全一致**（`materials/coord2map/*` 13 VMT+13 VTF、`materials/models/props_foliage/coord2map_*field` 5 VMT+5 VTF、`models/props_foliage/coord2map_{wheat,corn,rice,rapeseed,sugarcane}_s01.{mdl,vtx,vvd}` 15 文件），且 1 个 `urban_random.nut` 与 `scripts/vscripts/urban_random.nut` 哈希一致；三关资产集合与哈希完全相同。这些正是 R636 已入库并已推送 GitHub 的自制素材集合（42 文件口径与 R637 田类一致）。
- VMF 实际引用（非仅拷贝）：c1/c2/c3 分别引用 **8 / 7 / 8 种 `coord2map/*` 自制材质**（c1/c3 含 `barn_door/barn_red/barn_roof/barn_white/brick/facade_concrete/roof/window_glass`；c2 含 `brick/facade_concrete/paddy_levee/paddy_mud/paddy_water/roof/window_glass`）与 **3 / 1 / 3 个 `models/props_foliage/coord2map_*_s01.mdl` 自制模型**（c1: wheat/corn/sugarcane；c2: rice；c3: wheat/corn/rapeseed）；三关 VMF 均各引用 `urban_random` 1 次，`r639gui_cN.json.vscript` 指向各自 `.assets\scripts\vscripts\urban_random.nut`。

## 七、边界与未做项

- 本轮只对 **wheat 一类**做完整 GUI 冷生成+编译三关；其余五类仅在 `--selftest` 核验目录/脚本/选项（6 类全在），并由既有 R624/R627/R635/R638 脚本与 VPK 证据覆盖，不冒充 GUI 全类复测。
- 未勾选 Package/Install/NAV：不验 VPK 打包、不安装 addons、不生成新 NAV、未启动游戏；BSP 只验编译成功/体积/头魔数/日志，未做本轮新实机渲染（六套终包实机沿用 R638 全六类 PASS）。
- 本轮未改生成器/地图/打包器/门禁阈值，只改控制台默认 Shell 与 README；生成物留在 `_r639_work\gui_e2e\wheat` 作为证据，不写回正式 18 图或 VPK。
- 第二次失败尝试仅用于定位测试环境污染，不进入最终统计；未永久删除任何文件。
- **R640**（`build_type_campaign.ps1 -GameDir` 可移植 + 干净克隆全六类 18 图冷生成复现）仍为队列下一项，本轮未开工。

## 八、证据路径

- 统计：`D:\L4D2_Work\repo\reports\r639_console_e2e_stats.json`（44,121 B，全中文注释脚本 `_r639_work\make_r639_stats.py` 生成）。
- 自检：`_r639_work\logs\selftest_r639_final.json`（exit 0）、修前 `selftest_tool.json`、修后中间 `selftest_r639.json`；重编日志 `_r517\csc_build.log`。
- GUI 证据：`_r639_work\gui_e2e\{console_main,console_params_filled,console_running_4s,console_done}.png`、`process_cmdline.txt`、`r148_campaign_r639gui.json`、`wheat\r639gui_c{1,2,3}.{vmf,bsp,prt,log,json,gen.stats.json,assets\}`。
- 过程脚本：`_r639_work\{gui_probe.ps1,gui_hwnd_probe.ps1,inspect_r639.py,make_r639_stats.py,compare_assets_r639.py,summarize_logs_r639.py,vmf_refs_r639.py}`；失败尝试归档 `_r639_work\attempts\gui_attempt1_psmodule\`。
- 信心指数：**9/10**（扣分项：GUI 只实跑 wheat 一类，未在界面逐个冷生成其余五类/打包/安装；BSP 未再做本轮实机加载）。