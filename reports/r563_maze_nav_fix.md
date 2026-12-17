# R563 maze_c1/c2/c3 nav 生成挂死/超时 —— 根因排查报告

- 时间：2026-12-16 19:05（本地）
- 范围：R563 放量 batch15 第 13/14/15 图（maze_c1 seed2041 / maze_c2 seed2042 / maze_c3 seed2043）
- 本轮结论：**diagnosed_only**（根因已定位并落证据；未在时间盒内完成修复复跑，未产出 .gen.nav）

## 1. 现象（batch_status.jsonl 实测记录）

| 图 | 阶段 | 报错 | 总耗时 | 静态门禁 |
|---|---|---|---|---|
| maze_c1 | error | nav 未生成 | 1632s | 60 分 / not_met=0 |
| maze_c2 | error | nav 未生成 | 1637s | 60 分 / not_met=0 |
| maze_c3 | error | nav 未生成 | 346s | 60 分 / not_met=0 |

对照同期正常图（同一条 r526_navgen.ps1 注入链）：city nav 0.9869/8259 区、island 0.9487/6142、metro 0.9973/1472、wheat 0.9667/961，全部出 nav 并跑完 36 机位实拍。链路本身可用。

gate_full 三图均 MISSING：nav 缺失导致 nav.main_ratio、shot 两项判据 UNKNOWN，后续 36 机位实拍与全量门禁未执行。

## 2. 排查过程与排除项

### 2.1 脚本判定与启动方式（已读源码）
- `D:\L4D2_Work\_r526\verify\r526_navgen.ps1`：单实例闸门 → 旧 nav 进回收站 → 装 navgen.bsp → 起游戏 `-console -condebug -novid +map <name> +sv_cheats 1`；180s 内等 `Host_NewGame`，之后按 `-TimeoutSec`（maze/island 1500s）轮询 `maps\<name>.nav` 出现且 >100000B 且大小稳定；超时/进程退出即 exit 2。
- `mk_navgen.py`：从原 bsp 清掉 navcmd/vf_auto/pvc_*，补 `point_servercommand navcmd` + `logic_auto`（6s `sv_cheats 1`、9s `nav_generate`）；关闭名字带 nav 的 logic_timer。
- 注入链在 maze_c1.navgen.bsp 内已核实在位：`navcmd` point_servercommand 与 0,0,0 的 logic_auto 均存在（bsp_audit.json）。

### 2.2 已排除的方向
- **几何体量过载**：maze_c1 solids=7338 / faces=43756 / maxCoord=5328；对照 city_c1 solids=7445 / faces=44398，体量同级，而 city 正常出 nav。迷宫墙体量不是 1500s 挂死的解释。
- **新图自带 navhook 定时器**：新 bsp 实体直方图无任何 logic_timer；mk_navgen 的关定时器逻辑也无对象可关。
- **生成器 vscript 干扰**：新 bsp 二进制扫描 `MAZE_HINT_TOUCH / MAZE_SPAWN_START / mapspawn.nut` 命中数均为 0；新图只挂 `logic_script vscripts=urban_random`，与 wheat/city 一致。
- **编译期错误**：vbsp/vvis/vrad 日志无报错；gate_static 23 项 PASS（含 portal=11768、dup=0、bounds=0）。

### 2.3 实机最小实验（watchdog，260s）
按 r526 同参数起 maze_c1，每 5s 采样（watch_summary.json）：
- t=10s 进图成功；进程全程存活、未崩溃。
- CPU 时间从 4.1s 线性涨到 370.7s（约 1.35 核持续满载），内存 199→984MB 趋稳；260s 内 `maps\maze_c1.nav` 始终 0B。
- console_final.log 关键事实：
  - 无任何 nav 生成进度/种子报错行（无 `No valid walkable seed`、无 nav area 提示）。
  - 出现 `Invalid counterterrorist spawnpoint at (1920.0,4.0,4.0)`、`(128.0,4.0,4.0)`、`(2432.0,4.0,4.0)`、`(3200.0,4.0,4.0)`、`(1780.0,4.0,4.0)`、`(2060.0,4.0,4.0)`、`(896.0,4.0,4.0)` 共 10 条。
  - 反复打印 `MAZE_HINT_TOUCH`、`MAZE_CENTER_PANIC`、`MAZE_SPAWN_MANUAL`、`MAZE_SPAWN_START`。
  - **未见新图 logic_script 应有的 `[urban_random] spawned, think armed` 输出**。

## 3. 根因结论

**主因（高置信）：旧迷宫战役 addon VPK 与本次生成图同名冲突，运行时引擎加载了 VPK 内的旧 bsp，装到 loose `maps\` 目录的新 navgen.bsp 被遮蔽；旧 bsp 自带的旧实体链（逻辑定时器、刷尸触发器、探测命令实体）占槽空转，nav_generate 始终跑不出有效 .nav。**

证据链：
1. `maze_campaign.vpk` 打包了 `maps/maze_c1.bsp`（14,621,648B）、`maps/maze_c2.bsp`、`maps/maze_c3.bsp` 及对应 `.nav`；`missions/maze.txt` 三关 Map 名正是 `maze_c1/c2/c3`。这三个名字与本次生成图逐字碰撞。其余主题（city/island/metro/wheat）旧 VPK 打包名带 `all15_` 前缀，不撞名——与"只有 maze 三图失败"的现象吻合。
2. 解包旧 bsp 审计（old_packed_maze_c1.bsp）：出生点 `info_player_start (1920.0,-200,32)`，僵尸刷点 `maze_si_0 (128.0,128.0,4)`、`maze_si_1 (2432.0,128.0,4)`、`maze_si_2 (3200.0,2688.0,4)` 等，z=4；与 console 10 条 Invalid spawnpoint 的坐标族（x=128/1920/2432/3200…, y=4, z=4）同族。新 bsp 审计的刷点 z=447/451、坐标范围 -1755…3717，与控制台报错完全对不上 → **运行实体来自旧 bsp，不是新 bsp**。
3. `MAZE_SPAWN_MANUAL / MAZE_CENTER_PANIC / MAZE_HINT_TOUCH / MAZE_SPAWN_START` 四个串在两份新 bsp 二进制中命中 0，只存在于旧 VPK/旧 bsp 内（scan_vpk.py、audit_bsp.py 输出）。
4. 新 bsp 的 `logic_script(urban_random)` 若被加载，OnPostSpawn 必打印 `[urban_random] spawned, think armed`；终版 console 无此行，旁证新 bsp 实体未装配。
5. 旧打包 bsp 内仍带 `logic_timer maze_timer_a/maze_timer_b/maze_timer_slider/maze_rhythm_timer`、`point_servercommand maze_probe/maze_spawn_probe/maze_panic_cmd/maze_shot_cmd` 等旧版探测/钩子链；这些实体在旧图被加载后持续触发刷尸/节奏逻辑，是 260s CPU 满载、nav 不出的运行期来源。

**次要待验证项（低置信，不影响主因裁定）**：
- console 里 `VSCRIPT: Running mapspawn.nut` 与 `Running anv_mapfixes.nut` 的脚本来源未定位：loose `scripts/vscripts\` 与常规 VPK 文件清单中均无这两个文件；可能藏在未解析的旧 `.vpk.bak`（maze_alone.vpk.single.bak）或旧 bsp 实体脚本字段内。
- VPK 与 loose `maps\` 之间的搜索路径优先次序未在 engine/gameinfo 配置层复核；本轮以实测行为（旧实体/旧坐标出现、新脚本输出缺失）推断 VPK 侧遮蔽。

## 4. 修复建议（子代理建议，待主代理裁定；本轮未执行）

1. **优先**：把旧迷宫战役包移出 addons 目录归档（不永久删除，走回收站/归档目录）：
   - `left4dead2\addons\maze_campaign.vpk`（同名 bsp/nav 碰撞源）
   - `left4dead2\addons\all15_maze_r392full_campaign.vpk`（旧迷宫素材/战役包，一并核查）
   - `left4dead2\addons\maze_alone.vpk.single.bak`（旧单图包，核查其打包名）
   移走后重跑 `maze_c1/c2/c3` 的 nav 段，确认 console 不再出现 `MAZE_*` 串、出现 `[urban_random] spawned`，再出 `.gen.nav`。
2. 备选方案：本次生成图改名加不冲突前缀（如 `r563_maze_c1`），绕开打包名碰撞。
3. 重跑前清理 loose `maps\` 旧 nav 残留：现存 `maze_c3.nav.pre_f10.bak`（211,177B，12/2 旧备份）一并进回收站。
4. 复跑验收判据：`maps\maze_c1.nav` >100KB 且大小稳定；navtool `main_ratio≥0.95`；随后 36 机位实拍与 gate_full 跑通。

## 5. 本轮变更

- 未改 `coord2map.mjs` 及任何生成器/流水线代码（时间盒内只做定位与取证）。
- 临时脚本与中间产物：`D:\L4D2_Work\_r563_recheck\maze\`（audit_vmf.py / audit_bsp.py / compare_stats.py / scan_vpk.py / audit_old_vpk_bsp.py / old_bsp_outputs.py / watch_navgen.ps1 等）。
- 游戏进程：watchdog 结束已强制杀 left4dead2；未残留第二实例。

## 6. 证据清单

归档目录：`D:\L4D2_Work\repo\reports\evidence\r563_maze_nav\`
- `console_final.log`：实机 260s 终版控制台（Invalid spawnpoint 坐标 + MAZE_* 串，无 urban_random 输出）
- `console_snap_30s/60s/120s/180s/240s.log`：分时刻控制台快照
- `watch_summary.json`：看门狗逐 5s 采样（loaded/cpu/mem/nav 字节/进程退出标志）
- `vmf_audit.json`：maze_c1 与 wheat/city VMF 实体构成对比
- `bsp_audit.json`：maze navgen.bsp 与 wheat bsp 实体/二进制串对比
- `navgen_test_console_1538.log`：15:38 人工试跑留存日志
- 原始工程证据：`D:\L4D2_Work\_r563_final\maze_c1\gate_static.results.json`、`maze_c1.gen.stats.json`、`maze_c1.vbsp.log`、`maze_c1.vvis.log`；批量记录 `_r563_final\batch_status.jsonl`、`batch.log`。

## 7. 信心指数

- 根因主因（旧 VPK 同名 bsp 遮蔽、引擎加载旧图）：**8/10**。证据为坐标族比对 + 串命中比对 + 新脚本输出缺失三条独立线索互证；扣分项是未在本轮直接切换 VPK 后复跑验证，且搜索路径机制未做配置层复核。
- "旧定时器/探测实体导致 CPU 满载"：**6/10**（观察到 CPU 满载与旧实体并存，但未逐实体隔离复现）。
- 本报告所有耗时/计数/坐标均来自上述落盘文件，未做估算。

```json
{"line":"maze","verdict":"diagnosed_only","changes":[],"gate_before":{"gate_static":"60/60 PASS (not_met=0)","nav":"MISSING (nav.main_ratio UNKNOWN)","shots":"MISSING (shot 两项 UNKNOWN)","gate_full":"MISSING","maze_c1":"error nav 未生成 1632s","maze_c2":"error nav 未生成 1637s","maze_c3":"error nav 未生成 346s"},"gate_after":"未复跑（时间盒内未执行修复）","report":"D:\\L4D2_Work\\repo\\reports\\r563_maze_nav_fix.md","evidence":["D:\\L4D2_Work\\repo\\reports\\evidence\\r563_maze_nav\\console_final.log","D:\\L4D2_Work\\repo\\reports\\evidence\\r563_maze_nav\\watch_summary.json","D:\\L4D2_Work\\repo\\reports\\evidence\\r563_maze_nav\\bsp_audit.json","D:\\L4D2_Work\\repo\\reports\\evidence\\r563_maze_nav\\vmf_audit.json"],"blocked":"未移走旧迷宫 VPK 并重跑 navgen 产出 .gen.nav；mapspawn.nut/anv_mapfixes.nut 脚本来源未定位；VPK 与 loose maps 的搜索路径优先次序未做配置层复核。"}
```


## 8. 第二轮：移走旧冲突 addon + 实机验证（2026-12-16 18:36–18:53）

### 8.1 动作（归档，非永久删除）
全 VPK 重扫确认：只有 `maze_campaign.vpk` 打包了与本次同名的 `maps/maze_c1/c2/c3.bsp/.nav`；其余旧包不撞名。按下表移出 addons / loose maps 到归档目录 `D:\L4D2_Work\_r563_archive\addons_conflict\`（清单见 `evidence\r563_maze_nav\round2_archive_manifest.json`）：

- `addons\maze_campaign.vpk`（60,770,473 B，同名 bsp/nav 遮蔽源）
- `addons\all15_maze_r392full_campaign.vpk`（62,553,071 B，旧迷宫素材包）
- `addons\maze_alone.vpk.single.bak`（23,403,047 B，旧单图包）
- `maps\maze_c3.nav.pre_f10.bak`（211,177 B，旧 nav 备份）

### 8.2 maze_c1 nav 复跑结果（验收通过）
- 重新注入 `maze_c1.navgen.bsp`（18,716,475 B），r526_navgen.ps1 超时 600s 启动。
- 控制台实况：`0 connection blockers found!` → `Generating Navigation Mesh...` → `Sampling walkable space...`（第一轮挂死时没有的导航分析输出）。
- **nav 生成完成，耗时 83.2s**；拉回 `navgen\maze_c1.gen.nav`，16,296,352 B（>100KB 判据通过）。
- navtool 统计（`round2_nav_stats.json`）：areas=8113，edges=35234，components=77，main_component=7958，**main_ratio=0.9809**（≥0.95 判据通过），analyzed=1，头记录 bsp_size=18,716,475（与新 bsp 一致）。
- 对照第一轮：同一张 maze_c1，旧 VPK 遮蔽时 1632s 超时无 nav；移走冲突包后 83.2s 出 nav。根因判定闭环。

### 8.3 已完成的离线准备（不占游戏槽）
- `plan_b1_nav.json`：6 机位 / 36 相机（mk_plan_nav.py，基于新 nav + vmf）。
- `maps\sgmb_maze_c1_b1.bsp`：36 机位 chain bsp（18,725,693 B，末站 560s 关，已带 MARK 行）。
- maze_c2 / maze_c3 的 `.navgen.bsp` 已离线注入备好，待槽位空闲即可复跑 nav 段。

### 8.4 未完成项（阻塞原因）
- maze_c1 的 36 机位实拍（r526_shoot36）、shot_score、gate_full 未执行；maze_c2/c3 的 nav 复跑未执行。
- 阻塞：共享游戏槽被另一代理的 island_c1 实拍占用（pid 23344，`+map sgmb_island_c1_b1`，18:42:17 起，观察至 18:52:31 未退）；按单实例纪律未强杀、未插队，等待超过 10 分钟上限后停止。
- 验收缺口：本轮 maze_c1 导航运行期间的 console.log 已被后续进程覆盖，`MAZE_*` 旧串归零与 urban_random 启动打印未留存为文件证据；可核证的硬证据为 OutNav 文件与 navtool 统计。

### 8.5 第二轮变更清单
- 未改 `coord2map.mjs` 及任何生成器/流水线代码。
- 变更仅为：归档 4 个旧文件；离线产出计划 json、chain bsp、c2/c3 navgen.bsp。

### 8.6 第二轮信心指数
- 「移走冲突 VPK 后 maze_c1 nav 可正常生成」：**9/10**（83.2s 成功出 nav、main_ratio 0.9809 实测，前后对照成立；扣分项是未在同一会话内再跑 c2/c3 复证普适性）。
- 旧定时器/探测实体致 CPU 满载：本轮未再观察到该现象，第一轮 6/10 推断保留为未独立隔离。


## 9. 第三轮：全链收尾（2026-12-16 19:34 起，外部暂停）

### 9.1 起跑前核查
- 无 left4dead2 占用；console.log 无 FATAL/Engine/Host_Error 类致命报错。
- 发现一个 0 字节陈旧 `.batch_lock`（19:18:12 由另一批会话残留）。

### 9.2 本次尝试与中断
- 19:34:55 驱动持锁（pid=47588，only=13）启动 `batch15.ps1 -Only 13`，拟重跑 nav → 36 机位实拍 → gate_full。
- 19:36 接到暂停指令：立即停止后台驱动；事后核查无 left4dead2、无 batch15/build/gen 残留子进程（残留 node 为剪映 MCP，与本轮无关）。
- 被中断批次实际进度：gen → build → 静态门禁阶段已跑（`maze_c1.bsp` 19:35:54 重建为 13,400,084 B，vbsp/vvis 日志同步更新）；**未进入 nav、实拍、gate_full**；`batch_status.jsonl` 未写入 maze_c1 行。

### 9.3 当前有效结论（沿用第二轮实测）
- maze_c1 nav 已实测可出：83.2s，`navgen\maze_c1.gen.nav` 16,296,352 B，areas=8113，main_ratio=0.9809，analyzed=1。
- 根因（旧迷宫 VPK 同名 bsp/nav 遮蔽）与修复动作（冲突包归档）在第二轮已闭环。

### 9.4 阻塞与待办
- 阻塞原因：city_c3 实拍因 `STEAMAUTH ... failure code 8 / No Steam logon` 卡死，用户手动结束进程，正在排查 Steam 并接管重跑。按指令暂停所有 left4dead2 / navgen / 实拍 / batch15，等待放行后再跑。
- 待办（放行后）：
  1. `batch15.ps1 -Only 13` 走完 maze_c1 实拍 + gate_full，记录 not_met 明细；
  2. 槽位允许再依次 `-Only 14`、`-Only 15` 收尾 maze_c2/c3；
  3. 跑前仍先读 console.log 确认无报错、确认单实例空闲。
- 锁状态：`.batch_lock` 文件仍在（记录 pid=47588 / start=2026-12-16 19:34:55 / only=13），按指令未删除。
- 本轮未留存新的 console 证据：驱动在被中止前未刷新 Tee 日志。


## 10. 第四轮：maze_c1 全链收尾（2026-12-16 21:04–21:17）

### 10.1 起跑前核查
- 无 left4dead2 / node 残留；`.batch_lock` 已释放；console.log 无 STEAMAUTH / 无致命报错。
- 第二轮留存 nav 复核：`navgen\maze_c1.gen.nav` 16,296,352 B、areas=8113、main_ratio=0.9809（本轮 batch15 整条重跑后重新生成）。

### 10.2 执行记录
- 21:04:06 持锁启动 `batch15.ps1 -Only 13`（cwd=`D:\L4D2_Work\repo`，避免相对路径 `tool/coord2map.mjs` 找不到模块）；21:17:32 全链结束，用时 806s。
- 流程：gen → build → 静态门禁 → nav → 36 机位 chain 实拍 → shot_score → gate_full。

### 10.3 结果（maze_c1）
- 静态门禁：60 分 / not_met=0。
- nav：areas=8103，edges=35265，comps=82，**main_ratio=0.973**（≥0.95 PASS）。
- 实拍：36 帧，整组 mean 68.9，最差过曝 35.12%，最暗 34.54，暗片 4 张。
- **gate_full：quality_score=92.5；counts total=24 / pass=21 / NOT_MET=2 / unknown=0 / info=1。**

NOT_MET 原文：
1. `shot.overexposed<=0.25`：worst=35.12%（`maze_c1_shot_D1_b_-450.0_250.0_545.0_后.png`），阈值 25%；该帧 mean=213.24。
2. `shot.too_dark(mean>=40)`：暗片 4/36 —— D4_b 37.91、D4_u 38.14、D6_l 37.55、D6_u 34.54。

### 10.4 结论与待办
- 第一轮根因（旧迷宫 VPK 同名 bsp/nav 遮蔽）已闭环：maze_c1 导航、实拍、门禁全链路跑通，nav 不再挂死/超时。
- 剩余 2 条 NOT_MET 均为实拍观感类（单点过曝 + 边角偏暗），不阻断导航与几何；后续属光照/机位调优范畴。
- maze_c2 / maze_c3 本轮未排到（时间盒 21:03→21:23 到点；单图全链约 13–20 分钟）。
- 锁已归档：`D:\L4D2_Work\_r563_archive\stale_locks\.batch_lock_211732`（未永久删除）。
- 证据：`reports\evidence\r563_maze_nav\round4_gate_full.json`、`round4_shots_b1_score.json`、`round4_nav_stats.json`、`round4_gate_static.json`、`round4_summary.json`。

## 11. 第六轮：D4 朝西边界背景/亮源离线方案（2026-12-17）

### 11.1 基线（现场 gate_full.json 复核）
- counts：total=24 / pass=22 / **NOT_MET=1** / unknown=0 / info=1。
- 唯一 NOT_MET：`shot.too_dark(mean>=40)`，帧 `maze_c1_shot_D4_b_-4775.0_-4775.0_507.0_后.png` **mean=37.75**。
- 其余 35 帧：最暗 D4_r 42.33；worst overexp 3.75%（D4_d 下.png，阈值 25%）。
- 材质基线（现场口径）：dominant 17.32%（concrete/blacktop_ext_04）、top3 49.52%、distinct 25；family_ok=5（ground/wall/roof/glass/nature）。
- 本轮不换天空盒：官方夜天空仅 `sky_l4d_night02_hdr` 一套，无备选。

### 11.2 D4_b 视锥测算
机位 C=(-4775.0,-4775.0,507.0)，yaw=180（正视 -x），pitch=4，fov=75，分辨率 1280×720；水平半角 37.5°（tan=0.7673），垂直半角 23.346°（tan=0.4316）。
- d=170u：y∈[-4905.5,-4644.5]，z∈[445.5,592.3]。
- d=202u（西界 skybox x≈-4977）：y∈[-4930.0,-4620.0]，z∈[433.9,608.3]。
- 西边界距站位约 173u；该帧纯夜空渐变、无几何，对 env_tonemap_controller 不敏感（1.22/1.55/2.25 → 37.91/37.6/37.75）。

### 11.3 改动清单
文件：`tool/lib/maze.mjs`，`addMaze` 内第 69–110 行（全中文注释）；未改 `tool/coord2map.mjs`。
- 4 块天际线剪影楼：x∈[-4945,-4855]，y 分段 [-4905,-4835] / [-4825,-4760] / [-4750,-4695] / [-4685,-4615]，楼高 130/190/130/170u；立面 `coord2map/brick`，底面 concretewall007a。
- 每楼 2 列×3 行 `coord2map/window_lit` 暖光窗格（UnlitGeneric 恒定自发光），共 24 片；隔楼一块 `coord2map/neon_breath`，共 2 片。
- 2 盏 `light` 灯杆：暖光 `255 220 160 280`、distance 420，原点 (-4858,-4865/-4665,559)。
- 避让口径：东立面 x=-4855 距站位 80u；灯杆原点距离 ≥122u；均在 64u 禁区外；不压可走地面；新几何只落在 maze 主题分支。

### 11.4 离线核对（--no-compile；未起游戏、未编译）
命令（cwd=`D:\L4D2_Work\repo`）：
```
node tool/coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 2041 --name maze_c1 \
  --no-osm --terrain proc --flat-ground --maze --street-world --out ...\c1_r6\gen_patch --no-compile
```

| 指标 | 阈值 | 基线 VMF | 补丁 VMF |
| --- | --- | --- | --- |
| family_ok | ≥5 | 5 | 5 |
| faces（探针口径） | — | 35,297 | 35,477（+180） |
| distinct 材质 | ≥18 | 25 | 27（+2） |
| dominant | ≤45% | 20.23% | 20.18%（-0.05pp） |
| top3 | ≤75% | 45.61% | 45.44%（-0.17pp） |

- 注：离线探针材质面频口径与现场 gate（mat.mjs 分类）有差，绝对值以现场为准；此处只看补丁前后 Δ。
- BRUSH-AUDIT：solids=7366、faces=43924（复生成 43912），dupPlanes=0、boundsOut=0、maxCoord=5328；无新增越界/重面。
- strip 区域（x<-4800,y<-4600）扫描：现有实体 0，仅地形楔形体与西界 skybox 笔刷；新几何与地形 Z 带不重叠（地形顶 443、楼基 443）。

### 11.5 D4_b 亮度贡献估算
- 模型：m1=(1-α)·m0+α·f_avg，α=剪影帧占比，f_avg=立面综合亮度；m0=37.75。
- 立面假设：暗砖墙夜面 ~28；window_lit 自发光暖白 ~165；窗格占立面 50% → f_avg≈0.5·28+0.5·165=96.5。
- 低案：α=0.30、f_avg=70 → **47.43**；中案：α=0.30、f_avg=96.5 → **55.38**；高案：α=0.40、f_avg=96.5 → **61.30**。
- 预估 D4_b mean **47–61（中值约 53）**，过门禁 ≥40 留余量；window_lit luma≈165 低于近白过曝线，既有 D4_d 3.75% 不在西视锥内，不受影响。

### 11.6 风险点
1. 离线未跑 vrad/tonemap，window_lit 实机亮度需实拍复核；若偏暗，优先加密窗格或换 `neon_pulse`（绿亮）。
2. 背景为固定绝对坐标；maze_c2/c3 白天图同函数会带同一排剪影，白天观感风险低（窗即普通窗）。
3. D4_r/D4_l 方向新几何偏轴 >37.5°，估算在视锥外；实机帧需复核未被罩黑。
4. 背景楼被 navgen 当障碍墙，未加 nav hook；与现有迷宫墙同级处理。

### 11.7 待办
- 下一轮持锁全链重跑 maze_c1（gen→build→nav→36 机位→gate_full），核对 D4_b ≥45 且其余 35 帧不退化。
- 证据：`reports\evidence\r563_maze_nav\round6_summary.json`、`round6_baseline_probe.json`、`round6_patched_probe.json`。

---

## 12. 第七轮（2026-12-17 14:33–15:03）：maze_c1 gate_full = 100（0 not_met）

### 12.1 14:33 那次 -Only 13 又是一次「假跑」（已修）
- 起跑忘了给 Start-Process 设 `-WorkingDirectory repo` → batch15 里 `node tool/coord2map.mjs` 相对路径找不到模块（MODULE_NOT_FOUND、退出码非 0）→ 但 gen 里 14:16 的旧 vmf 还在，"Test-Path vmf" 照样通过 → 又对着旧 VMF 在 14:33 编译。14:35 发现后 Stop-Process（pid 35228）+ 杀 vrad。
- 修法（`tool\batch15.ps1`，全中文注释）：① gen 用绝对路径 `(Join-Path $repo 'tool\coord2map.mjs')`；② `if ($LASTEXITCODE -ne 0) { throw ... }`；③ gen 产出的 vmf 修改时间必须晚于本次起点 `$t0`；④ 起拍前把 shots 旧 *.png Move-Item 到 `D:\L4D2_Work\_r563_archive\shots_old_<name>_<时间>`（上一轮 48 帧混算的根因）。
- 起跑纪律：Start-Process 必须带 `-WorkingDirectory 'D:\L4D2_Work\repo'`。

### 12.2 第 A 版（14:35:13，toneMax 2.75 + 南边界剪影）
- 改动：`tool\lib\maze.mjs` addMaze 加南边界剪影（与西边界接成 L 形：x∈[-4840,-4515]，y∈[-4945,-4855]，4 栋高 160/200/140/180 + 窗格 2列×3行 + 2 块霓虹 + 2 盏灯），覆盖 D4 朝南视锥（机位 (-4687.5,-4762.5) 到立面 y=-4855 纵深 92.5u，半视场 0.767 → 可视 x∈[-4758,-4617]）；coord2map.mjs maze+night toneMax 2.25→2.75。
- 结果（batch_status idx13）：score_full 92.5、not_met 1；nav 8126/7972/0.981；36 帧 mean 93.56；**D4_r 36.12 → 181.64 PASS**（南剪影生效）；但 **D1_u 38.16 → 37.44 没抬起来**。
- 结论：**夜空盒几乎不吃自动曝光**（toneMax 2.25→2.75 同机位 D1 六帧：b 165.0→158.4、d 143.6→148.9、f 143.5→144.3、l 114.9→128.7、r 149.2→149.9、u 38.2→37.4）→ 回退 2.25。

### 12.3 第 B 版（14:49:43，夜图迷宫墙 192→300）→ 100 分
- 根因：新 nav 后 D1 机位落到 (-450,250,545)——眼高在地面 443 上方 102u，即踩在箱顶（nav 481+64），墙顶 635 只比眼高 90u；仰拍 45°（fov 75，垂直半角 23.3° → 仰角 21.7°~68.3°）里墙只占 0.7%，95% 是夜空盒。
- 离线实算（`D:\L4D2_Work\_r563_recheck\maze\p7_d1u_wallh.py`：VMF 提 71 段迷宫墙 AABB，160×90 视锥射线-AABB）：墙高 192→0.7%；260→12.2%；**300→18.9%**；360→25.0%；420→28.2%。取 300（墙 9.4m）。
- 落码：`tool\lib\maze.mjs` addMaze 增参数 `wallH`（缺省 192 不动）；`tool\coord2map.mjs` 调用点 `wallH: wx.time === "night" ? 300 : 192`（白天 c2/c3 已 100，走 192 不变）。
- 结果（15:03 完，batch_status idx13）：**score_full = 100、not_met 0、unknown 0**（23 PASS + 1 INFO）；nav areas 8122 / main 7977 / **0.9821**；36 帧 mean 83.83、最暗 **41.53**（D4_u）、最曝 10.79%（D4_b）、**暗片 0**；机位 D1 移到 (-462.5,250,545)，D2..D6 不变。
- D1 六帧（墙 300、toneMax 2.25）：后 92.91 / 下 75.94 / 前 104.42 / 左 102.88 / 右 107.64 / **上 96.91**（原 37.44）。

### 12.4 现状 / 待办
- maze_c1 = 100（本轮 vmf 12896622 / bsp 18652892 / 36 帧全过；产物在 `D:\L4D2_Work\_r563_final\maze_c1\`）。
- maze_c2/c3：wallH 只走 night 分支、白天输出不变；但南边界剪影是共享函数、对白天同样生效 → 按「同代码重跑」口径待补跑 c2/c3（各 ~13 分钟），排到 metro/island 收口后。
