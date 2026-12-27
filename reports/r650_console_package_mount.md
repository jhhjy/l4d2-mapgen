# R650 控制台六类战役新包真实游戏挂载验收与 mission/addoninfo 无 BOM 修复

- 日期：2026-12-27
- 基线提交：`d0bb1b5fa7eef3ddbafb76492baa2690c48a619c`（R649）
- 结论：**修复 1 个真实打包缺陷后重编，干净环境独立验收 6/6 PASS，真实游戏挂载验收 6/6 PASS；0 fatal、0 缺素材命中、12 张官方抓图正常**
- 范围：R649 六套新 VPK 的游戏内真实挂载验收、暴露出的 mission/addoninfo UTF-8 BOM 缺陷修复、干净影子仓库重编与复验；不推送、不改正式发布包与 NAV 流程
- 统计与逐类原始数字：`reports/r650_console_package_mount_stats.json`（16,303 B，SHA256 `11DF935B438AE8DD855C665546F9B2BC73DF9B7A5AB39FB7034F127DB56A28B7`）

## 1. 问题与目标

R649 已在干净环境完成控制台 `-Compile -Package` 六类 18 图打包与文件级校验，但尚未把 fresh VPK 放进真实游戏挂载。本轮先补这一层真实验收，验证自包含素材闭包在游戏内真实可用。

首次用 R649 旧 `bridge` 包挂载时，游戏约 20 s 已进入 `Host_NewGame on map bridge_c1`，但 console.log 重复出现：

- `KeyValues Error: LoadFromBuffer: missing { in file missions/bridge.txt`（48 行）
- `MissionManager: Mission file "missions/bridge.txt" is missing name and version`（2 行）

根因：`tool/build_type_campaign.ps1` 在 Windows PowerShell 5.1 下用 `Set-Content -Encoding utf8` 写 `missions\*.txt` 与 `addoninfo.txt`，PS5.1 会写入 UTF-8 BOM（并自动补尾随 CRLF）。Source KeyValues 把 BOM 当正文，mission 注册失败。R649 的文件级校验未覆盖这一真实打包缺陷。

## 2. 代码修复

| 文件 | 改动前 SHA256（HEAD） | 改动后 SHA256 | 改动 |
|---|---|---|---|
| `tool/build_type_campaign.ps1`（107,740 B → 108,134 B，+6/-2 行） | `C273C967F6651E03FAEACC1973E1DC8CD04DF72DCEC6F3F84AF68CA201FCBE73` | `F144E012C4B86173586D259CE21661D829DFC29C76484EDE7788FBC7A3D39C5D` | 两个文本文件改用 `[IO.File]::WriteAllText(..., New-Object System.Text.UTF8Encoding($false))` 无 BOM 写入；加 R650 中文注释 |

- 改动后六套 VPK 均比 R649 对应旧包小 10 B。以 `bridge` 逐字节对照：`missions/bridge.txt` 与 `addoninfo.txt` 各少 3 B UTF-8 BOM 与 2 B 尾随 CRLF，去掉这两项后正文与旧包逐字节一致（5 B × 2 文件 = 10 B）。
- `git diff --check` 通过；工作区仅此 1 个代码文件修改（另有既有 6 个未跟踪 `reports/r148_campaign_*.json` 不纳入本轮提交）。

## 3. 干净环境重编与独立验收

- **影子仓库 `clean_repo`**：HEAD `d0bb1b5` 经 `git archive` 解包 694 文件（无 `tool/generated`、无 `tool/.cache`），叠加本轮修复后的 `tool\build_type_campaign.ps1`。
- **隔离 GameDir `iso_game`**：147 文件 = 146 个干净模板文件复制 + 真实游戏 `bin\vpk.exe`；无 loose `maps\credits.bsp`。
- **离线约束**：`NODE_OPTIONS=--import=file:///D:/L4D2_Work/_r647_work/offline_fetch_guard.mjs` 禁止外网抓取。
- **命令参数**：`-Type <t> -Name <t> -Center 22.8170,108.3665 -OutDir out_<t> -GameDir iso_game -Compile -Package -Weather auto -TimeOfDay auto`，六类逐类顺序执行。
- **独立验收 `verify_r650.py`**：除 R649 的 VPK/staging/闭包对照外，新增按条目读取原始字节，强制核验 mission 与 addoninfo 无 UTF-8 BOM、mission 含 `"Name"`/`"Version"`。

| 类型 | 重编耗时 s | exit | VPK 字节 | 条目 | 自制 | 冲突 | 无 BOM | 独立验收 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| bridge | 22.012 | 0 | 45,242,571 | 20 | 14 | 0 | 2/2 | PASS |
| maze | 52.233 | 0 | 92,543,230 | 18 | 12 | 0 | 2/2 | PASS |
| metro | 186.020 | 0 | 101,946,121 | 80 | 74 | 2 | 2/2 | PASS |
| island | 110.126 | 0 | 207,280,770 | 62 | 56 | 0 | 2/2 | PASS |
| wheat | 414.530 | 0 | 186,378,351 | 71 | 65 | 0 | 2/2 | PASS |
| highrise | 357.752 | 0 | 345,355,076 | 143 | 137 | 2 | 2/2 | PASS |
| **合计** | **1,142.673** | **6/6=0** | **978,746,119** | **394** | **358** | **4** | **12/12** | **6/6 PASS** |

- 六类 stderr 均 0 B；`r650_verify.json` 为 `all_pass=true`、errors 全空；`reference_r631.exact_match=true` 6/6（highrise 仍对照 R631 `city` 主题）。
- 新 VPK SHA256：bridge `C4042CFD73DCC7F3E8B14F5B05F8FA4DAAB3A47C36FC50E402FCF9268E36F5D5`；maze `982B00ED96B904247104C36ACA2ADC5878715A891D9819A2C3130243D99C476F`；metro `E2FECA387370902A7BCA2884C62B0A4C1EB562259E309DF52F7A80DD9D3EEAA8`；island `F349E274E2303C74D8E31D9A8AB16D9A9B169B96F4FDD851913CD1E9B51C2A`；wheat `6A6103174BBD43EA49E63ACF426B851F178C36535743883D4B2A7769D617B1AD`；highrise `C6BCED99024ED6D88EB8A414EE1A976FECDA4B55AC4FD41026968AA46D218881`。

## 4. 真实游戏挂载验收

每类流程：复制新 VPK 到真实游戏 `left4dead2\addons\<type>_r650_fresh.vpk` 并核对 SHA，临时显式启用测试包、写入只停导演/保不死的 cfg；窗口化 1280×720 无边框、带 `-novid` 启动 `map <type>_c1 coop`；以 `Host_NewGame on map <map>` + `Map: <map>` 双命中判定 ready；控制台扫描 fatal 与缺素材关键词；通过官方 `tool/capture-game.ps1` 抓出生点（spawn）和自然鼠标移动/抬头后（look）各 1 张图；结束后归档测试包/cfg/console 并还原运行时文件与受保护夹具。

| 类型 | 地图 | ready s | fatal | asset_hits | 截图（字节 / 亮度） | 抓图 | 移动/存活 | 结果 |
|---|---|---:|---:|---:|---|---|---|---|
| bridge | bridge_c1 | 19.3 | 0 | 0 | spawn 912,571 B / 52.86；look 909,012 B / 56.47 | 2/2 | 移动✓、存活✓ | PASS |
| maze | maze_c1 | 19.6 | 0 | 0 | spawn 1,049,960 B / 116.83；look 1,035,591 B / 127.21 | 2/2 | 移动✓、存活✓ | PASS |
| metro | metro_c1 | 19.6 | 0 | 0 | spawn 976,352 B / 133.29；look 577,100 B / 182.93 | 2/2 | 移动✓、存活✓ | PASS |
| island | island_c1 | 20.5 | 0 | 0 | spawn 920,441 B / 67.22；look 772,277 B / 132.75 | 2/2 | 移动✓、存活✓ | PASS |
| wheat | wheat_c1 | 20.1 | 0 | 0 | spawn 1,141,764 B / 96.78；look 831,736 B / 160.35 | 2/2 | 移动✓、存活✓ | PASS |
| highrise | highrise_c1 | 21.7 | 0 | 0 | spawn 914,180 B / 80.31；look 814,185 B / 93.63 | 2/2 | 移动✓、存活✓ | PASS |
| **合计/平均** | **6 张首图** | **120.8 / 20.133** | **0** | **0** | **12 张共 10,855,169 B；亮度 52.86–182.93，均值 108.39** | **12/12** | **6/6** | **6/6 PASS** |

- 六类均 `pack_match=true`、`addon_copy_sha_match=true`、`ready=true`、`map_ok=true`、`alive_mid=true`、`alive_now=true`、`movement_used=true`、`setpos_used=false`。
- 最终抓图全部由官方 `tool/capture-game.ps1` 产出（853×480，exit=0）：`logs\mount_<type>\l4d2_20261227_07*.png`。
- 目检 12 张最终截图：均无紫黑缺材质或全黑画面。maze 可见砖墙、管道、地面武器/杂物与目标 HUD；island spawn 可见棕榈树、木平台、草地、建筑与角色模型（look 为贴近角色抬头看到帽檐底面，模型贴图正常）；wheat 可见角色近景与红砖墙；highrise 可见红砖墙与木梁天花板；metro 可见石材/瓷砖地面、浅色面板与角色腿部；bridge 为近景混凝土墙面与地面。本轮仅允许自然出生与相对鼠标移动/抬头，禁止 `setpos`，近景构图不替代 R638 正式包全景美术实拍。
- 最终 console 中 `Invalid counterterrorist spawnpoint` 等告警在 R638 正式包挂载中同样存在；metamod 插件签名/字体/无 NAV 提示为既知非致命行，不计入 fatal 与 asset_hits。

## 5. 真实游戏恢复与环境快照（如实边界）

| 项目 | 挂载前 | 六类最终挂载后 | 差异 |
|---|---:|---:|---|
| 文件总数 | 84,441 | 84,441 | 0 新增 / 0 删除 |
| 整树快照文件 SHA256 | `0CEDAA8D248F9CFE6C33E1D66013EEECBE2BCDA41EB9256C99989E31FFA1987F`（`real_game_snapshot_before.txt`） | `CF86970FA30BAB1FC20CB4752AE7A3D221ECF3818E6FC0611F265E4C0DE3E327`（`real_game_snapshot_after.txt`） | 仅 `left4dead2\demoheader.tmp` 一行不同：159,841 B → 0 B，mtime 保持 `639338902449487633` |

- 其余 84,440 个文件的相对路径、字节数、mtime 行完全一致。六类脚本结束均记录 `RUNTIME_FILES_RESTORED` / `RUNTIME_FILES_FINAL_RESTORED=true`；受保护夹具 `RESTORED_ITEMS=9`；当前 `addons` 无 `*_r650_fresh.vpk`、`cfg` 无 `r650_*`、无 `console.log`、编译/游戏/vpk 进程 0。
- **必须披露的恢复边界**：首次使用 R649 旧包试验（`attempt1_failed`）时，游戏写入并改动了 6 个运行时文件，其中 `demoheader.tmp` 因首次失败运行被强制终止截断为 0 B（原 159,841 B 内容不可恢复）；`addonlist.txt` 由 44 B 被改写为 46 B，原文件无备份，现按原 44 字节格式重建为 `"AddonList"\n{\n\t"island_campaign.vpk"\t\t"1"\n}\n`（内容为按字节格式推断）；自定义 logo `04.vmt`/`04.vtf` 与 `serverconfig.vdf` 仅确认文件长度和 mtime 与 R649 前快照一致、无原始字节备份，不能排除首次启动已重写其内容；`steam_appid.txt` 同样按快照恢复。当前快照已与“首次失败后恢复基线”一致，但相对 R650 开始前快照仍只有上述 `demoheader.tmp` 长度差异，**不能宣称真实游戏目录 100% 字节级未变**。
- 首次旧包失败证据保留在 `attempt1_failed\mount_bridge\archive\console.log`（9,336 B，48 行 KeyValues Error + 2 行 mission missing name/version），未覆盖。

## 6. 边界与未覆盖项

1. 六套 R650 新 VPK 默认不含 NAV（`nav_entries=0`）；本轮真实验收覆盖战役入口、真实挂载、存活、自然移动/抬头、截图与缺素材扫描，不覆盖感染者寻路/完整可玩对局，正式可玩包仍需既有 NAV 流程。
2. 控制台 `-Type` 六类为 bridge/maze/metro/island/wheat/highrise；`city` 为 highrise 对应主题，与 R631 city 正式包闭包一致。`cruise`/`skyisle` 实验分支未在本轮实跑。
3. 六类挂载无残留，但真实游戏目录存在第 5 节所述 `demoheader.tmp` 与 6 个首次启动运行时文件的恢复边界，须如实记录；后续如再跑真实游戏测试，继续用临时备份/恢复并避免强制终止造成临时文件截断。
4. R644–R650 均只本地提交、不推送；当前时间 2026-12-27 上午不在 12:00–24:00 授权窗口。窗口内需统一 `git push origin main` 并用 `git ls-remote origin refs/heads/main` 核验成功后才把 QUEUE 对应项标为 DONE。

## 7. 验证来源

| 证据 | 路径 | SHA256 |
|---|---|---|
| 独立验收结果（6/6 PASS） | `D:\L4D2_Work\_r650_work\r650_verify.json`（16,896 B） | `9494E6409B743125D5181694F0C36D104FB62817DB738771F42758E3B7538B03` |
| 构建清单（六套 VPK 路径/字节/哈希/条目/无 BOM） | `D:\L4D2_Work\_r650_work\r650_build_manifest.json`（3,169 B） | `59495CA7C845A7BCC085ED2FE3AC9EB9E606A2E575A4A78087AFDFDCB49DC79C` |
| 合并六类挂载结果 | `D:\L4D2_Work\_r650_work\r650_mount_results.json`（26,585 B） | `AC93559992F28CF969363005BAF02EAF830FD6CEF8BA88674B73585CB9554ECC` |
| 首次旧包失败 console | `D:\L4D2_Work\_r650_work\attempt1_failed\mount_bridge\archive\console.log`（9,336 B） | `BB8B1010223FAB0885B539ABEB2DF0C22A51F43AA1AEFBC9AFF359C7C9261387` |
| 重编日志/元数据 | `D:\L4D2_Work\_r650_work\logs\full_<type>.{meta.json,out.log,err.log}` | 由统计 JSON `clean_rebuild.builds[]` 汇总 |
| 最终挂载日志与截图 | `D:\L4D2_Work\_r650_work\logs\mount_<type>\`（含 `archive\console.log` 与 12 张 PNG） | 截图/时间/亮度见统计 JSON `real_game_mount.per_type[]` |
| 快照前后与备份 | `D:\L4D2_Work\_r650_work\real_game_snapshot_{before,after}.txt`、`game_runtime_backup\` | 快照哈希见第 5 节 |
| 统计 JSON | `D:\L4D2_Work\repo\reports\r650_console_package_mount_stats.json`（16,303 B） | `11DF935B438AE8DD855C665546F9B2BC73DF9B7A5AB39FB7034F127DB56A28B7` |

说明：本报告全部耗时、字节、条目、文件数、亮度与哈希均由上述落盘文件及 `_r650_work\build_stats_r650.py` 自动汇总，无手填估算；挂载结果由 `run_vpk_mount_r650.ps1` 逐类落盘，合并与统计脚本仅做读取/汇总。

## 8. 信心指数

**9.3 / 10**。扣分点：① 首次旧包失败试验对真实游戏运行时文件造成 `demoheader.tmp` 截断及部分运行时文件仅长度/mtime 恢复，无法做到字节级回滚证明；② 新生 VPK 无 NAV，未覆盖感染者完整寻路/对局；③ 挂载截图受自然出生朝向限制为近景，不能替代 R638 全景美术实拍，但缺素材/材质/入口/存活/移动验收证据完整（6/6、fatal=0、asset_hits=0、12 张图正常）。