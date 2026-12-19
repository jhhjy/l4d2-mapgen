# R569-city 第四轮深度学习与 F2 开放办公套件落地验收（study4）

- 日期：2026-12-19
- 范围：city 类精修（R564-city）第四轮深度学习 + F2 开放办公套件落地 + 非停靠层楼梯出口可达性修复 + `city_c3` 全链验证
- 产物：`reports/r569_study4_props.json`、`reports/figures/fig13_f2_office_plan.png`、`tool/lib/city_tower.mjs`（F2 cubicle 分支）、`tool/r569_city_study4.py`、`tool/r569_city_study4_figures.py`
- 口径声明：本轮**用户要求**＝继续深度学习、学完再落地、质量优先、全中文注释、默认本机 Windows、重型临时放 D 盘、删除走回收站、本地提交不 push；**主代理裁定**＝下述 F2 套件构成、seed 3004、楼梯出口楼层/梯井分配、探针阈值不改；**子代理建议**＝无（本轮由主代理直接完成）。

---

## 1. 本轮结论摘要

1. 用 `tool/r569_city_study4.py` 从官方 VPK 与 4 张官方 DLC 室内图提取可复核基线：24 个候选办公模型（尺寸、studiohdr.flags、静态可用性）与 4 张官方图的实体/灯光/静态道具密度，落盘 `reports/r569_study4_props.json`。
2. 按官方 `c11m2_offices` 的办公道具构成与照明量级，落地 F2 开放办公套件：32 工位（8 岛×4）、3 间玻璃会议室（8/6/6 人）、2 间主管室、北侧打印/档案服务带、南侧茶水协作区、112u 矿棉板吊顶、28 个嵌入筒灯 + 6 盏局部补光。
3. 落地时 vbsp 报 `phone / trash_can / coffee_maker / microwave` 4 个模型 `must be used on a dynamic entity`，加入 `PHYSICS_ONLY_MODELS` 后编译日志 Error/Warning 清零。
4. **NAV 复核发现重大隐藏缺陷**：非电梯停靠层 F2/F5/F7 核心筒四面封死，楼梯到达平台被锁在核心筒内，外环 NAV 面积为 0；旧探针 P10b 只统计塔心 ±380u 范围，未暴露该问题。修复为 F2 北墙 B 梯、F5 南墙 A 梯、F7 南墙 B 梯各开 56×144u 门洞后，三层外环全部并入主分量（F2 ring 231/231、F5 61/61、F7 76/76 在主分量）。
5. `city_c3` 最终全链验收：BSP 37,480,832B、NAV 8706 areas / 主连通 **98.46%** / parallelLines 0；15 站实拍 15/15 ok；全量门禁 **QUALITY_SCORE 85/100，21 PASS / 0 NOT_MET / 1 UNKNOWN / 1 INFO**；探针 14 PASS / 2 FAIL（P10 设计阈值 100 与实得 85 的既有口径差、P11 电梯实拍仅 1 张）。

---

## 2. 学习基线 A：官方室内图（表 1）

数据源：`reports/r569_study4_props.json` → `official_maps`；提取脚本 `tool/r569_city_study4.py` 只读解析官方 DLC BSP 的实体块与静态道具。

| 官方图 | entities | static props | unique models | prop_physics | prop_door_rotating | func_areaportal | areaportalwindow | light | light_spot | light_environment |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `c11m2_offices` | 1745 | 1018 | 193 | 630 | 58 | 11 | 18 | 18 | 73 | 1 |
| `c8m4_interior` | 1864 | 1012 | 133 | 233 | 49 | 121 | 4 | 28 | 61 | 1 |
| `c11m4_terminal` | 1463 | 888 | 147 | 478 | 31 | 40 | 22 | 6 | 50 | 1 |
| `c8m1_apartment` | 1317 | 692 | 184 | 282 | 30 | 28 | 23 | 17 | 45 | 1 |

**官方办公室关 `c11m2_offices` 静态道具 Top 15（表 1b）：**

| 排名 | 模型 | 数量 |
|---:|---|---:|
| 1 | `models/props/cs_office/shelves_metal.mdl` | 31 |
| 2 | `models/props_interiors/desk_metal.mdl` | 27 |
| 3 | `models/props_interiors/bathroomsink01.mdl` | 23 |
| 4 | `models/props_interiors/side_table_square.mdl` | 22 |
| 5 | `models/props_interiors/file_cabinet1_group.mdl` | 22 |
| 6 | `models/props_interiors/toilet_c.mdl` | 19 |
| 7 | `models/props_interiors/medicinecabinet01_mirror.mdl` | 17 |
| 8 | `models/props_interiors/bookcase_64_96.mdl` | 15 |
| 9 | `models/props_interiors/paper_tray.mdl` | 15 |
| 10 | `models/props_interiors/chairlobby01.mdl` | 14 |
| 11 | `models/props_interiors/desk_motel.mdl` | 12 |
| 12 | `models/props_interiors/lightsconce02.mdl` | 11 |
| 13 | `models/props_interiors/desk_executive.mdl` | 10 |
| 14 | `models/props_interiors/bathtub01.mdl` | 9 |
| 15 | `models/props_interiors/ac_wallunit.mdl` | 8 |

**照明量级观察（表 1c）：**

- `c11m2_offices` 的 `light` 只有 18 个、`light_spot` 73 个，但静态道具 1018 个且 `prop_physics` 630 个：官方办公室是“**少量实体灯 + 大量静态细节道具**”的构成，不是靠铺满点光源提亮。
- `light_spot` 主色高频为 `rgb(176,219,207) bright 450`（10 个）/ `rgb(181,206,215) bright 150`（8 个）/ `rgb(219,204,172) bright 150`（3 个）等：以冷白/中性白为主、局部暖色点缀。
- `c8m4_interior` 与 `c8m1_apartment` 的 `light_spot` 主色为 `rgb(224,211,160) bright 300`（12 个）等偏暖色，说明不同场景可分别用冷白办公光与暖色生活光；F2 采用“开放办公冷白 + 会议室/茶水局部暖光”的混合档位，与官方一致且有层次。

---

## 3. 学习基线 B：24 个候选办公模型（表 2）

数据源：`reports/r569_study4_props.json` → `models`；尺寸为 studiohdr hull 包围盒（Hammer 单位，1u=2.54cm）。
说明：`flags` 为 studiohdr.flags 原始值；`flag_static_ok` 表示是否含 `FLAG_STATIC_PROP(0x10)`；`physics_only_log` 表示是否在脚本维护的静态不可用黑名单（与 `city_tower.mjs` 的 `PHYSICS_ONLY_MODELS` 同口径：`chair_office2`、`computer_monitor_01` 两项命中）。

| # | 角色 | 模型（文件名） | 尺寸 u（X×Y×Z） | 尺寸 m | flags | 静态位 | 黑名单 | 落地用途 |
|---:|---|---|---|---|---:|---|---|---|
| 1 | workstation_desk | `desk_metal.mdl` | 34.0×79.2×33.3 | 0.86×2.01×0.85 | 17 | ✓ | — | 32 工位桌 |
| 2 | workstation_desk_alt | `desk_01.mdl` | 44.7×108.1×36.8 | 1.14×2.75×0.93 | 17 | ✓ | — | 2 间主管室大班台 |
| 3 | desk_chair | `chair_office.mdl` | 30.7×28.7×50.7 | 0.78×0.73×1.29 | 17 | ✓ | — | 工位/会议/主管椅 |
| 4 | desk_chair_alt | `chair_office2.mdl` | 30.1×29.2×44.4 | 0.76×0.74×1.13 | 17 | ✓ | 是 | 未用（备选） |
| 5 | monitor | `computer_monitor_01.mdl` | 13.6×28.2×27.5 | 0.35×0.72×0.70 | 1 | ✗ | 是 | 32 台显示器（prop_physics） |
| 6 | pedestal_cabinet | `file_cabinet_03.mdl` | 25.7×38.7×57.0 | 0.65×0.98×1.45 | 17 | ✓ | — | 主管室文件柜 |
| 7 | group_cabinet | `file_cabinet1_group.mdl` | 28.5×65.9×65.0 | 0.72×1.67×1.65 | 17 | ✓ | — | 北侧三联档案柜 |
| 8 | metal_shelves | `shelves_metal.mdl` | 32.2×68.0×83.3 | 0.82×1.73×2.12 | 17 | ✓ | — | 北侧双货架 |
| 9 | metal_shelves_alt | `shelves_metal1.mdl` | 34.3×66.0×90.5 | 0.87×1.68×2.30 | 17 | ✓ | — | 备选 |
| 10 | printer | `printer.mdl` | 34.8×33.2×22.2 | 0.88×0.84×0.56 | 17 | ✓ | — | 打印台打印机 |
| 11 | paper_tray | `paper_tray.mdl` | 22.0×16.6×9.2 | 0.56×0.42×0.23 | 17 | ✓ | — | 打印台纸盘 |
| 12 | phone | `phone.mdl` | 19.1×15.0×11.8 | 0.49×0.38×0.30 | 17 | ✓ | — | 打印台电话（编译后入 PHYSICS_ONLY_MODELS） |
| 13 | water_cooler | `water_cooler.mdl` | 20.0×16.8×68.2 | 0.51×0.43×1.73 | 17 | ✓ | — | 北侧/茶水区饮水机 |
| 14 | coffee_maker | `coffee_maker.mdl` | 17.9×13.6×21.3 | 0.45×0.35×0.54 | 17 | ✓ | — | 茶水台咖啡机（编译后入 PHYSICS_ONLY_MODELS） |
| 15 | microwave | `microwave.mdl` | 35.1×26.2×20.5 | 0.89×0.67×0.52 | 17 | ✓ | — | 茶水台微波炉（编译后入 PHYSICS_ONLY_MODELS） |
| 16 | mini_fridge | `fridge_mini.mdl` | 22.9×26.1×34.8 | 0.58×0.66×0.88 | 17 | ✓ | — | 茶水区小冰箱 |
| 17 | vending | `vending_machine01.mdl` | 50.0×42.0×86.0 | 1.27×1.07×2.18 | 17 | ✓ | — | 未用（备选） |
| 18 | sofa | `sofa01.mdl` | 43.9×110.1×40.2 | 1.12×2.80×1.02 | 17 | ✓ | — | 茶水协作区沙发 |
| 19 | plant | `mall_big_plant01.mdl` | 72.6×93.3×95.1 | 1.84×2.37×2.42 | 264209 | ✓ | — | 会议室/茶水区绿植 |
| 20 | trash_can | `trash_can.mdl` | 23.9×17.2×24.3 | 0.61×0.44×0.62 | 17 | ✓ | — | 服务带/茶水区垃圾桶（编译后入 PHYSICS_ONLY_MODELS） |
| 21 | recessed_light | `light_inset.mdl` | 15.0×15.0×5.2 | 0.38×0.38×0.13 | 17 | ✓ | — | 28 个嵌入筒灯模型 |
| 22 | exit_sign | `exit_wall.mdl` | 10.7×24.6×16.1 | 0.27×0.62×0.41 | 17 | ✓ | — | 备选 |
| 23 | elevator_buttons | `elevator_buttons.mdl` | 0.6×6.8×23.9 | 0.02×0.17×0.61 | 17 | ✓ | — | 备选 |
| 24 | lobby_desk | `information_desk.mdl` | 246.3×280.5×148.8 | 6.26×7.12×3.78 | 17 | ✓ | — | 未用（备选，尺寸过大） |

**模型使用裁定要点：**

- `flag_static_ok` 只看 flags 会漏掉 `phone/trash_can/coffee_maker/microwave`（flags=17 静态位为真，但 vbsp 实际拒绝），因此**最终以编译日志为准**把 4 个模型加入 `PHYSICS_ONLY_MODELS`，由生成器自动改用 `prop_physics`；`computer_monitor_01`（flags=1 无静态位）则自动走物理实体。
- 工位桌 `desk_metal` 尺寸 79.2×34.0u（2.01m 长、0.86m 深）比现实 1.4m 工位长，但作为 L4D2 官方商城办公模型可接受，32 台铺开后空间密度接近官方 `c11m2_offices` 的 27 张 desk_metal。
- 桌子间距：北工位岛 y=590、南工位岛 y=-590、岛心 x 间距 300u；北 5 组（x=-600,-300,0,300,600），南 3 组（x=-380,-140,100），形成“北侧 20 + 南侧 12”的开放工位带。

---

## 4. F2 开放办公套件设计（图 13）

![F2 开放办公层平面蓝图](figures/fig13_f2_office_plan.png)

图纸：`reports/figures/fig13_f2_office_plan.png`（2376×2376，生成脚本 `tool/r569_city_study4_figures.py`）；坐标全部为塔心相对坐标（u），与 `tool/lib/city_tower.mjs` F2 `cubicle` 分支逐项对应。

**空间构成（表 3）：**

| 分区 | 范围/位置 | 内容 | 对应官方参照 |
|---|---|---|---|
| 核心筒 | x,y∈[-368,368] | F2 无候梯厅；四面 16u 封墙，仅北墙开 B 梯 56×144u 出口（x∈[274,330]） | 本项目结构规则 |
| 北工位带 | y≈590，x=-600..600 | 5 岛×4 工位 = 20 工位；每岛 2×2 桌（79.2×34u），每岛 4 椅 + 4 显示器 | 官方 desk_metal 27 张、shelves_metal 31 个 |
| 南工位带 | y≈-590，x=-380..100 | 3 岛×4 工位 = 12 工位 | 同上 |
| 主管室 N/S | 西侧 x[-784,-506]，y[6,362]/y[-362,-6] | 2 间玻璃隔断室；desk_01 大班台+主管椅+访客椅+file_cabinet_03+绿植+局部灯 | 官方 desk_executive 10 张/desk_motel 12 张 |
| 会议室 N | 东侧 x[506,784]，y[6,362] | 8 人：172×60u 木台面+铝腿+8 椅+绿植+灯 | 官方会议室隔断与会议室密度 |
| 会议室 S | 东侧 x[506,784]，y[-362,-6] | 6 人：146×58u+6 椅+绿植+灯 | 同上 |
| 东南会议室 | x[526,784]，y[-784,-402] | 6 人：150×58u+6 椅+绿植+灯 | 同上 |
| 北侧服务带 | x[-360,128]，y≈370–408 | 三联档案柜、双货架、打印台（打印机/电话/纸盘）、垃圾桶、饮水机、绿植 | 官方 file_cabinet1_group 22 个、paper_tray 15 个 |
| 南侧茶水/协作 | x[210,500]，y[-784,-368] | 茶水台（咖啡机/微波炉/小冰箱）、垃圾桶、饮水机、沙发、木茶几、绿植、局部灯 | 官方茶水/休息区构成 |
| 吊顶与照明 | 全区 z0+112..+120 | 4 块矿棉板吊顶 func_detail（底 `ceil`、顶/侧 NODRAW）；28 个 `light_inset` 筒灯模型 + 6 盏局部 `light`；F2 主灯 z0+100、`240 245 255 270`、dist 860 | 官方少量实体灯+大量静态道具 |

**实现细节（`tool/lib/city_tower.mjs`）：**

- F2 theme 保持 `cubicle`、`rooms=8`，label 改为“2F 开放办公（32 工位 + 3 会议室）”，signature 为 `office-kit:32-desk+3-glass-meeting+2-exec+pantry+112u-ceiling`。
- 玻璃隔断 12u 厚、高 112u，每处门洞净宽 56u，两侧 16×16u 铝门框柱；门洞位置：东/西侧房间组 y=±188 处（56u 宽）、东南会议室西墙 y∈[-618,-562]。
- 桌面道具通过 `pTop` 补偿放置在桌面上；地面道具 `addProp` 原点 z0+1 左右；显示器约 32 台自动转为 `prop_physics`。
- 局部灯色温设计：主管室暖光 2700–3000K、会议室中性 3600K、茶水区暖光 2800K；主灯冷白 6500K 左右，形成办公冷暖层次。

---

## 5. 关键重大缺陷与修复：非停靠层楼梯出口封死

### 5.1 发现过程（主代理裁定）

- F2 套件落地后首次跑 NAV 审计（修前 `city_c3`：areas 8311 / comps 51 / main 98.71%），全局指标看似正常。
- 按塔内精确楼层 audit 发现：**F2 外环 0 area、F5 外环 0 area、F7 外环 0 area**。原因：`CORE_DOOR_FLOORS=Set(["F1","F3","F4","F6","F8"])`，非停靠层核心筒四面墙封死，而剪刀梯 A/B 在 F2/F5/F7 有到达平台，玩家下楼梯后被关在核心筒内，无法进入外环办公区/餐厅/空中大堂；nav 洪水只采样了核心筒内部。
- 旧探针 P10b 因只统计塔心 ±380u 内的核心区 area（F2=20 等）而误判 PASS，不能反映外环可达性——探针口径限制已在本报告与下节明确标注，**不改探针判据**。

### 5.2 排除实验（证据目录 `D:\L4D2_Work\_r569_c3\exp\`）

| 实验 | 改动 | 结果 | 结论 |
|---|---|---|---|
| 1 | F2 吊顶从 112u 抬到 124u | NAV areas 仍 8311，外环仍 0 | 吊顶高度不是原因 |
| 2 | F2 完全去吊顶（`gen_nc`） | BSP 仅减少 73KB，NAV 仍 8311 | 吊顶/道具不是阻挡原因 |
| 3 | F2 整段置空（`gen_empty`） | NAV 仍 8311，外环仍 0 | 是核心筒封墙/可达性问题 |
| 4 | 首版 F5 改走 B 梯（gapX=+302，`gen_fix`） | F5 外环仍 0（B 井 z720..864 被 `breakB=F5→F6` 填实，平台不可站立） | 改为 A 梯南墙 x=-302 |
| 5 | 最终修复（`gen_fix2` → 提升为 `gen`） | F2/F5/F7 外环全部并入主分量 | 验收通过 |

### 5.3 修复代码

在 `tool/lib/city_tower.mjs` 楼层循环非停靠层分支新增：

```js
const STAIR_EXIT_FLOORS = {
  F2: { side: "N", gapX: 302 },   // 北墙 B 梯井 x[130,360]
  F5: { side: "S", gapX: -302 },  // 南墙 A 梯井 x[-360,-130]
  F7: { side: "S", gapX: 302 },   // 南墙 B 梯井 x[130,360]
};
```

每处开 56u 宽、144u 高门洞，其余三面仍封死；`stats.cityTower.stairExits` 记录 `F2/B/N/302、F5/A/S/-302、F7/B/S/302，width=56`。

### 5.4 修前 vs 修复后塔内分层 NAV 审计（表 4）

审计规则（写入证据 JSON `rule` 字段）：区域中心 xy 在塔心 ±784u 内；相对 z（`center.z - gz`，gz=483）位于 `[z0, z0+24)`（地面层）；ring＝中心在核心筒 ±368u 之外；main＝最大连通分量（rank 1）。证据：`nav_floor_audit_pre_stairfix.json`、`nav_floor_audit.json`（均由 `nav_polys.json`/同口径解析最终与修前 NAV 复算）。

| 楼层 | 修前 base areas / main / ring / ring_main | 修复后 base areas / main / ring / ring_main | 说明 |
|---|---|---|---|
| F1 | 107 / 106 / 72 / 71 | 107 / 106 / 72 / 71 | 电梯停靠层，未改 |
| **F2** | **13 / 13 / 0 / 0** | **244 / 244 / 231 / 231** | 北墙 B 梯出口开门，外环恢复 |
| F3 | 66 / 66 / 52 / 52 | 66 / 66 / 52 / 52 | 停靠层，未改 |
| F4 | 91 / 91 / 62 / 62 | 91 / 91 / 62 / 62 | 停靠层，未改 |
| **F5** | **5 / 5 / 0 / 0** | **67 / 67 / 61 / 61** | 南墙 A 梯出口开门，外环恢复 |
| F6 | 112 / 112 / 83 / 83 | 112 / 112 / 83 / 83 | 停靠层，未改 |
| **F7** | **9 / 9 / 0 / 0** | **86 / 86 / 76 / 76** | 南墙 B 梯出口开门，外环恢复 |
| F8 | 103 / 103 / 83 / 83 | 103 / 103 / 83 / 83 | 停靠层，未改 |

> 修复后全域 NAV：areas 由 8311 增至 **8706**，主连通 8204（98.71%）→ 8572（**98.46%**），comps 51→64，outside 107→134；主连通率略降是因为新增 F2/F5/F7 外环同时暴露了更多边缘碎块，但主分量仍 ≥95% 且塔内所有楼层外环全部在主分量内。

---

## 6. `city_c3` 最终全链验收

### 6.1 生成（`D:\L4D2_Work\_r569_c3\gen\`）

- seed 扫描（F2 套件加入后笔刷数上限 8192）：3001=8056、3002=8218、3003=8154、3004=7975、3005=8001 → **主代理裁定 seed 3004**；3002 超标版已归档 `gen_fail_seed3002_brushes\`。
- 生成命令：`node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 3004 --name city_c3 --no-osm --out D:\L4D2_Work\_r569_c3\gen --no-compile --terrain proc --flat-ground --curbs --crosswalks`
- 最终产物：`city_c3.vmf` 13,993,968B；`brushAudit`：solids 7978 / faces 47596 / dupPlanes 0 / boundsOut 0 / maxCoord 5332.41；`cityTower.center` (-3404.409,-3370)、gz=483；`stairExits` 3 处（F2 N 302、F5 S -302、F7 S 302，width 56）。

### 6.2 编译（`tool\build.ps1`，build.json 记录原目录 gen_fix2 即最终 gen 的来源）

| 阶段 | 结果 |
|---|---|
| vbsp | 7s，clusters 3213 / portals 10016，bsp 6,425,700B；日志 Error/Warning 0 |
| vvis | `-fast` 15s，avgVisible 1967 / totalVisible 6,321,120 / visData 2,284,802B；日志 Error 0 |
| vrad | 75s，degenerateFaces 1（存量）、parallelLines 0；日志 Error 0 |
| 最终 BSP | **37,480,832B** |

### 6.3 NAV（`navharness_fix2` → `gen\navgen\city_c3.gen.nav`）

- 生成方式：harness BSP 37,481,692B → 引擎生成 raw NAV 14,669,310B → `r512_nav_patch_bspsize.mjs` 将 header `bsp_size` 由 37,481,692 改为 37,480,832 → 最终 `navgen\city_c3.gen.nav` 14,669,310B。
- `r494_nav_gate.py`：areas **8706** / components **64** / main_share **98.46%**（≥95% PASS）/ outside_main 134；严口径因 comps 64>8 报 FAIL（既有口径，gate 只认 main_share≥95%），证据 `nav_stats.json`。
- 分层审计见表 4；P10b 现有口径仍只覆盖塔心 ±380u 核心区（F1=45…），需配合表 4 一起阅读。

### 6.4 15 站实拍（`D:\L4D2_Work\_r564_batch\city_c3\shots\c3_verify_fix\`）

- 拍摄链路：`tool\lightprobe\mk_chain36.py` 在干净 BSP 注入 15 个 point_viewcontrol+WARM+logic_auto → `gen\city_c3_verify.bsp` 37,484,941B → `r512_nav_patch_bspsize.mjs` 生成 `city_c3_verify.nav` → 临时安装为游戏 `sgmb_city_c3.bsp/.nav` → `tool\lightprobe\r526_shoot36.ps1`（FirstSec=72、StepSec=12、OffsetSec=3、ExpectShots=15）→ 拍完已恢复游戏 maps 为干净最终 BSP+NAV。
- 结果：**15/15 ok，判废 0**；`run_wide.json`：mean 77.7–120.2，整组 mean 98.33（gate 口径），over 最差 5.30%（open 站，≤25% PASS），最暗 ring 站 mean 75.35（≥40 PASS）。

| # | tag | 坐标 | mean | p_dark | p_any250 | 判读 |
|---:|---|---|---:|---:|---:|---|
| 1 | ext_far | (-4564,-3370,555) | 116.7 | 1.4% | 0.6% | 西立面幕墙近景 |
| 2 | west_look_up | (-4830,-3480,576) | 111.7 | 1.4% | 0.2% | 塔冠仰视 |
| 3 | west_up | (-4560,-3460,576) | 118.6 | 0.7% | 0.0% | 窗阵仰视 |
| 4 | sw_corner | (-4750,-4650,816) | 120.2 | 0.5% | 0.7% | 西南角仰视 |
| 5 | south_door | (-3404,-4900,736) | 107.5 | 1.3% | 1.1% | 南立面入口 |
| 6 | synth_far | (900,-690,518) | 108.4 | 2.5% | 6.9% | B20 合成楼立面 |
| 7 | meet_in | (-3980,-2790,981) | 101.6 | 0.7% | 0.0% | F3 会议室 |
| 8 | elev | (-3404,-3170,1707) | 108.6 | 0.1% | 0.0% | F8 候梯厅（原黑帧已结案） |
| 9 | in_ring | (-2924,-3370,1275) | 77.7 | 0.3% | 0.1% | F5 环廊 |
| 10 | office_open | (-4149,-2865,835) | 78.1 | 3.2% | 5.7% | F2 开放办公：32 工位阵列+吊顶格栅+嵌灯 |
| 11 | office_meet | (-2864,-3310,835) | 83.2 | 3.3% | 0.0% | F2 东侧会议室：木桌+8 椅+玻璃隔断 |
| 12 | office_pantry | (-3144,-4080,835) | 105.2 | 0.7% | 0.9% | F2 茶水区：台面/冰箱/饮水机/蓝沙发 |
| 13 | stair_f2 | (-3102,-2910,835) | 87.2 | 8.7% | 0.2% | 北墙 56u 门洞+内部斜梯/平台，左透玻璃见会议桌椅 |
| 14 | stair_f5 | (-3706,-3830,1267) | 90.8 | 11.5% | 0.1% | 南墙 56u 门洞+楼梯井斜板/平台，左环廊大空间 |
| 15 | stair_f7 | (-3102,-3830,1555) | 92.8 | 6.8% | 0.2% | 南墙 56u 门洞见多层楼梯井退台，右环廊混凝土板墙 |

- 目检证据：`D:\L4D2_Work\_r569_c3\preview3\*.jpg`（15 张 960×540 预览）；三张楼梯口图已逐一目检确认“通到井道而非虚空/黑墙”，F2 办公三图确认会议室/茶水/工位阵列真实存在。
- 拍摄事故留档：首次用干净 BSP 直接拍（未注入 pvc 相机链）得到 15 张地面画面，已移入 `bad_capture_fix\` 后按回收站规则清理，不作成果；正确 verify 版成片在 `c3_verify_fix\`。修复前旧 12 站成片在 `c3_verify\`，仅作旧报告证据。

### 6.5 全量门禁（`D:\L4D2_Work\_r569_c3\gate_full.json`）

**QUALITY_SCORE 85/100（nav=25 mat=20 expo=15 door=15 vrad=10 roof=0）；PASS 21 / NOT_MET 0 / UNKNOWN 1 / INFO 1（共 23 项）。**

| 判据 | 状态 | 实测 |
|---|---|---|
| mat.dominant≤45% | PASS | 15.19%（ground_sidewalk_c） |
| mat.top3≤75% | PASS | 44.97% |
| mat.distinct≥18 | PASS | 39 |
| corridor.repeat_adjacent≤30% | PASS | 20.57% / 998 组 |
| corridor.repeat_max_group≤10% | PASS | 0.21% |
| roof.flat_ratio≤5% | UNKNOWN | qprobe 未安装（缺平证，不自称达标） |
| geometry.door_clear≥56±0.5u | PASS | 56.0u（3 门） |
| fog.end≤0.95·farz | PASS | 0.948（6,130/6,469u） |
| fog.end≥0.55·短边 | PASS | 0.575 |
| fog.maxdensity≤0.85 | PASS | 0.85 |
| visual.family_ok≥5 | PASS | 6 类（glass/metal/ground/facade/interior/structure） |
| visual.roof_form | PASS | ridge=2 slope=2 mat=3 |
| visual.facade_coverage | INFO | 97%（34/35 栋） |
| nav.main_ratio≥0.95 | PASS | 8706 areas / 64 comps / 98.46% / outside 134 |
| light.vrad_parallel_warns≤0 | PASS | 0 |
| light.brush_luma | PASS | 零 27.1% / 均亮 114.4 / 12,928 面（纯黑 1,902） |
| gen.brush_planes_unique | PASS | dupPlanes=0 / solids=7978 |
| gen.bbox_in_range | PASS | maxCoord 5,332u / faces 47,596 |
| vbsp.dup_plane+bounds+notloaded | PASS | 0 / 0 / 0 |
| vvis.portal≤32768 | PASS | 10,016（余量 22,752） |
| shot.overexposed≤25% | PASS | worst 5.30% / 15 张 / 整组 mean 98.33 |
| shot.too_dark(mean≥40) | PASS | 暗片 0/15；最暗 mean 75.35 |
| determinism.golden | PASS | 3/3 match |

### 6.6 探针（`probe.json` / `probe.md`）

- **14 PASS / 2 FAIL / 0 UNKNOWN**。
- FAIL 1 **P10**：阈值 `nav≥0.95 / gate=100 / not_met=0`；现状 `nav=0.9846 gate=85 not_met=0`——gate 85<100 的既有设计阈值差，非本轮回归；不擅改判据。
- FAIL 2 **P11**：电梯实拍序列要求 ≥6 张，本轮 15 站仅 1 张（elev）；属 15 站精简站配置，需在后续 216 机位全量拍摄中补齐，不伪称达标。
- **P10b / X3 口径说明**：探针仍只统计塔心 ±380u 核心区样本（F1=45/F2=20/F3=21/F4=38/F5=11/F6=41/F7=18/F8=20），不能反映外环可达性；表 4 的精确楼层审计是必要补充（已保存为独立证据 JSON，探针阈值/代码本轮未改）。

---

## 7. 遗留与下一步

1. **city_c3 收尾**：已同步最终产物到 `D:\L4D2_Work\_r564_batch\city_c3\` 根目录（最终 VMF/BSP/NAV/gate/nav_stats/plan_c3/15 张预览/蓝图），旧 12-18 根文件归档 `_prev_20261218\`；`bad_capture_fix\` 已按回收站规则清理；保留 `exp\`、`gen_fix\`、`gen_fix2\`、`gen_pre_stairfix\`、`navharness*` 作为排除实验证据，后续可按回收站规则清理。
2. **F2 视觉优化（非阻塞）**：office_open 站偏灰暗（mean 78.1）、桌面偏亮（p_any250 5.7%）、stair_f5 略暗（p_dark 11.5%）；下一轮可微调 F2 主灯亮度/角度与局部灯强度，不牺牲门禁指标。
3. **qprobe/roof 平证**：`roof.flat_ratio` 仍 UNKNOWN（qprobe 不在工作盘），需在后续轮次补最小屋顶平证探针或说明口径。
4. **P10 口径与 216 机位**：P10 的 gate=100 设计阈值与当前 85 分差异留待用户/主代理后续统一裁定；216 机位 plan 需按塔心 (-3404.409,-3370,483) 与新增楼梯出口/办公套件机位重算排期，补 P11 电梯实拍序列。
5. **既有现象（非本轮引入）**：closed caption 红字（SPITTER/CHARGER 等）叠字、B20 悬空白片、degenerateFaces 1 存量，维持留档。
6. 本地 git commit（不 push）待执行；提交前做隐私扫描；本轮未推送 GitHub。

---

## 8. 证据路径清单

| 类型 | 路径 |
|---|---|
| 学习数据 | `reports/r569_study4_props.json`、`tool/r569_city_study4.py` |
| 蓝图 | `reports/figures/fig13_f2_office_plan.png`、`tool/r569_city_study4_figures.py` |
| 生成器 | `tool/lib/city_tower.mjs`（F2 cubicle + STAIR_EXIT_FLOORS） |
| 最终 gen | `D:\L4D2_Work\_r569_c3\gen\city_c3.vmf`（13,993,968B）、`city_c3.bsp`（37,480,832B）、`city_c3.gen.stats.json`、`city_c3.build.json`、`city_c3.{vbsp,vvis,vrad}.log` |
| NAV | `gen\navgen\city_c3.gen.nav`（14,669,310B）、`nav_stats.json`、`nav_polys.json`、`nav_floor_audit.json`、`nav_floor_audit_pre_stairfix.json` |
| 实验 | `_r569_c3\exp\`（吊顶/去吊顶/置空）、`gen_fix\`、`gen_fix2\`、`gen_pre_stairfix\`、`gen_fail_seed3002_brushes\`（错误直拍 `bad_capture_fix\` 已送回收站） |
| 实拍 | `D:\L4D2_Work\_r564_batch\city_c3\shots\c3_verify_fix\`（15 PNG + run_wide.json + log）、`_r569_c3\preview3\`（JPG 预览）、`plan_c3.json`（15 站）、`gen\city_c3_verify.bsp/.nav/.sched.json` |
| 门禁/探针 | `gate_full.json`、`gate_stdout.log`、`gate_full_pre_stairfix.json`、`probe.json`、`probe.md` |