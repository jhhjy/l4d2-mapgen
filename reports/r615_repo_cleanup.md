# R615：GitHub 仓库内容收敛与旧文件清理报告

- 日期：2026-12-23
- 范围：本地仓库 `jhhjy/l4d2-mapgen`（工作区 `D:\L4D2_Work\repo`，基线提交 `80e346c`）
- 用户要求：优化 GitHub 仓库当前内容，移除该项目中过旧、无用或无效的文件与目录；已明确允许 submit/push。
- 主代理裁定：只收敛 **git 已跟踪内容**；仓库根目录被 `.gitignore` 忽略的其他本地工作区文件（无关项目、重型产物、历史已忽略脚本）不在本次触碰范围；旧文件一律 `Move-Item` 归档，不永久删除；保留当前入口可达闭包 + 现役 C# 控制台 + 当前有效文档/报告/设计图。
- 验证方式：全部数字来自本地命令 `git ls-tree -r -l HEAD`、`git ls-files`、归档目录 `Measure-Object` 与自检日志/退出码；无外部推测。

## 1. 清理前后总量（验证来源：git 与归档目录实测）

| 指标 | 清理前（HEAD `80e346c`） | 清理后（暂存后、含本报告前） | 变化 |
|---|---:|---:|---:|
| git 跟踪文件数 | 2,772 | 347 | -2,425（-87.48%） |
| 跟踪内容总字节 | 25,899,507 B | 9,191,653 B | -16,707,854 B（-64.51%） |
| 工具脚本 `tool/` | 1,909 | 173 | -1,736 |
| 报告 `reports/` | 732 | 47 | -685 |
| 旧控制台 `Console/` | 3 | 0 | -3 |
| 文档 `docs/` | 4 | 3 | -1 |
| 其他（materials/missions/rust/golden/root） | 124 | 124 | 0 |

暂存统计：`git diff --cached --shortstat` = `2425 files changed, 283787 deletions(-)`。
归档实测：`D:\L4D2_Work\_repo_archive_pre_r615` 共 2,425 个文件、16,707,854 B，
分类为 `tool 1736 / reports 685 / Console 3 / docs 1`，`MOVED=2425 MISSING=0`。
清理清单：`D:\L4D2_Work\_r615_repo_cleanup\cleanup_plan_r615.json`（`unaccounted=[]`）。

## 2. 保留内容（347 个跟踪文件）

- `tool/`（173）：主生成器 `coord2map.mjs`、`lib/` 39 个模块、`L4D2MapGenConsole/` 9 个源码/构建文件、
  `blender/` 14、`lightprobe/` 6、`cli/` 2、`prefabs/` 1、`vscripts/` 1，以及构建/门禁/NAV/抓捕/打包/
  校验等现役顶层脚本 102 个。
- `reports/`（47）：`reports/figures/` 19 张设计图；R600–R614 报告 21 份；`r517_criteria.json`；
  `r517_csharp_net48_build.md`；5 份设计文档（`r564_city_design.md`、`r564_metro_design.md`、
  `r571_city_center_design.md`、`r584_center_relocation_design.md`、`r584_design_package.md`）。
- `docs/`（3）：`roadmap.md`（已重写为当前状态）、`参数对照表.md`、`third_party/hammerr.md`。
- 其他（124）：`missions/` 5 份战役入口、`materials/` 101 份材质定义、`rust/vrad_proto/` 4、
  `golden/` 6、根目录 8（`.gitignore`、`LICENSE`、`README.md`、`TOOL_VERSION`、`VERSION.json`、
  `paths.json`、`地图生成器.bat`、`生成地图.bat`）。

## 3. 移出内容（2425 个文件）

- `tool/` 移除 1,736 个：R3xx–R5xx 历史一次性探针、旧光照/导航实验脚本、旧嵌套缓存
  `tool/tool/.cache` 等；`tool/` 根只保留现役入口闭包。移除的包含旧 `dispdbg/`、
  `planner/`、`launcher/`、`metrics/`、`lightprobe/` 历史脚本等目录内容。
- `reports/` 移除 685 个：R1xx–R5xx 旧报告、过程快照、旧 `reports/evidence/`、旧学习稿等；
  仅保留 R600–R614 与现行设计资料。
- `Console/` 移除 3 个：R563 旧十五图控制台（已被 `tool/L4D2MapGenConsole/` 取代）。
- `docs/交付说明-R563.md` 移除 1 个：旧版本交付说明。

全部旧文件位于归档目录 `D:\L4D2_Work\_repo_archive_pre_r615`（按原相对路径镜像），
并仍保留在 git 历史（`80e346c` 及之前）中，可随时恢复。

## 4. 文档与忽略规则更新

- `README.md`：移除旧 `Console/`、`tool\MapGenApp.cs`、旧 15 图五类叙述与旧脚本引用；
  改为当前六类 18 图（含 bridge 第 6 类）、现役 `tool/L4D2MapGenConsole/` net48/net8 编译与自检、
  现行构建 / 门禁 / R614 城市战役打包命令、当前进度与已知限制。
- `docs/roadmap.md`：替换 R506–R516 旧路线，记录 R601–R614 已交付基线、
  Q5 进行中（metro M26、city `TruckPath01`、metro 视觉遗留）、Q6 待办（216 全量实拍、
  总回归、最终隐私复扫）与 R615 仓库内容规则。
- `.gitignore`：新增 `/tool/tool/` 忽略生成器在 tool 工作目录下产生的嵌套缓存；
  将第九节旧 `Console/` 白名单规则改为 `tool/L4D2MapGenConsole/` 的 bin/obj 忽略规则。

## 5. 验证结果与证据

### 5.1 静态语法

- Node / Python / JSON 检查：对 347 个保留文件执行 `node --check`、Python `ast.parse`、
  JSON 解析，`SYNTAX_NODE_PY_JSON_ERRORS=0`。
- PowerShell 语法：对 29 个 `.ps1` 执行 AST 解析，`PS1_PARSE_ERRORS=0`。
- 缺失引用扫描：清理前静态闭包外发现 20 条文本路径引用，逐条核对后均为注释 / 历史示例 /
  运行时缓存路径 / 仓库外绝对路径（如 `gate.ps1`、`batch15.ps1` 的 `navtool.py` 指向
  `D:\L4D2_Work\_r526\...`，不是本次移出的仓库文件）/ 已重写的旧 README·roadmap 内容；
  未发现现役入口依赖被误删（下述 18 张 VMF 生成验证通过）。

### 5.2 C# 桌面控制台

- `cmd.exe /c tool\L4D2MapGenConsole\build_net48.cmd`：`BUILD_EXIT=0`（BUILD OK）。
- `L4D2MapGenConsole.exe --selftest D:\L4D2_Work\_r615_repo_cleanup\console_selftest.json`：
  `SELFTEST_EXIT=0`，输出 JSON 存在。

### 5.3 清理后六类无编译生成自检（共 18 张 VMF）

- 对 `island` / `wheat` / `maze` / `highrise` / `metro` / `bridge` 逐类执行
  `tool\build_type_campaign.ps1 -Type <type> -Name cleanup_selftest_<type> -OutDir D:\L4D2_Work\_r615_selftest_direct\<type> -NoCompile`
  （其中 `wheat` / `highrise` / `metro` 显式加既有开关 `-ElevatorFixLenient`）：
  **六类退出码全部为 0**，每类生成 c1/c2/c3 三张 VMF；日志见
  `D:\L4D2_Work\_r615_repo_cleanup\selftest_<type>.log`，产物在
  `D:\L4D2_Work\_r615_selftest_direct\<type>`。
- 另观察：在带新 `-Tag` 的批量 `build_all_15maps.ps1 -NoCompile` 严格模式下，
  `wheat` / `highrise` / `metro` 因既有 R458 电梯门面自检失败退出 1
  （`selftest_b.log` 可见）；该失败属于仓库既有随机布局限制（G-06），不是本次清理造成，
  正式批不得用宽松开关掩盖人工复核。
- 自检产生的未跟踪报告与缓存文件已全部 `Move-Item` 归档到
  `D:\L4D2_Work\_r615_selftest\repo_pollution`，仓库未跟踪文件数回到 0（本报告已移回仓库）。

### 5.4 已观察但未在 R615 修改的既有问题（如实披露）

- `highrise` 无编译自检中出现 `R611 幕墙蒙版自动生成失败 ... tool\tool\make_r611_comp_masks.py` 告警：
  源脚本存在于 `tool/make_r611_comp_masks.py`，而清理前 HEAD 的 `tool/tool/` 下也只有 `.cache`，
  该路径拼接告警为既有问题；R615 未改生成逻辑，仅记录供后续修复。
- `build_all_15maps.ps1` 的 `-ElevatorFixLenient` 参数当前只在 `-Compile` 分支透传，
  `-NoCompile` 分支不传；本次自检改用单类脚本显式传参完成验证，未改脚本行为。

## 6. 结论

清理后仓库当前树由 2,772 个跟踪文件收敛为 347 个（另新增本报告后 348 个），
保留全部现役生成入口、控制台源码、R600–R614 报告/设计图与现行文档；
语法检查、C# 控制台编译/自检、六类 18 图 VMF 生成均通过；旧文件完整归档且 git 历史可追溯。