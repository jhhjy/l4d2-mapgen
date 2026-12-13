# R-P2a 地形探针报告：Z 跨度 ≥12m 与可走密度 50–65% 共存验证

> 范围：只做探针。未动既有 15 图、未动 `D:\L4D2_Work\_r511\build_final`、未改 coord2map 主流程。
> 单位口径：1u = 1 inch = 0.0254m，1m = 39.3700787u；200×200m = 7874×7874u；12m = 472u，20m = 787u。
> 生成脚本：`tool\r517_relief_probe.py`（全中文注释，子命令 gen / compile / measure）。
> 产物根目录：`D:\L4D2_Work\_r517\relief\`。

## 1. 变体设计说明（几何参数）

三张均为 200×200m 脚印（x/y ∈ ±3937u），外围用六块 toolsskybox 薄板封边防 leak；
非可走体量只用埋地填方体（toolsnodraw）、沟渠、谷壁，未使用任何 prop/实体块凑密度。

| 变体 | 地形构成 | 高差设计 | 坡脚 | 房屋 |
|---|---|---|---|---|
| relief_terraced 缓坡台地 | 3 级台地 z=0 / 6.5m / 13.0m，2 段连接坡道；东西两侧埋地填方体；低台地西端窄排水沟 | 13.0m（实测含基底 14.224m） | 坡道 35°（run 366u=9.3m，rise 256u=6.5m） | 无 |
| relief_canyon 峡谷 | E–W 走向谷底通路（42m 宽），南北两侧 37.9° 谷壁，壁上各 3 级步行岩架，中央窄沟渠，壁外埋地填方体 | 14.0m（实测含基底 15.215m） | 谷壁 37.9°（run 710u=18.0m，rise 551u=14.0m） | 无 |
| relief_settlement 坡地聚落 | 4.3° 主缓坡（0→15.0m），3 处切坡台基落 world-brush 房屋（高 4m，落台基、后墙贴坡，不悬空），东西两侧埋地填方体，下段排水沟 | 15.0m（实测含基底 18.923m） | 台基切坡/挡墙段；主坡 4.3° | 3 栋 world brush 盒体 |

说明：Z 跨度实测从基底底面（z=-48u=-1.219m）量到地形顶面，故比纯地形高差多约 1.22m 基底厚度；
地形净高差分别为 13.0 / 14.0 / 17.7m，均落在 12–20m 区间。

## 2. 实测表（编译后 BSP 实测，来源见 §5）

| 变体 | Z 跨度 m | 地形净高差 m | 可走面积 m² | 可走密度 % | 主连通 % | vbsp errors | vbsp leaks | BSP |
|---|---|---|---|---|---|---|---|---|
| relief_terraced | 14.224 | 13.005 | 21940.0 | 54.85 | unmeasured:blocker_nav_gui | 0 | 0 | 0.25 MB / 261716 B |
| relief_canyon | 15.215 | 13.995 | 20193.9 | 50.48 | unmeasured:blocker_nav_gui | 0 | 0 | 0.26 MB / 267408 B |
| relief_settlement | 18.923 | 17.704 | 22833.8 | 57.08 | unmeasured:blocker_nav_gui | 0 | 0 | 0.26 MB / 272736 B |

密度口径：16u 栅格覆盖 200×200m 脚印，格心从 z=1000u 向下打射线，首个命中面法线 Z 分量
> cos40°≈0.766（≤40°）记可走；tools/ 面（天幕、填方体、沟渠）不计。分母 40000m²。
设计期预检密度（gen_summary.json）：54.96 / 56.63 / 55.31，与实测同档。

## 3. 逐条判据核对

| 判据 | terraced | canyon | settlement |
|---|---|---|---|
| Z 跨度 ≥12m | PASS（14.224） | PASS（15.215） | PASS（18.923） |
| 可走密度 50–65% | PASS（54.85） | PASS（50.48，贴下限） | PASS（57.08） |
| vbsp 0 error 0 leak | PASS | PASS | PASS |
| NAV 主连通 ≥95% | BLOCKER（未测） | BLOCKER（未测） | BLOCKER（未测） |
| 200×200m 脚印 / 高差 12–20m / 坡脚 30–40° / 房屋不悬空 | PASS | PASS | PASS |

编译：vbsp 2 路并行，三张均 attempt1 一次通过，未触发崩溃/OOM 重跑（重试机制在脚本内保留，未使用）。

## 4. 结论

**几何层面可行：** 三张探针全部同时满足「Z 跨度 ≥12m」「可走密度 50–65%」「vbsp 0 error 0 leak」，
证明 12–19m 起伏地形与 50–65% 可走密度在同一几何上可以共存，不需要靠堆实体凑密度。

**NAV 主连通 ≥95% 为 blocker，未测：** 按「3 张至少 2 张全达标 → PASS」的严格口径，
因主连通项全部 unmeasured，本轮不能判最终 PASS。需在你授权的 GUI 会话里 nav_generate 后，
用既有 `tool\nav_parser.py` + `tool\r494_nav_conn_audit.py` 复测主连通占比，再定 R-P2b 是否接入。

## 5. Blocker：NAV 主连通无法在不开 GUI 下取得（已验证事实）

1. 本机无专用服务器二进制：递归检索 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\` 与
   `D:\L4D2_Work\`（深度 2）均无 `srcds.exe`，无法走无头专用服务器跑 nav_generate。
2. 既有 `tool\nav_generate_map.ps1` 第 508 行起以
   `left4dead2.exe -game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -condebug +map <name> coop`
   启动游戏窗口（GUI），按本轮纪律不启游戏 GUI，故未执行。
3. 因此 `main_connectivity_pct` 全部记 `unmeasured:blocker_nav_gui`，未编造数值。

## 6. 数字来源路径

- Z 跨度 / 可走面积 / 密度：`D:\L4D2_Work\_r517\relief\measure_summary.json`（脚本 measure 模式，
  读 BSP 顶点与朝上三角面，脚本 `tool\r517_relief_probe.py::measure_bsp`）。
- vbsp 错误/泄漏计数与退出码：`D:\L4D2_Work\_r517\relief\<variant>\vbsp_attempt1.log` 与
  `D:\L4D2_Work\_r517\relief\compile_summary.json`（脚本 compile 模式，正则 `*** Error` / `leak` 计数）。
- 设计期密度：`D:\L4D2_Work\_r517\relief\gen_summary.json`。
- BSP 体积：`D:\L4D2_Work\_r517\relief\<variant>\<variant>.bsp`（文件字节数，见 CSV）。
- NAV 解析复用件：`tool\nav_parser.py`、`tool\r494_nav_conn_audit.py`（本轮未调用，留待 GUI 会话）。

## 7. 备注（开发过程中排除的坑，供 R-P2b 参考）

- 零长度 landing 顶盖面会触发 `FloatPlane: bad normal`；无 landing 时须省略该面。
- 沿 X 抬升的楔形坡用 X↔Y 反射会翻法向导致 `no visible sides / leaked`，本轮放弃 ramp_x，
  坡面统一用已验证的 ramp_y（端点交换可做下降坡），非可走体量改埋地填方体。
- 单层整体天幕盒在本机 vbsp 不封 leak，须用六块薄板封边（照抄 r440 房间写法）。


## §10 NAV blocker 解除：种子实体组的实证结论与三张实测（2026-12-12）

### §10.1 根因（实体二分，逐档只改实体块、几何不动）
在 `maze_alone.bsp` 副本上用 srctools 改实体块（`b.ents.entities=[...]` → `b.write_ent_data(b.ents)` → `b.save()`），逐档跑 `tool\nav_generate_map.ps1`：

| 档 | 改法 | 实体数 | 结果 |
|---|---|---|---|
| 元对照 | 只裁 infodecal | 424→380 | 成功（证明改实体块无害） |
| 只剩骨架 | 仅 worldspawn + info_player_start | 1 | 失败（42 B 空 NAV） |
| 战役骨架 | + info_director + 4×info_survivor_position | 6 | 失败 |
| 去视觉 | 剔除 18 类纯视觉/装饰 | 424→218 | 成功 |
| 去物资+僵尸点 | 再剔 `weapon_*` 与 `info_zombie_spawn` | 218→76 | 失败 |
| 只去物资 | 保留 27×`info_zombie_spawn`、剔 `weapon_*` | 176 | 失败 |
| 只留点实体 | 剔 `func_*`/`trigger_*` 笔刷实体 | 176 | **成功** |

裸房（1024u 平地）三档反证：
- +`weapon_item_spawn` → 失败；+`weapon_pistol_spawn`+`weapon_smg_spawn` → 失败；
- +一组「弹药/医疗包/燃烧瓶/管雷/止痛药/道具/手枪/冲锋枪/连喷」+1×`info_zombie_spawn` → **成功**（console 出现 `Generating Navigation Mesh...`，NAV 224 B）。

**结论（实测，不是推断）**：`info_player_start` 单点不足以取种子；`nav_generate` 需要**物资点这一组点实体**存在，种子才成立。引擎源码 `nav_generate.cpp:3347 AddWalkableSeeds()` 只用 `GetPlayerSpawnName()`（`info_player_start`）找种子——本机实测与该路径不符，属引擎在 coop 模式下另需“可玩实体集”的既成事实；具体实现细节未查清，此处只记现象与复现档。

### §10.2 探针图补点（只加点实体，几何/密度/Z 不变）
`tool\r517_relief_probe.py` 新增 `SPINE_CLASSES` / `navgen_spine()` / `SPINE_ANCHORS`，三张图各在出生点同一块地面横排 10 个点实体（间距 128u，origin z = 地面 +36）。重编译后逐项比对：

| 变体 | Z 跨度 | 可走面积 | 密度 | 与补点前 |
|---|---|---|---|---|
| terraced | 14.224 m | 21,940.0 m² | 54.85% | 完全一致 |
| canyon | 15.215 m | 20,193.9 m² | 50.48% | 完全一致 |
| settlement | 18.923 m | 22,833.8 m² | 57.08% | 完全一致 |

vbsp 三张均 attempt1 一次过、0 error 0 leak（日志 `relief\<类>\vbsp_attempt1.log`）。

### §10.3 NAV 实测（GUI 会话，一次会话内三张依次跑）
启动前读 `console.log` 尾部 200 行、剔两条已知无害（MetaMod `Unable to load plugin`、`Unable to access ChromeHTMLController`）后致命命中 0；单实例 `-windowed`、未 bind screenshot、未用游戏内 screenshot；每张跑完核对 NAV 大小与 `NAV_HEADER`。

| 变体 | NAV 字节 | 区域数 | 连通块 | 主连通 | 判 |
|---|---|---|---|---|---|
| terraced | 134,854 | 506 | 1 | **100.00%** | 达标 |
| canyon | 290,609 | 959 | 7 | **51.30%** | 未达标 |
| settlement | 77,226 | 354 | 1 | **100.00%** | 达标 |

对应 navgen 日志：`reports\navgen_relief_{terraced,canyon,settlement}_2026121{2}-*.log/.json`（`KEY_ECHO_SEEN=True`、`CFG_EXEC_SEEN=True`、`NAV_HASH_EQUAL=True`）。

### §10.4 canyon 51.30% 的断点与成因（不硬凑，留待 R-P2b 定）
7 块明细（`tool\r494_nav_conn_audit.py --top 10`）：

| 块 | 区域数 | z | x / y 范围 | 判定 |
|---|---|---|---|---|
| #1 主块 | 492 | 0.0–533.9 | -3912..3875 / -1512..2438 | 谷底 + 被 38° 壁带上行的区域 |
| #2 | 142 | 551.0 | 1562..3912 / 962..2438 | 北壁东段顶层岩架，**无上壁通路** |
| #3 | 138 | 551.0 | 1562..3912 / -2438..-962 | 南壁东段顶层岩架，同上 |
| #4 | 71 | 368.0 | -1188..1188 / -2438..-1588 | 南壁中段岩架，孤立 |
| #5 | 62 | -48–184 | -3912..3762 / -3900..-1588 | 壁外填方体顶面（z=-48）混入 + 南壁西段岩架 |
| #6 | 31 | -48.0 | -3625..3762 / 1625..3550 | 北壁外填方体顶面 |
| #7 | 23 | 184.0 | -3912..-1588 / 1588..2425 | 北壁西段岩架，孤立 |

成因两条（**几何问题，不是 NAV 问题**）：
1. **岩架无上壁通路**：6 级步行岩架是嵌在 38° 谷壁上的悬挑台板，彼此在 x 上被 300u 缺口错开、在 z 上差 184u，没有任何 ≤40° 的可走连接落到谷底 → 6 块里 5 块是孤岛。
2. **口径差**：密度口径按 `tools/*` 材质过滤（填方体/山体不算可走），但 `nav_generate` 不认材质，仍在壁外填方体顶面（z=-48）铺了区域 → 分母里多出 93 个“设计外”区域（#5 一部分 + #6 全部），直接拉低主连通。

**建议改哪一处几何（按质量优先，改动集中在一处：谷壁与岩架的连接）**：
- 主改：`build_canyon()` 里把 38° 谷壁改成 **≥45° 陡壁**（真不可走），并在每级岩架内缘加一段 **≤32° 步行坡道**落到谷底，使 6 级岩架并入主块；
- 同处附带：壁外两块填方体（`box(... -300, -48 ...)`）顶面改成 **≥45° 斜面**，让 nav 不再在其上布区。
两项做完 canyon 主连通预计进入 ≥95% 区间，密度会因坡道小幅上升（现 50.48%，落在 R-P2b 峡谷类 52–65% 目标内更稳）。

### §10.5 测量口径固化（用户裁定落地）
新增 `tool\r517_measure.py`（唯一实现）：`z_span()` / `walk_density()` / `nav_main_con()` / `measure()`，常量 `M_PER_U=0.0254`、`WALK_NZ_MIN=cos40°`、`FOOTPRINT_AREA_M2=40000` 与 16u 栅格、128u 分桶全部集中在此；`nav_main_con()` 直接复用 `r494_nav_conn_audit.audit_one()`，不再另写连通算法。`r517_relief_probe.py` 改为 `import r517_measure` 并对四个常量做一致性断言（不一致直接抛错），旧内联实现已删除。设计期投影（`DesignProxy`）只作参考，CSV 里单列 `design_density_pct`。

### §10.6 待确认的观察（不许瞎猜，如实记录）
- **BSP 体积在编译与跑图之间变化**：vbsp 输出 262,688 / 268,340 / 273,720 B，但 navgen 跑完后工程侧同名 BSP 变成 1,791,972 / 1,807,348 / 1,805,440 B；两份文件的 64 项 lump 表（偏移/长度）逐项相同，多出部分在末尾（约 +1.53 MB）。terraced 已重编译回 262,688 B（几何实测不变）。**成因未查清**，也不认为影响几何/NAV（NAV 是在跑图当时那份文件上生成、且 `BSP_HASH_EQUAL=True`）；后续接入生成器前需单独排查，避免带进 15 图流程。


## §11 canyon 返工 + BSP 改写定案 + R-P2b 接入范围（2026-12-12 第二轮）

### §11.1 canyon 几何返工（一轮即达标，未用第二轮）
按裁定改 `build_canyon()`，三处 + 一处合并：
1. **谷壁 38° → 45–77°**：前缘改 125u 短陡坎（55.8°/71°/77°，均 ≥45°，nav 不可走）；原来 38° 谷壁在 nav 眼里可走，正是上一轮主块把壁面算进去、岩架却孤立的根源。
2. **每级岩架加 ≤32° 步行坡道落回谷底**：6 级岩架各一条，宽 400u（居中），坡度按 `run = zt/tan32° × 1.08` 取，实际约 30°。
3. **壁外两块填方顶面改 ≥50° 斜面**：`run = (zt+48)/tan50°`，从岩架外缘降到 z=-48；原来平的 z=-48 顶面正是 nav 铺“设计外区域”的地方。
4. **合并一处**：原“中央窄沟渠”是被谷底地板整体盖住的埋地体（对密度与 NAV 均无作用），一并去掉。
另：岩架带 y 从 1500u 放宽到 1700u（y 950..2650），用来把密度抬进 52–65%。

编译第一轮踩了一个坑：壁外斜面尾端厚度为 0（底面与斜面端点同高）→ `Brush 64: FloatPlane: bad normal`，vbsp rc=1。把楔体底面下沉到 z=-300（非零厚度）后 attempt1 一次过，0 error 0 leak，BSP 302,520 B。

| 项 | 返工前 | 返工后 | 判据 | 判 |
|---|---|---|---|---|
| 主连通 | 51.30%（959 区 / 7 块） | **100.00%**（554 区 / 1 块） | ≥95% | PASS |
| 可走密度 | 50.48%（20,193.9 m²） | **61.33%**（24,531.7 m²） | 52–65% | PASS |
| Z 跨度 | 15.215 m | 15.215 m | ≥12 m | PASS |
| vbsp | 0 err / 0 leak | 0 err / 0 leak | 零错误零泄漏 | PASS |

NAV 144,103 B；`reports\navgen_relief_canyon_20261212-132224.log`（`NAV_HASH_EQUAL=True`、`nav_header_patched=none`）。返工后设计期投影与编译后实测**同为 61.33%**，这是本轮唯一一次两者完全吻合的图。

### §11.2 BSP +1.53 MB 定案：就是 nav_generate 首跑改写，R338 记录成立
逐 lump 实对比（`srctools` 读 `lump.data`，原始编译版 vs 引擎改写版，canyon）：

| lump | 原始 | 改写后 | 差 |
|---|---|---|---|
| PAKFILE | 86,762 B | 1,576,151 B | **+1,489,389 B** |
| LEAF_AMBIENT_INDEX(_HDR) | 0 B | 2,928 B（各） | +5,856 B |
| LEAF_AMBIENT_LIGHTING(_HDR) | 0 B | 20,496 B（各） | +40,992 B |
| 文件总大小 | 302,520 B | 1,838,756 B | **+1,536,236 B ≈ +1.465 MB** |

- **增量集中在文件末尾**：改写版在最后一个 lump 之后多出 1,576,212 B，首 16 字节 `02 00 00 00 70 72 70 73`（`prps`），即 pakfile 里追加的 ZIP 条目；与 `nav_generate_map.ps1` 里 R498 注释记录的“增量全在 lump 40 PAKFILE、内容是 maps 依赖的脚本包”一致。
- **R498 的结论要补一条**：R498 样本跑过 vrad，所以“其余 63 个 lump 一字不差”成立；**本批裸探针图没跑 vrad**，环境光 4 个 lump 由 0 被引擎填成 2,928/20,496，额外 +46,848 B。合计 +1,536,236 B 与 R338 记的“约 +1.49 MB”同量级。
- **第二遍 navgen 实测**：`bsp_bytes_before = bsp_bytes_after = 1,838,756`、`DELTA=0`、`NAV_HEADER bsp_size=1,838,756`、`nav_header_patched=none` → 头部天然对齐，不需要再补 `bsp_size`。
- **修正 §10.6**：那里写的“两份文件 64 项 lump 表偏移/长度逐项相同”是错的（当时用自写的裸 struct 解析，字段口径读错）。正确表述以本节为准：几何/实体/刷体 lump 内容确实未变，但 PAKFILE 与环境光 lump 变了。
- 三张图现在 BSP 与 NAV 头全部对齐：terraced 1,791,972 / canyon 1,838,756 / settlement 1,805,440。
- 工程结论已写进 `tool\nav_generate_map.ps1` 的 `-NavPass` 注释块（【R517 复测】段），R-P2b 接入时按“首跑必跑第二遍、以 DELTA=0 与 header 对齐为收口条件”执行，不要再靠补 `bsp_size` 掩盖。

### §11.3 R-P2b 接入范围与同输入两跑校验
- **接入范围**：只接 `relief_terraced`（100.00%、54.85%、14.224 m）与 `relief_settlement`（100.00%、57.08%、18.923 m）两类；`relief_canyon` 返工后四项已全过，作为**候选**等下一轮放行，不随本轮进 R-P2b。
- **同输入两跑自洽校验**（`r517_measure.py` 连跑两遍，同 BSP + 同 NAV，四字段逐位比对）：terraced **一致**（14.224 / 21,940.0 / 54.85 / 100.0）；settlement **一致**（18.923 / 22,833.8 / 57.08 / 100.0）。结果存 `D:\L4D2_Work\_r517\selfcheck_r_p2b.json`。→ 允许接入。
- **额外观察（不影响判据，但要知道）**：nav_generate 不是逐字节确定的——settlement 同输入跑两次，NAV 文件 SHA256 不同（1F4054… vs B2195D…），但区域数 354、块数 1、主连通 100.00% 完全一致。所以“同输入一致”只能以 `r517_measure.py` 的四项口径为准，不能拿 NAV 的 SHA 当验收依据。
- 收尾：left4dead2/vbsp/vvis/vrad 残留进程 0；三张图游戏侧 loose BSP/NAV 已由脚本清理；`D:\L4D2_Work\_r517\relief\_rewritten_canyon.bsp`、`_inflated_terraced.bsp`、`_settlement_nav_run1.nav` 为核对用的对照副本，保留待查。
