# R498 · NAV 为什么「有源码也没解决」——把 1.49 MB 的假错配拆开看

- 时间：2026-12-10 21:18–22:05（本地实机，Get-Date 实取；锁 R498）
- 触发：定时任务到点。H1 闸门三项全过（工程根 True / 游戏根 True / plan mtime 81.4 分钟）；A0 无锁。
- 本轮约束：21:21 起游戏被另一条地图线占用（`left4dead2` pid 28800），按 B-6「一次只启一个游戏实例」**不启动编译与游戏**，只做只读分析与工具改造。

## 一句话结论

`nav_generate` 每次把 BSP 撑大 1.49 MB，**不是几何变了**，而是引擎往内嵌 pak 里塞了一包 cfg/scripts 资源；
几何 63 个 lump 一字未动，NAV 头部记录的 bspSize 第一遍就已经是最终值。
所以脚本里「首遍 NAV 与最终几何错配 → 必须跑第二遍」这条自愈逻辑，在本图族上**一直在白跑一整轮游戏**。

## 证据链（全部本机实测）

### 1) 1.49 MB 全部落在 lump 40 PAKFILE

`tool\r498_bsp_lumpdiff.mjs` 对比「vrad 产物」与「nav_generate 改写后」：

| | 编译产物 A | nav 改写后 B | Δ |
|---|---|---|---|
| 文件总字节 | 10,513,300 | 12,005,088 | **+1,491,788** |
| lump 40 PAKFILE | 265,273 | 1,757,064 | **+1,491,791** |
| 其余 63 个 lump | — | — | **0（长度全同）** |

> 头部字段顺序实测为 `{version, fileofs, filelen, charindex}`（v21），不是 SDK v20 的 `{fileofs, filelen, ...}`。
> 反推证据：lump 8 LIGHTING 的 fileofs=1,396,644 / filelen=3,840,176，与逐 lump 求 sha 的实测长度吻合。

### 2) 新增的是什么：一包 cfg / scripts

新增段起点（pak 内偏移 265,273）直接可读的文件名序列：
`scripts/dsp_presets.txt`、`scripts/instructor_lessons.txt`、`cfg/cpu_level_0_pc.ekv`、`cfg/cpu_level_0_pc_ss.ekv`、`cfg/cpu_level_1_pc.ekv` …
另有 `.vmt` 计数 41 → 65、`materials/` 53 → 72（多出来的是 `s/<map>/…` 形式的 cubemap 补丁 vmt，每个 100–150 B）。
`VTF\0` 签名数两份都是 6，**没有新增任何贴图**。

### 3) 第一遍的 NAV 头部早已对齐

`NAV v16` 头：`+0 magic=0xFEEDFACE`、`+4 version=16`、`+8 =14`、`+12 bspSize`。
r497 第一遍 nav（备份 `maps\all15_cruise_r497_c1.nav.bak-20261210-210413`）读到 **bspSize = 12,005,088 = 改写后 BSP 的实际大小**。

### 4) 第二遍不是「对齐」，只是又随机采样了一次

同一张图两遍 NAV 逐字节对比：长度都 935,775 B，但有 **8,193 字节 / 3,700 个区间**不同（差异从 offset 1824 起，散在 area 属性区），头部完全一致。
→ `nav_generate` 本身带随机性，两遍必然不同；「跑第二遍让 NAV 与几何对齐」在字节层面从来没有真正对齐过。

### 5) 闸门在 5 个历史样本上判定一致

`tool\r498_pass2_gate.mjs` 逐 lump 比对（跳过 PAKFILE）+ 校验 NAV 头 bspSize：

| 样本 | 编译产物 | 改写后 | 几何 | 头对齐 | 判定 |
|---|---|---|---|---|---|
| cruise r493_c1 | 10,523,828 | 12,015,616 | 全一致 | true | SKIP_PASS2 |
| cruise r493_c2 | 10,345,796 | 11,837,628 | 全一致 | true | SKIP_PASS2 |
| cruise r491f_c2 | 10,446,608 | 11,938,444 | 全一致 | true | SKIP_PASS2 |
| cruise r491f_c3 | 10,342,736 | 11,833,672 | 全一致 | true | SKIP_PASS2 |
| cruise r490e_c3 | 4,849,636 | 6,340,572 | 全一致 | true | SKIP_PASS2 |

5/5 全过。样本跨了 r490/r491/r493 三个建造年代，说明不是某一版生成器的偶然。

## 本轮交付

- `tool\r498_bsp_lumpdiff.mjs`（新）：BSP 头部逐 lump 差异 + 内容 sha1 比对，可复用
- `tool\r498_pass2_gate.mjs`（新）：单条命令判定「要不要跑第二遍」，退出码 0=可跳过 / 3=需要
- `tool\nav_generate_map.ps1`（改）：
  - 新增 `-SkipPass2IfGeometrySame`（**默认关**）
  - 开了开关时，在装 BSP、跑 navgen 之前把原始 BSP 快照到 `D:\L4D2_Work\_r498pre\<map>.bsp`（引擎是就地改写，不预先快照就无从对比）
  - 闸门放在「收尾清理 loose 文件」之前（放在之后 BSP 已被删，判不了）
  - JSON 报告新增字段 `nav_pass2_gate`
  - 语法检查 0 error；`-DryRun` 自检通过

## 为什么默认还是关着（不悄悄改流程）

R338 记录过一条相反的经验：「只补 NAV 头 bsp_size → 引擎加载几何不匹配的 NAV → 进图卡死（401 MB / 无响应）」。
本轮证据表明那次卡死的原因被误判了（头补写本身不是元凶，几何本来就是同一份），但**改默认值之前必须先在游戏里证明单遍 NAV 能进图、BOT 能走**。
所以开关默认关，验证通过后再翻默认。

## 和「有源码」这件事的关系

源码在 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\`：`nav_generate.cpp` 151,819 B、`nav_area.cpp` 140,481 B、`nav_mesh.cpp` 95,731 B。
但它能提供的价值是**读懂格式**（本次 NAV v16 头字段、area 属性区布局就是这么确认的），不是**离线生成**：
`nav_generate` 依赖引擎运行时的 BSP 加载、实体 spawn、物理与门/梯子状态，这份树缺闭源库，重编不出引擎。
真正把 NAV 从「慢且脏」变「快且干净」的，是像本轮这样把副作用一件件量出来、再逐个消掉。

## 下一步（写进 state 的 next_action）

1. 机器空闲时跑一次 `-SkipPass2IfGeometrySame`，看日志是否出现 `NAV_PASS2_GATED=SKIP`、`nav_pass=1`、`bsp_delta` 仍 1.49 MB；随后进游戏实拍一次确认能进图、BOT 能出门。
2. 通过后把该开关设为默认，15 图 NAV 总耗时从 ≈2×400 s 降到 ≈400 s，全量预估省 ≈100 分钟。
3. 仍待消的副作用：跑完清掉游戏 maps 其它 loose BSP、留 `.nav01` 42 B 垃圾、运行期把 12 个 addons VPK 改名 `.navhold`（审计会被假数据骗）。
