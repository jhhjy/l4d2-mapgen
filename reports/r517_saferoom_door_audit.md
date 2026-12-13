# r517_saferoom_door_audit.md —— 腿I 安全门离线审计（量 → NAV → 待实拍）

> 口径：本报告只写事实与数值，不写观感。单位 1 u = 1 inch = 0.0254 m；玩家站高 72 u、蹲高 36 u、宽 32 u；StepHeight = 24 u；nav_slope_limit ≈ 0.7（≈35°）。
> 来源载体（未改动原文件，全部只读）：
> - VMF：`D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf`（3,452,619 B）
> - NAV：`D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav`（3,713,322 B，areas=3177）
> - 官方参照：`D:\L4D2_Work\loose_archive\20261210-2214\c1m1_hotel.bsp`、`c1m2_streets.bsp`
> - 判定源 `reports\r517_criteria.json` 未改动。

---

## 一、尺寸表（VMF 世界刷子 bbox 实测）

### 1.1 起点安全室（玩家出生间，paint 盒 x2125.17–2525.17 / y-738.71–-338.71 / z1276–1300）

| 项目 | u | m | 与玩家站高 72 u 之比 |
|---|---|---|---|
| 门洞净宽（西垛 x2269.17 → 东垛 x2381.17） | 112.00 | 2.8448 | 1.5556 |
| 门洞净高（地坪 z1276 → 过梁底 z1404） | 128.00 | 3.2512 | 1.7778 |
| 墙体厚度（四面墙一致） | 16.00 | 0.4064 | 0.2222 |
| 门槛抬升（brush 推算：填块1840顶面 z1300 − 室内 z1276，待实机/NAV 复核） | 24.00 | 0.6096 | 0.3333 |
| 门框外沿 | 无独立门套/门框刷；洞口两侧为墙垛（西垛1798：x2125.17→2269.17；东垛1805：x2381.17→2525.17），过梁1812 跨洞口 z1404→1468（64 u 高） | — | — |

### 1.2 救援室（finale 间，paint 盒 x-2778.75–-2378.75 / y-764.14–-364.14 / z1276–1300）

| 项目 | u | m | 与玩家站高 72 u 之比 |
|---|---|---|---|
| 门洞净宽（x-2634.75 → -2522.75） | 112.00 | 2.8448 | 1.5556 |
| 门洞净高（z1276 → z1404） | 128.00 | 3.2512 | 1.7778 |
| 墙体厚度 | 16.00 | 0.4064 | 0.2222 |
| 门槛抬升（brush 推算，待复核） | 24.00 | 0.6096 | 0.3333 |
| 门框外沿 | 同起点：无门套刷；洞口由墙垛1873/1880 与过梁1887 围成；另有 `func_door_rotating`（id8470）刷门填满该洞口 | — | — |

### 1.3 量法说明
- 净宽/净高：取洞口两侧墙垛内面间距、地坪到过梁底面的竖直距离，直接读世界刷子 bbox。
- 墙厚：墙垛 bbox 在垂直墙面方向的厚度（四面墙均为 16 u）。
- 门槛：由世界刷子 bbox 推算（填块顶面 − 室内地坪），未做实机/NAV 复核，不计入验收数值。
- 玩家比例：尺寸 ÷ 72 u。

---

## 二、官方实体字段对照（BSP entity lump，srctools 解析）

### 2.1 主对照两行：我方门A（id8441） vs c1m1_hotel 安全室门（checkpoint_entrance）

| 字段 | 我方门A（VMF id8441） | c1m1_hotel（BSP entity） | 单位/说明 |
|---|---|---|---|
| classname | prop_door_rotating_checkpoint | prop_door_rotating_checkpoint | 同类 |
| origin | 2325.17 -538.71 1277 | 1832 4618 1236.37 | u；我方在房间 paint 盒中心，官方在门洞侧缘铰链脚 |
| angles | 0 0 0 | 0 180 0 | pitch 均为 0；yaw 我方缺，官方 180 |
| targetname | checkpoint_entrance | checkpoint_entrance | 同名 |
| model | models/props_doors/checkpoint_door_-02.mdl | models/props_doors/checkpoint_door_-02.mdl | 同模型 |
| spawnflags | （VMF 无此键，缺省=0） | 8192 | 我方缺 |
| distance | （无） | 90 | u；我方缺 |
| hardware | （无） | 1 | 我方缺 |
| skin | （无） | 0 | 我方缺 |
| speed | （无） | 200 | 我方缺 |
| disableshadows | （无） | 1 | 我方缺 |
| rendercolor | （无） | 255 255 255 | 我方缺 |
| axis（铰链轴点） | （无） | 1832 4617.99 1236.36, 1832 4617.99 1236.36（=origin） | 官方铰链脚落在 origin；我方无 axis |
| 补充键 | 无 | spawnpos=2, returndelay=-1, opendir=0, health=0, forceclosed=0, body=0, ajarangles=0 0 0, hammerid=2653671 | — |

### 2.2 附：c1m2_streets 两扇（同口径，样本 2 例）
- checkpoint_entrance：origin -7504 -4584 438，angles 0 270 0，model checkpoint_door_02.mdl，spawnflags 8192，distance 90，hardware 1，speed 200，axis=origin。
- checkpoint_exit：origin 2294 4942 500.367，angles 0 270 0，model checkpoint_door_01.mdl，targetname checkpoint_exit，spawnflags 8192，distance 90，hardware 1，speed 200，axis=origin。

### 2.3 官方洞口净宽/净高区间
- 取不到：官方 BSP 世界几何在 bmodels，本环境无 shapely/brush 投影链，未从 brush 投影稳定提取洞口净空；本腿不做区间编造。实体字段对照已取到（2.1/2.2）。
- 样本数：hotel 1 例、streets 2 例，均为 entity lump 直读。

---

## 三、四条成因逐条判定（裁定47）

| # | 成因 | 判定 | 证据 |
|---|---|---|---|
| 1 | `prop_door_rotating` 的 origin 不在铰链上（Source 用 origin 定旋转轴；放门中心/贴地 → 绕错点转/倒地） | **成立** | 我方 origin=(2325.17,-538.71,1277) 为 paint 盒几何中心，不在南墙洞口（x2269.17–2381.17 / y≈-730），也无 axis 字段；官方 axis 点=origin 且落在铰链脚（2.1）。模型绕错误原点放置/旋转。 |
| 2 | `angles` 的 pitch 写错，门板绕横轴翻 90° | **不成立** | 我方 angles="0 0 0"，pitch=0；官方三例 pitch 均为 0。字段层无 pitch 错误。 |
| 3 | 压根没用 `prop_door_rotating`，门模型当 `prop_static` 摆 → 永远不开 | **不成立** | 我方两扇均为 `prop_door_rotating_checkpoint`（非 prop_static）。全图唯一 prop_static 门模型为 id8324（door_rotate_112.mdl，origin 1725.29 -1754.78 233.15），与两间房无关。 |
| 4 | 有门板但没有门框刷（func_detail/func_brush 门套）→ 门"悬"在空里 | **部分成立** | 洞口有墙垛与过梁，但无独立门套/门框刷；且门板实体 origin 未落入洞口（主因并入成因1）。 |

---

## 四、全图门实体扫描（系统性 vs 个案）

全图 classname 直方图（门相关）：`prop_door_rotating_checkpoint`=2、`func_door_rotating`=1、`prop_door_rotating`=0、`info_changelevel`=2。

| 实体 | classname | origin | angles | targetname | 备注 |
|---|---|---|---|---|---|
| id8441 | prop_door_rotating_checkpoint | 2325.17 -538.71 1277 | 0 0 0 | checkpoint_entrance | 字段缺 spawnflags/distance/hardware/speed/disableshadows；origin=paint 盒中心 |
| id8469 | prop_door_rotating_checkpoint | -2578.75 -564.14 1277 | 0 0 0 | checkpoint_entrance | 与 id8441 完全同型同缺；origin=救援室 paint 盒中心 |
| id8470 | func_door_rotating | （刷门，无 origin） | 0 0 0 | （无） | spawnflags 256 / distance 90 / speed 100 / wait 3；brush bbox x[-2634.75,-2522.75] y[-764.14,-748.14] z[1277,1404]，填满救援室洞口 |
| info_changelevel ×2 | info_changelevel | 2325.17 -538.71 1300 / -2578.75 -564.14 1300 | — | checkpoint_landmark | 纯地标实体，无 model、无门模型，不挂门 |

判定：**系统性缺陷（生成器侧），非单个实体个案**。样本口径：**2 张图 / 4 处门洞——2 处有 `prop_door_rotating`（本图 c32 门A id8441、门B id8469），2 处完全没有（光测试场 `r517_legH_light.vmf` 全图 `prop_door_rotating*` 计数=0，两个"门"只是墙上的洞，无门板/无铰链/无开合，脚本 `tool\r517_door_nodraw_check.py` 实证）**。c32 两扇 checkpoint 实体（id8441/8469）字段缺失模式与放置模式完全一致——均把 origin 取为 paint 盒中心、均缺 spawnflags/distance/hardware/speed/disableshadows、均无 axis。修法应改生成器：发出完整字段集（spawnflags 8192 / distance 90 / hardware 1 / speed 200 / disableshadows 1 / rendercolor）并把 origin 落到铰链脚（带 axis），不是只挪这一个实体；且覆盖凡生成出的室内盒（起点间/救援间/测试场），15 图全部复用该路径。

---

## 五、NAV 断点（r517_c32_pass1_restored.nav 实读）

### 5.1 口径对账（24 vs 27）
- 实读：areas=3177；主分量=2774（main_ratio=0.873151）；孤立区=403；**非主分量块=24**（四方向连接表 BFS，同 r517_orphan_ids.py 口径）。
- 另一口径（四方向+梯子边，r494_nav_conn_audit.py）：总块=25，主仍 2774，孤立区仍 403。
- 用户口述"27 块"在本 NAV 实读中不存在：既非 24（非主块），也非 25（含梯子总块）。差异属数法/目视估计，不采用、不抹平；以实读为准。
- 来源：`reports\p2_step1_result.json`（areas=3177, main_component=2774, main_ratio=0.873151）与本腿复算一致。

### 5.2 贴门/贴框/贴门槛/贴 attr 的孤立块：0 块（硬结论）
**硬结论：门不是 24/25 块孤立区的来源，"门很可能解释 87.32% 一部分"的猜测按实测不成立。** 403 个孤立区全部位于别处（高层平台/远端地块），与门、门框、门槛、attr 体积无贴接关系。
- 主分量覆盖两间房内部（start_cp 投影内主分量 18 区、rescue_cp 10 区；中心落入 attr 盒各 2 区），两洞口两侧均有主分量区，NAV 在门洞处连通。
- attr 盒内孤立区=0（start_cp orphan=0 / rescue_cp orphan=0）。

### 5.3 距门最近的两个近 attr 孤立块（不贴门，列入备查）

| 块 | 区数 | 面积 m² | 质心 (x,y,z) | z 范围 | 到门B origin | 到 attr 盒 | 断因初标 |
|---|---|---|---|---|---|---|---|
| #1（n=222） | 222 | 351.915 | -2203.24, 249.80, 2348.91 | 2299.03–2515.91 | 1090.0 u | 66.1 u | 其它：高层平台（z≈2300–2516，较主层 z≈1280 高约 1000 u）无连接，非门槛/门刷/门实体/attr 覆盖 |
| #20（n=1，区2318） | 1 | 0.806 | -2275.0, -337.5, 2299.03 | 2299.03 | 1090.0 u | 107.1 u | 同上：高层单区，非门相关 |

- 断因五类核对：门槛抬高>24（不适用，门区无孤立块）；门刷子没开 nav 洞（不适用，洞口两侧主分量连通）；prop_door_rotating 挡连接（不适用，门实体在房间中心、未切断主路径）；func_nav_attribute_region 盖住可走面（不适用，attr 盒内无孤立区）；其它=上述高层平台。
- 全量 24 块摘要见 `D:\L4D2_Work\_r517\observe\saferoom_door\nav_door_break.json`。

---

## 六、机位预算表（未注入 VMF，待修复后随开关态一并拍）

> 禁 setpos；机位走 VMF 预置 point_viewcontrol（origin/angles/FOV 75 写进 VMF 再编译）。下列为预算坐标，未注入、未实拍。

| 计划机位 | 用途 | 预算 origin (x,y,z) | 预算 angles (pitch,yaw,roll) | FOV | 状态 |
|---|---|---|---|---|---|
| cam01 | 外侧正面 | 2325.17, -800, 1300 | 0 90 0 | 75 | 未注入 |
| cam02 | 侧 45° | 2220, -800, 1300 | 0 45 0 | 75 | 未注入 |
| cam03 | 门框近景 | 2325, -745, 1330 | 0 90 0 | 75 | 未注入 |
| cam04 | 门槛地面近景 | 2325, -730, 1278 | 0 90 0 | 75 | 未注入 |
| cam05 | 内侧视角 | 2325, -690, 1310 | 0 -90 0 | 75 | 未注入 |
| cam06 | 开态（修复后） | 2325, -790, 1300 | 0 90 0 | 75 | 未注入 |
| cam07 | 关态（修复后） | 2325, -790, 1300 | 0 90 0 | 75 | 未注入 |
| cam08 | CHECKPOINT 牌位关系 | 2325, -600, 1330 | 0 90 0 | 75 | 未注入 |

## 七、截图清单
- 本腿未实机取景：0 张。原因：实机 pvc 注入+vbsp 编译+零键控截图链未在本腿离线预算内完成；开关态三图（开态/关态/门槛近景）属修复三件完成后的验收项，随修复一并拍。不用旧图冒充。

## 八、本腿产物
- 解析脚本（default-workspace\tool\）：r517_door_audit.py、r517_official_door_probe.py、r517_room_measure.py、r517_nav_door_break.py、r517_nav_room_probe.py、r517_nav_attr_check.py、r517_door_measure.py。
- 数据产物（D:\L4D2_Work\_r517\observe\saferoom_door\）：door_inventory.json、official_door_probe.json、room_measure.json、nav_door_break.json、nav_room_probe.json、nav_attr_check.json、door_measure.json。

---

## 九、修复与验收（裁定47）

### 9.1 改动点（生成器源码 + 运行期补丁，原件 c32 未改）

**生成器源码 `tool\coord2map.mjs`（checkpoint 门块 6122–6164），15 图全部复用该路径：**
1. 铰链 origin 落门洞侧缘铰链脚，不再放房间中心（6127–6136：按 best.k 四向 `y-/y+/x-/x+` 定铰链脚坐标）；
2. 官方字段集（6156–6162）：spawnflags 8192 / distance 90 / hardware 1 / skin 0 / speed 200 / disableshadows 1 / rendercolor 255 255 255；
3. `func_detail` 门套刷：两垛 reveal + 门楣 trim，按洞口净尺寸贴墙不留缝（6137–6150）。

**运行期补丁 `tool\r517_doorfix_build.py`（本腿两处连拍链离线缺陷修复，改在脚本内）：**
- 修复①：`cmd_shot`（point_servercommand）补 `command="screenshot"`——原版只建实体无 command 键值，收到 Command 输入也无命令可执行，是上一轮零帧的根因之一；
- 修复②：pvc FOV 键 `fieldofview` 改为 `fov`——point_viewcontrol 读 `fov`，错写 `fieldofview` 会回退默认 90，达不到 FOV75 预算。

### 9.2 门字段补齐表（改前 / 改后 / 依据）

| 字段 | 改前（c32 现状） | 改后（修复版） | 依据（c1m1_hotel checkpoint_entrance） |
|---|---|---|---|
| origin（门A id8441） | 2325.17 -538.71 1277（房间中心） | 2269.17 -730.71 1276.00（西垛铰链脚） | 官方 origin 落铰链脚，非盒中心 |
| origin（门B id8469） | -2578.75 -564.14 1277（房间中心） | -2634.75 -756.14 1276.00（西垛铰链脚） | 同上 |
| angles | 0 0 0 | 0 0 0（yaw 待实机核对扫过洞口） | pitch 0；官方 0 180 0 |
| spawnflags | 缺 | 8192 | 官方 c1m1_hotel |
| distance | 缺 | 90 | 官方 |
| hardware | 缺 | 1 | 官方 |
| skin | 缺 | 0 | 官方 |
| speed | 缺 | 200 | 官方 |
| disableshadows | 缺 | 1 | 官方 |
| rendercolor | 缺 | 255 255 255 | 官方 |
| axis | 缺 | origin 两点同值 | 官方 axis 与 origin 同值 |

门套刷 6 块（克隆合法六面盒刷重写目标盒面，避免手写平面 bounds out of range）：
- 起点：西垛 x[2265.17,2269.17]、东垛 x[2381.17,2385.17]、门楣 x[2269.17,2381.17] z[1404,1408]；
- 救援：西垛 x[-2638.75,-2634.75]、东垛 x[-2522.75,-2518.75]、门楣 x[-2634.75,-2522.75] z[1404,1408]。

### 9.3 编译与离线预检

- VBSP_RC=0；leak=0（无 .lin 泄漏点文件，日志无 leak/leaked/**** 标记）；vvis -fast RC=0；vrad RC=0；成品 BSP 19,986,184 B 已入 maps。
- preflight `r520_preflight.py`：S4 prop_door_rotating 计数=2 **PASS**；S1 sky_camera=0 / S3 大块 NODRAW=1 两项 FAIL 已对原始 c32 跑同一 preflight 对照，系原图既有、非本次引入。
- 离线坐标核查：max_abs_coord=6944.51，world bbox [-4321,-4321,-416]..[4321,4321,6944.5]，在 Source ±16384 内；日志中 "Host_EndGame: Map coordinate extents are too large" 非本图所致，系兄弟腿 r521_uv/r522_noshot 混入共享 console.log。

### 9.4 实机验收三图（开态 / 关态 / 门槛近景）

- **未取得**：进图单实例闸门被兄弟腿 PID 21116 占用，本腿无独占起图窗口；上一轮 relay 零帧根因已离线定位（cmd_shot 缺 command、pvc FOV 键写错）并修复重编，待干净独占窗口复拍。
- 关态三条判定（不漏光 / 不穿地 / 不偏轴）须待图后逐条给数值或像素描述，禁止"看起来正常"。
- status.json：ABORT（验收三图未取得；编译与离线预检完成），落 `_runs\20261213_doorfix_01\status.json`。
