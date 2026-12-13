# r524 学习落地：三个真实卡点的出处、结论与改法

生成时间：2026-12-14 00:3x（Asia/Shanghai）
性质：**先学后做**的取证件。全部为离线（未启动游戏、未编译、未改工程文件），实机项一律标 `NOT_VERIFIED`。
两份原始片段（含更多原文引述）：
- `D:\L4D2_Work\_r523\legO_learn\r524_learn_cam_nav.md`
- `D:\L4D2_Work\_r523\legO_learn\r524_learn_geo_mat.md`

---

## 卡点一：point_viewcontrol 为什么没接管视角（已定位，已换方案）

### 出处
- `point_viewcontrol`：https://developer.valvesoftware.com/wiki/Point_viewcontrol
- `point_viewcontrol_survivor`：https://developer.valvesoftware.com/wiki/Point_viewcontrol_survivor
- `point_viewcontrol_multiplayer`：https://developer.valvesoftware.com/wiki/Point_viewcontrol_multiplayer
- !activator/!caller 语义：https://developer.valvesoftware.com/wiki/Inputs_and_Outputs 、https://developer.valvesoftware.com/wiki/Targetname
- `logic_auto`（OnMapSpawn 时机）：https://developer.valvesoftware.com/wiki/Logic_auto
- Valve 官方 intro 接法：https://developer.valvesoftware.com/wiki/L4D_Mapping_Notes （Introduction Sequences 节：4×info_survivor_position + 4×point_viewcontrol_survivor；outro 用 point_viewcontrol_multiplayer 作 EndCamera）
- 本地旁证：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd`（只读，第 92/112/130 行）

### 结论（三条叠加，缺一不接管）
1. **类名用错**：L4D2 的 FGD 里根本没有 `point_viewcontrol` 的独立定义，只有 `point_viewcontrol_multiplayer`(L92)、`point_viewcontrol_survivor`(L112)、`point_deathfall_camera`(L130)。我们用的是 HL2 版，属于 L4D2 不收录的类。
2. **activator 是 NULL**：`logic_auto` 的 OnMapSpawn 在玩家生成前触发（wiki 原文："outputs are fired before the player has spawned"），activator=NULL；`logic_relay` 只透传 activator（!activator = 上游发起者，!caller 才是 relay 自己），所以链尾 `Enable` 拿到的 activator 仍是 NULL，没有可接管主体。
3. **survivor 版的坑**：wiki 明确 "If the activator is a survivor, then start controlling his view. Otherwise, start controlling all players' views."，并警告 activator 不是幸存者时会变成**全局相机**。所以"随便找个 relay 触发"不行，必须让**幸存者玩家本人**做 activator。

### 我们实际采用并已生效的方案
`point_viewcontrol_multiplayer`（**Enable 不需要玩家 activator**，wiki："Enabling the entity will control all the players' views by default"）+ 原 relay 链逐站 Enable/Disable。
- 效果证据：`shots_sample\CAM_01.png`、`CAM_02.png`（2560×1440，**无手枪、无双手、无 HUD**，视角为相机位）。
- 备选（尚未实机验证）：`point_viewcontrol_survivor` + `trigger_once` 给玩家 activator（但 trigger brush 的平面缠绕必须先修，第一版 `bmodel 1 has no head node` 即缠绕错导致的非法 brush）。
- `scripted_view`：**NOT_FOUND**（本地 FGD 无定义、server.dll 精确串 0 命中）。

### 改的字段
- 机位实体 classname：`point_viewcontrol` → `point_viewcontrol_multiplayer`；保留 targetname/origin/angles/fov。
- 逐站 relay 输出不变：`pvc_shot2_CAM_xx,Enable` / `,Disable`。
- 判定：画面无第一人称武器/HUD；console 有 Enable I/O 行（developer 2）。

验证状态：**VERIFIED（实机画面）**——小样 2 张已证明接管；全量 23 站进行中。

---

## 卡点二：安全门净宽（112u）与"55u"标准

### 出处
- `prop_door_rotating`：https://developer.valvesoftware.com/wiki/Prop_door_rotating （`distance` = 开门角度（度），默认 90；`speed` 度/秒）
- `prop_door_rotating_checkpoint`：https://developer.valvesoftware.com/wiki/Prop_door_rotating_checkpoint
- 官方尺寸页：https://developer.valvesoftware.com/wiki/Dimensions/Left_4_Dead （**Small Door 48×104、Big Door 56×104；无 55u**）
- 模型包络（本地 VPK 只读解包）：`checkpoint_door_-02.mdl` 叶长 55.727u、包络 y 58.331u；`checkpoint_doorframe_02.mdl` 包络 y=70.0u / z=112.0u

### 结论
1. **官方不规定 checkpoint 门洞净宽**，净宽完全由门框刷子坐标决定；实体键（distance/speed/hardware/spawnflags）都不控制宽度。
2. **"55u" 官方 NOT_FOUND**；唯一相近的是 `checkpoint_door_-02.mdl` 的叶长 55.727u（模型包络），被任务书借作名义值。官方有据的门尺寸是 48×104 与 56×104。
3. **口径修正（重要）**：`legB audit` 里的 `opening_net_width = 112.0u` 是**两垛外缘到外缘的外宽**；两垛间真实净空是 **96.0u（243.84cm）**。所以"超宽 57u"这个说法本身就建立在把外宽当净宽的口径上。

### 改的字段（纯门框坐标，实体键不动）
保持：`classname=prop_door_rotating_checkpoint`、`model=models/props_doors/checkpoint_door_-02.mdl`、`origin/axis`、`angles 0 0 0`、`distance=90`、`speed=200`、`hardware=1`、`spawnflags=8192`、`skin=0`、`disableshadows=1`、`rendercolor=255 255 255`。

门框刷子（doorA origin x≈2269.17 / doorB origin x≈−2634.75，垛厚 8u、y 深 16、z 高 128 不变）：
- doorA 对侧垛：`x[2373.17,2381.17] → x[2332.17,2340.17]`；门楣/门槛条右端 `2381.17 → 2340.17`。
- doorB 对侧垛：`x[-2530.75,-2522.75] → x[-2571.75,-2563.75]`；门楣/门槛条右端 `-2522.75 → -2563.75`。
- 已知连带：doorB 的 solid 8471（`metal/metalwall003a` 面板刷，x[-2634.75,-2522.75]、z1277–1404）会伸进新开口，必须收边或删，**NOT_VERIFIED 需人工复核**。

### 预期数值（两口径，需裁定）
- 口径乙（**垛间净空=55u**，推荐）：净空 **55.00u = 139.70cm = 1.3970m**；外宽 71.00u = 180.34cm。
- 口径甲（沿用旧 audit 口径，把"外宽"改成 55u）：外宽 55.00u，垛间净空 **39.00u = 99.06cm**（门板必穿模，不可取）。
- 当前无裁定 → 本表按**口径乙**记账。

### 文件级 PASS 判据（可复跑，exit 0=PASS）
13 项：targetname 非空 / classname 正确 / model 可在 VPK 树解析 / origin 与 axis 同点 / angles 存在 / distance∈[0,360] / speed>0 / spawnflags 含 8192 / hardware∈{0,1,2,3} / skin=0 / disableshadows=1 / rendercolor 为 3 个 0–255 整数 / sound* 缺省不判失败。
实测两门（id 8441/8469）**13/13 PASS**。

验证状态：文件级 **VERIFIED_OFFLINE**；门板与新垛实机贴合、穿模 **NOT_VERIFIED**；官方图实例数据 **NOT_FOUND**。

---

## 卡点三：屋顶平台 nav（87.30% 主连通）能不能用 func_nav_blocker 挡

### 出处
- `func_nav_blocker`：https://developer.valvesoftware.com/wiki/Func_nav_blocker
- Nav Mesh / 编辑与命令：https://developer.valvesoftware.com/wiki/Nav_Mesh 、https://developer.valvesoftware.com/wiki/Nav_Mesh_Editing 、https://developer.valvesoftware.com/wiki/Navigation_Mesh_Commands
- L4D 官方 nav 说明：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes
- 本地旁证：`left4dead2.fgd` L285–306（NavBlocker 基类 + func_nav_blocker）；`r523_chain5.nav` 离线解析

### 结论
1. **存在**（FGD L304，server.dll 精确串命中 1 次），输入 `BlockNav/UnblockNav/Kill`，键 `teamToBlock`/`affectsFlow`/`StartDisabled`。
2. **它只做"运行时按 AABB 拦 bot 穿越已生成的 nav 区"，不阻止 nav_generate 生成、不删 .nav 里的区**。也就是说：用它挡屋顶，屋顶区仍然存在于 .nav（指标不会变），只是 bots 不走。
3. 要让屋顶**不出 nav**，只有两条：a) 生成前封死 flood-fill 的上行路径（楼梯/跳点/错位平台），重新 `nav_generate`；b) 生成后 `nav_edit 1` → 框选 → `nav_delete` → `nav_analyze` → `nav_save`。
4. **台账纠正**：我先前在 `r523_nav_report.md` 写"断开的 12.7% 全在 z≥1563"是错的。实际 25 个分量里，#09（3 区 z=1091）、#11（2 区 z=1024）共 5 区在低处；"高 z"不等于"孤儿"，孤儿判据是无连接。主分量自身 z 跨度 1024–2605。
   - 222 区那一簇：z[2299.0,2515.9]，xy[(-3150,−325)~(−1600,1125)]。

### 改的字段（若采运行时拦路）
```
"classname" "func_nav_blocker"
"targetname" "roof_blocker_02"
"StartDisabled" "0"
"teamToBlock" "-1"
"affectsFlow" "0"
// 绑定任意固体 brush；引擎按 AABB 判定（wiki Warning：不吃 brush 形状）
// AABB：x[-3166,-1584] y[-341,1141] z[2283,2532]
```

### 预期数值（不许夸）
- 纯算术删区：删掉全部 403 孤儿区后 total=2771、main=2771、share=**100.00%**——但这是**分母变小的假提升**，主分量 12192 条边一条没增。不许当成"连通性改善"上报。
- 真正判据：重新生成/删区后孤儿簇消失、无悬空连接、主分量边数不降、实机 bots 不上屋顶。
验证状态：3174 区/25 分量/2771/87.30%、各簇 bbox 与 z = **VERIFIED_OFFLINE**；封路重生成与实机 bot 行为 = **NOT_VERIFIED**。

---

## 卡点四：WorldVertexTransition 与 UV 旋转的法线判定

### 出处
- WVT：https://developer.valvesoftware.com/wiki/WorldVertexTransition
- Patch：https://developer.valvesoftware.com/wiki/Patch
- LightmappedGeneric：https://developer.valvesoftware.com/wiki/LightmappedGeneric
- VMF 格式（plane/uaxis/rotation）：https://developer.valvesoftware.com/wiki/VMF_(Valve_Map_Format)
- 本地只读解包：`concrete/blend_concrete_01.vmt`（WVT：`$basetexture concrete_floor_04` / `$basetexture2 concrete_floor_05`）、`concrete/blend_sidewalk_01.vmt`（WVT：floor_02/floor_03 + `$blendmodulatetexture nature/blend_texture_01`）；四个池成员（cinderwall02/03b、concretewall007a、concrete_ext_08）均为 `LightmappedGeneric`

### 结论
1. **WVT 不能当墙面板轮换**。它的混合权重来自 displacement 的逐顶点 alpha；贴到普通 brush 上，VBSP 会自动生成并打包一个 LightmappedGeneric 副本，**丢弃 `$basetexture2`**。所以 legK_mat 把 `blend_concrete_01`/`blend_sidewalk_01` 排除，判定**合理**。
   - 附带修正：这也不是"材质坏掉/黑面"，而是退化成单张地面贴图——视觉上是"地面砖贴在墙上"，仍属错用。
2. **用 Patch 派生变体算新增外部资产**（新 .vmt 文件），必须 loose 进 `materials/` 或随 BSP pak 打包；Patch 不能改 shader、不能嵌套 include 另一个 Patch（L4D2 The Last Stand 共享感染材质是例外）。
3. **旋转 UV 不会破坏几何法线**：面法线只由 `plane` 三点叉积决定；`uaxis/vaxis` 是面内基（U·n=0、V·n=0）。90° 必须写 **U'=V、V'=−U**（保住手性），180° 写 U'=−U、V'=−V；`plane`/`lightmapscale`/`rotation` 显示字段都不动。
   - **这里抓到我们自己的 bug**：构建器原先把 90° 写成 U'=V、V'=U，会镜像贴图（手性翻转）。已改为 U'=V、V'=−U 并重落 `r523_chain6.vmf`，复核 **9/9 面** U·n≈0、V·n≈0、U×V 手性与基线一致（脚本比对 chain4 ↔ chain6）。

### 改的字段
- 仅旋转面：改 `uaxis`/`vaxis` 两行；不动 `plane`、不动 `lightmapscale=16/32`、不动 `rotation` 显示字段。
- 变体池：只换本图内已存在的官方 VMT（零新文件）；如要 Patch 扩池，新 VMT 必须随包。
### 预期变化
- 几何法线 9 面完全不变；lightmapscale 不变；lightmap 像素走向随 UV 转，受光面不变。
验证状态：**VERIFIED_OFFLINE（9/9）**；实机 lightmap 朝向 / 背面剔除 / `$bumpmap` 方向 = **NOT_VERIFIED**。

---

## 需要主代理裁定的三件事（本轮不擅自定）
1. **门尺寸口径**：按口径乙（垛间净空 55u）还是口径甲（外宽 55u）？口径甲净空只有 39u=99.06cm，基本等于穿模。
2. **屋顶 nav 治理路径**：封路后重生成（治本，需实机+重新 nav）还是 nav_edit 删区（补救，需在游戏里操作）？func_nav_blocker 只能拦路，不能改指标。
3. **"55u" 与"≤30%" 两条阈值是否入册**：`r517_criteria.json` 里没有这两个键，学习审计已标 NOT_FOUND；建议补键并留版本记录，否则后续报告都在引用"未入册阈值"。

## 离线脚本（可复跑，绝对路径）
`D:\L4D2_Work\_r523\legO_learn\tool\`：
`r524_cam_audit.py`(+`_report.txt`/`.json`)、`r524_nav_rooftop_audit.py`(+`_report.txt`/`.json`)、`r524_vmf_util.py`、`r524_vpk_probe.py`、`r524_door_audit.py`、`r524_door_integrity.py`、`r524_normal_check.py` 及各自 `*_out.txt`。

---

信心指数：**8/10**。四条结论都有 wiki 原文 + 本地只读证据，且抓到并修正了我们自己的 90° 手性 bug；扣 2 分：实机项（门贴合、lightmap/bump、封路重生成）未验证，且 55u 与 ≤30% 两条阈值官方/判据源均 NOT_FOUND。
