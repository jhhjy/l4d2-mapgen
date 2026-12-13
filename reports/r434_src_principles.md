# R434 源码原理核查（L4D2 引擎侧）

> 目的：用引擎源码替我们把"猜"换成"确定"，减少后续批次的试错。
> 源码：https://github.com/dreadcraftteam/l4d2_src（main 分支 zip 63,134,292 B）
> 落地：`D:\L4D2_Work\l4d2_src\l4d2_src-main`（12,360 个文件）
> 网络说明：本机 github.com:443 直连超时、`127.0.0.1:7897` 代理未启动；改走 `gh-proxy.com` 镜像成功，展开后未复制任何代码进工程。

---

## 1. `.nav` 二进制格式：已完全解码（v16 / subVersion 14）

依据：
- `game\server\nav_file.cpp:35` —— `const int NavCurrentVersion = 16;`
- `game\server\nav_file.cpp:1153-1245` —— `CNavMesh::Save` 写盘顺序
- `game\server\nav_file.cpp:224-378` —— `CNavArea::Save`
- `game\server\terrornavfile.cpp:146-175` —— `TerrorNavArea::Save`（L4D 专有段）
- `game\server\terrornavfile.cpp:424-444` —— `GetSubVersionNumber()` 返回 **14**
- `game\server\nav_ladder.cpp:469-511` —— `CNavLadder::Save`
- `tier1\utlbuffer.cpp:1356-1370` —— `PutString` 在二进制模式下写"字符串 + 0"，不是长度前缀

完整结构（从文件头到文件尾）：

| 顺序 | 字段 | 类型/说明 |
|---|---|---|
| 1 | magic | u32 = 0xFEEDFACE |
| 2 | version | u32 = 16 |
| 3 | subVersion | u32 = 14 |
| 4 | bspSize | u32，用于校验 nav 与 bsp 是否配对 |
| 5 | isAnalyzed | u8 |
| 6 | Place 目录 | u16 数量 + 每项(u16 长度 + 字符串) + u8 hasUnnamed |
| 7 | ZombiePopulation | 裸字符串（0 结尾） |
| 8 | FogPlace 目录 | u16 数量 + 每项(u16 长度 + 字符串)，**无**尾部布尔 |
| 9 | 区域数 | u32，随后逐区域 |
| 10 | 区域 | `CNavArea`：id/属性/两角/两高度/四向连接/掩体点/遭遇路径/Place/梯子连接(**2 向**)/占领时间(2)/光照(4)；`TerrorNavArea`：spawnAttr(u32)/fogPlace(u16)/可见集合(u32 数 + 每项 u32+u8)/继承可见性(u32) |
| 11 | 梯子数 | u32，随后逐梯子（id/宽度/上下端/长度/方向/5 个连接区） |
| 12 | 视野距离 | f32（NavMaxViewDistance） |

**踩坑记录（已修正）**：第一版按"梯子连接 4 个方向"读，直接把游标冲出文件末。真实是 `nav_ladder.h` 的 `LADDER_UP/LADDER_DOWN` 两个方向。修正后两份文件都**精确读到 EOF**，这本身就是格式正确的强证据。

实测（`tool\nav_parser.py`）：

| 文件 | 字节 | 区域数 | 梯子数 | bspSize | 解析到 EOF |
|---|---|---|---|---|---|
| `maps\maze_c1.nav` | 212,267 | 661 | 0 | 16,112,048 | 是 |
| `maps\maze_alone.nav` | 188,037 | 583 | 0 | 15,645,680 | 是 |

---

## 2. `nav_analyze` 为什么不落 `_nav.txt`

`game\server\nav_mesh.cpp:2481-2491`：

```cpp
void CommandNavAnalyze( void )
{
    if ( !UTIL_IsCommandIssuedByServerAdmin() ) return;
    if ( nav_edit.GetBool() ) TheNavMesh->BeginAnalysis();
}
```

两个硬条件：① 必须是服务器管理员；② **`nav_edit` 必须为 1**。即使满足，`BeginAnalysis` 也只是重算并**存回 .nav**，引擎里根本没有"把 nav 打印成文本文件"的控制台命令。

结论：过去"`nav_analyze` 在 coop 下不产 `_nav.txt`"不是环境问题，是**本来就没有这条路径**。要文本/数值，只能自己解析 `.nav`——已在 `tool\nav_parser.py` 完成。

---

## 3. 台面导航实测（M3-01 第③条可结案）

用解析器直接量，不再依赖行为学替代。口径：
- **净宽** = 台面主区域（面积最大的那块）的短边；边缘 50 深的唇边（属性 `NAV_MESH_MOSTLY_FLAT = 0x20000000`，`nav.h:94`）只是网格外扩余量，不是走廊；
- **坡脚连通** = 从台面区域做 BFS：引擎可通行上限是 `JumpHeight=41.8`（`nav.h:23`），楼梯网格会粗化，所以要区分"纯步行（≤StepHeight 24）"与"含跳跃（≤41.8）"。

| 图 | 主区域 | 短边 | 台面覆盖率 | 到坡底跳数 | 路径最大单跳高差 | 需跳跃的段数 |
|---|---|---|---|---|---|---|
| maze_c1 | 区域 15，725×750 | **725** | 94.79% | 4 | **40.0** | 2 |
| maze_alone | 主区域 725×750 | **725** | 94.79% | 4 | 36.0 | 2 |

判定：**净宽 725 ≥ 96 达标；与坡脚连通（含跳跃）达标**。
覆盖率 94.79% 的缺口来自导航网格距台面边缘约 25 的内缩，属正常。

报告：`reports\r434_nav_deck_c1.json`、`reports\r434_nav_deck_alone.json`。

---

## 4. BOT 爬台面的真实约束（重要，解释历史 2/3）

- `game\server\nav.h:21-24`：`GenerationStepSize = 25`；`StepHeight = 18`（但 `INFESTED_DLL` 分支为 **24**，L4D2 服务端就是 infested）；`JumpHeight = **41.8`**。
- 我们现在的阶梯是"单级 12 高 / 28 深"，导航网格按 25 间距采样，会把两三级并成一块，于是相邻区域高差出现 **30–40**——**超过 StepHeight 24，只能靠"跳"补**，而 40 距离 JumpHeight 41.8 只剩 **1.8** 的余量。
- 这正是"有时 2/3、有时 3/3"的结构性原因：不是 BOT 笨，是导航网格把台阶粗化成了接近极限的跳跃。

**可执行的改法（给 M3-02 / 垂直批次）**：
1. 把台面坡道改成**连续斜面**：坡度 ≤ 44°（Δz ≈ 25×tanθ ≤ 24），nav 会自动铺成纯步行链；
2. 或者保留阶梯但把单级高度降到 **≤10**，让 2 级合并后仍 ≤24；
3. 任何"高差 > 41.8"的连接，BOT 一定上不去——验收前用解析器先扫一遍这类边，比进游戏快得多。

---

## 5. 电梯告警（M1-01f 的 16 行）机制已锁定

`game\server\nav_mesh.cpp:526-550`：

```cpp
// 以 func_elevator 的碰撞包围盒作为井道范围
elevator->CollisionProp()->WorldSpaceSurroundingBounds( &extent.lo, &extent.hi );
// 与井道重叠的每个 nav 区域去连电梯
area->ConnectElevator( elevator, extent );
```

`game\server\nav_area.cpp:609-689`：
- 楼层高度来自 `func_elevator` 的楼层表（`info_elevator_floor`）；
- 匹配容差 **±30**：`center.z` 落在 `floor->height ± 30` 才算这一层；
- 在**井道包围盒内**、该层高 ±30 的**最大区域**作为该层落点；
- 找不到就报：`Floor %d ('%s') of elevator at ( %3.2f, %3.2f, %3.2f ) has no matching navigation areas`。

这与 master L210/L272 记的 16 行（8 对）一字不差；`D:\L4D2_Work\R298_evidence\console_nav_c2.log:68-75` 就是同一批。

**这解释了 R29x 那次为什么失败**：把 `info_elevator_floor` 移到井口南侧 160u 的楼板上——那块楼板**在井道包围盒之外**，`ConnectElevator` 根本不会用它匹配，所以告警依旧是 16 行。

**正确的电梯契约（M3-02 必须照此做）**：
1. `func_elevator` 必须是 brush（`SOLID_BSP`），它的**碰撞包围盒就是井道范围**；轿厢只是井道里的可动部分；
2. 每一层都要有 `info_elevator_floor`，其 **z 必须等于该层可走面的 nav 区域中心 z（±30 内）**；
3. 该层可走面必须**落在井道包围盒 XY 范围内**，否则永远匹配不上；
4. 楼层实体不能只放在"装饰楼板"上——必须是 nav 覆盖的真实可走面；
5. `OnRoundRestart` 会重建电梯并重新 `ConnectElevators`（`nav_mesh.cpp:570-573`），所以楼层表必须可在回合重启后重建（不要依赖一次性输出）。

另：日志里的 `elevator at ( 0.00, 0.00, 0.00 )` 是 brush 实体 origin 为 0 的正常现象，**不代表电梯在世界原点**——别被这行坐标带偏。

---

## 6. 梯子只有 `func_simpleladder` 才算数

`game\server\nav_generate.cpp:151-163`：

```cpp
while( (ladder = dynamic_cast< CFuncSimpleLadder * >( gEntList.FindEntityByClassname( ladder, "func_simpleladder" ) )) != NULL )
    CreateLadder( mins, maxs, 0.0f );
```

- 只有 `func_simpleladder` 会生成 nav ladder；`func_ladder`（老式刷子梯）**不生成**；
- BOT 是会爬梯的（`terror\survivorbot\survivorlocomotion.cpp` 里有 `IsUsingLadder()` 判断）；
- 以后要做垂直攀爬，实体必须用 `func_simpleladder`，否则 nav 上根本没有这条边。

---

## 7. 对工程的落地清单

| 项 | 动作 | 状态 |
|---|---|---|
| M4 | `tool\nav_parser.py` 纳入编译后自检：magic/版本/子版本/精确 EOF/区域数，一次 0.1 秒 | 已完成 |
| M3-01③ | 用解析器直接量净宽与连通，不再等 `_nav.txt` | 已完成（725 ≥ 96） |
| M3-02 | 电梯按第 5 节契约重做；先用解析器预检"每层都有匹配区域"，再进游戏 | 待开工 |
| 垂直批次 | 坡道改连续斜面或单级 ≤10，把 nav 单跳高差压到 ≤24 | 待开工 |
| 工具链 | 需要攀爬时统一用 `func_simpleladder` | 记录在案 |

---

## 置信度说明

- 1–6 节的所有结论都来自源码函数体与实测字节，属"可复现"级别；
- 第 3 节的"净宽"是我定义的**主区域短边**，不是几何意义上的最小内切宽度；若要更严格，可再做切面最小宽度，但当前 725 的量级已远超 96，不影响判定；
- 第 4 节"2/3 的结构性原因"是机制推断 + 实测高差 40（余量 1.8）支持，**尚未**用"把 Δz 压到 24 以下再跑一次 BOT"做对照实验，标记为待验证。


---

## 8. 解析器覆盖面（补记，2026-12-06 02:59）

对 `maps\*.nav` 全量跑了一遍 `nav_parser.py`：**15 个成功、2 个失败**。

- 成功含全部在役产物：`maze_c1` 661 区 / `maze_c2` 801 区 / `maze_c3` 657 区、`maze_alone` 583 区、`campaign_c1..c3`（R432 旧命名产物）、`maze_ascent` 2,549 区等。
- 失败的两个是 `smoke_150.nav`、`verify_city.nav`：头部 `isAnalyzed=0`，是**未完成分析的历史测试产物**（不是本轮生成，也不在 addons 里）。解析器按"未分析文件"处理会读不全，属预期，不影响在役图。


---

## 9. 勘误（2026-12-06 R435 追加）

本文第 4 节曾把 `JumpHeight = 41.8`（nav.h:23）当作 BOT 的跳跃上限，并据此推断
"40 的台阶只剩 1.8 余量、是 2/3 只过的根因"。**该推断作废**：
- 41.8 只用于 `nav_generate.cpp:621` 生成跳连接时的向下探地；
- SurvivorBot 用 PlayerLocomotion：Step 18 / Jump 57 / DeathDrop 200（nextbotplayerlocomotion.h:132-147）；
- 40 的台阶对 BOT 是"可跳、代价 ×2"，不是临界失败。
详见 `reports\r435_src_full_study.md` 第 3 节。
