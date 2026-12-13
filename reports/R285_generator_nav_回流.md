# R285 生成器 NAV 回流（战略转向落盘 + 第一个回流组件）

时间：2026-12-02 15:17–15:35
环境：本地 Windows（`client:<redacted>`，<HOST>）

## 本轮定位

用户指令：**"生成器生成地图比现在改地图内容更重要，尽量不要脱节。"**

本轮不改任何一张地图，而是把这条指令落成两件可执行的东西：

1. 计划层：写入"主线优先级"与回流判定标准，让后续每轮无法再"顺手"跑去做地图细节；
2. 代码层：给生成器补上 NAV 环节，把地图侧已验证的流程泛化成组件。

## 一、计划层已落盘

`reports\r88_autopilot_plan.md`：195,887 → **198,611 B**

新增章节「主线优先级（用户 2026-12-02 指令：生成器优先于逐图打磨）」，含三条：

- **P0 = 生成器本体**（`mapgen-gui.ps1` → `build_type_campaign.ps1` → `coord2map.mjs` / `make_maze_alone.py`）。生成器有缺口时地图细节一律顺延。
- **P1 = 回流**。判据只有一条：**换一张图、换一个坐标，这条逻辑还成立吗**。成立就是通用规则，当天写进生成器或落成 `tool/` 组件；不成立就只写报告。
- **P2 = 逐图视觉/细节**。降级为填充项。

并规定每轮简报必须回答一句：**本轮有没有产生可回流生成器的资产**。

backlog 新增第 0 项（最高优先）：生成器 NAV 缺口，写明现状与可复用来源。

## 二、代码层：新增通用 NAV 组件

`tool\nav_generate_map.ps1`：**19,644 B / 377 行**，全中文注释。

来历：`tool\r269_nav_generate.ps1`（8,588 B）的流程已在地图侧验证可用（maze_alone、metro 三图），但它是单图硬编码。本轮泛化为任意图可用。

能力清单：

- 参数化：`-Map` / `-BspPath` / `-ProjectRoot` / `-GameRoot` / `-WaitSeconds` / `-Force` / `-DryRun`
- 三道闸门：
  - 可用内存 < 2,200 MB 直接退出，不硬跑；
  - 启动前清残留游戏/编译进程，不并行；
  - 工程侧已有 NAV 时拒绝覆盖（需 `-Force`，覆盖前先备份到 `<nav>.bak-<stamp>`）
- **键控前读 console 确认无致命报错**（FATAL / Engine Error / Material not found 等 10 类）
- NAV 头校验：magic 必须是 `0xFEEDFACE`（4,277,009,102），offset 12 的 `bsp_size` 若与当前 BSP 不符，只补写 4 字节（NAV 数据不动，依 R269 结论）
- 收尾：关进程、删临时 cfg、删 stdin 占位文件
- `-DryRun`：只推断路径、不启动游戏、不写任何文件

## 三、实跑自检：一次通过

对象：`metro_c1` 的副本改名为 `navgen285_selftest`，**不碰 15 张正式图**。

命令：`nav_generate_map.ps1 -Map navgen285_selftest -BspPath D:\L4D2_Work\R285_selftest\navgen285_selftest.bsp -WaitSeconds 150`

结果（来源 `reports\navgen_navgen285_selftest_20261202-152100.json`）：

| 项 | 值 |
|---|---|
| `success` | true |
| NAV 体积 | 3,418,890 B |
| NAV SHA256 | `639DB8FCAC3CD505D878D3FF5831EE05E8DB9EF7678D9052AD479F62EDB459DB` |
| NAV 头 magic | 4,277,009,102（0xFEEDFACE） |
| NAV 头版本 | 16.0 |
| NAV 头 `bsp_size` | 14,020,877 = BSP 实际大小（一致） |
| BSP 字节增量 | 0（本次 nav_generate 未改 BSP） |
| 工程/游戏 NAV 同哈希 | true |
| 工程/游戏 BSP 同哈希 | true |
| 键控生效证据 | console 含 `NAVGEN285_KEY` 与 `NAVGEN285_DONE` |
| 键控前 console 闸门 | `CONSOLE_CLEAN[before_key]=true` |
| 耗时 | 15:21:00 启动 → 15:24:07 完成（约 3 分 7 秒） |

## 四、自检暴露的三个真问题（均已修）

1. **路径推断错**。先前按工程目录反推游戏侧路径（campaign 图 → `maps\campaign\`）。实测发现：游戏侧 15 图 BSP/NAV **全部在 `left4dead2\maps\` 根**，官方 `c1m1_hotel.nav` 等也在根，`maps\campaign\` 下不存在任何 BSP/NAV。已改为"装入一律走 maps 根，工程侧保持原结构"。
2. **stdin 泄漏**。游戏进程继承父 shell 的标准输入，console 里出现 `Unknown command "tool/nav_generate_map.ps1"`，即那段文本被引擎当命令执行。已加 `-RedirectStandardInput` 空文件隔离，收尾删除。
3. **DryRun 的价值被证明**。上面第 1 条正是 DryRun 抓出来的——`maze_alone` 的 NAV 被推断到了 `maps\campaign\`，与游戏侧实际位置不符。

## 五、顺带独立复现的既有问题

`MissionManager: Only alphanumeric characters allowed in mission name: "metro_campaign" … / "skyscraper_campaign" …`

R284 查出的命名告警，在本次独立启动中再次出现，证明它是每次启动必报。修复方案已有（只改 2 份散装 mission 的 `"Name"` 值，不涉及 VPK），仍未执行。

两条经查属噪声，不要再投入：

- `Invalid counterterrorist spawnpoint at (…,-760.0,-760.0)`：R284 已证 metro 三图 BSP 内 `counterterrorist` 出现 0 次，属引擎通用噪声。
- `The nav mesh needs a full nav_analyze`：nav_generate 后的常规提示，不影响 NAV 可用性——metro 三图 BOT 可用即证。

## 六、清理与资源

| 项 | 值 |
|---|---|
| 删游戏侧自检件 | `.bsp` 14,020,877 + `.nav` 3,418,890 + `.nav01` 282 + `_nav.txt` 1,234,525 |
| 删 D 盘自检目录 | `D:\L4D2_Work\R285_selftest` 合计 17,439,767 B |
| 残留 | 游戏侧 `navgen285_*` 0、临时 cfg 0、TEMP stdin 0、`left4dead2` 进程 0 |
| 内存 | 起 6,696.6 MB → 止 6,381 MB（总 16,010.8 MB） |
| 盘位 | C 126.81 GB / D 181.34 GB |
| 正式资产 | metro_c1/c2/c3、maze_alone 的 BSP 与 NAV 双侧同哈希，未被自检污染 |

## 七、构建器接入（已完成）

`tool\build_type_campaign.ps1`：19,678 → **23,524 B / 502 行**，四处改动：

1. `param` 新增 `[switch]$NavGenerate`（默认关）；
2. 新增早失败守卫，放在**建输出目录之前**——`-NavGenerate` 没配 `-Compile` 时零副作用退出；
3. 在编译循环结束后、打包之前插入 NAV 阶段：逐关用**独立 pwsh 子进程**调用组件（关键：组件结尾的 `exit 0/2` 若在同一 runspace 直接 `&` 调用，会连带终止构建器），单关失败不中断其余两关；
4. 报告字段 `nav_generated` 由硬编码 `false` 改为真实结果，新增 `nav_results` 逐关明细；打包提示随实际状态说"含 / 未含 nav"。

验证（全部零副作用或产物可回收）：

| 验证项 | 结果 |
|---|---|
| 语法 AST 解析 | 通过，502 行 / 23,524 B |
| `-NavGenerate` 无 `-Compile` | 正确抛错，且**产出目录未创建**（守卫在副作用之前） |
| 参数清单 | 含 `NavGenerate`，共 13 个参数 |
| 默认路径 `-Type metro -NoCompile` | 三关 VMF 2,256,843 / 3,234,668 / 2,807,692 B，`EXIT_CODE=0` |
| 报告字段 | `nav_generated=False`、`nav_results` 0 条、三关 `VMF_ONLY`（与改动前一致） |
| 验证产物清理 | 删 `D:\L4D2_Work\R285_hook_probe` 8,351,638 B + `reports\r148_campaign_r285hook_probe.json` |

**尚未验证**：构建器 → 组件的端到端三关实跑（需 `-Compile` 编三张图 + 三次 NAV，约 15 分钟）。组件本身已单独跑通，粘合是标准 `Start-Process` 调度，但没实跑就不能声称"端到端可用"。

## 八、下一步

1. GUI 暴露 `-NavGenerate` 开关，**默认关**（三关 NAV 要占约 9 分钟游戏窗口）。
2. 跑一次 `-Type metro -Name <新名> -Compile -NavGenerate` 端到端——这是"生成器能出可玩图"的直接证据。
3. 用生成器自己产出的 BSP（`maps\_r148_campaign\r148_hr_pack_c1.bsp`）验证 NAV 能补上。
4. GitHub 源码仓库初始化（工程仍无 `.git`），这是终极交付形式的硬缺口。

## 九、本轮的可回流资产（协议硬要求）

**有，两项。**

1. `tool\nav_generate_map.ps1` —— 通用 NAV 组件，任意图可用。
2. `build_type_campaign.ps1` 的 `-NavGenerate` 阶段 —— 让「生成 → 编译 → NAV → 打包」成为一条链。

这两项都不是为某张图服务的，而是为整个生成器服务的。
