# R260 skyscraper_c2 检修口视觉收口

- 执行时间：2026-12-01 20:37–21:32（UTC+8）
- 目标图：`skyscraper_c2`
- 15 图覆盖：15/15 已建、15/15 有历史实质优化记录；本轮唯一正式改动 `skyscraper_c2`，正式改动累计 1/15。
- 本轮只做一个高价值改动：给 R259 拆墙检修口补门楣、两侧卷帘导轨和检修灯；不新增 NAV、不改碰撞主路径。

## 1. 最终正式改动

R259 的 111 宽、104 净高检修口保持原样；本轮在其外侧增加：

| 件 | 实体/类型 | 范围或原点 | 材质/参数 |
|---|---|---|---|
| 混凝土门楣 | `R260_SERVICE_FRAME` / `func_detail` | x -3029.4..-3013.4，y -351..-208，z480..492 | `coord2map/city_facade_concrete` |
| 南卷帘导轨 | `R260_ROLLUP_GUIDES` / `func_illusionary` | x -3029.4..-3024.4，y -335..-329，z388..474 | `coord2map/city_metal` |
| 北卷帘导轨 | 同上 | x -3029.4..-3024.4，y -230..-224，z388..474 | `coord2map/city_metal` |
| 检修灯 | `R260_SERVICE_LIGHT` / `light` | origin -3025 -280 440 | `_light "255 236 200 800"`，`_distance "300"` |

- 门楣只在上方，不进入人物/BOT 的头部空间。
- 两侧导轨改为 `func_illusionary`，只提供视觉，不参与实体碰撞，避免重演 R260 首版门柱把 BOT 挡在洞口外。
- 首版南北门柱、第二版南门柱和导轨顶横梁均已不在最终 VMF 中。
- 最终 VMF：`5,437,007 B / E476C827A1A1575158D107C2AB2ED93D6F683F5679646BF917AAC05A59BDB5DA`；solid `2,566`，func_detail `39`，light `139`。

## 2. 编译与安装

- 编译脚本：`tool/r260_compile_skyscraper_c2.ps1`。
- 最终编译结果：`COMPILE_OK bytes=29188648`；`VRAD_EXIT=0`；日志只有 `Warning: Fell out of small block heap!`，无 leak/error。
- 补 DCT/VMT 后正式 BSP：`30,766,993 B / 39970FF31EC2132720DA2548ACAC06101178D5741C7135269CCE61D0E2F85E2F`；实体 `1,155`，静态道具 `668`，动态道具 `805`；PAK `1,578,345 B`，DCT `1,491,159 B / 64F1DA7B...`，VMT `174 B / AACF0B45...`。
- 正式 NAV：`3,593,603 B / 79E93DE86858C26FAFA3354D4FFC5D4D99B7E60D2BE9592C8D68032FA2DFACAB`，头部 `30,766,993`；游戏 `left4dead2/maps/skyscraper_c2.bsp/.nav` 与工程同哈希。
- 审计文件：`reports/r260_service_portal.json`、`r260_skyscraper_c2_compile.log`、`r260_pak_dct.json`、`r260_nav_install.json`。

## 3. 正式 smoke 与门洞实拍

- `reports/r260_formal_smoke.json`：`loaded=true`、`bad=[]`；正式 smoke 截图 `r260_skyscraper_c2_formal_smoke.png`，1280×720 / `1,539,073 B / 4E802B1E...`，内容仍是出生房间，不作为门洞证据。
- 门洞相机 `reports/r260_door_cam.json`：`loaded=true`、`script_load=true`、`think_start=true`；`R260_CAM_POS x=-2900 y=-230 z=376`；截图 `r260_skyscraper_c2_door_visual.png`，1280×720 / `1,491,215 B / 1407252D...`。
- 实拍判断：门楣和右侧竖向导轨可见，洞口轮廓已从“整段墙被切”变成有框的检修口；但**洞口内侧仍黑，检修灯没有形成明显光斑/亮面**。灯位与亮度仍需下一轮修正，不能写“灯效完成”。

## 4. BOT 回归（关键未达标项）

- `reports/r260_deck_bot_audit.json` 最终：`pass=false`、`bot_pass=false`、`top_surface_pass=true`、`nav_txt_ok=false`、`bots_on_deck=1`、`bots_on_top=2`。
- BOT0：final `(-3067.22, -259.994, 400.031)`，46 个 z400 采样，`on_deck=true`、`on_top=true`。
- BOT1：final `(-3100.86, -286.663, 412.281)`，`on_deck=false`、`on_top=false`。
- BOT2：final `(-3094.03, -319.046, 412.281)`，`on_top_samples=1`，`on_deck=false`。
- NAV 日志仍正常：`ground_north id=283`、`step_low id=3086 c=-3087.5,-225,388.031`、`deck id=10688 c=-3098,-285.5,400.031`；`ground_to_step ok=true count=4`、`ground_to_deck ok=true count=3`、`step_to_deck ok=true count=1`，三条 `R257_BOT_CMD ok=true`。
- `nav_txt_bytes=0`，所以顶层 `pass=false` 的 NAV 文本项仍未解决。BOT 失败点仍表现为 z412.281 上层沿，而不是 NAV 缺面。
- 与 R259 对比：R259 曾 3/3 到 z400 主台；R260 当前只有 1 个 BOT 稳定落 z400，另外两个落在 z412.281。**这是视觉收口带来的 BOT 回归，用户未验收，不能当作通过。**

## 5. 失败/风险

1. 最终门洞的灯没有可见光斑，内侧仍暗；灯位在 `-3025`，可能被门洞遮挡或亮度衰减不足。
2. BOT 只 1/3 严格落在 z400；2/3 站上 z412 上层沿，低于 R259 的 3/3，原因尚未定位。
3. `nav_analyze` 仍输出 0 B，`nav_txt_ok=false`；这是审计工具/文本导出的旧问题。
4. R260 尚未跑 15 图全量巡检；R247 旧结论仍是 `89/90`，不能写 `90/90`。

## 6. 备份与清理

- 改动前 R259 正式备份：`D:\L4D2_Work\r260_skyscraper_c2_backup_20261201-203755`，含 VMF/BSP/NAV 与游戏文件。
- R260 最终备份：`D:\L4D2_Work\r260_final_install_20261201-2130`，含 VMF `5,437,007 B`、BSP `30,766,993 B / 39970...`、NAV `3,593,603 B / 79E93...` 及游戏同名文件。
- 已删除：`maps/_r260_bot_probe.bsp`、`maps/_r260_door_probe.bsp`、`D:\L4D2_Work\r260_portal_stage` 临时 scratch。
- 收尾：可用内存 `6,626 MB`；无 `left4dead2/vbsp/vvis/vrad` 残留；C 盘 `127.32 GB`、D 盘 `184.78 GB` 可用；`Clear-RecycleBin -Force` 返回成功。

## 7. 下一轮

- R261 优先：定位 BOT 在 z412.281 上层沿的物理/寻路原因；先用 R259 正式 BSP 做同脚本对照，确认 R260 门楣/导轨是否造成回归。若确认是视觉件导致，撤回门楣或把门楣也改为非碰撞视觉件。
- 同步修灯：把 `R260_SERVICE_LIGHT` 移到洞口前缘可见位置，并在门楣下加一个可见灯具外壳/发光面，避免“有 light 实体但没有可见光斑”。
- R262 前补一次 15 图全量只读巡检；当前只能引用 R247 的 `89/90`，不能写 `90/90`。
- 之后回到 `maze_alone` 楼梯井 `hole_to_deck=false` 与 `maze_c2` 1/3 BOT 的欠账。

## 8. 证据索引

- 文件/哈希：`r260_service_portal.json`、`r260_pak_dct.json`、`r260_nav_install.json`、`r260_formal_smoke.json`、`r260_door_cam.json`、`r260_deck_bot_audit.json`。
- 截图：`r260_skyscraper_c2_door_visual.png`（门洞最终实拍）、`r260_deck_bot_30s.png`、`r260_deck_bot_75s.png`。
- 编译日志：`r260_skyscraper_c2_compile.log`；BOT 控制台：`r260_deck_bot_console.log`；门洞相机控制台：`r260_door_cam_console.log`。
