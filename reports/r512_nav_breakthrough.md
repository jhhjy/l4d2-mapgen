# R512 无窗口 NAV 生成：暂停已解、速率是瓶颈（2026-12-11）

工程根 `C:\Users\<user>\Documents\agent-workspace\default-workspace`；游戏根 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`。

## 1. 本轮结论（先看这段）

- **失焦自动暂停已确认被 `sv_pausable 0` 解决**：R511 的夹具运行 CPU 冻在 24.5 s 不再变化；本轮把 `sv_pausable 0` 排进 `logic_auto → point_servercommand` 的命令串首位后，CPU 以稳定速率持续增长（20 分钟累计 78.1 s），不再停摆。
- **新的瓶颈是「帧率」而不是「暂停」**：`nav_generate` 的 `Sampling walkable space...` 按帧推进，工具进程与游戏同处 WinSta0，但窗口拿不到真正的输入焦点，引擎按 `engine_no_focus_sleep`（默认 50 ms）把帧率压到约 20 fps，采样 CPU 占用只有约 4–6%。
- 三条提速尝试全部失败并留证：
  1. `+engine_no_focus_sleep 0` → 进图即弹 **Engine Error**（两次复现）；
  2. `+engine_no_focus_sleep 1` + `+fps_max 300` → 同样 **Engine Error**；
  3. `-dedicated`（专用服务器）→ 进程确实以专用服务器参数启动（命令行含 `-dedicated`，工作集 130 MB），但进图后工作集变 843 MB、CPU 冻结，控制台出现 `Map: all15_island_c1` 后不再推进。
- 窗口尺寸 800×450 低于 VGA，也会直接弹 Engine Error（一次复现），已回退 1280×720。

## 2. 本轮唯一有效改动

`tool/r511_make_navharness.ps1`：注入命令由

```
sv_cheats 1;nav_generate
```

改为

```
sv_pausable 0;sv_cheats 1;nav_generate
```

`sv_pausable` 必须最先执行，否则服务器在采样期间仍会接受客户端的 pause 请求。

## 3. 证据

- 暂停对照（R511）：`D:\L4D2_Work\_r511\navharness_all15_island_c1_20261211-073136.log`，CPU 停在 24.5 s、内存 875 MB。
- 解暂停后：`D:\L4D2_Work\_r511\navharness2_run.log`
  - `WAIT i=15 s=32.2 cpu=24.7 … mark=Map: all15_island_c1`
  - `WAIT i=570 s=1146.8 cpu=76.9 …`
  - 20 分 05 秒累计 CPU 78.1 s，NAV 仍未落盘（`NAV_READY=False`）。
- Engine Error 两次：`navharness3_run.log`、`navharness4_run.log`、`navharness6_run.log`，进程 `MainWindowTitle=Engine Error`，CPU 冻在 23.3–23.4 s。
- 专用服务器：`navharness5_ded.log`，进图前 CPU 满核（`cpu=63.9` @62 s），进图后 `cpu=207 → 207` 冻结。

## 4. 新增工具

`tool/r512_nav_patch_bspsize.mjs`：把 NAV 头 offset 12 的 `bsp_size` 改成正式 BSP 长度，其余字节不动，写完回读校验（magic / bsp_size / 长度）。夹具 BSP 比正式件多 2 个实体（island_c1：15,309,392 vs 15,309,148 B），不补这一步引擎会判 NAV 过期。

## 5. 下一步

1. 若本轮 NAV 在 1500 s 内落盘：立即用 `r512_nav_patch_bspsize.mjs` 对齐 `bsp_size`，装进游戏做一次带 NAV 的加载冒烟，确认控制台无「nav 过期/重建」。
2. 若未落盘：说明单图采样在本机需要 >25 分钟；下一轮直接给 island_c1 一次 60–90 分钟的长跑（期间不做任何抢焦点的 GUI 操作），拿到第一个 NAV 后再谈 9 图批量。
3. 提速方向只剩「让引擎认为窗口在前台」：`SwitchToThisWindow` 已能把 `GetForegroundWindow()` 拉到游戏窗口（实测 `same=True`），但 CPU 速率不变，说明引擎判定前台还看别的信号，暂不再投入。
