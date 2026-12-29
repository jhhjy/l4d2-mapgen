# R690 只读学习：`func_rotating` 在 skyisle 云海与 city 钟楼指针上的问题复核

- 轮次：R690（只读学习线，不参与主代理门禁、仓库写入、编译、NAV 与游戏运行）
- 日期：2026-12-30
- 复核对象：
  - `D:\L4D2_Work\repo\tool\gen_skyisle.mjs` 的 `cloudPlane()` 与三关云海参数
  - `D:\L4D2_Work\repo\tool\lib\clouds.mjs` 的 `addCloudLayers()`
  - `D:\L4D2_Work\repo\tool\coord2map.mjs` 的钟楼 `func_rotating` 指针
  - `D:\L4D2_Work\repo\tool\lib\vmf.mjs` 的笔刷实体写出逻辑
- 主证据：本机 L4D2 源码树 `D:\L4D2_Work\l4d2_src\l4d2_src-main` 与 R689 学习记录；在线 VDC/FGD 仅作对照。
- 约束遵守情况：本轮未启动游戏、未编译、未修改 `repo` / `autopilot` / guard 锁 / 游戏目录；仅新建并写入 `D:\L4D2_Work\_r690_study\`。

## 0. 结论摘要（先看这里）

1. **skyisle 三关云板当前全部转错轴**：`cloudPlane()` 只写了 `spawnflags "1"`（Start ON），没有写 Z 轴位；按本机源码，未设 Z/X 位时默认绕 **Y 轴**旋转。水平云板会变成竖向翻滚的大板，而不是在云海平面内缓慢旋转。
2. **skyisle 云板当前是实体碰撞体**：未设 `Not Solid(64)`，`func_rotating` 默认 `SOLID_VPHYSICS`。第一层云板在 `-480 / -320 / -600`（三关不同），玩家从岛缘掉下去会落在一层看不见的实体云板上，而不是继续坠落；云板还与岛体（最底约 `-2080`）相交。
3. **负 `maxspeed` 不会反向**：源码在 `Spawn()` 与 `SetTargetSpeed()` 都取 `fabs()`，所以 `cloudPlane(..., -0.22)` 实际仍是 `+0.22`；想反向必须用 `Reverse Direction(2)` 位。
4. **skyisle 云板方块旋转后会越出天空盒**：天空盒内壁半宽 `5200`，云板半宽 `4800/5000`，旋转后角半径 `6788/7071`。绕 Z 轴正常旋转时，`4800` 板约转 `5.0°`（按 `0.22°/s` 约 23 秒）就出界；`5000` 板约 `2.34°`（按 `0.30°/s` 约 8 秒、按 `0.18°/s` 约 13 秒）就出界。源码注释“半宽都收在 ±5200 以内”只对未旋转的 0° 状态成立。
5. **city 钟楼指针缺少 `origin`，旋转支点落在世界原点 `(0,0,0)`**：`doc.brushEntity()` 不自动生成 `origin`；VBSP 对没有 `origin` 的笔刷实体把实体原点留在 `(0,0,0)`。指针会绕地图原点公转，而不是绕钟楼转。
6. **city 钟楼指针的键名写错**：代码写的是 `maxrotation` 和 `start`，但 `CFuncRotating` 只认 `maxspeed`；`maxspeed` 缺省为 0 时回退 `100°/s`，所以实际转速约 100°/s（约 3.6 秒一圈），不是注释所说的 60°/s。`start` 无效，但 `spawnflags 1` 仍会延迟 0.2 秒启动。
7. **city 钟楼指针还叠加了轴/可见性/碰撞问题**：当前笔刷是一根 6×6×120 的竖直方条，位于塔楼中心、屋顶板（`bodyTop` 到 `z1`）下方和外围墙体之内；按常规楼体生成路径，它被屋顶和立面封闭，外部看不见。若作为屋顶风向标应放到 `z1` 以上并绕 Z 轴；若作为立面钟针应贴在立面外侧、绕垂直于立面的水平轴旋转，支点放在钟面中心。
8. **本机源码与在线 VDC/FGD 的轴位标注冲突**：本机源码是默认 Y 轴、`4=Z 轴`、`8=X 轴`；VDC 与 L4D2 FGD 页面写的是 `4=X 轴、8=Y 轴`。本记录以本机源码为主证据，并把“在实机二进制上做 A/B 轴位验证”列为后续必做验收项，不能只凭文档定案。

## 1. 关键机制复核（本机源码为准）

### 1.1 轴位与默认轴

| 位/值 | 本机源码含义 | 证据 |
|---|---|---|
| 未设 Z/X 位 | **默认 Y 轴**（`m_vecMoveAng = QAngle(0,1,0)`） | `game/server/bmodels.cpp:660-671` |
| `4` | 本机源码按 `SF_BRUSH_ROTATE_Z_AXIS` 处理为 **Z 轴** | `game/server/util.h:526`；`bmodels.cpp:660-663` |
| `8` | 本机源码按 `SF_BRUSH_ROTATE_X_AXIS` 处理为 **X 轴** | `game/server/util.h:527`；`bmodels.cpp:664-667` |
| `2` | 反向：把 `m_vecMoveAng` 取反 | `bmodels.cpp:676-679` |
| `1` | Start ON：延迟约 0.2 秒后调用 `SUB_CallUseToggle` | `bmodels.cpp:714-718` |
| `16` | Acc/Dcc 加速/减速 | `bmodels.cpp:19`，`1157-1198` |
| `32` | Fan Pain：按角速度伤害触碰者 | `bmodels.cpp:20`，`796-805` |
| `64` | Not Solid：加 `FSOLID_NOT_SOLID`，且不创建 VPhysics shadow | `bmodels.cpp:21`，`686-695`，`754-761` |

**重要矛盾**：
- `bmodels.cpp:390-393` 的文件注释写“It will rotate around the Z axis by default”，但实际代码在 `660-671` 是 `Z -> X -> 默认 Y`。这和 `coord2map.mjs:3231` 的注释“Z 轴 60°/s”以及 `gen_skyisle.mjs` 把 `spawnflags "1"` 当作水平云海旋转的假设一致地踩了同一个坑——注释不是实现。
- 在线 VDC `func_rotating` 页面与 L4D2 FGD 写 `4=X Axis、8=Y Axis`，与本机 `util.h/bmodels.cpp` 的 `4=Z、8=X` 相反。**后续实机验证必须先用视觉 A/B 确认当前安装的 L4D2 二进制采用哪套轴位**；本记录的修复建议以本机源码的 `4=Z` 为主方案，并把 `8` 作为实机反证后的备选。

### 1.2 速度：负号丢失与缺省回退

- `Spawn()`：`m_flMaxSpeed = fabs(m_flMaxSpeed); if (m_flMaxSpeed == 0) m_flMaxSpeed = 100;`（`bmodels.cpp:705-709`）。
- `SetTargetSpeed()` 同样先 `flSpeed = fabs(flSpeed);`，再根据 `m_bReversed` 决定是否取负（`bmodels.cpp:1140-1152`）。
- 因此 `maxspeed "-0.22"` 不是反向速度，而是被取绝对值成 `+0.22`；反向只能靠 `spawnflags` 的 `2` 位或 `Reverse` 输入。
- 只认 `maxspeed` 键（`DATADESC`：`DEFINE_KEYFIELD(m_flMaxSpeed, FIELD_FLOAT, "maxspeed")`，`bmodels.cpp:470`）；写 `maxrotation` 不会生效，缺省/为 0 就回退 `100°/s`。
- 没有 `16(Acc/Dcc)` 时，`SetTargetSpeed()` 直接 `UpdateSpeed()` 瞬时到目标速度（`bmodels.cpp:1154-1161`）；Start ON 只是先等 0.2 秒再启动。

### 1.3 实体碰撞与 `solidbsp`

- `Spawn()` 先 `SetSolid(SOLID_VPHYSICS)`；没有 `64` 时 `RemoveSolidFlags(FSOLID_NOT_SOLID)`、`MOVETYPE_PUSH`；有 `64` 时加 `FSOLID_NOT_SOLID`（`bmodels.cpp:681-695`）。
- `CreateVPhysics()` 仅在非 `FSOLID_NOT_SOLID` 时执行 `VPhysicsInitShadow(false,false)`（`bmodels.cpp:754-761`）。因此云板和装饰指针如果不设 `64`，就会产生真实碰撞体。
- 只有显式写 `solidbsp=1` 时才会在 Spawn 末尾改 `SetSolid(SOLID_BSP)`（`bmodels.cpp:739-742`）；当前云板和钟针都没写 `solidbsp`，所以是默认 VPhysics，而不是 BSP 实体碰撞。

### 1.4 旋转支点由实体 `origin` 决定（钟楼指针的关键）

- VBSP 加载实体时先 `memset` 清零，再用 `GetVectorForKey(mapent, "origin", mapent->origin)` 读取实体 `origin`；只有实体 `origin` 非零时才把笔刷平面减去该原点（`utils/vbsp/map.cpp:1647-1649, 1684-1706`）。
- `CONTENTS_ORIGIN` 的 origin 笔刷只是另一种设置 `origin` 的途径（`map.cpp:3350-3377`）；没有 origin 笔刷/没有 `origin` KV，实体原点就是 `(0,0,0)`，不会有“自动取笔刷中心”。
- `tool/lib/vmf.mjs` 的 `brushEntity()` 只把传入的 `kv` 原样写出，不会自动补 `origin`（`vmf.mjs:681-717`）；`prismEntity()` 同理（`vmf.mjs:1020-1053`）。所以 skyisle 的 `cloudPlane()` 因为显式传了 `origin: "0 0 z"`，支点正确；city 钟楼因为没传 `origin`，支点错误。

## 2. `gen_skyisle.mjs` 三关云海复核

### 2.1 当前实际参数（三关）

- 天空盒：`SKY_HALF=5200, SKY_TOP=3400, SKY_BOT=-3200`（`gen_skyisle.mjs:61`）；外壳是 6 面 `TOOLS/TOOLSSKYBOX`/底部 nodraw 的普通天空盒房间，不是 3D skybox；VMF 中无 `sky_camera`。
- 云层调用：`cloudPlane(z, half, mat, speed)` 写 `func_rotating { origin: "0 0 z", maxspeed, spawnflags: "1" }`（`gen_skyisle.mjs:387-398`）。
- 三关 `cloudDz`：c1 `[0,0,0]`、c2 `[160,260,120]`、c3 `[-120,-220,-160]`（`gen_skyisle.mjs:53-55`）。

| 关卡 | 第一层 (half/speed) | 第二层 | 第三层 |
|---|---|---|---|
| c1 | z=-480, half=4800, speed=-0.22 | z=-1400, half=5000, speed=0.30 | z=-2300, half=5000, speed=0.18 |
| c2 | z=-320, half=4800, speed=-0.22 | z=-1140, half=5000, speed=0.30 | z=-2180, half=5000, speed=0.18 |
| c3 | z=-600, half=4800, speed=-0.22 | z=-1620, half=5000, speed=0.30 | z=-2460, half=5000, speed=0.18 |

已生成的 `skyisle_c1.vmf` 也证实了实际输出：3 个 `func_rotating` 均为 `origin "0 0 z"`、`maxspeed` 分别 `-0.22/0.3/0.18`、`spawnflags "1"`，没有 `64`、`solidbsp` 或轴位（`skyisle_c1.vmf:16486-16490, 16564-16567, 16642-16645`）。

### 2.2 问题清单

#### R690-F01（严重）只写 `spawnflags "1"` → 默认 Y 轴，云海变成竖向翻滚板

- 证据：`gen_skyisle.mjs:389-390` 只写 `spawnflags: "1"`；`bmodels.cpp:660-671` 默认 `m_vecMoveAng=QAngle(0,1,0)`；`util.h:523-527` 中 Z 轴位是 4（本机源码）。
- 后果：水平方形云板绕 Y 轴转动，`0.2s` 后启动并瞬时到速；云板从水平面逐渐倾斜，约 1~5 分钟后变成竖直薄片，从岛上看只剩一条边；同时大面积扫过岛体、玩家和天空盒外壳。三关全部受影响。
- 修复方向：云板应明确加 Z 轴位。按本机源码，水平旋转位掩码为 `Start ON(1) + Z 轴(4) + Not Solid(64) = 69`；反向层再加 `2` 得 `71`。

#### R690-F02（严重）没有 `Not Solid(64)` → 云板是实体地板/巨型碰撞体

- 证据：`gen_skyisle.mjs:389-391` 无 `64`；`bmodels.cpp:681-695` 默认 `SOLID_VPHYSICS`；`bmodels.cpp:754-761` 会创建 VPhysics shadow。
- 后果：
  - 第一层 z=-480（c2 -320、c3 -600）是玩家从岛缘坠落会经过的高度；实体 VPhysics 会让玩家落在一层“看不见的云板”上，而不是继续掉出地图/触发坠落死亡。
  - 云板与岛体相交（岛体 `islandBody()` 22 层×80u + 岩柱 320u，底部约 -2080；见 `gen_skyisle.mjs:122-140`）。第一层和第二层（-480/-1400 附近）都穿过岛体；实体大板与静态世界相交会造成物理/推挤隐患。
  - `Blocked()` 虽可造成 `m_flBlockDamage`，但当前未设 `dmg`（默认 0），所以主要危险不是伤害，而是隐形承托与 `MOVETYPE_PUSH` 推挤。
- 修复方向：云板是装饰性加法面片，必须加 `64`（同时不要设 `solidbsp=1`，避免和 `FSOLID_NOT_SOLID` 混用）。

#### R690-F03（高）`maxspeed` 为负数 → 反向意图失效

- 证据：`gen_skyisle.mjs:396` 第一层 `speed=-0.22`；`bmodels.cpp:705` 的 `fabs` 与 `1146` 的 `fabs`。
- 后果：第一层实际以 `+0.22°/s` 与第二层同向旋转，原设计“第一层反向、第二层正向”的层次感丢失；第三层也是正向。
- 修复方向：`maxspeed` 永远写正数；反向层用 `2(Reverse Direction)` 位。例如第一层 `maxspeed "0.22", spawnflags "71"`（1+2+4+64），第二层 `0.30/69`，第三层 `0.18/69` 或 `71` 视设计。

#### R690-F04（高）方块旋转后越出天空盒边界

- 证据：天空盒内壁半宽 5200（`gen_skyisle.mjs:61,99-104`）；云板半宽 4800/5000（`396-398`）。正方形绕中心旋转 θ 后轴对齐半宽为 `h(|cosθ|+|sinθ|)`，角半径为 `h√2`。
- 计算：
  - `h=4800`：角半径 `6788.2`；超过 5200 的起始角约 `5.00°`；按实际 `0.22°/s` 约 `22.7s`。
  - `h=5000`：角半径 `7071.1`；起始角约 `2.34°`；按 `0.30°/s` 约 `7.8s`，按 `0.18°/s` 约 `13.0s`。
- 后果：即使修好 Z 轴，旋转一段时间后云板四角会切进天空盒墙体/底部/外部 void，出现边缘被截断、云海缺角、在墙边闪烁或消失；由于外层是普通世界 `TOOLS/TOOLSSKYBOX` 壳，不是 3D skybox，越界部分没有可靠的远景兜底。
- 修复方向（任选其一，优先 A）：
  - **A. 缩小半宽**：正方形半宽收到 `≤ 5200/√2 ≈ 3632`，留安全余量取 `3600`；覆盖直径 7200u，仍大于主岛直径 4800u，可覆盖台地主要视野。
  - **B. 改用能在任意旋转下保持在圆内的形状/分块**：注意当前 `vmf.mjs:prismEntity()` 的顶/底面只用三个点定义（`1020-1053`），不能直接传 12 边形当圆盘；若要做多边形圆盘，必须先修 `prismEntity()` 或改用多块矩形拼圆，成本高于 A。
  - **C. 取消旋转、改静态云板 + 材质滚动**：若只需要“云漂移”观感，可把云板改成静态笔刷，在 VMT 上用滚动代理做 UV 平移；这不属于 `func_rotating` 修复范围，可另行评估。

#### R690-F05（中）近层云板与岛体相交，可能产生切边/接缝

- 证据：岛体最底约 `-2080`（`gen_skyisle.mjs:122-140`：22 层，每层 step=80，`-22*80-320=-2080`）；第一层 z=-480/-320/-600、第二层 z=-1400/-1140/-1620 都落在岛体高度范围内。
- 后果：即使改成非实体，水平加法云面穿过不透明岩体，会在岩体轮廓处产生明显的交界线/闪烁接缝；若仍是实体，则与岛体静态碰撞重叠更危险。
- 修复方向：将第一/二层降到岛底以下（会削弱“贴着岛缘的云海”效果），或对近层做“岛体投影范围挖空/四条外围带”处理（避免穿过岛体），或先在实机确认该接缝是否可接受再决定。不要用“抬高云板”掩盖，云板必须低于可走台地。

### 2.3 建议的最小修复形态（供后续轮次落地，本轮不修改代码）

```js
// 云板：Start ON(1)+Z轴(4)+Not Solid(64)=69；反向层再加 2=71
// maxspeed 必须为正数；half 收到 3600，避免旋转后角半径 5091 > 天空盒半宽 5200
const reverseFlag = speed < 0 ? 2 : 0;
doc.prismEntity("func_rotating", {
  origin: `0 0 ${z}`,
  maxspeed: String(Math.abs(speed)),
  spawnflags: String(1 + 4 + 64 + reverseFlag),
}, quad, z, z + 4, { top: mat, side: MAT.nodraw, bottom: mat });
```

同时把调用处的 `half` 从 `4800/5000` 收到 `3600`，并处理 F05 的穿岛问题。

## 3. `tool/lib/clouds.mjs` 复核（city 动态云层）

- `addCloudLayers()` 当前写出：
  - `origin: cx cy z`（支点正确）；
  - `maxspeed: L.speed`，第二层 `speed: -0.22`（负号会丢失）；
  - `spawnflags: "1"`（无 Z 轴、无 Not Solid）；
  - 半宽 `hx=(gx1-gx0)*L.half/2`，`L.half=1.35/1.55`，即云板宽为网格包络的 1.35/1.55 倍（`clouds.mjs:46-68`）。
- 与 skyisle 同源问题：默认 Y 轴翻滚、实体碰撞、负速度失效。
- 额外边界风险：`coord2map.mjs` 的普通外包壳是 `gx0-160 .. gx1+160`（`5254-5288`）；在未启用 `OUTLINE_ACTIVE` 外扩时，`0.675×W / 0.775×W` 的云板半宽可能已经超过 `0.5×W+160`；启用轮廓海岛外扩 2800u 时才可能被包住。需按每张图实际 `gx/gy` 与 `OUTLINE_ACTIVE` 计算，不能假设安全。
- 现状影响：`opt.clouds` 默认 `false`（`coord2map.mjs:527`），只有显式 `--clouds` 才调用 `addCloudLayers()`（`5290-5296`）。已抽查的 `_r682_work/out_r682/city/city_c2.vmf` 中 `func_rotating=0`、`clouds_drift=0`，因此当前城市默认构建不触发；但一旦开启 `--clouds`，上述问题会全部出现。修复建议与第 2 节相同：`spawnflags=69/71`、`maxspeed=abs`、半宽按外包壳旋转包络夹紧（`h ≤ shellHalf/√2`）。

## 4. `coord2map.mjs` 钟楼指针复核

### 4.1 当前代码

`coord2map.mjs:3231-3238`：

```js
// 钟楼钟（#20）：顶部挂一根旋转指针（func_rotating 世界笔刷，Z 轴 60°/s）
if (opt.clockHands) {
  doc.brushEntity("func_rotating", {
    targetname: `TowerClock_${stats.towers}`,
    maxrotation: "60", start: "1", spawnflags: "1",
  }, [bcx - 3, bcy - 3, z1 - 160, bcx + 3, bcy + 3, z1 - 40], "coord2map/facade_concrete");
  stats.clocks = (stats.clocks || 0) + 1;
}
```

### 4.2 问题清单

#### R690-F06（严重）没有 `origin` → 以世界原点 `(0,0,0)` 为支点公转

- `vmf.mjs:681-717` 的 `brushEntity()` 不会自动补 `origin`，`coord2map.mjs:3233-3236` 也没传 `origin`。
- VBSP `map.cpp:1647-1649,1684-1706` 没有 `origin` 时实体原点保持 `(0,0,0)`；笔刷平面仍留在世界坐标，所以实体会以世界原点为中心旋转整根指针。
- 后果：指针会绕地图原点画大圆，很快离开塔楼、扫过城市甚至穿出地图；若仍为实体碰撞，还可能推到玩家/道具。这是钟楼指针最优先的修复项，单加 `maxspeed` 或改轴位都无法解决。

#### R690-F07（高）`maxrotation` / `start` 不是有效键 → 实际 `100°/s`

- `DATADESC` 只有 `maxspeed`（`bmodels.cpp:470`），没有 `maxrotation`；`start` 也不是 `func_rotating` 的 KV。
- 未写 `maxspeed` → `m_flMaxSpeed` 为 0 → `Spawn()` 回退 `100`（`bmodels.cpp:705-709`）。
- `spawnflags "1"` 仍会在 0.2 秒后启动，所以现象不是“不动”，而是“100°/s 飞快转”（3.6 秒一圈）。
- 修复方向：改为 `maxspeed: "60"`（或设计值），删除无效的 `maxrotation`/`start`；若需要平滑起停再加 `16` 并配 `fanfriction`。

#### R690-F08（高）轴位与几何朝向不匹配，且与注释“Z 轴”冲突

- `spawnflags "1"` 在本机源码下是默认 **Y 轴**。同时当前笔刷是一根 6×6×120 的**竖直方条**，绕 Z 轴转只是竖直方条绕竖轴自转（从外面看几乎不变，不是钟针在钟面内扫动）；绕 Y 轴转也会因为支点/位置不对而穿楼，不能直接当立面钟针。
- 需要先明确设计意图：
  - **屋顶风向标/旋转装饰**：轴应为 Z 轴（本机源码 `+4`）；几何要做成从支点向外伸出的水平臂（或叶片），放在屋顶 `z1` 以上，而不是塔内竖条。
  - **立面钟针**：轴应垂直于所在立面（若立面法线为 ±Y 则轴 Y；若为 ±X 则轴 X）；笔刷要贴在立面外侧、与立面平行，支点放在钟面中心，几何从支点向钟面外侧伸出。当前建筑生成是通用多边形，需要按所选边计算外法线与切向，不能统一假设某一轴。
- 并且本机源码与 VDC/FGD 的 `4/8` 轴位标注相反，落地前必须按第 5 节做 A/B 实机验证。

#### R690-F09（高）当前位置在塔楼内部，外部不可见

- 塔楼高度：`z1 = bBase + u(80)`（`coord2map.mjs:2242-2246`），按 `u(80)=1280u`，`totalH≈1280`；`roofT≈9.6u`，`bodyTop≈z1-10`（`2270-2274`）。
- 指针 z 范围 `[z1-160, z1-40]` 全部低于 `bodyTop`；通用楼体有完整屋顶板 `doc.prism(usePoly, bodyTop, z1, ...)`（`3093`）且四边墙体围合，未发现钟楼开天窗/外挂特例。
- 后果：即使修好 `origin`，指针仍被屋顶和立面遮住，外部看不到。修复时应把它放到屋顶上方或立面外侧；不能只改实体参数。

#### R690-F10（中）默认实体碰撞

- 同样没有 `64`；装饰性钟针应加 `64`，避免与屋顶、墙面、玩家或飞行道具碰撞；若确实要做可碰撞机关，再保留实体并按需要设 `dmg`/`solidbsp`。

#### R690-F11（低）长时间运行上限

- VDC 页面记录 `func_rotating` 最大累计角度约 `360000°`（到顶后停止）。按 `100°/s` 约 1 小时到顶；按云板 `0.22~0.30°/s` 需要数百小时，正常关卡可忽略。但若做长时间闲置服务器或极高转速指针，应知道该上限。

### 4.3 建议修复形态（供后续轮次落地，本轮不修改代码）

1. **先修支点与可见性**：选定屋顶或立面方案；屋顶方案使用 `z1 + 32` 左右的高度与外露水平臂；立面方案按边法线外移，支点设钟面中心。
2. **写正确键与位掩码**：
   - 屋顶方案（本机源码轴位）：`origin` 必填，`maxspeed "60"`，`spawnflags "69"`（Start ON + Z 轴 + Not Solid；反向加 2）。
   - 立面方案：`origin` 设钟面中心，`maxspeed "60"`，`spawnflags` 按立面法线选 X/Y 轴位，并加 64；同时把笔刷几何改为从支点伸出的薄长条。
3. **删掉 `maxrotation`、`start`**，避免误导后续维护者。
4. **验收前用实机 A/B 确认轴位位值**（见第 5 节）。

## 5. 后续实机验证方案（本轮不执行）

### 5.1 构建前静态闸门（只读 VMF 检查）

1. 解析生成的 skyisle c1/c2/c3 VMF：
   - 云层 `func_rotating` 数量应为 3；
   - 每个都有 `origin "0 0 z"`；
   - `spawnflags` 至少包含 64 与 Z 轴位（按主方案为 4），反向层包含 2；
   - `maxspeed` 为正数，且与设计速度一致；
   - 计算 `half*√2 + 余量 <= 5200`（例如 half=3600 时角半径 5091，留 109 余量）。
2. 解析 city VMF（若启用 `--clouds` 或钟楼存在）：
   - `func_rotating` 必须有 `origin` KV 且位置在钟楼/钟面附近；
   - 不得出现 `maxrotation`、`start`；
   - 笔刷 AABB 不埋在屋顶板/墙体内部（至少有一部分在塔外轮廓之外）；
   - 装饰项 `spawnflags` 包含 64。
3. 静态检查脚本只读 VMF，不改文件、不编译。

### 5.2 实机观察（交给后续有权启动游戏的轮次）

1. **云海平面与轴向**：
   - 进入 skyisle c1/c2/c3，站在台地边缘向下看三层云；等待/用 `host_timescale` 加速观察至少一个明显角度变化周期。
   - 验收：三层始终是水平面（只绕竖轴在自身平面内转动），不会出现竖直薄片、整片消失、角部切出天空盒或穿进台地。
   - 反向层验收：第一层与第二层的转动方向应相反（可用云贴图中的明显云团做参照；慢速 `0.22°/s` 下建议临时测试版提高到 `5~10°/s` 或在加速时间下多帧截图，不把测试速度带回正式版）。
2. **云板碰撞**：
   - 从岛缘跳下，验收：玩家穿过 z=-480/-320/-600 云层高度继续坠落，不出现隐形落脚点；不出现被巨型移动笔刷推回/卡住。
   - 在台地边缘正常行走、跳跃，确认无新增实体阻挡。
3. **钟楼指针**：
   - 需要一张实际生成出钟楼且含 `TowerClock_*` 的 city 变体；在塔外远近各观察至少半圈。
   - 验收：指针保持在塔顶/立面支点位置，不绕地图原点公转；钟针在钟面平面内扫动；外观可见；玩家穿过时无碰撞（若使用 64）。
   - 记录至少 3 张不同时刻截图，确认转速约 60°/s（一圈约 6 秒），不是 100°/s（3.6 秒）。
4. **轴位 A/B（必须做）**：
   - 用一个极小测试笔刷（或云板测试版）分别在 `spawnflags=5`（本机源码预测 Z）与 `spawnflags=9`（FGD 标注下的 Z 候选）下观察：哪一种保持水平面旋转、哪一种变成竖直翻滚。
   - 把结果记为“本机 L4D2 二进制轴位表”，再决定正式修复使用 4 还是 8；不要同时保留两个方案。
5. **启动前门禁**：
   - 启动游戏前先读 `console.log` 确认无报错（遵循用户已有偏好）；未通过不键控。
   - 发现 VMF 静态检查失败或 `console.log` 报错立即停，不进入实机。

### 5.3 验收判据（量化）

- 三关 9 个云板实体：0 个使用 Y 轴翻滚；0 个实体碰撞（`spawnflags & 64 != 0`）；运行时云板表面法线始终接近 +Z（不允许连续两帧倾角超过 5°）。
- 云板角半径 ≤ 5200（目标 half=3600 时 5091）。
- 三关从岛缘跳下：0 次在云层高度获得落脚支撑。
- 钟楼指针：0 次离开塔楼局部包围盒（允许 120u 手长半径）；可见；转速 60±2°/s（若不追求 60，按设计值核对）；0 次玩家碰撞推挤。

## 6. 对 R689 学习记录的复核与差异

- R689 的机制结论（默认静止、`START_ON` 0.2s、`maxspeed` 回退 100、`64` 非实体、`solidbsp`、反向位、`fabs` 限幅、输入语义）与本机源码一致，本轮复核通过（`r689_study_maze_mechanisms.md:18-65`）。
- 本轮新增/纠正的工程要点：
  1. R689 未强调 `maxspeed` 为负数会被 `fabs()` 吃掉；工程中 `cloudPlane` 和 `clouds.mjs` 都踩了这一点。
  2. R689 未覆盖“笔刷实体未写 `origin` → 支点在世界原点”的 VMF/VBSP 链路；这是 city 钟楼指针的首要缺陷。
  3. R689 未指出在线 VDC/FGD 的轴位标注与本机源码冲突；工程如果照 FGD 写 `4=X` 会再次踩轴位坑，必须实机 A/B。
  4. 补充了 `maxrotation`/`start` 不是有效 KV 的实例（钟楼代码）。
  5. 补充了 skyisle 天空盒普通世界壳（无 `sky_camera`）与旋转云板角半径越界的量化计算。

## 7. 证据与信心

- 证据清单见同目录 `R690_来源清单.json`（本地源码行号、R689 记录、生成 VMF 抽查、在线 VDC/FGD 对照 URL）。
- 未验证项：本机未启动游戏/未编译，因此“本机安装的 L4D2 二进制轴位究竟是源码的 4=Z 还是 FGD 的 8=Z”“实机云板接缝/越界具体画面”“钟楼指针在具体城市图中的可见性”均留给后续实机验证；结论按代码与几何推导给出。
- 信心指数：**9/10**（机制与源码问题有行级证据；扣 1 分因未实机验证且在线文档/本机源码存在轴位冲突）。