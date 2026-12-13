# R517 设计与美术圣经 · 美术侧（A 系列规则）

日期：2026-12-11
范围：构图 / 色彩脚本 / 光照层级 / 材质语言 / 尺度与细节密度 / 天空盒与天气可读性 / 反例库。
接口说明：战斗房间、走廊卡点、视线切割、尸潮节拍、安全屋节奏由设计侧 D 系列条目负责，本文不重复，仅在需要处标注「见设计侧 D 系列」。
单位基准：1 u ≈ 1 inch = 2.54 cm，1 m = 39.37 u（换算式见 `r517_design_B_engineering.md` 第 58 行；VDC Dimensions 页同时记录了几何 16u=1ft 的另一套口径，本工程统一采用 1u=1in 以便与人脚尺度对齐）。
现状基线（全部来自本机只读审计 `D:\L4D2_Work\_r517\map_audit_15.json`，15 张 VMF）：材质家族 family_count 为 maze 3/4/3、island 6、wheat 5/6/7、highrise 6、metro 6；unique_models 为 maze 10–19、island 42、wheat 32–48、highrise 77–80、metro 59–68；light 实体数 maze 93–134（无 env_fog_controller）、island 25–28、wheat 17–88、highrise 131–136、metro 134–169；全部 15 图 env_projectedtexture=0。下文阈值一律按此现状做增量，不照官方图定量。
格式：`A编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据(带单位阈值) | 反例`。

---

## 一、构图（C 段：把机位、遮挡、框、剪影落到 VMF 里的几何面）

> 总原则（来源：Level Design Book, Composition, https://book.leveldesignbook.com/process/blockout/massing/composition.md ）：游戏构图分「空间构图」（3D 大格局的层级、地标、远景）与「镜头构图」（2D 画面），前者优先；「引导线/三分法」属摄影镜头手段，只能用于定场与取景，不能当导航机制——玩家不会按你画的线走，导航由布局（通道宽窄、掩体、地形高差）承担。

| 编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据（带单位阈值） | 反例 |
|---|---|---|---|---|---|---|
| A01 | 定场机位高度 | 安全屋出口/首个开阔处的定场观察点放在玩家视线高度，开场不做航拍 | VDC Dimensions（玩家站立视线 64u）https://developer.valvesoftware.com/wiki/Dimensions ；LDB Composition | 全部 6 类 | 定场机位 eye 高度 56–72u（默认 64u）；如需俯视开场可抬到 96–120u，但不得超过 160u；机位距首个路标 200–600u | 把出生点放在 3000u 高空俯瞰全图，玩家落地前无空间参照 |
| A02 | 三分法定场 | 定场画面把首个路标/救援目标放在横竖三分线交点附近，不居中对称 | Wikipedia, Composition (visual arts)（rule of thirds 节）https://en.wikipedia.org/wiki/Composition_(visual_arts) ；LDB Composition | 全部 6 类 | 目标中心偏离最近三分线交点 ≤10% 画幅；画面左右权重差（亮部面积比）≤1.6:1；禁止绝对居中（主体占中央 1/3 方块） | 把路标摆在画面正中央、左右完全对称，像产品宣传照 |
| A03 | 前景遮挡占比（定场） | 定场镜头用前景植被/门框/车壳压一个角，制造景深但不封死通道 | LDB Composition（空间层级：密度对比）；摄影教材通用前景构图 | 全部 6 类 | 定场机位前景遮挡占画面 15–30%；遮挡物最近边距机位 60–150u；遮挡不得越过通道中心线 | 前景绿植铺满下半屏 50% 以上，通道被压成缝 |
| A04 | 前景遮挡占比（卡点/巷段） | 走廊、篱径、桥面段用两侧夹墙/车壳做 25–40% 前景夹持，强化通行压迫感 | LDB three-point lighting 页（layout 本身是照明与取景工具）https://book.leveldesignbook.com/process/lighting/three-point.md | maze / metro / bridge / highrise | 夹道段前景（近墙/车壳/篱面）占画面 25–40%；夹墙净宽 120–220u（对照设计侧通道宽度）；两侧夹持物高度差 ≤40u | 通道两侧全开放、无夹持，镜头像在广场里散步 |
| A05 | 框景（门洞/桥塔/骑楼） | 用现成洞口（门、桥塔、骑楼廊柱）做左右竖线把目标框在框内，框来自几何面不靠贴图 | LDB Composition（landmark 必须有用）；LDB D6 Focal frame（两盏相邻灯框住入口）https://book.leveldesignbook.com/process/lighting/d6-lighting.md | bridge / highrise / metro / island / maze | 框体左右竖线落在画面左、右三分线附近（偏离 ≤5% 画幅）；框内目标位于框体垂直中线偏上 1/3；框开口净宽 ≥240u（门）/ ≥400u（桥塔间） | 贴一张"画框"贴图在墙上冒充框景，身后没有可进入空间 |
| A06 | 剪影（逆光轮廓） | 终局/定场用逆光把主体压成剪影，靠地平线亮边交代轮廓，不依赖面部细节 | LDB Lighting for darkness（rim light 强调剪影）https://book.leveldesignbook.com/process/lighting/darkness.md ；Wikipedia Lighting ratio https://en.wikipedia.org/wiki/Lighting_ratio | bridge / island / highrise / wheat | 主体面照度与背景地平线照度比 ≤1:3（背景更亮）；剪影轮廓连续无断口 ≥3m（118u）；剪影只用于定场与终局，不用于室内战斗段 | 逆光段把主体正面也打亮成平光，剪影消失，变成证件照 |
| A07 | 引导线（仅定场，不承担导航） | 车道线、车辙、栏杆、主缆可在定场画面里向远方收敛，但不得当作引导玩家的机制 | LDB Composition（"Leading lines are bullshit"节：任何走廊透视都会收敛，线条不引导视线）https://book.leveldesignbook.com/process/blockout/massing/composition.md | bridge / wheat / island | 主通道两边沿在 400u 内收向同一消失区即可；禁止用标线/箭头/光束做唯一方向提示；方向引导靠通道加宽、高差、灯光（见 A18） | 在地面画一排发光箭头、以为玩家会顺着走，实际仍会迷路 |
| A08 | 远景（vista）先于竞技场 | 复杂竞技场/终局前先给一个能看见全场的远景段，让玩家提前形成战术预期 | LDB Composition（vista：exceptionally deep scene composition；approach：path with vista）https://book.leveldesignbook.com/process/blockout/massing/composition.md | 全部 6 类 | 竞技场前 150–500u 设一处高台/坡/出口，可见到 ≥60% 竞技场面积；观察点到竞技场地面高差 40–160u；远景段不刷怪（战斗节拍见设计侧 D 系列） | 玩家一开门直接进 Tank 房，无任何预判视野 |

---

## 二、色彩脚本（6 类 × 3 时段，主/辅/强调三色 RGB+hex，可落进 light_environment / env_fog_controller / VMT $color）

> 总原则（来源：Pixar 色彩脚本概念，Khan Academy · Pixar in a Box 课程 https://www.khanacademy.org/computing/pixar ；LDB texturing「Gather a palette」https://book.leveldesignbook.com/process/env-art/texturing.md ）：色彩脚本是按剧情推进给每段场景定主色/辅色/强调色的序列，不是单张配色图。下表 RGB 为生成器起始建议值（非官方实测），上机后按 VRAD 试调；落地键：`light_environment._light`（直射阳光色）、`light_environment._ambient`（天光漫射色）、`env_fog_controller.fogcolor`（雾色）、VMT `$color`（材质染色，仅 LightmappedGeneric/UnlitGeneric 支持）。
> 通用推移（安全区→中段→终局）：安全区冷/中性、低饱和（安全）→ 中段主色饱和推进、辅色过渡 → 终局强调色转暖/转警戒色。每类在表下写一条本类色相顺序。

### 2.1 island（礁岛/海岸）
| 时段 | 主色 RGB / hex | 辅色 RGB / hex | 强调色 RGB / hex | 落地 |
|---|---|---|---|---|
| 昼 | 海蓝 46,134,168 #2E86A8 | 植被绿 127,176,105 #7FB069 | 沙滩金 232,217,160 #E8D9A0 | _light 略偏青；fogcolor 浅青 #A8D0D8 |
| 昏 | 橙 224,138,75 #E08A4B | 灰蓝 74,107,138 #4A6B8A | 落日金 245,200,110 #F5C86E | _light 暖橙；_ambient 冷灰蓝 |
| 夜 | 深蓝 27,42,58 #1B2A3A | 灰蓝 51,65,92 #33415C | 月光银蓝 127,168,201 #7FA8C9 | _light 低强度冷蓝；fogcolor 深蓝灰 |
色相推移：安全区浅青 #2E86A8 → 中段礁岩褐绿过渡 → 终局沉船/残骸暖锈 #B0603A 强调。

### 2.2 wheat（麦田/乡野）
| 时段 | 主色 RGB / hex | 辅色 RGB / hex | 强调色 RGB / hex | 落地 |
|---|---|---|---|---|
| 昼 | 麦金 217,166,62 #D9A63E | 叶绿 107,142,78 #6B8E4E | 土路褐 140,90,43 #8C5A2B | _light 偏暖黄；fogcolor 奶白 #E8E0C8 |
| 昏 | 烧橙 226,121,58 #E2793A | 灰褐 90,81,72 #5A5148 | 麦芒金 242,184,80 #F2B850 | _light 橙；_ambient 紫灰 |
| 夜 | 暗棕 46,42,36 #2E2A24 | 暗橄榄 64,69,46 #40452E | 枯麦黄 184,160,90 #B8A05A | _light 极弱；fogcolor 暗黄绿 |
色相推移：安全区麦金 #D9A63E → 中段土路褐 #8C5A2B 穿插 → 终局农舍/谷仓深褐红 #6E3A28 强调。

### 2.3 maze（篱径/巷道迷宫）
| 时段 | 主色 RGB / hex | 辅色 RGB / hex | 强调色 RGB / hex | 落地 |
|---|---|---|---|---|
| 昼 | 篱绿 74,107,58 #4A6B3A | 土路黄褐 138,122,85 #8A7A55 | 警示红橙 176,74,50 #B04A32 | _light 中性；fogcolor 淡绿灰 #C8D0B8 |
| 昏 | 土黄褐 107,90,58 #6B5A3A | 暗绿 62,74,50 #3E4A32 | 暮橙 208,138,74 #D08A4A | _light 暖；_ambient 冷绿 |
| 夜 | 暗墨绿 30,36,24 #1E2418 | 灰绿 46,53,38 #2E3526 | 灯黄 216,176,96 #D8B060 | _light 近 0；强调靠局部 light（见 A18） |
色相推移：安全区篱绿 #4A6B3A → 中段夹道黄绿收窄 → 终局中心空地暖灯 #D8B060 强调。

### 2.4 highrise（在建高层/中庭）
| 时段 | 主色 RGB / hex | 辅色 RGB / hex | 强调色 RGB / hex | 落地 |
|---|---|---|---|---|
| 昼 | 混凝土灰 154,168,176 #9AA8B0 | 玻璃蓝 62,90,120 #3E5A78 | 塔吊橙 200,106,58 #C86A3A | _light 中性白；fogcolor 灰 #C8CED2 |
| 昏 | 暖灰 176,118,74 #B0764A | 蓝灰 74,85,104 #4A5568 | 落日橙 232,160,74 #E8A04A | _light 橙金；_ambient 蓝紫 |
| 夜 | 近黑灰 20,24,31 #14181F | 深蓝灰 36,46,58 #242E3A | 窗灯蓝 111,168,216 #6FA8D8 | _light 弱冷；强调靠室内 light（见 A18） |
色相推移：安全区混凝土灰 #9AA8B0 → 中段钢结构蓝灰过渡 → 终局天台塔吊橙/窗灯 #C86A3A·#6FA8D8 强调。

### 2.5 metro（地下站台/隧道）
| 时段 | 主色 RGB / hex | 辅色 RGB / hex | 强调色 RGB / hex | 落地 |
|---|---|---|---|---|
| 昼 | 混凝土灰 110,106,96 #6E6A60 | 钢轨冷蓝 58,74,90 #3A4A5A | 信号红 176,58,46 #B03A2E | _light 无（地下）；靠 light 阵列 |
| 昏 | 暖灰褐 90,82,72 #5A5248 | 冷蓝灰 52,64,76 #34404C | 暖灯橙 216,160,74 #D8A04A | 站台两端暖灯，中段冷蓝 |
| 夜 | 黑灰 22,24,28 #16181C | 深灰蓝 38,44,52 #262C34 | 灯管黄 232,192,96 #E8C060 | 灯管 3–5m 一节；信号灯红点缀 |
色相推移：安全区站台灰 #6E6A60 → 中段隧道冷蓝 #3A4A5A 压暗 → 终局出口暖黄 #E8C060 强调。

### 2.6 bridge（公路桥/江面）
| 时段 | 主色 RGB / hex | 辅色 RGB / hex | 强调色 RGB / hex | 落地 |
|---|---|---|---|---|
| 昼 | 钢灰 122,130,136 #7A8288 | 江天蓝 74,107,138 #4A6B8A | 栏红 192,57,43 #C0392B | _light 中性；fogcolor 江灰 #B8C4CC |
| 昏 | 暖褐 200,122,74 #C87A4A | 暮蓝 62,78,98 #3E4E62 | 落日金 232,176,96 #E8B060 | _light 橙；_ambient 蓝紫 |
| 夜 | 墨灰 18,22,28 #12161C | 深蓝灰 34,42,52 #222A34 | 桥灯黄 240,192,96 #F0C060 | _light 弱；灯杆 light 阵列（见 A18） |
色相推移：安全区引桥钢灰 #7A8288 → 中段桥面车壳杂色过渡 → 终局停机坪/桥头暖金 #E8B060 强调。

| 编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据（带单位阈值） | 反例 |
|---|---|---|---|---|---|---|
| A09 | 三色配比 | 每段场景主色占 ≥60% 面积、辅色 25–35%、强调色 ≤10%，强调色只点在目标物上 | LDB texturing（gather a palette）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 主色面 ≥60%；强调色只出现在 ≤3 个目标物/段；强调色不铺满通道地面 | 全段铺 5 种高饱和色平摊，无主次 |
| A10 | 雾色随主色 | fogcolor 取该时段主色的降饱和灰版，与 _light 同冷暖，禁止中性灰压全场 | VDC light_environment（"fog will look wrong if env_fog_controller settings don't correspond to the skybox"）https://developer.valvesoftware.com/wiki/Light_environment | 全部 6 类 | fogcolor 与 _light 色相差 ≤30°；fogcolor 饱和度 ≤主色 50%；禁止 R=G=B 中性灰雾 | 用 128,128,128 中性灰雾盖一切，蓝天绿林全发灰 |
| A11 | 材质染色克制 | 需要变色的面用 VMT $color 染，同一族材质染色不超过 2 个色阶 | LDB texturing（repeat 与 uniqueness）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | $color 只用于强调色面；同族相邻材质明度差 ≤30%；禁止每面单独染色 | 同一批墙每面一个色，像彩色方块墙 |
| A12 | 夜段不压暗贴图 | 夜段靠灯降低照度造暗感，不许把 albedo 贴图烤黑 | LDB darkness（"don't rely on dark albedo textures to darken the scene; let the lights create darkness"）https://book.leveldesignbook.com/process/lighting/darkness.md | metro / highrise / island / bridge | 夜段贴图 albedo 与昼段同源；暗感由 _light/_ambient 衰减实现；贴图明度不低于昼段 70% | 把墙体贴成深褐近黑，白天夜里都黑，无法重打光 |
| A13 | 色相推移连续 | 相邻区段主色色相差 ≤40°，不跳色；安全区到终局按上面各条推移，不在中段突变 | Pixar 色彩脚本（Khan Academy · Pixar in a Box）https://www.khanacademy.org/computing/pixar | 全部 6 类 | 相邻段 _light/主色色相差 ≤40°；全图主色环跨度 ≤180°；终局强调色与安全区形成对比即可 | 安全区冷蓝、下一段突然品红，无过渡 |
| A14 | 时段一致性 | 同一关只选一个时段（昼/昏/夜），_light、_ambient、fogcolor、env_sun 必须同属一套，不混昼光夜雾 | VDC Outdoor areas（light_environment/env_sun/shadow_control 三者配合）https://developer.valvesoftware.com/wiki/Outdoor_areas | 全部 6 类 | 一关一套时段参数；禁止昼 _light 配夜 fogcolor；切换时段需重配整套三色 | 白天太阳配午夜蓝雾，物理矛盾 |
| A15 | 安全区低饱和 | 安全屋/出生区主色饱和度比中段低 ≥20%，传达"安全" | Pixar 色彩脚本概念；LDB storytelling（环境叙事：安全区与危险区的视觉反差）https://book.leveldesignbook.com/process/env-art/storytelling.md | 全部 6 类 | 安全区主色饱和度 ≤中段 80%；安全区不出现强调红橙；安全区照度平稳无大起伏 | 安全屋涂成高饱和警示红，和终点一样紧张 |

---

## 三、光照层级（key / fill / bounce / 雾 / 体积光，只写 L4D2(Source 2009) 做得到的手段）

> 可实现手段白名单（来源：VDC 各实体页）：`light_environment`（直射太阳+天光漫射，整图唯一）、`env_sun`（仅天空辉光 sprite，不参与照明）、`shadow_control`（动态阴影颜色/方向/衰减）、`light` / `light_spot`（编译期静态灯，_light/_distance/_constant/_linear/_quadratic）、`env_fog_controller`（体积雾）、`env_projectedtexture`（实时投影纹理灯，最贵）、`_lightHDR/_ambientHDR/_lightscaleHDR`（HDR 覆盖）。
> 做不到、禁止写入需求的：独立 GI 反弹实体、实时体积光束/godray、后期 bloom 调色、动态全局曝光（L4D2 无后处理链）。

| 编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据（带单位阈值） | 反例 |
|---|---|---|---|---|---|---|
| A16 | key 主光 | 室外主光用 light_environment._light（太阳），室内主光用 1–2 盏主 light；key 为全场唯一主导方向 | LDB three-point（key 为 dominant 主光源）https://book.leveldesignbook.com/process/lighting/three-point.md ；VDC light_environment https://developer.valvesoftware.com/wiki/Light_environment | 全部 6 类 | 室外全图仅 1 个 light_environment；室内主灯每间房 ≤2 盏；key 方向角全场一致 | 房间里 4 盏灯各朝一个方向，没有主光 |
| A17 | key:fill 亮度比 | key 比 fill 亮 3:1–5:1，暗部不死黑 | Wikipedia Lighting ratio（(key+fill):fill，200:100=3:1、800:200=5:1）https://en.wikipedia.org/wiki/Lighting_ratio ；LDB three-point（fill 用 ambient+隐形柔光点）https://book.leveldesignbook.com/process/lighting/three-point.md | 全部 6 类 | key:fill 照度比 3:1–5:1；fill 由 _ambient + 房间内 dim light 承担；暗部仍可辨认地面纹理 | key:fill=1:1 平光，或 fill=0 全死黑 |
| A18 | fill 补光落点 | 补光（dim light）放在房间中部/檐下，不打上天花板；巷道段用低强度点灯补两侧墙根 | LDB three-point（fill：ambient+空中柔点灯，避免溅到天花）https://book.leveldesignbook.com/process/lighting/three-point.md | metro / highrise / maze / bridge | 补光 _light 亮度为主灯 25–35%；补光灯距地 96–144u；补光光斑中心落在墙面/地面，不朝天 | 补光灯装在灯槽朝上打亮整片天花，浪费 |
| A19 | bounce 间接光（近似） | Source 无独立反弹实体，VRAD 间接光靠材质 $reflectivity 与 _ambient 近似；背光面用 dim light 补到可见 | VDC Light（_light/_distance/attenuation；$reflectivity 控制面反射）https://developer.valvesoftware.com/wiki/Light/en ；LDB three-point | 全部 6 类 | 背光面相对 key 照度 ≥15%；禁止出现纯黑贴墙面；间接感靠 _ambient 色偏暖/冷，不写"反弹灯" | 在 VMF 里放一个叫 bounce_light 的实体——引擎没有该实体 |
| A20 | 雾档位（远郊/远海） | 远郊、远海大景用浅雾拉开纵深，fogstart 2000–4000u、fogend 12000–20000u，fogmaxdensity ≤0.4 | VDC env_fog_controller（fogcolor/fogstart/fogend/fogmaxdensity 键）https://developer.valvesoftware.com/wiki/Env_fog_controller ；档位为本工程设计建议 | island / wheat / bridge | fogstart 2000–4000u；fogend 12000–20000u；fogmaxdensity ≤0.4；主通道在 fogend 内全程可见 | 远海用近雾，1000u 外全白，对岸看不见 |
| A21 | 雾档位（城市/桥面） | 城市与桥面中雾，fogstart 1500–3000u、fogend 8000–14000u，fogmaxdensity ≤0.5 | 同上 VDC env_fog_controller；档位为本工程设计建议 | highrise / bridge / metro 出口 | fogstart 1500–3000u；fogend 8000–14000u；fogmaxdensity ≤0.5；不遮主通道 | 桥面雾压到 800u 内，车灯都看不见 |
| A22 | 雾档位（室内隧道） | 隧道/室内只用淡雾或不用雾，fogstart 400–1200u、fogend 3000–6000u，fogmaxdensity ≤0.3 | 同上；档位为本工程设计建议 | metro / maze 室内段 | fogstart 400–1200u；fogend 3000–6000u；fogmaxdensity ≤0.3；现状 maze 三关无 env_fog_controller，新增不得超过此档 | 隧道灌满浓雾，3m 外不见人 |
| A23 | env_projectedtexture 限额 | 投影纹理灯全图 ≤2–3 盏，只用于招牌/应急灯/洞口光斑，不做主照明 | VDC env_projectedtexture（"most expensive light entity, use sparingly"；lightcolor/lightfov/nearz/farz）https://developer.valvesoftware.com/wiki/Env_projected_texture | 全部 6 类 | 全图 ≤3 盏；每盏 farz ≤1500u；现状 15 图为 0 盏，新增须逐个登记；禁止用它铺光 | 走廊每隔 300u 放一盏投影灯，帧率崩 |

---

## 四、材质语言（表面故事 + 色彩锚点 + 家族共存；每类 ≥8 家族）

> 现状基线（`r517_texture_audit.md`）：全库 55 份 VMT 去重 $basetexture 仅 8 个；8 张 loose VTF 全为 BGR888 24bpp 无 alpha 无 DXT；136 张 pak 内嵌 VTF 全是 32×32 cubemap。本类目标：每类场景 ≥8 个材质家族（现状 maze 仅 3 个，为首要补强项），家族内允许的表面状态见下表。

### 4.1 材质家族总表（6 类各自 8–10 家族 + 允许表面状态）
> 表面状态标注：新=全新；旧=老化；磨=磨损露底；污=污渍/积水痕；裂=开裂；涂层=油漆/涂层剥落；锈=锈蚀；潮=潮湿反光；风=风化发白；苔=苔藓/植物附着。

**island（礁岛海岸）8 家族：**
1. 礁岩（粗面火山/珊瑚岩）：旧/风/苔/潮；2. 沙滩（细沙）：新/旧/潮（水线痕）；3. 海水（Water 材质 ocean_deep）：旧/潮；4. 木栈道/渔船板：旧/磨/裂/涂层（漆剥落）；5. 礁上金属件（缆桩/锚）：锈/潮/旧；6. 棚屋抹灰墙：旧/污/裂/涂层；7. 棕榈/灌丛（nature）：旧/苔；8. 滩涂碎石：旧/潮/污。
色彩锚点：礁岩褐绿 #6B6048、海水青 #2E86A8。

**wheat（麦田乡野）8 家族：**
1. 麦田作物（nature，齐腰高）：旧/风；2. 土路（压实泥土）：旧/污/潮（车辙）；3. 干草垛（hay_bail_stack）：旧/磨；4. 农舍木板墙：旧/磨/裂/涂层；5. 瓦/铁皮屋顶：锈/旧/风；6. 谷仓混凝土基座：旧/污/裂；7. 金属农机/水塔：锈/涂层；8. 田间灌丛/林带（nature）：旧。
色彩锚点：麦金 #D9A63E、土路褐 #8C5A2B。

**maze（篱径/巷道）8 家族：**
1. 绿篱（nature 密植墙）：旧/苔/磨（修剪面）；2. 小径泥土/碎石：旧/污；3. 旧砖墙：旧/裂/污/风；4. 石板/混凝土步道：磨/裂/旧；5. 金属栅栏/架：锈/旧；6. 木门/棚板：旧/磨/裂；7. 路灯杆：锈/涂层；8. 地被草本（nature）：旧。
色彩锚点：篱绿 #4A6B3A、土路黄褐 #8A7A55。

**highrise（在建高层）9 家族：**
1. 现浇混凝土（柱/墙/板）：旧/污/裂/风；2. 钢结构（梁/柱/塔吊）：锈/涂层/旧；3. 玻璃幕墙（网格）：旧/潮（尘）；4. 安全网/防护板：旧/污；5. 木模板残留印：旧/磨；6. 脚手架管材：锈/旧；7. 楼梯/踏步混凝土：磨/裂；8. 管材/线缆槽：旧/锈；9. 中庭地坪（环氧/磨石）：磨/污。
色彩锚点：混凝土灰 #9AA8B0、塔吊橙 #C86A3A。

**metro（站台隧道）9 家族：**
1. 站台混凝土（墙/地/柱）：旧/污/裂/潮（渗水痕）；2. 瓷砖贴面（墙面）：旧/裂/缺片/污；3. 钢轨/道床金属：锈/磨/旧；4. 站台边缘黄色安全线（涂料）：磨/旧；5. 管线/桥架（金属）：锈/旧；6. 顶棚抹灰/吊顶：旧/污/裂；7. 长椅/亭（金属+木）：锈/磨；8. 信号灯/标识牌：旧/涂层；9. 道碴/排水沟：旧/污/潮。
色彩锚点：混凝土灰 #6E6A60、信号红 #B03A2E。

**bridge（公路桥）10 家族：**
1. 沥青桥面（磨损车道）：旧/磨/污（油痕）/裂；2. 钢箱梁/桁架（金属）：锈/涂层/旧；3. 护栏金属梁柱：锈/磨/涂层；4. 混凝土护栏/缘石：旧/裂/污；5. 标线涂料（黄白）：磨/旧；6. 报废车辆车壳：锈/裂/涂层/污；7. 桥墩/承台混凝土：旧/潮/裂/风；8. 灯杆/电缆：锈/旧；9. 伸缩缝金属齿板：磨/锈；10. 江面/岸坡植被（nature）：旧/苔。
色彩锚点：钢灰 #7A8288、栏红 #C0392B。

| 编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据（带单位阈值） | 反例 |
|---|---|---|---|---|---|---|
| A24 | 表面故事顺序 | 每面磨损/污渍/裂缝必须有成因（风雨、踩踏、渗水、锈蚀方向），不做无来源的随机脏点 | LDB storytelling（environmental storytelling：空间暗示过去事件）https://book.leveldesignbook.com/process/env-art/storytelling.md | 全部 6 类 | 每面 ≥1 处有方向的痕迹（雨水下痕、踩踏磨面、锈水下流）；随机均匀污渍密度 ≤20% | 整面均匀撒点式污渍，像贴图滤镜 |
| A25 | 家族共存白名单 | 同场景允许并存的家族见上表，跨类硬组合（如海滩出现地铁瓷砖）禁止 | LDB texturing（world texture 可复用但须统一语境）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 单段场景材质家族 5–8 个（现状 3–7，目标 ≥8 于全关层面）；超出上表的家族须补来源说明 | 沙滩段铺地铁站白瓷砖、麦田段放玻璃幕墙 |
| A26 | 禁忌组合 | 抛光大理石+锈铁板、全新塑料+朽木、亮面车漆+裸露混凝土新鲜切面不得同框 | LDB texturing（材质年代感一致）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 同框材质新旧差不超过一个年代档；禁止"崭新主体配废墟环境"无交代 | 新车锃光瓦亮停在断壁残垣中间无原因 |
| A27 | 色彩锚点唯一 | 每类只设 1–2 个标志色材质（见 4.1 锚点），全关重复出现作为记忆点 | LDB Composition（landmark 唯一性）https://book.leveldesignbook.com/process/blockout/massing/composition.md | 全部 6 类 | 标志色材质全关出现 3–6 次；其余材质退为中性灰绿/灰褐；不新增第二个标志色 | 每段换一个标志色，玩家记不住 |
| A28 | 磨损分级一致 | 同一通路地面磨损程度沿行进方向渐变（入口磨最重，深处轻），不反向 | LDB texturing（wall texture 三段式：中部可重复、上下边缘细节）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 主通道 0–300u 磨损面占比 ≥60%，300–800u 降到 30–40%，>800u ≤20%；反向即反例 | 深处新路磨得比入口还亮 |
| A29 | 涂层剥落方向 | 油漆/涂层剥落从迎风/朝上/接缝处起，边缘不规则，不做规则方块掉漆 | LDB texturing（edge detail 强调面板接缝）https://book.leveldesignbook.com/process/env-art/texturing.md | highrise / bridge / wheat | 剥落边缘不规则边长差 ≥30%；起剥落点位于接缝/阳角/朝上面积 ≥80%；无规则矩形掉漆 | 墙面上贴几个正圆/正方掉漆块 |
| A30 | 潮湿反光克制 | 潮面只在低洼/水线/雨痕处用亮面，全段不做镜面湿墙 | LDB darkness（specular 增加夜感，而非整片提亮）https://book.leveldesignbook.com/process/lighting/darkness.md | island / metro / wheat / bridge | 潮亮面占该族材质 ≤15%；潮面集中在水线/低洼 200u 带；其余保持哑光 | 整段墙贴湿亮反光贴图，像贴了保鲜膜 |
| A31 | 材质家族补缺（现状） | maze 现状仅 3 家族，全关目标补到 ≥8；补的家族从 4.1 maze 表内取 | 本机审计 map_audit_15.json（maze family_count=3/4/3）；LDB texturing | maze 优先 | 新增家族须落 VMT+VTF 成对；不允许只改 $basetexture 名字；全关 family_count ≥8 | 把同一张混凝土贴图改三个名字冒充三家族 |

---

## 五、尺度与细节密度分级（1u=1in；人体参考物 + 近/中/远三档）

| 编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据（带单位阈值） | 反例 |
|---|---|---|---|---|---|---|
| A32 | 人体参考：玩家与门 | 以玩家 72u 高、视线 64u 为基准；住宅门 80u 高，商用/高挑门洞 96u，门洞净宽 32–36u | VDC Dimensions（玩家高/视线）https://developer.valvesoftware.com/wiki/Dimensions ；住宅门 80in 标准（Murphy Door, "How Tall Is a Door"）https://murphydoor.com/blogs/murphy-door-insights/is-a-door-7-feet-tall-8bv5jzm ；96in 为商用/高端档（UWG, Standard Interior Door Sizes）https://uwgco.com/resources/standard-interior-door-sizes/ | 全部 6 类 | 门高 80u（住宅）/96u（商用）；门洞净宽 32–36u；玩家 72u 高、eye 64u | 门做到 140u 高或 50u 高，比例失真 |
| A33 | 人体参考：台阶与护栏 | 台阶踢面 7–8u、踏面 11–12u；护栏 42–48u（IBC 42in 起步，游戏舒适加高）；扶手 34–38u | IBC 护栏 42in（SWW/ICC 摘要 PDF）；ADA/Access Board 踏步踢面 4–7in、扶手 34–38in（第5章）https://www.access-board.gov/ada-and-accessibility-standards/ ；JTG D81-2017 人行道栏杆 110cm=43.3u（见 r517_design_B_engineering.md 第24行） | 全部 6 类 | 踢面 7–8u；踏面 11–12u；护栏 42–48u；扶手 34–38u；临空侧必设护栏 | 踢面 12u 一步跨两级、护栏只到 24u |
| A34 | 人体参考：家具与设备 | 吧台/窗台 36u；桌高 30u；椅座 18u；轿车宽 ≈79u（2m）；层高 96–108u | 轿车 2m≈79u（r517_design_C_custom_bridge.md 第6行）；VDC Dimensions 常用物体表 https://developer.valvesoftware.com/wiki/Dimensions | 全部 6 类 | 桌 30u/椅座 18u/吧台 36u；层高 96–108u；车辆宽 75–85u | 桌子高 60u 像柜台、椅子 40u 高像王座 |
| A35 | 近景细节（1–3m） | 近景（39–118u）铺可看清的小细节：铆钉、砖缝、碎屑、贴纸，细节间距 ≤24u | LDB texturing（normal map 承载微观划痕）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 1–3m 内独立小细节间距 12–24u；≥3 类可辨认小物（碎屑/铆钉/标识） | 近景整面大平贴图，1m 内无任何可读细节 |
| A36 | 中景细节（5–15m） | 中景（197–591u）只放成簇的中物件：垛、箱、灯、路牌，簇间距 60–120u | LDB Composition（密度对比：开阔地被窄结构包围）https://book.leveldesignbook.com/process/blockout/massing/composition.md | 全部 6 类 | 5–15m 物件簇间距 60–120u；每簇 2–5 件；不铺单颗碎物 | 中景均匀撒单件杂物，远看像芝麻点 |
| A37 | 远景细节（30m+） | 远景（≥1181u）只保留大色块与轮廓线，不铺碎细节，靠剪影与色块读形 | LDB darkness（远景靠剪影与地平线）https://book.leveldesignbook.com/process/lighting/darkness.md | island / bridge / highrise / wheat | 30m+ 不出现 <48u 的独立碎物；远景仅保留 ≥120u 的大件/色块；禁止远景重复堆模型 | 把近处模型复制一摞到远景，近大远小全乱 |

---

## 六、天空盒与天气可读性

| 编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据（带单位阈值） | 反例 |
|---|---|---|---|---|---|---|
| A38 | 三实体方位一致 | light_environment / env_sun / shadow_control 的 Pitch、Yaw 必须相同，env_sun 只放辉光不照明 | VDC Outdoor areas（三者配套、同 angles）https://developer.valvesoftware.com/wiki/Outdoor_areas ；VDC light_environment https://developer.valvesoftware.com/wiki/Light_environment | 全部 6 类室外段 | 三实体 angles Pitch/Yaw 逐项相同；env_sun 不调亮度参数；缺 shadow_control 动态阴影会错 | 三实体朝向各写各的，影子与太阳方向打架 |
| A39 | 太阳方位与雾色同源 | env_sun 辉光位置、_light 方向、fogcolor 冷暖必须同套；太阳在左则高光在左 | VDC light_environment（fog 须与 skybox 对应）https://developer.valvesoftware.com/wiki/Light_environment | 全部 6 类室外段 | _light 方位角与 env_sun sprite 方位一致；fogcolor 与 _light 同冷暖（色相差 ≤30°，同 A10）；高光面与背光面分布符合该方位 | 太阳在右侧，建筑左侧反而被打亮 |
| A40 | 天气可读性底线 | 雨/雾天不许整屏发灰，主通道可辨认距离 ≥1500u（约 38m），fogmaxdensity ≤0.5 | VDC env_fog_controller（fogmaxdensity 上限键）https://developer.valvesoftware.com/wiki/Env_fog_controller ；LDB darkness（暗而可读）https://book.leveldesignbook.com/process/lighting/darkness.md | 全部 6 类 | 主通道 1500u 内可辨认地面与掩体轮廓；fogmaxdensity ≤0.5；雨天用 func_precipitation 降水，不拿雨代替雾 | 雨雾天 300u 外全灰，玩家不知往哪走 |
| A41 | 降水不替代雾 | 雨（func_precipitation）只做氛围层，雾仍按 A20–A22 档位独立设，两者参数不互相覆盖 | VDC Outdoor areas（func_precipitation 为 brush 实体雨雪）https://developer.valvesoftware.com/wiki/Outdoor_areas | wheat / island / bridge 雨天段 | 雨层密度独立于 fogcontroller；雨天 fogstart 不下压于 A21 档；禁止用加大雨量代替浓雾 | 雨下到看不见，以为就是雾了 |

---

## 七、反例库（"这样做就廉价"，每条写违反后的可观测症状）

| 编号 | 主题 | 规则一句话 | 来源 | 适用类型 | 可测判据（带单位阈值） | 反例（违反后症状） |
|---|---|---|---|---|---|---|
| A42 | 纯色大平面替代层次 | 禁止用一个纯色大平面代替材质层次，墙面/地面必须有磨、污、缝、色阶变化 | LDB texturing（world texture 须有可重复中部与边缘细节）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 单面 ≥400u² 的纯色无变化面积 ≤10% | 观测：远远一堵单色墙/一块单色地，像画图软件填色，走近无细节 |
| A43 | 贴图密度 4m 内跳变 | 同一通路 4m（157u）内贴图重复密度跳变 >2 倍即廉价 | LDB texturing（repeat 一致性）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 157u 内同族贴图尺度比 ≤2:1；禁止相邻面拉伸倍数差 >2 | 观测：前一面砖大如枕，后一面砖小如豆，尺度错乱 |
| A44 | 同房间 >5 材质家族乱炖 | 单房间同时出现 ≥6 个互不相关材质家族（瓷片+木+金属+大理石+塑料…） | LDB texturing（palette 克制）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 单房间家族 ≤5（全关总量 ≥8 见 A31，但单室收敛） | 观测：视线内十种材质互相打架，像杂物间展览 |
| A45 | 黑贴图冒充夜晚 | 把 albedo 烤黑当夜景，换灯后依旧黑 | LDB darkness（don't rely on dark albedo）https://book.leveldesignbook.com/process/lighting/darkness.md | metro / highrise | 夜段贴图明度 ≥昼段 70%（同 A12） | 观测：白天再看墙也是黑的，无法二次打光 |
| A46 | 平光无阴影终止 | 全场平光、没有任何区域落到 0% 黑，动态范围没用满 | LDB darkness（some shadows terminate into 0% black）https://book.leveldesignbook.com/process/lighting/darkness.md | 全部 6 类 | 至少 2 处阴影区落到接近 0% 黑；其余保留层次 | 观测：画面发灰发闷，没有明暗对比，像蒙了纱 |
| A47 | 中性灰雾盖全场 | fogcolor 用 128,128,128 中性灰，把蓝/绿/暖色全部抹平 | VDC light_environment（fog 与 skybox 对应）https://developer.valvesoftware.com/wiki/Light_environment | 全部 6 类 | fogcolor 非中性灰，色相差 ≤30°（同 A10） | 观测：蓝天、金麦、红桥全部褪成灰绿，照片式发灰 |
| A48 | env_projectedtexture 滥用 | 全图放多盏投影灯做主照明 | VDC env_projectedtexture（最贵实体，sparingly）https://developer.valvesoftware.com/wiki/Env_projected_texture | 全部 6 类 | 全图 ≤3 盏（同 A23） | 观测：帧率下降、光斑重叠、边缘硬切 |
| A49 | 护栏无节距随机摆 | 护栏不按节距、不等高、东倒西歪 | 本机实测 c5m5_bridge 护栏节距中位 256u（r517_design_A_official.md A12）；JTG D81 栏杆高度 | bridge / highrise | 护栏节距 256u 一档、高度统一 42–48u（同 A33） | 观测：栏杆高低不齐、间距忽大忽小，像临时围挡 |
| A50 | 门高/层高错误 | 门 140u 或 50u、层高 60u 或 160u | VDC Dimensions；Murphy Door 门高标准 | 全部 6 类 | 门 80/96u、层高 96–108u（同 A32/A34） | 观测：人进门低头、天花板压头顶，比例假 |
| A51 | 远景铺碎细节 | 30m 外堆满小模型，近大远小混乱 | LDB Composition（远景靠色块）https://book.leveldesignbook.com/process/blockout/massing/composition.md | 全部 6 类 | 远景无 <48u 碎物（同 A37） | 观测：远处一片碎屑噪点，没有轮廓层次 |
| A52 | 无来源随机杂物堆 | 用堆杂物/补细节冒充美术，杂物无成因、无功能 | 用户要求（不许"加杂物/补细节"冒充美术）；LDB storytelling https://book.leveldesignbook.com/process/env-art/storytelling.md | 全部 6 类 | 杂物必须挂成因（废弃车辆/设备/补给），单簇 ≤5 件 | 观测：空地凭空堆一箱桶，和场景无关 |
| A53 | 新旧混搭无交代 | 崭新主体与废墟环境同框无叙事解释 | LDB texturing（年代一致）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 新旧差不超过一个年代档（同 A26） | 观测：新车亮漆停在断壁里，像穿帮 |
| A54 | 表面均匀撒点污渍 | 整面均匀撒污点，无方向无成因 | LDB storytelling（痕迹要讲过去事件）https://book.leveldesignbook.com/process/env-art/storytelling.md | 全部 6 类 | 有方向痕迹 ≥80%（同 A24） | 观测：墙面像喷了一层灰雾滤镜，无雨痕无磨面 |
| A55 | 同材质三色阶以上染色 | 同族材质 $color 染出 3 个以上色阶 | LDB texturing（uniqueness 克制）https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 同族染色 ≤2 阶（同 A11） | 观测：同排墙三种灰，花得像屏风 |
| A56 | 白天太阳配午夜雾 | _light 昼白、fogcolor 夜蓝，时段打架 | VDC Outdoor areas（三实体配套）https://developer.valvesoftware.com/wiki/Outdoor_areas | 全部 6 类 | 一关一套时段（同 A14） | 观测：天亮堂堂却雾气深蓝，物理矛盾 |
| A57 | 引导线当导航 | 靠地面标线/发光箭头引导方向，而非布局 | LDB Composition（leading lines 不引导视线）https://book.leveldesignbook.com/process/blockout/massing/composition.md | 全部 6 类 | 方向靠通道加宽/高差/灯，不靠箭头（同 A07） | 观测：箭头画了玩家仍迷路，通道本身无方向感 |
| A58 | 单室材质家族超量 | 单房间 6+ 家族（同 A44 的加强观测版） | LDB texturing https://book.leveldesignbook.com/process/env-art/texturing.md | 全部 6 类 | 单室 ≤5 家族（同 A44） | 观测：一屋之内瓷砖、木、铁、大理石、塑料全齐，廉价拼贴感 |

---

## 附：未取得来源的候选条目清单

1. 各时段 palette 的具体 RGB 为工程起始建议值，未取得官方 L4D2 关卡实测色值（官方 BSP 未解包取色），上机须 VRAD 试调。
2. 雾档位 fogstart/fogend 数值为本工程设计建议，非 VDC 官方推荐表；VDC env_fog_controller 页未给按距离分档的硬数值。
3. 色彩脚本的 Pixar 原始色板图 URL 未取到，仅引用 Khan Academy · Pixar in a Box 课程页与概念，未逐帧核对。
4. key:fill 3:1–5:1 来自摄影棚 ratio 定义，未在 L4D2 官方图内逐盏灯实测比值。
5. 雨/夜段 fogmaxdensity ≤0.5、主通道 1500u 可读为设计底线，无官方规范条文。
6. 各材质家族表面状态（苔/潮/锈方向）为通用环境美术常识，未逐条引文献。

## 信心指数

**7.5 / 10。**
扣分点：①palette 与雾档为设计建议非实测；②色彩脚本原始色板 URL 未取得；③摄影 ratio 未在官图复测；④材质家族状态缺逐条文献；⑤maze 材质家族补缺为目标值，现状仅 3 个，落地需新做 VMT/VTF。引擎实体键名（light_environment/light/env_fog_controller/env_projectedtexture/env_sun/shadow_control）与尺度来源（VDC Dimensions、Murphy Door/UWG、Access Board、IBC 摘要）已核到原文，可信度高。
