# R288 一致性与完整可用性核查报告

日期：2026-12-02（Asia/Shanghai）｜执行环境：`client:<redacted>`（Windows / <HOST>）
结论口径：本报告所有数字都来自本轮实跑或文件系统直读，逐条在第五节标注来源。

## 0. 结论速览

| 问题 | 判定 | 一句话依据 |
|---|---|---|
| 桌面 / 工程 / 会话 是不是同一份？ | **是** | 桌面 lnk 指向 `<工作区>\地图生成器.exe`；启动器每次现读 `tool\mapgen-gui.ps1`，exe 内不含源码副本；会话目录 0 文件 |
| 版本是否一致？ | **是（已收口）** | 界面、`VERSION.json`、exe 文件属性三处统一为 `v1.1 / 20261202-R288` |
| 内容是否实时同步？ | **是（三重保障）** | 启动器现读 + 标题显示源码时间戳 + 开窗完整性自检 |
| 完整性够不够？ | **够（主链 9 文件齐全）** | 15/15 图 NAV、5.1 语法 0 错、依赖全在 |
| 实际可用程度？ | **metro 类可端到端出可玩三关** | 三关 BSP 110 秒出齐、BOT 自主击杀、桌面路径实测零残留 |

R288 之前存在的**三处不一致已全部清零**：版本串停在 `20261128-R001`、`tool\` 下的孤儿 exe、`D:\L4D2_Work\R150_release` 的 11-29 完整旧副本。

## 1. 三方一致性对照

| 对象 | 实体 | 证据 |
|---|---|---|
| 桌面入口 | `C:\Users\<user>\Desktop\L4D2地图生成器.lnk`（1,982 B） | TargetPath = `…\default-workspace\地图生成器.exe`，WorkingDir = 工作区，目标存在 |
| 工程主链 | `…\default-workspace\tool\mapgen-gui.ps1`（82,514 B / 1,783 行 / 12-02 16:07） | 桌面拉起后窗口进程 `PATH=C:\WINDOWS\system32\WindowsPowerShell\v1.0\powershell.exe`，即 5.1 现场加载这份源码 |
| 会话副本 | `C:\Users\<user>\Doubao\chats\2026-12-02\new-chat-7` | **0 个文件**，不存在实体副本，一致性天然成立 |

关键结构性事实：`地图生成器.exe`（317,440 B）只是**壳**。源码里 `root = AppDomain.CurrentDomain.BaseDirectory`、`gui = root\tool\mapgen-gui.ps1`，用 `-File` 拉起，**没有把 GUI 打包进 exe**。所以"改源码立即生效"不是承诺，是结构决定的。

## 2. 实时同步：三重保障

1. **现读**：每次启动都重新解析 `tool\mapgen-gui.ps1` 与 `VERSION.json`，不读缓存、不读副本。
2. **可视**：界面副标题第三段是 `源码 MM-dd HH:mm`，直接取 `$PSCommandPath` 的 LastWriteTime。改代码→时间变，肉眼即可判断"跑的是不是最新那份"。
3. **兜底**：`Add_Shown` 首行执行 `Test-GeneratorIntegrity`，检查主链 6 文件；齐全写 `完整性自检 ✅ 主链齐全`，缺件写 `❌ 缺少：…` 并弹「生成器完整性自检」窗口。

正向证据：`reports\r288_after_sync.png`（桌面路径启动，标题 `v1.1`，副标题 `v1.1 · 20261202-R288 · 源码 12-02 16:07`，运行日志 `完整性自检 ✅ 主链齐全 · 源码更新于 12-02 16:07`）。

反向证据：临时移走 `tool\render-preview.ps1` 再启动 → 运行日志 `完整性自检 ❌ 缺少：预览渲染`，并枚举到该进程可见顶层窗口 2 个：`生成器完整性自检`、`现实坐标 → 求生之路2 地图生成器 v1.1`；`finally` 还原，0 残留。截图 `reports\r288_negtest_missing.png`。

## 3. 完整性清单

| 文件 | 尺寸 | 修改时间 | 作用 |
|---|---|---|---|
| `tool\mapgen-gui.ps1` | 82,514 B | 12-02 16:07 | 界面主脚本 |
| `tool\build_type_campaign.ps1` | 23,524 B | 12-02 15:29 | 三关构建器 |
| `tool\coord2map.mjs` | 554,456 B | 12-02 15:54 | 地图生成核心 |
| `tool\nav_generate_map.ps1` | 19,543 B | 12-02 15:38 | NAV 生成器 |
| `tool\render-preview.ps1` | 7,776 B | 10-21 18:24 | 预览渲染 |
| `tool\make_maze_alone.py` | 194,422 B | 11-30 11:34 | 迷宫专用生成 |
| `tool\app.ico` | 310,462 B | 10-09 09:51 | 图标（重编译时嵌入） |
| `VERSION.json` | 514 B | 12-02 16:08 | 唯一版本源 |
| `地图生成器.exe` | 317,440 B | 12-02 16:08 | 无控制台启动器 |

- **语法面**：`powershell.exe` 5.1 Parser 解析 `mapgen-gui.ps1` → **ERRORS=0**（这是启动器真正调用的解释器，不是 pwsh 7）。
- **NAV 覆盖**：工程侧 **15/15**、游戏侧 **15/15**。本轮把游戏侧 `skyscraper_c3.nav`（3,360,887 B）复制进 `maps\campaign`，与源同 SHA256（`F3365D8D…`），补上工程侧最后一个缺口。
- **exe 身份**：`FileVersion=1.1.0.0`、`ProductVersion=v1.1 / 20261202-R288`、`Company=Doubao + DSH`；内嵌图标可提取（32×32），SHA256 `714DFA7F…CE57D7C`。

### 旧副本治理（不删除、可回滚）

| 处理 | 对象 | 处理方式 |
|---|---|---|
| 移入作废区 | `tool\地图生成器.exe`（33,280 B / 11-13、无版本信息、全库无引用） | → `tool\_obsolete\地图生成器_20261113_作废勿双击.exe` |
| 移入作废区 | 根目录 `地图生成器-demo.exe`（370,176 B / 11-24 旧迷宫 demo） | → `tool\_obsolete\地图生成器-demo_20261124_旧迷宫demo.exe` |
| 加标记 | `D:\L4D2_Work\R150_release\L4D2MapGenerator-v1.0\`（11-29 完整旧快照，GUI 仅 77,582 B） | 新增 `_此副本已过期_请用桌面快捷方式.md`，**副本内容一字未改** |

作废区附带 `README_作废说明.txt`，写清每件的来历与"双击会报找不到 GUI 源码"的具体失败方式。

## 4. 可用程度（实测，不是推断）

- **端到端出 BSP**：`-Type metro -Name r287_e2e -OutDir D:\L4D2_Work\R287_e2e -Radius 0 -Compile`，三关 BSP `6,011,176 / 9,114,988 / 7,705,388 B`，VMF `2,328,502 / 3,306,123 / 2,871,991 B`，15:46:30→15:48:20 共 110 秒，`EXIT_CODE=0`。
- **NAV 可用**：三个不同来源 BSP 上跑通（`metro_c1` 副本 3,418,890 B、`r148_hr_pack_c1` 2,828,480 B、`r287_e2e_c2` 3,497,149 B），双哈希全 True。
- **BOT 真走**：间隔 14 秒两图显示「Coach 杀死了 Smoker」→「Coach 杀死了 Hunter」，玩家全程未开枪。
- **桌面路径**：`cmd /c start` 脱离进程树启动 → `WINDOW_FOUND=true`、进程为 5.1、`RESIDUE_GUI=0`。

### 仍未收口（明确不宣称完成）

1. island / wheat / maze 三类尚未在生成器里跑过"编译 + 打包"（只有 metro 全链路闭环）。
2. 三关 `vrad` 仍是 `-fast`，光照低于 15 图成品标准。
3. `maze_alone` BOT 到台 2/3 是"几何贴引擎下限"的已知限制（唇口 nav ≈18 < 碰撞盒 32），需台面+梯段重设计。
4. `metro_campaign` / `skyscraper_campaign` 的 mission `"Name"` 仍带下划线，引擎每次启动告警 12 条，方案已定但未执行。
5. GitHub 源码仓库仍未初始化（工程目录无 `.git`）。

## 5. 数据来源对照

| 结论 | 来源 |
|---|---|
| 快捷方式目标与工作目录 | `WScript.Shell.CreateShortcut(...).TargetPath` 直读 |
| 窗口为 5.1、标题、零残留 | `tool\r288c_capture.ps1` 实跑输出（`GUI_PROCESS_PATH` / `WINDOW_TITLE` / `RESIDUE_GUI`） |
| 版本三段与自检通过 | `reports\r288_after_sync.png`（截图） |
| 缺件告警与弹窗 | `reports\r288_negtest_missing.png` + `EnumWindows` 枚举该 PID 可见顶层窗口 |
| 5.1 语法 0 错 | `[Parser]::ParseFile` 在 `WindowsPowerShell\v1.0\powershell.exe` 下执行，`ERRORS=0` |
| 各文件尺寸/时间 | `Get-Item` 直读（表格见第 3 节） |
| exe 属性与哈希 | `Get-Item.VersionInfo` + `Get-FileHash -Algorithm SHA256` |
| NAV 覆盖 15/15 | 逐名 `Test-Path` 双根（`maps\campaign`、`maps`）与游戏 `left4dead2\maps` |
| `skyscraper_c3.nav` 同哈希 | 复制前后 `Get-FileHash` 比对 True |
| metro 三关 110 秒 / BSP 尺寸 | `reports\r148_campaign_r287_e2e.json` 与 R287 构建日志 |
| BOT 击杀 | `reports\r287_bot_t0.png` / `r287_bot_t1.png` |
| 会话目录 0 文件 | `Get-ChildItem C:\Users\<user>\Doubao\chats\2026-12-02\new-chat-7` 计数 |

## 6. 回滚方式

改前备份：`D:\L4D2_Work\R288_sync_20261202-160500\`
含 `地图生成器.exe`（旧 316,928 B）、`L4D2MapGeneratorLauncher.cs`、`mapgen-gui.ps1`（80,361 B）、`VERSION.json`（381 B），以及本轮归档的两个孤儿 exe。
回滚 = 把这四个文件覆盖回工作区对应位置，`tool\_obsolete\` 里的两件移回原位，删除 `R150_release` 里的过期标记即可。

## 7. 本轮改动清单

| 文件 | 改动 |
|---|---|
| `tool\mapgen-gui.ps1` | 回退版本常量对齐；副标题加"源码时间"；新增 `Test-GeneratorIntegrity`；`Add_Shown` 首行接入自检 |
| `VERSION.json` | `1.0.0/v1.0/20261128-R001` → `1.1.0/v1.1/20261202-R288`，新增 `source_of_truth` 字段 |
| `tool\launcher\L4D2MapGeneratorLauncher.cs` | `AssemblyFileVersion 1.0.0.0→1.1.0.0`、`InformationalVersion→v1.1 / 20261202-R288` |
| `地图生成器.exe` | 用 csc 14.8 重编译（先编临时件实测拉起，再替换），316,928→317,440 B |
| `README-生成器-当前可用-20261128.md` | 全文重写到 v1.1 / R288，补 NAV 开关、编译恒开、自检、旧副本治理 |
| `maps\campaign\skyscraper_c3.nav` | 新增（从游戏侧复制，3,360,887 B） |
| `tool\_obsolete\` | 新增目录 + 2 个作废 exe + 说明 |
| `reports\r88_autopilot_state.md` / `r88_autopilot_plan.md` | 追加 R288 记录 |
