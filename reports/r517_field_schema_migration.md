# R517 字段 Schema 迁移说明（八组 → 九组，v1）

生成：2026-12-11（UTC+8）｜类型：字段 Schema 改版记录｜Schema 版本：v1

> **计数冲突文首标注（必读）**：裁定1 所称"字段总数仍 64"是**迁移前**计数；裁定4 要求把 1 条 `approach_slope` 拆成 2 条（+1），故迁移后为 **65**。两个裁定在计数上不自洽（裁定1 按 64 表述、裁定4 拆分使总数 +1），本次**按裁定4 执行**并在此显式标注该冲突，未为凑 64 偷偷少拆，也未把根级 `meta.seed` 计入 65（meta 是根级元数据，不属九组字段）。

---

## 1. 迁移前后对照表（组 / 字段数）

| 组 | 迁移前（八组，64） | 迁移后（九组，65） | 变化 |
|---|---|---|---|
| site | 11 | 11 | 不变 |
| shoreline | 6 | 6 | 不变 |
| abutment | 5 | 5 | 不变 |
| approach | 5 | 6 | 旧 `approach_slope` 作废，拆为 `approach_slope_design` + `approach_slope_max`（净 +1） |
| route | 8 | 8 | 不变 |
| room | 7 | 7 | 不变 |
| landmark | 5 | 5 | 不变 |
| material_zone | 17 | 8 | 迁出 9 条至 atmosphere；保留 6 条材质分区本体 + 2 条挂靠项（见 §5） |
| atmosphere | —（无） | 9 | 新设第九组，承接迁出的 9 条 |
| **合计** | **64** | **65** | 裁定4 拆分 +1 |

顶层 properties：迁移前 8 个组，迁移后 **9 个组**（site / shoreline / abutment / approach / route / room / landmark / material_zone / atmosphere），另加根级 `meta`（不计入字段数）。

---

## 2. 9 条搬迁清单（material_zone → atmosphere，裁定1）

以下 9 条**字段名一字未改**（含 `sky.sun_pitch_deg`、`atmosphere.farz_m` 等带点前缀原名），只换父节点，定义原样搬入：

| # | 字段名 | 原登记位置 | 迁入组 |
|---|---|---|---|
| 1 | `weather` | §5.9 / 原 material_zone | atmosphere |
| 2 | `sky.sun_pitch_deg` | §5.9 / 原 material_zone | atmosphere |
| 3 | `sky.sun_color` | §5.9 / 原 material_zone | atmosphere |
| 4 | `atmosphere.farz_m` | §5.10 / 原 material_zone | atmosphere |
| 5 | `atmosphere.fog_start_m` | §5.10 / 原 material_zone | atmosphere |
| 6 | `atmosphere.fog_end_m` | §5.10 / 原 material_zone | atmosphere |
| 7 | `atmosphere.fog_controller_count` | §5.10 / 原 material_zone | atmosphere |
| 8 | `atmosphere.fog_color` | §5.10 / 原 material_zone | atmosphere |
| 9 | `light.key_fill_ratio` | §5.10 / 原 material_zone | atmosphere |

字段表 `r517_learn_pcg_fields.md` 已做外科手术：新增 §5.11 atmosphere 整表搬入这 9 条原文证据，§5.9 / §5.10 原处仅留"已迁至 §5.11"指针，未删任何原文证据（含 `sky.sun_pitch_deg` 行内"同章不强制同值"的 S15 推翻说明，原样保留）。

---

## 3. 裁定3 落实：`meta.seed` 唯一真值

- 根级新增 `meta` 对象，含 `seed`（整数 0–2147483647）与 `description`。
- `meta.seed` 是 **JSON 内唯一真值**；`.seed.txt` 只是人类可读镜像，必须由同一变量写出。
- 两者冲突时**以 JSON 为准**；禁止手改 `.seed.txt` 镜像。
- `meta` 为根级元数据，**不计入九组字段数**。

## 4. 裁定4 落实：`approach_slope` 拆分

- **旧字段 `approach_slope` 作废，已从 approach 组移除**（schema 内不再存在）。
- 不是二选一：0.04 是排水下限、0.09 是结构上限，设计带 = [0.04, 0.09]，生成器目标值 0.06。
- 拆为两条：
  - `approach_slope_design`：设计目标值 0.06（生成器目标）；
  - `approach_slope_max`：结构上限 0.09（图纸 H4 闸门）。
- 来源：裁定4；旧"0.04 与 0.09 两边不一致、待复测"的悬置状态由本次裁定终结。

---

## 5. material_zone 保留项说明（透明披露，待主控复核）

裁定1 列举的迁出 9 条之外，原 material_zone 内还有两条**未列入裁定清单**的登记项，按"不顺手改无关章节"原则**保留原位、未动定义**：

- `skybox.*`：第一批登记的 gap 占位（sun_angles、3D skybox 1/32），未展开、区间待定；
- `vehicle.spacing_by_terrain`：G-VEH-LUMP 实体块口径分档统计，按原归并理由挂靠 material_zone（依赖 `zone_kind` 地形档）。

因此 material_zone 实列 **8 条** = 6 条材质分区本体（`zone_rect`、`zone_kind`、`mat_palette`、`lightness_level`、`neon_materials`、`soundscape_count`）+ 上述 2 条挂靠项。裁定1"只留 6 条"指材质分区本体；这 2 条挂靠项的归属主控可另行裁定，本次未擅自删改或迁移。

---

## 6. 五条推翻表并入（原 `r517_field_schema_overturned.md` 引用）

本次迁移不改写推翻结论，5 条照旧并入 schema 口径，来源见原表：

1. **`site.extent_m`（S14 证伪）**：外接盒不再当"场地够不够大"硬闸门，仅作背景包络参考。
2. **`sky.sun_pitch_deg` / `sky.sun_color`（S15 推翻）**：不再强制同章逐图同值，改为同章 weather 档一致、跨档须有入夜/暴雨明确理由。
3. **`vehicle.spacing_by_terrain`（G-VEH-LUMP 作废）**：作废"20–70m 一辆"单一全局 `vehicle_spacing`，改实体块分档 NN 中位。
4. **"本机仅官方 27%"外接盒比较（S14 作废）**：真病是可走密度纸板地，非面积小。
5. **第一版雾参数"最后一只雾控器生效"（S15 更正）**：改按 master>outdoor>… 优先级挑主控，多雾控器按空间切换。

---

## 7. 校验记录（2026-12-11，py -3 3.12.8 / jsonschema 4.26.0）

**[A] field schema 自检**
- `Draft202012Validator.check_schema(r517_field_schema.json)` → **PASS**（schema 自身合法，无 SchemaError）。
- 构造含 atmosphere 实例（含 `weather`/`sky.*`/`atmosphere.*`/`light.key_fill_ratio` 全套）跑实例校验 → **0 错误**。
- 断言复核：旧 `approach_slope` 不存在；`approach_slope_design`、`approach_slope_max` 存在；`meta.seed` 存在；九组合计 65。

**[B] Validate 段自检（`tool\r517_validate_selfcheck.py`）**
- 命令：`py -3 tool\r517_validate_selfcheck.py`，**退出码 0**。
- [1] Validate 段 schema `check_schema` → PASS；[2] 合法样例 `r517_validate_example.json` → 接受；[3] 坏样例 `r517_validate_broken.json` → **共拒绝 7 条**（与原记录一致，本次未改动 Validate 段文件）。

---

## 8. 信心指数

**7.5/10。** 可信：九组结构、9 条原样搬迁、slope 拆分、meta seed 纪律均按三条裁定落地；check_schema 与实例校验实跑 PASS，Validate 段自检退出码 0、坏样例拒 7 条未变。扣分：①material_zone 内 `skybox.*`、`vehicle.spacing_by_terrain` 两条挂靠项未在裁定清单内，归属待主控复核（−1.0）；②裁定1 的 64 与裁定4 的 65 计数表述不自洽，已按裁定4 执行并标注，最终口径以主控复核为准（−1.0）；③部分提案区间仍未实机/Hammer 标定（−0.5）。


---

## 9. 裁定 A（2026-12-12）：三条挂靠项归位

- `skybox.*`：由 `material_zone` **迁入 `atmosphere`**（语义属天空），保留 `x-status: gap` 与 `x-origin: §5.9`，新增 `x-placement-note: 原挂 material_zone，裁定A 迁入 atmosphere`。
- `vehicle.spacing_by_terrain`：由 `material_zone` **迁入 `landmark`**（属路侧物件节奏，不是材质）；`x-dependency` 仍指 `material_zone.zone_kind、route.segments`（`zone_kind` 未随迁，依赖有效）。
- `material_zone`：回到 **6 条纯材质本体**（`zone_rect`/`zone_kind`/`mat_palette`/`lightness_level`/`neon_materials`/`soundscape_count`）。
- **软边类不独立成字段**（用户 2026-12-12 明确确认）：由 `mat_palette` 软硬档 + `zone_rect` 边界过渡表达，写进组级 description，故字段数仍 **65**、组数仍 **9**。
- 复核结果：组数 9（site 11 / shoreline 6 / abutment 5 / approach 6 / route 8 / room 7 / landmark 6 / material_zone 6 / atmosphere 10），字段合计 **65**，`default` 键 0 个，旧 `approach_slope` 无残留；`CHECK_SCHEMA: PASS`；`tool\r517_validate_selfcheck.py` 退出码 **0**，坏样例仍拒 **7** 条。
