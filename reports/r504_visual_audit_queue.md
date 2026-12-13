# R504 视觉基线审计 + 地形/氛围/背景/细节队列

审计时间：2026-12-10 22:35
审计对象：现役 20 关 VMF（7 个族，cruise 只有 c2/c3，缺 c1）
方法：直接读 VMF 原始串计数（`"classname" "xxx"`），不依赖任何中间表；数字均可复算。

## 一、实测盘点

| 关卡 | skyname | env_sun | light_environment `_light` | fog | fogend | maxdensity |
|---|---|---|---|---|---|---|
| cruise_r498_c2 | sky_l4d_c1_2_hdr | 0 | 255 242 216 1050 | 148 158 170 | 14000 | 0.7 |
| cruise_r498_c3 | sky_l4d_c1_2_hdr | 0 | 255 242 216 1050 | 148 158 170 | 14000 | 0.7 |
| highrise_r423h_c1 | sky_l4d_predawn02_hdr | 1 | 255 248 232 600 | 124 118 114 | 3800 | 0.95 |
| highrise_r423h_c2 | sky_l4d_predawn02_hdr | 1 | 255 248 232 600 | 124 118 114 | 3800 | 0.95 |
| highrise_r423h_c3 | sky_l4d_predawn02_hdr | 0 | 120 140 205 118 | 124 118 114 | 3800 | 0.95 |
| island_r429i_c1 | sky_l4d_c1_1_hdr | 1 | 255 226 180 420 | 180 190 200 | 7000 | 0.95 |
| island_r429i_c2 | sky_l4d_c1_1_hdr | 1 | 255 226 180 420 | 180 190 200 | 7000 | 0.95 |
| island_r429i_c3 | sky_l4d_c1_1_hdr | 0 | 120 140 205 142 | 180 190 200 | 7000 | 0.95 |
| maze_r392full_c1 | sky_l4d_night02_hdr | 0 | （无 `_light` 键） | 无 | - | - |
| maze_r392full_c2 | sky_l4d_night02_hdr | 0 | （无 `_light` 键） | 无 | - | - |
| maze_r392full_c3 | sky_l4d_night02_hdr | 0 | （无 `_light` 键） | 无 | - | - |
| metro_r426m_c1 | sky_l4d_c1_1_hdr | 1 | 255 248 232 600 | 176 196 214 | 14000 | 1 |
| metro_r426m_c2 | sky_l4d_c1_1_hdr | 1 | 184 179 167 432 | 138 157 176 | 9520 | 1 |
| metro_r426m_c3 | sky_l4d_c4m1_hdr | 1 | 255 168 108 430 | 150 110 100 | 9000 | 1 |
| skyisle_r354full_c1 | sky_garden_day01 | 0 | 255 244 222 1050 | 162 196 230 | 22000 | 0.82 |
| skyisle_r354full_c2 | sky_garden_day01 | 0 | 255 244 222 1050 | 162 196 230 | 22000 | 0.82 |
| skyisle_r354full_c3 | sky_garden_day01 | 0 | 255 244 222 1050 | 162 196 230 | 22000 | 0.82 |
| wheat_r425w_c1 | sky_l4d_c4m4_hdr | 1 | 255 212 160 380 | 150 110 100 | 9000 | 1 |
| wheat_r425w_c2 | sky_l4d_c1_2_hdr | 1 | 255 212 160 380 | 210 190 165 | 14000 | 1 |
| wheat_r425w_c3 | sky_l4d_c1_1_hdr | 1 | 255 212 160 380 | 210 190 165 | 14000 | 1 |

合计：env_sun **10/20**；light_environment 20/20（maze 3 关缺 `_light`/`_ambient` 键）；**sky_camera 0/20**；prop_static 4814 个。

## 二、按收益排序的队列

### V-01（最高）3D 天空盒全线缺失
- 事实：20 关 `sky_camera` 全部为 0。现在只有 6 面 sky 贴图，远处没有实体纵深。
- 后果：海平线、城市天际线、远山全是平面贴图，镜头一抬就"贴纸感"——这正是"背景优化"的根。
- 做法：每族建一个 `sky_camera` + 1/16 比例远景（海岛=远岛/礁石/云墙；高楼=城市剪影；地铁=隧道口天际线；麦田=远丘/风车轮廓；邮轮=远海平线），只放低多边形 brush 与 2~3 个大贴图面。
- 验收：进图抬视角，远景在雾色里分层（近景道具 / 中景建筑 / 远景剪影），且 navgen 不因新增实体超时。

### V-02 补 env_sun（10 关缺失）
- 缺：cruise c2/c3、skyisle 3 关、maze 3 关、highrise c3、island c3。
- **历史坑**：`env_sun` 用默认 sprite 曾让两次 navgen 102 s 超时。必须显式写 `"sprite_name" ""` 或直接不启用 sprite。
- 验收：逆光有方向感（船壳/墙面出现明确暗面），且 navgen 与 V-01 同批验证。

### V-03 maze 三关大气全缺（夜景最需要雾）—— 实体层已落地（R505），视觉验收待户外图
- 事实：3 关无 fog、无 env_sun；`_light`/`_ambient` 其实**存在**（此前"缺失"是块正则被 `editor{}` 嵌套大括号截断所致，已更正）：c1 `150 165 200 260` / `70 80 105 140`，c2 `120 140 160 180`，c3 `140 160 185 160`。
- 已做：`tool/r505_atmos_patch.mjs --preset maze_night` 给三关插入 `env_fog_controller`（fogcolor 60 75 105 / fogcolor2 48 58 84 / start 300 / end 9000 / maxdensity 0.75 / farz 12000），三关重编 + navgen + 19 项体检全 PASS_WITH_WARN（0 硬失败），NAV 连通结构与加雾前完全一致（775/801/657 区、均 1 块 100%）。
- 验收结论：**实体成立、maze 上拍不出**。三关成品 BSP 实体块各含 1 个 `env_fog_controller` 且键齐（vbsp 日志 `max farz ... 12000` 同证）。但 maze 是封闭走廊，出生点水平视线在 fogstart(300) 内即被墙截断，高空俯视又没有几何可挂雾色，两次实拍都只有黑帧（RGB 均值 6.4/6.5/6.7，中性色，不是雾色）。
- 遗留：雾的观感验收挪到有长视线的户外图（island / skyisle）做同参数对照。

### V-04 地形：海岛/邮轮的"海面与岸线"
- island 三关 fogend 只有 7000，海岛应该更通透（12000+），否则远岛全糊；海面反射已有（r497 结论），但岸线缺少浪花/湿沙过渡带。
- 邮轮（cruise）c2/c3 无 env_sun、甲板光比已按 4.2:1 定过版，新增太阳时不能推翻既有配比。
- 验收：海岸线 3 层（湿沙 → 碎浪 → 深水），天际线可见。

### V-05 细节：maze c2/c3 的 prop_static=0
- 事实：maze_c1 prop_static 98 / c2 0（prop_dynamic 126）/ c3 0（98）。c2/c3 全用动态道具，吃性能且阴影不稳。
- 做法：把不动的道具改回 prop_static（保留真正需要动的门/机关）。
- 验收：实体数下降 ≥60%，帧时间不升。

## 三、与 NAV 线的接口

V-01/V-03/V-05 都要动 VMF。**只在实体层改（新增 sky_camera、env_sun、env_fog_controller、替换 prop 类）时，几何 lump 不变，可以直接吃 `-ReuseIfSameGeometry` 复用 NAV（实测 1.6 s、零启动）**；一旦加了 brush（3D 天空盒的远景体块就是 brush），几何就变，必须重跑 navgen 或等 V-01 做完后统一重算一次基线。

建议顺序：先做 V-03（纯实体，零几何风险）→ V-02（纯实体）→ V-01（含 brush，统一重算基线）→ V-04 → V-05。

## 四、附注

- `D:\L4D2_Work\ALL15_gen\island,wheat` 是空目录（0 文件），疑似历史误建，可删。
- cruise 族只有 c2/c3 两关，c1 不在 r498 批次里；若要做完整三关，需先补 c1 生成。
