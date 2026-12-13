# r517 —— C# 桌面控制台 net48 csc 实编落地记录

日期：2026-12-11
范围：`tool\L4D2MapGenConsole\`，不动地图生成脚本，不启游戏，不做 git 提交。

## 一、结论

同一套源码走双轨：net8 SDK 路线（原 csproj，未动）与 net48 csc 直编路线（新增
`build_net48.cmd`）。本轮 net48 路线**真正编出可运行 exe**，csc 退出码 0，
警告 0、错误 0；`--selftest` 无界面自检实跑退出码 0，JSON 落盘并解析通过。

## 二、编译命令与产物

编译器：`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`，
版本 14.8.10001.0（for C# 5，.NET Framework 自带，无需 SDK）。

`build_net48.cmd` 内部执行的命令（脚本里原样）：

```
"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /target:winexe /platform:x64 /optimize /langversion:5 /out:bin\net48\L4D2MapGenConsole.exe /reference:System.dll /reference:System.Core.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Program.cs MainForm.cs BuildLauncher.cs Catalog.cs
```

- 产物：`tool\L4D2MapGenConsole\bin\net48\L4D2MapGenConsole.exe`
- 大小：34816 字节（34 KB），64 位 WinExe
- 编译时间：2026-12-11 14:04:00（干净重跑复现，退出码 0）
- 全量日志：`D:\L4D2_Work\_r517\csc_build.log`（912 字节，含编译器横幅与命令行）
- 警告数：0；错误数：0

## 三、selftest 实跑

入口加了 `--selftest <输出json路径>` 分支：带该参数不建窗体，只把类型清单、
参数表、脚本探测结果写成 JSON 后返回。

实跑退出码：**0**。

产物：`D:\L4D2_Work\_r517\csharp_selftest.json`（4091 字节，UTF-8，可被
`ConvertFrom-Json` 正常解析）。

JSON 内容摘要：

- repoRoot 探测命中：`C:\Users\<user>\Documents\agent-workspace\default-workspace`
- 脚本探测：`tool\build_all_15maps.ps1` 存在=true；`tool\build_type_campaign.ps1` 存在=true
- mapTypes=5：island / wheat / maze / highrise / metro（各带 c1/c2/c3 三关图名）
- weatherOptions=6：auto/clear/overcast/rain/storm/snow
- timeOptions=5：auto/day/dusk/night/predawn
- defaults：center=22.8170,108.3665；outRoot=D:\L4D2_Work\ALL15_gen
- parameterTable=28：反射 BuildOptions 全部公共实例字段（含默认值）

说明：本轮执行环境的沙箱只允许子进程写项目目录树，D: 路径由子进程写会被拒；
因此子进程先把 JSON 写到项目树 staging，再由父进程复制到 D: 目标。子进程代码
本身按给定路径直写，本机非沙箱环境按原命令可直接写 D:。

## 四、改了哪些语法点（逐条，net8 语义等价）

1. `ApplicationConfiguration.Initialize()`（net8 设计器生成，net48 无此 API）
   → `Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);`
   两条在 net8 下同样可用。
2. 可空引用标注 `?`（`Action<string>?`、`Process?`、`string?`、`object? sender`、
   `string?` 返回值）全部去掉，改普通声明；只影响可空警告，不改行为。
3. 目标类型 `new(...)`（C# 9，Catalog 天气/时段下拉项）→ 显式
   `new KeyValuePair<string, string>(...)`。
4. 只读自动属性 `{ get; }`（C# 6，Catalog.MapType 的 Key/Label/Levels）
   → 手写 readonly 后台字段 + get 访问器。
5. 表达式-bodied 成员（MakeCheck/MakeNum/RowLabel/IsRunning/CombinePath/Quote 等，
   C# 6）→ 常规方法体/属性体。
6. 字符串插值 `$"..."`（C# 6，进度阶段文字、已用秒数、失败退出码）
   → `string.Format` 与拼接。
7. 空条件运算符 `?.`（C# 6，`e.Node?.Parent`、`e.Node?.Tag`、`p?.WaitForExit`）
   → 显式 null 判断。
8. using 声明（C# 8，`using var dlg`、`using var p`）→ using 块。
9. 模式匹配 `is not Catalog.MapType mt`、`is { HasExited: false }`（C# 8/9）
   → `as` 转型 + null 判断、显式条件。
10. C# 7 元组返回 `(string exe, List<string> args)` 与解构
    → `Tuple<string, List<string>>` + Item1/Item2。
11. `out var lat/lon`（C# 7）→ 预声明 double 再 `double.TryParse`。
12. net48 缺失 API 替换：
    - `ProcessStartInfo.ArgumentList`（.NET Core 才有）→ 手动拼 `Arguments`
      字符串，含空格/引号参数走 `QuoteArg` 加引号；
    - `Math.Clamp`（.NET Core 才有）→ 本地 `Clamp0100`；
    - `Process.Kill(bool)` 重载（.NET Core 才有）→ 无参 `Kill()`；
    - `string.Contains(char)`（.NET Core 才有）→ `Contains(" ")`。
13. `Program.Main()` → `Main(string[] args)` 返回 int，加 `--selftest` 分支与
    手写极简 JSON 输出（不用 System.Text.Json，net48 没有）。
14. 去掉 `_process!` 空忽略运算符（C# 8）。
15. 四个源码统一补 UTF-8 BOM：legacy csc 无 BOM 按系统 GBK 读，中文字符串会
    乱码，BOM 让其按 UTF-8 解析。

注：原文件本来就是带大括号的 namespace，没有 file-scoped namespace，无需改。

## 五、net8 路线是否仍自洽

- `L4D2MapGenConsole.csproj` 未改动，仍为 net8.0-windows + WinForms + Nullable +
  ImplicitUsings；
- 所有改动都是向下兼容的 C# 子集替换，没有引入 net8 专属 API，也没有删掉 net8
  可用的行为；
- 本机无 dotnet SDK（`dotnet --list-sdks` 为空），`dotnet build` 本轮无法实跑，
  这一点如实说明，不声称 net8 已编译；装上 SDK 后按 README 第二节 `dotnet build`
  即可，源码与改动前语义等价。

## 六、边界与未做事项

- 未加 bridge 类型（按要求由维护方统一加，避免两边冲突）；Catalog 仍是数据驱动，
  加一条即扩类，README 已写明。
- 未启游戏、未跑 vbsp/vvis/vrad/navgen、未改 tool\ 下任何脚本。
- 未做 git add；新文件清单见下，是否提交由用户决定。

本轮新增/改动文件：

- 新增：`tool\L4D2MapGenConsole\build_net48.cmd`
- 改动：`Program.cs`、`MainForm.cs`、`BuildLauncher.cs`、`Catalog.cs`、`README.md`
- 未动：`L4D2MapGenConsole.csproj`、`build.cmd`、`.gitignore`
