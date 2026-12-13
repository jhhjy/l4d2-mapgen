# R498 · 并行分工实测：五条分析线 + 一条游戏线

- 时间：2026-12-10 21:15–21:55（本机 Windows 实机）
- 问题：还能不能开更多子代理把速度提上去。
- 做法：先量本机并发上限，再按「能不能脱离游戏客户端」切分工作，最后用一次真实批次验证。

## 一、本机并发上限（实测）

| 资源 | 实测值 | 来源 |
|---|---|---|
| 物理核 / 逻辑线程 | 14 / 20 | `Win32_Processor` |
| 物理内存 | 16011 MB（编译前空闲 5260 MB） | `Win32_OperatingSystem` |
| 游戏客户端 | 单实例（nav 脚本第 2 步「单实例闸门」会先杀进程） | `tool/nav_generate_map.ps1` 头注释 |
| navgen 内存闸门 | 空闲 < 2200 MB 直接退出 | 同上 |

分成三类，上限不同：

| 类别 | 能否并行 | 上限 | 依据 |
|---|---|---|---|
| 离线分析/诊断（读文件、读材质、算像素） | 可 | 5 条（本次已开满） | 五条线同时跑未出现争锁 |
| 编译（vbsp/vvis/vrad） | 可，但收益低 | 2 条 | 本次两关并行成功；收益见第三节 |
| navgen + 实拍（要启动 left4dead2.exe） | 不可 | 1 条 | 单实例闸门 + 单套键鼠/截窗 |

## 二、本次五条分析线的产出（全部只读，未进游戏）

| 线 | 产物 | 关键结论 |
|---|---|---|
| 光影分章系数 | `D:\L4D2_Work\agents\light_c23\r498_light_perlevel.md` / `.json` / `gen_cruise_r498c.mjs` | 三章各 a/b/c 九档候选，配比 4.20–4.57；第 1197 行那盏 `210 230 255 320` 是出口指示灯，不是夜段辅光 |
| 太阳盘材质 | `D:\L4D2_Work\agents\sun_sprite\sun_sprite_whitelist.json` / `env_sun_params.md` | 根因定位：`sun.cpp` L143/L159 在 material/overlaymaterial 未填时两层都默认 `sprites/light_glow02_add_noz.vmt`，L173-174 各 precache 一次；r495 那份 VMF 确实没写这两个键 → 两层全落坏件。最低风险替换：`sprites/light_glow03.vmt` + `sprites/light_glow03_nofog.vmt` |
| 天空盒平渐变 | `D:\L4D2_Work\agents\sky_diag\sky_flat_root_cause.md` / `sky_fix_patch.mjs` | `skyColorAt()` 只按仰角插值、方位角 x/y 丢弃 → 四侧面水平标准差实测 0.00（官方 c1_2 为 13.54）；云带对比度经 GAIN 0.56 后只剩约 12/7 级；自建 VMT 三槽全指 BGR888 LDR，官方是 `$hdrcompressedTexture` + BGRA8888 |
| 15 图缺陷台账 | `D:\L4D2_Work\agents\audit15\map_defects_ledger.md` / `.json` | 31 条（未收敛 19 / 待确认 11 / 已闭合 1）；**9 张图 NAV 未过闸**（island×3、metro×3、skyscraper×3，来源 `reports\r494_nav_gate_current15.json`） |
| 量画面尺子升级 | `D:\L4D2_Work\agents\measure\r498_measure.py` / `.md` | 复现 r495 的 57.1 / 87.4 与夹层带 5px（差 0.0）；新增过裁率与过渡带；r497 全图过裁 ≥255 最高只有 S6/S7 的 0.81% / 0.79% |

## 三、我这条串行线（游戏侧）干了什么

1. c2/c3 用 1050/250 基线生成 + **两关并行编译**：两关均出 BSP（10,335,156 / 10,209,816 B），编译日志无 Error/LEAK/无可见面告警。
2. c2/c3 串行 navgen：两关都是「首遍 BSP 被改写 → 自动重跑第二遍」，两遍均 `工程/游戏 NAV 同哈希 True`：
   - c2 NAV 848,487 B（21:21:32→21:24:57，3 分 25 秒）
   - c3 NAV 694,005 B（21:28:17→21:31:43，3 分 26 秒）
   - 报告：`reports\navgen_all15_cruise_r498_c2_20261210-212457.json`、`..._c3_20261210-213143.json`
3. 实拍：**这批作废**。`r475_spawn_views.ps1` 的机位是 c1 出生点写死的，套到 c2/c3 后 setpos 落到 z≈62（甲板 Z_D3=640 以下，等于钻进船体），三视角全是黑帧——尺子读数甲板 4.2–4.5、过裁 0.29%，属黑屏数值，不能当画面结论。加 `+mat_hdr_level 0` 重拍 c2 仍是黑帧（4.5），排除 HDR 通路因素，问题在机位坐标，不在光照。

## 四、加代理到底能省多少（结论）

- 分析线：本次 5 条并行，各自的活互不依赖，省下的是「一个人串着读五份资料」的时间，是真收益。
- 编译：两关并行，按脚本内自带口径单关约 46 秒，两次串行约 92 秒，本次实际墙钟 75–80 秒，**只省 15% 左右**——vrad 抢的是同一批核心，不是 IO 瓶颈。
- navgen + 实拍：单关 3.5 分钟、且必须单实例，**开多少个代理都不变**。这是全局最贵的一段，也是唯一值得优化的对象（例如一次会话连拍多机位，或把 navgen 与编译的重叠排程）。

## 五、下一批（按闸门排，不按编号排）

1. c2/c3 机位表：从各自 BSP 的 `info_player_start` 取 origin，给 `r475_spawn_views.ps1` 参数化，才能补上这两关的画面读数。
2. 太阳盘：按 `env_sun_params.md` 路径 A 出一份探针 VMF，先单独验「换上 light_glow03 后 navgen 不再卡等不到 Map:」。
3. 天空：先做「六面 SDR-only VMT」对照实验（补丁骨架已实跑），再决定是否投入 BGRA8888 HDR 编码器。
4. 9 张图 NAV 未过闸：可达性在线路验收之前，属前置阻塞，优先级高于继续调光影。
