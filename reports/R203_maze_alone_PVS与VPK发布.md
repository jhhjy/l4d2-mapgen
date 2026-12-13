# R203 maze_alone：补 PVS、同步 NAV 头、重打 VPK

本轮只做一件事：把 R202 的 `maze_alone` 从“能在松散 BSP 进图”推进到“发布包里 PVS 不为 0、NAV 头与 BSP 对齐、15 图巡检通过”。

## 做了什么

1. `vvis -fast -game` 补可见性。
2. 把 NAV 头里的 `bsp_size` 从旧值改成新 BSP 尺寸。
3. 用 `r203_repack_r202.py` 只替换两个条目重打 VPK。
4. 跑 15 图只读巡检。
5. 用打包后的正式地图跑 45/90 秒 BOT 冒烟。

## 数据

- BSP：`15,818,832 B`，SHA256 `D2AC227FE63C395AD68F9400F29D5643A6D9607A5516E5FA425B619EA9B2F645`。
- PVS：`614,872 B`，不再为 0。
- PAK：`1,579,220 B`，stringtable 字典保留；entities `511`；HDR `5,198,652 B`。
- NAV：`259,017 B`，SHA256 `008953F21680BBFB199521F2F31BB1177C573FAA35EE56ACB143D3A64F0ED91C`；v16；668 面；头 `bsp_size=15,818,832`。
- 独立包 `maze_alone.vpk`：`16,078,510 B`，4 个条目，SHA256 `EC4002D581100F82B87BDEB1C14C92497EB602D53BA13C02AAD386BF92A2259A`。
- 战役包 `maze_campaign.vpk`：`80,451,263 B`，191 个条目，SHA256 `C183D32A6AC7F736305F7278D79EF8E478BB33AD458E8F4E4776E32CFF90FFCA`。
- 两个包的变化条目都只有 `maps/maze_alone.bsp` 和 `maps/maze_alone.nav`。
- 15 图巡检：`75/75`，`all_pass=true`；`maze_alone` 的游戏哈希、战役包均为 OK。
- 游戏 `addons` 已存在同名两个包，大小分别为 `16,078,510 B`、`80,451,263 B`。

## BOT 复测

打包版跑 45 秒和 90 秒：

- 45 秒：Coach、Ellis 在 96 台板区，Rochelle 不在画面。
- 90 秒：同一画面，Coach、Ellis 仍在台板，Rochelle 仍不在画面。
- 玩家 HUD 为 `2400 1600 68`，是站在台板边缘/上层台阶上，不是台板中心 96；不影响 BOT 已在台板这一事实。

## 风险与未解决

- `maze_alone` 的 `static_props` 仍是 0，旧版是 243；这轮没有把旧静态道具合并回来。盲拷旧 staticprop lump 会让道具错位、浮空，不符合“贴近现实”的要求，暂不硬合。
- 第三名 BOT Rochelle 仍未确认上台板；90 秒画面里没有她。
- `maze_alone_install.vpk` 仍在 `D:\L4D2_Work\_vpk_disabled`，没有放回游戏。
- `bin\libcef.dll` 仍是 `libcef.dll.broken`；自动化继续用 `-nocef` 且不带该 DLL。

## 证据

- 打包数值：`reports/r203_repack_audit.json`。
- vvis：`reports/r203_vvis_fast.log`。
- NAV 头：`reports/r203_nav_patch.log`。
- 重打包：`reports/r203_repack_post_vvis.log`。
- 巡检：`reports/R203_allmaps_audit.json`、`R203_allmaps_audit.md`、`r203_allmaps_audit_run.log`。
- BOT：`reports/r203_bot_deck_run.log`、`r203_bot_deck_45s.png`、`r203_bot_deck_90s.png`。
- 备份：`D:\L4D2_Work\r203_before_vvis`、`r203_before_vvis_pack`、`r203_before_pack`。

## 下一步建议

优先处理 `static_props=0`：在生成器里给主路两侧和台板加 `prop_static`，随 VMF 编译进 staticprop lump，而不是从旧 BSP 盲拷。这样既能恢复视觉密度，也不会让道具浮空或穿墙。Rochelle 上台板则单独做一次长时观察，确认是 NAV 断点还是被 props 卡住。
