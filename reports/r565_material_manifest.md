# R565 材质写实化落地清单（manifest）

> 配套学习笔记：`reports/r564_material_realism_study.md`（含 §8 三段门禁、§9 幕墙玻璃与亮窗亮度）。
> 口径：repo↔游戏镜像逐文件 MD5 校验；素材仅用 CC0 1.0 与程序化绘制，未引入无授权素材。

## 1. 材质清单与参数（R565-HQ 版）

> HQ 版由主代理在 `tool/make_r565_materials_hq.py` 程序化生成（seed 20261218，1024²，albedo sRGB / 法线切线空间 DirectX 风格 G 向下）；
> 本线负责 PNG→VTF/VMT 入库：`tool/hq_r565_to_vtf.py`（DXT1 albedo / DXT5 法线，mip 链、sRGB）。

| 材质 | 来源 | 尺寸/格式 | 法线 | shader | surfaceprop | 高光 / 备注 |
|---|---|---|---|---|---|---|
| `coord2map/brick` | 程序化 HQ（错缝砖 + 灰浆 + 缺角 + 风化） | 1024² albedo DXT1 | DXT5 | LightmappedGeneric | brick | 哑光 phong exp8/boost0.08；`$ssbump 1` |
| `coord2map/facade_concrete` | 程序化 HQ（4×4 预制板 + 对拉孔 + 羽化雨痕 + 返潮） | 1024² DXT1 | DXT5 | LightmappedGeneric | concrete | 哑光 phong exp10/boost0.08；`$ssbump 1` |
| `coord2map/roof` | 程序化 HQ（立缝金属板 + 带颗粒锈 + 冲刷痕） | 1024² DXT1 | DXT5 | LightmappedGeneric | metal | phong exp18/boost0.15；`$envmap env_cubemap` |
| `coord2map/shopfront` | 程序化 HQ（竖向板缝 + 拉丝 + 底部积灰 + 锈点） | 1024² DXT1 | DXT5 | LightmappedGeneric | metal | phong exp18/boost0.15；`$envmap env_cubemap` |
| `coord2map/window_glass` | 程序化 HQ（铝框 + 框内凹槽 + 顶亮底暗渐变 + 沿框污渍） | 1024² DXT1 | DXT5 | LightmappedGeneric | glass | phong exp160/boost0.28/tint[0.40 0.48 0.58] |
| `coord2map/window_lit_warm` | 沿用旧版程序化 | 1024² DXT1 | 无 | UnlitGeneric | glass | 暖光 (216,150,72)；6 格 3 亮 3 暗 + 百叶 |
| `coord2map/window_lit_cool` | 沿用旧版程序化 | 1024² DXT1 | 无 | UnlitGeneric | glass | 冷光 (116,148,178)；6 格 3 亮 3 暗 + 百叶 |
| `coord2map/window_boarded` | 沿用旧版程序化 | 1024² DXT1 | DXT5 | LightmappedGeneric | wood | 碎玻璃裂纹 + 三道斜木板 + 钉点 |
| `coord2map/curtain_glass` | 程序化 HQ（幕墙分格 + 竖梃 + 弱反射） | 1024² DXT1 | DXT5 | LightmappedGeneric | glass | `$translucent 1`+`$nocull 1`；`$envmapcontrast 0.4`；phong exp120/boost0.25 |

- 生成脚本：`tool/make_r565_materials_hq.py`（主代理版，全中文注释）；入库脚本：`tool/hq_r565_to_vtf.py`。
- 部署/校验脚本：`tool/deploy_r565_materials.py`（MD5 比对 + 不一致自动重拷复验，任一 DIFF 退出码 1）；校验清单 `reports/r565_deploy_verify.json`（25 文件全部 SAME）。
- 索引：`materials/materials_index.json` 的 `project_owned` 白名单已登记 10 项（含 metro_tactile_yellow），curtain_glass 已入列。
- 旧材质备份：`D:\L4D2_Work\_r565_mat\backup_old\`（覆盖前的旧 vmt/vtf 副本，可回滚）。
- 三变体保留理由：lit_warm/lit_cool 为半亮半暗的自发光状态窗，运行时亮度由亮格颜色决定、不由 albedo 跨度；boarded 为木封板+碎玻璃叠加，span 47 达标。本轮不重绘，city 精修阶段若实拍偏暗再返工。

## 1b. 外观量化门禁（PIL 灰度累积分位，HQ 实测）

口径：`Image.convert("L")` + histogram 累积分位；P50 中位明度区间 + P5–P95 跨度下限。明细 `reports/r565_hq_appearance.json`。

| 材质 | 均值 | P5 | P50 | P95 | 跨度 | P50 区间 | 跨度门槛 | 判定 |
|---|---|---|---|---|---|---|---|---|
| brick | 121.1 | 75 | 119 | 170 | 95 | [110,140] | ≥55 | PASS |
| facade_concrete | 145.6 | 107 | 146 | 186 | 79 | [140,165] | ≥50 | PASS |
| roof | 83.8 | 59 | 85 | 107 | 48 | [70,95] | ≥45 | PASS |
| shopfront | 76.1 | 45 | 77 | 99 | 54 | [60,85] | ≥35 | PASS |
| window_glass | 96.5 | 59 | 85 | 159 | 100 | [55,95] | ≥50 | PASS |
| curtain_glass | 99.4 | 60 | 85 | 159 | 99 | [55,95] | ≥33 | PASS |

> 每张 albedo 必含：① 尺度正确的构造线（砖缝/板缝/立缝/框料按真实毫米折算到 UV）；② 微观颗粒（多八度噪声，近景 1.5m 可见砂粒/粗糙）；③ 方向不均匀性（色差/雨痕/锈渍/泛碱，符合重力方向）。
> 残留观察项：窗/幕墙格内仍可见少量暗块，待游戏内试贴近景复核是否需再清。

## 2. 五数字审计对照（mat.mjs audit，同 VMF 口径）

| 指标 | 基线 c1 | 本轮 r565 VMF | 判定 |
|---|---|---|---|
| distinct（材质种数） | 23 | 26 | +3 窗变体，无异常 |
| dominant（最大面占比） | 15.83% | 15.83% | 持平（nature/ground_grass02） |
| top3 占比 | 46.92% | 46.92% | 持平 |
| repeat_adjacent 占比 | 21.32% | 21.32% | 持平 |
| repeat_adjacent 组 | 981 | 981 | 持平 |
| missing（缺材质） | 0 | 0 | PASS |

> 说明：本轮 VMF 由 c1 几何复制 + 窗面确定性哈希轮换（58.9% 净玻璃 / 17.1% 暖光 / 13.8% 冷光 / 10.1% 封板）；几何未改，nav 复用 c1。

## 3. 门禁复核（gate）

| 项 | 基线 c1 gate_full | 本轮 r565 静态 gate | 备注 |
|---|---|---|---|
| quality_score | 100 | 85（expo 未实测按 0 计） | 全量实拍后复算 |
| not_met | 0 | 0 | 无否决项 |
| nav main_ratio | 0.9876 | 0.9873（PASS，阈值 ≥0.95） | 几何未变，复用 nav |
| qprobe 材质交叉核对 | PASS | PASS | 见静态 gate_static.json |
| 屋面近可走面 | 0% | 0% | PASS |
| 过曝 worst | 16.18%（216 帧） | 未实测（UNKNOWN） | 待试贴/全量实拍 |
| 暗片 | 0/216 | 未实测（UNKNOWN） | 部分 48 帧暗片 0 |

部分帧亮度（48 站，`shot_score_partial.json`）：整组 mean 109.43（基线 110.36）；三通道≥250 最差 1.02%；任一通道≥250 诊断最差 18.42%（暖光红通道）。

## 4. 对照板证据

- 分组板（HQ 刷新）：`reports/r565_boards/board_brick.png`、`board_facade_concrete.png`、`board_window.png`、`board_shopfront.png`、`board_roof.png`
- 总览：`reports/r565_boards/board_overview.png`
- 新旧联系表（左=HQ 新版，右=旧版）：`D:\L4D2_Work\_r565_mat\boards\contact_1.png`（砖/混凝土/屋面）、`contact_2.png`（底商/窗/幕墙）
- 四联第 4 格「游戏内试贴」待最小试贴测试图拍完回填；未回填前不作为过检证据。试贴近景 1.5m + 中景 6m 各一组，槽位由 city 子代理统一持有。

## 5. 来源与授权

- ambientCG CC0 1.0：https://docs.ambientcg.com/license/ ；本地 `assets/r82_cc0/<Set>/`。
- 引擎规范：VDC LightmappedGeneric / VTF / $translucent / $envmap 页（链接见学习笔记 §6.1）。
- 未使用：游戏目录 `materials/web/`（授权不齐）；无第三方模型/贴图打包进交付。

## 6. 未决项（继承学习笔记 U1–U6）

- U1 生成器逐材质 uvScale 改造（混凝土螺栓孔被拉伸的根因）；U2 官方 pak01 解包抽样；U3 Blender 法线烘焙；U4 布 env_cubemap + buildcubemaps 后开反射；U5 单位口径待主代理裁定；U6 surfaceprop 名表对照游戏脚本核验。
- 第二批材质（steel_brushed / 内墙 / 室内地面 / 楼梯设备层）规格见学习笔记 §9.3，基础五组过检后开工。

## 7. 信心指数

- 部署镜像一致性：9/10（MD5 实算 25/25 SAME；漏拷根因待后续观察是否复发）。
- 材质规范键值：8/10（VDC 直引；L4D2 分支个别键未在官方包内逐字复核）。
- 落地观感：6/10（离线 albedo/法线已目检；游戏内近/中景试贴尚未拍，混凝土孔位大小待复核）。
