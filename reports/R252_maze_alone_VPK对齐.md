# R252 maze_alone 战役 VPK 对齐

本轮只修 `maze_alone` 的战役包一致性：旧 `maze_campaign.vpk` 里还是 R241 之前的 `maze_alone.bsp`，如果这个包以后被放进 addons，会把 R241 的钢构走道静默覆盖。本轮不重编译地图，只替换包内 `maps/maze_alone.bsp` 与 `maps/maze_alone.nav`。

## 问题

- 旧包内 BSP：15,900,204 B / `DE60A5E6...`。
- 当前 loose BSP：11,364,143 B / `48D09FC4...`；游戏副本同哈希。
- 旧包内 NAV：272,275 B / `E7EF5253...`。
- 当前 loose/游戏 NAV：295,306 B / `85201B24...`。
- R247 15 图只读巡检 89/90，唯一失败项就是 `maze_alone` 的 `pack_match=false`；不是地图本身坏了。

## 动作

- 修改前备份：`D:\L4D2_Work\r252_maze_alone_vpk_20261201-141346`；含 pre/post VPK、BSP、NAV、VMF、计划状态快照与 manifest。
- 解包当前 `maze_campaign.vpk` 全部 191 条，只替换 `maps/maze_alone.bsp`、`maps/maze_alone.nav`，再用 `vpk.exe` 完整重建；没有追加写入。
- 未改 VMF、几何、实体、灯光、天气、换关；未启动 VBSP/VVIS/VRAD。
- 新包没有常驻安装到 addons；测试用临时 `zzzz_r252_maze_campaign_test.vpk`，测完已删除。

## 结果

- VPK：81,658,563 B / `86F8E665...` → 77,145,533 B / `08AAAA37...`，减小 4,513,030 B。
- 条目数 191 不变；变化条目只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 包内 `maze_alone.bsp`：11,364,143 B / `48D09FC4...`，与 loose、游戏副本一致。
- 包内 `maze_alone.nav`：295,306 B / `85201B24...`，与 loose、游戏副本一致。
- c2 BSP 仍为 14,288,433 B / `10AD74DD...`，c3 BSP 仍为 15,805,799 B / `768A177D...`，均与 loose 一致。
- 三张 BSP 的内部 PAK 都保留 `stringtable_dictionary.dct`；`missions/maze_campaign.txt` 未变。

## 载入测试

- 临时 addon 下启动单实例，1280×720，`+map maze_alone`。
- console 7,697 B / `0593CF19...`；`Map: maze_alone` 1 次、`FATAL ERROR` 0、`missing stringtable dictionary` 0、`console_bad=[]`、pass=true。
- 截图 `r252_maze_alone_pack_smoke.png` 1280×720 / `EC9005BE...`；出生室、武器、HUD 正常，没有材质丢失或黑屏。
- 测试后关闭游戏、删除临时 addon；当前 addons 无活跃 maze VPK，游戏继续读 loose BSP/NAV。

## 覆盖与限制

- `covered_maps` = `maze_alone`；15/15 已建，本轮实质改动 1/15；其余 14 图未动。
- R247 唯一失败项的 `pack_match` 已在定向审计中变为 true；但本轮没有重跑 15 图全量，不能把 R247 的 89/90 直接改写为全量 90/90；R262 前仍要跑全量巡检。
- 未做 BOT、走台阶、战斗、换关回归；没有录视频。
- `maze_alone.nav` 只做包内对齐，仍沿用 R241 的同步头文件，没有 `nav_generate`。
- 未把新 VPK 常驻安装到游戏 addons；这是发布包一致性修复，不是运行时切换。
- 回收站：`Clear-RecycleBin C` 返回成功，但当前可见计数 1,237→1,237 未下降，不宣称 C 已完全清空；D 盘 1,349 项未清空。
- staging 192 个文件 / 154,284,835 B 已删除；收尾内存 6,122.8 / 16,010.8 MB，无游戏/编译残留。

## 数据来源

- `reports/r252_maze_alone_vpk_audit.json`
- `reports/r252_maze_alone_pack_audit.json`
- `reports/r252_maze_alone_pack_console.log`
- `reports/r252_maze_alone_pack_smoke.png`
- `reports/r252_maze_alone_cleanup.json`
- `reports/r252_backup_final.json`
- `reports/r247_15map_full_readonly_audit.json` / `.md`
- `tool/r252_maze_alone_vpk_repack.py`
- `tool/r252_maze_alone_pack_audit.py`
- `D:\L4D2_Work\r252_maze_alone_vpk_20261201-141346\backup_manifest_pre.json` / `backup_manifest_final.json`
