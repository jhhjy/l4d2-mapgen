# r563 Steam `No Steam logon` 故障排查与 city_c3 重跑记录

日期：2026-12-16 19:35–19:58　执行：主代理（organizer）

## 1. 症状

- 19:18:44 `left4dead2\console.log`：`STEAMAUTH: Client 怀抱伊蕾娜 received failure code 8` → `Dropped ... (No Steam logon)` → `Disconnect: No Steam logon.`；游戏退回主菜单并弹出 `-insecure` VAC 警告框，之后 console.log 停更。
- `r526_shoot36.ps1` 的 MARK 等待每次等满 240 s 才墙钟兜底，6/36 帧（19:18:10 → 19:30:42）被用户手动杀进程并作废。

## 2. 现场检查（19:35–19:37）

- Steam 客户端**在跑且已登录**：`steam.exe` pid 22336（12-12 启动）、`SteamService`、`steamwebhelper` ×8、`Steam++`/`Steam++.Accelerator` 在；
  `HKCU\Software\Valve\Steam\ActiveProcess`：`pid=22336`、`ActiveUser=1588965629`、`Universe=Public`；
  `loginusers.vdf`：`76561199549231357 cnwansui2 / PersonaName 怀抱伊蕾娜 / RememberPassword=1 / WantsOfflineMode=0 / AutoLogin=1`。
- `logs\connection_log.txt`：客户端 17:40:33 `RecvMsgClientLogOnResponse() [U:1:1588965629] 'OK'` 之后**无任何新事件**（只有 18:25:30 / 19:25:30 例行 `CClientJobGetClientUpdateHosts`）。
- `logs\connection_log_27015.txt`（游戏侧）：每次启动都匿名登一次 CM `'OK'`，退出时 `LogOff()`。
  18:42 成功那轮之后再无异常记录；19:14:26、19:15:38、19:17:06 三分钟内连开三次游戏会话，19:18:44 该会话 `LogOff`。
- 18:42 成功轮的 console（`reports\evidence\r563_maze_nav\console_final.log`）里同样有 `Access to secure servers is disabled.` 与 `VAC secure mode disabled.`，**这两行属正常**，不是异常行。

## 3. 复现（19:37，单实例、无任何其它游戏进程）

- 直接 `left4dead2.exe -console -condebug -novid +map sgmb_city_c3_b1 +sv_cheats 1`，7 秒进图：
  `Players: 1 (0 bots) / 4 humans` → `Connection to Steam servers successful.` → `MARK pvc_D1_01_f/l/b` → 紧接着
  `STEAMAUTH: Client 怀抱伊蕾娜 received failure code 8` / `Dropped ... (No Steam logon)` / `Disconnect: No Steam logon.` → 回主菜单。
- 与 19:18:44 那轮**同签名**（都停在第 3 条 MARK 之后约几秒），且此刻没有任何其它游戏实例/批跑 → 不是并发抢占导致，而是 Steam 客户端 17:40 那次会话的 auth ticket 校验失效（经典 "failure code 8 / No Steam logon"）。
- 证据：`D:\L4D2_Work\_r563_recheck\steam_smoke\console_smoke.log`（失败样）与 `console_191844_failed.log`（19:18 原始失败样）。

## 4. 修复

- 19:40 调 `steam.exe -shutdown`（2 秒退出干净）→ 3 秒后 `steam.exe -silent` 重启（新 pid 47908）。
- 19:40:52 自动重登成功：`RecvMsgClientLogOnResponse() : [U:1:1588965629] 'OK'`，`Using JWT ...`，`ActiveUser=1588965629`。
- 19:42–19:44 冒烟复测（同一张 `sgmb_city_c3_b1`）：进图 7s → `Host_NewGame` → 依次回显 4 条 MARK（`pvc_D1_01_f/l/b/r`）→ **无 STEAMAUTH**，越过上次出事点。
- 证据：`D:\L4D2_Work\_r563_recheck\steam_smoke\console_smoke_after_restart.log`。

## 5. 清理与重跑 city_c3

- 19:34:55 maze 代理残留锁（pid 47588 已死）→ 归档到 `D:\L4D2_Work\_r563_archive\stale_locks\batch_lock_193455_maze13_stale.txt`。
- `_r563_final\city_c3\shots\b1\` 里 16:20 基线 36 帧 + 19:18 作废帧（混合）整体挪到 `D:\L4D2_Work\_r563_archive\city_c3_shots_mixed_1620_1930\`（不删除）。
- 19:44:54 起 `powershell -File D:\L4D2_Work\repo\tool\batch15.ps1 -Root D:\L4D2_Work\_r563_final -Only 3`（cwd=`D:\L4D2_Work\repo`，自建 `.batch_lock`），19:57:54 结束，780 s。
- 结果（`batch_status.jsonl` 末行 + `city_c3\gate_full.json` + `city_c3\shots_b1_score.json`）：

| 指标 | 基线（16:20） | 本轮（19:57） |
|---|---|---|
| vmf / bsp 字节 | — | 12,881,698 / 16,835,676 |
| nav main_ratio / areas | 0.9852（旧） | **0.9852 / 8289** |
| shot 帧数 | 36 | **36/36（无 STEAMAUTH）** |
| group_mean | 98.81 | **105.85** |
| worst_dark | 38.00（D3_u） | **39.69（D3_u）**（D6_b 39.37 → **85.78**） |
| dark_count | 2/36 | **1/36** |
| worst_over | 0.1153 | **0.1154**（限 0.25） |
| gate_full counts | 22 PASS / 1 NOT_MET / 1 INFO | **22 PASS / 1 NOT_MET / 1 INFO**，score 92.5，unknown 0 |

- 唯一 NOT_MET：`shot.too_dark(mean>=40)` → `city_c3_shot_D3_u_-4512.5_1150.0_303.0_上.png` mean **39.69**（差 0.31）。
- vmf 复核：4 盏补光灯（`_light 255 240 224`）都在，origin 分别为 (-4512.5 1080 520)、(-4580 1150 520)、(4537.5 -725 580)、(4620 -725 580)。
- `.batch_lock` 已归档释放（`stale_locks\batch_lock_organizer_only3_done.txt`）。

## 5b. city_c3 第三轮（city 代理，20:14:37）后续

- 只提高 D3 侧灯强度（160→200）并在 z=600 加 1 盏 → `gate_full` 仍 22 PASS / 1 NOT_MET，D3_u 反落回 **37.84**（D6_b 85.77、nav 0.9852、worst_over 11.53%、group_mean 105.94）。
- 新定因（VMF 勘查）：D3 机位上方有 z[427,447] 压顶板，灯位 z=520/600 被压顶体块挡住，照不到「上」视角的暗面 → 已在 `coord2map.mjs` 回退到第二轮 4 盏 @160 配置（`node --check` 通过）。`_r563_final\city_c3\` 现有 vmf/bsp/帧是第三轮实测产物，待下一轮重编覆盖。
- 下一步方向：在压顶下方同层敞空区（z≈370–400）放低位灯，或评估 D3 机位本身是否落在阴影带。

## 6. 交接

- 已通知 city_c3 代理：针对 D3_u 再加/加强一次 D3 侧补光并重跑 `-Only 3`（目标 not_met=0）。
- 后续顺序：city_c3 → island_c1（`-Only 7`）→ maze（`-Only 13/14/15`）；每条跑前须确认单实例空闲 + 建锁 + 读 console.log。