# L4D2MapGenConsole —— C# 桌面控制台（旧 mapgen-gui.ps1 重构版）

本目录是旧 PowerShell WinForms 界面 `tool\mapgen-gui.ps1` 的 C# 重构版。
**职责边界**：本控制台只做「选类型 / 填参数 / 启动进程 / 显示进度日志 / 停止进程树」；
真正的地图生成、vbsp/vvis/vrad、NAV、VPK 打包仍由仓库原有 PowerShell 脚本完成，
本工程不修改、不复写任何地图生成脚本。

> 终极交付形态：GitHub 源码仓库（不做便携包、不打包 exe 分发）。

---

## 一、目录结构

```
tool\L4D2MapGenConsole\
├─ L4D2MapGenConsole.csproj   # SDK 风格工程文件（net8.0-windows，WinForms）
├─ Program.cs                  # 入口：WinForms 初始化 + 全局异常兜底
├─ MainForm.cs                # 主窗口：目录树 / 参数页签 / 进度条 / 日志 / 启停按钮
├─ BuildLauncher.cs           # 进程封装：参数组装、日志采集、##PROG 解析、taskkill 杀树
├─ Catalog.cs                 # 六类三关目录（R517 起含 bridge）、天气/时段取值域、脚本路径常量（只读）
├─ build.cmd                  # 一键编译辅助（ASCII 启动器，内部就是 dotnet build，net8 路线）
├─ build_net48.cmd            # 备选：用 Framework 自带 csc.exe 直编 net48 exe（无需 SDK）
├─ .gitignore                # 忽略 bin/obj 编译产物（源码交付，不入库）
└─ README.md                  # 本文件
docs\参数对照表.md              # 控制台控件 ↔ 脚本参数逐项对照表（仓库 docs\ 下，不覆盖 roadmap.md）
```

## 二、编译方法

### 前置：.NET 8 SDK（Windows 桌面）

本工程目标框架 `net8.0-windows` + WinForms，**需要 .NET 8 SDK 才能 `dotnet build`**
（只装运行时不够，运行时不含编译器）。

检查本机是否有 SDK：

```powershell
dotnet --list-sdks
```

没有 SDK 时任选一种安装：

```powershell
# 方式 A：winget（推荐）
winget install Microsoft.DotNet.SDK.8

# 方式 B：官网下载安装包
# https://aka.ms/dotnet/download （选 .NET 8 SDK / Windows x64 / 带 Desktop 运行时）
```

### 编译

```powershell
cd tool\L4D2MapGenConsole
dotnet build -c Release
```

产物：`bin\Release\net8.0-windows\L4D2MapGenConsole.exe`。
也可直接双击同目录 `build.cmd`（内部就是上面的命令）。

### 备选路线：net48 用 csc.exe 直编（无 .NET 8 SDK 也能出 exe）

本机没有 dotnet SDK 时，用 .NET Framework 4.8 自带的 csc.exe 直接编，不依赖任何
SDK 包，也不需要联网装东西。

前置条件：

- `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe` 存在
  （.NET Framework 4.8 自带，无需另装编译器；本脚本实测版本 14.8.10001.0，C# 5）；
- 四个源文件 `Program.cs / MainForm.cs / BuildLauncher.cs / Catalog.cs` 与
  `build_net48.cmd` 同目录。

编译（在本目录下双击或执行）：

```cmd
build_net48.cmd
```

等价的手动命令（脚本内部就是它）：

```
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:winexe /platform:x64 /optimize /langversion:5 /out:bin\net48\L4D2MapGenConsole.exe /reference:System.dll /reference:System.Core.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Program.cs MainForm.cs BuildLauncher.cs Catalog.cs
```

- 产物：`bin\net48\L4D2MapGenConsole.exe`（64 位 WinExe）；
- 全量编译日志由脚本写到 `D:\L4D2_Work\_r517\csc_build.log`（含编译器版本横幅与命令行）；
- 这条路线只引用 net48 自带程序集，源码按 C# 5 子集书写，同一套源同时兼容
  net8 SDK 路线，原 `L4D2MapGenConsole.csproj`（net8.0-windows）保持不动；
- 自检：`L4D2MapGenConsole.exe --selftest <输出json路径>` 不显示窗体，只把类型清单、
  参数表、构建脚本路径探测结果写成 JSON 后退出码 0。

### 怎么新增一类地图（数据驱动，只改 Catalog）

类型表是纯数据，界面与构建逻辑都不写死类型名。新增一类只需在 `Catalog.cs` 的
`Catalog.Types` 列表里加一条：

```csharp
new MapType("key", "中文显示名", new[] { "图名c1", "图名c2", "图名c3" }),
```

左侧目录树、单类类型下拉、自检 JSON 的类型清单会全部自动带出，不用改 MainForm
或 BuildLauncher。bridge 已在 R517 登记为第 6 类；批量脚本默认列表仍是原五类，
桥类要在目录树里勾上，界面会通过 `-Types ...,bridge` 显式传入。

> 说明：`dotnet build` 编译的是**控制台自身**，不是地图；本程序不会替你跑
> vbsp/vvis/vrad/navgen，那些只在你点「启动构建」且脚本参数正常时由脚本链自己执行。

### 本机环境实测记录（2026-12-11，供后续排查）

执行 `dotnet --info` 的实测结果：

- Host 版本 8.0.21；**`dotnet --list-sdks` 为空（未安装任何 SDK）**；
- `C:\Program Files\dotnet\shared` 仅有 `Microsoft.NETCore.App`（6.0.16 / 8.0.21），
  无 `Microsoft.WindowsDesktop.App`；
- `where.exe dotnet` 只命中 `C:\Program Files\dotnet\dotnet.exe`；
- `D:\L4D2_Work\dotnet` 下只有 `shared\Microsoft.WindowsDesktop.App\8.0.34`（运行时，
  无 sdk 目录、无 dotnet.exe），设置 `DOTNET_ROOT` 指向它也 `--list-sdks` 为空；
- 无 MSBuild / csc 在 PATH；`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`
  为 C# 5 编译器，无法编译本 net8 工程。

结论：**本机当前无法完成 `dotnet build`**，本次交付为「可编译源码 + 本编译步骤」，
待装上 .NET 8 SDK 后按上面命令即可编译，未声称已编译成功。

> 2026-12-11 补充：dotnet SDK 仍未安装，net8 `dotnet build` 依旧跑不了；但同一套
> 源码已可走本节「备选路线：net48 用 csc.exe 直编」实编出可运行 exe，编译与自检
> 记录见 `reports\r517_csharp_net48_build.md`。

## 三、使用说明

启动后顶部先确认「工作区根」（默认自动向上探测含 `tool\build_all_15maps.ps1` 的目录，
可手改或浏览），Shell 默认 `powershell.exe`（Windows 自带，与脚本兼容；若确需 PowerShell 7，
请填 `pwsh.exe` 的真实安装路径，不要填只有应用执行别名的 `pwsh`，否则重定向 stdio 启动可能报
“系统无法访问此文件”）。

界面分两种模式（页签切换）：

### 模式 1：批量构建（默认五类 15 图；勾选 bridge 则 18 图）

- 左侧目录树勾选要跑的类型（island / wheat / maze / highrise / metro / bridge，至少一类）；
- 填 `-OutRoot`（默认 `D:\L4D2_Work\ALL15_gen`）、`-Tag`（空=稳定名 all15_<type>_cN）、
  `-ManifestPath`（空=默认 reports\build_manifest.json）；
- 开关：NoCompile / ReuseArtifacts / NavGenerate(默认开) / NavReuse / SkipUnchanged /
  ElevatorFixLenient；
- 点「启动构建」，日志区实时滚动，进度条跟随脚本输出的 `##PROG|百分比|阶段` 行；
- 点「停止（杀进程树）」用 `taskkill /PID <pid> /T /F` 杀掉 pwsh 及其全部后代
  （node / python / vbsp 等），不会留孤儿进程。

### 模式 2：单类三关（`build_type_campaign.ps1`）

- 选 `-Type`（六类，含 bridge）、填 `-Name`（英文/数字/下划线/短横）、`-Center`（默认
  22.8170,108.3665）、`-OutDir`（空=脚本默认 maps）；
- `-Weather` 天气：auto / clear / overcast / rain / storm / snow；
- `-TimeOfDay` 时段：auto / day / dusk / night / predawn；
- 开关：Compile(默认开) / Package / Install / ReuseArtifacts / NoCompile / Force /
  NavGenerate / NavReuse / SkipUnchanged / ElevatorFixLenient；
- Compile / NoCompile / ReuseArtifacts 三者互斥，勾选会自动互相取消。

### 关于「随机种子 / 关卡数」（重要，不要误解）

- **随机种子**：两个 ps1 脚本的参数块里都**没有** `-Seed`，脚本链不接受种子参数，
  界面只做只读说明，**不会向脚本传任何自造的种子参数**；
- **关卡数**：两类脚本都固定产出 c1/c2/c3 三关，参数块无关卡数参数，界面只读显示。
- 「地图尺寸」对应脚本真实参数 `-Radius`（半径米，0=不传，交脚本安全水位）；
  「天气」对应单类脚本 `-Weather`（批量脚本不透传天气）。

逐项参数名、类型、默认值、取值域见同仓库 `docs\参数对照表.md`。

## 四、安全边界（硬约束）

- 本工程不改 `tool\` 下任何地图生成脚本；
- 不主动启动游戏、不运行 vbsp/vvis/vrad/navgen；这些由用户在脚本链内触发；
- 同一时刻只允许一个构建任务：运行中「启动」按钮禁用，「停止」可杀整棵进程树；
- 删除文件一律走 `tool\recycle_delete.ps1`（本控制台不删任何文件）；
- git 提交只 `git add` 本目录新建文件，禁止 `git add -A`；`bin\`、`obj\` 不入库。

## 五、与旧 GUI 的对应关系

| 旧 mapgen-gui.ps1 | 本 C# 控制台 |
| --- | --- |
| 类型卡片 / 三关列表 | 左侧 TreeView（六类 × 三关 = 18 图，含 bridge） |
| 填参 + Start-Tool 拉起 pwsh | 参数页签 + BuildLauncher.Start |
| 轮询日志文件解析 ##PROG | 异步 stdout 行读 + 正则解析 ##PROG |
| （旧版无可靠停止） | taskkill /T /F 杀进程树 |
| 命令行回显 | 日志首行打印完整命令，便于核对参数 |

## 六、R563 直出页（2026-12-16 接入）

第三页签「R563 直出（coord2map）」接的是新的生成器链路，与前面两页的旧脚本互不影响：

- ① **只生成 VMF**：`node tool\coord2map.mjs --center --radius --seed --name --no-osm --terrain proc [--metro|--island|--farm|--maze] [--flat-ground] --out <目录> --no-compile`
- ② **编译 + 静态门禁（不起游戏）**：`pwsh tool\chain_first_map.ps1 -Vmf <图>.vmf -OutDir <目录>\work -Name <图名> -SkipShots`
- ③ **完整链**：同上但不带 `-SkipShots`，会装图、起游戏、跑 216 机位实拍并出评分（40–60 分钟）。

为什么单独一页：旧两页的参数（`-Type/-Weather/-TimeOfDay`）来自 `build_all_15maps.ps1` / `build_type_campaign.ps1`；
新链的入参是 中心/半径/种子/主题/平地，形状完全不同。硬塞进 `BuildOptions` 会让参数表越来越歪，
所以走 `BuildLauncher.StartRaw(exe,args,repoRoot)` 这条瘦接口，日志/退出码/停止逻辑与旧页共用。

几个容易踩的点（都写进了界面提示）：

- 城市/地铁/迷宫必须勾 `--flat-ground`：不压平时地形格子会把街区切成一级级台地，nav 会碎成几百个分量，主连通率掉到 0.87；
- 同 种子 + 同参数 = 逐字节相同的 VMF（已实测 sha256 一致），换图就换种子；
- 门禁口径：`UNKNOWN` 不算 `PASS`；阈值只许收紧，改阈值要走判据文件 `reports\r517_criteria.json`。
