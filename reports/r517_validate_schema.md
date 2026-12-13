# R517 Validate 段 Schema 说明（L-4 缺口补位）

生成：2026-12-11（UTC+8）｜类型：L 阶段 L-4 交付物｜状态：**schema 自检全部 PASS**

> 本文件补的是 `r517_learn_pcg_fields.md` §6 第 1 条与 `r517_phase_gate_roadmap.md` §1.2 L-4 留下的空白：Validate 段验收 JSON 的机器可校验结构、失败诊断码、回退点记录。
> 配套文件：
> - `reports\r517_validate_schema.json` —— JSON Schema（draft 2020-12）
> - `reports\r517_validate_example.json` —— 一张真图（all15_island_c1）填好的完整样例
> - `reports\r517_validate_broken.json` —— 故意写坏的负样例
> - `tool\r517_validate_selfcheck.py` —— 自检脚本（`py -3 tool\r517_validate_selfcheck.py`）
>
> 本文件**未改动** `r517_learning_ledger.md`（台账由主控统一追加）。

---

## 1. 结构总览

顶层对象四个键：`schema_version`（固定 `r517-validate/v1`）、`attempt`、`gates[]`、`rollbacks[]`。

### 1.1 `gates[]`（每道闸门一条）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | 枚举 | G-SCALE / G-VEH-LUMP / G-LIGHT / G-WALK / G-DENSITY / G-PATH / G-NAV / G-STRUCT / G-MAT / G-ATM |
| `metric` | string | 被量字段，如 `site.walkable_m2`、`route.diameter_m`、`atmosphere.farz_m` |
| `value` | number 或 null | 实测值；`verdict=unmeasured` 时**必须为 null** |
| `unit` | 枚举 | m2 / m / m2_per_m / ratio / percent / per_1000m2 / count / u / deg / dimensionless |
| `threshold` | object | `basis`（来源指针，必填）+ `min/max/warn_below/warn_above/fail_below/fail_above`；**只允许引用已落盘数字，禁止另造** |
| `verdict` | 枚举 | `pass` / `warn` / `fail` / `unmeasured` |
| `evidence_path` | string | 证据落盘路径（CSV 行 / 报告章节 / 日志），必填，unmeasured 时指向上游未测状态记录 |
| `diagnosis_code` | 枚举（可选） | 八道诊断码之一，见 §4 |
| `nav_required` | bool（可选） | true=只能由编译后 NAV 实测 |

### 1.2 `rollbacks[]`（回退点记录）

| 字段 | 类型 | 说明 |
|---|---|---|
| `attempt_id` | string | 回退重试的新尝试编号 |
| `stage` | 枚举 | Site / Route / Blockout / Art / Validate / Compile / Nav / Smoke / Walk（九步边界，roadmap §3.1、§2.1） |
| `reason_code` | 枚举 | 八道诊断码之一 |
| `seed` | int | 重试种子 |
| `parent_attempt` | string 或 null | 被回退的尝试编号 |

### 1.3 `attempt`

`attempt_id` / `seed` / `parent_attempt` / `stage` / `generated_at`(date-time) / `map_name` 必填；`nav_available`、`vrad_available`、`frames_sampled` 三个布尔是 unmeasured 纪律的上游状态开关。

---

## 2. unmeasured 是一等公民（硬规则，schema 强制）

**三种情况必须判 `unmeasured`，`value` 填 null，禁止填 0、禁止填包络/外接盒估算顶替：**

1. **无 NAV**：`nav_available=false`（未编译、未跑 `nav_generate`，或 NAV 与当前 BSP 差 5.5%–10.5% 的旧构建）——`site.walkable_m2`、`site.nonwalkable_ratio`、`route.diameter_m`、`route.area_per_m`、`nav.connectivity` 全部只能 unmeasured。这是 S14 §5 规则 5 用血换来的纪律：**没有编译就没有 NAV，VMF/BSP 外接盒不能代替可走投影**（S14 §1 口径、§6 反例）。
2. **无 vrad**：`vrad_available=false` 时不得把参数层结论写成画面层 PASS（S15 §0、§9 #1）。
3. **未抽帧**：`frames_sampled=false` 时结构撒点/射线测量（G-STRUCT）与材质板登记（G-MAT）只能 unmeasured。

schema 用两条 `if/then` 强制：

- `verdict=unmeasured` → `value` 必须为 `null`（坏样例里 `value: 0` 被拒，见 §6）；
- `verdict=pass/warn/fail` → `value` 必须是 number（坏样例里字符串 `"49765"` 被拒）。

注意：schema 不替人判断"该不该 unmeasured"，它只保证**填了数就必须有 verdict 对应、未测就不许有数**；该不该 unmeasured 由 `nav_available / vrad_available / frames_sampled` 与 `nav_required` 在登记时核对。

---

## 3. 阈值来源索引（每条都指到已落盘文件与章节，未另造一数）

| 闸门 / metric | 阈值（已落盘） | 一手来源 |
|---|---|---|
| G-WALK `site.walkable_m2` | 官方 Q1–Q3 **11,180–23,904 m²**，中位 18,091；warn <11,000 或 >24,000；**fail >35,000** | `r517_learn_walkable_area.md` §2 分位行（第 81 行）、§7 表（第 183 行）；`r517_learn_pcg_fields.md` §5.9（第 244 行）；数据 `r517_official_walkable_area.csv` |
| G-DENSITY `site.nonwalkable_ratio` | 官方 **0.50–0.70**（中位 0.63）；**fail <0.30 纸板地 / >0.80 墙海**；对应可走密度官方 Q1–Q3 **28.7–47.8%**（中位 36.7%） | `r517_learn_walkable_area.md` §4（第 120–121 行）、§7（第 184 行）；`r517_learn_pcg_fields.md` §5.9（第 245 行） |
| G-PATH `route.diameter_m` | 官方 Q1–Q3 **301–543 m**（中位 426）；健康 300–550；**fail <250 走两步到头 / >650 拉练** | `r517_learn_walkable_area.md` §2（第 81 行）、§7（第 185 行）；`r517_learn_pcg_fields.md` §5.9（第 246 行） |
| G-PATH `route.area_per_m` | 官方 Q1–Q3 **31.6–52.3 m²/m**（中位 43.0）；健康 32–55；**fail >65 开阔无结构 / <25 走廊化** | `r517_learn_walkable_area.md` §4（第 123 行）、§7（第 186 行）；`r517_learn_pcg_fields.md` §5.9（第 247 行） |
| G-NAV `nav.connectivity` | 主连通块 **≥0.95**（官方 23 张 ≥97.9%，最低 c5m1 97.9%） | `r517_phase_gate_roadmap.md` §3.3（第 107 行）、§3.2（第 98 行）；`r517_learn_walkable_area.md` §3（第 111 行）；`r517_learn_pcg_fields.md` §5.9（第 242 行） |
| G-LIGHT `light.key_fill_ratio` | day 中位 **22.95**；**day ≥20 达标，day <12 判没有明暗面**；night **0.19–1.24** | `r517_learn_lighting_atmosphere.md` §3 按档表（第 94 行）、§8（第 196 行）；`r517_learn_pcg_fields.md` §5.10（第 263 行）；数据 `r517_official_light_ratio.csv`（c5m1_waterfront 22.95） |
| G-LIGHT 太阳俯角（子项） | 晴/阴 **−10°~−20°**（中位 −15），硬下限 −30；R>B 暖主光 | `r517_learn_lighting_baseline.md` §2/§3；`r517_learn_pcg_fields.md` §5.9（第 237–238 行） |
| G-ATM `atmosphere.farz_m` | 官方 50.8–132.1，中位 **76.2 m**；验收 **farz ≤140 m**；`fog_end/farz ∈ [0.5,1.0]` | `r517_learn_lighting_atmosphere.md` §3 总表（第 85 行）、§8（第 191 行）；`r517_learn_pcg_fields.md` §5.10（第 258 行） |
| G-ATM `atmosphere.fog_end_m` | 官方 38.1–121.9，中位 **63.5 m**；`fog_start ≤8 m`（官方中位 0.0） | `r517_learn_lighting_atmosphere.md` §3（第 83 行）、§8（第 192–193 行）；`r517_learn_pcg_fields.md` §5.10（第 259–260 行） |
| G-ATM `atmosphere.fog_cover_ratio` | `fog_end/直径 ∈ **[0.08, 0.30]**`（0.08 为官方最小值，0.30 为验收上限；官方 Q3 0.24） | `r517_learn_lighting_atmosphere.md` §3（第 84 行）、§8（第 193 行）；`r517_learn_pcg_fields.md` §5.10（第 260 行） |
| G-ATM `atmosphere.fog_controller_count` | 官方 1–9，中位 2；**≥2；0 只直接拒** | `r517_learn_lighting_atmosphere.md` §3（第 86 行）、§8（第 194 行）；`r517_learn_pcg_fields.md` §5.10（第 261 行） |
| G-STRUCT 净高 / 净宽 / 坡 | 净高 **≥72u**（站高；常规覆盖 119–255u）；净宽 **≥32u**（玩家宽）；坡道 **≤0.7**（≈35°，nav_slope_limit） | `r517_learn_structural_geometry.md` §0（第 5 行）、§D（第 186 行）、§E（第 201 行）；roadmap §2.1 R-5（第 69 行） |
| G-MAT `material.mat_palette_count` | 每章主材质 **≤6 组**；`lightness_level` 1–4 四级明度 | `r517_learn_pcg_fields.md` §5.8（第 224–225 行） |
| 灯密度（参考基线，非硬闸门） | 官方中位 **2.93 / 千 m²**（本机 3.51 唯一达标项，不设 fail 线） | `r517_learn_lighting_atmosphere.md` §3 总表（第 88 行）、§5（第 155 行） |

口径说明：`farz ≤140 m` 是 `r517_learn_pcg_fields.md` §5.10 写的验收上限，不是官方分位（官方上限 132.1）；`fog_cover` 的 0.08 取官方最小值、0.30 取验收上限，两者不是同一统计面。以上均按文件实测值登记，未为凑口径改动。

---

## 4. 八道诊断码表（触发条件 + 最小可复现触发样例 + 处置动作）

### G-WALK —— 可走面积越界
- **触发条件**：`site.walkable_m2` >35,000（fail）或 <11,000 / >24,000（warn）。
- **最小可复现样例**：`highrise_c1` 可走投影 **49,018.813 m²**（`r517_local_walkable_area.csv` 第 2 行；S14 §6 第 157 行），超 35,000 硬上限；本示例 `island_c1` 49,765.756 m² 同类。
- **处置动作**：**回 Site**（重算场地尺度，对应 R-4），不得在 Art 段堆细节掩盖。

### G-DENSITY —— 纸板地 / 墙海
- **触发条件**：非可走占比 <0.30（纸板地，可走密度 >80%）或 >0.80（墙海）。
- **最小可复现样例**：`highrise_c1` 可走密度 **91.8%**、非可走仅 8.2%（`r517_local_walkable_area.csv` 第 2 行 foot_density=0.918；S14 §6）。
- **处置动作**：**回 Blockout**（补实体体量/遮挡/地下层，对应 R-4），让非可走占比回到 0.50–0.70。

### G-PATH —— 直径过短/过长或面积路径比失衡
- **触发条件**：直径 <250 / >650 m；或面积/路径 >65（开阔无结构）/ <25（走廊化）。
- **最小可复现样例（直径）**：旧 `maze_c1` 直径 **221.244 m** <250（`r517_local_walkable_area.csv` 第 4 行；S14 §8 第 197 行）；**最小可复现样例（面积/路径）**：`island_c1` 145.53 m²/m >65（同 CSV 第 3 行，49,765.756 / 341.975）。
- **处置动作**：**回 Route**（重排绕行、分段与 pinch，对应 R-4）。

### G-NAV —— 主连通块不足
- **触发条件**：`nav.connectivity` <0.95（存在游离区域/封闭死房/缺出口）。
- **最小可复现样例**：`metro_c1` 主连通块 **0.862**（394 个区域不在主块，`r517_local_walkable_area.csv` 第 5 行；S14 §3 第 111 行；roadmap §3.3 第 107 行点名它是唯一硬 FAIL）。
- **处置动作**：**回 Blockout**（查 `room_exit_count ≥2`、死胡同 ≤768u、封闭死房，对应 R-5 结构下限），修完走 Compile→Nav 复测，不许用 VMF 估算顶替。

### G-LIGHT —— 主光比/太阳角度不达标
- **触发条件**：day key:fill <12（没有明暗面）；或太阳俯角陡于 −30° / 非暴雨档蓝太阳。
- **最小可复现样例**：`island_c1` 日档 key:fill **11.51**（`r517_local_light_ratio.csv` 第 5 行；S15 §4 第 113 行，本机 day 9/9 全命中）；另 `highrise_c1` 俯角 **−50°**（`r517_learn_lighting_baseline.md` §3 第 57 行）。
- **处置动作**：**回 Art**（重算主光/环境光比与太阳角度，对应 R-2）。

### G-ATM —— 可视距离/雾/雾控器超限
- **触发条件**：farz >140 m；雾覆盖比 >0.30 或 <0.08；雾起点 >8 m；雾控器 0 只。
- **最小可复现样例**：`metro_c1` farz **381.0 m**、雾终 **355.6 m**、雾盖 **0.79**（`r517_local_light_ratio.csv` 第 11 行；S15 §4 第 119 行，本机 12/12 超限）；`maze_c1` 雾控器 **0 只**（同 CSV 第 8 行；S15 §4 第 116 行，0 只直接拒）。
- **处置动作**：**回 Art**（改 `tool\lib\weather.mjs` 的 fog/farz 三件套，对应 R-1；补 ≥2 只雾控器 master/interior，对应 R-3）。

### G-STRUCT —— 结构通行下限不足
- **触发条件**：覆盖段净高 <72u（站不直/蹲不过）；通行净宽 <32u；坡道 >0.7（35°）。
- **最小可复现样例**：官方 `c2m1_highway` 门架/雨棚覆盖段净高 P50=**31.0u**，161/260 样本落 28–34u 簇（`r517_learn_structural_geometry.md` §D 第 186 行）——"有顶 ≠ 可通行"的教训；本机未做撒点采样，示例中按 unmeasured 登记。
- **处置动作**：**回 Blockout**（抬高覆盖段净高、加宽通道、压坡道，对应 R-5），复测走 S11 §A.3 射线法。

### G-MAT —— 材质板超限/明度分级缺失
- **触发条件**：一章主材质 >6 组；或去色后分不出 4 级明度；`lightness_level` 不在 1–4。
- **最小可复现样例**：`r517_texture_audit.md` §4（第 143–149 行）列 GEN 现有 7 个家族（neon 3 / window 1 / metal_rust 3 / signage 1 / fabric 1 / water-ocean 1 / sky-gradient 1），若整章全挂即 7 组 >6；当前未按章登记 mat_palette，示例中按 unmeasured 登记。
- **处置动作**：**回 Art**（收编主材质板到 ≤6 组、补四级明度，对应 Art 段材质板职责）。

---

## 5. 完整样例说明

`reports\r517_validate_example.json` 以真图 `all15_island_c1` 填入：9 条 fail/pass 闸门（G-WALK、G-DENSITY、G-PATH×2、G-NAV、G-LIGHT、G-ATM×3）+ 2 条 unmeasured（G-STRUCT、G-MAT）+ 5 条 rollbacks。字段与 schema 完全对齐，可直接被 `Draft202012Validator` 接受（§6 已验证）。数字全部来自 `r517_local_walkable_area.csv` 第 3 行与 `r517_local_light_ratio.csv` 第 5 行，未编造。

---

## 6. 自检记录（2026-12-11，py -3 3.12.8 / jsonschema 4.26.0）

命令：`py -3 tool\r517_validate_selfcheck.py`，退出码 0。

**[1] `Draft202012Validator.check_schema(schema)` → PASS**（schema 自身合法）。

**[2] 合法样例 `r517_validate_example.json` → PASS**（被接受）。

**[3] 坏样例 `r517_validate_broken.json` → PASS（共拒绝 7 条）**，逐条原文如下：

```
- [gates/0] 'evidence_path' is a required property
- [gates/0/value] '49765' is not of type 'number', 'null'
- [gates/0/value] '49765' is not of type 'number'
- [gates/0/verdict] 'ok' is not one of ['pass', 'warn', 'fail', 'unmeasured']
- [gates/1/value] 0 is not of type 'null'
- [rollbacks/0/reason_code] 'G-XXX' is not one of ['G-WALK', 'G-DENSITY', 'G-PATH', 'G-NAV', 'G-LIGHT', 'G-ATM', 'G-STRUCT', 'G-MAT']
- [rollbacks/0/stage] 'CompileX' is not one of ['Site', 'Route', 'Blockout', 'Art', 'Validate', 'Compile', 'Nav', 'Smoke', 'Walk']
```

覆盖的违规面：① verdict 枚举外取值 `"ok"`；② value 填字符串；③ 缺 evidence_path；④ unmeasured 填 0（纪律违规，被 `if/then` 拦住）；⑤ reason_code 非法；⑥ stage 非法。

---

## 7. 与已有闸门的冲突 / 缺口

1. **G-SCALE 已作废**（S14 §8 第 194 行）：schema 保留其 id 仅作"包围盒有无出界/退化"的工程检查，不参与 PASS/FAIL 汇总，不得再用外接盒判场地大小。
2. **G-VEH-LUMP 未设阈值行**：它沿用实体块口径（`r517_learn_pcg_fields.md` §5.9 第 248 行，六档 NN 6.10–70.36 m），属静态统计闸门，不在八道诊断码内；六档间距阈值待 R 阶段登记后再补进 schema 示例。
3. **G-LIGHT 只登记了 key:fill**：太阳俯角/色温两个子项（`r517_learn_lighting_baseline.md` §2/§3）未在示例成行，待 R-2 重算后补；`shadow_control` pitch 语义未在源码核实（S15 §9 #3），不写死闸门。
4. **G-STRUCT / G-MAT 本机无实测**：示例按 unmeasured 登记，不得据此判 PASS；S11 门洞/楼梯为估算代理（S11 缺口 §3），G-STRUCT 阈值目前只锁净高/净宽/坡三项。
5. **灯密度 2.93/千 m²** 是参考基线（S15 §5 唯一达标项），schema 未给 fail 线，仅在文档列示。
6. **种子存储未裁定**（`r517_learn_pcg_fields.md` §6 第 272 行）：`attempt.seed` 落在 JSON 字段内，是否另置 `.seed.txt` 待用户裁定，schema 不强行规定。
7. **跨档雾色 / 主光色温**（S15 §6 规则 3、4）属 Art 判定项，未进本版 schema 的阈值枚举，留待 Art 段 schema 补。

---

## 8. 信心指数

**8/10。**

可信：schema 通过 `check_schema`，合法样例被接受、坏样例 7 条全拒（§6 实跑记录）；所有阈值数字逐条指到 S14/S15/S11/roadmap 的落盘章节与 CSV 行，未另造；八道诊断码各挂一张真图/一个实测值与明确回退 stage。

扣分：①G-STRUCT/G-MAT 本机无实测，样例只能走 unmeasured，诊断码的触发统计面未在本机复核（−0.8）；②G-VEH-LUMP、G-LIGHT 子项未完整入 schema（−0.6）；③`farz ≤140`、`fog_cover 0.08–0.30` 为验收线与官方分位混用，口径边界待 R 阶段复核（−0.4）；④阈值枚举未覆盖雾色明度、主光 R−B 等 Art 项（−0.2）。
