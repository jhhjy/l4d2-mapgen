# R263 maze_alone 低区侧向入口试作与回退

## 结论

R263 试作了 `maze_alone` 低区 z0 的东侧钢制侧坡，但 **NAV 失败**：新侧坡在 NAV 中只生成 1 个孤岛面，四向连接全为 0，低区仍接不上主坡。继续在同一坡体上叠加 NAV 种子或连接命令没有价值，本轮已 **完整回退到 R261 正式基线**，并归档失败版本。

- 本轮正式几何改动：**0/15**（试作 1 图后回退）
- 15 图覆盖：15/15 已建、15/15 有历史实质优化；R262 核心 **90/90** 仍是当前发布基线
- 发布包：**未改**，仍是 R262 `76,693,096 B / 144FC503...`
- 低区入口：仍未打通；不能据此断言低区没有其它出口，只能说本次侧坡方案失败

## 1. 只读审计：BOT 卡点不是 NAV 单点问题

`reports/r263_low_entry_audit.json`：

- 审计区域 `x2050..2350 / y1440..1650 / z0..260`，世界 brush 29 个、实体 2 个、BSP 点阵 392 个。
- `solid 6162`：`x2184..2560 / y1504..1536 / z0..96`；`solid 6163`：`x2100..2184 / y1504..1528 / z0..96`，两者把低区南侧封死。
- 主坡 `6173`：`x2110..2174 / y1528..1810 / z0..192`；东面 x2174 与南墙 y1536 形成封闭角。
- BSP 点测 z1/z20：`y1540..1600`、`x2180..2260` 可走；`y1530` 及以南全实体；附近实体只有 `infodecal (2160,1600,98)` 和 `light (2128,1616,246)`，没有道具阻挡。
- 结论：BOT 卡 `(2190,1636,0)` 的物理原因是南墙 + 主坡东面形成的死角，不是 NAV 单点标记。

## 2. 侧坡补丁：几何成立，但吃掉低区西侧走廊

`reports/r263_side_apron_patch.json`：

- 改前备份：`D:\L4D2_Work\r263_maze_side_apron_20261202-000857`（VMF/BSP/NAV 与游戏副本）。
- 删除栏杆柱 `solid 6050`（`x2172..2178 / y1634..1642 / z75..147`）。
- 新增 `solid 6183`：`x2174..2240 / y1536..1638 / z0..80.58`，6 side，材质 `metal/metalfloor001a`；南端 y1536 顶面 z1，北端 y1638 顶面 z80.58，坡度 `37.96°`。
- VMF 写后：`1,870,485 B / F5EF98261AA8078E21B3964FBA7A8EA8D6C0DDC9DC95CF9BEB571560F3BC7B22`；`solids_before=1010 / solids_after=1010`；新 ID `6183`、side base `6319`，无重复 ID；`WORLD_BRUSHES=827`、`ENTS=544`。
- BSP 探针：新侧坡在 BSP 中为 `idx=826`，VMF 6 面在 BSP 中变成 7 side；`entry_low (2220,1542,2)`、`entry_edge (2238,1542,2)`、`apron_mid (2210,1587,40)`、`apron_high (2210,1630,70)` 均命中该 brush；`above_mid`、`east_open`、`north_open` 为空；`south_block` 命中混凝土；`post_removed` 为空；`main_join` 命中主坡 `idx=825`。证据 `reports/r263_bsp_apron_probe.json`。

问题也在这一步埋下：侧坡从 y1536/z1 一路升到 y1638/z80.58，等于把低区原本 `x2184..2240` 的西侧地面整体变成实心坡体，低区实际只剩 `x2240..` 的东侧空间；坡体东面 x2240 从低区看是一堵随坡度升高的墙，无法直接踏上。

## 3. 编译与 DCT 回填

`reports/r263_maze_alone_compile.log`：

- `VBSP_EXIT=0`、`VVIS_EXIT=0`、`VRAD_EXIT=0`；无 `ERROR/Leak/FATAL/too large`；`0 Displacements`；`brushes 1010/8192`、`brushsides 6062/65536`。
- 首编译：`9,141,172 B / B51C9FE9A707D3EE0FD521170E5A0DCA9DDB615B4C459B9FF4DF3C16BA46F79C`，`424 ents / 92 static props / 1010 brushes`。
- 首编译 PAKFILE 只有 5 条，缺 `stringtable_dictionary.dct`；用 R261 旧 DCT 回填后：`10,806,742 B / 4088DC3ACA8EDB799A1BD474A42A86F15F4C4094748505B6935E10A8BD771E9F`，PAK 6 条（5 个新 cubemap + DCT），实体/道具/brush 数不变。证据 `reports/r263_pak_dct.json`。

## 4. NAV 生成与只读查询：孤岛面

`reports/r263_nav_generate.log`：

- 单实例进图，console 先确认无致命错误，再按 F12；`Generating Navigation Mesh...`、`Navigation map ... saved.`。
- 新 NAV：`302,892 B / BBE11901A5A894B50F1427D49A5D5969EA60D3ABAFE962B1F16283330F3ED7DC`，头 offset 12 = `10,806,742`，与 BSP 一致。
- 查询：`reports/r263_nav_query_audit.json`、`r263_nav_query_console.log`。
- `R263_QUERY_COUNT n=708`。
- 侧坡附近只有 1 个面：`nid=1678`，中心 `2212.5,1562.5,22.0667`；`apron_mid/apron_high` 的最近面分别仍是 1678 与远处 `nid=47 (2375,1950,96.03)`，说明坡面上半段没有本地面。
- 该面在 `maze_alone_nav.txt` 中的连接块为：`North Connection Count: 0`、`East 0`、`South 0`、`West 0`，即 **四面孤立**。
- 路径：`deck_control ok=true count=3`；`apron_control ok=false count=0`；`low_to_deck ok=false count=0`；`low_to_main ok=false count=0`。低区与主坡仍未连通。

根因只确认到“NAV 没有沿这条 37.96° 坡继续生成/连接”，**具体引擎坡度/高度阈值未定位**，本轮不猜。可确认的是：同一条坡的几何碰撞在 BSP 中成立，但 NAV 不可用。

## 5. 回退与基线核验

`reports/r263_revert.json`：

- 失败版归档：`D:\L4D2_Work\r263_side_apron_failed_20261202-002403`（VMF `1,870,485 B`、BSP `10,806,742 B`、NAV `302,892 B` 及游戏副本）。
- 工程 VMF 恢复：`1,870,415 B / EB275862EAC877AA0A89EC5D6032C1694C0A3FBE8548545B1291E4D7920A516A`
- 工程 BSP 恢复：`10,543,668 B / 381C39B0046D9D21D1F4A1C4D0BB9D004A72260807B88D6111F79B72A0696E9E`
- 工程 NAV 恢复：`292,346 B / 5BFA7F178924AFC0B34F1C77E9E45B8F0426A1DA4B14B0AC9F032CAD0CEC7EDF`
- 游戏目录 BSP/NAV 与工程同哈希；临时 `_r263_nav_query.bsp/.nav` 已删除。
- R262 包：`76,693,096 B / 144FC5038837065546E6A0391D4CABC2EEBFA7AA852779030BF3797138E50982`，未改。

回退后正式 smoke：`reports/r263_formal_smoke.json`

- `loaded=true`、`bad=[]`
- 截图 `reports/r263_maze_alone_formal_smoke.png` 1280×720 / `1,612,106 B / 950551F8C6A62F6036A953D8CADF084FADCE1CD92874A5EB8C4C68ACABF1CDD6`
- 正式 BSP/NAV 哈希与上方 R261 值一致

BOT 基线：本轮未重跑 BOT；引用的是与当前文件哈希完全相同的 R261 证据 `reports/r253_bot_probe_f12_audit.json`：`pass=true`、71 采样、`max_z=192.031`、`on_deck=true`。这只能证明“坡面中段→z192 走道”，不能证明“低区→走道”。

## 6. 这轮学到什么

1. 低区侧向入口不能再用单条大坡：38° 坡 NAV 只生成孤岛面，且坡体会吃掉低区西侧走廊。
2. 若继续做，需要 **≤约 27° 的折返坡**（两条 39 单位升高、78 单位水平长的坡道，中间加平台），或从 z96 平台开孔做竖井/楼梯；两者都要先做 NAV 小样验证，不再直接上整图。
3. 也可以明确把低区 z0 定义为“非路线死角”，只保留坡面中段→走道的已验证链路；但这需要用户确认玩法取舍。
4. 编译后必须检查 PAKFILE 的 DCT；VBSP 重编译会只剩 cubemap 条目。DCT 回填本身可复用，本轮已验证。

## 7. 欠账与下一步

- `maze_alone` 低区 z0 入口仍未打通；本次只证明侧坡方案失败，不能判定低区没有其它出口。
- R262 的 7 图 NAV 头不一致、6 图根目录影子 BSP 旧、6 图 BSP 无 DCT 仍未修；`maze_c2` 1/3 BOT、`maze_c3` 西台、`metro_c1` PVS、`wheat_c2` DCT、`skyscraper_c1` 正式 smoke、`skyscraper_c2` R260 验收均未闭环。
- 下一轮建议：R264 做 27° 折返坡小样（只改 `maze_alone`，先 VMF 几何 + 单图编译 + NAV 查询，不直接装包）；若再次 NAV 失败，停止 `maze_alone` 入口，转 `maze_c2` 1/3 BOT 或 `maze_c3` 西台，避免连续多轮只耗一张图。

## 验证来源

- 几何审计：`reports/r263_low_entry_audit.json`、`reports/r263_bsp_apron_probe.json`
- 侧坡补丁：`reports/r263_side_apron_patch.json`
- 编译：`reports/r263_maze_alone_compile.log`
- DCT 回填：`reports/r263_pak_dct.json`
- NAV：`reports/r263_nav_generate.log`、`reports/r263_nav_query_audit.json`、`reports/r263_nav_query_console.log`、`reports/r263_nav_query_probe.json`
- 回退：`reports/r263_revert.json`
- 正式 smoke：`reports/r263_formal_smoke.json`、`reports/r263_maze_alone_formal_smoke.png`
- 基线 BOT（哈希相同）：`reports/r253_bot_probe_f12_audit.json`、`reports/r253_maze_alone_bot_f12_75s.png`
- 发布包：`reports/r262_maze_vpk_audit.json`、`reports/r262_pack_smoke.json`

## 信心指数

**8/10**：试作失败、NAV 孤岛、回退哈希、R262 包未变、正式 smoke 都有硬证据；扣分项是“低区是否还有其它出口”未审计完整，以及本轮未重跑 BOT。
