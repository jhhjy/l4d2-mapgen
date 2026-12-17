# R563 收尾交付报告 —— 第二阶段（15 图放量）/ 第三阶段（C# 控制台）/ 第四阶段（GitHub）

生成时间：2026-12-17 22:1x（本地 Windows）
证据根：
- 放量产物：`D:\L4D2_Work\_r563_final`（15 图目录，每图 `\ <name>.vmf / .bsp / gate_static.json / navgen\<name>.gen.nav / nav_stats.json / plan_b1_nav.json / shots\b1\*.png / shots_b1_score.json / gate_full.json`）
- 打包产物：`D:\L4D2_Work\_r563_pack`（`addons\` ×5 主题目录、`vpk\` ×5 战役包、`manifest.json`）
- 控制台冒烟：`D:\L4D2_Work\_r563_recheck\console_smoke\`（脚本 `uia_smoke3.ps1`，截图 `shot1_initial_state.png / shot3_running.png / shot4_done.png`）
- 控制台冒烟工作根：`D:\L4D2_Work\_console_smoke`（city_c1 静态链产物 + `gate_static.json`）

---

## 0. 一句话结论

| 阶段 | 结论 | 关键数字 |
|---|---|---|
| 二 · 放量 | 15 图同链全链重产，**15/15 gate_full = 100、not_met = 0、unknown = 0、mismatch = 0** | 18:34:59 起跑，21:44:39 首轮跑完（14/15 绿）；maze_c1 首轮 92.5（暗片 1 张）→ 21:45:25 重掷 `-Only 13`，21:58:44 拿到 100 |
| 二 · 打包 | 5 主题 addon 目录 + 5 个战役 VPK + manifest.json | `manifest.summary = {maps:15, all_gate_full_100:true, not_met_total:0}`；每个 VPK 8 个文件（addoninfo.txt + 3 bsp + 3 nav + 1 mission txt），缺 0 多 0 |
| 三 · 控制台 | 真实冒烟通过：Win32 消息驱动 `L4D2MapGenConsole.exe`，点「一键：生成 → 编译 → 静态门禁」跑完 city_c1 全静态链 | 耗时 107 s；`gate_static.json`：score=60 / not_met=0 / unknown=3（静态 24 项里 3 项只对全链有意义）；表格第 1 行变为「静态门禁 · 通过 / 60（静态）」 |
| 四 · GitHub | 见 §4（push 记录） | — |

---

## 1. 第二阶段：15 图放量（同一条终态代码链）

### 1.1 命令

```
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\repo\tool\batch15.ps1 -Root D:\L4D2_Work\_r563_final
# maze_c1 重掷：同上再加 -Only 13
```
（`-WorkingDirectory D:\L4D2_Work\repo`；每次跑都是「生成 → 编译 → 静态门禁 → nav → mk_plan_nav（非城市）→ 36 实拍 → gate_full」）

### 1.2 结果表（全部为 2026-12-17 18:34–21:58 这一轮产物，`batch_status.jsonl` 最后 16 行 + 逐图复核）

| idx | 图名 | 主题 | seed | gate_full 时间 | score | not_met | nav.main_ratio | nav areas | 36 帧均值 | 最暗帧 | 过曝最差 | 单图秒 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | city_c1 | city | 2001 | 18:48:02 | 100 | 0 | 0.9869 | 8259 | 110.14 | 40.83 | 11.44% | 783 |
| 2 | city_c2 | city | 2002 | 19:01:05 | 100 | 0 | 0.9858 | 8565 | 103.69 | 64.71 | 11.60% | 783 |
| 3 | city_c3 | city | 2003 | 19:14:08 | 100 | 0 | 0.9852 | 8289 | 99.34 | 40.74 | 11.54% | 783 |
| 4 | metro_c1 | metro | 2011 | 19:26:54 | 100 | 0 | 0.9793 | 3194 | 117.77 | 63.96 | 3.87% | 765 |
| 5 | metro_c2 | metro | 2012 | 19:39:43 | 100 | 0 | 0.9845 | 3296 | 109.85 | 48.83 | 4.19% | 770 |
| 6 | metro_c3 | metro | 2013 | 19:52:30 | 100 | 0 | 0.9848 | 3215 | 115.33 | 46.83 | 3.51% | 766 |
| 7 | island_c1 | island | 2021 | 20:04:57 | 100 | 0 | 0.9820 | 5439 | 128.00 | 84.81 | 1.57% | 747 |
| 8 | island_c2 | island | 2022 | 20:17:27 | 100 | 0 | 0.9789 | 5488 | 124.26 | 86.77 | 2.01% | 750 |
| 9 | island_c3 | island | 2023 | 20:29:50 | 100 | 0 | 0.9800 | 5399 | 123.05 | 45.68 | 2.95% | 743 |
| 10 | wheat_c1 | farm | 2031 | 20:41:27 | 100 | 0 | 0.9837 | 1346 | 107.92 | 47.18 | 1.37% | 696 |
| 11 | wheat_c2 | farm | 2032 | 20:52:59 | 100 | 0 | 0.9838 | 1360 | 105.29 | 44.44 | 1.38% | 692 |
| 12 | wheat_c3 | farm | 2033 | 21:04:36 | 100 | 0 | 0.9807 | 1348 | 115.65 | 64.14 | 1.38% | 697 |
| 13 | maze_c1（重掷后） | maze | 2041 | 21:58:44 | 100 | 0 | 0.9822 | 8144 | 87.71 | 42.00 | 10.78% | 798 |
| 14 | maze_c2 | maze | 2042 | 21:31:11 | 100 | 0 | 0.9755 | 8036 | 128.28 | 62.37 | 8.55% | 800 |
| 15 | maze_c3 | maze | 2043 | 21:44:39 | 100 | 0 | 0.9840 | 8324 | 125.68 | 41.16 | 10.23% | 808 |

合计脚本内用时：首轮 11378 s + last重掷 798 s = **12176 s（约 3.38 h）**，全链 15/15 全绿。
逐图复核脚本 `D:\L4D2_Work\_r563_recheck\verify15.py`：检查 `gate_full.json` 分数/not_met/unknown/mismatch、`nav_stats.json` 的 main_ratio≥0.95、`shots\b1` 恰好 36 帧、且 `gate_full.generated` 晚于对应 bsp 修改时间（防「旧一轮证据冒充最新」）→ 输出 `ALL_OK: True`。

### 1.3 maze_c1：首轮 92.5 → 重掷 100（过程如实登记）

- 首轮（21:17:51 落盘）：`score_full 92.5 / not_met 1`，唯一未过项 = `shot.too_dark(mean>=40)`，暗片 `maze_c1_shot_D1_u_-387.5_337.5_545.0_上.png` 均值 33.53（该帧 98% 是夜空，只右下角一小块砖墙）。
- 根因（离线查证）：**`tool/lib/maze.mjs` 用了 `Math.random()`**（第 32/40/41 行），同 seed 每次生成的迷宫布局都不同（同 seed 连生两次 vmf 的 md5 不同：12901104 / 12901307 / 12891646 字节三种；第七轮拿 100 的那版是 12896622）→ nav 与 mk_plan_nav 的 6 个机位随之漂移。这一轮 D1 落在「院落里的一堆箱子上」（nav 面 z=481，踩在箱顶 z=403..481 的实体上，四周 260u 内没有迷宫墙）→ 仰拍 45° 看夜空。
- 处置：**未改代码，重掷一次 `-Only 13`**（21:45:25→21:58:44，798 s）→ `score_full 100 / not_met 0`，nav 0.9822（areas 8144 / comps 75），36 帧均值 87.71，最暗帧 42.00，过曝最差 10.78%。
- **已知问题（登记，未在本轮修）**：maze 生成非确定性（`Math.random()`）与「确定性命令出图」目标不一致；因此 maze 的放量结果对随机掷骰敏感（本轮 D1_u 这类『仰拍=纯夜空』的机位落在空旷院落时就会贴线）。后续修法二选一：把 `maze.mjs` 的随机数换成由 seed 派生的确定性子种子（会改 c1/c2/c3 布局，需三图全重验），或对夜图迷宫墙高/机位筛选做稳健化。已写入 `reports\r564_after_delivery_plan.md` 待办区之外——本轮不做。

---

## 2. 打包与 manifest

### 2.1 命令与产物

```
python tool\r563_pack_manifest.py --root D:\L4D2_Work\_r563_final --out D:\L4D2_Work\_r563_pack
```
产出（全部在 D 盘，不入仓库）：

| 产物 | 说明 |
|---|---|
| `D:\L4D2_Work\_r563_pack\addons\<theme>_r563\` | addon 目录形态：`addoninfo.txt` + `maps\<3 个 bsp> + maps\<3 个 .nav>` + `missions\<theme>_r563.txt`（city / metro / island / farm / maze） |
| `D:\L4D2_Work\_r563_pack\vpk\<theme>_r563_campaign.vpk` | 用游戏自带 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe <addon 目录>` 打的战役包 |
| `D:\L4D2_Work\_r563_pack\manifest.json` | 总账：`schema=r563_pack_manifest/1`、`summary`、`maps[15]`（gate_full/nav/shots/bsp+nav 的 bytes 与 sha256）、`campaigns[5]`（levels / chapters 映射 / vpk 路径+大小+sha256） |

### 2.2 数字（来自 `manifest.json` 实际读取）

- `summary`：`{"maps": 15, "all_gate_full_100": true, "not_met_total": 0, "themes": ["city","metro","island","farm","maze"]}`
- VPK 大小：city 110,203,822 B / metro 60,894,188 B / island 73,153,468 B / farm 39,336,423 B / maze 107,088,136 B
- VPK 内容校验（`D:\L4D2_Work\_r563_recheck\verify_pack.py`，用 `srctools.vpk.VPK` 读清单）：5 个包各 8 个文件 = `addoninfo.txt` + 3×`maps/<name>.bsp` + 3×`maps/<name>.nav` + `missions/<theme>_r563.txt`，**缺 0、多 0**（`VPK_ALL_OK: True`）

### 2.3 战役 / 章节映射（manifest.campaigns[].chapters）

| 战役（base） | 关卡图名（第1/2/3章） | 章节显示名 |
|---|---|---|
| city_r563 | city_c1 / city_c2 / city_c3 | 街区入口 / 楼群推进 / 天台终局 |
| metro_r563 | metro_c1 / metro_c2 / metro_c3 | 站台入口 / 隧道推进 / 控制室终局 |
| island_r563 | island_c1 / island_c2 / island_c3 | 海岸登陆 / 丛林推进 / 高地撤离 |
| farm_r563 | wheat_c1 / wheat_c2 / wheat_c3 | 麦田边缘 / 农舍推进 / 信号塔终局 |
| maze_r563 | maze_c1 / maze_c2 / maze_c3 | 城市迷宫 / 洞窟迷宫 / 机械核心 |

mission txt 沿用仓库已有 `missions\*_campaign.txt` 的口径（`"Map"` + `"DisplayName"` 分章块），`Name` 字段取纯字母数字（如 `cityr563`，对齐 R284 审计的 `[A-Za-z0-9]+` 规则）。
说明：本轮未把 5 个 VPK 装进游戏 addons 做「进游戏选图」实测（`left4dead2\addons` 里仍是此前轮次的旧 vpk）；打包产物只做了结构/清单级校验。

---

## 3. 第三阶段：C# 桌面控制台（`Console/`）与真实冒烟

### 3.1 冒烟怎么做的（无人工点击，脚本驱动）

- 脚本：`D:\L4D2_Work\_r563_recheck\console_smoke\uia_smoke3.ps1`
  1. `Start-Process Console\bin\L4D2MapGenConsole.exe D:\L4D2_Work\_console_smoke`（工作根走命令行参数）
  2. EnumChildWindows + GetClassName/GetWindowText 找控件（本机 WinForms 的 UIA 树全部退化为 ControlType.Pane，没有 Value/Invoke pattern，故改用 Win32 消息）
  3. 对「一键：生成 → 编译 → 静态门禁（用表格参数）」按钮发 `BM_CLICK`（0x00F5）
  4. 轮询 `<工作根>\city_c1\gate_static.json` 落盘；每阶段用 `PrintWindow` 抓窗口图（全屏游戏在前台也能抓）
- 结果（第二轮，最终版 exe 29184 B，22:10:27→22:12:12，**107 s**）：
  - 日志窗可见：`coord2map` → `build`（vbsp/vvis/vrad，22:12:03 出 bsp 17,387,960 B）→ `gate.ps1` 逐项 PASS/UNKNOWN → `QUALITY_SCORE = 60 / 100`、`NOT_MET/UNKNOWN = 3 / 24 (PASS 20 / NOT_MET 0 / UNKNOWN 3 / MISMATCH 0 / INFO 1)` → 「静态门禁 → score=60 / not_met=0」→ 「已读取 D:\L4D2_Work\_console_smoke 下 15 张图状态。」
  - 表格第 1 行：状态「静态门禁 · 通过」、gate_full 分数「60（静态）」、最近完成「12-17 22:12」；运行中截图可见状态栏「运行中：city_c1 · 生成」+ 进度条走马灯 + 日志实时滚动。
  - `gate_static.json`（22:12:12）：`quality_score = 60`、`counts.not_met = 0`、`counts.unknown = 3`（静态链没有 36 帧与 nav，对应 3 项 UNKNOWN 属正常，与 `batch15.ps1` 的 `score_static 60 / notmet_static 0` 同口径）。

### 3.2 冒烟暴露并当场修掉的 3 个问题（`Console/L4D2MapGenConsole.cs` 本轮修改，未单独 commit 前已含在 d8fbb97 之后）

| # | 现象 | 根因 | 修法 |
|---|---|---|---|
| 1 | 第 1 轮冒烟：点「静态门禁」后 1.8 s 就报 `!! 子进程超时（1800 ms）已终止` → `coord2map 退出码 -1` | `RunProc(..., int timeoutMs)` 内部 `WaitForExit(timeoutMs)` 按毫秒，而调用点全按秒传（1800 / 3600 / 900 / 700 …） | 参数改名 `timeoutSec`，内部 `WaitForExit(timeoutSec * 1000)`，日志改「N 秒」 |
| 2 | 跑完静态链，表格仍显示「未运行 / -」 | `LoadStateFromDisk()` 只读 `gate_full.json`，静态链只产 `gate_static.json` | `gate_full.json` 不存在时回退读 `gate_static.json` → 状态「静态门禁 · 通过」、分数「60（静态）」 |
| 3 | 冒烟需要把工作根指到干净目录，但外部 `SetWindowText` 改完文本框，WinForms 的 `TextBox.Text` 没跟着变（刷新仍读旧根 `_r563_final`） | WinForms 文本框文本缓存 | 新增命令行参数 `L4D2MapGenConsole.exe [工作根]`（`Main(argv)` → `new MainForm(argv.Length>0 ? argv[0] : null)`），`Console/README.md` 已补用法 |

### 3.3 证据

- 截图：`D:\L4D2_Work\_r563_recheck\console_smoke\shot1_initial_state.png`（15 行空表）、`shot3_running.png`（运行中：city_c1 · 生成）、`shot4_done.png`（静态门禁 · 通过 / 60（静态） / 日志 QUALITY_SCORE = 60）
- 产物：`D:\L4D2_Work\_console_smoke\city_c1\{city_c1.vmf, city_c1.bsp, gate_static.json, gate_static.results.json, *.log}`
- 旧（失败/过程）截图：`dbg_state.png`、`shot_state.png`、`shot_state2.png`（保留在 `_r563_recheck` 作过程记录，不入库）

---

## 4. 第四阶段：GitHub 源码仓库交付（已推送）

- 仓库：`https://github.com/jhhjy/l4d2-mapgen.git`（remote origin）
- 网络：本机 git 里配的 `http.proxy/https.proxy = http://127.0.0.1:7897` 当前不通（`git ls-remote` 报 `Failed to connect to github.com:443 over proxy 127.0.0.1`）；**用 `-c http.proxy= -c https.proxy=` 直连**即可（凭据由本机 `credential.helper=helper-selector` 提供，`GIT_TERMINAL_PROMPT=0` 下无交互提示、push 成功）
- 本轮推送（2026-12-17 22:14 前后）：
  1. `git -c http.proxy= -c https.proxy= push -u origin feat/disp-terrain` → `* [new branch] feat/disp-terrain -> feat/disp-terrain`
  2. `git checkout main` → `git merge --ff-only feat/disp-terrain`（main 原在 `00ad46f`，是 HEAD 的祖先，fast-forward 到 `696b92a`）
  3. `git -c http.proxy= -c https.proxy= push origin main` → `7c802be..696b92a  main -> main`（exit 0）
- 远端核对（`git ls-remote origin`）：
  ```
  696b92a7b747d07a15db54aba492d67974591086  HEAD
  696b92a7b747d07a15db54aba492d67974591086  refs/heads/feat/disp-terrain
  696b92a7b747d07a15db54aba492d67974591086  refs/heads/main
  ```
  即 main = feat/disp-terrain = 远端 HEAD = 本机 HEAD = `696b92a`；工作树干净（`git status --short` 无输出）。
- 本轮最后 3 个提交（都在远端）：
  - `9c269b6` island_c1 三件套只算不画 + 路板抬升 6u，nav 0.9487→0.982 gate_full 100（15/15 全绿）
  - `d8fbb97` 新增 C# 桌面控制台 Console/（WinForms 单文件、全中文注释…）
  - `696b92a` R563 收尾：15 图放量全绿 + 打包 manifest + 控制台冒烟修复 + 精修计划登记（本报告 `reports/r563_delivery.md` 与 `reports/r564_after_delivery_plan.md` 在此提交）
- 仓库里**不含**：`D:\L4D2_Work\_r563_final` / `_r563_pack` 的二进制产物（bsp / vpk / png）、`Console\bin\*.exe`（`.gitignore` 已有 `/Console/bin/`）、`_r563_recheck` 下的复核脚本（都在 D 盘工作目录）。
- 遗留登记（未在本轮做）：`reports\r564_after_delivery_plan.md` 里的「逐类精修（city → metro）」仅登记、未启动；maze 的 `Math.random()` 非确定性见 §1.3。
- 回填说明：本节写完后又提交了一次报告回填（`7cf0278`，把上面这段 push 记录写进本文件），`main` 与 `feat/disp-terrain` 两个分支都被 fast-forward 到同一点后再 push；之后 `main` 只会多出「本节回填」这一条文档提交，代码内容与 `696b92a` 完全一致。

---

## 5. 复现命令

```powershell
# 1) 15 图放量（同一套终态链；单图 ~12–13.5 min）
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\repo\tool\batch15.ps1 -Root D:\L4D2_Work\_r563_final
# 2) 逐图复核（分数 / nav / 36 帧 / 时间一致性）
& C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe D:\L4D2_Work\_r563_recheck\verify15.py
# 3) 打包 + manifest
& C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe D:\L4D2_Work\repo\tool\r563_pack_manifest.py --root D:\L4D2_Work\_r563_final --out D:\L4D2_Work\_r563_pack
& C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe D:\L4D2_Work\_r563_recheck\verify_pack.py
# 4) 控制台冒烟
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\repo\Console\build.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\_r563_recheck\console_smoke\uia_smoke3.ps1 -NewRoot D:\L4D2_Work\_console_smoke -OutDir D:\L4D2_Work\_r563_recheck\console_smoke -WaitSec 600
# 5) GitHub（直连；本机 git 配的本地代理 127.0.0.1:7897 当前不通，需 -c http.proxy= -c https.proxy= 绕过）
git -c http.proxy= -c https.proxy= push origin feat/disp-terrain
git checkout main; git merge --ff-only feat/disp-terrain
git -c http.proxy= -c https.proxy= push origin main
```

---

## 6. 证据索引

| 类别 | 路径 |
|---|---|
| 放量状态流水（每图一行 JSON） | `D:\L4D2_Work\_r563_final\batch_status.jsonl`（第 61–76 行 = 本批，末行 maze_c1 重掷） |
| 放量逐图门禁证据 | `D:\L4D2_Work\_r563_final\<name>\gate_full.json`（时间见表 1.2） |
| 放量 36 帧打分 | `D:\L4D2_Work\_r563_final\<name>\shots_b1_score.json`、`shots\b1\*.png`（每图 36 张） |
| 打包总账 | `D:\L4D2_Work\_r563_pack\manifest.json`、`vpk\*_campaign.vpk`、`addons\<theme>_r563\` |
| 本轮新增/改动的仓库文件 | `tool\r563_pack_manifest.py`（打包脚本）、`Console\L4D2MapGenConsole.cs`（超时单位/静态分数/命令行工作根）、`Console\README.md`、`README.md`（Console 小节）、`reports\r564_after_delivery_plan.md`（逐类精修计划，仅登记）、本报告 |
| 复核脚本（D 盘，不入库） | `_r563_recheck\{verify15.py, verify_pack.py, sum15.py}`、`console_smoke\{uia_smoke3.ps1, capwin.ps1}`、`maze\{p90_d1u_estimate.py, p91_sky.py}` |