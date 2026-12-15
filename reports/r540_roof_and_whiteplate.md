# R540：屋面贴图重做 + 白方片状态更正

日期 2026-12-15 · 对应裁定 R540-1（主代理）

---

## 一、`coord2map/roof.vtf` 已重做（512×512，程序化屋瓦）

### 做法

改的是**生成端**（`tool/gen-textures.mjs` 的 `roof(u,v)`），不是改 scale —— 一张 std 4.34 的近纯色横纹板，
铺得再密也只是细一点的瓦楞纸。新实现：

- 512px 铺满一块图 = `512 / 0.8(scale)` = **640u ≈ 6.4m**；16 排 → 每排 **40u ≈ 0.4m**（符合裁定里"一排瓦 0.4–0.5m"）
- 每排 16 片 → 每片 40u ≈ 0.4m，**奇偶行错开半片**（错缝）
- 每片瓦亮度独立抖动（哈希驱动、随图确定，不引入随机）：基值 **70–95**
- 瓦缝：左右各 1.5px 压暗 ×0.42；行间上缘 **2.5px 硬阴影** ×0.36（模拟上一层压边）
- 每排整体明暗差 ×0.86–1.14；颗粒 ±13 + fbm 斑驳 ±16；最后 ×1.18 把均值抬回目标区间

### 自测（`tool/lightprobe/vtf_stats.py`，按 VTF 头正确解析 BGR888 + mip，非按偏移猜）

| 指标 | 旧（256×256） | 新（512×512） | 判据 |
|---|---|---|---|
| 全图 std | **4.34** | **25.49** | 25–35 → **PASS** |
| 平均亮度 | 78.51 | **84.62** | 75–90 → **PASS** |
| 行均值 std | 4.12 | **16.83** | 有纵向结构 |
| 列均值 std | 1.21 | **9.82** | 有横向结构（旧版几乎为 0） |
| 亮度范围 | 71–86 | **29–127** | 旧版是一条 15 级灰带 |

旧版 std 4.34 / 列均值 std 1.21 / min 71 max 86 —— 数据上就"没有瓦，只有一条横纹"。

### 安装与回滚

- 目标：`...\left4dead2\materials\coord2map\roof.vtf`（现为 `VTF` 7.4 / BGR888 / **512×512** / 10 mips / 1,048,679 B）
- 旧件已备份：`D:\L4D2_Work\_r526\pending\_r540_roof_backup\roof.vtf.old`（262,247 B）+ `roof.vmt.old`
- **不需要重编 BSP**：材质是运行时从 `materials\` 目录加载的，不进 lightmap；重拍即可
- 复现：`node tool\gen-textures.mjs --only roof --size 512`（注意 `mustRegen` 按尺寸判重，重跑前要先移走旧 vtf）

---

## 二、白方片：状态从"已排除 lightmap"更正为**待钉曝光后重测**

主代理指出的逻辑洞成立且必须承认：`wall300_4` 是在**自动曝光 1.0–2.2 漂移**下拍的，
曝光把亮度变量吃掉了（`_light` 砍三分之一，画面只变 1%），**所以那批片子证不了任何关于亮度的事**。
我上一轮用它排除 lightmap 打爆，无效。

现在的状态：

| 假设 | 状态 |
|---|---|
| cinderwall02 残留 | 已排除（wall 版 cinder 归零，方片仍在） |
| 材质表里的白 brush | 已排除（27 种材质无白色平面；落点带 12 个 brush 只有 cinder/nodraw/sidewalk） |
| 薄板 brush | 已排除（全图 9 块，位置都不在） |
| 贴花 infodecal | 已排除（79 个全是 dirt/blood） |
| 招牌类 prop（sign/storefront 模型） | 已排除（9 个 origin 全不在 D1 右视带） |
| **lightmap 局部打爆** | **待钉曝光后重测**（pin 版重拍 D1 右：若方片跟着变暗即成立） |
| prop 内部贴图是白板 | **待 pin 版排除 lightmap 后再查** |

---

## 三、顺带更正一条旧账（性质：我自己之前的判断错了）

R535 起的报告里把 `coord2map/` 这 5 个 VTF 记成"103 字节头 + 单级 RGBA 的畸形件、srctools 解不开"。
按 VTF 头正确解析后：

- 它们是**标准 VTF 7.4 头**，`brick / roof / facade_concrete` 是 **BGR888（格式 3）**，带完整 mip 链；
  `roof.vtf.old` 头里 width/height = 256×256、format = 3、mips = 9，字节数与 `256²×3 + mip` 完全吻合。
- 所以"srtctools 报 `Missing main image resource!`"是**那个库的问题**，不是文件畸形。
- 附带发现：`window_glass / shopfront` 是 **BGRA8888（格式 12）**，用 BGR888 分支解不了 —— 这大概也是
  srctools 在它们身上报 `'Frame' object has no attribute 'size'` 的原因。
- 亮度数值影响很小（`brick` 真值 117.75 vs 我此前用的 120.1；`facade_concrete` 159.34 vs 159.3），
  材质分配的结论不变，但记录要改正。