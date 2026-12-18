# R565 材质写实化学习笔记 · 墙面/外壁/窗户专项（先学后做）

日期：2026-12-18
范围：city 线并行支线。先完成学习与参数成文，再落地重制 5 个核心材质 + 窗户三态变体。
口径：本仓工程根 `D:\L4D2_Work\repo`，游戏根 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`；文内除显式标注的交付绝对路径外，一律用仓库相对路径。
角色标注：【用户要求】= 用户原话/既定原则；【主代理裁定】= 主代理已核实诊断；【子代理建议】= 本笔记提出、待落地验证的参数建议。

---

## 0. 背景与基线（主代理已核实，本轮不重复扫描）

### 0.1 诊断结论【主代理裁定】

- city_c1.vmf（16:46 版）墙面/立面材质全为仓库自建最简 `LightmappedGeneric`，仅 `$basetexture + $surfaceprop`，`$bumpmap` 为空串；VTF 约 262KB（256² 单层、BGR888、DXT 未压缩），无法线、无高光/环境反射、无细节贴图、无污渍层，UV 平铺拉伸明显，砖墙纹理是失真斑块。
- 面数前几：`coord2map/brick` 6332 面、`coord2map/facade_concrete` 2791、`coord2map/window_glass` 760、`coord2map/roof` 300、`coord2map/shopfront` 210；另有 `glass/urban_glass_03` 283 面。
- 弱帧实拍：`R564_f_-3904.0_-4270.0_511.0_前` 与 `R564_f_-3325.0_-3050.0_1663.0_前` 看到米色布纹 + 深色药丸状斑点，不像砖墙。
- 窗户现状【用户要求并入】：玻璃无反射、无窗内层次；`coord2map/window_glass_lit2`（1.4MB VTF）暂未在 VMF 出现。

### 0.2 基线数字（本轮改动前，同口径实算）

工具：`tool/cli/mat.mjs audit --vmf <city_c1.vmf> --json <baseline_mat.json>`；门禁：`tool/gate.ps1` 读 `gate_full.json`。

| 指标 | 基线值 | 门禁门槛 | 来源 |
|---|---|---|---|
| 材质种类 distinct | 23 | ≥18 | `baseline_mat.json`（本轮工作目录） |
| 主导材质占比 dominant | 15.83%（`nature/ground_grass02`） | ≤45% | 同上 |
| 前三合计 top3 | 46.92% | ≤75% | 同上 |
| 相邻重复块 repeat | 21.32% / 920 组 | ≤30% | 同上 |
| 缺失材质 missing | 0 | =0 | 同上 |
| gate quality_score | 92.5 | 100 | `gate_full.json`（_r564_batch\city_c1） |
| nav 主连通 main_ratio | 0.9876 | ≥0.95 | 同上 |
| 过曝 worst | 40.72%（far_e 朝夕阳天空） | ≤25% | 同上（基线已 NOT_MET，不得继续回退） |
| 暗片 | 26/215 | 0 | 同上（基线已 NOT_MET，不得继续回退） |

目标：改材质后以上数字不得回退；新增材质必须登记进 `materials/materials_index.json` 白名单，保持 missing=0。

### 0.3 尺度口径（与 `reports/r564_city_study.md` §2 对齐）

- 【主代理裁定】1u = 2.54cm（1m = 39.37u）；玩家高 72u、视线 64u；层高模数 144u（128 + 16 楼板）。
- 任务书另注「1u≈0.75in」，与本仓既有口径（1u=1in=2.54cm）不一致；本轮按本仓口径执行，0.75in 说法【子代理建议】留待主代理裁定是否为旧换算残留。信心：7/10（口径以本仓设计文档为准，外部说法未在仓库找到出处）。

---

## 1. 真实建筑材料与尺度（→ Source 单位换算）

换算：1m = 39.37u；1in = 1u。下列为面层可见尺度，用于贴图分格与法线起伏，不要求几何一一对应。

### 1.1 砖砌（brick）

| 项 | 真实尺度 | Source 尺度 | 说明 |
|---|---|---|---|
| 美式模数砖（实际） | 194×92×57mm | 7.6×3.6×2.2u | Glen-Gery / GSA 标准 |
| 美式砖（含 3/8in 灰缝名义面） | 203×68mm | 8.0u × 2.7u | 每平方英尺约 6.86 块 |
| 灰缝 | 9.5mm（3/8in） | ≈0.4u | 缝色比砖面浅 15–25%，旧缝泛白/起砂 |
| 国标烧结砖（含 10mm 缝名义面） | 250×125mm | 9.8u × 4.9u | 上海《砌体工程施工规程》DG/TJ08-021-2005 |
| 色差/风化 | 单砖明度 ±10–20%、局部泛白/剥落 | 贴图内逐砖明暗抖动 | 不做整片同色 |

【子代理建议】贴图分格：一张 1024² 砖墙贴图取「8 砖宽 × 28 砖高」构图（单砖纹理单元 ≈128×37px），错缝砌筑（staggered bond），灰缝在贴图内压成 2–3px 暗线；法线贴图里砖面微凸、缝凹陷。
来源：
- Glen-Gery Brick Dimensions: https://www.glengery.com/brick-sizes
- GSA Architectural/Masonry: https://gsacriteria.tpub.com/mdg/mdg0020.htm
- 上海砌体规程 PDF: https://zjw.sh.gov.cn/shsd/userfiles/120%E7%A0%8C%E4%BD%93%E5%B7%A5%E7%A8%8B%E6%96%BD%E5%B7%A5%E7%A8%8B0.pdf

### 1.2 预制/现浇混凝土板（facade_concrete）

| 项 | 真实尺度 | Source 尺度 | 说明 |
|---|---|---|---|
| 标准板幅 | 3.0m × 1.5m（常用 1.2–1.5m 宽） | 118u × 59u | 板缝 10–20mm ≈ 0.4–0.8u |
| 对拉螺栓孔 | Ø20–25mm，网格 1.2–1.5m | 孔 Ø0.8–1u，网格 47–59u | 孔位呈规则梅花/矩形，孔内暗、孔缘微亮 |
| 雨痕/泛白 | 竖向下细流痕，自板缝/窗下延 0.5–2m | 19–79u 竖向渐变条 | 底部返潮深、顶部浅 |
| 色差 | 板与板之间明度 ±5–10% | 贴图分块或变体轮换 | 避免一整楼同板 |

【子代理建议】1024² 贴图取 2 板宽 × 4 板高（单板 ≈512×256px），板缝压暗 3–5px 直线；螺栓孔按 47u 网格在贴图内落 4×8 个暗点；雨痕用半透明竖向渐变叠在 albedo 上，不进法线。
信心：7/10（板幅为常用区间，非强制规范；螺栓孔网格因结构而异）。

### 1.3 石材干挂 / 面砖（次要）

- 干挂石材板幅 600×600~900×900mm ≈ 24×24~35×35u，缝 8–10mm；本仓现有 `coord2map/brick2`、`concrete/block21` 已覆盖，本轮不新做，仅在变体轮换时参考。
- 陶瓷面砖（底商/裙楼）150×150mm ≈ 5.9u 见方；`coord2map/facade_tile` 已存在。

### 1.4 玻璃幕墙与窗（见 §4 专项）

### 1.5 底层商铺门面（shopfront）

- 开间 3.0–4.5m ≈ 118–177u；卷帘门/金属扣板竖向或横向肋条间距 100–150mm ≈ 3.9–5.9u；橱窗玻璃上沿距地 2.1–2.4m ≈ 83–94u；招牌带 0.6–1.0m ≈ 24–39u 高。
- 【子代理建议】金属门面贴图 1024²：横向肋条约 12–16 道/贴，肋凸进法线；旧化划痕、边角锈斑用 albedo 噪点叠层。

### 1.6 屋面（roof）

- 平屋面：防水层 + 找坡层，面层多为深灰粒料/卷材，板缝与分格缝 3–6m ≈ 118–236u；低矮屋面可见压型钢板（肋距 200–300mm ≈ 7.9–11.8u）。
- 【子代理建议】本轮 300 面屋面用深灰压型板/深色卷材二选一，低光泽、弱法线；不做亮面湿顶（对齐 `r517_design_art_bible.md` §15 潮面规则）。

---

## 2. Source 材质规范（L4D2 = Source 2009 分支，兼容 2013 SDK 工具链）

### 2.1 VTF（Valve Texture Format）

**格式与压缩（VDC VTF 页）**

| 格式 | 用途 | 备注 |
|---|---|---|
| DXT1 | 不透明 albedo（墙/地/金属板） | 4bpp，无 alpha；不透明首选 |
| DXT1_ONEBITALPHA | 1-bit 镂空 | VDC 注明该格式不可靠，需要时用普通 DXT1 + 1-bit alpha 标志 |
| DXT3 | 不连续 alpha | 本仓不采用（uninterpolated alpha） |
| DXT5 | 透明/半透明、法线贴图 | 8bpp，插值 alpha，透明与法线首选 |
| BGR888 / BGRA8888 | 未压缩兜底 | 体积大，仅作调试兜底 |

**分辨率与链**

- 边长必须为 2 的幂，上限 2048（VDC Tga 页：2048 仅用于大非平铺面如天空盒）。
- 必须带 mipmap 链；本轮 albedo/法线统一 1024²（DXT1 / DXT5），需要时再上 2048。
- 版本：本仓 `tool/convert_vtf74.py` 与 `tool/make_r82_realistic.py` 先例写 VTF 7.4；srctools 2.7.0（本机 Python 3.12 已装）可直接落盘 DXT1/DXT5 + mip 链，已被 r82 成品验证。
- 来源：VDC VTF: https://developer.valvesoftware.com/wiki/VTF_(Valve_Texture_Format) ；VDC Tga: https://developer.valvesoftware.com/wiki/Tga ；VDC Vtex: https://developer.valvesoftware.com/wiki/Vtex_(Source_1)/en

### 2.2 VMT 可用键值（LightmappedGeneric，笔刷世界几何用此 shader）

| 键 | 取值/类型 | 本轮用途 | 坑与备注 |
|---|---|---|---|
| `$basetexture` | 贴图路径 | albedo | 必填 |
| `$bumpmap` | 法线/du/dv 贴图 | 砖/混凝土/金属/窗框凹凸 | 笔刷世界用 `$bumpmap`；`LightmappedReflective` 上不可用（该 shader 用 `$normalmap`） |
| `$ssbump` | bool | 自阴影法线（深缝可选） | 提升缝内暗部层次 |
| `$envmap` | cubemap 名 / `env_cubemap` | 玻璃/金属反射 | **本图 VMF 当前 0 个 `env_cubemap` 实体**；缺 cubemap 时动态反射不可靠（VDC 注明：空 `$envmap` 或未放 env_cubemap  brush 时法线不影响 phong 反射）。本轮不依赖动态 cubemap；后续若加反射需先布 cubemap 实体并 `buildcubemaps` |
| `$phong` | bool | 玻璃/金属弱高光 | 仅反射自 env_cascade_light；标准 phong 色恒白，不随 light_environment 变色 |
| `$phongexponent` | float（如 80/120/256） | 高光锐度 | 玻璃取高值 120–256，金属板 40–80，墙地不用 |
| `$phongboost` | float（0–2） | 高光强度 | 弱反光 0.2–0.5，避免整片亮斑 |
| `$phongtint` | RGB 矩阵 | 高光染色 | 冷玻璃偏蓝灰 |
| `$envmapcontrast` / `$envmapsaturation` / `$envmaptint` | 浮点 / RGB | 反射对比/饱和/染色 | 配 `$envmap` 用 |
| `$detail` | 细节贴图 | 大面叠加微观噪点 | 与 `$detailscale` 配 |
| `$detailscale` | float 或 `[x y]` | 细节贴图重复次数 | 128px 细节贴图常用 7–8 |
| `$detailblendmode` / `$detailblendfactor` | int / 0–1 | 细节混合方式与强度 | — |
| `$surfaceprop` | 字符串 | 物理/音效属性 | 见 §2.4 |
| `$color` | RGB 矩阵 | albedo 染色 | 仅灰度材质靠 `$color` 染色时，手电投光会发灰（VDC bug）；规避：加灰色 `$detail` 再用 `$detailtint` 染 |
| `$alpha` | float | 整体不透明度缩放 | 与排序问题相关 |
| `$translucent` | bool | 半透明（逐像素 alpha） | **禁用投影阴影**；alpha 排序问题；NPC 可从任意角度看穿；不影响 VIS |
| `$alphatest` | bool | 二值镂空 | 与 translucent 二选一，避免排序冲突 |
| `$nocull` | bool | 关背面剔除 | 薄片玻璃/布帘可用；实体墙不要开 |
| `$selfillum` | bool | 自发光（不受环境光影响） | 亮窗变体用；配 `$basetexture` 内亮部 |
| `$lightwarptexture` | 1D 扭曲贴图 | 逐像素调色 | LightmappedGeneric 可用；CS:GO 分支移除 |
| `$basetexturetransform` | 矩阵 | 贴图旋转/平移/缩放 | 变体错位/错缝可在材质层做 |
| `%keywords` | 逗号串 | Hammer 材质浏览器过滤 | 登记分类用 |

来源：VDC LightmappedGeneric: https://developer.valvesoftware.com/wiki/LightmappedGeneric ；VDC $bumpmap: https://developer.valvesoftware.com/wiki/$bumpmap ；VDC $envmap: https://developer.valvesoftware.com/wiki/$envmapfresnel ；VDC $translucent: https://developer.valvesoftware.com/wiki/$translucent

**shader 选型**：世界笔刷/位移面 = `LightmappedGeneric`；模型 = `VertexLitGeneric`；UI/纯色自发光 = `UnlitGeneric`。亮窗变体参照本仓先例 `tool/make_r82_realistic.py` 中 `city_window_lit` 用 `UnlitGeneric`。

### 2.3 Texel density（贴图密度）与 UV 尺度

**实测口径（本仓 VMF）**：`tool/lib/vmf.mjs` `axesFor()` 默认发 axis scale 0.25；实测 u_texel = s·(axis·p)，即 **1 texel = 1/s = 4u**，一张 N 边长贴图平铺世界尺寸 = N/s u。当前 256² 贴图平铺 1024u（约 26m），是拉伸观感的直接来源之一。

**VDC 口径（Hammer 编辑器纹理缩放）**：默认编辑器 scale 0.25 时 1 texel ≈ 0.25u，512² 覆盖 128×128u；Valve 习惯把贴图对齐 128×128 网格、多用 512²。
来源：VDC Dimensions: https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)

**【子代理建议】本轮密度目标**（1024² 贴图）：

| 面层 | 建议平铺世界尺寸 | 对应 axis scale（VMF 口径 s=N/平铺u） | 单 texel 覆盖 |
|---|---|---|---|
| 外墙砖/混凝土立面 | 256–384u | 2.7–4.0 | 0.25–0.38u |
| 底商金属门面 | 256u | 4.0 | 0.25u |
| 屋面 | 512u | 2.0 | 0.5u |
| 窗玻璃（含框格） | 随窗洞 47–83u | 不另缩放，框格画进贴图 | — |

**落地约束**：生成器（`tool/coord2map.mjs` / `tool/lib/city_tower.mjs`）当前统一发 0.25；`city_tower.mjs` 由另一子代理在改，本轮不动它。本轮离线做法：贴图按「当前 0.25 下可读」的分格构图；把上表目标 scale 记入后续生成器逐材质 uvScale 改造项（§7 未决项 U1）。

### 2.4 surfaceprop 取值（本仓已在用 + VDC 标准名）

本仓 VMT 已出现：`brick`、`concrete`、`plaster`、`metal`、`glass`、`wood`、`dirt`、`grass`、`asphalt`、`carpet`、`tile`、`snow`、`gravel`、`paper`。
本轮映射建议：砖→`brick`；混凝土板→`concrete`；金属门面/压型板→`metal`；玻璃→`glass`；屋面→`concrete`（卷材）或 `metal`（压型板）。
来源：VDC Surfaceprops（https://developer.valvesoftware.com/wiki/Surfaceprops ），具体名表以游戏 `scripts/surfaceproperties.txt` 为准（本轮未解包，信心 7/10）。

### 2.5 避免可见平铺重复

1. **错缝**：砖贴图本体错缝；板/金属肋条贴图边缘可无缝相接。
2. **变体轮换**：每族 ≥2 变体（明度/锈斑/磨损不同），按楼/分区轮换；生成器层后续可接逐面 `$basetexturetransform` 错位。
3. **大面顶点混合**：地面/大墙用两类材质顶点混合，不在单张贴图上硬撑。
4. **污渍叠层**：雨痕/霉斑/返潮用 infodecal 或 detail 贴图叠，不画进主 albedo 造成整层重复；本图现有 81 个 `infodecal` 实体可复用。
5. **mip 链**：远景靠 mip 链压成大色块，禁止远景贴小碎物（对齐 bible A37）。

---

## 3. 官方战役参考与本仓既有素材通路

### 3.1 L4D2 官方战役外立面（No Mercy 等）

- 官方城市段（No Mercy / Dead Center）外立面为混凝土板 + 砖 + 金属/玻璃混合，玻璃带 cubemap 反射，立面分格跟随楼层与开间；本仓索引已收录官方材质名样例：`concrete/brick28b`、`glass/urban_glass_03`、`metal/metalwall003a`、`concrete/blacktop_ext_04`、`concrete/blend_sidewalk_01`（见 `materials/materials_index.json`）。
- 本地 `pak01.vpk` 为打包态，本轮未解包抽取官方 VMT/VTF 逐行核对；官方键值用法以 VDC 页 + 索引内已有名字为准。信心 6/10（未直接读官方包内 VMT 文本，列为未决项 U2）。

### 3.2 本仓 CC0 素材（`assets/r82_cc0/<Set>/`）

授权：ambientCG 全部素材 CC0 1.0 Universal，可商用、可修改、无需署名；本批为 1K-JPG PBR 包（Color / NormalDX / NormalGL / Roughness / AO / Displacement）。
来源：https://docs.ambientcg.com/license/ ；站点 https://cc0textures.com ；逐集页 `https://ambientcg.com/view?id=<Set>`。

| 集名 | 预览判读 | 本轮拟用 | 法线来源 |
|---|---|---|---|
| Bricks060 | 浅色错缝砖，灰缝清晰、砖面微凸 | brick（albedo 染成旧砖红褐） | NormalGL（照片法线） |
| Concrete034 | 平滑浅灰混凝土，细划痕 | facade_concrete（板缝/孔/雨痕程序化叠加） | NormalGL |
| Plaster001 | 白灰膏肌理 | 内墙兜底（本轮不强制替换） | NormalGL |
| CorrugatedSteel009 | 横向波纹钢板 | shopfront 卷帘 / 屋面压型板二选一 | NormalGL |
| Metal032 | 平滑拉丝金属蓝灰 | 金属门面/门框板 | NormalGL（弱法线） |
| Tiles141 / Asphalt033 / Rock064 / Grass005 / Ground054 / Ground111 / WoodFloor040 | 其他族 | 本轮不使用 | — |

留痕要求：每套用了哪张 Color/Normal、染色参数、输出尺寸，写入 `reports/r565_material_manifest.md`（落地阶段生成）；仓库内不保留无授权来源。注意：游戏目录 `materials/web/attributions.json` 内历史批次含 CC BY-SA 4.0 与维基照片，本轮**不复用** web/ 下贴图，只从仓库 `assets/r82_cc0` 取 CC0。

### 3.3 既有自制管线先例（本仓已验证）

- `tool/make_r82_realistic.py`：srctools VTF 7.4，albedo DXT1 + 法线 DXT5（`ImageFlag.NORMAL | ImageFlag.HINT_DXT5`），mip 链自算；VMT 写 `$bumpmap/$phong/$phongexponent/$phongboost/$surfaceprop`。本轮沿用该通路。
- `tool/convert_vtf74.py`：srctools 读旧 VTF、降 mip、改格式的转换脚本。
- `tool/lib/vtf.mjs`：Node 侧 VTF 写盘（BGR888/BGRA8888/DXT5），无 DXT1、无法线专用格式；本轮法线走 Python srctools 通路。
- 模型/Blender 通路：`tool/blender/`（SMD/QC 生成器、植被 writer、批次收据 `R517_ASSET_BATCH1_RECEIPT.md`）；本机 Blender 5.3.1（`tool/blender/version.log`）。本轮贴图线以 Python 程序化为主；仅当照片法线偏弱时，再评估 Blender 烘焙法线（未决项 U3）。

### 3.4 亮度与旧化纪律（对齐既有 bible）

- 染色目标中间调，避免 albedo 过亮在强太阳下过曝（r82 历史教训：外墙整片发白）；过曝门禁 worst ≤25%，本轮不得回退。
- 潮面只在低洼/水线/雨痕处亮，全段不做镜面湿墙。

---

## 4. 窗户 / 玻璃专项（并入本轮）

### 4.1 真实高层窗户构造

| 构件 | 真实尺度 | Source 尺度 | 贴图/几何处理 |
|---|---|---|---|
| 竖梃 mullion | 40–60mm 宽 | 1.6–2.4u | 框格画进玻璃贴图；主竖梃可叠几何 |
| 横梁 transom | 同竖梃，水平分格 | 1.6–2.4u | 同上 |
| 窗台/窗楣线脚 | 挑出 60–120mm | 2.4–4.7u | 近景可叠薄 brush；本轮以贴图表达 |
| 窗框进深 | 凹入外墙 80–150mm | 3.1–5.9u | 避免贴片感；几何窗洞后续改造项 |
| 单窗（住宅/办公） | 1.2×1.6m，窗台 0.9m | 47×63u，窗台 35u | 与 `r564_city_study.md` §2 对齐 |
| 幕墙分格 | 1.2–1.5m × 1.8–3.6m | 47–59u × 71–142u | 大玻璃面（VMF 内 378–504u 大方面） |
| 玻璃反射 | Low-E 反射天空/街景，非镜面 | 贴图内冷暖渐变 + 弱高光 | 无 cubemap 时不做动态反射 |
| 室内层次 | 百叶/窗帘/吊顶灯/办公或住宅灯光，**不整栋同亮** | 亮窗贴图内部分区亮暗 | 变体轮换，避免整层同图平铺 |

VMF 实测窗面尺寸（本轮探测留痕）：180 面 ≈82.7×101.6/87.3u（常规窗洞），100 面 378–504u 大方面（幕墙/大玻璃），另有 8 面高竖条。

### 4.2 Source 引擎做法与坑

**材质分型**

1. **净玻璃（反射框格）**：`LightmappedGeneric`，albedo 画窗框 + 分格 + 天空/街景反射渐变；弱法线（玻璃几乎平，法线只带轻微不平整）；`$phong 1`、`$phongexponent 120–256`、`$phongboost 0.2–0.35`；`$surfaceprop glass`；不开 translucent（世界窗洞用不透明贴片最稳，避免排序穿帮）。
2. **亮窗变体（暖光/冷光）**：参照 r82 `city_window_lit` 先例用 `UnlitGeneric`（或 LightmappedGeneric + `$selfillum 1`）；albedo 内画室内景：暖黄/冷蓝灯光分区、百叶/隔断暗块；变体之间明度与色块位置错开，按楼层/楼轮换，不整栋同亮。
3. **破损/封板窗**：albedo 画碎玻璃暗块 + 木板斜封（木色 `wood` surfaceprop）；需要镂空时 `$alphatest 1`（二值），不用 `$translucent`；碎玻璃可留少数尖角透明边。

**避坑清单**

- **透明排序**：`$translucent` 材质不影响 VIS、NPC 可看穿、禁用投影阴影、detail/实体 brush 上易排序错误；世界窗片优先不透明 + albedo 表达玻璃。
- **背面漏光**：薄片玻璃不开 `$nocull` 会单面可见；若做双面薄片才开 `$nocull`，并检查背面贴图方向。
- **cubemap 发黑**：`$envmap env_cubemap` 必须先放 `env_cubemap` 实体并 `buildcubemaps`；本图当前 0 个 cubemap 实体，本轮不挂 `$envmap`，反射只靠 albedo 渐变 + phong 高光。
- **光照穿过**：窗片不能挡光会导致室内漏光；本轮窗为贴片，室内光效以既有 light 实体为准，不新增透光承诺。
- **反射立方体贴图缺失**：挂了空 envmap 会发黑/反射异常，删除未配置的 `$envmap` 键。

### 4.3 末日氛围写实窗（落地变体清单）

- 完好反射玻璃（中性灰蓝，框格清晰）。
- 半拉窗帘/百叶（贴图内竖向暗条 + 缝漏光）。
- 部分破窗：缺角暗块 + 碎纹法线。
- 木板封窗：斜交木板 2–3 道，钉点暗孔。
- 亮窗混合：暖光办公/住宅、冷光荧光、全黑停电，三种明度按层交错；禁止整层同亮同图。

### 4.4 立面对齐

- 窗洞/窗框分格与外墙板缝对齐：竖向框格落在板缝附近，横向横梁对齐楼层腰线；UV 格网与混凝土板分格取同一模数（竖向 59u、横向 118u 参考 §1.2）。
- T1 塔观景层玻璃幕墙列为重点实拍机位之一。

---

## 5. 落地参数方案（本轮执行口径）

### 5.1 材质清单与规格

| 材质名（repo `materials/coord2map/`） | 状态 | Albedo | 法线 | VMT shader | 关键键值 | surfaceprop | 替换范围 |
|---|---|---|---|---|---|---|---|
| `brick` | 重制 | Bricks060 Color 1024² DXT1，染旧砖红褐、逐砖色差 | Bricks060 NormalGL 1024² DXT5（NORMAL 标志） | LightmappedGeneric | `$bumpmap`；`$ssbump 1`；不挂 phong；`$color` 压中间调 | brick | 外墙住宅砖面（6332 面）；内墙不用 |
| `facade_concrete` | 重制 | Concrete034 Color 1024² DXT1，程序化叠板缝/螺栓孔/雨痕 | Concrete034 NormalGL 1024² DXT5 | LightmappedGeneric | `$bumpmap`；弱 detail 噪点；哑光 | concrete | 外墙混凝土板（2791 面）；内墙不用 |
| `window_glass` | 重制 | 程序化 1024²：框格 + 反射渐变，不透明贴片 | 弱法线 1024² DXT5（近平面） | LightmappedGeneric | `$phong 1`、`$phongexponent 160`、`$phongboost 0.28`；不挂 envmap | glass | 常规窗洞（760 面） |
| `window_lit_warm` | 新增 | 程序化 1024²：暖光室内景 | 无（或极弱） | UnlitGeneric | `$selfillum` 等效；亮部不过曝 | glass/wood 按框 | 亮窗变体，按层轮换 |
| `window_lit_cool` | 新增 | 程序化 1024²：冷光荧光室内景 | 无 | UnlitGeneric | 同上，冷蓝染色 | glass | 亮窗变体 |
| `window_boarded` | 新增 | 程序化 1024²：碎玻璃 + 木板封窗 | 木板弱法线 | LightmappedGeneric | `$alphatest 1`（如需镂空）；`$nocull` 视薄片需要 | wood | 破损封板窗变体 |
| `roof` | 重制 | CorrugatedSteel009/卷材 1024² DXT1 深灰 | NormalGL 1024² DXT5 | LightmappedGeneric | 哑光；`$phong` 关或极弱 | concrete/metal | 屋面（300 面） |
| `shopfront` | 重制 | CorrugatedSteel009 或 Metal032 1024² DXT1，横向肋条 + 旧化 | NormalGL 1024² DXT5 | LightmappedGeneric | 弱 phong 40/0.2 | metal | 底商门面（210 面） |

### 5.2 内外墙分工

- 外墙：brick / facade_concrete / window_glass / window_lit_* / window_boarded / shopfront / roof。
- 内墙：本轮不新做内墙材质；现有内墙铺地/墙面沿用官方索引材质；Plaster001 留作后续内墙升级候选。
- 不破坏 `materials/materials_index.json`：新增 3 个窗变体登记进 `project_owned`（vmt/vtf 路径齐全），保持 missing=0；不改既有条目的 VTF 指向以外的结构。

### 5.3 部署与回滚

- 源文件落仓库 `materials/coord2map/`（新增窗变体同目录）；编译前同步复制到游戏 `left4dead2/materials/coord2map/`。
- 对照图用独立地图名（不覆盖正在跑的 city_c1）；旧 VMT/VTF 在工作目录留副本可回滚。
- 素材来源与参数登记：`reports/r565_material_manifest.md`（落地阶段补）。

### 5.4 实拍与验收（阶段二）

- 编译/进图前 `tasklist` 探测 hl2/vbsp/vvis/vrad 占用，空槽再跑；跑游戏带 `-novid`；实拍前读 `console.log` 确认无报错；禁 `setpos`；截图一律经 `tool/capture-game.ps1`。
- 至少 6 张对照：外墙立面近/中/远、内墙、屋面、底商；窗户专项 ≥4 张：近景窗格、街道仰视立面、黄昏亮窗/停电混合、塔顶观景幕墙。
- 逐张读图目检（不只看亮度分）；回报 mat.mjs 五数字前后对照 + gate_full 数字（quality_score / not_met / nav main_ratio / 过曝 / 暗片）。

---

## 6. 来源与授权留痕汇总

### 6.1 文献/规范

- VDC LightmappedGeneric（shader 键值全集）: https://developer.valvesoftware.com/wiki/LightmappedGeneric
- VDC VTF（格式/压缩）: https://developer.valvesoftware.com/wiki/VTF_(Valve_Texture_Format)
- VDC Tga（分辨率/2 的幂）: https://developer.valvesoftware.com/wiki/Tga
- VDC Vtex（可用格式子集）: https://developer.valvesoftware.com/wiki/Vtex_(Source_1)/en
- VDC Dimensions（单位/贴图缩放）: https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)
- VDC $envmap（cubemap 机制）: https://developer.valvesoftware.com/wiki/$envmapfresnel
- VDC $translucent（透明坑）: https://developer.valvesoftware.com/wiki/$translucent
- VDC $bumpmap（法线坑）: https://developer.valvesoftware.com/wiki/$bumpmap
- Glen-Gery 砖尺寸: https://www.glengery.com/brick-sizes
- GSA 砌体标准: https://gsacriteria.tpub.com/mdg/mdg0020.htm
- 上海砌体规程 PDF: https://zjw.sh.gov.cn/shsd/userfiles/120%E7%A0%8C%E4%BD%93%E5%B7%A5%E7%A8%8B%E6%96%BD%E5%B7%A5%E7%A8%8B0.pdf

### 6.2 素材授权

- ambientCG CC0 1.0: https://docs.ambientcg.com/license/ ；站点 https://cc0textures.com
- 本地素材：`assets/r82_cc0/<Set>/`（1K-JPG PBR，Color/NormalDX/NormalGL/Roughness/AO/Displacement）
- 历史管线先例：`tool/make_r82_realistic.py`、`reports/r82_realism_final.md`
- 本轮不复用：游戏目录 `materials/web/`（含 CC BY-SA 4.0 / 维基照片来源，授权状态不齐）

### 6.3 本地证据路径（本轮探测留痕）

- 基线 audit：工作目录 `baseline_mat.json`
- 门禁基线：`../_r564_batch/city_c1/gate_full.json`
- VMF 窗面尺寸/材质面数：工作目录探测脚本 `probe4.py` / `probe6.py` 输出

---

## 7. 未决项与信心指数

| 编号 | 未决项 | 处置 | 信心 |
|---|---|---|---|
| U1 | 生成器逐材质 uvScale 改造（§2.3 目标 scale） | 本轮不动 `city_tower.mjs`；记入后续 city 几何/材质联合改造 | 7/10 |
| U2 | 官方 pak01.vpk 内 VMT/VTF 未逐行解包核对 | 后续需要时用 srctools/VPK 解包抽样 No Mercy 外立面 | 6/10 |
| U3 | Blender 法线烘焙通路 | 本轮先用照片 NormalGL；弱法线材质再评估烘焙 | 7/10 |
| U4 | 本图未布 `env_cubemap` 实体，动态反射不可用 | 本轮反射只走 albedo + phong；后续若做反射先布 cubemap + buildcubemaps | 8/10 |
| U5 | 「1u≈0.75in」与本仓 1u=1in 口径冲突 | 待主代理裁定；本轮按本仓口径 | 7/10 |
| U6 | surfaceprop 名表未对照游戏 `surfaceproperties.txt` 逐字核验 | 落地前在游戏脚本目录核对一遍名称 | 7/10 |

**整体信心**：引擎规范与键值（VDC 直引）8/10；真实尺度换算（美标/中标混合，按常用区间）7/10；贴图密度目标（无 L4D2 官方密度文档，按 Valve 128u 网格惯例推）6/10；材质落地观感需实拍目检后确认。

---

## 8. 三段门禁（学 → 模仿 → 做 → 扩展）与参考板

主代理裁定：材质线按「学 → 模仿 → 做」三段留证据，模仿板过检后才批量上墙/上窗；变体扩展放在基础五组过检之后，且扩展也要先进模仿板。

### 8.1 阶段定义与证据路径

| 阶段 | 动作 | 证据产物 | 门禁 |
|---|---|---|---|
| 学 | 读 VDC/CC0/先例，记录真实尺度与视觉特征（本文件 §1–§5） | 本学习笔记 | 规范键值有直引来源 |
| 模仿 | 每组四联板：真实参考(CC0) \| 新 albedo \| 新法线 \| 游戏内试贴（近景 1.5m + 中景 6m 同光照） | `reports/r565_boards/board_<组>.png`、`board_overview.png` | 主代理目检：近景有可信细节与接缝，中景无卡通感、无明显平铺重复；不过检不改 UV/贴图/亮度/VMT 重比 |
| 做 | 模仿板通过后部署 + MD5 校验 → 由 city 子代理重编 c1 → 同机位前后对比实拍 | `reports/r565_deploy_verify.json`、对照帧、gate_full 复核 | 部署不一致不许开拍；五数字不回退、gate 不回退 |
| 扩展 | 混凝土板幅/色温变体、砖墙变体、抹灰/石材/面砖、金属板、招牌/卷帘门等 | 同四联板 | 基础五组过检后才开工，扩展同样先过板 |

### 8.2 五组参考板关键视觉特征（对标用）

- **砖墙 brick**：错缝红砖、灰缝清晰、砖面色差与风化；近景看缝口与砂浆，中景不能糊成一片红。参考来源 `assets/r82_cc0/Bricks060/Bricks060_1K-JPG_Color.jpg`（CC0 1.0）。
- **预制混凝土板 facade_concrete**：大板缝分格、对拉螺栓孔阵列、上部雨痕与底部返潮；螺栓孔必须小而淡，不能在墙上排成深色点状花脸。参考 `assets/r82_cc0/Concrete034/...Color.jpg`。
- **窗户 window_glass / lit / boarded**：净玻璃 3×2 框格 + 天空反射渐变 + 室内暗块；暖/冷亮窗 6 格中 3 格亮、3 格停电全黑，百叶横条；封板窗碎玻璃裂纹 + 三道斜木板 + 钉点。CC0 集内无窗景实拍，真实窗景参考板待补。
- **底商门面 shopfront**：竖向金属板缝、拉丝金属肌理、底部污渍带；弱高光，避免塑料感。参考 `assets/r82_cc0/Metal032/...Color.jpg`。
- **屋面 roof**：横向波纹钢板、深灰、少量锈斑与积灰；近景波纹连续不断裂。参考 `assets/r82_cc0/CorrugatedSteel009/...Color.jpg`。

### 8.3 已知问题与根因（本轮目检记录）

- **混凝土螺栓孔被 UV 拉大**：试贴帧中 facade_concrete 的螺栓孔在大面上被拉伸成大椭圆斑点。根因是生成器统一发 axis scale 0.25（U1），单张 1024 覆盖世界面积过大；程序化小点被放大成花脸。处置：U1 列入后续生成器逐材质 uvScale 改造；本轮先把孔的半径/对比度在贴图内压小，待试贴图复核。
- **部署漏拷（已修复）**：首版镜像后 `facade_concrete.vmt/.vtf`、`roof.vmt/.vtf` 游戏目录仍是旧文件（repo↔game MD5 DIFF）。已写 `tool/deploy_r565_materials.py`：逐文件 MD5 比对、不一致自动重拷复验，输出 `reports/r565_deploy_verify.json`；重跑后 25 个文件全部 SAME。开拍/编译前必须先跑该校验。

---

## 9. 幕墙玻璃、亮窗亮度复核与第二批材质清单（R565 追加）

### 9.1 可看内外的幕墙玻璃 `coord2map/curtain_glass`

**用途**：7F 空中大堂、8F 观景前厅、天台观景平台的玻璃幕墙；与普通外窗变体（净玻璃/暖光/冷光/封板）分区混用，亮窗占比 15–25%，暖冷各半，封板少量；楼层分区轮换由 city 子代理在 `coord2map.mjs` / `city_tower.mjs` 分配，本线只提供材质与命名。

**Source 2009 可用键（VDC 直引 LightmappedGeneric）**：`$translucent`（部分透明，透明度取 basetexture 的 alpha 通道）、`$alphatest`（二值镂空）、`$nocull`（关背面剔除）、`$envmap`（镜面反射 cubemap）、`$envmaptint`、`$envmapcontrast`、`$envmapmask`、`$phong` 及 exponent/boost/tint/fresnel。

**规范 VMT（已落地 `coord2map/curtain_glass.vmt`）**：

```
"LightmappedGeneric"
{
    "$basetexture" "coord2map/curtain_glass"
    "$bumpmap"     "coord2map/curtain_glass_n"
    "$surfaceprop" "glass"
    "$translucent" "1"
    "$nocull"      "1"
    "$phong"       "1"
    "$phongexponent" "120"
    "$phongboost" "0.25"
    "$phongtint"  "[0.42 0.50 0.58]"
    "$phongfresnelranges" "[0.05 0.2 0.5]"
}
```

**避坑**：
- **不挂 `$envmap`**：本图无 `env_cubemap` 实体、也未跑 `buildcubemaps`；挂 `env_cubemap` 会取空 cubemap，反射发黑（VDC 已记此 bug：缺 cubemap 时法线也不影响 phong 反射）。反射边缘高光靠 phong + fresnel 给；后续若布 cubemap 再开 envmap。
- **alpha 通道**：透明材质 VTF 必须 DXT5（保留 alpha），本线 curtain_glass albedo 已按 DXT5 写盘；主体 alpha≈150/255 半透，框格不透明 255。
- **透明排序坑**：`$translucent` 不参与 VIS 遮挡；NPC 可看穿；多块透明刷同台可能排序闪烁。幕墙尽量用整面大刷、避免叠多层薄透明片。
- **背面漏光**：`$nocull` 双面可见；内侧另需实体墙/楼板封光，避免背面漏光。

### 9.2 亮窗贴图亮度复核（门禁 overexp ≤25%）

门禁口径（`gate.ps1` / `shot_score.py`）：过曝 = 三通道同时 ≥250 的像素占比，单机位上限 25%；诊断口径另报任一通道 ≥250。

- 现行 `window_lit_warm` 亮部 (216,150,72)、`window_lit_cool` 亮部 (116,148,178)：三通道均 <250，不进过曝计数。
- 部分帧实测（48 站，`shot_score_partial.json`）：整组 mean 109.43，暗片 0；三通道≥250 最差 1.02%；任一通道≥250 诊断最差 18.42%（暖光红通道先到顶，画面未白掉）。
- **结论**：当前亮度在安全线内，本轮不压暗。若后续全量重拍出现亮窗帧 all250 >20%，优先把暖光亮部 R 由 216 降到 ~200、G/B 同比例收，再复跑 shot_score。
- 注：UnlitGeneric 不被 lightmap 调制，亮窗亮度直接等于贴图值；不要把 albedo 亮部拉到 250+。

### 9.3 第二批材质清单（基础五组过检后开工，本轮只留规格）

| 计划材质 | 用途 | 关键做法 |
|---|---|---|
| `steel_brushed` | 电梯厅门/轿厢门、金属门框把手 | 拉丝细条纹法线 + 弱 phong；偏冷银灰，`metal` surfaceprop |
| 内墙系列 | 办公白墙 / 隔断 / 吸音板 | Plaster001 白底；低对比肌理；分区材质名 |
| 室内地面系列 | 地毯 / 瓷砖 / 水磨石 | 低饱和；各自法线；接缝按房间尺度 |
| 楼梯/设备层 | 混凝土踏步 / 金属格栅 | 复用 concrete + 金属板；格栅细节进法线 |

> 第二批同样先进模仿四联板，近景 1.5m + 中景 6m 目检过检后再上墙；不在本轮编译/实拍范围内。
