# L4D2 随机地图生成器（Left 4 Dead 2 程序化战役地图）

把现实坐标/随机地形变成可玩的 L4D2 三关战役：一条命令生成 VMF → 编译 BSP → 生成 NAV →
打包 VPK → 装进游戏。仓库同时维护 15 张战役图（五类 × 三关）作为回归样本。

当前形态：**命令行 + 桌面控制台**（`地图生成器.exe` 是本地构建产物，不入库）。最终目标是把
生成器做成可开源的桌面控制台，源码放 GitHub，不提供便携包；所有代码带中文注释。

## 目录结构（只列入库部分）

```
tool/
  coord2map.mjs              主生成器：OSM/随机地形 → VMF（最大单文件，约 574 KB）
  lib/                       生成器模块：地形、城市升级、地铁、VMF 清理等
  make_maze_alone.py         迷宫三关专用生成器（Python）
  build_type_campaign.ps1    单类三关战役构建器（VMF → vbsp → vvis -fast → vrad -fast -both → 可选 NAV）
  build_all_15maps.ps1       五类 15 图统一入口（循环调用上一行，汇总 JSON）
  build_campaign.ps1         单图构建器（vvis + 正式档 vrad）
  fix_lighting_both.ps1      光照重烘器（vbsp → vvis -fast → vrad -fast -both，强制校验 lightmap）
  nav_generate_map.ps1       进游戏跑 nav_generate 生成 .nav（键控 F7，需前台窗口）
  pack_campaign_vpk.ps1      只读 staging 打包战役 VPK（不重编译，避免把 NAV 作废）
  audit_15maps.mjs           15 图三方一致性审计（工程 ↔ 游戏 ↔ VPK 包内）
  r88_lock.ps1               双会话并发锁（Claim / Beat / Release / Status）
  planner/                   早期关卡规划器（含 out/ 生成产物，已在 .gitignore 排除）
missions/                    战役入口（island / wheat / maze / metro / skyscraper 五份 .txt）
materials/                   自定义材质定义（.vmt 入库；.vtf 贴图因体积与版权不入库）
```

## 构建前置

1. Left 4 Dead 2 正版客户端 + SDK 工具（`vbsp.exe` / `vvis.exe` / `vrad.exe` / `vpk.exe`）。
2. Node.js 22（`.mjs` 工具链）、PowerShell 7（构建脚本）、Python 3（迷宫生成器）。
3. 约定路径：游戏根 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`；重型临时目录
   `D:\L4D2_Work`（staging / 备份 / 截图，全部不入库）。

## 第三方工具（仅开发期使用，不入库）

**HammeRR**（Rust + wgpu + 内置 MCP 的 Source 地图编辑器）在本仓库里只承担一个角色：
**不启动游戏、不编译，直接把 VMF 按世界坐标渲染成图**，用于改完地形/道具后快速看形状与贴图。
它替代不了 vbsp/vvis/vrad，也替代不了雾与光照的最终验收。

```powershell
pwsh tool/r505_hammerr_shots.ps1  -Vmf <map.vmf> -ShotsJson <shots.json> -OutDir <dir>  # 出图
pwsh tool/r505_hammerr_checks.ps1 -Vmf <map.vmf> -OutDir <dir>                          # 编译前体检
```

安装步骤、三个必踩的前置（命令行开文档无效 / VMF id 重复 / 材质在 VPK）、能力边界与取舍，
见 `docs/third_party/hammerr.md`。编辑器二进制与抽取出的材质内容包全部留在
`D:\L4D2_Work\_hammerr\`，仓库只收录封装脚本与文档。

## 桌面控制台（C# 单文件）

### Console/ —— 十五图批跑控制台（R563 终态版）

`Console\L4D2MapGenConsole.cs`（WinForms 单文件、全中文注释、零第三方依赖，详见 `Console/README.md`）：

- 列出 15 张图（5 主题 × 3 关），**种子 / 类型 / 尺寸(m)** 三列可直接改；
- 两个一键入口：「生成 → 编译 → 静态门禁」（用表格参数，约 1 分钟）与「生成 → 编译 → nav → 36 实拍 → gate_full」（全链，约 13 分钟）；
- 表格实时显示每图 gate_full 分数、nav.main_ratio、36 帧均值、状态与最近完成时间（读 `gate_full.json` / `nav_stats.json` / `shots_b1_score.json` / `batch_status.jsonl`）；
- 日志窗口实时滚动子进程输出；「打开产物目录」/「查看最新日志」；
- 单实例纪律：同一时刻只跑一个任务，起 nav / 实拍前自动等 left4dead2 退出（与 `tool\batch15.ps1` 同口径）。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File Console\build.ps1
# → Console\bin\L4D2MapGenConsole.exe（bin/ 与 *.exe 不入库）
```

命令行批跑入口：`powershell -File tool\batch15.ps1 -Root D:\L4D2_Work\_r563_final [-Only 7]`（15 图放量就是它跑出来的）；
打包与总账：`python tool\r563_pack_manifest.py --root D:\L4D2_Work\_r563_final --out D:\L4D2_Work\_r563_pack`。

### tool\MapGenApp.cs —— 早期版

`tool\MapGenApp.cs` 是 WinForms 版控制台，单文件编译，不需要解决方案工程：

```powershell
# 用 .NET Framework 自带的 csc，产物落在工程根
csc /nologo /target:winexe /codepage:65001 /out:地图生成器-demo.exe /win32icon:tool\app.ico tool\MapGenApp.cs /r:System.Windows.Forms.dll /r:System.Drawing.dll
```

可执行文件是本地构建产物，不入库；入库的只有 `.cs` 源码与 `tool\app.ico`。界面标题栏的版本号
优先读 `VERSION.json`，文件缺失才回退到脚本内置串。

## 从零构建复现（一条龙）

克隆仓库后，在**工程根**依次执行：

```powershell
# 0) 自检：五类三关全部能出 VMF（不编译，约 20 秒，用来确认工具链就位）
pwsh -File tool\build_all_15maps.ps1 -NoCompile -Tag selfcheck

# 1) 全量 15 图：生成 → 编译 → NAV → 打包（五类各三关，约 70–90 分钟）
pwsh -File tool\build_all_15maps.ps1 -Tag mybuild

# 2) 一致性审计：工程源 ↔ 游戏目录 ↔ VPK 包内，三方比对
node tool\audit_15maps.mjs

# 产物建在工程之外时（-OutDir 指到别处），用 --src 追加源目录，可写多次
node tool\audit_15maps.mjs --src D:\L4D2_Work\myisland
```

产物与报告：

| 产物 | 位置 |
|---|---|
| VMF / BSP / NAV / VPK | `D:\L4D2_Work\ALL15_gen\<type>\` |
| 每类三关报告 | `reports\r148_campaign_all15_<type>_<Tag>.json` |
| 汇总（五类的 Exit / 耗时 / BSP·NAV·VPK 体积） | `reports\all15_<Tag>.json` |
| 审计总表 | `reports\inventory_15maps_<时间戳>.json` / `.md` |

单类调试（比全量快，改图时用这个）：

```powershell
# 只出一类三关，指定输出目录
pwsh -File tool\build_type_campaign.ps1 -Type island -Name myisland -OutDir D:\L4D2_Work\myisland -Compile -Package -NavGenerate

# 只出 VMF（不编译，秒级）
pwsh -File tool\build_type_campaign.ps1 -Type metro -Name mymetro -OutDir D:\L4D2_Work\mymetro

# 已有 BSP 只打包（避免重编译把 NAV 作废）
pwsh -File tool\pack_campaign_vpk.ps1 -Type island -Base island -SourceDir D:\L4D2_Work\myisland\maps\campaign

# 装进游戏 addons（-Force 表示覆盖同名包）
pwsh -File tool\pack_campaign_vpk.ps1 -Type island -Base island -SourceDir <绝对路径> -Install -Force
```

进游戏验证：

```powershell
# 直进指定图（跳过菜单，-condebug 输出 console.log）
"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe" -novid -console -condebug +map island_c1
```

> NAV 说明：`.nav` 只能靠游戏自带的 `nav_generate` 在引擎内烘焙，无法离线生成。所以
> `-NavGenerate` 会启动一次游戏、用键控触发 F7、读 `console.log` 判定完成，单关约 3.5–4 分钟，
> 三关 10–12 分钟——这是全链里**最固定的一段成本**，五类都一样。脚本运行期间会把 addons 里
> 的 11 个正式 VPK 临时改名为 `*.vpk.navhold`（避免旧 NAV 干扰），结束后自动还原；若你看到
> 遗留的 `.navhold` 后缀，说明上一次被中断，去掉后缀即可（下次运行也会自愈）。

## 五类三关（15 张回归样本）

| 类型 | 关卡 | 说明 |
|---|---|---|
| island | island_c1/c2/c3 | 海岛，热带植被 + 沙滩 + 山脊 |
| wheat | wheat_c1/c2/c3 | 麦田农场，阔叶树 + 谷仓 |
| maze | maze_alone(=c1)/c2/c3 | 迷宫仓库，室内为主 |
| metro | metro_c1/c2/c3 | 地下地铁，143–186 盏灯，主玩法在 z<0 |
| skyscraper | skyscraper_c1/c2/c3 | 城市高楼街道 |

## 已知限制（如实记录）

- 烘焙口径（R397 定稿）：`vbsp → vvis -fast → vrad -fast -both` 就是本项目定义的**正式档**，
  不是降级档；15 张成品里 13 张按此烘焙，maze_c2 提档 `-final`。`-final` 与 `-fast -both` 的
  差异只在 luxel 取值（室内图约 +10% 亮度），体积与覆盖面不变，耗时 +50%~130%。是否对室内/
  地下图全量提档仍待定。
- `build_type_campaign.ps1` 的编译段为 `vbsp → vvis -fast → vrad -fast -both`：能出可用
  lightmap，但 `-fast` 档在室内/地下图会有偏暗的出生室（metro_c3 实测近乎全黑），需要更好
  光照时用 `fix_lighting_both.ps1` 单图重烘或提档 `-final`。
- `nav_generate_map.ps1` 依赖前台窗口与键控（F7），锁屏或前台被抢时不可用。
- 生成器以 L4D2 官方素材为基础，不含任何第三方地图素材；`.vtf` 贴图与 `.bsp/.vpk` 产物不入库。
- VPK 内不含 `resource/`（stringtable），引擎会在控制台提示
  `missing stringtable dictionary, don't ship this way!!!`；官方既有成品包同样如此，实测不影响
  加载与游玩，归为已知噪声。

## 常见坑（踩过的，给后来者）

- **参数含空格路径必须自己加引号**：`Start-Process -ArgumentList` 不会替你转义，`D:\Left 4 Dead 2\` 会被拆成多个参数。
- **不要用 `Get-Content -Tail` 盯引擎持续写入的 `console.log`**：会挂死，改用 `FileStream` 按字节读增量。
- **`vpk.exe x` 不自动建目录**：抽取前先 `mkdir maps`。
- **PowerShell 正则数不了 VMF 实体**：`entity\s*\{[^{}]*\}` 无法处理嵌套，用 srctools 或专用解析器。
- **`0xFEEDFACE` 判断 BSP 魔数**：PowerShell 里是负 Int32，要用 4277009102 比较。
- **VBSP lump 表**：offset 从 8 起、每项 16 字节，按 16 步长读。

## 仓库范围（R466–R470 收敛）

公开库只收**入口可达闭包 + 现行 R300 以后工具 + 文档**，跟踪文件约 1,400 个；工作区里 44.9 GB 的
中途产物（maps / reports / references）与历史探针脚本留在本地，不入库。

- R466–R468 把 R1xx / R2xx / `_*` 三类共 **1,515 个**历史探针脚本**只从 git 索引移出**（`git rm --cached`），
  本地文件一个未删；规则写在 `.gitignore` 的三节里。
- 因此：克隆仓库后，若在旧文档里看到对 `tool/r1xx_*.py`、`tool/r2xx_*.py`、`tool/_*.py` 的引用，
  会指向**仓库中不存在**的路径——这是预期行为，那些脚本只用于当时的本地验证。
- 需要重跑历史探针时，从本地工作区副本取，或向作者索取。

## 许可证

MIT License，见 `LICENSE`。可以自由使用、修改、再分发（含商用），只需保留版权声明与许可声明；
作者不提供担保。由本仓库生成的地图产物（BSP / NAV / VPK）不受本仓库许可证约束，但其内含的
L4D2 官方素材版权归 Valve 所有，对外分发请遵守 Valve 的模组分发政策。
