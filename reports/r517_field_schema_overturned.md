# R517 字段 Schema 推翻表（旧假设 → 新实测 → 依据来源）

口径：一律「实测优先」。凡被 NAV / 实体块 / BSP 实测证伪的旧假设，按本表改写进 `r517_field_schema.json`，旧值不再作为闸门。来源路径相对 `reports\`，数据文件另注绝对盘路径。

---

## 1. 外接盒当场地硬闸门（`site.extent_m`，S14 证伪）

- **旧假设**：`site.extent_m`（BSP/VMF 外接盒）是出图硬闸门，area ≥70,000 m² 且 x≥224m、y≥119m，不达标直接拒绝重采样、不进 blockout（G-SCALE）。
- **新实测（S14）**：外接盒只作背景包络参考（`x-role: background-reference`），不再判「场地够不够大」。官方外接盒中位 119,631 m²，可走投影中位仅 18,091 m²（15.1%）；本机外接盒中位 31,940 m²、可走中位 25,114 m²。盒大≠场地大，外接盒只能查「有无出界/退化」。
- **依据来源**：
  - 新实测：`reports\r517_learn_walkable_area.md` §0、§5 规则1、§8（G-SCALE 口径作废）；数据 `reports\r517_official_walkable_area.csv`、`reports\r517_local_walkable_area.csv`。
  - 旧假设：`reports\r517_learn_level_scale_baseline.md` §5（area≥70,000 硬闸门）、`reports\r517_learn_pcg_prototype.md` C1 / R1。
  - 已登记：`reports\r517_learn_pcg_fields.md` §5.9 `site.extent_m` 行。

## 2. 同章太阳值强制逐图一致（`sky.sun_pitch_deg` / `sky.sun_color`，S15 推翻）

- **旧假设**：同章三关太阳俯角与颜色必须逐项同值，「逐图不同即拒」（原型 C5 章级同值，`check_chapter_sky_consistency` 不等即 FAIL）。
- **新实测（S15）**：官方 c1 5 图 4 种、c2 5 图 1 种、c3 4 图 3 种、c4 5 图 2 种、c5 6 图 2 种，仅 c2 全章同值。改为「同章内 `weather` 档一致，跨档必须在章里有明确变化理由（入夜/暴雨）」，不再强制同色值。
- **依据来源**：
  - 旧假设：`reports\r517_learn_lighting_baseline.md` §6（同章三关必须同值、逐图不同即拒）、`reports\r517_learn_pcg_prototype.md` 补丁 A（C5）。
  - 新实测：`reports\r517_learn_lighting_atmosphere.md` §3、§8、§10 前更正；原始数据 `D:\L4D2_Work\_r517\official_lighting.csv`。
  - 已登记：`reports\r517_learn_pcg_fields.md` §5.9 `sky.sun_pitch_deg` 行、§5.10 末「同时登记一条更正」。

## 3. 车辆密度旧「20–70 m 一辆」（G-VEH-LUMP 作废）

- **旧假设**：按静态道具 lump 统计「约 20–70 m 一辆」，并给单一全局 `vehicle_spacing`。
- **新实测（G-VEH-LUMP）**：作废。官方车辆绝大多数在实体块 `prop_physics`/`prop_dynamic`，只读静态 lump 漏 70% 以上；按实体块重算为分档实体块口径：桥面 6.10 m（排队）、窄街 7.63、镇街 16.99、公路 22.02、街道 24.56 m，跨约 4 倍。必须按地形分档（`vehicle.spacing_by_terrain`），不得给单一全局 `vehicle_spacing`；只报静态 lump 的数字一律无效，平面 NN 与沿路序位分存。
- **依据来源**：
  - 新实测：`reports\r517_learn_vehicle_lump.md` §0、§2、§5（规则1 同时读实体块与静态 lump、规则5 分档不给全局数）。
  - 已登记：`reports\r517_learn_pcg_fields.md` §5.9 `vehicle.spacing_by_terrain` 行。

## 4. 「本机只有官方 27%」外接盒面积比较（S14 作废，与第 1 条同源旧口径）

- **旧假设**：本机外接盒中位 31,940 m² 仅为官方 119,631 m² 的 27%，病在「场地小」，须先把场地放大到 ≥70,000 m² 再谈美术。
- **新实测（S14）**：作废该比较。本机可走中位 25,114 m² 反而是官方 18,091 m² 的 1.39 倍；真病是可走密度 91.5% vs 官方 36.7%（一大块几乎全可走的纸板平地），与面积大小无关。
- **依据来源**：
  - 新实测：`reports\r517_learn_walkable_area.md` §0、§4、§8。
  - 旧结论：`reports\r517_learn_level_scale_baseline.md` §0（文首 S14 更正已标注「27% 不再成立」）。

## 5. 第一版雾参数按「最后一只雾控器生效」（S15 内部更正）

- **旧假设**：取列表最后一只 `env_fog_controller` 当全场雾；第一版雾终 30.5–139.7 m、雾覆盖 0.10/0.13/0.20。
- **新实测（S15）**：作废。官方一张图 2–9 只雾控器按空间切换，须按 master>outdoor>exterior>sky>rooftop>main 优先挑主控；更正后雾终 38.1–121.9 m（中位 63.5）、雾覆盖中位 0.15。
- **依据来源**：`reports\r517_learn_lighting_atmosphere.md` §2（多雾控器挑法口径）、§10 附（本轮对上一版数字的更正）。

---

## 归并理由 + 已知不自然项（位置妥协，待用户裁定）

**为什么只能这么放**：§5.9 缺口表与 §5.10 光照层明文禁止新开 `art.*`/`building.*`/`bridge.*`/`corpus.*`/`weather.*`/`atmosphere.*` 等组名，条目只能塞进原有八组，按依赖就近归属：`site.extent_m`、`site.walkable_m2`、`site.nonwalkable_ratio`、`world_type` 归 site（场地输入与 NAV 面积）；`shoreline.boardwalk` 归 shoreline；`route.diameter_m`、`route.area_per_m` 归 route；`room.room_clear_height`、`nav.connectivity` 归 room；`vehicle.spacing_by_terrain` 归 material_zone（依赖 `zone_kind` 地形档，讲得通）。

**已知不自然项（明确标出，待用户裁定）**：`sky.sun_pitch_deg`、`sky.sun_color`、`weather`、`atmosphere.farz_m`、`atmosphere.fog_start_m`、`atmosphere.fog_end_m`、`atmosphere.fog_controller_count`、`atmosphere.fog_color`、`light.key_fill_ratio` 归入 `material_zone` **是位置妥协，语义上不属于「材质分区」**——它们是光照/大气层参数，只是 Art 段现有两组中 material_zone 已含 `lightness_level` 明度而就近挂靠。是否允许新增独立 `atmosphere`（或 `sky`/`weather`）组，**待用户裁定**；未裁定前维持此归并，不擅自开组。

---

## 校验记录（Draft202012Validator.check_schema）

```
jsonschema 版本: 4.26.0
校验器: Draft202012Validator
Draft202012Validator.check_schema 返回: None （None = 无 SchemaError，通过）
各组字段数: {'site': 11, 'shoreline': 6, 'abutment': 5, 'approach': 5,
             'route': 8, 'room': 7, 'landmark': 5, 'material_zone': 17}
总字段数: 64
```

字段对齐：八组基底 7/5/5/5/6/5/5/6 = 44；§5.9 归并 14 条、§5.10 归并 6 条，合计 64。

## 信心指数

**7.5/10。** 三条必收推翻项（外接盒硬闸门、同章太阳同值、车辆 20–70m）均有实测笔记与可复现脚本/CSV 支撑；扣分点：①§5.9 中 `world_type`、`skybox.*`、`nav.connectivity` 按未展开登记（`x-status: gap`），未补区间；②`approach_slope` 0.04–0.09 仍待实机复测，未写死；③部分提案区间（abut_width、landmark_height 等）未实机/Hammer 标定。
