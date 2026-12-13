# r517 15 图 per-map bands（地形带）来源盘点

> 离线批次：不启游戏、不编 vbsp、不改原 VMF/BSP。
> 合法来源仅两条：① `tool/lib/relief.mjs` 的 `reliefField` 同路径复算（该图 relief 档位/seed/短边）；
> ② 该图 VMF 内由生成器写入的几何标记（同名 brush/实体/note 实体）解析出的带。
> 禁从 BSP 面片反推可走带（第二口径）；缺源图不占位、不估、不拿别图参数顶。

## 一、结论

- **可用 0 张 / 缺源 15 张。**
- 唯一既有带表是 `_r517/terrain/verify_terrain_bands.json`（对应 `r517_takeover_a`，terraced/seed=0/短边200m 的独立程序化校验），
  它**不是** 15 图任何一张的产物，不能复用。

| 图名 | status | 带数 | 来源 | 审计 brushes | 侧车 seed |
|---|---|---|---|---|---|
| all15_highrise_c1 | 缺源 | 0 | 无 | brushes=1737 | 城图无 seed 字段 |
| all15_highrise_c2 | 缺源 | 0 | 无 | brushes=1770 | 城图无 seed 字段 |
| all15_highrise_c3 | 缺源 | 0 | 无 | brushes=1751 | 城图无 seed 字段 |
| all15_island_c1 | 缺源 | 0 | 无 | brushes=2177 | 城图无 seed 字段 |
| all15_island_c2 | 缺源 | 0 | 无 | brushes=2254 | 城图无 seed 字段 |
| all15_island_c3 | 缺源 | 0 | 无 | brushes=2328 | 城图无 seed 字段 |
| all15_maze_c1 | 缺源 | 0 | 无 | brushes=827 | 迷宫seed=20261129（非relief） |
| all15_maze_c2 | 缺源 | 0 | 无 | brushes=1197 | 迷宫seed=20261146（非relief） |
| all15_maze_c3 | 缺源 | 0 | 无 | brushes=1692 | 迷宫seed=20261163（非relief） |
| all15_metro_c1 | 缺源 | 0 | 无 | brushes=1094 | 城图无 seed 字段 |
| all15_metro_c2 | 缺源 | 0 | 无 | brushes=1613 | 城图无 seed 字段 |
| all15_metro_c3 | 缺源 | 0 | 无 | brushes=1328 | 城图无 seed 字段 |
| all15_wheat_c1 | 缺源 | 0 | 无 | brushes=489 | 城图无 seed 字段 |
| all15_wheat_c2 | 缺源 | 0 | 无 | brushes=1112 | 城图无 seed 字段 |
| all15_wheat_c3 | 缺源 | 0 | 无 | brushes=1542 | 城图无 seed 字段 |

## 二、`verify_terrain_bands.json` 字段表（同构目标 schema）

顶层：`meta` / `checks` / `seed0` / `multiSeed` / `bandTable`。`bandTable` 为带数组，每带字段：

| 字段 | 类型 | 含义 | 单位 |
|---|---|---|---|
| `i` | int | 带编号 0..27（19 可走 + 9 不可走） | — |
| `use` | str | 用途类别：`walk`/`cliff`/`water`/`forest`/`building` | — |
| `walkable` | bool | 是否可走 | — |
| `degU` | float | 该带坡度角 | 度（°） |
| `zLocal` | [int,int] | 局部 z 区间（已减 RELIEF_BASE_Z=1024，基准偏移抵消） | u |
| `rect` | [f,f,f,f] | 局部平面矩形 `[x0,x1,y0,y1]`（x 对在前、y 对在后） | u |
| `areaU2` | float | 带矩形面积 `|x1-x0|·|y1-y0|` | u² |

顶层辅助：`seed0.sizeU`（正方形边长 u，walkgeom 缩放用，缺省兜底 7874）。

## 三、`r518_floorplan.py` walkgeom（`draw_geometric`）到底吃什么字段

- `load_bands()` 读顶层 **`bandTable`**（数组）；文件缺失返回 `bands=None`，`draw_geometric` 遍历 `None` 直接崩。
- 每带直接取 **`rect`**（`lx0,lx1,ly0,ly1 = b["rect"]`，缺了 KeyError 崩图）。
- `use`（上色）、`walkable`（可走过滤，缺省 True）、`areaU2`（面积求和，缺省 0）均有 `.get` 兜底，缺失不致命。
- **一句话：walkgeom 缺顶层 `bandTable`（或带记录缺 `rect`）就不出图；`walkable`/`areaU2`/`seed0.sizeU` 缺失都有兜底，不导致不出图。**

## 四、复算方法（来源①，本批均不成立）

`reliefField({type, shortSideM, seed, grid=64})`（`tool/lib/relief.mjs`）：

1. `sizeU = round(shortSideM × U_PER_M)`，`U_PER_M = 39.3700787`（1 m = 39.3700787 u；1 u = 0.0254 m）。
   参考：REF_SITE = 7874 u = 200 m。
2. `bands = BUILDERS[type](sizeU, seed)`，type ∈ terraced/canyon/settlement；每带 `z0/z1 += RELIEF_BASE_Z(1024)`。
3. 带面积 `areaU2 = |x1-x0|·|y1-y0|`；可走判定：terraced 显式 `walkable`，canyon/settlement 回退 `deg≤40°`。
4. 复算三输入：**relief 档位（opt.relief）、relief 种子（opt.seed，缺省 hashSeed(bbox)）、shortSideM（TRECT 短边米值）**。

单位换算：
- 长度：`m = u × 0.0254`；`u = m × 39.3700787`。
- 面积：`m² = u² / 39.3700787² ≈ u² / 1550.003`。
- Z 跨度：`zSpanM = (zMax − zMin) / U_PER_M`，硬上限 MAX_SPAN_M = 22.0 m（超限抛错）。

## 五、为什么 15 图全缺源（根源）

1. **relief 地形层在这 15 图上根本没开**：coord2map `--relief` 默认 `off`；全部 `_r506`/`ALL15_gen` 生成日志 0 条「地形层（…）」，侧车 JSON 无 `relief`/`seed`/`shortSideM` 字段，`map_audit_15.json` 0 命中 relief/seed/route/shortSide。
2. **复算三输入无一持久化**：档位未记录（默认 off）、城图 seed 未写侧车、shortSideM 未写侧车；迷宫 route.json 的 seed 是迷宫格种子，与 relief 无关，不能顶替。
3. **VMF 无带标记**：addRelief 只铺台面/陡面笔刷 + 10 个种子点，不写同名 brush/note 实体；全量 131 份副本扫描 `weapon_autoshotgun_spawn`（relief 种子脊独有）=0、无档位词，无带可解析。
4. 因此来源①（无参数可复算）与来源②（无标记可解析）双双不成立，15 张全部判缺源，未填任何占位值。

## 六、核验范围

- 审计权威 VMF 副本：10 张 brush/face 与 `map_audit_15.json` 精确对齐；metro c1/c2/c3、wheat c2/c3 精确副本未在已扫描树定位，但全量副本扫描仍无 relief 签名。
- 未编译、未启游戏、未改任何 VMF/BSP；未从 BSP 面片反推。
