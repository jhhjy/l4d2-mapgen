# R494：光影问题诊断与可执行批次卡（2026-12-10）

## 0. 口径与未验证声明

- 本轮为只读分析：未编译、未启游戏、未改现役 BSP/NAV。所有改动建议均为「再优化」，不含重做整张图的方案。
- 现役基线 15 图 = island / wheat / highrise(skyscraper) / metro / maze 五类各三关；cruise（邮轮）、skyisle（天空岛）为 R355 增补的两类各三关，一并纳入盘点。
- 证据分两层：生成器源码（当前真源）与 D:\L4D2_Work\ALL15_gen 下历史代次 VMF 探针实测。两者不一致时以源码为准，并在表内标注。
- 凡本轮没有直接读到数值的项，一律写「未验证」，并给出验证方法；不做猜测。
- 像素尺子口径（来源 reports\r475_ruler_ab.md:34）：平均亮度合格带 60–200（目标 140–170）、过曝裁剪率 ≤10%、暗部占比 ≤35%、RMS 对比度 ≥0.12、饱和度 ≥0.12、边缘密度 ≥0.03、冷暖比为辅助项。

---

## 1. 现状盘点：15+6 图光照骨架

### 1.1 汇总表

| 图类（关卡） | light_environment 角度 / pitch | 太阳光 _light（R G B 强度） | 环境光 _ambient | env_sun | shadow_control | 点光源（c1 探针实测） | lightmapscale 分布（c1 实测） | HDR 档 | LUT / 后期实体 | 证据位置 |
|---|---|---|---|---|---|---|---|---|---|---|
| island c1–c3 | angles 0 135 0，pitch -30（晴天白天分支） | 255 226 180 420 | 112 136 164 120 | 有 1 个 | 有 1 个 | 26（light 25 / spot 1） | 16×1922，32×11294 | -both（LDR+HDR） | env_tonemap_controller 1；env_cubemap 13；无 color_correction | coord2map.mjs:4918-4929、4931-4944；VMF 探针 all15_island_r429i_c1.vmf |
| wheat c1–c3 | angles 0 180 0，pitch -18 | 255 212 160 380 | 96 108 132 96 | 有 1 个 | 有 1 个 | 17（light 17 / spot 0） | 8×144，16×968，32×3506 | -both | env_tonemap_controller 1；无 LUT | coord2map.mjs:4916-4917；VMF 探针 all15_wheat_r425w_c1.vmf |
| highrise c1–c3 | angles 0 0 0，pitch -50 | 255 248 232 600 | 130 140 155 260 | 有 1 个 | 有 1 个 | 172（light 136 / spot 36） | 32×14718（全 32） | -both | env_tonemap_controller 1；无 LUT | coord2map.mjs:4938、4943；VMF 探针 all15_highrise_r423h_c1.vmf |
| metro c1–c3 | angles 0 0 0，pitch -50 | 255 248 232 600 | 130 140 155 260 | 有 1 个 | 有 1 个 | 134（light 134 / spot 0） | 32×7902（全 32） | -both | env_tonemap_controller 1；无 LUT；env_cubemap 1 | coord2map.mjs:4938、4943；VMF 探针 all15_metro_r426m_c1.vmf |
| maze c1 city / c2 cave / c3 mechanism | angles 0 0 0，pitch 随主题 -18 / -40 / -30 | city 255 205 145 260；cave 255 178 108 220；mechanism 210 225 255 300 | city 150 165 200 260；cave 86 100 118 150；mechanism 96 108 125 160 | 无 | 无 | 109（light 109 / spot 0，c1） | 16×6372（全 16） | -both（构建链 vrad -fast -both） | 无 tonemap、无 LUT、无 env_fog_controller | make_maze_alone.py:121-125、152-156、182-186、1819-1821、2058 |
| cruise c1–c3 | angles 0 0 0，pitch -24 | 255 242 216 760 | 176 184 192 320 | 无 | 无 | 24（light 24 / spot 0，c1 历史代次 VMF） | 32×1454（c1 历史代次 VMF） | -both（默认 fast；可切 final） | env_tonemap_controller 1；color_correction 1（cc_c1_main / cc_c2_main / cc_c3_morning.raw）；env_cubemap ×2 | gen_cruise.mjs:923-933、959-991、984-988、1237-1239 |
| skyisle c1–c3 | angles 0 0 0，pitch -38 | c1 255 244 222 1050；c2 255 226 178 980；c3 214 232 255 1020 | c1 164 184 208 360；c2 188 168 152 340；c3 140 162 190 340 | 无 | 无 | 26（light 26 / spot 0，c1 历史代次 VMF） | 32×990（c1 历史代次 VMF） | -both | 无 tonemap、无 LUT、无 env_sun/shadow_control | gen_skyisle.mjs:48-51、360-374、377-387 |

### 1.2 分项结论

- 太阳 / 天空分离：coord2map 系四类（island/wheat/highrise/metro）写了 env_sun（coord2map.mjs:4963-4971）；cruise、skyisle、maze 三类不写 env_sun。env_sun 的颜色键是 rendercolor，suncolor 引擎不解析（coord2map.mjs:4967-4968，R438 记录）。
- 阴影方向 / 颜色：只有 coord2map 系四类写 shadow_control；实测可解析键只有 distance，maxdistance 为死键（coord2map.mjs:4974-4982，R438 记录）。maze、cruise、skyisle 无该实体。
- 雾：coord2map 系四类与 cruise、skyisle 写 env_fog_controller；maze 刻意不写（make_maze_alone.py:2058 注释：MP 下 fog_* 被视为 cheat）。
- 投影实体：全部生成器与现役 VMF 探针均为 0 个 env_projectedtexture（Grep tool 目录仅命中独立后置脚本 add_projected_lights.py:19 与 cookie 生成脚本 make_lightcookie.py）。
- LUT：只有 cruise 写 color_correction（gen_cruise.mjs:984-988）；其余六类无 LUT。LUT 文件本机存在：materials\correction\cc_c1_main.raw、cc_c2_main.raw、cc_c3_morning.raw 各 98,304 B / 32³ RGB（reports\r88_autopilot_state.md:294-295，R490 核实）。
- HDR：构建链统一 vrad `-fast -both`（build_type_campaign.ps1:378；coord2map.mjs:9332；gen_skyisle.mjs:578；gen_cruise.mjs:1239）。-both 即同时写 LDR 与 HDR 光数据；`-fast` 关闭反弹与超采样（gen_cruise.mjs:1232-1236 注释）。
- _lightHDR 口径不一致（证据项）：coord2map.mjs:4943 已修成 LDR/HDR 同值；cruise（gen_cruise.mjs:932）与 skyisle（gen_skyisle.mjs:364）仍是旧写法 `_lightHDR: "-1 -1 -1 1"`。历史教训见 coord2map.mjs:4940-4942 注释（旧写法曾把 HDR pass 烘黑）。
- lightmap 密度：默认 lightmapscale=32（tool\lib\vmf.mjs:59，由 16 降到 32 以减半 BSP/VPK 体积）；side() 写面 lightmapscale（vmf.mjs:90-105）。探针实测 highrise/metro/cruise/skyisle 大面积全 32；island/wheat 有少量 16/8 重点面；maze 全 16。
- 天空盒（skyname）：island = sky_l4d_c1_1_hdr（build_type_campaign.ps1:191）；highrise = sky_l4d_predawn02_hdr（:203）；cruise = sky_l4d_c1_2_hdr（gen_cruise.mjs:118）；skyisle = sky_l4d_c1_1_hdr（gen_skyisle.mjs:84）；maze 的 city / cave / mechanism 三主题均为 sky_l4d_night02_hdr（make_maze_alone.py:101、131、162）；wheat、metro 走 decideWeather 自动选天（weather.mjs:114-129），VMF 落值未逐张核验。验证方法：正则抓 worldspawn 的 `"skyname"` 键。
- 未验证项：c2/c3 各关的点光源间距、逐关 LE 亮度未逐张解析 VMF。验证方法：用本报告附带的探针思路（正则统计 classname + 抽 light_environment 块）对 D:\L4D2_Work\ALL15_gen\<type>\ 下三关 VMF 各跑一遍；或部署后用 tool\r489_measure.py 同机位读数。

---

## 2. 为什么「光影看起来不对」：按四层归因

### 2.1 光源布置（有没有灯、角度对不对）

- 地下光源被后置清洗删掉（metro 暗场根因）：coord2map.mjs:9295-9299 记录，编译回环的 `removeLeakedSubwayProps` 默认 `dropUndergroundLights=true`，把 origin z<0 的 light / light_spot 全删，只剩两个地面竖井各 2 盏；R393 实测 metro 三关平均亮度 8.9 / 17.1 / 18.9，R394 定位修复后样板 c3 亮度 8.9→100.5（reports\r88_autopilot_state.md:19，R394 条）。当前 metro c1 探针仍有 134 盏灯，但该清洗路径仍在源码内，复发风险未消除。
- 无太阳实体的三类缺少定向主光：cruise、skyisle、maze 不写 env_sun，画面主光只靠 light_environment 的环境分量与点光源；maze 连 shadow_control、env_fog_controller 都没有（见 1.1 表）。
- 角度：coord2map 系 island 太阳方位 135°、wheat 180°、其余 0°（coord2map.mjs:4938）；pitch 来自天气预设（tool\lib\weather.mjs:35-66，day -50 / dusk -18 / night -38 / predawn -14）。注意口径差异（未验证）：highrise、metro 旧代次 VMF 探针实测 pitch=-50、_light=255 248 232 600，对应 day 基准，而 TypeArgs 锁的是 predawn 预设（build_type_campaign.ps1:204、207），预设的 pitch/亮度是否在生成链路覆盖基准值，本轮未核验。验证方法：重生成后抓 VMF LE 块的 pitch 与 _light 键，对照 weather.mjs:59-63。
- 灯位密度实测（c1）：highrise 172、metro 134、maze 109、island 26、skyisle 26、cruise 24、wheat 17。室内高密、室外稀疏；室外补光主要走 light_environment 环境分量。
- 证据缺口：点光源间距未实测（未验证）。生成器夜间补光默认 step=700、上限 260 盏、高 260（weather.mjs:139 nightLights）；室内灯带间距见 coord2map.mjs:2091-2121、4646-4649。验证方法：从 VMF 抽取灯位 origin 坐标，按路网段统计两两最近距离，与 step=700 的设计值对照。

### 2.2 烘焙质量（vrad 档位、lightmap 密度、漏光 / 黑面）

- 烘焙档位：全部走 vrad `-fast -both`。`-fast` 关闭光线反弹（bounce）与超采样，暗部只能靠 _ambient 硬抬，画面平、材质缺体积感（gen_cruise.mjs:1231-1236 注释；R397 口径见 reports\r88_autopilot_state.md:11）。
- lightmap 密度：默认 32（vmf.mjs:59），探针显示 highrise 14,718 面、metro 7,902 面全 32；32 档阴影边缘更块、lightmap 格子更粗。重点面有 16/8 覆盖（island 1,922 面 16；wheat 968 面 16、144 面 8）。
- PVS：vvis 同样只跑 `-fast`（coord2map.mjs:9320-9324）；源码注释明确：没有 PVS 时 vrad 按「所有面互相可见」估算，房间之间串光（coord2map.mjs:9317-9319，R325 记录）。
- 漏光 / 黑面：本轮未跑编译、未读全量 vrad 日志，属未验证。已知历史事件：R400 metro c2 世界泄漏、vbsp 回环两次仍漏、vvis 无 PVS（reports\r88_autopilot_state.md:20，R400 条）。验证方法：编译后读 vrad/vvis 日志命中 leak / ERROR / FATAL / unbound / Missing 计数，再用 r489_measure.py 扫暗部占比与纯黑面。
- 烘焙噪声实证：同图重复加载亮度极差 16.9 点、裁剪极差仅 1.63 点；±8 点 vrad 噪声大于 0.02 步进，单帧亮度不能当硬判据（reports\r88_autopilot_state.md:35，R429 条；:33 R427 条）。

### 2.3 材质响应（$phong、$envmap、UnlitGeneric 滥用）

- 默认材质：生成器写的 VMT 默认是 `LightmappedGeneric` 且 `$bumpmap ""`（tool\gen-textures.mjs:461-466）；即绝大多数墙面 / 地面只吃 lightmap 烘焙光，不带法线高光。
- phong / 反射覆盖范围：本机游戏侧 materials\coord2map 共 113 个 VMT，`$phong 1` 仅命中 barn_metal、city_facade_glass、city_facade_office、city_glass、city_metal、city_window_glass、deck_wet 等少数；`$envmap env_cubemap` 仅 deck_wet.vmt:9 一处。探针脚本口径：$color2 材质 9 个、$bumpmap 材质 82 个。
- UnlitGeneric 清单（15 个，探针实测）：city_window_lit、clouds_drift、clouds_drift2、door_plate、exit_sign、line_map、ocean_flat、rain_far_1、rain_far_2、rain_near_1、rain_near_2、rain_overlay、sea_gradient、station_sign、window_lit。其中 ocean_flat 是 G-01 海面平色问题的源头之一（reports\r88_goal_queue.md:9）；sea_gradient 为 R490 海天渐变墙，R491f 已停用（reports\r491f_sea_horizon_fix.md:14-15）。这批 Unlit 多为自发光标识 / 精灵 / 云板，目前未见把大块世界墙面挂成 UnlitGeneric 的证据（未验证全量 VMT 引用链）。
- 材质边际递减实证：deck_wet 的 $color2 从 2.15 抬到 2.55（+19%），甲板读数只涨 2.2 级；贴图抬 19% 只涨 1.1 级——甲板亮度被 lightmap 压死，再动材质只是在阴影里做乘法（reports\r492_deck_metric_fix.md:31-44）。另注：$color 是死键、$color2 是活键（r88:249 记录；r492:67）。

### 2.4 后期（tonemap / LUT）

- 曝光：coord2map 系四类与 cruise 写 env_tonemap_controller + logic_auto，开局 SetAutoExposureMin/Max、SetTonemapRate 0.25（coord2map.mjs:4952-4961；gen_cruise.mjs:970-983）。tonemap 只做曝光收敛，不能找回已裁掉的 HDR 高光。
- 曝光旋钮现状：toneMax 默认 farm 2.4 / island 2.7 / 其余 2.2；toneMin 默认 island 0.9 / 其余 1.0（coord2map.mjs:4950-4951）。逐关覆写：metro c1/c2 tone-min 0.80、island c1 tone-min 0.72（build_type_campaign.ps1:216-228）；wheat tone-min 0.75、highrise tone-max 1.6 / tone-min 0.35（build_type_campaign.ps1:197、204）。
- LUT：仅 cruise 接入三关分色 LUT（gen_cruise.mjs:966-968）；wheat/island/highrise/metro/maze/skyisle 均无 color_correction 实体。
- 雾与水的后期坑（已实测回滚）：env_fog_controller 的雾不作用于 Water 着色器；Water 自带 $fogenable 会把整片水洗成雾色（全局洗色而非距离渐变），$lightmapwaterfog 0 同样均匀；两条路均回滚（r88:266-269 记录；r491f:7-9）。
- 历史亮度 / 过裁实测：metro c1 90.2 / c2 166.8 / c3 103.9（R398，r88:19）；cruise c1 海面亮度 189.7→109.0、过裁 35.00%→0.02%（R480，r88:225）；highrise c1 裁剪 46.86%→16.01%、亮度 190.4→145.3（R423，r88:29）；wheat 裁剪 24–27%→5.65–7.03%、亮度 147.9–167.5（R425，r88:31）；island c1 亮度 130.8–147.7、裁剪降幅 62.2–69.5%（R427/R429，r88:33、35）。

---

## 3. 能做到什么程度：四档可行性

### 档位 A：静态烘焙阴影（lightmap 阴影）

- 能不能做：能。light_environment 定向光与所有 light / light_spot 点光源的结果由 vrad 烘进 lightmap，属于静态光照；当前链路已在产出 LDR+HDR 双档光数据。
- 可行动作：
  1. vrad 提档：cruise 已留开关 `--lightq final`，final 档参数 `-final -bounce 2 -both`（gen_cruise.mjs:42、1237-1239）；其余三类生成器与 maze 可同口径加开关。
  2. lightmap 分级：动线、甲板、受光墙等重点面把 lightmapscale 从 32 降到 16（mats.lightmap 覆盖路径，vmf.mjs:122、269）。
  3. shadow_control 方向 / 距离复核（仅 distance 生效，coord2map.mjs:4974-4981）。
- 成本：final 档单关 vrad 时间从约 46 秒涨到数分钟（gen_cruise.mjs:1236 注释）；lightmap 密度翻倍会增大 BSP lightmap 数据与 vrad 耗时；需重编 BSP（NAV 不受影响，但 BSP 头长度变化，NAV 头 offset12 需按既有流程复核）。
- 已知坑：
  - `-fast` 下无反弹、无超采样，暗部靠环境光硬抬，是「平」的主因。
  - lightmap 32 档阴影边缘发块；2–3m 方格在长面上可见（coord2map.mjs:6649 注释）。
  - vvis -fast 的 PVS 不足会导致串光（coord2map.mjs:9317-9319）。
  - 烘焙本身带 ±8 点亮度噪声，验收必须同机位多帧取均值，不能拿单帧读数定标（R429 实证）。
- 引擎给不了的：lightmap 阴影不随玩家 / 动态物体实时变化；静态烘焙无法表现移动中的遮挡。

### 档位 B：假体积光 / 光柱（精灵 + 笔刷）

- 能不能做：能做「假」的。Source 2007 引擎没有真体积散射；可用 light_spot 锥形光锥外观、env_beam、Sprite 精灵（add_light_glow.py、add_sprites.py、add_ceiling_strips.py 等后置脚本已存在同类做法）模拟光柱 / 光带。
- 可行动作：舱口、甲板、巷道顶加半透明 sprite 光柱或薄笔刷渐变片；配合现有 light_spot（coord2map.mjs:3460、4269、4646、5632）定位。
- 成本：低。不参与烘焙、不改几何碰撞；主要是精灵 draw call 与调图工作量。
- 已知坑：
  - 假光柱不照亮任何面，也不投阴影；站近处容易读成纸片。
  - 大片 UnlitGeneric 面片正是当前海面 / 云板平色问题的同类风险（见 2.3），光柱面片要控制在小面积、带 alpha 淡出。
- 引擎给不了的：随视角变化的光束衰减、尘埃散射、雾中体积衰减。

### 档位 C：实时投影（env_projectedtexture / 手电）

- 能不能做：技术上可挂 env_projectedtexture 实体，运行时向世界 / 模型投射光斑；后置脚本 add_projected_lights.py 已给出实体模板（origin/angles/lightfov/nearz/farz/brightness/color/texturename，shadowdepth 0，add_projected_lights.py:15-34），cookie 由 make_lightcookie.py 生成。
- 代价：运行期 fill-rate 开销；每盏投影灯都要占一次投影计算；数量上去后掉帧。
- 管线限制（重要）：add_projected_lights.py 是直接改 BSP 实体 lump（add_projected_lights.py:37-50），不写回 VMF；下次生成器重出 VMF 后补丁丢失。要持久化必须把实体写进对应生成器源码。
- 已知坑：
  - 投影灯不烘进 lightmap；它与静态光叠加，不能替代补光烘焙。
  - cookie 贴图需要随 VPK 打包；缺贴图时投影面不亮。
  - 本工程生成器当前 0 个该实体（探针实测），属新增能力而非恢复既有功能。
- 手电：L4D2 幸存者默认不带手电；手电本质也是投影光。是否在战役内启用属于玩法改动，本轮不接进默认链（见批次卡 W3-3）。
- 引擎给不了的：投影灯不能为世界 brush 面生成实时阴影；动态感染者 / 幸存者不会把影子投到地面。

### 档位 D：HDR 与眩光（tonemap + $phong boost）

- 能不能做：部分能。HDR 光数据已由 -both 写入；tonemap 曝光区间可调；湿面 / 金属面 phong 高光与 cubemap 反射可补强。
- 可行动作：
  1. 逐关复核 SetAutoExposureMin/Max 与 PercentBrightPixels（coord2map.mjs:4957-4960；gen_cruise.mjs:978-982）。
  2. 湿甲板、金属面保留 $phong + $envmap env_cubemap（gen-textures.mjs:426-433）；反射球需要跑 buildcubemaps 才写进 BSP，未跑时退回天空盒（gen-textures.mjs:423-424；gen_cruise.mjs:957-958 注释）。
  3. 分关 LUT 只在 cruise 落地；其余类若要色彩收敛，需补 materials/correction/*.raw 并写 color_correction 实体。
- 成本：tonemap 参数零成本；phong/cubemap 反射有少量运行期开销；补 LUT 需要素材文件。
- 已知坑：
  - tonemap 只能压曝光，已被裁成纯白的高光在 HDR 数据里已经丢失，后期找不回。
  - env_cubemap 点位缺失时反射面不会全黑，但会偏亮、发空（安全失败，gen-textures.mjs:423-424）。
  - LUT 路径必须写全 `materials/<name>.raw`，缺 .raw 后缀或缺目录会报 Missing 且不生效（gen_cruise.mjs:962-965，R480 记录）。
- 引擎给不了的：镜头眩光光晕（bloom）在 L4D2 默认管线内不可自定义叠加；官方天空盒光晕只随 skyname 出现。

### 3.1 明确做不到的部分

| 想做的效果 | 结论 | 归因 |
|---|---|---|
| 真体积光 / 光束散射 / 尘埃光柱 | 做不到真效果，只能假做（档位 B） | 引擎限制：Source 2007 无体积散射管线 |
| 点光源 / 投影灯为世界 brush 面投实时阴影 | 做不到 | 引擎限制：世界阴影走 lightmap 烘焙；运行期仅投影光斑 |
| 动态角色（幸存者 / 感染者）地面投影 | 做不到 | 引擎限制：本工程未启用动态投影，引擎无对应世界阴影通路 |
| 水面实时镜面反射（非 cubemap 近似） | 做不到 | 引擎限制；现管线已有 water_lod_control 推远廉价水（gen_cruise.mjs:995-999） |
| 靠后期 tonemap / LUT 找回已过裁高光 | 做不到 | 管线限制：HDR 高光在 vrad 后段已裁，后期只做映射 |
| BSP 后置打补丁（投影灯 / 精灵）持久化到下次生成 | 做不到自动持久化 | 管线限制：补丁只改 BSP lump，不回写 VMF 源码；需进生成器才留得住 |
| 未跑 buildcubemaps 拿到准确反射 | 做不到 | 管线限制：反射球必须在引擎内构建，未跑时退回天空盒近似 |

---

## 4. 批次卡（3 波，按优先级串行）

> 总原则：每波只动可回滚的小步；编译 / 启游戏独占机器，留给主控调度；所有验收读数用 tool\r489_measure.py 同机位多帧取均值（口径见 0 节）。批次卡不含任何重做几何的改动。

### 波次一：参数与烘焙档复核（不动几何、不动材质 VMT）

#### W1-1 cruise 样板关 vrad 提档 final（先 c1 一关）

- 文件位置：tool\gen_cruise.mjs:42（LIGHTQ 开关）、1237-1239（radArgs 分支）。
- 具体改法：样板关 c1 以 `--lightq final` 走 `-final -bounce 2 -both`；c2/c3 暂留 fast 做对照。若要把同档推广到 coord2map 系 / maze，参照同一分支在 coord2map.mjs:9332、gen_skyisle.mjs:578 加开关（本波不改）。
- 验收数值：甲板 ROI（r489_measure.py 新 ROI 420,200–880,232）亮度由 54.3（reports\r492:13）抬到 ≥70；暗部占比 ≤35%；同机位两帧亮度差 ≤8 点（对齐 R429 噪声口径）；vrad 日志 0 leak / 0 ERROR。
- 回滚方式：LIGHTQ 改回 fast；BSP 用本轮 .bak 或上一代 r491f 定版（reports\r491f:65-67 记录三关 BSP 体积）覆盖；VMF 不被本档改动污染。
- 预计耗时：单关 vrad 数分钟（fast 约 46 秒基数，gen_cruise.mjs:1236）+ 同机位拍照读数 10 分钟。

#### W1-2 lightmap 密度分级：重点面 32→16

- 文件位置：tool\lib\vmf.mjs:59（默认 32）、90-105（side 写 lightmapscale）、122/269（mats.lightmap 覆盖）。
- 具体改法：只把玩家动线、露天甲板、受光外墙列入覆盖，lightmapscale 16；大面墙体 / 顶面保持 32。先在 island c1 或 cruise c1 样板验证，不铺全量。
- 验收数值：阴影边缘方块感同机位肉眼对照改善；lightmap 数据体积增幅 ≤25%（未验证基线，方法：对比前后 BSP 体积与 vrad 日志 lightmap 段）；无新增 leak。
- 回滚方式：删除 mats.lightmap 覆盖，回默认 32；VMF 重新生成即可还原。
- 预计耗时：源码改动 0.5 小时；样板编译 + 拍照 0.5 小时。

#### W1-3 metro 地下灯位清洗路径复核（防 R394 复发）

- 文件位置：tool\coord2map.mjs:9295-9299（removeLeakedSubwayProps 的 dropUndergroundLights 开关）；历史根因见 r88:19（R394）。
- 具体改法：复核 metro 分支 `dropUndergroundLights` 取值为 false；出图后抽查 VMF 内 origin z<0 的 light / light_spot 数量，确认地下段未被清空。
- 验收数值：metro c1/c2/c3 出生机位亮度入 90–170 带；暗部占比 ≤35%；探针统计地下灯位 >0（对照 R394 修复前「只剩两竖井各 2 盏」）。
- 回滚方式：恢复源码原开关默认值；VMF 重生成。
- 预计耗时：0.5 小时（不含编译排队）。

#### W1-4 tonemap 曝光区间逐关复核

- 文件位置：tool\coord2map.mjs:4950-4961（toneMax/toneMin/tonemap 连线）；tool\gen_cruise.mjs:959-983（cruise 三关 EXPOSURE）。
- 具体改法：对当前过裁偏高或偏暗的关，只调 SetAutoExposureMin/Max 两个数；不联动改光源强度。现状覆写：metro c1/c2 0.80、island c1 0.72、wheat 0.75、highrise 0.35/1.6（build_type_campaign.ps1:197、204、216-228）。
- 验收数值：过曝裁剪率 ≤10%；亮度目标带 140–170（下限 60）；PercentBrightPixels 维持 cruise 0.5 / 其余 5 的现口径。
- 回滚方式：参数回退到上一代默认；记录每关改前改后值。
- 预计耗时：每关 10–15 分钟（含同机位两帧读数）。

### 波次二：材质响应与反射补强（不改世界几何）

#### W2-1 湿面 / 金属面 phong 与 envmap 复核

- 文件位置：tool\gen-textures.mjs:421-433（deck_wet 的 phong/envmap 键块）；游戏侧 materials\coord2map\deck_wet.vmt:5-11。
- 具体改法：确认 deck_wet 保留 $phong 1 / exponent 9 / boost 1.6 / fresnel [0 0.42 1] 与 $envmap env_cubemap；其余湿面（如有）按同块补；不新增无 cubemap 的反射面。
- 验收数值：甲板高光边缘密度 ≥0.03；湿面在斜光下有可见高光带；无材质缺失报错。
- 回滚方式：VMT 备份 .bak.r494 还原；gen-textures.mjs 的 VMT_EXTRA 块回退。
- 预计耗时：0.5 小时 + 拍照对照。

#### W2-2 UnlitGeneric 大面排查

- 文件位置：15 个 Unlit VMT 清单见 2.3；源码生成侧对应 tool\gen-textures.mjs:453-467（VMT 模板）与 gen_cruise.mjs:108、149（sea_gradient 渐变墙）。
- 具体改法：逐个确认 Unlit 面是否为标识 / 精灵 / 云板这类小面积自发光用途；发现大面世界墙体被挂 UnlitGeneric 时，改回 LightmappedGeneric；sea_gradient 已停用，确认无引用残留。
- 验收数值：大面（墙面 / 地面 / 甲板）UnlitGeneric 引用数为 0；画面无自发光平色块。
- 验证方法（未验证项收口）：遍历 VMF 引用材质名，反查 VMT  shader 类型；不能只看 VMT 目录计数。
- 回滚方式：材质名改回原引用；VMT 备份还原。
- 预计耗时：1 小时。

#### W2-3 补 env_cubemap 点位（wheat / highrise / metro）

- 文件位置：coord2map.mjs:1736、2461、3378、3392（既有 cubemap 写法参照）；现状探针：wheat 0、highrise 0、metro 1、island 13。
- 具体改法：在玻璃 / 金属反射面集中的每片区补 1 个 env_cubemap，cubemapsize 沿用源码默认或 128；点位离地约 48–64（玩家视线高，coord2map.mjs:1736、2461 注释）。
- 验收数值：补点后反射面不再发空 / 死黑；buildcubemaps 后无 cubemap 构建报错；BSP 体积增幅记录在案。
- 回滚方式：删新增 env_cubemap 实体；VMF 重生成。
- 预计耗时：源码 0.5 小时 + 构建反射球排队。

### 波次三：运行期投影与假体积光试点（只做样板，不进默认链）

#### W3-1 env_projectedtexture 单盏样板

- 文件位置：后置脚本 tool\add_projected_lights.py:15-34（实体模板）；cookie 生成 tool\make_lightcookie.py；生成器源码当前无该实体。
- 具体改法：选一条巷道或舱口，先挂 1 盏 env_projectedtexture（lightfov 70、farz 900、brightness 2.5、暖色 255 214 176、cookie effects/mz_lightcookie，shadowdepth 0）；观察光斑与投影面贴合度。
- 验收数值：样板机位可见明确光斑；同场景帧率损失实测记录（未设固定阈值，先测基线再对比）；静态 lightmap 无串光污染。
- 回滚方式：从 BSP 实体 lump 删除该实体；因脚本不改 VMF，重新生成即清除。
- 预计耗时：0.5 小时搭样 + 拍照。
- 管线提醒：若验证有效，必须把实体写回生成器源码才能跨代保留（见 3.1 表）。

#### W3-2 假光柱 / 光带 sprite 样板

- 文件位置：参照 tool\add_light_glow.py、add_sprites.py、add_ceiling_strips.py；生成器内 light_spot 参照 coord2map.mjs:3460、4269、4646。
- 具体改法：在舱口 / 甲板檐口加小面积半透明 sprite 光柱，或薄渐变笔刷片；色温与相邻灯带一致。
- 验收数值：暗舱入口 / 甲板边缘可见光带引导；近看不读成纸片；无 Unlit 大面新增。
- 回滚方式：删精灵 / 面片实体；VMF 重生成还原。
- 预计耗时：0.5–1 小时。

#### W3-3 手电 / 批量投影评估（本波只出结论，不改图）

- 文件位置：无源码入口；对照本报告 3.1 与档位 C 限制。
- 具体改法：不实施。仅评估两项：① 战役内启用幸存者手电的玩法与引擎前提；② 投影灯批量上限（按 fill-rate 与实体数）。
- 验收产出：一页结论写清「可否启用、代价、是否需要改生成器」；不产生 BSP 改动。
- 回滚方式：无改动即无需回滚。
- 预计耗时：0.5 小时调研。

---

## 附：证据索引（本轮已读 / 已核）

- 构建链与档位：tool\build_all_15maps.ps1:10、32-37、72-91；tool\build_type_campaign.ps1:374-378、185-208、216-228；coord2map.mjs:9311-9342；gen_cruise.mjs:1229-1241；gen_skyisle.mjs:576-578。
- 光照实体源码：coord2map.mjs:4894-4992；gen_cruise.mjs:923-999；gen_skyisle.mjs:360-387；make_maze_alone.py:121-186、1819-1821、2038、2058、2272。
- 材质键：tool\gen-textures.mjs:421-467；游戏侧 materials\coord2map\deck_wet.vmt:5-11。
- 历史亮度 / 口径：reports\r88_autopilot_state.md:19（R394/R398）、29（R423）、31（R425）、33-35（R427/R429）、225（R480）、232-234（R480 二轮）、266-269（R489 M3）；reports\r492_deck_metric_fix.md:13、31-44、67；reports\r491f_sea_horizon_fix.md:7-15、65-67；reports\r475_ruler_ab.md:34；reports\r88_goal_queue.md:9。
- 探针方法：本报告附带探针思路——VMF 内按 `"classname" "<实体名>"` 全局计数，抽 light_environment 块取 angles/pitch/_light/_ambient，正则统计 `"lightmapscale" "<值>"` 直方图；VMT 侧统计 UnlitGeneric / $phong / $envmap / $color2 / $bumpmap 命中数。
