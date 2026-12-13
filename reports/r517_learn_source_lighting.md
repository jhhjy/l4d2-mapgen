# R517 学习笔记 ④：Source 引擎光影（light_environment / env_sun / shadow_control / sky_camera / displacement）

更新：2026-12-11（UTC+8）
范围：只读学习，不生成 VMF、不编译、不启动游戏、不拍新截图、不动 18 图视觉。
服从：`reports\r517_north_star.md`（三条硬底线、四条质量轴、六条设计法、五段管线、五个盲测）。
资源：必读 9 页 Valve 官方文档经本机浏览器逐页实读（站点 Anubis 反爬已在真实浏览器内通过）；补充实读 3 页（3D_Skybox、Sky_camera、Checkpoints）。本地实测数据只读：`_r517\light_audit_before.json`、`_r517\light_audit_after.json`；历史尺子基线：`reports\r480_ruler_sky.md`、`r480_ruler_deepsea.md`、`r480_ruler_lut.md`、`r486_2dsky.md`、`r486_grid_fogwarm.md`（五份均存在）。

本文按方向书第七节交付四件：5 条可执行规则（带出处）、1 个反例、1 个生成器字段、1 张图（§4）。另按任务要求写清五块：§5 3D skybox 配方、§6 角度检查表、§7 河岸 displacement 分层、§8 NAV 检查、§9 五个画面尺子。

---

## 1. 五条可执行规则

每条三段：规则正文 / 出处（Valve 官方 URL + 小节名）/ 支撑哪条设计法。挂不上六条设计法的候选已删（例如"env_cascade_light 替代 shadow_control"属 CS:GO 分支，L4D2 用不上，删除）。

### R1 三个光照实体的 Pitch/Yaw 必须填同一组值，每实体全图只放一个

**规则**：一张图里 `light_environment`、`env_sun`、`shadow_control` 各有且仅有一个；三者的 `angles`（Pitch Yaw Roll）必须填同一组 Pitch/Yaw。Pitch 是太阳离地平面的仰角，Yaw 是罗盘方位角。不要手动给阴影方向加 180°，引擎内部自行换算。

**出处**：
- Skybox lighting → Explanation："just make sure you have only one of each of these entities in your map, and that the Pitch and Yaw `<angles>` are set the same for all three of them. (Pitch is equivalent to the Sun's angle of elevation from the ground, and Yaw is its compass bearing.)" https://developer.valvesoftware.com/wiki/Skybox_lighting
- Light_environment → Skybox lighting / Explanation（同段三实体分工说明）：https://developer.valvesoftware.com/wiki/Light_environment

**支撑设计法**：4 明度先于颜色。统一日照方向是黑白明度块成立的前提——方向乱了，灰度主次无从谈起。

**可执行判据**：编译前扫 VMF，三实体两两方向夹角 ≤2°（容差见 §6）；任缺一个实体或角度不符，退回，不进 Art 轮。

### R2 env_sun 只画太阳、不发光；实际日照与天光全部交给 light_environment

**规则**：`env_sun` 是天空里的发光精灵（视觉表示），不贡献任何照明；直射阳光的颜色/亮度由 `light_environment` 的 `_light`（Brightness）定，漫射天光由 `_ambient`（Ambient）定。不要指望调 env_sun 的颜色去改变画面亮度。

**出处**：
- Env_sun → 开篇实体说明段（页面无 Overview 小节，取首段）："The entity does not contribute any actual lighting; it is merely a visual representation of the Sun. Use light_environment to provide actual sunlight for your map." https://developer.valvesoftware.com/wiki/Env_sun
- Light_environment → Keyvalues：Brightness `(_light)` = Color and brightness of the direct sunlight；Ambient `(_ambient)` = Color and brightness of the diffuse skylight。https://developer.valvesoftware.com/wiki/Light_environment

**支撑设计法**：4 明度先于颜色。先把直射/天光两级明度在 light_environment 里调对，再决定太阳精灵长什么样，顺序不能反。

**可执行判据**：截图亮度异常时先查 `_light`/`_ambient`，禁止改 env_sun 当亮度旋钮；env_sun 的 `rendercolor` 只做与天空叠加后的视觉太阳色。

### R3 3D skybox 按 L4D 默认 1/32 缩小、sky_camera 原点对齐、主世界不许残留 sky_camera

**规则**：L4D 的 3D skybox 几何按 1/32 建造（其他游戏为 1/16）；`sky_camera` 先放世界原点 (0,0,0) 作对齐参照，远景几何围绕参照搭建，编译前删除主世界原点处的 sky_camera，地图里只保留 3D skybox 内的那一个。主世界残留 sky_camera 会堵住全部 nav 区域。

**出处**：
- 3D Skybox → Basic characteristics："The default scale for 3D skybox geometry is 1/32 in Left 4 Dead and 1/16 in every other game."；Construction of 3D skyboxes：sky_camera at world origin (0,0,0)；"In games with nav meshes, having a sky_camera in the main portion of the level will result in every navigation area being blocked." https://developer.valvesoftware.com/wiki/3D_Skybox
- Sky_camera → Keyvalues：3D Skybox scale `(scale)`，"at a skybox scale of 16, an object 1 unit high in the skybox will seem to be 16 units high to player."（即缩放倍率 = 建造分母的倒数：1/32 对应 scale 32）https://developer.valvesoftware.com/wiki/Sky_camera

**支撑设计法**：1 场地先于物件。远景山体/城市轮廓是场地剖面的一部分（方向书五段管线 Site 段含"远景、地标位置"），先于任何物件摆放。

**可执行判据**：VMF 中主世界（gameplay 区）搜不到 sky_camera；3D skybox 区仅 1 个；scale 与 1/32 配套；远景几何不接触主世界几何。

### R4 岸坡/地形曲面用 displacement 雕塑 + 顶点 alpha 混合 + Sew 接缝，禁止方块堆坡

**规则**：连续坡面、崖壁、可走地形起伏用 displacement：先低密度大形，再局部加密；两套贴图间用 Paint Alpha（顶点色）做过渡；相邻 displacement 共享边用 Sew 对齐。方块笔刷只做硬边平台、挡墙、路基收口，不堆成坡。

**出处**：
- Displacement → Benefits："An alpha channel can be painted per-vertex to blend between two textures on the displacement. This can be used to create transitions between dirt and rock, for example."；Sewing displacements：共享边共端点、T-junction、不同分辨率均可缝，且须共享 Elev 属性。https://developer.valvesoftware.com/wiki/Displacement
- L4D_Level_Design/Outdoor_Levels → Painting Alpha on a Displacement / Sewing multiple displacements together：blend 贴图（例：blendgraveldirt001a）+ Paint Alpha 画过渡 + Sew 共享边。https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels

**支撑设计法**：1 场地先于物件。岸坡是场地剖面的一部分，坡面成立之后才谈得上路上放什么。

**可执行判据**：岸线带找不到"台阶状方块坡"；相邻坡段无裂缝、无穿插；alpha 过渡带贴两套贴图交界。

### R5 NAV 三段属性标齐、flow 无 -9999、攀爬高度守 180u 上限

**规则**：起点 `PLAYER_START`、各 `CHECKPOINT`、终局 `FINALE` 必须在 nav 上标属性；`nav_analyze` 跑通；用 `z_show_flow_distance` 检查无 -9999/-9999；common/Witch 直连攀爬 ≤180u，超过必须走 Infected-only ladder；special/Tank 任何高度都需 Infected-only ladder。

**出处**：
- L4D_Level_Design/Nav_Flow："The flow is a numeric representation of the distance from the starting checkpoint towards the ending checkpoint... determined by setting the attributes: PLAYER_START, CHECKPOINT, and FINALE."；`z_debug 1 z_show_flow_distance 1` 显示 "Units Increasing Toward Goal / Units Increasing Away From Start"，"If the numbers are -9999/-9999, then the numbers are invalid and the flow is broken." https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Flow
- L4D_Level_Design/Nav_Meshes → Connecting Nav Areas："Common infected and the Witch can climb up to 180 units using this connection method. For higher distances use Infected-only Ladders. Special infected and the Tank can not climb any distance up, they require Infected-only Ladders to climb up."；→ Adding Attributes：EMPTY 禁止 common 出生、PLAYER_START 紫、FINALE 蓝。https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes

**支撑设计法**：3 路线先于房间。NAV 走通是路线成立的底线，房间再好看，路径不通就是废图。

**可执行判据**：flow 异常 = 0；orphan 孤立块 = 0；每处直连攀爬 ≤180u，超限处有 Infected-only ladder；主连通块 nav 占比 ≥95%（与方向书硬底线 2 对齐）。

---

## 2. 一个反例

**反例（实测自 `_r517\light_audit_before.json`）**：`all15_highrise_c1/c2`、`all15_metro_c1/c2` 的 `light_environment` 为 pitch -50 / yaw 0，`env_sun` 却为 pitch -50 / yaw 200，方向夹角 78.55°；`all15_metro_c3` 夹角 138.98°。不把两者 yaw 对齐时：静态阴影按 light_environment 方向走，天空里的太阳精灵按 env_sun 方向挂，**画面读成"天上一个太阳、地上另一盏灯"——全场阴影与太阳方位对不上，玩家会以为场子里点了第二盏灯，日照真实性直接崩**。同批另有 5 张（highrise_c3、island_c3、maze_c1/c2/c3）干脆缺 env_sun，画面读成"只有天光、没有太阳"，天空空一个位置。

对照：`light_audit_after.json` 15 张全部 delta_deg 0.0、PASS，同机位不再出现双灯读法。

---

## 3. 一个生成器字段

**字段名**：`skybox.sun_angles`（结构：`{pitch: float, yaw: float}`）

> 字段归属说明：`skybox.*` 不在八组表（`site.*` / `shoreline.*` / `abutment.*` / `approach.*` / `route.*` / `room.*` / `landmark.*` / `material_zone.*`）内，按计划组合 `r517_learning_plan_portfolio.md` §一的规定单列为缺口字段，不新开 skybox 组。

- **类型**：浮点角度对（pitch 单位度，yaw 单位度）。
- **取值区间**：pitch ∈ [-85, -5]（负为俯角；避开 -90 顶光与贴地 -0 平光）；yaw ∈ [0, 360)。
- **依赖**：
  1. 必须同时写入 `light_environment.angles`、`env_sun.angles`、`shadow_control.angles`，三处一致；
  2. 依赖所选 2D skybox 贴图（worldspawn 的 SkyBox Texture Name）配套，光照参数与天空图要对应（Skybox lighting → Explanation："These lighting settings—direction, color, brightness, etc.—are fairly specific to the actual image used for the 2D skybox"）；
  3. 依赖 sky_camera 已就位（3D skybox 区）；
  4. 雨天/阴天另用 `SunSpreadAngle` 放大柔化阴影（Light_environment → Keyvalues：SunSpreadAngle 越大阴影越漫射，"on cloudy days, the shadows will be blurred because the sunlight is being diffused by clouds"）。
- **验收判据**：三实体两两方向夹角 ≤2°；audit JSON 中 delta_deg = 0.0；5 个固定机位截图中阴影朝向全场一致；缺任一实体或夹角超限，字段判不合格，不进入下一段生成。

---

## 4. 图：sun 角度 / shadow_control 方向 / 3D skybox 远景关系图（ASCII 俯视示意）

```
                    2D 天空（worldspawn 指定 sky 贴图，toolsskybox 封闭盒）
        ┌───────────────────────────────────────────────────┐
        │   ☀ env_sun 精灵（只画太阳，不照明）                 │
        │   angles = (pitch, yaw)，与 light_environment 相同 │
        └───────────────────────────────────────────────────┘
                          │ 平行直射光（light_environment._light）
                          ▼
        ┌───────────────────────────────────────────────────┐
        │              主世界 gameplay（地面/桥面/岸）          │
        │                                                   │
        │   阴影落地方向由 shadow_control.angles 定，        │
        │   填与太阳同一组值，引擎内部算投射反向，勿手加180°  │
        └───────────────────────────────────────────────────┘
                          │ 动态阴影（shadow_control：方向/颜色/最远距离）
                          ▼
        ┌───────────────────────────────────────────────────┐
        │   3D skybox（L4D 1/32 缩小，sky_camera 原点对齐）  │
        │   远景山体 / 城市轮廓：实时视差、不交互、不堵 nav    │
        └───────────────────────────────────────────────────┘

  俯视方位（yaw 罗盘）：
        太阳 yaw ──→ 光线照向地面 ──→ 阴影落在太阳对面（引擎换算，作者不改数）
        三实体填同一组 (pitch, yaw)；pitch 为仰角，yaw 为方位角。
```

读图要点：env_sun 是"挂在天上的太阳贴纸"，light_environment 是"真正照下来的光"，shadow_control 是"地上影子的方向/颜色/长度"，3D skybox 是"天边的远景壳"，四者各管一段，角度只填一遍。

---

## 5. 3D skybox 配方

来源：3D Skybox（https://developer.valvesoftware.com/wiki/3D_Skybox，小节 Basic characteristics / Construction of 3D skyboxes）、Sky_camera（https://developer.valvesoftware.com/wiki/Sky_camera，Keyvalues）、Outdoor_Levels（https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels，The Sky）。

**sky_camera 缩放比例**
- L4D 默认建造比例 1/32（其他 Source 游戏 1/16）；sky_camera 的 `scale` 取建造分母的倒数（1/32 → scale 32；1/16 → scale 16）。自定义更小比例可以让同样地图空间里的远景显得更远，但越小的笔刷和精摆道具越难做。
- 3D skybox 内所有模型必须按同一比例缩小；没有 skybox 配套模型时用 Propper++ 缩，Source 2013 后动态道具可用 modelscale、CS:GO 分支静态道具可用 uniformscale。
- 点实体不随比例缩小，不要在远景里放依赖缩放的点实体。

**天空盒贴图选择**
- 2D 立方天空由 worldspawn（Map Properties → SkyBox Texture Name）指定，例：`sky_l4d_urban01_hdr`（No Mercy 用，见 Outdoor_Levels → The Sky）。
- 主世界凡想看天空的面贴 `toolsskybox`；只想显示 2D 天空、不显示 3D 远景的窗洞用 `tools/toolsskybox2d`。
- 光照方向/颜色/亮度要与所选天空图对应；`env_fog_controller` 参数也要对得上天空图，否则雾会看起来错（Skybox lighting → Explanation）。

**远景山体/城市轮廓怎么分层摆**
1. 先在主世界选一段可作尺度参照的几何（大结构、墙、崖、丘），连同 sky_camera 一起 Copy → Paste Special（1 份）。
2. 开 Scaling Texture Lock，Transform → Scale 三轴填 0.03125（1/32），得到缩小参照，拖离主世界、不接触主几何。
3. 围绕参照搭远景：brush、displacement、同比例模型均可；可与参照无缝相接；远景不交互、玩家进不去。
4. 远景内除参照外的 brush 一律 func_detail（displacement 例外，不许绑实体）。
5. 远景外包一个空心笔刷盒，贴 toolsskybox 封死；参照几何在编译前删除或隐藏（放 visgroup 关掉），否则会被编译进 skybox。

**与主地图的坐标对齐规则**
- sky_camera 先放世界原点 (0,0,0)，作为渲染器对齐主世界与远景原点的参照点；它是标记，不是相机。
- 编译前删掉主世界原点处的 sky_camera，只留 3D skybox 内的一个；主世界残留 sky_camera 会让全部 nav 区域被堵（3D Skybox → Construction，已在 R3 重复强调）。
- 视角可放到玩家身高附近预览，判断引擎渲染效果。

**常见错误（穿帮 / 接缝 / 比例失真）**
- 穿帮：远景盒未用 toolsskybox 封死导致 leak；远景几何与主世界之间漏封，露出 void；主世界该封的边没封，远景直接穿进 gameplay。
- 接缝：参照几何未隐藏被编译进 skybox；缩放时没开 Texture Lock 导致贴图拉伸；相邻段未 Sew 出现裂缝/穿插。
- 比例失真：模型没按 1/32 缩小（用了全尺寸模型或非 _skybox 模型）；scale 与建造分母不配套；自定义缩放后漏改配套模型。
- 额外：主世界留 sky_camera → nav 全堵；远景堆太多细笔刷/半透明材质 → 严重掉帧（3D skybox 不做遮挡剔除）。

---

## 6. 角度检查表（三实体一致判据）

**必须一致的三组值**

| 实体 | 字段 | 含义 |
|---|---|---|
| light_environment | angles（pitch / yaw） | 直射阳光方向：pitch 仰角、yaw 罗盘方位 |
| env_sun | angles（pitch / yaw） | 天空太阳精灵方位（不照明，只对齐视觉） |
| shadow_control | angles（pitch / yaw） | 动态阴影方向（页内 Keyvalues："This is the shadow direction. Pitch is the sun's angle of elevation from the ground, yaw is its compass bearing."） |

**一致判据**
- 三实体 Pitch 相等、Yaw 相等；两两方向夹角 ≤2°（**容差为生成器约定，Valve 原文只要求 "set the same"，未给数值，待实拍复测**）。
- 不允许缺 env_sun；不允许出现第二个 light_environment。

**pitch 符号陷阱（必查）**
- light_environment 与 env_sun 各有独立的 `pitch` override，逆时针计量（+90 直上、-90 直下），与 angles 里的顺时针 pitch 正负相反；shadow_control 没有 pitch override。
- Light_environment → Explanation 的 Note：pitch override 关不掉，若 angles 为 "45 -60 0"，pitch override 应填 "-45"（只重复 angles 值并取反），否则角度对不上。

**检查方法**
1. 编译前扫 VMF：读三实体 KV，算两两夹角（现有 audit 脚本口径：le.pitch/le.yaw 对 sun.pitch/sun.yaw）。
2. **缺口提醒：现有 `light_audit_before/after.json` 只比对 light_environment 与 env_sun，未读 shadow_control.angles，本表要求后续脚本把 shadow_control 纳入。**
3. 编译后用 5 个固定机位截图：全场阴影朝同一方向，与天空太阳方位不打架。

**实测对照（只读自 audit JSON，逐条计数）**
- before：15 张中 10 张 FAIL、5 张 PASS。FAIL 分两类——角度差 5 张：highrise_c1/c2（78.55°）、metro_c1/c2（78.55°）、metro_c3（138.98°）；缺 env_sun 5 张：highrise_c3、island_c3、maze_c1/c2/c3。PASS 5 张：island_c1/c2、wheat_c1/c2/c3（delta 0.0）。
- after：15 张全部 delta_deg 0.0、PASS。
- 注：shadow_control 在两份 JSON 中均无字段，旧脚本未检。

---

## 7. 河岸 displacement 分层（常水位 → 岸顶）

Valve 文档只给 displacement 能力（雕塑、alpha 混合、Sew），**未给河岸分层高度；以下层数与高度区间为生成器提案值，待 Hammer 实测复测，不是 Valve 数值**。量纲：16u ≈ 1 英尺。

| 层 | 名称 | 高度区间（相对常水位 EL0，向上为正） | 做法 |
|---|---|---|---|
| L0 | 水下坡脚带 | EL-32u ~ EL-8u | displacement 缓坡入水，浸水，贴图压暗，alpha 压到水下色 |
| L1 | 水际湿带（水痕线） | EL-8u ~ EL+8u | blend 湿石↔岸草，Paint Alpha 过渡带最窄，紧贴水位线 |
| L2 | 岸坡主体 | EL+8u ~ EL+56u | 草/土主坡面，先 power 2 低密度大形，局部起伏再升 power 3 |
| L3 | 岸顶护肩 / 路基接茬 | EL+56u ~ EL+72u | 硬边平台，方块/挡墙收口，与引道、桥面接茬 |

**power 与贴图混合**
- power 先 2（大形），局部需要更细起伏才升 3；**禁用 power 4**（Displacement → Limitations：Power of 4 displacements 易触发物理 bug 与崩溃；Basic displacement creation：Power 4 通常不建议）。
- 两套贴图间用 blend 系列（Outdoor_Levels 举例 blendgraveldirt001a）+ Paint Alpha 顶点色过渡；相邻坡段共享边用 Sew（共端点、同 Elev 属性、T-junction 可缝、不同分辨率可缝）。

**哪些地方必须用 displacement，不能用方块**
- 必须 displacement：连续岸坡曲面、崖壁、可走地形起伏、水岸过渡带——凡是需要平滑升降的地方。
- 只许方块：硬边平台、挡墙、路基结构件、收口台阶。
- 注意：displacement 不密封 leak、不遮挡可见性（Displacement → Limitations），封 leak 与视觉遮挡仍由笔刷/toolsskybox 负责，不能指望坡本身堵漏。

---

## 8. NAV 检查（桥面 / 检修通道 / 断口绕行 / checkpoint / finale，可量化）

来源：Nav_Meshes（https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes）、Nav_Flow（https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Flow）、Checkpoints（https://developer.valvesoftware.com/wiki/L4D_Level_Design/Checkpoints，跨页补充）。

**桥面**
- 桥面全长可走区必须有 nav；桥面 nav 与两端引道 nav 双向 nav_connect。
- 桥面下/侧面的检修通道若可走，自动生成遗漏处用 nav_begin_area / nav_end_area 手绘补画，nav_snap_to_grid 对齐（Nav_Meshes → Drawing your own Nav areas）。

**检修通道**
- 自动 nav_generate_incremental 漏掉的窄道、梯子旁平台，手动画 nav；func_ladder 上用 nav_build_ladder 补 nav。
- 手动画完跑 nav_analyze，让 Director 知道出生点。

**断口绕行**
- 断口（断桥缺口、坠落口）两侧 nav 必须有绕行连通，不许留下"跳不过去也绕不开"的死端。
- common/Witch 直连攀爬 ≤180u；超过必须 Infected-only ladder；special/Tank 任何高度都需 Infected-only ladder；所有感染者与玩家 bot 可跳下，但 survivor bot 可能因坠落致命而不跳（Nav_Meshes → Connecting Nav Areas）。
- 单向连接用 nav_connect 只选出发区、指向目标区；两段 nav 不许上下叠层，否则感染者爬升撞头。

**checkpoint / finale 覆盖判据**
- 每关起点 PLAYER_START（紫）、各 CHECKPOINT、终局 FINALE（蓝）必须在 nav 上标属性；五段流：L1 PLAYER_START→CHECKPOINT，L2–L4 CHECKPOINT→CHECKPOINT，L5 CHECKPOINT→FINALE（Checkpoints → Checkpoint Requirements；房间另需 info_changelevel、info_landmark，跨页未深读）。
- flow 检查：`z_debug 1 z_show_flow_distance 1`，每个区域两个数不得为 -9999/-9999；`nav_trouble_report orphan` 无孤立连通块；nav_analyze 通过。

**量化阈值（生成器约定，承接方向书硬底线 2 的 ≥95%）**
- 主连通块 nav 面积占比 ≥95%；
- PLAYER_START / 每个 CHECKPOINT / FINALE 室内 nav 覆盖率 100%；
- orphan 孤立块 = 0；flow 异常 = 0；
- 每处直连攀爬 ≤180u，超限处有 Infected-only ladder。

---

## 9. 五个画面尺子

全部用现有 5 个固定机位截图判读，不另开点位、不用 setpos（本机实拍取景禁用 setpos，leaf 空洞会全黑）。历史基线口径来自 r480_ruler_sky.md 等五份纯像素报告：亮度合格带 60–200（目标 140–170）、过曝裁剪 ≤10%、暗部占比 ≤35%、RMS ≥0.12、饱和度 ≥0.12、边缘密度 ≥0.03。

| 尺名 | 量什么 | 合格阈值 | 对应 Valve 文档 URL |
|---|---|---|---|
| ① 天空占比尺 | 室外固定机位画面中 toolsskybox 天空区像素占整帧比例 | 20%–45%（约定值，待复测；避免天占满屏或天小到不像户外） | https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels（The Sky）；辅 https://developer.valvesoftware.com/wiki/Skybox_lighting |
| ② 明度比尺 | 整帧 RMS 对比度 + 平均亮度（沿用 r480_ruler_sky.md 口径） | RMS ≥0.12；平均亮度 60–200（目标 140–170）；过曝裁剪 ≤10% | https://developer.valvesoftware.com/wiki/Light_environment（Keyvalues：Brightness `_light` / Ambient `_ambient`） |
| ③ 雾距尺 | sky_camera 的 fogstart/fogend 与 env_fog_controller 是否一致；远景消隐距离是否自然 | 两实体 fogstart/fogend 取值一致（Sky_camera → Keyvalues 原文："Generally, this should be the same setting as your env_fog_controller"） | https://developer.valvesoftware.com/wiki/Sky_camera（Keyvalues：Fog Start / Fog End） |
| ④ 远景层次数尺 | 画面可辨的近/中/远层数（近景岸/桥面、中景建筑/林带、远景山/城轮廓，含 3D skybox） | ≥3 层，且层次间明度不糊成一片 | https://developer.valvesoftware.com/wiki/3D_Skybox（Basic characteristics：real-time parallax） |
| ⑤ 地标剪影对比度尺 | 主地标轮廓与相邻天空/背景的明度差；去色后轮廓是否仍可辨 | 轮廓边缘与背景平均明度差 ≥40/255（约定值，待复测）；灰度盲测下地标先于细节被认出 | https://developer.valvesoftware.com/wiki/Left_4_Dead_Design_Theory（Design → Environment：Stark contrasts / Bright vs Dark） |

说明：阈值栏凡标"约定/待复测"者，Valve 文档无对应数值，是生成器内部判据；②的像素口径直接继承现有五份尺子报告，不另造刻度。

---

## 10. 与方向书冲突 / 缺口

1. **「明度先于颜色」在 Source 里的落地分工（不打架的写法）**：方向书 4 要求先做黑白明度块再上颜色，但 Source 里颜色是材质贴图自带的，light_environment 只能调 `_light`（直射）与 `_ambient`（漫射天光）的颜色/强度，改不了材质固有色。落地分工：blockout/灰度阶段先用 `_light`/`_ambient` 拉开明度层级；材质上色后不再用光照去"纠正"固有色，只做整体抬压。光照管明度层级，材质管固有色，两层不互相越权。
2. **角度容差无官方值**：Valve 原文只说 "set the same"，≤2° 是生成器约定，未在文档中找到允许偏差数值，待实拍复测后定死。
3. **shadow_control 长期缺检**：Valve 要求三实体一致，但现有 light_audit（before/after）只比对 light_environment 与 env_sun，两份 JSON 均无 shadow_control 字段；后续 audit 脚本必须补 shadow_control.angles。
4. **河岸分层高度、天空占比 20–45%、剪影差 40/255、雾距自然度均为约定值**：Valve 文档无对应数值，待 Hammer 实测与 5 机位截图复测，不能现在写死进 schema。
5. **CHECKPOINT 房间实体清单跨页未深读**：info_changelevel、info_landmark、CHECKPOINT nav 属性来自 Checkpoints 页，不在必读 9 页内，本笔记仅引用，未逐节复核；finale 房间要求同理。
6. **3D skybox 远景"山体/城市分层摆"的层数 Valve 未规定**：按场地剖面自行组织近中远三层；自定义缩放须配套缩放模型，否则比例失真。
7. **SunSpreadAngle、HDR 项（_lightHDR/_ambientHDR）未逐条抄入字段**：LDR 先行，HDR 编译参数留待 Art 轮再补。
8. **缺口字段待入表：`skybox.layer_count`**：3D skybox 远景层数（近岸/远岸/山体/城镇轮廓分几层）Valve 未规定层数，八组表无此名，单列为缺口字段，不新开 skybox 组；层数与距离/高度/雾色参数待 P1 3D skybox 分层图复测。
9. **缺口字段待入表：`nav.connectivity`**：主连通块 ≥95% 目前只能编译后 NAV 实测，JSON 里没有键可核（与 `r517_learn_pcg_fields.md` §6 缺口#4 同一事实），八组表无此名，单列为缺口字段，待 Validate 段 schema 落地。

---

## 11. 信心指数

**7/10。**

可信部分：必读 9 页 + 补充 3 页均经本机浏览器实读（Anubis 已通过），小节名与原文引句对应；audit before/after 数字逐条核对；五份历史尺子文件名与口径已核对存在。

扣分点：
1. ≤2° 角度容差、天空占比、剪影差、河岸分层高度均为生成器约定，无 Valve 数值支撑（缺口 2/4）；
2. shadow_control 未入现有 audit，§6 检查表目前无法被旧脚本直接跑（缺口 3）；
3. Checkpoints / Finale 房间要求跨页未深读（缺口 5）；
4. light_environment 的 HDR keyvalues、env_sun 的 overlay/glow 项未全量导出；
5. 河岸四层高度区间仅为提案，未经 Hammer 复测。
