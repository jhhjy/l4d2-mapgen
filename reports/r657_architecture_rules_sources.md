# R657 现代建筑结构体系学习与图纸规则（带来源）

- 日期：2026-12-27
- 范围：先系统查阅现代高层/混合使用建筑的体量、结构网格、核心筒、幕墙与街道界面资料，再把可落地的规则翻译成 L4D2 生成器规格（本轮首先落到 city 配楼裙房；metro 不改）。
- 换算口径：1 m = 39.3701 Source 单位（与 `tool/coord2map.mjs` / `tool/lib/city_center.mjs` 既有口径一致）。
- 说明：以下“外部数值”只用于设计依据；游戏内为视觉/空间表达，不做真实结构承载力计算。

## 1. 系统学习要点

### 1.1 裙房、街墙与首层公共界面
- Mississauga《Downtown Fairview, Cooksville and Hospital Built Form Standards》：裙房（podium）最低 3 层、最高 6 层（20 m）；裙房与塔楼之间最小 3–6 m 退台；首层地面至楼板最小 4.5 m，以容纳商业/零售与橱窗。 [S1]
- Milton《Tall Building Guidelines》：裙房通常不超过 4–6 层以保持人的尺度；混合使用区首层最小 4.5 m；雨棚、退进入口、柱廊（colonnade）与退台可缓解高层下洗风并遮风避雨。 [S2]
- 同一城市《Mid-Rise Guidelines》：街道墙最大高度按道路红线宽度比例控制，前立面在裙房以上退台（示例 1.5 m），表达“基座—上部”的体量层次。 [S3]
- **对 city 的启示**：既有 6 栋配楼已有 4–6 层裙房与 224u（5.69 m）大堂净高，达到首层 ≥4.5 m 的方向；缺的是把单一裙房盒拆成可读的“街墙基座—退台上段—屋顶平台”，而不是继续贴纹理。

### 1.2 结构网格（梁柱/立面柱距/层高）
- SteelConstruction.info《Concept design》：多层建筑的柱网由正交网格定义，规划网格常取 0.6/1.2/1.5 m 模数；沿立面柱距通常 **5.4–7.5 m**（取决于幕墙/砌体等表皮材料）；梁跨常见 6–16 m；服务核心筒决定竖向管井分布。 [S4]
- 同源层高表：甲级办公（prestige office）层高（floor-to-floor）**4.0–4.2 m**，投机办公（speculative office）**3.6–4.0 m**；结构梁深 800–1200 mm（组合梁）或 800–1100 mm（蜂窝梁）。 [S4]
- **对 city 的启示**：既有裙房层高 184u≈4.67 m、塔楼层间带节奏 288u≈7.3 m（视觉分段，不是实际层高）；基座应增加正交外露柱网，让“结构网格”在街面可读，而不是只靠每层腰线。

### 1.3 核心筒、退台/收分与结构体系
- MDPI《Space Efficiency in North American Skyscrapers》（31 个案例）：中央核心筒占 90%；setback（退台）、prismatic（棱柱）、tapered（收分）三类形态合计超过 80%；结构体系以 outriggered frame 与 shear walled frame 为主；平均空间效率 76%，核心筒面积/GFA 平均 21%（最低 13%、最高 31%）。 [S5]
- Emerald《An analysis of space efficiency in Asian supertall towers》（75 个案例）：平均空间效率 67.5%，核心筒/GFA 平均 29.5%（14–38%），多数为收分形态 + 中央核心筒，结构体系常见 composite + outriggered frame。 [S6]
- Hapres《A Comparative Analysis of Skyscraper Design Characteristics…》（133 个 ≥300 m 案例）：三大洲均以中央核心筒为主；亚洲偏收分+组合结构+伸臂体系，北美多为退台/棱柱+混凝土剪力墙体系。 [S7]
- **对 city 的启示**：既有主塔已有中央核心筒、0.86→0.78→0.56→0.30 退台收分，方向正确；配楼裙房却仍是单一大盒。应把“退台/收分”从塔身延伸到裙房，并加入类似转换层/伸臂带的水平结构带（游戏中以转换带/屋面板边梁表达）。

### 1.4 幕墙与主体结构关系
- SteelConstruction.info《Facade support and movements》：幕墙（curtain walling）通常为 top-hung，由主体结构承担自重并容许层间位移；竖梃/横档与层间梁板连接，须吸收主体挠度与层间变形。 [S8]
- STRUCTURE Magazine《Fundamentals of Structural Curtainwall Design》：单元式幕墙以竖梃（mullions）作为主要抗风构件，横档（transoms）把风荷载传入竖梃；单元在楼层处锚固并协调主体结构位移。 [S9]
- **对 city 的启示**：既有玻璃幕墙已有竖向铝肋/层间横带；新增上段裙房竖向结构肋要与塔楼下段竖肋对齐（0.28×平面），表达“幕墙—楼层结构”的对应关系，而不是随机加条。

### 1.5 既有 city 差距（读源码与报告后核对）
- R603 曾建 6 栋实体裙房（2–6 层、顶标高 2233–2863u、底商门脸与玻璃大堂）；但裙房从 `zSlabTop` 到 `zPodTop` 是**单个世界实心盒**，立面上只有每层腰线、顶部檐口和四角壁柱，没有基座/上段层级、没有屋顶平台、没有立面柱网，也没有转换层表达。
- R600 曾拆除高基座改为落地玻璃大堂、R603/R625 又保留实体裙房并增加形状适配楼栋；两者并不冲突：大堂是基座首层可走入部分，上部是实体裙房。R657 只在 `zSlabTop` 以上动体量，不动大堂地面与门洞。

## 2. R657 图纸规则表

| 编号 | 规则（游戏内翻译） | 来源依据 | 落地方式 |
|---|---|---|---|
| R657-01 | 街墙基座含首层大堂共 3 层；首层净高保持 224u≈5.69 m | 街墙/裙房 3–6 层、首层 ≥4.5 m [S1][S2]；R603 既有 224u | `R657_STRUCTURE_SPEC.baseFloors=3`；保留 R603 大堂规格 |
| R657-02 | 上段裙房（1–3 层）从基座顶退台，基座顶形成整圈屋顶平台 | 裙房/塔楼退台 3–6 m [S1]，裙房 4–6 层 [S2] | 基座世界盒 `zSlabTop→zStep` 满平面；上段世界盒 `zStep→zPodTop` 收到 `utx/uty` |
| R657-03 | 上段外皮 = 塔楼下段外皮每侧外凸 6u（避免共面 + 形成收边阴影） | 退台形态占比 >80% [S5]；R603 塔下段 0.86 平面 | `utx0=pt0x-6` 等 4 边；6 栋自动生成 |
| R657-04 | 基座每立面正交柱网：柱距 ≤7.5 m、至少 2 跨；角柱 + 每立面中柱 | 立面柱距典型 5.4–7.5 m、正交网格 [S4] | 柱网跨数 = `ceil(边长 / 295.3u)`；实测 5.08–7.11 m；柱 24×24u |
| R657-05 | 基座顶设 36u 高转换带（外挑 14u），兼作屋顶平台板边梁/雨棚线脚 | 退台处需清晰水平结构带；转换层/伸臂带概念 [S5][S6] | `transferBeltH=36, transferBeltOut=14`；detail 盒包住基座顶 |
| R657-06 | 屋顶平台外沿设 44u≈1.12 m 玻璃栏板 + 8u 铝扶手（4 段玻璃 + 4 段压顶） | 屋顶平台/退台可用性；数值为游戏可视防护，不是规范引用 | `parapetH=44, parapetGlassU=6, parapetRailU=8`；透明幕墙玻璃材质 |
| R657-07 | 上段裙房四角柱 + 每面 2 根 16u 竖向结构肋，与塔楼下段竖肋（0.28×边长）对齐 | 幕墙竖梃/楼层结构对应 [S8][S9] | `finU=16`；`mx = x ± 0.28*w1` 等 |
| R657-08 | 首层大堂地坪/吊顶/玻璃墙/168×144 门洞/基座落脚平面全部保持；新增几何均在 `zSlabTop` 以上且为 func_detail | R603/R600 既有大堂与 NAV 约束；质量优先不破坏可玩性 | 新增件全在 `zSlabTop` 以上；探针 C08/C09 与 R626 基线逐字段比对 |

### 2.1 尺度折减与局限（必须明示）
- 外部导则的裙房—塔楼退台为 **3–6 m**（绝对尺度），但本图配楼平面仅 15–19 m 宽、塔楼按下段 0.86 倍退台后基座与塔身单侧只剩约 36–47u（0.9–1.2 m）。本轮不改变塔楼 0.86 平面、总高、核心筒、门禁与实拍机位，以免破坏 R603/R625/R631 已收口的 city 三图；因此实际退台为 **33–47u（0.84–1.19 m）**，是游戏尺度的折减实现，不是对 3–6 m 导则的完整复现。
- 转换带、柱网、栏板为**几何与结构逻辑表达**；未做真实荷载计算，也不宣称满足建筑结构规范。
- 本轮只在 city 生成器落地；metro 的现代结构（如站厅柱网/核心筒）留待后续队列目标，不在本轮范围。

## 3. 与生成器源码的对应
- `tool/lib/city_center.mjs`：新增 `R657_STRUCTURE_SPEC` 与三段式裙房生成、柱网/转换带/栏板/竖肋几何；`cityCenterCluster.podium` 与每栋 `towers[].podium` 写入 `twoTier/baseFloors/upperFloors/stepZ/upperFootprint/stepBackU/structuralBayCount/baySpacingU/structuralElements` 等字段供探针核对。
- `tool/r657_structure_probe.py`：对每张图检查 12 项（层数拆分、退台、收边、柱距、构件计数、标高公式、R626 基线不变、大堂保持、刷子预算、VMF 材质、净增刷子）。
- 参数表（单位 u，括号为按 39.3701u/m 换算）：

| 参数 | 数值 | 米制 | 依据 |
|---|---|---|---|
| 基座层数（含大堂） | 3 | — | [S1][S2] |
| 上段裙房层数 | 1–3（随原 4–6 层裙房） | — | R603 层数保留 |
| 退台（基座→上段） | 33–47u | 0.84–1.19 m | 受 0.86 塔楼平面约束（见 2.1） |
| 上段外凸收边 | 6u | 0.15 m | 避免共面、形成阴影缝 |
| 基座柱距 | 200–280u | 5.08–7.11 m | [S4] 典型 5.4–7.5 m，最短边因 2 跨取整略低 |
| 基座柱截面 | 24×24u | 0.61×0.61 m | 游戏尺度结构表达 |
| 转换带高/外挑 | 36u / 14u | 0.91 m / 0.36 m | 水平结构带 |
| 屋顶栏板高 | 44u | 1.12 m | 视觉防护，非规范值 |
| 上段竖肋 | 16u | 0.41 m | 与塔下段竖肋对齐 |
| 首层大堂净高 | 224u | 5.69 m | R603 保留，>4.5 m [S1][S2] |

## 4. 来源清单（检索日期：2026-12-27）
- [S1] City of Mississauga, *Downtown Fairview, Cooksville and Hospital Built Form Standards*：Podium heights min 3 / max 6 storeys (20 m)，min 3–6 m stepback between podium face and tower；ground floor min 4.5 m。https://www.mississauga.ca/wp-content/uploads/2022/09/12132943/Downtown-Fairview-Cooksville-and-Hospital-Built-Form-Standards.pdf
- [S2] Town of Milton, *Tall Building Guidelines*：podium 通常不超过 4–6 storeys；mixed-use 首层最小 4.5 m；canopies, recessed entries, colonnades and step backs。https://media-003-ca.cdn.govstack.com/milton-ca/media/lltfh5tt/tall-building-guidelines.pdf
- [S3] Town of Milton, *Mid-Rise Guidelines*：front façade steps back 1.5 m above podium；maximum podium 4 storeys；ground floor 4.5 m。https://media-003-ca.cdn.govstack.com/milton-ca/media/5c4mxpfg/mid-rise-guidelines.pdf
- [S4] SteelConstruction.info, *Concept design of steel structures for multi-storey buildings*：planning grid modules 0.6/1.2/1.5 m；façade column spacing typically 5.4–7.5 m；floor-to-floor prestige office 4.0–4.2 m / speculative 3.6–4.0 m；beam spans 6–16 m。https://steelconstruction.info/topics/design/concept-design
- [S5] MDPI *Buildings* 2024, “Space Efficiency in North American Skyscrapers”：31 cases；central core 90%；setback/prismatic/tapered >80%；outriggered frame & shear walled frame common；avg space efficiency 76%，core/GFA avg 21% (13–31%)。https://mdpi-res.com/d_attachment/buildings/buildings-14-02382/article_deploy/buildings-14-02382-v2.pdf?version=1722570880
- [S6] Emerald *IJBPA* 2023, “An analysis of space efficiency in Asian supertall towers”：75 cases；avg space efficiency 67.5%；core/GFA avg 29.5% (14–38%)；tapered + central core；composite + outriggered frame。https://emeraldinsight.com/ijbpa/article-pdf/41/6/237/734330/ijbpa-06-2023-0082.pdf
- [S7] Hapres *Journal of Sustainability Research* 2025, “A Comparative Analysis of Skyscraper Design Characteristics in the Middle East, Asia, and North America”：133 cases (≥300 m)；central core dominates all regions；North America setback/prismatic + concrete shear-frame；Asia tapered + composite outrigger。https://sustainability.hapres.com/htmls/JSR_1789_Detail.html
- [S8] SteelConstruction.info, *Facade support and movements in steel-framed buildings*：curtain walling usually top-hung；primary structure carries weight and accommodates relative movement。https://steelconstruction.info/sectors/multi-storey-office-buildings/facade-supports-and-structural-movements/
- [S9] STRUCTURE Magazine, “Fundamentals of Structural Curtainwall Design”：mullions are primary wind load resisting members；horizontals/transoms frame into them；unitized units anchored at floors。https://www.structuremag.org/article/fundamentals-of-structural-curtainwall-design/

## 5. 置信度
- 外部资料引用与数值：**9/10**（均来自公开发布的市政导则/行业机构/同行评议论文，原文片段可核对；仅检索日期为 2026-12-27）。
- 游戏内落地结论见最终 `reports/r657_modern_architecture_structures.md` 的验证章节与探针结果。