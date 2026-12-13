# R494 二级路线拓扑深读报告（2026-12-10）

## 0. 口径与边界声明

- 本轮只读视频画面与本地流水线产物：未开浏览器、未请求登录、未碰地图生成器与游戏、未重新下载视频。
- 判读方法：已下载 mp4 用流水线按 2 秒间隔全量抽帧，自动指标（cut_count 场景切换点、lum_curve8 亮度曲线、motion_mean）定位候选节点；每条片只挑节点窗口重建拼图人工判读，不逐帧全看。
- 证据计数（本轮流水线密帧片）：

| BV | 地图变体 | 全量抽帧 | 人工判读拼图 |
|---|---|---|---|
| BV1Gx411z71H | 刺骨寒溪官方 | 336 帧 | 9 张 |
| BV1kZ4y1B7dd | 寒溪无伤单通 | 336 帧 | 6 张 |
| BV16t4y1F7M5 | 寒溪暴雨残酷溪流 mod | 209 帧 | 5 张 |
| BV1BV411k7SC | 寒溪纪念大桥 mod | 340 帧 | 6 张 |
| BV1AN8J6iEVs | 寒溪松木之河短版 | 93 帧 | 3 张 |

- 另 2 条（BV1C84y1Z7Qc 教区官方、BV1cU7u6VEpt MTL 三方）来自一级台账的播放器定点解码记录，本轮未重新抽帧，节点结论沿用台账。
- 视频画面无法测量真实单位高度与面积，所有 dz、面积、间距数值均为区间估计；判不出的字段一律写「未判定」，不做猜测。
- 一个 BV 只处理一次；本轮未对剩余已下载片重复抽帧判读。

## 1. 按地图类型分组的拓扑统计

样本合计 7 条（流水线密帧 5 条 + 播放器解码迁移 2 条）。

| 类型 | 条数 | 代表地图 | 节点数（合计 / 均值） | 分叉（支线） | 回环 | 单向门 | 升降点次数 |
|---|---|---|---|---|---|---|---|
| 城市街道 | 2 | 教区 Parish 官方；MTL Gone To Hell 三方 | 23 / 32（合计 55，均值 27.5） | 3（教区 2、MTL 1） | 未见 | 2（教区防爆门、MTL 隧道口） | 6（各 3） |
| 郊野 | 4 | 寒溪官方及三个变体 | 12 / 7 / 7 / 6（合计 32，均值 8.0） | 未判定 | 未见 | 未判定 | 3（楼梯/爬梯段） |
| 室内窄空间 | 1 | 寒溪暴雨残酷溪流 mod | 8 | 未判定 | 未见 | 未判定 | 2（室内爬梯、燃烧爬梯） |
| 地下地铁 | 0 | 无独立样本；MTL 一条内含地铁站台+轨道隧道段 | — | — | — | — | — |
| 高楼 | 0 | 缺样本 | — | — | — | — | — |
| 海港船舶 | 0 | 缺样本 | — | — | — | — | — |

补充观察：
- 回环：7 条样本的视频动线均未走回已通过节点，未见强制回环；未见闭合环路。
- 单向门：仅 2 条城市样本记录到明确单向锁闭（金属防爆门、隧道口）；郊野/室内样本窗口内未判定。
- 垂直：样本内可见高差点每 leg 1–3 处；具体 dz 全部未判定（视频画面无法量高度，需工程内实测）。
- 节点密度：城市战役级长图 23–32 节点；郊野单 leg 6–12 节点。

## 2. 可复用手法（手法 → 可测参数 → 生成器字段建议）

1. 出生 30 秒内给出可见出口与远端光锚点
   - 可测参数：spawn_exit_present=真；首锚点距离 200–600 单位；出生 FOV 60°
   - 生成器字段：spawn_exit_present / first_anchor_units / spawn_view_fov_deg
2. 带宽交替：窄巷—主路—开阔场，同带宽连段 ≤2
   - 可测参数：窄巷宽 64–96、主路 128、开阔场 ≥320；corridor_class 序列
   - 生成器字段：corridor_class / same_class_max_runs / alley_width / arena_width_min
3. 咽喉出口前 128 单位内必须有光或出口实体
   - 可测参数：拐角 LOS ≥128 单位，射线校验；exit_light_required
   - 生成器字段：corner_line_of_sight_units_min / exit_light_required
4. 每段 1–2 处高差，高差不堆叠
   - 可测参数：vertical_step_per_segment 1–2；max_climb_per_leg
   - 生成器字段：vertical_step_per_segment / max_climb_per_leg / stair_module
5. 场地面积 ≥ 走廊截面 4 倍，经咽喉接驳
   - 可测参数：horde_arena_min_area；arena_connects_via_choke=真
   - 生成器字段：horde_arena_min_area / arena_to_path_length_ratio
6. 掩体两侧交替、间距 200–400 单位，且不被二次过滤删除
   - 可测参数：cover_spacing_units；cover_alternation_side；落图前后计数比对
   - 生成器字段：cover_spacing_units / cover_alternation_side / cover_types / targetname_exempt_from_filter
7. 支线 ≤ 主线段 30%，末端放补给
   - 可测参数：side_path_max_ratio=0.3；dead_end_max_units；side_end_has_supply
   - 生成器字段：side_path_max_ratio / dead_end_max_units / side_end_has_supply
8. 终局 = 爬升通道 + 带标记开阔落点 + 载具后期到达
   - 可测参数：finale_pad_min_size；finale_marker_prop；rescue_arrival_delay；finale_approach_length
   - 生成器字段：finale_pad_min_size / finale_marker_prop / finale_approach_length
9. 暗段分配手电或局部光，暗段长度设上限
   - 可测参数：dark_segment_max_length；ambient_floor_light_min；flashlight_required_in_dark
   - 生成器字段：dark_segment_max_length / ambient_floor_light_min / flashlight_required_in_dark
10. 沿主线远端布置高轮廓地标，可回望定位
    - 可测参数：landmark_interval_units；landmark_in_view_fraction
    - 生成器字段：landmark_interval_units / landmark_in_view_fraction
11. 室内到室外的转换用涵洞/门做光线突变提示
    - 可测参数：dark_to_bright_transition_present；transition_node_kind=门/涵洞
    - 生成器字段：dark_to_bright_transition / transition_node_kind
12. 短章节保持最小起手链：室内门—暗巷—涵洞—公路
    - 可测参数：opening_chain_nodes；min_leg_length
    - 生成器字段：opening_chain_nodes / min_leg_length

## 3. 五项拓扑参数建议区间（附样本量与置信说明）

| 参数 | 本轮实测观察 | 建议区间 | 样本量 | 备注 |
|---|---|---|---|---|
| 单关长度 | 流水线片 187.4–680.6s；迁移样本 1081s、2286s | 单 leg 180–700s；整战役 10–40 分钟 | n=7（密帧 5 + 迁移 2） | 样本偏小，长战役仅 2 条；短版 187s 只覆盖前段 |
| 分叉数 | 记录到支线的仅 3 条，支线为短补给/抄近路 | 每主线段 0–1 条支线；支线长度 ≤ 主线段 30% | n=7（4 条未判定） | 未见长分支链 |
| 回环节奏 | 7 条均未见强制回环，动线单向推进 | 默认不设强制回环；仅允许补给折返 | n=7 | 样本无反例，但不代表长战役不需要 |
| 垂直落差 | 可见高差点每 leg 1–3 处；dz 均未判定 | 每 leg 1–2 处高差，单处不堆叠；具体 dz 待工程内实测 | n=7（dz 全缺） | 视频画面无法量高度，建议在生成器内按楼梯/爬梯模块复核 |
| choke 间距 | 观察区间 40–120m（区间估计） | 主线 60–120m；室内窄空间段可压到 40–100m | n=7 | 为画面区间估计，非实测单位距离 |

## 4. 样本缺口与下一批安排

- 缺类型：地下地铁（无独立样本，仅 MTL 内含一段站台/隧道）、高楼、海港船舶。当前郊野样本占比偏高（4/7），城市街道 2 条。
- 已下载但本轮未深读的复用候选 8 条（同为寒溪族，留待后续批次，避免同图重复判读浪费算力）：BV19zNT6tEPo、BV1JQ4y1o7A3、BV1mE411576h、BV1MTCAz7Eyt、BV1MYPtefE7N、BV1FAYbzSEdV、BV1B441157Yo、BV19T421Y7ZG。
- 台账当前 frames_ok 且 mp4 存在的片子以寒溪族为主；等抽帧线新增其他地图下载完成后，再按本报告同口径补城市/地下/高楼/海港样本，凑到 30–40 条。
- 记录明细见同目录 bili_tier2.jsonl（每条含 bv/map/type/duration_s/nodes/branches/loops/oneway_doors/breaks/vertical/choke_interval_m/methods/confidence/evidence）。
