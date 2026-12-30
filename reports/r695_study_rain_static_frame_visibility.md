# R695 只读学习线：func_precipitation（preciptype=0 雨）露天场景静态帧几乎不可见的原因 · 提升可见性的杠杆与代价 · 动态可见性验证方案

- 轮次：R695（只读学习线：不启动游戏、不编译、不改 repo / autopilot / 游戏目录；本轮产物写入 `D:/L4D2_Work/_r695_study/`）
- 生成时间：2026-12-30
- 源码根：`D:/L4D2_Work/l4d2_src/l4d2_src-main`
- 模型脚本：`r695_visibility_model.mjs` → `r695_visibility_model_result.json`（纯计算，已运行）
- 说明：本报告的行号/引文沿用 R694 完成对照的源码核实结果（R694 报告 §1），R695 在此基础上补充「渲染可见性定量模型」与「动态验证协议」。各项信心指数见第 6 节。

---

## 0. 摘要（先看结论）

| # | 结论 | 依据 |
|---|------|------|
| 1 | **雨丝在源码里是"1px 细线"，不是"雨幕"**：`r_rainwidth=0.5u`，屏幕空间宽度 `ssw = 0.5 × (屏宽/2) / d`；1280×720 下 `d > 320u` 就 <1px，代码把 `alpha *= ssw` 并把宽度钉在 1px → 单根 alpha 从 0.480(≤320u) 掉到 0.193(1000u)、0.140(1500u)、0.080(3000u)。 | 源码 c_effects.cpp:690-703；模型表 §1.1 |
| 2 | **颜色是硬编码白 + alpha 混合**（`flColor={1,1,1,flAlpha}`；`particle/rain.vmt` 是 `UnlitGeneric $translucent 1`，非 additive）。在亮背景上对比度 `ΔL = α(255−L)`：α=0.19、背景亮度 170 → 只亮 16 级；背景 210 → 8.7 级；背景 235 → 3.9 级。**露天正对天空时雨丝几乎与背景同色**，这是"静态帧看不见"的第一因。 | 源码 :702；rain.vmt；模型表 §1.4 |
| 3 | **单帧里雨丝本来就很稀**：发射率 = 发射面积(≤1500²) × (alpha/100×0.001)，寿命 = (发射高度−玩家中心)/600 ≤ 0.79s。amt=140 时稳态 2100 条（amt=100 为 1500，255 为 3825）；90° 水平视锥内只有 398 条（抬头 12° → 494 条）；等效满遮像素只占全屏 **1.19%**（100→0.85%，255→2.16%）。 | 源码 :1614-1638 / :1641-1706 / :945-996；模型 §1.2–1.3 |
| 4 | **"有没有雨"和"看不看得见"是两件事**：只要以下任一断点成立就是 0 条（不是淡，是没有）：alpha=0；`r_RainSimulate/r_DrawRain=0`；发射射线命中**非 SURF_SKY** brush（顶棚/雨棚/横梁）→ `continue`；玩家不在发射盒（体积 XY ∩ 玩家 1500 方框）；体积顶贴近玩家（wiki：太靠近雨体积顶部不渲染）。 | 源码 :1673–1691；wiki「Precipitation issues」 |
| 5 | **动态 ≠ 静态**：每根雨丝寿命 0.67s、下落 400u，60fps 每帧新生 52 条（amt140），人眼靠连续帧的运动流识别雨；单帧只是瞬时快照，再被缩图/视频压缩抹掉 1px 弱对比线。**验证必须用多帧时序统计（帧间差 / 时序标准差），不能只看单帧 A/B。** | 模型 §1.3；§3 协议 |
| 6 | **提升可见性的地图侧杠杆（可交付进 VMF）**：`renderamt` 100→255（发射线性 ×2.55，模型 0.85%→2.16%）；体积顶抬到 `玩家z+512`（寿命上限 0.787s，+18%）；体积 XY 覆盖全部露天活动区；保证发射路径无 SKY 以外的 brush；需要"看得见的雨"时改用 `preciptype 4/6`（L4D2 官方 Hard Rain 即 6，但低画质客户端/部分区域可能不可见）。 | 源码 ; wiki ; SilverShot 插件说明 |
| 7 | **客户端 convar 只是验证工具（全 FCVAR_CHEAT，不能作为地图交付）**：`r_rainalpha 1.0`（ink ×2.08）、`r_rainwidth 2.0`（×3.74）、`r_rainlength 0.3`（×3.0）、`r_rainalphapow 0.5`。**`r_RainRadius 3000` 会把顶点推到 33600 > 32000 崩图阈值（wiki），禁止**；两三个重叠体积同 alpha=255 也会逼近阈值（30600 / 45900）。 | 模型 §2；wiki「Precipitation issues」 |
| 8 | **风险清单**：>32000 顶点崩溃；雨落到地图外 lock-up；与 `func_smokevolume` 重叠卡死；水面附近雨；薄墙渗雨；靠近体积顶不渲染；`point_camera` 激活时雨完全不渲染（wiki，r_rainprofile 可验证）；粒子型雨（4..8）在低画质客户端/部分区域可能不可见。 | wiki ; SilverShot 说明 |

---

## 1. 为什么静态帧几乎看不见雨：把渲染链路拆成 6 层

> 本节所有公式/常量取自 l4d2_src 的 `game/client/c_effects.cpp`（R694 已逐行核实，行号见 §5 来源表）。
> 模型脚本 `r695_visibility_model.mjs` 把这些公式落成可复算的数字，输出存 `r695_visibility_model_result.json`。

### 1.1 L1 几何：一根雨丝是 0.5u 宽、60u 长的"线"

- 长度：`GetLength()*m_Ramp`，雨 `m_InitialRamp=1.0`，`r_rainlength=0.1`，`r_rainspeed=600` → **60u**（c_effects.cpp:647-663）。
- 宽度与屏幕空间：`flScreenSpaceWidth = flWidth * m_flHalfScreenWidth / -start.z`，`m_flHalfScreenWidth = ScreenWidth()/2`（:558, :690-703）。
  - 1280 宽：`0.5×640/d = 320/d`，**d>320u 时 <1px** → `flAlpha *= ssw`、`flWidth = 1px×d/640`。
  - 之后 `flAlpha = pow(flAlpha, r_rainalphapow)`（0.4^0.8 ≈ **0.4804** 是近距上限）。
- 模型结果（1280×720、fovH 90）：

| 距离 d(u) | ssw(px) | 画宽(px) | 单根 alpha | 屏幕长度(px) |
|---|---|---|---|---|
| 64 | 5.00 | 5.00 | 0.480 | 600 |
| 128 | 2.50 | 2.50 | 0.480 | 300 |
| 256 | 1.25 | 1.25 | 0.480 | 150 |
| **320** | **1.00** | 1.00 | **0.480** | 120 |
| 480 | 0.67 | 1.00 | 0.347 | 80 |
| 640 | 0.50 | 1.00 | 0.276 | 60 |
| 1000 | 0.32 | 1.00 | 0.193 | 38.4 |
| 1500 | 0.21 | 1.00 | 0.140 | 25.6 |
| 2500 | 0.13 | 1.00 | 0.093 | 15.4 |
| 3000 | 0.11 | 1.00 | 0.080 | 12.8 |

- 1920×1080 时 1px 阈值推到 480u（ssw 更大），同一距离 alpha 更高（d=1000 → 0.267 而非 0.193）——**分辨率越高，雨反而越"实"**（模型 `distanceDecay_1920`）。实拍若用 1280×720，雨是最"虚"的一种配置。

### 1.2 L2 数量：单帧在视锥里只有 300–900 条

发射（c_effects.cpp:1614-1638、:945-996）：

- `m_flDensity = RemapVal(GetRenderAlpha(), 0, 100, 0, 1)`（:422）——**不 clamp**，`renderamt=140 → 1.4`、`255 → 2.55`。
- `density = m_flDensity * 0.001`（硬编码 0.001，:1625），`fParticles = size[0]*size[1]*density*dt + remainder`。
- 发射面积 = 玩家脚位为中心、边长 `r_RainRadius(1500)` 的方框 ∩ 实体体积 XY。**最大 1500×1500 = 2.25e6 u²**。
- 寿命：`m_flMaxLifetime = (spawnZ − vPlayerHeight.z)/vz`，`vPlayerHeight.z = 玩家中心 z ≈ 脚位+36`（:1595, :1696）；发射高度 `emissionHeight = MIN(vMaxs.z, player.z + 512)`。

模型表（体积顶 440、玩家脚位 z=4 → 有效高度 400u、寿命 0.667s）：

| renderamt | m_flDensity | 发射率(条/s) | 稳态条数 | 4 顶点/条估 |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 |
| 50 | 0.5 | 1125 | 750 | 3000 |
| 100 | 1.0 | 2250 | 1500 | 6000 |
| **140** | **1.4** | **3150** | **2100** | 8400 |
| 200 | 2.0 | 4500 | 3000 | 12000 |
| 255 | 2.55 | 5737.5 | 3825 | 15300 |

蒙特卡洛（相机在玩家眼位、1280×720、仰角 0°/12°，400k 采样）：

| renderamt | 平视：视锥内条数 / 平均 α / 等效满遮占比 | 抬头 12° |
|---|---|---|
| 100 | 284.3 / 0.286 / 0.847% | 352.5 / 0.291 / 1.046% |
| **140** | **398.0 / 0.286 / 1.186%** | 493.5 / 0.291 / 1.465% |
| 255 | 724.9 / 0.286 / 2.160% | 898.9 / 0.291 / 2.668% |

- 换算成"间距"：2100 条分布在 1500×1500 的 XY 面上 → 每 1000 u² 仅 0.93 条，平均相邻间距 ≈ **33u**——单帧画面里的"点密度"很低。
- 等效满遮 1.19% 的含义：把全屏 921,600 px 的"雨丝不透明积分"摊平，相当于 10,931 个完全不透明像素（=1.19% 屏）。对比：一个 200×300 的 UI 框就占 6.5%。

### 1.3 L3 颜色：白 × 半透明 × 亮背景 = 对比度塌方

- 颜色硬编码：`float flColor[4] = { 1, 1, 1, flAlpha };`（:702）。雨（0）/雪（1）**不读实体 rendercolor 的 RGB**（R694 §1.5）。
- 材质：`materials/particle/rain.vmt` = `UnlitGeneric { $translucent 1; $basetexture "particle/rain"; $vertexcolor 1; $vertexalpha 1; ... }`（pak01 只读读取）→ **alpha 混合**（dst = src·α + bg·(1−α)），不是 additive。
- 于是像素亮度增量 `ΔL = α·(255 − L_bg)`：

| α | bg=30(暗) | 60 | 120 | 170 | 210 | 235(亮天空) |
|---|---|---|---|---|---|---|
| 0.480（≤320u） | 108.1 | 93.7 | 64.9 | 40.8 | 21.6 | 9.6 |
| 0.276（640u） | 62.1 | 53.8 | 37.3 | 23.5 | 12.4 | 5.5 |
| 0.193（1000u） | 43.4 | 37.7 | 26.1 | 16.4 | 8.7 | 3.9 |
| 0.140（1500u） | 31.4 | 27.2 | 18.8 | 11.9 | 6.3 | 2.8 |
| 0.093（2500u） | 20.9 | 18.1 | 12.5 | 7.9 | 4.2 | 1.9 |
| 1.0（满 α） | 225 | 195 | 135 | 85 | 45 | 20 |

- **读法**：露天场景里最常见的是"抬头看天"——背景 L≈210–235。此时远处雨丝（α≈0.09–0.19）只抬高 2–12 级亮度，还只有 1px 宽，经过截图缩放（0.5×）或视频 4:2:0/有损压缩后基本被抹平。这解释了 wiki 上那张"雨看得见"的截图为什么是黑暗房间 + 橙墙（L≈30–90），而不是户外白天。
- 反过来，在亮的天空前**只有靠近相机（<320u）的雨丝**才达 α 0.48、ΔL 做到 10–22 级（bg 210–235）——**所以"仰头看天"是最看不到雨的角度**。

### 1.4 L4 时序：一帧 vs 连续帧

- 寿命 0.667s、下落 400u（600u/s）；60fps → 每帧新生 52.5 条（amt140）；相邻两帧同一条雨的位移 10u。
- 静态帧只能看到"瞬时分布"的 398 条（视锥内）；连续帧把 0.4–0.7s 内 ~2000 条雨的位移叠加成"运动流"，人眼才强烈感知到"在下雨"。
- **结论**：单帧 A/B 的原始差（rain on vs off）天然就只有"1px 宽 × 弱对比"的差别；**用"帧间变化量 / 时序标准差"才是雨这种高频动态特效的正确观测量**（§3）。

### 1.5 L5 "有 alpha 也 0 条"的 5 个断点（源码/ wiki）

| 断点 | 判据 | 依据 |
|---|---|---|
| ① final alpha = 0（3 分量 rendercolor 且 renderamt 被重排到前面） | `m_clrRender.a == 0` → `m_flDensity=0` → 发射 0 | R694 §1.6；c_effects.cpp:422 |
| ② `r_RainSimulate=0`（不发也不推进）或 `r_DrawRain=0`（不画） | `r_RainProfile` tracers=0 / 全无 | c_effects.cpp:722-741, 787-791 |
| ③ 发射射线命中**非 SURF_SKY** brush → `continue`（顶棚、雨棚、横梁、管廊…） | `r_RainDebugDuration 2` 全红线 | c_effects.cpp:1673-1691 |
| ④ 玩家不在"发射盒"：体积 XY ∩ 玩家 1500 方框为空 → 不下雨 | 玩家 XY 离体积 >750u | :945-996 |
| ⑤ 太靠近雨体积顶部（wiki）不渲染 | 机位抬高后雨消失 | wiki「Precipitation issues」 |

> 露天场景特有：玩家头顶若还有任何非 SKY 的 brush（地铁口雨棚、楼宇挑檐、广告牌、管架）→ 该机位**被遮住的那部分射线**直接 `continue`，不是变淡而是没有；只有当射线终点之前碰到 `SURF_SKY` 面，才会在交点生成雨丝（:1677-1679）。即 `emissionHeight` 上方必须是 SKY `面`（或完全没有 brush 遮挡，fraction==1 时也生成）。

### 1.6 L6 采集链路会进一步"吃掉"雨

- **point_camera 激活时雨完全不渲染**（wiki，`r_rainprofile 1` 可验证；workaround 是禁用 camera）。L4D2 自动抓图常用 `point_viewcontrol`（与 point_camera 是两种实体）→ **本次未能在源码里核对 point_viewcontrol 是否落进同一个 `VIEW_MONITOR` 早退分支（R694 只记到 Render() 有 VIEW_MONITOR/反射/折射早退）**。→ 列为第一优先待核点（§4 第 1 条）。
- 暂停/冻结帧抓图（host_timescale 0、pause）：`Simulate()` 在 `r_RainSimulate=0` 时不推进；即便不是 0，暂停会让"运动流"消失 → 静态帧观感更差。
- 画质：SilverShot 的 L4D2 Weather Control 插件明确写"Rain particles (not type 0), are invisible to clients with low graphic settings, and in some parts of maps (due to how the engine works)"→ 粒子型雨（4..8）有低画质/局部失效风险；**类型 0 雨丝反而不受这条影响**。
- 视频/截图编码：1px、低对比、高频 → H.264 4:2:0 会把这类细节当噪声压掉。**验证抓图应存无损 PNG、原始分辨率**。

---

## 2. 把可见性拉上去：杠杆、量化收益与代价

### 2.1 地图侧（可写进 VMF/BSP，玩家默认就能看到）

| 杠杆 | 做法 | 量化收益（模型/源码） | 代价 / 风险 |
|---|---|---|---|
| `renderamt`（=m_clrRender.a，密度） | 100 → 140 → 255 | 发射线性 ×1.0 / ×1.4 / ×2.55；ink 0.85% → 1.19% → 2.16% | FGD 文档写 0–100，但 RemapVal 不 clamp（140 合法，255=2.55 倍）；顶点 6000→8400→15300（仍 <32000） |
| 体积顶高度 | 让 `vMaxs.z ≥ 玩家.z + 512` | 寿命 0.667 → 0.787s（+18% 稳态条数） | **发射高度被 `player.z+512` 截断**，再高无用；玩家能上楼时以最高可站 z 为准 |
| 体积 XY 覆盖 | 一个体积覆盖整片露天区（或确保玩家 1500 盒内到处都是体积） | 发射面积直接 ×（≤2.25e6） | 多块小体积密度不一（wiki）；**重叠体积会叠加发射** → 顶点翻倍（2×255=30600，3×=45900 超 32000 崩） |
| 保证发射路径无遮挡 | 头顶不要有非 SKY brush；雨棚/挑檐若需保留，须让射线在碰到它之前先命中 SURF_SKY | 红线 → 蓝线（有雨） | 需要 `r_RainDebugDuration` 实测（§3） |
| 换 `preciptype` | 0 Rain（细线）→ 4 Particle Rain / 6 Particle Rain Storm（官方 Hard Rain 用法；6 的 alpha>100 还带落叶） | 粒子型是"雨幕+雾/折射"级观感，量级远高于 0 | 低画质客户端/部分地图区域可能不可见（SilverShot）；粒子定义在游戏 pak 里，不可自定；由 `r_RainParticleDensity`、alpha 控制密度 |
| 让雨有"落点" | 加入水洼/水面：splash 只在水面（`MASK_WATER`）命中时触发，默认 20% 概率（`r_RainSplashPercentage`） | 水花是"点状亮斑"，比 1px 线更显眼 | 只在水面；`r_RainSplashPercentage` 是 cheat convar |
| 背景/光照配合 | 让雨丝出现在暗面/阴影前；压低天空过曝（雾、曝光） | α 0.19 在 L=60 上 ΔL=38 级（暗） vs L=235 上 4 级（亮） | 美术/曝光调整，不是"加雨"本身 |
| 其它替身 | `env_steam`/`env_sprite` 雨滴贴图（静态氛围）、`info_particle_system`（若 L4D2 支持） | 可控、可见 | 不是 precipitation 管线；需要单独设计/资源 |

### 2.2 客户端 convar（全部 FCVAR_CHEAT，**只能用于验证/调参，不能交付**）

| convar | 默认 | 模型增益（1280×720 平视，amt140 基线 ink 1.19%） | 备注 |
|---|---|---|---|
| `r_rainalpha` | 0.4 | 1.0 → ink 2.47%（α 均值 0.286→0.596） | 最安全的"放大器" |
| `r_rainalphapow` | 0.8 | 与 alpha 1.0 同用 pow 0.5 → 2.76% | |
| `r_rainwidth` | 0.5 | 2.0 → 4.43%（α 不衰减：0.480） | 宽度 >1px 就不吃屏幕空间衰减 |
| `r_rainlength` | 0.1 | 0.3 → 3.56%（长度 67→202px） | |
| `r_RainRadius` | 1500 | 3000 → ink 2.00%（×1.69） | **顶点 33600 > 32000 → 崩图，禁止** |
| `r_RainHack` | 0 | 1 = 发射盒改用世界 bounds（官方说"更密更长"） | 会穿墙；风险同上 |
| `r_RainSplashPercentage` | 20 | — | 只影响水面水花 |
| `r_RainProfile` | 0 | 开发覆盖屏 `Con_NPrintf(15/16)`："Rain simulation: %du (%d tracers)" / "Rain render: %du" | **最直接的"到底有几条雨丝"数值** |
| `r_RainDebugDuration` | 0 | >0 秒：红=被挡(continue)、蓝=命中 SKY(生成)、绿=粒子落点 | 判遮挡根因 |
| `r_RainSimulate` / `r_DrawRain` | 1 / 1 | 0 关模拟/关绘制 | A/B 用 |
| `r_raindensity` | 0.001 | **死变量**（源码无读取） | 不要用 |

- 全拉满（amt255 + radius3000 + alpha1 + pow0.5 + width2 + length0.3）→ ink 79.8%、顶点 61200 → **必崩**。只用单项或 2 项组合做验证即可。

---

## 3. 动态可见性验证协议（不依赖"肉眼看单帧"）

> 目标：回答两件事——(a) 雨在渲染吗？(b) 它在静帧里弱到什么程度、动态下能不能看出来。
> 前置（用户偏好）：每次启动前先读 `console.log` 确认无严重报错；禁止 setpos；机位用现有 capture 流程（point_viewcontrol 等）。

### 3.1 第 0 步：静态前置（离线，可先做）

1. BSP 里 `func_precipitation` 的：`preciptype`、`renderamt`（byte 截断后）、`rendercolor` 分量数（4 分量且第 4 值=renderamt）、`density` 无效键、体积 bounds。
2. 玩家/机位 XY 是否在体积 ∩ 1500 盒内；`vMaxs.z` 与 `player.z + 512` 的关系（算寿命、稳态条数）。
3. 体积上方是否 SURF_SKY：查 BSP 面 texture（sky 目录下的贴图名）——没有 SKY 面就一定会被 `continue`。
4. 地图里有没有 `point_camera`/`point_viewcontrol` 正在激活（wiki：point_camera 激活时雨完全不渲染）。

### 3.2 第 1 步：数值判据（最省事）

| 判据 | 做法 | 通过条件 |
|---|---|---|
| A：tracers 数 | `sv_cheats 1; r_RainProfile 1` → 看 Con_NPrintf 15/16 的 `(%d tracers)` | tracers ≈ 发射率×寿命（amt140、400u 高 → ~2100 条 / 若只有视锥内可见则按引擎口径比对）；**=0 → 被遮挡或 alpha=0** |
| B：遮挡根因 | `r_RainDebugDuration 2` | 出现蓝线（命中 SKY 生成）/绿线（落点）；**全红线 → 被非 SURF_SKY brush 挡死**（要开天窗/改 SKY/移体积） |
| C：运行时属性 | VScript/NetProps 读 `m_clrRender` 的 a、`GetRenderAlpha`、起点 origin；`r_RainSimulate/r_DrawRain` 值 | a>0 且 mode=10；玩家在体积内 |

### 3.3 第 2 步：动态判据（核心，回答"静态帧为什么看不见"）

**采集**：固定机位、不暂停、非瞬移；连续抓 N≥12 帧（建议 ≥0.5s 覆盖，抓图间隔 ≤40ms 或直接录无损视频拆帧），两种条件各拍一组：

- `RAIN_ON`：`r_DrawRain 1; r_RainSimulate 1`（其余默认）
- `RAIN_OFF`：`r_DrawRain 0`（同机位、同帧数）

**指标（全部由脚本对 raw PNG 计算，勿用有损视频）**：

1. 单帧 A/B 差：`|F_on − F_off|` 的均值/99 分位/超阈像素占比——**预期很小**（这就是"静态帧几乎不可见"的量化值）。
2. **帧间时序活动**：`mean|F_t − F_{t+1}|`（on 组 vs off 组）——雨让帧间变化显著上升；**这是主判据**。
3. **时序标准差图**：对每像素求 `σ_t(F)`，统计 ROI（天空/暗墙/地面/下半屏）的 95/99 分位与超阈像素占比。
4. ROI 分层：天空（亮背景）、墙面（暗背景）分开统计——验证 §1.3 的"亮背景对比度塌方"预测。
5. 对照放大：`r_rainwidth 2` 或 `r_rainalpha 1.0` 再拍一组；若放大后可见 → 管线通、只是太淡；仍不可见 → 发射/遮挡/体积问题（回到 3.2）。

**建议判据（可调）**：

- 通过：RAIN_ON 的帧间活动 / RAIN_OFF ≥ 2×，且 99 分位时序 σ 的像素占比 ≥ 0.1%（量级参考：等效满遮 1.19% 屏）。
- 不通过：两组无差异 → 雨没有渲染（查 3.2 的 A/B）。
- 同时记录"单帧 A/B 差"作为"静态帧几乎不可见"的实测值（预期：均值差 ≤ 1–3 灰阶，人眼不可辨）。

### 3.4 第 3 步：记录归档

- 原始 PNG（1280×720 或更高）保存到 `_r695_work/shots_rain/`，不缩放、不转 JPEG；
- 分析结果写成 JSON（每组：on/off、帧数、分辨率、ROI 定义、指标值、判定）；
- 结论里把"静态弱"和"动态可辨"分开写，避免用单帧截图下"雨不可见"的结论。

---

## 4. 待核点（本轮因环境离线未能读取的本地证据）

> 本节如实列出：本轮在切换到本地 Windows 环境后约 1 分钟，该环境变为「离线」，此后 20+ 分钟多次切换均返回 `DEVICE_OFFLINE`，因此以下"本地证据"未能读到/写入：
>
> 1. `D:/L4D2_Work/_r695_work/logs/rain_visibility_r695*.json`、`cons_rain_visibility_r695.log`、`rain_visibility_probe_r695.py`、`rain_diff_amp_r695.py`、`rain_diff_wall_roi_r695.py` ——主代理已跑过的 R695 实机探针结果（是否含 tracers 数、diff 幅值、ROI 指标）。
> 2. `D:/L4D2_Work/_r695_work/shots_rain/*.png` ——实拍截图（open_rain_on/off、diff_amp_x5、wall_on_off_diff_triple…）。
> 3. 源码里 `C_Client_Precipitation::Render()` 的 VIEW_MONITOR 早退分支是否对 `point_viewcontrol` 生效（这是"静态抓图看不到雨"的重大嫌疑，需要按源码行确认）。
> 4. `_r695_work/game_loose_archive/r695_rain_probe.nut` 探针脚本内容（读了什么属性/打印了什么）。

**下一次环境可写时的补齐顺序**：先读 1/2/4 把实测数字填进 §1.2/§3，再读 3 把 `point_viewcontrol` 结论补进 §1.6，最后复制本目录 4 个文件到 `D:/L4D2_Work/_r695_study/`。

---

## 5. 来源表（本轮引用）

| 编号 | 来源 | 用于 |
|---|---|---|
| SRC-C1 | `l4d2_src-main/game/client/c_effects.cpp:690-703`（RenderParticle 的宽度/α/颜色逻辑）、:702 白色硬编码 | §1.1, §1.3 |
| SRC-C2 | 同文件 :647-663（长度）、:558（m_flHalfScreenWidth）、:48（MIN_SCREENSPACE_RAIN_WIDTH=1） | §1.1 |
| SRC-C3 | 同文件 :1614-1638、:1625（density 0.001）、:945-996（ComputeEmissionArea）、:1641-1706、:1673（UTIL_TraceLine MASK_SOLID_BRUSHONLY）、:1677-1679（SURF_SKY）、:1685-1691（continue）、:1595/:1696（m_flMaxLifetime）、:1659-1704（debug 线） | §1.2, §1.5 |
| SRC-C4 | 同文件 :422（m_flDensity=RemapVal(a,0,100,0,1)）、:722-741/:787-791（Render 守卫、Con_NPrintf 15/16）、:614-618（Rain simulation profile）、:832-865（Precache） | §1.2, §1.5, §3.2 |
| SRC-C5 | 同文件 ConVar 默认值（r_rainalpha 0.4 / r_rainalphapow 0.8 / r_rainwidth 0.5 / r_rainlength 0.1 / r_rainspeed 600 / r_RainRadius 1500 / r_RainParticleDensity 1 / r_RainSplashPercentage 20 / r_RainSimulate 1 / r_DrawRain 1 / r_RainProfile 0 / r_RainDebugDuration 0 / r_RainCheck 0 / r_RainHack 0 / r_raindensity 0.001 死变量） | §2.2, §1.1 |
| SRC-S1 | `l4d2_src-main/game/server/effects.cpp:1492-1505`（datadesc/sendtable）、:1515-1518、:1523、:1532、:1547-1548（preciptype 越界归一）、:1550（m_nRenderMode=kRenderEnvironmental） | §1.5, 键/密度链 |
| SRC-M1 | `l4d2_src-main/.../mathlib/.../remap.h:484-490`（RemapVal 无 clamp） | §1.2 |
| DATA-V1 | `materials/particle/rain.vmt`（pak01 只读读取，R694 [DATA-04]）：`UnlitGeneric { $translucent 1; $basetexture "particle/rain"; $vertexcolor 1; $vertexalpha 1; ... }` | §1.3 |
| MODEL-1 | `r695_visibility_model.mjs` → `r695_visibility_model_result.json`（本轮，纯计算） | §1.1–1.4, §2 |
| WEB-1 | Valve Developer Community `Func_precipitation`（r_Rain* convar 表、preciptype 0..8、"r_RainHack 可帮可见性"、`r_raindensity` 无功能）https://developer.valvesoftware.com/wiki/Func_precipitation | §2.2, §0 |
| WEB-2 | Valve Developer Community `Precipitation issues`（>32000 顶点崩、雨落出地图 lock-up、func_smokevolume 重叠冻结、薄墙漏雨、point_camera 激活时雨不渲染、太靠近顶部不渲染、体积越大密度越低）https://developer.valvesoftware.com/wiki/Precipitation_issues | §1.5, §1.6, §2.1 |
| WEB-3 | Valve Developer Community `Rain splashes`（默认 20% 且仅水面 MASK_WATER；截图示例在暗房间）https://developer.valvesoftware.com/wiki/Rain_splashes | §1.3, §2.1 |
| WEB-4 | SilverShot `[L4D2] Weather Control` 插件说明：Hard Rain 雨参数；"Rain particles (not type 0), are invisible to clients with low graphic settings, and in some parts of maps (due to how the engine works)" https://github.com/zonde306/l4d2sc/blob/master/l4d2_storm.sp | §1.6, §2.1 |
| WEB-5 | 来源条目 `Source Entities:SEL4D2.fgd`（L4D2 func_precipitation：dense>32000 顶点崩、active point_camera 让雨停渲、very thin roofs 会漏雨）https://src-ents.shoutwiki.com/wiki/Source_Entities:SEL4D2.fgd | §1.5, 风险 |

---

## 6. 逐项信心指数（10 分制）

| 项 | 信心 | 不确定点 |
|---|---|---|
| §1.1 屏幕空间宽度→alpha 衰减与数值表 | **9** | 公式与常量源码直读；320u 阈值按 1280 宽、fovH 90 推（`m_flHalfScreenWidth` 实值未实机量） |
| §1.2 发射/寿命/稳态条数与蒙特卡洛 | **8** | 公式与体积假设（顶 440、脚位 4、站姿中心 +36/眼 +64）来自 R694 算例；实际机位/几何不同会浮动；MC 假设均匀分布、不扣遮挡 |
| §1.3 颜色=白、alpha 混合、对比度表 | **9** | 源码 :702 与 rain.vmt 直读；`$translucent 1` 是 alpha 混合（非 additive）按 VMT 语义判断 |
| §1.4 单帧 vs 动态（人眼/压缩） | **6** | 属经验判断，未在本轮实测（要靠 §3 协议去验证）；"视频压缩抹掉 1px 弱对比"为定性推断 |
| §1.5 5 个断点 | **9** | 源码直读；⑤ 来自 wiki（未实机） |
| §1.6 point_camera 使雨不渲染 | **6** | wiki 说法（2009 年、Source 2007 时代）；**L4D2 / point_viewcontrol 是否同样早退未核**（源码分支与实机都未查） |
| §1.6 低画质下粒子型雨不可见 | **5** | 仅 SilverShot 插件说明（二手）；类型 0 不受此影响是推论 |
| §2.1 地图侧杠杆量化 | **8** | 数字来自模型；"改 preciptype 4/6 更好看"为官方地图用例+wiki 描述，未在本项目实拍 |
| §2.2 convar 增益表 / 32000 顶点结论 | **8** | convar 表来自源码；"4 顶点/条"是估算（quad 假设），32000 阈值来自 wiki；2×255=30600 属边界估算，需实机谨慎 |
| §3 动态验证协议（指标/阈值） | **8** | 方法论成立；阈值（2×、0.1%）是建议值，需用 R695 实拍数据校准 |
| 总体（本轮可交付性与复用价值） | **7** | 源码/模型部分扎实；最大缺口：①本地 Windows 环境离线导致 `_r695_work` 实机日志/截图未读；②`point_viewcontrol` 与雨渲染的关系未核 |

---

## 7. 交付物清单（`D:/L4D2_Work/_r695_study/`）

1. `r695_study_rain_static_frame_visibility.md`（本文件）
2. `R695_来源清单.json`（来源与实际路径/URL）
3. `r695_visibility_model.mjs`（可复算模型，Node 22，中文注释）
4. `r695_visibility_model_result.json`（模型输出）

复现：
```powershell
Set-Location 'D:\L4D2_Work\_r695_study'
node .\r695_visibility_model.mjs > .\r695_visibility_model_result.json
```