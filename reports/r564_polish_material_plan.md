# R564 材质迭代升级与自制素材 · 跨类常规工作计划

日期：2026-12-18
范围：city / metro / island / wheat / maze 全部精修类别。本计划只做登记与口径，**不改代码、不进游戏、不编译、不 git commit**。
关联文档：`reports/r564_metro_design.md` §6–§8（metro 落码口径）、`reports/r564_metro_study.md` §2.2A（metro 材质基线）。

## 0. 授权依据（2026-12-18 用户确认）

1. **材质迭代与升级**：精修期默认可进行，作为常规工作项，不必逐项请示。
2. **自制素材**：精修中可自主用 Blender 建模、程序化/手绘贴图、自制招牌/家具/设备/立面构件，与材质升级并列为常规工作线。
3. 两条线共同约束：写实、贴合 L4D2 风格；素材来源必须留痕；**禁止无授权素材**（不含抖音内容）；不破既有门禁；只本地提交、**不 push**。

## 1. 现状基线（15 图材质五数字）

口径：`tool/cli/mat.mjs audit` 实算，与各图 `gate_full.json` 的 mat 行交叉核对一致。门禁门槛：主导 ≤45%、前三合计 ≤75%、种类 ≥18、相邻重复 ≤30%、缺失材质 = 0。

| 图 | 主导材质 | 主导占比 | 前三合计 | 种类 | 相邻重复 / 组数 | 最大重复组 | 缺失 |
|---|---|---|---|---|---|---|---|
| city_c1 | nature/ground_grass02 | 16.35% | 48.48% | 23 | 21.89% / 920 组 | 0.22% | 0 |
| city_c2 | concrete/blacktop_ext_04 | 16.44% | 48.46% | 23 | 21.74% / 916 组 | 0.27% | 0 |
| city_c3 | concrete/blacktop_ext_04 | 17.06% | 48.42% | 23 | 21.42% / 950 组 | 0.22% | 0 |
| metro_c1 | concrete/concrete_floor_01 | 25.75% | 71.90% | 23 | 0.92% / 56 组 | 0.06% | 4 |
| metro_c2 | concrete/concrete_floor_01 | 25.76% | 71.93% | 23 | 0.92% / 56 组 | 0.06% | 4 |
| metro_c3 | concrete/concrete_floor_01 | 25.76% | 71.95% | 23 | 0.92% / 56 组 | 0.06% | 4 |
| island_c1 | nature/dirt_ext_02 | 32.82% | 53.55% | 22 | 待 audit 复核 | 待复核 | 0 |
| island_c2 | nature/dirt_ext_02 | 33.04% | 56.98% | 22 | 待 audit 复核 | 待复核 | 0 |
| island_c3 | nature/dirt_ext_02 | 33.87% | 57.28% | 23 | 待 audit 复核 | 待复核 | 0 |
| wheat_c1 | nature/ground_grass02 | 19.18% | 56.17% | 24 | 待 audit 复核 | 待复核 | 0 |
| wheat_c2 | nature/ground_grass02 | 19.18% | 56.10% | 25 | 待 audit 复核 | 待复核 | 0 |
| wheat_c3 | nature/ground_grass02 | 19.18% | 56.05% | 27 | 待 audit 复核 | 待复核 | 0 |
| maze_c1 | concrete/blacktop_ext_04 | 17.30% | 49.45% | 27 | 待 audit 复核 | 待复核 | 0 |
| maze_c2 | concrete/blacktop_ext_04 | 16.37% | 48.33% | 28 | 待 audit 复核 | 待复核 | 0 |
| maze_c3 | concrete/blacktop_ext_04 | 16.22% | 47.49% | 27 | 待 audit 复核 | 待复核 | 0 |

证据路径：
- 门禁数字：`D:\L4D2_Work\_r563_final\<map>\gate_full.json`
- audit 留痕：`D:\L4D2_Work\_r564_metro_recheck\mat_audit\<map>.json`（city/metro 六图已实算；island/wheat/maze 九图第 2 步补跑 audit 复核相邻重复与缺失项）。
- 工具：`tool/cli/mat.mjs audit --vmf <vmf> --json <out.json>`；材质索引 `materials/materials_index.json`。

**基线判读**：
- 六图门禁当前全部 PASS；**metro 前三 71.9% 贴近 75% 上限**，island 主导 32.8–33.9% 距 45% 上限最近，是两类优先对象。
- metro 缺失 4 项：`metal/ceiling_white01`、`metal/metal_corrugated03a`、`coord2map/window_glass_lit`、`coord2map/window_glass_lit2`，第 2 步先补索引或替换为已验证材质。

## 2. 材质目标与优先级（三步法，逐类推进）

每类按以下顺序做，不跳步：

1. **换主导廉价重复材质**：把占比最高、最廉价重复的铺地/墙面材质，按同族变体轮换，先压低主导占比与前三合计；消除大面积单一平铺。
2. **分区一致性**：同一功能区材质统一，跨区过渡自然；地面/墙面/顶面/构件各归其族；清除误入的异主题材质（如地下图残留植被/岩石）。
3. **贴图与写实度升级**：VMT 法线/粗糙度/反光/亮度参数微调；UV 分缝与平铺密度校正；污渍/磨损/水渍贴花叠加；分辨率与写实度按需提升。

### 2.1 分类别材质重点

| 类别 | 现状主导 | 材质重点 |
|---|---|---|
| city | blacktop_ext_04 16.4–17.1%、ground_grass02 16.35% | 街区铺地同族变体轮换；立面族按楼型分区；屋顶写实化；招牌/构件锚固（美术实审项） |
| metro | concrete_floor_01 25.75% + brick 23.38% + blend_concrete_01 22.77% | 站厅/站台/夹层/出入口/轨行区/废车分区铺主材族与变体；补 4 项缺失；清残留植被岩石 |
| island | dirt_ext_02 32.8–33.9% | 沙土/礁石/植被/潮间带分区；压低主导到 ≤25% 区间 |
| wheat | ground_grass02 19.18% | 麦田/土路/谷仓/围栏分区；麦穗与土地材质变体 |
| maze | blacktop_ext_04 16.2–17.3% | 迷宫墙/地面/顶盖材质变体；避免通道墙重复平铺 |

## 3. 统一守门与对比证据模板

### 3.1 守门（材质/素材改动不得回退既有门禁）

- 材质五数字：主导 ≤45%、前三 ≤75%、种类 ≥18；相邻重复块 ≤30%；缺失材质 = 0。
- `gate_full.json` 总分保持 100；nav 主连通 ≥0.95；暗片/过曝门禁不回退。
- 家族覆盖 ≥5 类（ground/wall/roof/glass/nature），每类 ≥2 变体。
- 自制素材入库前过 audit 不缺材质；实拍不穿模、不悬空；面数预算不超限（见 §4.4）。

### 3.2 每轮对比证据（必留）

1. **旧/新五数字对照表**：主导 / 前三 / 种类 / 相邻重复 / 缺失，旧版与新版同口径；工具 `tool/cli/mat.mjs audit`。
2. **≥2 张同机位实拍对照**：改动前后同一机位、同一朝向；截图经 `tool/capture-game.ps1` 生成，不污染游戏目录。
3. **门禁回归记录**：`gate_full.json` 24 项不回退；nav 连通与亮度门禁结果附在轮次报告。
4. **提交纪律**：本地 commit（中文说明），**不 push**；公开仓库不留本机用户名 / 真路径 / 主机名 / client ID。

### 3.3 轮次记录模板（复制到当轮报告）

```
### <map> 材质轮次 <n>（日期）
- 改动材质/素材：<材质名 / 自制素材名 + 来源等级>
- 旧五数字：主导 __% / 前三 __% / 种类 __ / 相邻重复 __% / 缺失 __
- 新五数字：主导 __% / 前三 __% / 种类 __ / 相邻重复 __% / 缺失 __
- 实拍对照：<机位号> 旧 <图路径> / 新 <图路径>
- 门禁回归：gate_full __/100；nav 主连通 __；暗片/过曝 __
- 素材来源：<VPK 自带 / 自建 VMT-VTF / CC0 PBR / 自制模型>；记录文件 <路径>
```

## 4. 自制素材管线（调研结论，第 2 步落地核对）

### 4.1 来源等级（准入优先级）

1. 游戏本体 VPK 自带已验证材质/模型；
2. 仓库自建 VMT/VTF（`materials/coord2map/`，索引 `project_owned` 已验证 6 项）；
3. 已登记 CC0 PBR 集（`assets/r82_cc0/<Set>/`，Color/Normal/Roughness/Displacement 1K JPG）；
4. 自制贴图/模型（Blender + 程序化/手绘）。
无授权素材一律禁用；不含抖音内容。

### 4.2 贴图线

- 源图（程序化/手绘/CC0 转用）→ 尺寸规范化（512/1024，2 的幂）→ 转 VTF（RGB/Alpha、是否 alphatest）→ 写 VMT（`$basetexture` / 法线 / 粗糙度 / 反光 / `$alphatest` / `$nocull`）→ 登记进材质索引白名单。
- 自建材质准入 = VMT 实体存在且 `$basetexture` 指向的 VTF 实体存在（索引 `project_owned` 口径）。

### 4.3 模型线

- Blender 建模 → 导出 SMD → 写 QC（`$model` / 表面材质 / 碰撞 / LOD）→ `studiomdl` 编译四件套（`.mdl` / `.vvd` / `.dx90.vtx` / `.phy`；静态道具可省 `.phy`，需在收据显式记录）→ 索引登记 → 地图引用。
- 既有通路先例：`tool/blender/`（SMD/QC 生成器、植被 writer、批 1 收据 `R517_ASSET_BATCH1_RECEIPT.md`）；模型成品 `assets/models/vegetation/`；对照板 `assets/models/vegetation/r517_nine_variants_board.png`。

### 4.4 面数与质量预算

- 沿用 R517 口径：草 ≤120 三角、灌 ≤300、树 ≤600；树 LOD1 ≤150。道具类第 2 步按占位体量核定并写入收据。
- 每个自制素材留来源记录：原始 `.blend` / 生成脚本、贴图尺寸与位深、生成方式、面数、材质引用，全部入仓可追溯。
- 对照板：同相机方位角、同光照、标注素材名 + 面数，随批留存。

### 4.5 部署挂载（第 2 步核对冻结）

- 成品素材落到游戏可读位置：仓库 `materials/`、`models/` 与本地游戏目录的对应关系，第 2 步对照现有部署脚本核对后冻结口径。
- 编译 staging、重型中间件与旧文件归档放 D 盘工作区；不在游戏目录写残留。

## 5. 排期

| 阶段 | 动作 | 前置 |
|---|---|---|
| city 第 3 步进行中 | city 几何/电梯/内部结构优先；材质项挂起待试点 | 当前另一子代理在改 city 文件，本计划不触碰 |
| city 几何闭环后 | **city 首轮材质/素材升级试点**（§6 三条），跑通五数字 + 实拍对照模板 | city 第 3 步交付 |
| metro 第 2 步 | 材质分区随几何落码一并上线；自制素材（车厢/护栏/设备柜/座椅/招牌）按需立项 | metro 设计评审通过 |
| island / wheat / maze 精修启动 | 照本计划 §2 三步法与 §3 守门执行；启动前先补跑 audit 复核相邻重复与缺失 | 各自类别排队到位 |

## 6. city 首轮材质/素材升级试点（建议，具体到材质名）

1. **街区铺地轮换**：`concrete/blacktop_ext_04`（city_c2/c3 主导 16.44% / 17.06%）大面积铺地轮换到 `concrete/blacktop_ext_01`、`blacktop_ext_02`、`blacktop_ext_03` 同族变体，人行道接 `concrete/blend_sidewalk_01`；目标：blacktop_ext_04 单一占比降到 ≤12%。
2. **绿地斑块轮换**：`nature/ground_grass02`（city_c1 主导 16.35%）绿地斑块轮换 `nature/dirt_ext_01` 与 grass 变体，消除整片平铺；路边衔接裸土/路缘石。
3. **立面族分区 + 构件锚固**：`coord2map/facade_concrete`、`coord2map/facade_brick_night`、`coord2map/facade_glass_night` 按楼型分区轮换，消除重复平铺立面；白色招牌板加支架/吊杆锚固，不做悬空白板（美术实审项，与 design §8.1 对齐）。

## 7. 风险与待裁定

- **R1 部署路径未冻结**：仓库素材 → 游戏可读目录的挂载关系需第 2 步对照现有部署脚本核对；在此之前自制素材只入仓 staging，不直接进游戏目录。
- **R2 自制模型编译通路**：Blender→SMD/QC→studiomdl 沿用 R517 先例；若编译失败，先以笔刷/VPK 占位，素材后续补齐，不阻塞几何与 nav 闭环。
- **R3 写实度回退**：实拍若出现卡通造型、悬空件、重复平铺、空盒，按 metro design §8.1 对照表返修；返修前留旧版同机位对照。
- **待主代理裁定**：各类别材质升级的先后顺序；CC0 PBR 集转 VTF 的首批清单；自制素材面数预算在道具类的具体上限。
