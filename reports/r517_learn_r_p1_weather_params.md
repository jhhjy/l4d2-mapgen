# R517 · R-P1 参数层改造报告（天气 / 光照）

> 批次：R-P1 参数层（2026-12-12）。
> 纪律声明：本轮只改天气/光照参数函数与配置，**未生成 VMF、未编译地图、未动任何 .bsp/.vmf，未触碰 `D:\L4D2_Work\_r511\build_final` 下的地图文件**；只跑参数函数与临时单测。
> 备份：`tool\lib\weather.mjs.bak_r517`（7186 B，改前原文件）、`tool\coord2map.mjs.bak_r517`（597270 B，改前原文件），均已 Test-Path 核对存在后再改。

---

## 1. 改动前后 diff 摘要（带行号，改后行号以当前文件为准）

### 1.1 `tool\lib\weather.mjs`（156 行 → 211 行，未超 400 行）

| 位置（改后） | 改动 | 改前 → 改后 |
|---|---|---|
| L25–33 `TIME_TABLE` | 四档权重重抽，predawn 由 p=0 改为非零 | day 0.70/dusk 0.15/night 0.15/predawn 0 → **day 0.65/dusk 0.14/night 0.11/predawn 0.10**（合计 1.00） |
| L35–65 新增 | 单位常量与短边推导函数 | 新增 `UPM=39.3700787`（L35）、`LEGACY_FARZ_CAP_M`（L39–44）、`deriveFogByShortSide()`（L53–65） |
| L69–77 `TIME_BASE.day` | 日档光照/雾色 | sky `[255,248,232]`→`[255,222,170]`；ambBright `260`→`76`；fog `[176,196,214]`→`[130,117,107]`；sunColor `[255,252,238]`→`[255,222,170]`；skyBright 600 不变；旧 fogStart 900/fogEnd 14000 保留为缺省回退值 |
| L141 `decideWeather` 签名 | 新增可选入参 `shortSideM`（详见 §2） | 旧签名无此项 |
| L157–166 雾/farz 推导 | 派生值走短边，缺省回退旧值 | 旧 `fogEnd=base.fogEnd*mod.fogEnd`、`fogStart=base.fogStart*mod.fogStartMul`；新增 `derived` 分支，farz 派生取 `farzU`，旧分支沿用 `base.fogEnd+1000` |
| L175–181 返回对象 | 派生值不再被旧 u 下限顶高；新增米制字段 | `fogStart/fogEnd` 旧下限 64u/2600u 只在回退分支套用；新增 `fog_start_m`/`fog_end_m`/`farz_m`/`farz` |

未改：dusk/night/predawn 三档 TIME_BASE 本体、`WEATHER_TABLE`、`WEATHER_MOD`、`nightLights()`。night 雾色 `[24,30,46]` 未动（R3 要求）。

### 1.2 `tool\coord2map.mjs`（9989 行 → 9996 行）

| 位置（改后） | 改动 |
|---|---|
| L1300–1310 | 新增短边计算：`_wSpanLatM=(maxLat-minLat)*110540`、`_wSpanLonM=(maxLon-minLon)*111320*cos(纬度)`，`shortSideM=min(...)`，随 `decideWeather` 调用传入（L1309） |
| L1316–1323 农场块 | 删除 `wx.fogStart=3200; wx.fogEnd=14000;` 两行硬覆盖；保留 pitch/fog/sunColor/sunSize 美术微调 |
| L1326–1333 海岛块 | 删除 `wx.fogStart=3000; wx.fogEnd=12000;` 两行硬覆盖；保留 pitch/fog/sunColor/sunSize 美术微调 |
| L5021 | farz 写入由 `String(wx.fogEnd+1000)` 改为 `String(wx.farz)` |

未改：L1225 `_skyWx` 预览调用（不传 shortSideM，走回退）；`coord2map.base.mjs` 为旧备份文件，不在本轮范围，未动。

### 1.3 四组硬数字残留核查（R5e）

改后全文 grep `\b3200\b|\b14000\b|\b12000\b|\b3000\b`：3200/14000/12000 **0 命中**；`3000` 仅 5 处无关用途，逐条列出：

- L5031、L5032、L5113、L5114：雨滴粒子布撒网格循环步长 `_px += 3000 / _py += 3000`（u，粒子分布，非雾/farz）；
- L9181：实体数告警阈值 `entities > 3000`（体检提示，非雾/farz）。

以上均未删除。

---

## 2. 新函数签名声明（签名已变化，显式写出）

```js
// 改前
export function decideWeather({ weather = "auto", time = "auto", seed = null, rng } = {})

// 改后（L141）
export function decideWeather({ weather = "auto", time = "auto", seed = null, rng, shortSideM } = {})
```

- 新增可选入参 `shortSideM`（地图包围盒 X/Y 较小者，米，非有限正数或缺省时按缺省处理）。
- **向后兼容**：不传 `shortSideM` 时 `deriveFogByShortSide` 返回 null（L54），雾/farz 回退 `TIME_BASE` 旧固定值，返回的 `fog_start_m/fog_end_m/farz_m` 为 null，旧字段 `light/ambient/fog/fogStart/fogEnd/pitch/sun*` 全部保留。L1225 预览调用与全部旧调用点无需改动，`node --check` 通过，旧天气测试脚本 `weather-predawn-test.mjs`、`vscript_weather_test.mjs` 解析通过。
- 返回对象新增 4 字段：`fog_start_m`、`fog_end_m`、`farz_m`（米，派生时给出）、`farz`（u，供 L5021 写 VMF）。
- 文件行数：weather.mjs 156→211 行（<400）；coord2map.mjs 9989→9996 行。

**关于"1.6 上限"（R-P1b 2026-12-12 已定稿）**：R1 所述"原有 1.6 上限逻辑"在现有代码中**查无 1.6 常量**（`coord2map` 旧 farz 为 `fogEnd+1000u`，weather.mjs 无 farz 上限）。R-P1b 按用户裁定**取消封顶**：`farz_m = 1.5 × fog_end_m` 一条硬公式，删除 `LEGACY_FARZ_CAP_M` 常量与 `timeId` 入参（`deriveFogByShortSide(shortSideM)`）。15 图实算全部恰为 1.5×，与取消前数值**完全一致**，故 §3/§4 的验收与对照数字不变。

---

## 3. 五条验收（逐条 PASS/FAIL，数字来自实跑）

单测脚本：`tool\_r517_p1_selftest.mjs`；装配脚本：`tool\_r517_p1_build_csv.py`；运行时间 2026-12-12。

| # | 判据 | 实跑结果 | 来源 | 判定 |
|---|---|---|---|---|
| R5a | 全部 15 图 `fog_end_m ≤ 146` | 最大 104.12（highrise/island 系），其余 77.12 / 72.62 / 45.00 | CSV L2–16；selftest C 段 | **PASS** |
| R5b | `farz ≤ 1.5 × fog_end` | 15 行 farz_m 均恰为 fog_end_m×1.5（156.18=104.12×1.5；115.68=77.12×1.5；108.93=72.62×1.5；67.50=45.00×1.5），无超过 | selftest L166 公式；CSV | **PASS** |
| R5c | 日档 `key_fill_ratio ∈ [18,28]` | 15 行均 23.04（key_lum 461.66 / fill_lum 20.04） | selftest C 段；Python 独立复核 461.66/20.04=23.04 | **PASS** |
| R5d | 日档 `sun_r_minus_b ≥ 60` | 15 行均 85（key `255 222 170`，R−B=255−170） | selftest C 段 | **PASS** |
| R5e | 四档（含 predawn）都参与抽签；无雾/farz 硬覆盖残留 | 2000 次自动抽签：day 1276 / dusk 299 / night 216 / predawn 209（predawn 非零）；3200/14000/12000 0 命中，3000 仅无关用途（§1.3） | selftest A 段；grep 全文 | **PASS** |

抽样分位（selftest B 段，参考短边 231.3792m，clear，四档各 200 次）：day/dusk/night/predawn 的 `fog_end_m` P10/P50/P90 均为 104.12（clear 无天气缩放，四档同短边同值）。

---

## 4. 15 图改动前后参数对照

口径说明：**改前**为旧 BSP 实测（`reports\r517_local_light_ratio.csv`，regime 混合 day/dusk）；**改后**为 clear/day 锁定、按各图短边投影（`reports\r517_r_p1_weather_params.csv`）。两列档级不同，仅作数值对照，不作同档优劣结论。短边来源：12 图取 `build_final\<fam>\all15_<fam>_c*.json` 的 `bounds` 换算；maze 三图取 `all15_maze_c*.route.json` 的 `grid.W=3840u`。

| map | 改前 regime | 改前 fog_start_m | 改前 fog_end_m | 改前 farz（u→m） | 改前 fog_color | 改前 key / fill | 改前 kfr / krb | 改后 fog_start_m | 改后 fog_end_m | 改后 farz_m | 改后 fog_color | 改后 key / fill | 改后 kfr / krb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c1m1_highrise | day | 11.43 | 96.52 | 4800u→121.92 | 124 118 114 | 255 248 232 600 / 130 140 155 260 | 8.26 / 23 | 26.03 | 104.12 | 156.18 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m2_highrise | day | 11.43 | 96.52 | 4800u→121.92 | 124 118 114 | 255 248 232 600 / 130 140 155 260 | 8.26 / 23 | 26.03 | 104.12 | 156.18 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m3_highrise | dusk | 11.43 | 96.52 | 4800u→121.92 | 124 118 114 | 120 140 205 118 / 72 84 120 132 | 2.77 / −85 | 26.03 | 104.12 | 156.18 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m1_island | day | 22.86 | 177.80 | 8000u→203.20 | 180 190 200 | 255 226 180 420 / 112 136 164 120 | 11.51 / 75 | 26.03 | 104.12 | 156.18 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m2_island | day | 22.86 | 177.80 | 8000u→203.20 | 180 190 200 | 255 226 180 420 / 112 136 164 120 | 11.51 / 75 | 26.03 | 104.12 | 156.18 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m3_island | dusk | 22.86 | 177.80 | 8000u→203.20 | 180 190 200 | 120 140 205 142 / 72 84 120 158 | 2.79 / −85 | 26.03 | 104.12 | 156.18 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m1_maze | dusk | 无记录 | 无记录 | 无记录 | 无记录 | 150 165 200 260 / 70 80 105 140 | 9.07 / −50 | 11.25 | 45.00 | 67.50 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m2_maze | dusk | 无记录 | 无记录 | 无记录 | 无记录 | 120 140 160 180 / 44 48 58 70 | 26.05 / −40 | 11.25 | 45.00 | 67.50 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m3_maze | dusk | 无记录 | 无记录 | 无记录 | 无记录 | 140 160 185 160 / 44 48 58 80 | 27.51 / −45 | 11.25 | 45.00 | 67.50 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m1_metro | day | 22.86 | 355.60 | 15000u→381.00 | 176 196 214 | 255 248 232 600 / 130 140 155 260 | 8.26 / 23 | 19.28 | 77.12 | 115.68 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m2_metro | dusk | 18.29 | 241.81 | 10520u→267.21 | 138 157 176 | 184 179 167 432 / 146 157 174 291 | 2.01 / 17 | 19.28 | 77.12 | 115.68 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m3_metro | day | 12.70 | 228.60 | 10000u→254.00 | 150 110 100 | 255 168 108 430 / 126 116 138 330 | 3.49 / 147 | 19.28 | 77.12 | 115.68 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m1_wheat | day | 12.70 | 228.60 | 10000u→254.00 | 150 110 100 | 255 212 160 380 / 96 108 132 96 | 18.89 / 95 | 18.16 | 72.62 | 108.93 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m2_wheat | day | 81.28 | 355.60 | 15000u→381.00 | 210 190 165 | 255 212 160 380 / 96 108 132 96 | 18.89 / 95 | 18.16 | 72.62 | 108.93 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |
| c1m3_wheat | day | 81.28 | 355.60 | 15000u→381.00 | 210 190 165 | 255 212 160 380 / 96 108 132 96 | 18.89 / 95 | 18.16 | 72.62 | 108.93 | 130 117 107 | 255 222 170 600 / 130 140 155 76 | 23.04 / 85 |

短边代入值：highrise/island 三图各 231.3792m（bounds ±4557.3u）；metro 171.3792m；wheat 161.3792m；maze 97.5360m（grid.W=3840u）。

---

## 5. 参数口径与官方并排

- 官方日档（`reports\r517_official_light_ratio.csv`，regime=day，共 7 行：c1m1_hotel 9.48/36、c1m2_streets 78.46/87、c5m1_waterfront 22.95/100、c5m2_park 22.95/100、c5m3_cemetery 14.35/100、c5m4_quarter 22.95/100、c5m5_bridge 22.95/100）。官方 CSV 无 Q1/Q3 列，p50 按现有列取中位：**key_fill_p50=22.95（区间 9.48–78.46）、sun_r_minus_b_p50=100（区间 36–100）**，已并排写入 CSV 末两列。
- key_lum/fill_lum 用 `tool\r517_light_ratio.py` 的 vrad LightForString 公式（通道线性化 (c/255)^2.2×255，0.2126R+0.7152G+0.0722B，再乘 intensity/255），selftest 内同式实现，Python 独立复核一致。
- 单位：1 u = 1 inch = 0.0254 m，1 m = 39.3700787 u（与 S15 口径一致，未用 1.905cm）。

---

## 6. S10 原型约束 C1–C5 判定

**未动 S10 约束。** 依据：

- C1（site.extent_m：area≥70000m²、x≥224m、y≥119m）、C2/C3（路线五段与 3 pinch）、C4（地标+遮挡拒绝）定义于 `reports\r517_learn_pcg_prototype.md` §A（L25、L89、L126），本轮改动文件仅 `weather.mjs`/`coord2map.mjs` 的天气光照参数层，未触碰场地面积/尺度阈值与路线/地标采样逻辑。
- C5（章级太阳一致性，补丁 A，L174–199）：本轮未改 `sun_pitch_deg` 章级采样与 `check_chapter_sky_consistency()` 比对逻辑；R3 只调日档 le_light/le_ambient 亮度比与日雾色。
- **R-P1b（2026-12-12）补充**：`coord2map` 两处按图型的日档俯角硬覆盖收进 schema 区间——`farm/day` `-8 → -14`（L1319 附近）、`island/day` `-30 → -18`（L1329 附近），依据 G-LIGHT 官方日档中位 −15 / 最陡 −30，取值均落在 `sky.sun_pitch_deg [-30,-10]` 内。**这是按图型覆盖，不是章级一致性改动**，C5 判定逻辑仍未动；但「同章内 weather 档一致」这一条在 farm/island 两类上仍是"按图型硬订"，属已知例外，记入遗留。
- 本轮无任一 C1–C5 条件被放宽或作废。

---

## 7. 遗留与未决

附：可复跑辅助脚本（临时，未进生成链路）：`tool\_r517_p1_selftest.mjs`（四档抽样 + 15 图日档参数）、`tool\_r517_p1_build_csv.py`（读自测输出装配 CSV 并跑 R5a–R5d）。

1. ~~§2 的 farz"原上限"取值为假设~~ **R-P1b 已取消封顶**：`farz_m = 1.5 × fog_end_m`，`LEGACY_FARZ_CAP_M` 与 `timeId` 入参已删，15 图数值不变。
2. 改后对照表为 clear/day 锁定投影；旧 BSP 含 dusk 档，同档对比需待重新出图后用 `r517_light_ratio.py` 复测。
3. maze 短边取自 route.json grid.W（无 bounds 字段），若后续 maze 生成口径变化需重取。
4. 本轮未编译、未出图，画面层明暗需带 vrad 编译后另行验证。
5. **farm/island 的日档俯角仍按图型硬订**（−14 / −18），与 C5「同章内 weather 档一致」存在已知例外；若要彻底消除，需改为按章取太阳角、图型只作微调。

---

## 8. R-P1b 追加改动（2026-12-12）

| 项 | 改动 | 位置 | 依据 |
|---|---|---|---|
| farz 封顶取消 | 删 `LEGACY_FARZ_CAP_M`（原 L39–44）、`deriveFogByShortSide(shortSideM, timeId)` → `(shortSideM)` | `weather.mjs` L37–46、L147 | 15 行从未触发，硬公式更易解释 |
| 农场日档俯角 | `-8` → `-14` | `coord2map.mjs` L1319 附近 | 官方日档中位 −15；−8 越出 schema 上限 −10 |
| 海岛日档俯角 | `-30` → `-18` | `coord2map.mjs` L1329 附近 | −30 仅雨/阴/夜档允许；clear 日档应处高角段 |
| metro 语料 | `0 图 1 段` → `2 图 3 段` + 注 | `reports\r517_corpus_matrix.csv` metro 行 | 以 `r517_learn_metro_sources.md`（有抽帧）为准，旧值为 S4 重跑未更新 |
| 逐类反例 | 接受现状（maze/highrise 仅全局反例） | `r517_phase_gate_roadmap.md` §1.2b | 挂 L-5「10 条规则逐条指数字与反例」，不回退 L-2 |

---

信心指数：8/10。扣分点：farz 原上限为假设（§2）；改前/改后档级不同不可直接比；画面层未验证。


---

## 9. 档位雾距乘子（R-P1c，2026-12-12）

### 9.1 反解：官方语料按 time-of-day 分组的 fog_end_m

数据源 `reports\r517_official_light_ratio.csv`（24 条官方 BSP 记录，字段 `regime` = 该图时段，`fog_end_m` = 雾终米），脚本 `tool\_r517_p1b_mul.py`：

| 档位 | 样本 n | P50 fog_end_m | 均值 | 乘子（P50 档 / P50 day） | 采用 |
|---|---|---|---|---|---|
| day | **7** | **63.50** | 73.66 | 1.000（基准） | **1.00** |
| dusk | **6** | **57.15** | 69.00 | **0.900** | **0.90（语料反解，≥3 图可用）** |
| night | 11 | 76.20 | 69.73 | 1.200 | **1.00**（本次裁定只授权 predawn/dusk 走语料；1.200 见 §9.4 待决） |
| predawn | **0** | — | — | — | **0.55（回退值，未由语料验证）** |

day 明细（7 图）：c1m1_hotel 114.3 / c1m2_streets 71.1 / c5m1_waterfront 63.5 / c5m2_park 63.5 / c5m3_cemetery 63.5 / c5m4_quarter 63.5 / c5m5_bridge 76.2（米）。
dusk 明细（6 图）：c1m3_mall 50.8 / c1m4_atrium 101.6 / c3m4_plantation 96.5 / c4m1_milltown_a 50.8 / c4m2_sugarmill_a 50.8 / c5m1_waterfront_sndscape 63.5。
night 明细（11 图）：76.2 / 76.2 / 121.9 / 76.2 / 101.6 / 86.4 / 55.9 / 58.4 / 38.1 / 38.1 / 38.1。

**关于裁定第 5 条（偏离 ±0.1 判据）**：官方语料里 **predawn 档 n=0**（24 张没有任何一张被标为破晓），所以不存在"语料反解的 predawn 乘子"，±0.1 判据**本轮无法触发**，只能用回退值 0.55；回退值**未由语料验证**，这是明写的短板。

### 9.2 实现（`tool\lib\weather.mjs`）

- `deriveFogByShortSide(shortSideM)` **保持纯函数、签名不变**，只在内部做 `clamp(0.45×短边, 45, 150)`；档位乘子不进去。
- 乘子在 `decideWeather` 内施加，顺序写死：
  1. `derive` 内 clamp 到 **[45,150]**；
  2. **× 档位系数**（`TIER_FOG_MUL[tPick.id]`）；
  3. **20 m 硬下限**（防破晓把雾压到全黑）；
  4. 再 × 天气修正（`mod.fogEnd` / `mod.fogStartMul`，雨雪会缩雾）；
  5. `farz = 1.5 × 最终 fog_end`（**不是乘前的值**）。
- **一处按验收倒退的口径**：20 m 硬下限**只守雾终**，不守雾起。原因是先对雾起也套 20 m 时，day 档 metro/wheat/maze 的 `fog_start_m` 从 19.28 / 18.16 / 11.25 被顶到 20.00，**day 15 图回归立刻 FAIL**（触发裁定第 3 条）。雾起改为严格 `0.25 × 雾终`，day 档逐位不动。
- **一处行为变更需知**：`farz` 现在跟"最终雾终"走，**会随天气修正缩放**（旧实现里 farz 不随天气变）。例：`rain` 档 day/231m 短边 → 雾终 104.12×0.34≈35.4m、farz≈53.1m（旧为固定 156.18m）。这正是"farz 3.0×雾终"那次硬失败的根治方向，但确属行为变更，若你要 farz 不受天气影响，一行改回。
- 常量位置与来源注释：`weather.mjs` **L63** `TIER_FOG_MUL`（引用点 L163）。

### 9.3 回归与四档对照（实跑）

`node --check tool\lib\weather.mjs` 退出码 **0**；`node tool\_r517_p1_selftest.mjs` 通过。

**day 档 15 图回归：PASS（逐位一致）**。按 map 名对齐比对 `r517_r_p1_weather_params.csv` 的 `fog_start_m / fog_end_m / farz_m / key_fill_ratio / sun_r_minus_b` 五列，**15/15 不一致数 = 0**。`r517_r_p1_weather_params.csv` 文件未做任何改动。

**四档 × shortSideM=231.3792 雾距对照（clear 天气）**：

| 档位 | fog_start_m | fog_end_m | farz_m | farz/雾终 |
|---|---|---|---|---|
| day | 26.03 | 104.12 | 156.18 | 1.500 |
| dusk | 23.43 | 93.71 | 140.56 | 1.500 |
| night | 26.03 | 104.12 | 156.18 | 1.500 |
| predawn | **14.32** | **57.27** | **85.90** | 1.500 |

predawn 实测 **57.27 m**，落在裁定期望的"约 57 m 量级"（104.12×0.55=57.26）内。

### 9.4 待决（未改）

官方 night 档 P50 76.20m / day 63.50m = **1.200**，说明官方夜图雾距比日图更长。本裁定只授权 predawn/dusk 走语料，故 night 按回退值 **1.00**；若同意 night 也用 1.20，改动只有 `TIER_FOG_MUL.night = 1.2` 一行。


### 9.5 三条裁定落地（2026-12-12 晚，质量优先）

**裁定 1｜night = 1.2（采信语料）**：官方 night 档 **n=11**、P50 **76.20 m**，day n=7、P50 63.50 m，比值 **1.200**；night 是四档里样本最厚的一档（比 dusk 的 6 张更可信），按"质量优先"采信语料而非保守压回 1.00。改动 `TIER_FOG_MUL.night = 1.2`（`weather.mjs` L63–68）。
- 实测效果（clear，shortSideM=231.3792）：night 雾终 **104.12 → 124.94 m**、雾起 26.03 → 31.24 m、farz **156.18 → 187.42 m**（`124.944768×1.5=187.417`，四舍五入 187.42；你算的 187.41 是用 124.94 再乘，差 0.01 m 属舍入口径）。
- **风险已登记（写进代码注释同段）**：夜档雾色 `24 30 46` 偏暗，雾距拉长到 124.94 m 后，远景有可能被压成纯黑。**T 阶段必须加一个夜景机位专测**；若确认过暗，**只调雾色亮度，不许回退乘子**。

**裁定 2｜farz 继续随天气缩放**：保持 `farz = 1.5 × 最终雾终`。理由（用户口径）：1.5 是**覆盖比**不是绝对距离，是唯一能保证"任何天气、任何短边下几何体在裁剪面前已完全没入雾里"的写法；旧的 3.0× 属过度预留，会把雨天远处几何白算一遍。实测 rain + day + 231m：雾终 35.40 m、farz 53.10 m（仍 1.5×），够用。**本条不改回。**

**裁定 3｜20 m 硬下限只守雾终、雾起严格 0.25×雾终（批准）**：用户确认雾起低于 20 m 不会导致全黑，maze 的 11.25 m 是"迷宫贴地雾"，符合主题；我这个偏离比字面口径更正确，已保留并写进 §9.2。

**回归（改 night 后复跑）**：`node --check tool\lib\weather.mjs` 退出码 **0**；selftest A/B/B2/C/D 全过；按图名比对 CSV 五列 **15/15 不一致 0，REGRESSION PASS**；`r517_r_p1_weather_params.csv` 未改动（day 档不受影响，night 改动只作用于 night 档）。

**四档表（night 单列，clear，shortSideM=231.3792）**：

| 档位 | n（官方语料） | 语料 P50 | 乘子 | fog_start_m | fog_end_m | farz_m |
|---|---|---|---|---|---|---|
| day | 7 | 63.50 | 1.00 | 26.03 | 104.12 | 156.18 |
| dusk | 6 | 57.15 | 0.90 | 23.43 | 93.71 | 140.56 |
| **night** | **11** | **76.20** | **1.20** | **31.24** | **124.94** | **187.42** |
| predawn | 0（无语料） | — | 0.55（回退，未验证） | 14.32 | 57.27 | 85.90 |
