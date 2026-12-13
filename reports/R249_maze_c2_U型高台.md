# R249 maze_c2 中央主线 U 型高台

## 结论

R249 只做一件事：在 `maze_c2` 中央直线主线的 `x1760..2080 / y1360..1784` 段，加一座 **U 型高台**，用 17 个 `func_detail` brush 做成三面环台、北侧两组四级上台阶、南侧两组三级下台阶，台面高 32。它把原来 3,904 单位长的纯直线路线改成“上台阶—沿台面折返—下台阶”的立体路线，同时保留中央庭院与两侧绕行空间。

终审 `reports/r249_maze_c2_final_audit.json` **21/21 pass=true**；正式 smoke 1280×720、同机位改前/改后、俯视 footprint 覆盖图均通过。游戏已安装最终 BSP，VPK 已重打且只变 c2 BSP。**NAV 没有重建**，这是本轮最大的未验证项。

## 源文件纠正

- `maps/maze_c2.vmf` 是精简副本：1,740,127 B / `A4CB...`，只有 513 实体，**0 个 `prop_static`**。
- 第一次直接编译 root VMF，得到 9,591,896 B、513 实体、0 静态道具；旧 BSP 本来有 638 实体 / 243 静态道具，属于重大回归。已立即停止，root VMF/BSP 从备份恢复为 1,740,127 B / `A4CB...` 与 14,255,748 B / `7011...`，废弃该产物。
- 真正的可重编译源是 `maps/campaign/maze_c2.vmf`：1,800,782 B / `2F4E...`，903 实体、243 静态道具。
- 先补回 6 个后期道具：`r143_maze_c2_hosebox`、`r150_maze_c2_dumpster`、`r153_maze_c2_generator`、`r155_maze_c2_extinguisher`、`r156_maze_c2_barrel`、`r158_maze_c2_crate`；VMF 变为 1,803,212 B / `7105...`。
- 再注入 U 台；最终 campaign VMF 1,831,114 B / `2B4F599C3A432D3CFC2E230405F45D5F72F8F7AB4A22CEF116724983F958C60A`，903 个 VMF 实体、243 个 `prop_static`。
- root `maps/maze_c2.vmf` 已同步为同一份 campaign VMF；以后不再把 root 精简版当编译源。

## 几何

- U 台外轮廓：`x1760..2080 / y1360..1784`，台面 `z=32`，底面 `z=0`。
- 西腿：`x1760..1840 / y1424..1640`；东腿：`x2000..2080 / y1424..1640`；南横台：`x1760..2080 / y1640..1720`；三面围合，北侧开口。
- 北侧上台阶：西、东腿各 4 级，`y1360..1424`，每级高 8、深 16，高度 8/16/24/32。
- 南侧下台阶：西、东腿各 3 级，`y1720..1768`，高度 24/16/8。
- 共 17 个轴对齐 brush，放入一个 `func_detail`（VMF 实体 17，17 solids）；顶面 `concrete/concrete_floor_01`，侧面 `concrete/cinderwall02`。
- 选址避开 `x1780..1804 / y1024..1280` 墙段、`1880,1192` 消防栓等既有实体；中央庭院保留 `z=0` 地面，玩家可从庭院穿行，也可从两侧上台面折返。

## 编译与 BSP

- `VBSP_EXIT=0`、`VVIS_EXIT=0`（`-fast`）、`VRAD_EXIT=0`（`-hdr -final`）；日志 `reports/r249_maze_c2_compile.log`。
- 编译统计：949 brushes、5,694 brushsides、19,532 triangles；无 leak/fatal/no visible/bounds 错误。
- 编译中间 BSP 12,709,428 B；实体 **638**、静态道具 **243**，与旧 BSP 的 638 / 243 完全一致，说明 6 个后期道具已补回且没有静默丢失。
- PAK 原只有两张 cubemap，缺 DCT；从旧 BSP 提取 `stringtable_dictionary.dct`（1,492,171 B / `B8999E...`），保留新 cubemap，重建 PAK 后追加到 BSP 末尾。
- **PAK 头踩坑**：第一次追加时把 offset/length 写进了错误的 16 字节字段，游戏报 `Incompatible pack file detected! File is compressed`，`Map: maze_c2` 不出现。修正为 `offset=12,709,428 / length=1,579,005 / version=0 / four=0` 后通过；错误头部 BSP 已作为失败中间件删除。
- 最终 BSP：`maps/campaign/maze_c2.bsp` 14,288,433 B / `10AD74DD9EB72188FBB6597EDF5186A9082FE189E6561D578214714301AAD7F9`；638 实体、243 静态道具；PAK 条目 `cubemapdefault.vtf`、`cubemapdefault.hdr.vtf`、`stringtable_dictionary.dct`。
- DCT 路径计数：`maps/maze_c2.bsp=2`、`maps/maze_c2.nav=1`；无 `r249/test_dct` 残留。

## 安装与 VPK

- `maps/maze_c2.bsp`、游戏 `left4dead2\maps\maze_c2.bsp`、`maps/campaign/maze_c2.bsp` 三者同哈希 `10AD74...`；root VMF 与 campaign VMF 同哈希。
- `maps/maze_campaign.vpk` 重打为 80,578,578 B / `E76FA607875F9FA3BBFEA561ED347D9AE10946762E4FF33D78F4BAC2045C52CA`；191 条，c2 BSP 条目 14,288,433 B、SHA 与正式 BSP 一致；c3 / maze_alone BSP 字节和哈希未变。
- 游戏 `addons` 仍没有 `maze_campaign.vpk`；运行时读 loose BSP。源包只作为交付资产，不额外投放到 addons。
- `maps/maze_c2.nav` / 游戏 NAV 仍为 18,910 B / `2E3B...`，未改、未 `nav_generate`；NAV 头 `bsp_size=15,505,004`，与 14,288,433 B 新 BSP 不一致。**不能宣称 NAV 已匹配新几何。**

## 取证

- 正式 smoke：`reports/r249_maze_c2_default.png` 1280×720；console `reports/r249_maze_c2_final_console.log` 7,364 B，`Map: maze_c2=1`、`FATAL ERROR=0`、`extents=0`、`missing stringtable dictionary=0`、`console_bad=[]`、`camera_script_remains=false`，pass=true。
- 同机位相机：`reports/r249_maze_c2_uturn_before.png` / `_after.png`，均 1280×720；脚本 `R249_CAM_POS 1920 1050 100`、`R249_CAM_ANG 18 90 0`；改前/改后 console 均 `console_bad=[]`、load/pos 各 1、pass=true。
- 相机有一个实现坑：`Entities.FindByClassname(null, "player")` 先枚举到 BOT，第一次只移动了 BOT，截图仍在出生室；改为遍历全部 `player` 实体一起搬到机位，才让本地玩家真正到达 `1920,1050`。最终相机 BSP/NAV/脚本已删除，正式 BSP/NAV 恢复同哈希。
- 对照图：`reports/r249_maze_c2_uturn_compare.png` 1280×1544，上改前无高台、下改后 U 台；`reports/r249_maze_c2_uturn_topdown.png` 1116×1227，红色 17 个 brush footprint 直接来自 campaign VMF，能看清 U 形南横台与两组台阶。
- 相机视角中央被草簇和棕色立牌部分遮挡，南横台在透视里不明显；俯视 footprint 是完整 U 形的直接证据。

## 资源与清理

- 编译开始 6,277 MB、VBSP 后 6,273 MB、VVIS 后 6,273 MB、结束 6,262 MB；收尾复测 5,963.6 / 16,010.8 MB；无 `left4dead2/vbsp/vvis/vrad/vpk` 残留。
- 删除：`maps/_r249_camera_before/after.bsp/.nav`、`D:\L4D2_Work\r249_maze_c2_stage`、`D:\L4D2_Work\r249_vpk_stage`、`D:\L4D2_Work\r249_vpk_stage.vpk`、失败 `maze_c2_badheader.bsp`、`maps/campaign/maze_c2.prt/.log`。
- `reports/r249_maze_c2_cleanup.json` pass=true；无 `*r249*` 临时地图/脚本/addon，正式三处 BSP 同哈希。
- 备份：`D:\L4D2_Work\r249_maze_c2_uturn_20261201-113157\`，含 pre VMF/BSP、game pre BSP/NAV、pre VPK、post BSP/VMF/VPK。
- 回收站：C 18,098 项 / 3,591,691,721 B，D 9,143 项 / 5,609,697,293 B；`Clear-RecycleBin` 90 秒超时被停止，前后数量与体积未变，未清空，不宣称已清理。

## 局限

- U 台 32 高、无栏杆，台面偏亮、偏干净；从相机机位看，中央草簇与棕色立牌挡住南横台的一部分。是否过高、是否需要降为 24、是否加侧向绕行通道，需要用户实拍拍板。
- 未做玩家实际走台阶的手感测试、BOT 跟随、NAV 重建、战斗/特感/换关回归；旧 NAV 与新几何不匹配。
- 未录 8–15 秒视频；未做 15 图全量巡检；下一次全量巡检仍排在 R262 前。
- R247 的 `maze_alone` 旧 `maze_campaign.vpk` 与 loose BSP 不一致未修；本轮只更新 c2 条目，`maze_alone` 条目仍未同步。
- 用户尚未验收 R222–R249。

## 下一步

R250 优先 `maze_c3`，做与 c2 不同的高价值改动：先只读审计它的中央直线段，不照搬同一座 U 台；候选是“错位折返 + 低矮侧台”，避免 c2/c3 两图同构。`skyscraper_c2` 的屋顶/街面层次排在其后。仍单图单改动、先审计后编译。
