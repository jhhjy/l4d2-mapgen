# L4D2 随机地图生成器 · C# 桌面控制台（`Console/`）

单文件 WinForms 控制台（`L4D2MapGenConsole.cs`，全中文注释、零第三方依赖），
用 .NET Framework 自带的 `csc.exe` 编译，不引入解决方案工程、不做便携包。

## 编译

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File Console\build.ps1
# → Console\bin\L4D2MapGenConsole.exe（bin/ 与 *.exe 都在 .gitignore 里，只入库源码）

# 可选参数：命令行给「工作根目录」（不给就用默认 D:\L4D2_Work\_r563_final）
Console\bin\L4D2MapGenConsole.exe D:\L4D2_Work\_console_smoke
```

子进程超时统一按「秒」计（`RunProc(..., timeoutSec)` 内部换算成毫秒），与 `tool\batch15.ps1` 的秒数对齐。

## 界面能做什么

| 区域 | 内容 |
|---|---|
| 顶部 | 仓库根（默认 `D:\L4D2_Work\repo`）/ 工作根（默认 `D:\L4D2_Work\_r563_final`）可改；「刷新状态」重读磁盘 |
| 表格 | 15 张图（5 主题 × 3 关：city / metro / island / wheat(farm) / maze）；**种子、类型、尺寸(m) 三列可直接改**；状态 / gate_full 分数 / nav.main_ratio / 36 帧均值 / 最近完成时间 五列由磁盘证据自动填 |
| 按钮 | 「一键：生成 → 编译 → 静态门禁」（用表格参数，~1 分钟）/「一键全链：生成 → 编译 → nav → 36 实拍 → gate_full」（~13 分钟）/「停止」/「打开产物目录」/「查看最新日志」 |
| 进度 | 状态标签显示 `运行中：<图名> · <阶段>`，进度条走跑马灯；日志窗口实时滚动子进程 stdout/stderr |

## 两条链各做什么（与 `tool/batch15.ps1` 同一套步骤、同一套脚本）

1. **静态链**（`生成 → 编译 → 静态门禁`）
   `node tool\coord2map.mjs …`（按类型自动拼参数：metro 走 `--no-terrain --metro`；city/maze/farm 加 `--flat-ground`；
   island/farm/maze 加 `--street-world`；island 额外跑 `tool\sanitize_vmf.py`）→ `tool\build.ps1`（vbsp → vvis → vrad）→ `tool\gate.ps1`（静态 24 项，写 `gate_static.json`）。
2. **全链**（在上面之后继续）
   `mk_navgen.py` + `r526_navgen.ps1`（实机 nav_generate）→ `navtool.py`（nav_stats.json）→
   `tool\mk_plan_nav.py`（非城市主题现场生成 36 机位计划；城市沿用固定计划）→ `mk_chain36.py` + `r526_shoot36.ps1`（36 帧实拍）→
   `tool\lightprobe\shot_score.py` → `tool\gate.ps1`（全量 24 项，写 `gate_full.json`）。

## 纪律

- **单实例**：同一时刻只允许一个任务在跑；起 nav / 实拍前自动等 `left4dead2` 退出（最多 10 分钟），与批跑脚本同一口径。
- 旧 36 帧在重拍前自动 `Move` 到 `D:\L4D2_Work\_r563_archive\`（不永久删除）。
- 子进程参数/超时与 `tool/batch15.ps1` 对齐：nav timeout 迷宫/海岛 1500 s、其余 700 s。
- 表格里的 种子/类型/尺寸 只影响控制台自己跑的链；`tool/batch15.ps1 -Only N` 仍按它内置的 15 图规格跑（默认值与表格一致）。