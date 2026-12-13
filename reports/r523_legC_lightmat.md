# r523_legC_lightmat —— 光测试场 r523_light 三件 P0 离线补丁报告

- 腿号：legC_lightmat（UV 显式 scale / 局部光源 / 天花档 / camDoor 重定 / 脏污叠加）
- 模式：纯文本级离线改写，**未起 left4dead2、未跑 vbsp/vvis/vrad、未改原文件**
- 生成：`tool/r523_legH_build.py`（dry-run 默认，`--apply` 落盘）
- 日期：2026-12-13

## 0 · 基准指纹（只读，未动）

| 项 | 值 |
|---|---|
| 路径 | `D:\L4D2_Work\_r517\light_test\r523_light.vmf` |
| 字节 | 79,558 B（与任务基准一致） |
| mtime | 2026-12-13 18:13:36 |
| SHA256 | `B904E03005C16DD17876307FB6A1A4396465F6C9B85BCAC3AE9F36B797F93F4A` |
| 行尾 | 全程 CRLF、无 BOM、UTF-8（产物同样保留） |

> 交付：`D:\L4D2_Work\_r517\legC_lightmat\` 下 `r523_legH_fix.vmf`、`r523_legH_audit.json`、`tool\r523_legH_build.py`。

## 1 · UV：每面显式 uaxis/vaxis scale

### 1.1 口径
基准 222 个面的 uaxis/vaxis **全部统一 0.25**、未按面尺寸定制（即“默认值”口径）。本腿按面真实尺寸反推 scale：

- 锚点 `s0 = 0.25`（任务要求“砖墙先从 0.25 起”）；
- 目标整砖长度 T（u/v 向）：砌块砖 `128u/64u`，混凝土地 `128u/128u`，金属梁柱 `64u/64u`；
- `n = round(L/T)` 取整砖数，`s = s0·n·T/L`（把 scale 锚回 0.25 附近，只做整数砖对齐）；
- 天壳 `tools/toolsskybox`(36)、发光窗 `coord2map/window_lit`(6) 保持 0.25 不动；
- 轴向量/偏移一律不改（基准轴已在面内、无戳法线退化，见 §6 诊断）。

### 1.2 统计（audit.json `uv`）

| 指标 | 值 |
|---|---|
| 总面数 | 222 |
| 基准统一 0.25 的面数 | 222 |
| 改写面数（scale 变动） | 180 |
| 保留 0.25 面数 | 42（天壳 36 + 窗 6） |
| u scale 最小 / 中位 / 最大 | 0.218182 / 0.290909 / 1.333333 |
| v scale 最小 / 中位 / 最大 | 0.200000 / 0.250000 / 1.000000 |

分材质（faces / u 中位 / v 中位）：cinderwall02 96 面、metalwall003a 78 面、floor_01 6 面、skybox 36、window_lit 6，明细见 audit `uv_per_material`。

> 未定案：本地/VPK 内材质 VTF 分辨率本腿离线不可读，**texel density 未直接测量**，T 为设计初值，待重拍后按砖缝观感微调，不冒充实测。

## 2 · 光照：新增 2 处局部光源 + light_environment 参数表

### 2.1 light_environment（沿用基准，未改，完整参数）

| 参数 | 值 | 换算 / 出处 |
|---|---|---|
| origin | `0 0 160` | 基准现值 |
| angles(yaw) | `45°` = **0.785398 rad** | 基准现值；45° = π/4 |
| pitch | `-38°` = **-0.663225 rad** | 基准现值；-38·π/180 |
| _light | `220 230 255 200`（冷月白，强度 alpha200） | 基准现值 |
| _ambient | `82 94 116 150` | 基准现值 |
| 太阳水平 vs 梁走向 | **45°** | 梁沿 Y，太阳水平投影 yaw45°=(cos45,sin45)，与 +Y 夹角 = arccos(0.7071)=45°，落在 30–45° |

### 2.2 新增局部点光源（2 处，gate 达标）

| 实体 | origin | _light (R G B A) | _distance | 色温 / 说明 |
|---|---|---|---|---|
| `lt_underbeam`（梁下） | `920 0 350` | `255 237 222 220` | 420 | ~4500K 中性白，框架 A 中横梁 solid120(z360) 正下方 10u |
| `lt_entry`（门口） | `112 450 252` | `255 210 157 220` | 360 | ~2700K 暖黄，door_room 门楣(z260) 下 8u、门洞中心 |

- 色温→RGB：Planckian 分段近似（Tanner Helland 式）后 gamma2.2，2700K→(255,210,157)、4500K→(255,237,222)；**非官方地图抄录，为换算初值**。
- alpha=Source light 强度通道（对照既有灯 200–300 档取 220），_distance=衰减半径；style 0。
- 既有 4 盏（lt_corr/lt_door/lt_beam/lt_room）原样保留，未删未改。

## 3 · 天花 macro 板 / 钢条档（UV 杠杆）

- 吊顶四块（solid 36/43/50/57，z396–420）的可见面：板 1.2m→**0.6m 档**（u 频率×2），钢条 1.1m→**0.9m**（v 频率×1.1/0.9）。
- 落值：`uaxis scale = 0.500000`（=0.25×1.2/0.6），`vaxis scale = 0.305556`（=0.25×1.1/0.9），8 个吊顶面已写（audit `face_plan` 按 solid_id+n=Z 筛出）。
- **局限（写明不美化）**：本腿纯文本级，未做几何砌板分缝；真正的板缝/钢条实体分块需后续刷体作业，本腿只调 UV 档，重拍后再判观感。

## 4 · camDoor 机位重定

| 项 | 旧值 | 新值 |
|---|---|---|
| origin | `312 260 150`（注：任务描述的 180 450 160/0 -90 与本基准实际不符，以文件实测为准） | **`312 450 130`** |
| angles | `0 0 0` | **`0 180 0`**（pitch 0，yaw180 看 -X） |
| fov | 75 | 75（不动） |

视线说明：门 `door_room`（轴 100,410,32）门洞 y410–490、墙厚 x100–124、门槛 z32、门楣 z260；机位在门面(x112)正前 **200u**（x312），水平对准门洞中心(112,450)，pitch 0。
- 门垛半宽 40u → 半角 11.31°，小于水平半视场 37.5°；
- 门槛 z32 俯角 26.1°，小于垂直半视场 ~29.9°；
- 一帧同框：门垛(y410/490) + 门槛(z32) + 门板(door_room)。门楣 z260 略出上框（非必需项）。

## 5 · 脏污叠加（手段 A 换面 + 手段 B 贴花）

- 手段 A 换面（6 面，零新资源）：rust_metal ×4（sid107/121/156/142 梁顶连接/焊缝区），wheat_soil ×2（sid4/6 地面墙脚积泥带）。
- 手段 B info_overlay ×6：sid11/18/13 砖墙晕染(decalstain006a/005a/stain008)、sid26 小块斑(decalstain014a)、sid3 地面裂纹(road_cracked_00，仅 +Z 水平面)、sid20 竖向雨痕(drainage_stain_03)。法线/原点/面内 U-V 由脚本按面几何生成，明细见 audit `overlays`。
- 密度未超 512 实体上限；同面不重贴。

## 6 · vrad 733 条诊断（不执行，仅判读）

日志：`light_test\vrad_legH.log`（加载的是旧 `r517_legH_light.bsp`，L8）。本地实测 **585 条** `face vectors parallel to face normal`（主代理记账 733，以记账为准），分布 L16–L603（BuildFacelights 段）；全文无材质报错、无 back-face 专门消息。

### 6.1 成因判定（主因定案）
**主因 = 世界面 uaxis/vaxis 与面法线不垂直、lightmap 两轴退化到法线方向，这些面建不出光照**，叠加 `L9 No vis information, direct lighting only`（未跑 vvis）→ 平光/纯红。
佐证：judge §七（r521 修 UV 后 734→13 条、A/B 档差成立）；本腿独立复核旧 `r517_legH_light.vmf` 222 面中 74 面 u 轴戳法线（judge 记 u+v 共 144/216）。

### 6.2 已排除项
- **light_environment 参数**：L15 `6 direct lights`，日志无环境光报错；现 `_light 220 230 255 200 / _ambient 82 94 116 150` 偏高但不致纯红。
- **刷体重叠**：本基准 r523 世界刷包围盒互不贯穿（四壳墙+地+顶+内隔墙独立），无重叠证据。
- **背反面朝向**：本基准壳面法向朝外，无内翻证据。

### 6.3 未定案（离线不可判，写明）
旧 BSP 的**背反面朝向 / 刷体重叠**需跑 vbsp 后逐面核对，本腿不跑编译，**未定案**；不排除与 UV 退化叠加。

### 6.4 mat_fullbright 1 A/B 判别步骤（仅步骤，未执行）
1. A 档：控制台 `mat_fullbright 1` 后重截 camH/camDoor 两帧。
   - 墙变正常灰 → 红来自**光照数据**（vrad 退化面/未烘焙），转 §6.1 修 UV；
   - 墙仍纯红 → 红来自**材质或面背反**，转查 VMT/面朝向。
2. B 档：`mat_fullbright 0` 对照。
3. 要看的行：
   - `vrad_legH.log` **L9**（No vis information）、**L15**（6 direct lights）、**L16–L603**（parallel 告警段）；
   - 对应 `console.log` 加载段与 `mat_fullbright` 回显；
   - 旧判读 `reports\r517_legH_judge_20261213.md` §七（UV 退化因果链）。

## 7 · 闸门自检（全部 PASS）

| 闸门 | 结果 | 证据 |
|---|---|---|
| 每面显式 uaxis/vaxis，0 个默认残留 | PASS | 222 uaxis + 222 vaxis，缺 scale 行 = 0 |
| 局部光源 ≥2 | PASS | 新增 lt_underbeam / lt_entry（全图 light 6 盏 + light_environment 1） |
| 机位改动有坐标与视线说明 | PASS | §4，origin/angles 已写，几何角度已算 |
| vrad 733 条成因判定/未定案+已排除 | PASS | §6 主因定案、三项已排除、两项未定案 |
| 原文件只读 | PASS | 原 SHA256 前后一致，产物另存 |
| CRLF/无 BOM/不整文件回写 | PASS | CRLF 3343=LF 3343，BOM False，行级定点替换 |

## 8 · 未决与下一步
- 重拍前 texel density（VTF 实测）与吊顶真砌板分缝未做。
- 旧 BSP 背反/重叠待 vbsp 后核对。
- 本腿未起游戏，所有观感结论待 617,272 BSP 系重拍复核。
