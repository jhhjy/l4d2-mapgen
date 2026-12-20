# R583 city 深度学习报告：城市中心根因诊断与 R584–R590 改造路线

- 日期：2026-12-20（周日）
- 范围：只做深度学习、现状审计、外部规范对照和改造设计；**本轮未修改任何地图生成代码、材质或提交记录**。
- 目标：回答“为什么现在还是不像城市中心、还有很多不足”，把问题拆成可验证的根因，并把用户提出的“先学 7–8 小时再慢慢改”落成下一周（R584–R590）的施工顺序。
- 工作目录与证据根：`D:\L4D2_Work\_r583_study\`；仓库报告：`D:\L4D2_Work\repo\reports\r583_city_deep_study.md`。

---

## 0. 结论先行

**第一根因不是“楼不够高、霓虹不够多”，而是城市中心被放在了地图西南角。**

- `coord2map.mjs` L8435–8438 用路线起点推算塔心，并把塔心硬夹在 `RECT[0]+1320` / `RECT[1]+1320`；medium 240m 图半幅为 4724u，因此 T1 实际落点 `(-3404, -3370)` 距西、南边界都只有约 1320u（33.5m），距地图中心约 4790u（121.7m）。
- 这等于把“城市中心地标”钉在西南角落：所有可玩的配楼只能长在它的东、北方向，西、南方向一步就是世界边界外的虚空。所以西侧俯瞰必然看到低矮仓库 + 空背景，而不是城市天际线。
- 现有 5 栋中心区配楼全部位于塔的东/北侧（dx>0 且 dy>0）；12 个候选里有 7 个因 `occupied` / `near-route` 被跳过（见 `city_c1.gen.stats.json`）。**这不是多摆几盏灯能解决的，必须先把中心区位和周边街区结构改对。**

其余五个主要不足，按影响排序：

1. **周边肌理错位**：俯瞰图里环抱塔楼的是大量巨型双坡屋顶、蓝灰格纹的“仓库/大棚”。城市中心应该是平顶、带女儿墙/退台/屋顶设备的裙房与中层街墙；双坡仓库应当只出现在外围工业边缘。
2. **塔楼立面像“外露楼板框架”**：透明幕墙 + 外露楼板梁柱使正立面读作未完工框架，缺少真实幕墙的三件套：不透明层间窗槛墙（spandrel）、竖向竖梃/翼板、顶部冠部收口。`curtain_glass` 虽写了 `$envmap env_cubemap`，但全图 **env_cubemap=0**，没有可反射的场景 cubemap，玻璃只剩 phong 高光与默认天空色。
3. **入口广场尺度失衡、近塔缺人气**：塔基 r≤1500u（≈38m）只有 12 棵树、5 个花箱、26 张长椅、2 辆车（c1），大部分是沿半径 1120u 的稀疏单件；广场直径约 76m 的整片地砖没有分区，没有咖啡外摆、报刊亭/售卖亭、雨棚灰空间、CEDA 检查站/路障等叙事簇。
4. **霓虹“只有亮线，没有光晕和层次”**：已有 41 个霓虹 detail 刷 + 20 盏彩色点光，但 **env_sprite=0、point_spotlight=0、env_lightglow=0**；招牌全部集中在塔基入口，没有沿街伸出式横招牌、竖招、楼顶/转角招牌；塔身 8 条通高灯管 + 2 圈腰线以整段亮线为主，缺少 30:70 的明暗节奏；雾从 2130u 就开始且 `maxdensity 0.85`，远景楼被紫雾压平。
5. **室内大而空**：F2 办公层已按 R569 套件做满，但 F1 大堂只在大视角里看到 1 张沙发 + 大面积深蓝空墙；F5 仅 11 桌、F7 空中大堂大片水磨石空地、F8 观景前厅大面积深灰墙与稀疏长椅/植物。缺的是“按活动分区陈设 + 墙面展陈/材质分段 + 天花/吊灯层次”，不是单件堆叠。

---

## 1. 证据链与现状量化

### 1.1 目检证据（已逐张查看）

| 证据 | 路径 | 观察 |
|---|---|---|
| c1 四联诊断板 | `D:\L4D2_Work\_r583_study\boards\current_c1_4views.jpg` | 正立面框架感强；入口广场空旷；大堂单沙发+大蓝墙；东侧俯瞰是双坡屋顶仓库群 + 空背景 |
| c1 俯瞰原图 | `D:\L4D2_Work\_r583_study\boards\c1_aerial.jpg` | 塔侧幕墙可读，但周边是大体量灰蓝格纹双坡仓库；背景只有 1 栋很淡的远处塔楼，其余是棕灰虚空 |
| c1 正立面 / 街侧 / 大堂 | `boards\c1_front.jpg`、`boards\c1_street.jpg`、`boards\c1_lobby.jpg` | 广场家具成单件稀疏排列；酒店侧牌位置低且孤立；大堂空间与陈设比例失衡 |
| c1/c2 联系表 | `D:\L4D2_Work\_r581_c1\preview\key54\s3_west_sign.jpg`、`s7_f5_rest.jpg`、`s8_f7_at.jpg`、`s9_f8_obs.jpg` 及 c2 同名 | 西侧长空白棕墙；F5 餐厅桌少且木饰面核心墙单调；F7/F8 大空地 + 长灰墙 |

### 1.2 程序审计证据

审计脚本：`D:\L4D2_Work\_r583_study\audit_city_entities.py`、`audit_spatial.py`、`peek_probe.py`；运行产物为本报告表格内的统计值（可重复执行）。

**实体与模型（c1 / c2）**

| 指标 | city_c1 | city_c2 |
|---|---:|---:|
| VMF 实体总数 | 2169 | 2081 |
| `prop_static` | 957 | 901 |
| `prop_physics` | 197 | 196 |
| `light` / `light_spot` | 283 / 43 | 264 / 43 |
| `infodecal` / `info_overlay` | 82 / 2 | 82 / 2 |
| `env_sprite` / `env_cubemap` / `point_spotlight` | 0 / 0 / 0 | 0 / 0 / 0 |
| `env_tonemap_controller` / `env_fog_controller` / `env_sun` / `shadow_control` | 1 / 1 / 1 / 1 | 同 c1 |

> 结论：不是“没实体”，而是实体密度严重远离主镜头；光晕、反射、展陈这三类最能提升夜城质感的实体/贴花几乎为零。

**塔基 38m 半径（r≤1500u）空间密度**

| 项 | city_c1 | city_c2 | 说明 |
|---|---:|---:|---|
| 行道树 | 12 | 12 | 其中 r≤1000u 仅 1 棵 |
| 花箱 | 5 | 5 | 均位于 1000–1500u 环带 |
| 长椅 | 26 | 26 | 20 张在 r≤1000u，6 张在外环 |
| 车辆（`props_vehicles`） | 2 | 3 | 主要镜头看不到成组停车/应急车辆 |
| 近塔新增配楼家具（仅由 city_center 统计） | 30 props + 4 lights | 同 c1 | 树 16、灯 4、长椅 6、花箱 4 |

**中心区配楼实际落点（c1/c2 相同）**

| 序号 | 世界坐标 x,y | 相对塔心 dx,dy | 高度 h(u) | 结论 |
|---:|---|---|---:|---|
| 1 | -504, -4070 | +2900, -700 | 2000 | 东偏南，唯一在塔东侧 |
| 2 | -2104, -570 | +1300, +2800 | 1850 | 北偏东 |
| 3 | 896, -2370 | +4300, +1000 | 2300 | 东北远 |
| 4 | 896, -470 | +4300, +2900 | 1800 | 东北远 |
| 5 | -2304, 680 | +1100, +4050 | 1450 | 北 |

- **5 栋全部 dx>0、dy>0**；西/西南/南方向无配楼，只有 `BACKDROP_TOWERS` 的 15 个单盒剪影。
- 被跳过的 7 个候选原因：`occupied`（4）、`near-route`（2 处，其中 1 处距离仅 15u/233u）、其他。说明**先放低层填充、后放中心高层**的顺序使中心区被低层障碍占满。
- 15 个远景剪影仅布在西、西南、南、东南—东的南界外；且 `env_fog_controller`：`fogstart=2130`、`fogend=7100`、`maxdensity=0.85`、颜色 `92 70 146`。从东侧高空看塔时，60–180m 外的剪影很快被紫雾吞没，画面只剩 1 栋淡塔。

**光照与霓虹现状**

- `light_environment`：`_light 255 168 108 430`，`_ambient 126 116 138 578`；暖橙主光 + 紫灰环境，基础色调已经偏黄昏，但缺少局部明暗层次。
- 283 盏 `light` 的 `_light` 分布前列：`255 236 200`×78、`255 208 152`×43、`255 214 164`×43、`255 240 214`×40、`255 226 178`×27、`255 214 160`×14、`255 226 130`×13、`255 64 205`×7；绝大多数是暖白均匀照明，彩色点光只有 20 盏（含灯带系统）。
- `buildNeonAtmosphere`（`tool/lib/city_tower.mjs` L204–355）：41 个 detail 刷 + 20 盏灯；具体为入口雨棚 3 条横带、2 根门柱、5 块灯箱、F1 踢脚 4 段、塔身竖管 8 条、腰线/塔冠环 8 段、廊桥底 2 条、室内灯带 9 条。
- 材质现状：`curtain_glass.vmt` 有 `$translucent 1 $nocull 1 $phong 1 $envmap env_cubemap`；`city_facade_glass.vmt` / `city_glass.vmt` 只有 phong 无 envmap；`tower_win_lit_cool.vmt` 为 UnlitGeneric；`tower_win_lit_warm.vmt` 不存在。

### 1.3 官方基线（对照）

- 官方 `c1m2_streets.bsp`：1178 个实体。锥桶 44 个 → 22 簇，簇心间距中位 11.9m；交通桶 26 → 16 簇，19.6m；购物车 28 → 13 簇，13.5m；9 段混凝土墙连续；警车约 51m 一辆、厢式货车约 74m 一辆、95 轿车约 20m 一辆（`reports/r517_bili_roadside_notes.md` 第 85–99 行）。
- 可迁移规律：**小物件成簇（1–3 件贴靠，簇间 12–20m 空档）、车是沿路缘的稀疏点位、硬隔断连成 10–15m 的线**。当前近塔区是“单件等距散点 + 大片空地”，与官方街区的叙事密度相反。

---

## 2. 本次新学到的硬规律（附出处与 Source 单位换算）

> 换算口径：1m = 39.37u；Source 角色眼高约 64u，门净空 56u（项目约束）。

### 2.1 建筑与街区形体

| 规律 | 外部依据 | 换算到本图 / 设计含义 |
|---|---|---|
| 高层三段式：基座 Base / 塔身 Middle / 塔冠 Top | Mississauga Downtown Core Built Form Standards BF2、BF4；Belfast Tall Buildings 4.1.4–4.1.9；Alexandria Design Principles | T1 与配楼都必须显式分段；当前 T1 的问题是中段读作“框架”，基座与塔冠之间缺过渡 |
| 塔基裙房高度≈街道红线宽度（ROW），且不少于 3 层；街墙 3–5 层，超过 60m 宽路最多 6 层 | Mississauga 11.1–11.2 | 主路 216u≈5.5m 折算后，街墙 3–5 层≈10–18m（394–709u）；现有裙房 420–500u≈10.7–12.7m 数值上合格，但只有东/北 5 栋，未形成连续界面 |
| 街墙高宽比 H:W 在城镇中心取 1:1–1:2；前 9m（≈354u）形成连续强边界；上层退台 ≥2.5–3m（≈100–118u） | Calgary Centre City Guidelines 4.2.2；Trafford Design Code；Toronto Mid-Rise Guidelines | 216u 主路两侧应连续 3–5 层街墙，而不是让双坡仓库和空地交替；主要街道转角需做退台/冠部 |
| 首层商业层高≥4.5m（177u）；小尺度街区入口间距≤20m（≈787u）；塔楼大堂入口占首层立面≤30% | Calgary 4.2.2；Chicago Ground Floor Commercial Guidelines | T1 大堂 288u≈7.3m 已足够；但沿街面不能整段都是大堂实墙，需要分单元、入口、橱窗与灰空间 |
| 首层界面活跃：街墙底层 70% 以上应为活跃临街面、透明玻璃≥60–80%、避开长空白墙 | Newcastle City Centre E5；Melbourne DDO81（80% 地面层为入口/窗）；SF Urban Design Guidelines S5 | 当前西侧整面空墙、配楼裙房贴图单调，需优先补底层橱窗/入口/雨棚，而不是继续加高 |
| 招牌不超立面 20%，不遮窗；雨棚底净高≥9ft（≈108u） | Chicago Guidelines 8.2–8.3 | 现有入口招牌面积偏大但尚可；沿街新招牌必须避开橱窗，雨棚净高≥108u，不压玩家头部/NAV |
| 招牌构件尺度分级：伸出式招牌最大伸出 4.2m（165u）、厚≤0.6m（24u）；人行道上方净空≥3.5m（138u）、车行道上方≥5.8m（228u）；相邻招牌横向净距≥2.4m（94u），对街净距≥3m（118u）；同一竖直面总高≤20m | 香港屋宇署 PNAP APP-126 / 小型工程 C6b；PolyU 霓虹招牌研究 | 本图街宽只有 5.5m、支路 2.8–3.9m，不能照搬 165u；建议压缩为：伸出 40–90u、厚 8–12u、底边离地≥140u、相邻≥90u、对街留≥60–90u，并避开 NAV 主路径 |
| 霓虹招牌类型学：1–3 层以伸出式横招为主，2–4 层为竖向悬挑竖招；路口雨棚/转角墙做大幅招牌；楼顶招牌服务远景天际线 | PolyU《The Imageable City》招牌类型表与结论 | 当前只有 5 块贴墙灯箱 + 8 条细竖管；**缺伸出横招、竖招、雨棚侧墙、转角墙、楼顶招牌 5 类**，所以夜街不成体系 |
| 立面节奏：每约 100ft（30m≈1180u）做一次体量/竖向断点；开间 5–15m（197–590u）；顶部设备要藏进塔冠 | Cambridge Kendall Square；Toronto；Alexandria | T1 每面约 38m 宽，至少应有一处明显的主次分格/入口轴；配楼 17–18m 宽可 2–3 个开间，不宜整面一个材质通铺 |

### 2.2 夜景与灯光

| 规律 | 外部依据 | 对本图的含义 |
|---|---|---|
| 天际线照明 = 塔冠照明 + 塔身中段层次；并非越亮越好，要避免过度照明和均匀泛光 | San Diego Downtown Lighting Plan Goal #1；City of London Lighting SPD 3.11 | 当前 283 盏灯以均匀暖白为主，远景楼缺亮窗/冠部层次；应先建立“暗背景 + 亮冠 + 中等亮度窗带”的层级 |
| 立面线性灯亮暗比 30:70；竖向通高条带 + 天空大堂暖色横带 + 可识别塔冠 | KPF Citymark Tower 照明设计 | 当前塔身 8 条通高竖管 + 两圈完整环带接近“全亮”，应改为 30% 亮条（约 4 条主竖带）+ 若干横向节点 + 塔冠，留出暗面 |
| 精确照明突出入口、柱廊、材质层次；暖白 2700–3500K；“不是照亮整栋楼，而是让石材像从内部发光” | Architectural Record：Metropolitan Museum Plaza 照明改造 | 入口雨棚与门柱保持高识别；塔身用低角度洗墙/窄光束勾边，不靠大功率正面泛光；减少紫/品红整面染墙 |
| 商业街照明色温 2700–4000K 为主，饱和彩光只做点缀；灯杆高度/间距需分级 | CJJ 45-2015；City of London / North Vancouver 街道照明导则（见既有 R517 学习） | 广场/店招以暖白为底，霓虹品红/青/琥珀作为 2–3 个强调色；避免全图青品红 50/50 均分 |
| L4D 经典手法：低角度光、明暗对比、极亮区吸引注意；环境要有灾后故事与贴花 | VDC Left 4 Dead Design Theory；Dead Center 场景分析 | 恢复“被遗弃的城市中心”叙事：CEDA 路障/帐篷、弃车、行李箱、警戒线、涂鸦与海报；用低角度地灯/橱窗光引导路线 |
| 店招照明：暖光 LED 3000–3500K 用于店铺；内部透光招牌可偏冷 5100–7000K；避免闪烁和刺眼 | Iowa City Storefront & Signage Guidelines；Chicago 9.x | 霓虹灯箱与橱窗暖光、路灯暖白分层；节制使用闪烁（Source 的 `style` 可做少量荧光闪烁，不宜全图闪） |

### 2.3 Source 引擎实现要点（本轮新覆盖，补旧报告空白）

1. **env_cubemap / buildcubemaps**
   - `env_cubemap` 在 VBSP 编译时被消费并从 BSP 实体中移除，运行时看不到实体；每个视觉分区放 1 个是安全做法。静态反射表面距墙面约 16u；玩家/模型反射用眼高约 64u；不同光色房间要分开，否则反射错色（VDC `Env_cubemap`、`L4D_Level_Design/Level_Standards`）。
   - 编译后须进图运行 `buildcubemaps`；L4D2 中 `building_cubemaps` 是 launcher-only，需用 VScript：`script Convars.SetValue("building_cubemaps", "1")`（SourceMod 也可 `sm_cvar building_cubemaps 1`）；同时建议 `mat_specular 0` 防止默认反射被烘进去（VDC Cubemaps）。L4D2 构建完后通常需重启游戏或窗口化 Alt+Tab 重新加载材质。
   - `buildcubemaps` 改写的是 `left4dead2\maps\<map>.bsp`（要求文件可写、地图名（含 .bsp）<30 字符、改名/重新编译会使 cubemap 失效）；HDR 图通常要 HDR + LDR 各烘一次，但本图只跑 HDR 时可先只烘 HDR 并验证。
   - L4D2/Source 2013 存在默认 cubemap 残留、黑 VTF 的已知问题；必要时用 `bspzip -deletecubemaps` 或 VIDE 删除旧 cubemap 后重烘。**R586 必须先在独立测试副本上走通全自动流程，再推广到正式图，不能直接赌正式图。**
2. **env_sprite / 光晕**
   - `env_sprite` 是假光晕：`rendermode` 9 为 World Space Glow（体积光晕随距离衰减），5 为 Additive；`HDRColorScale` 控制 HDR 亮度，`GlowProxySize` 做遮挡代理；材质名要带 `.vmt` 扩展名（VDC `Env_sprite`、L4D2 FGD）。
   - `env_lightglow` 适合高对比大区域的非对称光晕；`point_spotlight` 可做灯头光锥，但动态性能开销高，只用于入口/重点路灯（VDC Lighting）。
   - 对本图：给霓虹灯箱边缘、竖招、路灯灯头、雨棚下沿配 `env_sprite`，数量控制约 40–80 个，HDR 亮度分级，最后由现有过曝门禁（过曝像素≥250 占比≤25%）验收，避免“光晕变糊墙”。
3. **环境雾与色调映射**
   - 当前 `env_fog_controller` 雾色 `92 70 146`（紫）、`fogstart 2130`、`fogend 7100`、`maxdensity 0.85`，远景剪影被压成平面。建议改为冷蓝紫/蓝灰分时段：近景（<3500u）几乎无雾，远景 4500–12000u 渐入，`maxdensity` 0.45–0.6；并在改造后用 4 个远景机位+俯瞰验证层次。
   - `env_tonemap_controller`（`tonemap_global`）当前为默认参数（spawnflags 1，无自定义 min/max）；R588 可评估用 `logic_auto` 设置自动曝光上下限与 bloom，但必须先小步测试，防止压暗室内或让霓虹过曝。
4. **天空盒**
   - 当前 VMF 无 `sky_camera`，没有 3D 天空盒；2D 天空之外的世界边界即为虚空/雾。3D 天空盒能做真正无限天际线，但 L4D2 中 `sky_camera` 缩放 1/32，且天空盒内的 sky_camera 只保留在主世界天空盒区域、否则会破坏 NAV；天空盒几何需全转 `func_detail`、`toolsskybox` 密封。**本项目优先用“中心区不移位后的世界内/界外 360° 天际线环 + 雾”解决；3D 天空盒列为 R590 后可选增强，不在第一周冒险引入。**
5. **光照贴图与笔刷预算**
   - 立面/雨棚等近景受光面可对局部面提高 lightmap 分辨率（把 lightmap scale 从 16 调到 8 或 4）；但会增大 BSP 与 vrad 时间，只建议对 T1 首层/入口关键面使用。
   - R582 后 c1 已用 8084 / 8192 刷，c2 7806；剩余余量约 108 刷。后续任何新增实体刷（招牌、雨棚、窗槛墙）都必须配合**替换低层仓库/合并既有 detail 刷**，或改用 `prop_static` 模型（不占世界刷），否则会撞 8192 上限。

---

## 3. 差距清单（按优先级）

| ID | 差距 | 现状证据 | 目标 / 验收口径 | 归属轮次 |
|---|---|---|---|---|
| P0-1 | 城市中心位于西南角，不是地图中心；西/南无配楼 | 塔心 `(-3404,-3370)`，距西/南边界 1320u；5 栋配楼全在 E/N；7/12 候选被占 | 塔心移至地图中部安全区（目标中心 ±600u 内，且四周可留 ≥1650u 高层环）；配楼覆盖 ≥3 个象限（目标 4 个）；西/南俯瞰可见近中景高楼 | R584 |
| P0-2 | 周边是双坡仓库大棚，缺平顶街墙 | `c1_aerial.jpg` 环抱塔楼的大体量双坡屋顶；`coord2map.mjs` 低层住宅/商铺填充 | 塔周 2200u 内不再出现双坡仓库；改为 3–5 层平顶街墙/裙房，带女儿墙、退台、屋顶设备/广告牌；远景机位 4/4 通过 | R585 |
| P0-3 | 塔楼立面读作框架，缺幕墙三件套 | `current_c1_4views.jpg`；`c1_front.jpg`；`curtain_glass.vmt` | 增加每层不透明窗槛墙（spandrel 30–45u 高）、竖向竖梃/翼板、顶部退台+塔冠；正立面第一眼读作“玻璃写字楼”而非梁柱框 | R586 |
| P0-4 | 无 cubemap，玻璃/金属没有场景反射 | `env_cubemap=0`；`curtain_glass` 依赖 `env_cubemap` | VMF 内至少 10–16 个 env_cubemap（首层大堂、T1 四立面、广场、餐厅、空中大堂、观景层、F3 廊桥等）；走通 buildcubemaps 全自动流程；关键玻璃机位可见室内外反射 | R586 |
| P1-1 | 入口广场空、近塔人气低 | r≤1500u：树 12、花箱 5、车 2；中心整片地砖 | 广场分区：入口前厅、咖啡外摆/休憩簇、绿化岛、落客/应急车位、CEDA 检查站；r≤1500u 树≥24、座椅 6–8 簇、车辆 4–6 辆且含 1 公交/1 警车/1 应急车；主镜头空地占比下降 | R587 |
| P1-2 | 沿街首层活跃界面不足、招牌类型单一 | 只有 5 块贴墙灯箱 + 8 条竖管；街墙多为空白/贴图 | 沿主路 4 段连续街墙：底层透明橱窗/入口带雨棚；伸出横招、竖招、转角墙招、楼顶招成体系；相邻间距≥90u、底边≥140u、不压 NAV | R587–R588 |
| P1-3 | 霓虹无光晕、明暗无节奏、雾压平远景 | `env_sprite=0`；灯管通高全亮；雾 2130u 起、0.85 | 40–80 个分级 `env_sprite`（招牌边、路灯、重点灯管）；塔身亮条约 30:70；2–3 个主色系 + 暖白底；远景雾 `maxdensity` 0.45–0.6；过曝门禁仍 PASS | R588 |
| P1-4 | 室内 F1/F5/F7/F8 大而空、空墙长 | 大堂单沙发 + 大蓝墙；F5 11 桌；F7/F8 稀疏长椅；`s7/s8/s9` | F1：4–6 组休憩、12–16 盆绿植、前台/安检/导视/艺术墙/吊灯；F5：24–30 桌 + 4–6 卡座 + 吧台 10–12 座 + 吊灯；F7：4–6 组沙发 + 接待/展陈；F8：8–12 展板 + 3–4 观景镜 + 植物簇；主视角无 >6m 连续空白墙 | R589 |
| P2-1 | 灾后故事/贴花密度不足 | `info_overlay=2`，`infodecal=82`；近塔无 CEDA 簇 | 近塔 2500u 内 6–8 个叙事故障/检查站簇（CEDA 帐篷/路障/沙袋/弃车/行李箱/警戒带）；新增 15–25 个 overlay/贴花（海报、涂鸦、污渍） | R587–R589 |

---

## 4. R584–R590 一周改造路线（设计稿，尚未执行）

> 原则：先结构后装饰；先根因后观感；每轮只动一类问题，编译 → NAV → 54 机位关键图 → 全套门禁全绿后再进入下一轮；R564 起只本地提交，不 push。

| 轮次 | 主题 | 主要改动面 | 量化验收 |
|---|---|---|---|
| **R584** | 城市中心区位与用地冻结 | `coord2map.mjs` 塔心计算（改取路线中段/街区中心，不再贴 SW 边界）；在低层填充前预留：塔基广场环 1250u、近景高层环 1650–3300u、远景天际线环；`city_center.mjs` 候选点按 8 方位重排，每方位至少 1 席位 | 塔心距地图中心 ≤600u；四向到边界 ≥3000u；≥8 个合规候选、覆盖 4 象限；c1/c2/c3 全链回归 |
| **R585** | 360° 天际线与平顶街墙 | 塔周 2200u 内双坡仓库替换为 3–5 层平顶街墙/裙房；`city_center.mjs` 配楼按象限放置 6–8 栋，退台+女儿墙+屋顶设备/广告牌；`BACKDROP_TOWERS` 改为 360° 两圈剪影（近圈 1800–3200u，远圈世界外）；雾参数初步调整 | 东/东南/南/西南/西/西北/北/东北 8 向远景机位均见 ≥3 栋天际线建筑；俯瞰图无双坡仓库占主景；门禁通过 |
| **R586** | 塔楼立面三段式 + 玻璃反射 | `city_tower.mjs`：F2–F8 每层加不透明 spandrel 或窗槛墙、竖梃/翼板加密（开间 197–590u）、入口段保留 F1 通高橱窗；塔冠增加退台/格栅/标识；VMF 加 env_cubemap；在独立测试副本跑通 `buildcubemaps`（VScript）；补 `city_facade_glass`/`city_glass` envmap | env_cubemap ≥10 且成功烘入 BSP（BSP 体积变化记录）；正立面/街侧/大堂关键图反射可见；框架感消失；无新过曝；NAV 不变差 |
| **R587** | 广场与街道界面激活 | `city_center.mjs` 广场家具重排为 6–8 个簇；新增售卖亭/咖啡外摆/花箱树池簇/公交站/落客区；沿主街补底层橱窗与雨棚、入口；CEDA 检查站 + 路障/沙袋/弃车；overlay 海报/污渍 | r≤1500u 树≥24、车辆 4–6、座椅成簇；4 段街墙底层 70% 活跃；新增 15–25 overlay；主镜头无大片空地；门禁/NAV 通过 |
| **R588** | 霓虹夜场光照体系 | `city_tower.mjs` `buildNeonAtmosphere`：塔身竖管改 30% 亮条 + 横向节点 + 塔冠；沿街加伸出横招/竖招/转角/楼顶招牌（遵守压缩间距）；加 40–80 个 env_sprite 光晕 + 少量重点 point_spotlight；暖窗变体 `tower_win_lit_warm`、亮窗比例 20–30%；雾与 tonemap 精调 | 8 向夜景机位霓虹/亮窗/光晕可读；过曝像素≥250 占比≤25%（现有门禁）；env_sprite 40–80；无闪烁滥用；BSP/编译时间在可接受范围 |
| **R589** | 室内 F1/F5/F7/F8 精装 | `city_tower.mjs` 四个主题分支：家具簇、吧台/卡座、前台/导视/展陈墙、吊灯/灯带、植物与地毯/地面分区；空白墙加木格栅/金属板/艺术画/灯箱 | 各层主/反打机位画面密度达标、无大空墙；门禁与体积回归；NAV 主连通率≥95% |
| **R590** | 整合回归与全量验收 | city_c1/c2/c3 全链生成→编译→NAV→54 机位→全套门禁；c1/c2 补 216 全量实拍；整理前后对比图与最终报告；本地 commit | 三图门禁全绿、NAV 主连通≥95%、关键截图无过曝/无黑屏/无穿模；报告落盘；**不 push** |

---

## 5. 主代理裁定与风险

1. **裁定 A（最高优先）**：R584 必须移动/重算城市中心区位，而不是只在 SW 角落加背景。理由：现区位在地图角落，360° 城市结构在几何上不成立；继续加灯/加立面只能改善单面，无法形成城市中心。
2. **裁定 B**：R585 先替换核心区双坡仓库为平顶街墙，再做配楼天际线。理由：当前俯瞰“仓库感”比高楼数量更破坏城市中心感。
3. **裁定 C**：R586 先把幕墙 spandrel/竖梃/塔冠与 env_cubemap 做对，再在 R588 加光晕。没有立面层次时加光晕只会在框架上糊一层光。
4. **风险 1：移动塔心牵动全图。** 塔心变化会影响路线走廊、门、电梯、NAV 与既有 54 机位坐标；R584 必须单独跑全链回归，机位坐标按新塔心重算，不能复用旧图判断。
5. **风险 2：8192 刷预算。** 当前 c1 只剩约 108 刷余量；R585 的街墙替换必须“一换一”或减少旧细节，R588 招牌尽量做在替换后的建筑表面上，并考虑用 prop_static（0 世界刷）承载屋顶设备/部分招牌构件。每轮提交前检查 `solidsTotal` 与 VBSP 日志。
6. **风险 3：L4D2 buildcubemaps 已知兼容性问题。** 先在独立测试副本验证“写 VMF → 编译 → 进图 VScript 烘 cubemap → 保存 BSP → 重启验证反射”的闭环；若自动烘失败，再评估 VIDE/bspzip 注入方案，不能影响主图稳定性。
7. **风险 4：3D 天空盒。** 暂缓；先用界外远景剪影环 + 雾解决。若 R585 后远景仍不足，再单独立项评估，避免在 NAV 上引入不可控变量。

---

## 6. 参考来源

**本地证据**
- `D:\L4D2_Work\_r583_study\boards\current_c1_4views.jpg`、`c1_aerial.jpg`、`c1_front.jpg`、`c1_street.jpg`、`c1_lobby.jpg`
- `D:\L4D2_Work\_r581_c1\city_probe_r582.json`、`gate_r582.json`、`D:\L4D2_Work\_r581_c1\gen\city_c1.gen.stats.json`
- `D:\L4D2_Work\_r581_c2\gen\city_c2.gen.stats.json`
- `D:\L4D2_Work\_r581_c1\gen_r582\city_c1.vmf`（实体/VMF 参数）
- `D:\L4D2_Work\repo\tool\coord2map.mjs` L8430–8447；`tool\lib\city_center.mjs` L33–61、L104–266；`tool\lib\city_tower.mjs` L204–355、L690–748
- `D:\L4D2_Work\repo\reports\r517_bili_roadside_notes.md`（官方 c1m2 密度基线）
- `D:\L4D2_Work\repo\reports\r517_learn_source_lighting.md`、`r569_city_study4.md`（旧学习基线）

**外部规范/资料（本轮检索）**
- VDC Env_cubemap：https://developer.valvesoftware.com/wiki/Env_cubemap
- VDC Cubemaps：https://developer.valvesoftware.com/w/index.php?title=Cubemaps&uselang=zh
- VDC Building cubemaps：https://developer.valvesoftware.com/wiki/Building_cubemaps_(console_command)
- VDC Env_sprite：https://developer.valvesoftware.com/wiki/Env_sprite
- VDC L4D Level Design/Level Standards：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Level_Standards
- VDC Left 4 Dead Design Theory：https://developer.valvesoftware.com/wiki/Left_4_Dead_Design_Theory
- Mississauga Downtown Core Built Form Standards：https://www.mississauga.ca/wp-content/uploads/2020/09/15124804/4-Downtown-Core-Built-Form-Standardsv2010-January-22-2013.pdf
- Calgary Centre City Urban Design Guidelines Section 4：https://www.calgary.ca/content/dam/www/pda/pd/documents/centre-city/urban-design-guidelines/section-4-the-development-guide.pdf
- Belfast Tall Buildings：https://www.belfastcity.gov.uk/Documents/Tall-Buildings
- Trafford Design Code（街墙高宽比）：https://trafforddesigncode.uk/neighbourhoods-and-new-places/urban-structure/
- Chicago Ground Floor Commercial Design Guidelines：https://www.chicago.gov/content/dam/city/depts/dcd/design/Commercial_Design_Guidelines_ADOPTED.pdf
- Newcastle City Centre E5：https://dcp.newcastle.nsw.gov.au/part-e-place-and-precincts/e5-newcastle-city-centre
- 香港屋宇署 PNAP APP-126：https://www.bd.gov.hk/doc/en/resources/codes-and-references/practice-notes-and-circular-letters/pnap/APP/APP126.pdf
- 香港屋宇署伸出式招牌小型工程：https://www.bd.gov.hk/sc/building-works/minor-works/minor-works-items/index_mwcs_items_c6b.html
- PolyU The Imageable City（霓虹招牌类型学）：https://ira.lib.polyu.edu.hk/bitstream/10397/92474/1/Kwok_Imageable_City_Visual.pdf
- San Diego Downtown Lighting Plan：https://www.sandiego.gov/sites/default/files/san_diego_downtown_lighting_plan_2012.pdf
- City of London Lighting SPD：http://www.shturl.cc/30ac7d80d4fbba35a39dc6441c44d956
- KPF Citymark Tower 照明（30:70 竖向条带）：https://www.kpf.com/story/behind-the-design-citymark-tower
- Architectural Record：Metropolitan Museum of Art Plaza 照明：https://www.architecturalrecord.com/articles/11495-folsom-street
- Iowa City Storefront & Signage Guidelines：http://www.shturl.cc/4df42137bd11d3d4e3acc3e78fb9df36
- Dead Center Map Secrets：http://www.shturl.cc/740f21f70196334bc1f7a7d0797abb25

---

**信心指数：8.5/10**（根因与现状数据有本地脚本和实拍支撑；外部规范到本图尺度的换算属设计裁定，待 R584–R586 实测验证。）