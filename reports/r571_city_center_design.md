# R571 city 城市中心感与真立面设计（c3 首图）

## 0. 用户要求与主代理裁定
- 用户要求（原文要点）：楼再大一点；外体要有窗户；外立面不能像贴图；外部更美观真实；要有城市中心感；更多玻璃（廊桥、落地玻璃窗）；最终要看成品实拍图。
- 主代理裁定：以“真几何窗 + 真透明玻璃 + 三段式塔冠 + 周边高层天际线 + 街道家具”重做 c3 外立面；质量优先，不再用烘焙窗格贴图/发光小盒冒充窗户。R570 的 BGR888 玻璃已定位并换成 RGBA8888 真透明（gltest 3 站已目检透光）。

## 1. 学习依据（沿用 R564 报告与补充检索）
- 高层建筑三段式：base（裙房/街墙 3–5 层）+ middle（标准层竖向线条/窗格/退台）+ top（塔冠/机电遮蔽/天际线）——Mississauga Downtown Core Built Form Standards（podium/middle/top、3–5 层 streetwall、stepback、vertical articulation）
  https://www.mississauga.ca/wp-content/uploads/2020/09/15124804/4-Downtown-Core-Built-Form-Standardsv2010-January-22-2013.pdf
- 高层下部与地面关系同塔顶同等重要：透明大堂、入口雨棚、连续铺装与街道家具——CTBUH《How Tall Buildings Meet the Ground Is as Important as How They Meet the Sky》
  https://global.ctbuh.org/resources/papers/download/265-how-tall-buildings-meet-the-ground-is-as-important-as-how-they-meet-the-sky.pdf
- 塔楼竖向节奏、退台与塔冠：Toronto Tall Buildings Guidelines
  https://www.toronto.ca/wp-content/uploads/2018/03/9712-City-Planning-Downtown-Tall-Building-Web.pdf
- 参考案例：Gensler 星扬西岸中心（竖向线条+退台塔冠+滨江城市中心）
  https://www.archiposition.com/items/20221017023440
- 参考案例：柳州保利国际中心（切角/旋转塔楼与裙房）
  https://www.gooood.cn/liuzhou-poly-international-centre-china-by-dp-architects.htm

## 2. c3 现状诊断（R570 实拍证据）
- `D:\L4D2_Work\_r570_c3\preview\contact_old_r570.jpg`：塔楼为 1600×1600u、总高 2220u（56.5m）方盒，外立面全为烘焙窗格贴图；周边为 6–12m 低矮棚屋与空广场，无城市天际线。
- `D:\L4D2_Work\_r570_c3\preview\contact_glass_r570.jpg`：R570 落地玻璃为不透明印刷玻璃格（旧 `curtain_glass.vtf` 为 BGR888 无 alpha）。
- R571 gltest（`contact_gltest.jpg`）：新 RGBA8888 玻璃已透光，廊桥与 F8 内外可互相看到；透明度/雾感仍偏白，需降低 alpha 与基础色再验。

## 3. R571 落地设计（全部几何可编译、可 NAV、可回归）
### 3.1 塔楼真实外立面（局部坐标 H=800，墙厚 W=16）
- F1 大堂：0–24 基座勒脚；24–240 通高透明橱窗玻璃（南立面绕开 x∈[-28,28] z∈[0,72] 主入口门，门顶 72–240 为玻璃亮窗）；240–288 过梁墙。四面连续玻璃，大堂/前台对街道可见。
- F2–F6 标准层：每层 `z0+0..z0+24` 窗台墙、`z0+24..z0+120` 96u 高透明落地窗带、`z0+120..z1` 窗楣墙；直接露出真实房间（办公室/会议室/餐厅/机房），不是贴图。
- F7 空中大堂：四面 1008–1144 整层落地玻璃（由原西翼扩为四面）；F8 观景前厅：四面 1152–1296 整层落地玻璃。
- F7–F8 与上部玻璃统一使用 5 根/面 288u 间距的竖向巨型铝肋（截面 24×36u，凸出外立面 36u），既是结构竖梃也是立面竖向节奏；原 R570 细竖梃取消以回收笔刷。
- 9F–塔冠底（1296–2220）：真实玻璃幕墙外皮（4 面透明玻璃）+ 内部 6 道楼板（144u 层高节奏）+ 内退 72u 深色铝内衬墙 + 4 盏室内暖灯，形成有进深的真窗与可见楼层线；不再使用烘焙窗格。
- 转角 4 根 48×48u 转角柱（通高 0–2220，略凸出立面 12u），收口玻璃转角。
- 水平“竹节”铝/混凝土腰线 5 道（z=720/1008/1296/1656/2016，凸出 24u、高 24u），强化三段式与阴影节奏。
- 入口雨棚：南入口外挑 280u 玻璃/铝雨棚（x∈[-260,260], y∈[-1080,-800], z 100–116），2 根钢柱落在广场，配暖光筒灯。
- 塔冠：屋顶保留可用露台；四角设置 3 段退台角塔（由 120²→80²→40²，顶标高 3160u）+ 2 道连接环梁 + 屋面中央（y=260 机房旁）收分尖塔到 3300u（83.8m，对齐 R564 设计高度），形成可识别天际线；塔冠设 2 盏冷白洗墙灯。

### 3.2 城市中心区（新建 `tool/lib/city_center.mjs`）
- 以塔心为圆心、半径 1900–3000u 的空地（避开路线走廊 ≥650u、避开既有障碍与合成楼）布置 5–7 栋 1300–2500u 高层（约 33–63m），每栋三段式：裙房（2–3 层高、外扩 120–200u）+ 主塔（二次退台）+ 屋顶机房/塔冠；材质用既有 Valve 城市高层 `composite003/005/007` 玻璃/石材幕墙，配竖向铝肋与腰线。
- 塔楼基座人行道/广场四周补种 20 棵行道树、8 盏路灯、8 张长椅、4 个花箱（prop_static，装饰 solid=0 不改 NAV 通行）；形成城市中心街景。
- 对 c3 生效；city_c1/c2 后续批次再同步（本轮验收 c3）。

### 3.3 玻璃材质调优（R571b）
- `curtain_glass.vtf` 保持 RGBA8888；把 alpha 从均值 74.5 降到约 42（min 34/max 50），基础 RGB 调暗为淡蓝灰（约 0.42–0.58），VMT 保留 `$translucent 1/$nocull 1/$envmap env_cubemap` 但把 `$envmaptint` 降到 `[0.18 0.22 0.28]`，减少乳白雾感，提高通透。

## 4. 验收判据（R571）
1. `city_c3.vmf` brushAudit solids ≤ 8192（目标 ≤ 8100）。
2. vbsp/vvis/vrad 无 ERROR/LEAK，`parallelLines=0`，无静默删除 prop 报错。
3. NAV 主连通率 ≥95%，廊桥 3 个 NAV area 仍在主连通块。
4. 实拍：新增/保留至少 30 站覆盖（外观街景、塔冠天际线、入口雨棚、F1 大堂外望、F2–F6 外窗、F7/F8 落地玻璃内外、廊桥内外）；逐张目检并给联络表。
5. 报告 + 本地 commit（不 push）。