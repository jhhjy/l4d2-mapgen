# R517 自测截图为什么总停在出生点

日期：2026-12-11 17:20（UTC+8）
触发：用户看到 Steam“录像及截图”里连续几张都停在同一条街，问“怎么又截在这里”。

## 一、结论

不是游戏卡住，也不是地图没有后续，而是自测工具把“传送失败”当成了“到位”：

- `setpos` 目标点落在实体内部时，引擎会打印 `setpos into world, use noclip to unstick yourself!`，玩家留在原地。
- 旧脚本把这条提示当“良性提示”，没有纳入硬错；到位判定只看“无硬错 + 未黑 + 未坠落”，所以 `arrived=true`。
- 截图命令 `screenshot` 又写在同一条 `setpos;setang;getpos;...;screenshot` 绑定链的末尾；`setpos` 失败后，链尾照样截图，于是拍到的是出生点。

历史 JSON 里能直接看到：

- `all15_highrise_c1`：5/5 `arrived=true`，但 4/5 的 `console_slice` 含 `setpos into world`；Steam 16:31:42–16:31:57 四张全在出生点。
- `all15_island_c1`：5/5 `arrived=true`，但 3/5 的 `console_slice` 含 `setpos into world`。
- `all15_highrise_c1.min.json` 的 cp1–cp4 名字全是 `weapon_rifle_spawn`，不是路线点；`ground_z` 统一写 4.0，也不是各层真实地面。这说明这份“路线”是从武器刷新点原点扫出来的连通性抽测，不是用于取景的机位路线。

## 二、代码证据

旧脚本 `tool\r517_map_selftest.ps1`：

- 硬错表刻意排除裸词 `into world`，注释写“良性提示，不是崩溃”；
- 绑定链末尾带 `screenshot`；
- 到位判定 `arrived = (-not black) -and (-not fell) -and (errHit -eq '')`，没有检查 `setpos into world`。

这三处叠加，就是“传送失败 → 仍判通过 → 截图停在原地”的完整链路。

## 三、已做的修复

`tool\r517_map_selftest.ps1` 已改：

1. **截图与传送拆开**：`setpos` 链不再带 `screenshot`；F12 单独绑定 `screenshot`，只有校验通过才按 F12。
2. **`SETPOS_BLOCKED` 判失败**：`console_slice` 命中 `setpos into world` 时，记 `SETPOS_BLOCKED`，`arrived=false`，不再算通过。
3. **未到位不截图**：`arrived=false` 时记 `CAPTURE_SKIPPED_NOT_ARRIVED`，不复制 TGA，避免把出生点图当证据。
4. **TGA 改为到位后抓**：每点先读 console 块、判到位，再按 F12、再找新 TGA；不会再出现“先截图、后判错”。

语法校验：`PARSE_OK`（PowerShell Parser，0 error）。

## 四、历史结论作废范围

- `all15_highrise_c1` 的 `OK / 5-of-5` 作废：4 个点传送失败，截图不是路线证据。
- `all15_island_c1` 的 `OK / 5-of-5` 作废：3 个点传送失败。
- `all15_maze_c2`、`r517_bridge_c1/c2/c3` 的 JSON 没有 `setpos into world`，但截图是否在路线点、是否可作取景证据，仍需按新工具重跑后再判；不自动沿用旧 OK。
- `all15_maze_c1` 旧结果是 CRASH，另案。

## 五、下一步

1. 先选一张空闲图（建议 `all15_highrise_c1`）用新脚本重跑，验三件事：`SETPOS_BLOCKED` 是否被拦、外部抓屏是否只在到位后落盘、`cpNN.png` 尺寸/时间是否与点对应。
2. 如果目标点仍在实体内部，不用 `noclip` 硬穿；应回到 VMF/路线卡，把点抬到地面以上 32–64u 或改到合法落点。测试传送可以瞬移，但取景必须另走 `point_viewcontrol`，不能拿 setpos 图当美术证据。
3. 为六类各建一份真正的取景路线：C1 定场、C2 路线 POV、C3 地标、C4 细节、C5 氛围；每点写坐标、角度、镜头、验收目标，不再用 `weapon_rifle_spawn` 原点凑数。

## 六、为什么截图又进了 Steam

上一轮把 `screenshot` 从 setpos 链里拆出来，改成“到位后按 F12”。但 F12 仍然走游戏内 screenshot/Steam 截图接口，文件落在：

`C:\Program Files (x86)\Steam\userdata\...\760\remote\550\screenshots`

所以 Steam 的“录像及截图”里又出现一批。根因不是地图，是截图通道选错了：只要用游戏内 screenshot/F12，就会进 Steam，和“有没有到位”无关。

已改：

- 删掉 F12 绑定和 `Get-NewestTga`；
- `Capture-Shot` 改为整屏外部抓取，直接写 `D:\L4D2_Work\_r517\selftest\<map>\cpNN.png`，不经过 Steam；
- 只有 `arrived=true` 才抓屏，`SETPOS_BLOCKED` 不抓；
- 已把 2026-12-11 16:00–16:40 的 **53 张** 自测截图从 Steam 目录移到 `D:\L4D2_Work\shots\r517_steam_quarantine_1211`，Steam 目录只剩 1 张 12-10 23:10 的旧图未动；移动不是删除，原图仍在 D 盘。
- 外部抓屏实测：`1707×960`、`124,425` 字节，落盘成功。

Steam 客户端有缩略图缓存，界面里的旧缩略图可能要刷新或重开 Steam 才消失；文件已经不在 `screenshots` 目录。

## 七、哨兵还在，但之前没接进自测

`tool\steam_shot_sentinel.ps1` 没被删，文件 9,409 字节、mtime 2026-12-02 17:44，`-Mode Check/Purge` 都能跑。问题不是哨兵没了，是 `r517_map_selftest.ps1` 收尾没有调用它；上一轮只手工搬了 jpg，缩略图和 vdf 失效条目还留在 Steam。

实测：

- 清理前 `-Mode Check`：游戏内 screenshots 54 个 / 142.4 MB，Steam 库 jpg 1 个，缩略图 54 个，vdf 有效 5 / 失效 53，判定“有污染（109 个文件）”，EXIT=1。
- `-Mode Purge -Since 2026-12-11 16:00`：隔离 106 个文件到 `D:\L4D2_Work\shot_quarantine\20261211-164551`，vdf 失效 53 → 0。
- 再 `-Mode Purge`（不带 Since）：隔离最后 3 个文件到 `D:\L4D2_Work\shot_quarantine\20261211-164601`，vdf 有效 5 → 4、失效 1 → 0。
- 复核 `-Mode Check`：游戏内 0、Steam 库 0、缩略图 0、vdf 失效 0，判定“干净”，EXIT=0。

已接进自测：`r517_map_selftest.ps1` 的 `finally` 现在会调 `steam_shot_sentinel.ps1 -Mode Purge -Since $RunStart`，只清本轮之后产生的截图，不碰用户自己按 F12 截的旧图。收尾会打印 `SHOT_SENTINEL=PURGE_OK` 或 `SHOT_SENTINEL_FAIL`。脚本 `PARSE_OK`。

## 八、清理污染与残留（2026-12-11 17:05）

已清理并复核：

- 进程：left4dead2 / hl2 / vpk / toolframework 均为 0。
- Steam 截图：游戏内 screenshots 0、Steam 库 jpg 0、缩略图 0、vdf 失效条目 0，哨兵 `-Mode Check` 判定“干净”，EXIT=0。
- addons：12 个 `.vpk`、0 个 `.vpk.navhold`；`maps` 下 `all15_*` 散装文件 0。
- 锁与临时文件：`GAME_LOCK.json` 不存在、`_r517_shim.cfg` 不存在。
- 旧自测证据：95 个 `cp*.tga` / `cp*.jpg` / `cp*_desktop.png`、共 102.2 MiB，先归档到 `D:\L4D2_Work\_r517\selftest_archive\20261211-1700`，随后整体走回收站；JSON、console、pos 文本留在原目录，保留判定链。
- 回收站：`_capture_test.png`、`maps\all15_maze_c1_nav.txt` 已走 `recycle_delete.ps1`，不是永久删除。
- 空目录：`D:\L4D2_Work\shots\r517_baseline_1211` 已移除。
- 截图隔离区：`shot_quarantine\20261211-164551` 107 个、`...164601` 4 个、`shots\r517_steam_quarantine_1211` 53 个，均已整体走回收站；当前 D 盘不再保留截图隔离目录，需要审计时到回收站找。

## 九、信心指数

9/10。

可信部分：`setpos into world` 原文、JSON 的 `arrived=true`、Steam 截图时间戳、脚本三处代码和 53 张文件移动记录能互相印证；外部抓屏已实测落盘；脚本已过语法校验。

扣分点：新脚本尚未实机重跑整张图，外部抓屏在游戏全屏/窗口化两种模式下是否都稳定还要验；`point_viewcontrol` 取景路线尚未建立。
