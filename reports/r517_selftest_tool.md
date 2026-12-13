# r517 地图自动自测工具验收报告

## 一、交付物清单

- 工具本体：`C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r517_map_selftest.ps1`
- 最小路线：`D:\L4D2_Work\_r517\selftest\routes\all15_maze_c1.min.json`（手写 5 点）
- 命令清单证据源：`D:\L4D2_Work\_r517\selftest\r517_shim_all15_maze_c1.cfg`
- 证据目录：`D:\L4D2_Work\_r517\selftest\all15_maze_c1\`
- 测试图：`D:\L4D2_Work\_r516\build_fixed\maze\all15_maze_c1.bsp`（14,622,192 字节）
- 参考脚本：`tool\r516_loadsmoke2.ps1`（窗口标题判 CRASH）、`tool\r516_crashcheck.ps1`、`tool\recycle_delete.ps1`（回收站删除）

本轮不编译任何地图，不改 `build_type_campaign.ps1` 及其它批构建脚本，未执行 `git add -A`。

## 二、工具脚本结构

`r517_map_selftest.ps1` 按顺序分十段：

1. 参数块：`-Map`、`-Bsp`、`-Route` 为必填；可选 `-TimeScale 2`、`-God`、`-WaitSeconds 60`、`-OutDir`（默认 `D:\L4D2_Work\_r517\selftest`），另留 `-Nav`、`-KeepLoose`、`-DirectExe`。
2. 路径与阈值：DropMargin=24.0（z 低于 ground_z-24 判掉出世界）、ArriveTolerance=150、MaxJumpGap=240、BlackLuma=14.0、ShotWaitSeconds=3、SettleSeconds=10。
3. 增量读 console.log（FileShare.ReadWrite 共享读）、进程动态发现、硬错正则（Host_Error/Sys_Error/CModelLoader/LUA ERROR/SCRIPT ERROR/into world/Engine Error 等）。
4. Win32 输入层：`keybd_event` 单键敲击、`FindWindowW` 按标题找窗、`AttachThreadInput` 抢前台并回校 `GetForegroundWindow==hwnd`，抢不到置 FOCUS_FAIL 拒绝盲按。
5. 桌面截图函数（采样点算平均亮度）、getpos 回打正则解析。
6. 单实例闸门：启动前先清残留 left4dead2 进程。
7. addons 自愈（把 `.vpk.navhold` 还原回 `.vpk`）后临时改名 hold，铺 BSP，回收旧 console.log，读 route json。
8. 生成 shim 命令清单（源留在 selftest），复制到 cfg 目录临时名，`+exec` 加载，收尾删除，不碰 chain.cfg/autoexec/config.cfg 等正式 cfg。
9. 经 Steam `-applaunch 550` 拉起（直连 left4dead2.exe 是启动桩、PID 会退，已放弃），轮询 `Map:` 行与窗口标题；起步 20 秒不见进程不算退出。
10. 键控前预检：console.log 尾部有硬错或无 Map 行则不键控直接 FAIL；验前台后 F1 发现命令，再逐点按 F5–F9 触发绑定链，截图取证、读 getpos、扫硬错、量高度，最后出 JSON 并在 finally 杀进程、还原 addons、回收散装 BSP/NAV、删临时 shim、留 console.log 副本。

启动参数（可用）：`-game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -console -condebug -nopause -nocef +exec <shim> +map <map> coop`。

## 三、输入层定论（本轮最大坑点）

本机试过三条路都不通：直连 left4dead2.exe 得到启动桩且 PID 退出；`SendKeys.SendWait` 文本注入字符到不了控制台；`keybd_event` 逐字符打字同样到不了（god 回显仍是 0，setpos/getpos 无输出）。

最终采用仓库里唯一跑通过的路径：临时 cfg 绑定命令链 + 验前台后单键敲击。本工具在 shim 里把每点写成一条绑定链 `setpos;setang;getpos;echo R517_CPn_DONE`，运行时按对应 F 键触发，命令由链内执行，不靠逐字打字。

## 四、命令清单（真实名字，不凭记忆）

链内已用：`sv_cheats 1`、`god 1`、`host_timescale 2`、`setpos`、`setang`、`getpos`、`screenshot`。

F1 用 `cmdlist nav;cvarlist nav` 发现。console.log 副本（`all15_maze_c1.console.log`）里有完整 nav 命令段，共 178 条 nav 命令，与「查所在 NAV area」相关的真实名字包括：

- `nav_show_player_area`（显示玩家所在 area，最贴近「查所在 area」）
- `nav_show_area_info`
- `nav_print_visibility_info`
- `nav_analyze`、`nav_check_floor`、`nav_connect`、`nav_add_to_selected_set`、`nav_select_radius` 等

说明：工具的 8 秒发现窗口没把这段 cmdlist 采集进 JSON 的 `commands_discovered.nav_commands`（采集时机偏早），但命令本身确实在 console.log 副本里，名字以上面日志为准。本图无 nav mesh，console 明确打印 `The nav mesh needs a full nav_analyze`，所以本轮 nav_area 为空属正常。

## 五、验证运行结果（14:29 成功跑通那次）

运行时间 14:29:53–14:31:27，TimeScale=2，God=on。

- checkpoints_total=5，checkpoints_pass=4，verdict=CP_FAIL，pass=false。
- engine_error_seen=false（全程窗口标题未出现 Engine Error，也无 Host_Error/Sys_Error）。
- fell_out_of_world=false（无点 z 低于 ground_z-24）。
- 5 点均触发绑定链并落盘；4 点到达，1 点失败。

失败项（fails[] 唯一一条）：

- idx=4，name=mid_cache_y1408，目标 `[1920.0, 1408.0, 32.0]`，reason=`HARD_ERROR:into world`。console 原文 `setpos into world, use noclip to unstick yourself!`。引擎拒绝把玩家放进该坐标（贴实体/空洞），工具按硬错判失败，没有拿它当通过。

其余 4 点（cp0 spawn、cp1 survivor_0、cp2 start_cache、cp3 spine_y640）到达，无报错。

注意 getpos 读回存在一帧滞后：JSON 里某点 measured_pos 显示的是上一点的回声，delta 数字（30/317.7/203.8/868.2/768.6）因此不能当作到位距离，仅供参考；到位与失败判定来自 console 硬错行，不依赖 getpos，所以滞后不影响 verdict。

## 六、证据落盘与截图路径

证据目录 `D:\L4D2_Work\_r517\selftest\all15_maze_c1\`：

- 每点辅助桌面图：`cp00.png` … `cp04.png`（485,213–605,585 字节）。
- 每点 `cpNN_pos.txt`（目标/实测/delta/errors）、`cpNN_console.txt`（setpos/setang/DONE/报错行）。
- `all15_maze_c1_selftest.json`、`all15_maze_c1_selftest.log`、`all15_maze_c1.console.log`（28,914 字节副本）。

截图路径说明（必须如实）：本轮桌面截图用 `CopyFromScreen` 抓主屏，实际拍到了覆盖在前的豆包工作窗口，不是游戏画面，因此这些 PNG 不能当作场景证据。工具里已加入游戏内 `screenshot` 命令落盘 TGA 的采集分支（游戏内截图默认写入 `left4dead2\screenshots\`，既有样例 `all15_maze_r392full_c10000.tga` 2,764,818 字节可证），但该分支本轮未成功验证：加入后一次启动在 t=21.2 瞬时 PROCESS_EXITED（Steam 拉起抖动，未到 Map 行），那次 JSON 记为 CRASH、pass=0/5，cleanup 仍为 procs=0 navhold=0。TGA 采集需下一轮空房间单独验证。

## 七、未覆盖项与边界

- jump_probe、rail_probe 本轮 route 留空（null / samples=[]），接口已在 JSON 结构里预留，未实测。
- 跳点缺口宽度对比（MaxJumpGap=240）、栏杆两侧连续打点（rail_probe）本轮无数据。
- 失败点 cp4 是手写坐标本身被引擎拒入，不是工具误判；下一轮可换一个可达坐标复测。
- 收尾复核：成功跑通那次 finally 后 procs=0、navhold=0、addons 12 个 vpk 归位、maps 无散装 bsp/nav；失败那次同样 procs=0、navhold=0、VPK=12。

## 八、结论

工具骨架完整：参数、预检、addons hold/restore、Steam 拉起、前台校验、绑定单键、console 扫描、JSON 判定、证据目录、进程清理都已就位；14:29 那次跑通了启动/打点/出 JSON 全流程，无 Engine Error、无掉出世界，正确拦下 cp4 的 into-world 硬错。首要未完成项是游戏内证据截图（TGA 分支待验证），其次是 getpos 读回滞后与 nav 命令采集窗口时机。

---

信心指数：6/10。
理由：工具结构、14:29 运行的判定结果与现场清理有 console.log/JSON 佐证，可信；但游戏内截图这一核心证据项未验证，getpos 滞后未修，且报告引用的 14:29 JSON 已被后续瞬时运行覆盖、现场只剩记录数字，故整体不打高分。

---

## 九、后续发现（2026-12-11 17:20）：截图停在出生点的根因

历史 JSON 显示 `all15_highrise_c1` 有 4/5、`all15_island_c1` 有 3/5 的打点命中 `setpos into world, use noclip to unstick yourself!`，但旧脚本仍判 `arrived=true`，且 `screenshot` 写在同一条 setpos 链末尾，导致照片全拍在出生点。详见 `reports\r517_selftest_setpos_bug.md`。

修复：`SETPOS_BLOCKED` 直接判失败；截图不再走游戏内 `screenshot`/F12（否则会落进 Steam 的 `760\remote\550\screenshots`），改为 `Capture-Shot` 整屏外部抓取，到位后直接写 `D:\L4D2_Work\_r517\selftest\<map>\cpNN.png`；未到位不抓屏。上述两张图的旧 `OK` 结论作废，需用新脚本重跑。2026-12-11 16:00–16:40 的 53 张自测截图已移出 Steam 到 `D:\L4D2_Work\shots\r517_steam_quarantine_1211`。

哨兵也已接进 `finally`：每轮收尾自动跑 `steam_shot_sentinel.ps1 -Mode Purge -Since $RunStart`，只清本轮产生的 Steam 截图/缩略图/vdf 失效条目，并打印 `SHOT_SENTINEL=PURGE_OK/FAIL`。2026-12-11 复核状态：游戏内 0、Steam 库 0、缩略图 0、vdf 失效 0，EXIT=0。
