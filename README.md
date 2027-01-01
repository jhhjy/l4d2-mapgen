# L4D2 随机地图生成器（Left 4 Dead 2 程序化战役地图）

把现实坐标 / 随机地形 / 程序化大陆变成可玩的 L4D2 三关战役：
**生成 VMF → 编译 BSP → 生成 NAV → 打包 VPK → 装进游戏**。

仓库以六类程序化地图（6 类 × 3 关 = 18 张固定图名回归样本）为主线；
当前精修重点为 **城市类（高楼，`highrise`）三图** 与 **地铁类（`metro`）三图**。
最终交付形态是 GitHub 源码仓库 + C# 桌面控制台，不做便携包；所有代码带中文注释。

## 目录结构（只列当前入库部分）

```
tool/
  coord2map.mjs              主生成器：OSM / 随机地形 / 程序化地形 → VMF
  lib/                       生成器模块：地理、地形、天气、城市中心、地铁、VMF、VPK 等
  make_maze_alone.py         迷宫类生成器（Python）
  make_bridge_alone.py       桥类生成器（Python）
  gen_cruise.mjs             邮轮实验类生成器
  gen_skyisle.mjs            天空岛实验类生成器
  build_type_campaign.ps1    单类三关战役构建器（VMF → vbsp → vvis → vrad → 可选 NAV）
  build_all_15maps.ps1       批量入口（默认五类；显式 -Types 加 bridge 为六类 18 图）
  build_stage_compile.ps1    分阶段编译 / 缓存 / 重试工具
  pack_campaign_vpk.ps1      通用战役 VPK 打包
  r614_pack_city_campaign.ps1  城市三关战役 VPK 打包（含每图 .assets 与逐字节校验）
  gate.ps1                   离线静态门禁（NAV / 材质 / 曝光 / 门 / 屋顶等）
  chain_first_map.ps1        单图编译 → 静态门禁 → 实拍全链
  audit_15maps.mjs           工程 / 游戏 / VPK 三方一致性审计
  capture-game.ps1           桌面抓屏（禁止游戏内 screenshot 污染 Steam 截图目录）
  recycle_delete.ps1         回收站删除封装
  L4D2MapGenConsole/         现役 C# 桌面控制台（net8 / net48 双编译路线）
  lib/ blender/ lightprobe/  生成器模块、Blender 资产工具、光照探针
  prefabs/ vscripts/         预制结构文本与地图 VScript
missions/                    五份战役入口文本（island / wheat / maze / metro / skyscraper）
materials/                   自定义材质（.vmt + R636 起自制 .vtf 贴图均入库）
models/                      R636 起自制模型（田类作物与城市空调外机）入库
golden/                      小 / 中 / 大三档验收夹具
rust/vrad_proto/             vrad 研究原型（仅源码与说明）
reports/                     报告目录占位（历史报告已移出仓库，仅留 README；运行产物写此目录、不入库）
docs/                        当前路线图、参数对照表、第三方工具说明
```

> R615 仓库收敛：已从当前树移出 R1xx–R5xx 一次性探针、旧报告、旧 `Console/` 与重复文档，
> 只保留现役入口闭包、当前控制台源码、R600–R614 证据与现行设计文档；历史文件仍可从
> git 历史（R615 之前的提交）取回。当前入库文件数从 2,772 降到 347（不含本报告）。

## 构建前置

1. Left 4 Dead 2 正版客户端 + SDK 工具（`vbsp.exe` / `vvis.exe` / `vrad.exe` / `vpk.exe`）。
2. Node.js 22（`.mjs` 工具链）、PowerShell 7（构建脚本）、Python 3（迷宫 / 桥类生成器）。
3. 约定路径：游戏根 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`；重型临时目录
   `D:\L4D2_Work`（staging / 备份 / 截图，全部不入库）。

## 六类地图与回归样本

| 类型 `-Type` | 类别 | 说明 | 稳定图名示例 |
|---|---|---|---|
| `island` | 海岛 | 热带植被 + 沙滩 + 山脊 + 灯塔叙事 | `all15_island_c1/c2/c3` |
| `wheat` | 田类（农场/水田） | 金色小麦 + 玉米/油菜/甘蔗 + 梯形水田；水田与麦田互斥 | `all15_wheat_c1/c2/c3` |
| `maze` | 迷宫仓库 | 室内 / 洞穴 / 机关主题 | `all15_maze_c1/c2/c3` |
| `highrise` | 高楼 / 城市中心 | 玻璃幕墙、裙房、霓虹街景、可乘电梯；精修成品图名 `city_c1/c2/c3` | 默认批量名 `all15_highrise_cN` |
| `metro` | 地铁 | 三层枢纽、站厅、月台、隧道、废车厢 | `all15_metro_c1/c2/c3` |
| `bridge` | 大桥（R517 第 6 类） | 引桥桥头堡 / 主跨桥塔 / 断桥撤离 | `all15_bridge_c1/c2/c3` |

脚本的 `ValidateSet` 还保留 `cruise`（邮轮）与 `skyisle`（天空岛）两个实验类型，不作为默认批量成员。
`build_all_15maps.ps1` 默认 `Types` 仍是原五类，桥类需显式追加：
`-Types island,wheat,maze,highrise,metro,bridge`。

`missions/` 当前保留五份战役入口文本；城市精修战役的安装包由
`tool/r614_pack_city_campaign.ps1` 生成，模板在包内 `README_INSTALL.txt`。

## 从零构建复现

克隆仓库后，在**仓库根**执行（示例输出到工程外）：

```powershell
# 1) 单类三关只出 VMF（快速验证工具链）
pwsh -File tool\build_type_campaign.ps1 -Type highrise -Name mycity -OutDir D:\L4D2_Work\mycity -NoCompile

# 2) 单类三关完整链（生成 → 编译 → NAV → 打包）
pwsh -File tool\build_type_campaign.ps1 -Type metro -Name mymetro -OutDir D:\L4D2_Work\mymetro -Compile -Package -NavGenerate

# 3) 六类 18 图批量链（默认五类，bridge 需显式写入 -Types）
pwsh -File tool\build_all_15maps.ps1 -Types island,wheat,maze,highrise,metro,bridge -Tag mybuild
```

> 随机布局下若触发 R458 电梯门面自检失败（`--door-side +x` 侧无可站立地面），严格模式会停下并报错；
> 试验批次可在单类脚本显式加 `-ElevatorFixLenient` 放行，但该图必须人工复核（G-06），
> 正式批不建议带病放行。

常用单图 / 打包命令：

```powershell
# 单图编译 → 静态门禁（不起游戏）
pwsh -File tool\chain_first_map.ps1 -Vmf <map.vmf> -OutDir <dir>\work -Name <map> -SkipShots

# 已有 BSP 只打包（避免重编译把 NAV 作废）
pwsh -File tool\pack_campaign_vpk.ps1 -Type island -Base island -SourceDir D:\L4D2_Work\myisland\maps\campaign

# 城市三关精修战役包（默认读取 D:\L4D2_Work\_r613_functional_fix）
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tool\r614_pack_city_campaign.ps1

# 三方一致性审计
node tool\audit_15maps.mjs
```

当前 city 精修成品与战役包证据（`reports/r614_city_campaign_vpk.md`）已随 2027-01-01 大整理移出仓库；
最新成果与全线状态见本机总库 `PROJECT_KNOWLEDGE.md`（不入库），仓库内只看 `docs/roadmap.md`。

## 桌面控制台（C#，现役源码）

现役控制台位于 `tool\L4D2MapGenConsole\`，源码全中文注释、零第三方依赖，
负责「选类型 / 填参数 / 启动进程 / 显示进度日志 / 停止进程树」，不改地图生成脚本。
六类 × 三关 = 18 图目录见 `Catalog.cs`；详细说明见 `tool\L4D2MapGenConsole\README.md`。

```powershell
# 路线 A：.NET 8 SDK 可用时（net8.0-windows）
cd tool\L4D2MapGenConsole
dotnet build -c Release

# 路线 B：无 SDK 时用 .NET Framework 4.8 自带 csc.exe 直编（本机已验证）
cd tool\L4D2MapGenConsole
cmd /c build_net48.cmd
# → bin\net48\L4D2MapGenConsole.exe

# 无界面自检（类型/参数/脚本路径探测输出 JSON，退出码 0）
.\bin\net48\L4D2MapGenConsole.exe --selftest D:\L4D2_Work\console_selftest.json
```

根目录的 `地图生成器.bat` / `生成地图.bat` 是 PowerShell 版入口 `tool\mapgen-gui.ps1` 的启动器；
两者均只启动本地脚本，不打包源码副本。

## 第三方工具（仅开发期使用，不入库）

**HammeRR** 在本仓库只承担「不启动游戏、不编译，直接把 VMF 按世界坐标渲染成图」的预览角色，
替代不了 vbsp/vvis/vrad 与雾 / 光照的最终验收。安装前置、能力边界见
`docs/third_party/hammerr.md`。

## 当前状态与未完成项

- 已完成：城市类三图 R601–R614 收口（玻璃幕墙、夜景天空、材质分级、环境反射烘焙、
  可乘电梯与闸门功能、战役 VPK 重打）；地铁类三图 R603–R609 收口（三层枢纽、废车厢、
  安全屋净化、灯光与 NAV 连通性）。
- 进行中（Q5）：地铁类 M26 第二废车厢 / 真锁钥门独立方案、城市类 `TruckPath01` 缺失小修、
  地铁类视觉遗留项。
- 待办（Q6）：城市类三图每图 216 张全量实拍、总回归、公开仓库最终隐私复扫。
- 全六类后续精修顺序与验收判据见 `docs/roadmap.md`（原 `reports/r617_refinement_plan_all_types.md` 已移出仓库）；
  详细路线与验收口径见 `docs/roadmap.md`；报告与图纸已移出仓库（`reports/` 仅留 README 占位，运行产物仍写此目录）。

## 已知限制（如实记录）

- NAV 只能靠游戏内 `nav_generate` 烘焙；`-NavGenerate` 依赖前台窗口与键控，
  锁屏或前台被抢占时不可用。当前精修链使用独立 NAV harness 注入 / 补丁流程，见各轮报告。
- 生成器含程序化随机抽签；个别随机布局会触发 R458 电梯门面自检失败，严格模式直接停止，
  属于既有已知限制（G-06），不是清理引入的问题。
- 生成器以 L4D2 官方素材为基础，不含第三方地图素材；自制 `.vmt`、`.vtf` 与模型源文件
  （`materials/`、`models/`）自 R636 起随仓库上传，`.bsp/.nav/.vpk` 产物仍不入库，
  克隆后可按脚本生成或从发布包获取。R637 起田类生成优先检查仓库 `models/props_foliage`
  与 `materials/`，干净克隆即使没有 `tool/generated/farm` 或 `bin/studiomdl.exe` 也可直接
  冷生成（隔离 fake game 已复现 city_c1 / wheat_c3 最终 VMF）。
- 仓库只保留当前有效文档与源码；旧报告 / 旧探针已移出当前树（2027-01-01 起连 R600–R738 报告也一并移出，只留 `reports/README.md` 占位），
  引用了旧路径的历史文字只在 git 历史中有效。

## 许可证

MIT License，见 `LICENSE`。可以自由使用、修改、再分发（含商用），只需保留版权声明与许可声明；
作者不提供担保。由本仓库生成的地图产物（BSP / NAV / VPK）不受本仓库许可证约束，但其内含的
L4D2 官方素材版权归 Valve 所有，对外分发请遵守 Valve 的模组分发政策。