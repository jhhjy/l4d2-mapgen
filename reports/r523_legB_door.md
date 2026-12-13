# r523_legB_door.md —— D1 安全室门离线补丁（P0，腿 legB_door）

> 口径：本腿只做离线补丁与审计；**未编译、未起游戏、未跑 vbsp/vvis/vrad**。单位 1u=1inch。
> 输入原文件全程只读，未改动；新 VMF 一律另存，不覆盖原件。

## 一、结论先行

- 4 处门（c32 门A id8441 / 门B id8469，r523_light door_room id266 / door_corridor id267）已各补 4 条门框刷、铰链脚 origin 落位、官方字段补齐；两份新 VMF 落盘于 `D:\L4D2_Work\_r523\legB_door\`。
- 通过项：门板包络在框内 ×4、铰链沿开口方向偏差 0.0u（≤4u）、字段完整 ×4、c32 原门实体 id 8441/8469 保留未改名、两份输出花括号配平。
- 未达成项（不谎报）：**「门洞净宽=官方值±2u」本腿无法满足**。既有开口 c32=112u、r523=80u，与官方样本 55u 不符；本腿约束为只插入/属性改写、禁止删改既有 solid，不能收窄开口，该项归生成器侧后续处理。
- 本腿没有「只挪坐标」：同时补了门框刷、铰链轴、官方字段三件套。

## 二、官方口径来源表

实体字段主源为游戏目录内 SDK 官方 VMF（`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\sdk_content\mapsrc\`）；战役 BSP 未装在本游戏目录（`left4dead2\maps` 内只有本工程自有 BSP），战役字段用 loose_archive 副本作次级交叉，已单独标注。

| 字段 | 官方值 | 主源（游戏目录 SDK VMF） | 次级交叉（loose_archive BSP，非游戏目录） |
|---|---|---|---|
| classname | prop_door_rotating_checkpoint | tutorial05_complete.vmf:2927；tutorial06_complete.vmf:2053 | c1m1_hotel.bsp / c1m2_streets.bsp entity lump |
| model | checkpoint_door_02/01.mdl | tutorial05:2941；tutorial06:2066 | 同左 |
| spawnflags | 8192 | tutorial05:2946；tutorial06:2070；styleguide_swamp.vmf:70951 | c1m1_hotel/c1m2_streets 均 8192 |
| distance | 90 | tutorial05:2933；tutorial06:2059 | 均 90 |
| hardware | 1 | tutorial05:2939；tutorial06:2064 | 均 1 |
| skin | 0 | tutorial05:2945；tutorial06:2069 | 均 0 |
| speed | 200 | tutorial05:2948；tutorial06:2072 | 均 200 |
| disableshadows | 1 | tutorial05:2932；tutorial06:2058 | 均 1 |
| rendercolor | 255 255 255 | tutorial05:2943（tutorial06 无此行，可选） | 均 255 255 255 |
| axis | =origin（或过 origin 的竖直线段） | tutorial05:2930（808 -248 168→180.62）；tutorial06:2056（=origin） | c1m1_hotel axis=origin 两点同值 |
| origin | 铰链脚（垛边、墙厚中点、地坪） | tutorial05:2950；tutorial06:2074 | c1m1_hotel: 1832 4618 1236.37 |

模型包络（VPK 内 MDL v49 hull_min/hull_max，偏移 104/116，属碰撞粗略包络非精确网格）：

| 模型 | hull_min | hull_max | 派生 |
|---|---|---|---|
| checkpoint_door_-02.mdl | (-4.292,-2.604,-52.666) | (5.0,55.727,53.166) | 叶片 reach≈55.727u，板高≈105.832u，板厚≈9.292u |

官方洞口样本（SDK tutorial06_complete.vmf 刷子 id2798/2810/2811）：净宽 55u、净高 104u、墙厚 16u。

## 三、每处门数字

### 1) c32 门A（id8441，checkpoint_entrance）
- 洞口 bbox：x[2269.17,2381.17]，y[-738.71,-722.71]，z[1276,1404]；净宽 112.0u，净高 128.0u，墙厚 16u。
- 铰链脚 P=(2269.17,-730.71,1276)；新 origin/axis 同 P；沿开口方向偏差 0.0u；墙厚向偏移 8u（墙厚中点）。
- origin 改前 2325.17 -538.71 1277（房间中心）→ 改后 2269.17 -730.71 1276；字段由缺省补全。
- 门框刷 4 条：铰链垛 reveal x[2269.17,2277.17]、对侧垛 reveal x[2373.17,2381.17]、门楣 z[1396,1404]、门槛 z[1276,1284]，均跨全墙厚。

### 2) c32 门B（id8469，checkpoint_entrance）
- 洞口 bbox：x[-2634.75,-2522.75]，y[-764.14,-748.14]，z[1276,1404]；净宽 112.0u，净高 128.0u，墙厚 16u。
- 铰链脚 P=(-2634.75,-756.14,1276)；偏差 0.0u。
- origin 改前 -2578.75 -564.14 1277 → 改后 -2634.75 -756.14 1276；字段补全。
- 门框刷 4 条：铰链垛 x[-2634.75,-2626.75]、对侧垛 x[-2530.75,-2522.75]、门楣 z[1396,1404]、门槛 z[1276,1284]。

### 3) r523_light door_room（id266）
- 洞口 bbox：y[410,490]，x[100,124]，z[32,260]；净宽 80.0u，净高 228.0u，墙厚 24u。
- 铰链脚 P=(112,410,32)（墙厚中点）；偏差 0.0u。
- origin 100 410 32 → 112 410 32；原实体字段已齐，本腿只对齐 origin/axis。
- 门框刷 4 条：铰链垛 y[410,418]、对侧垛 y[482,490]、门楣 z[252,260]、门槛 z[32,40]。

### 4) r523_light door_corridor（id267）
- 洞口 bbox：y[-500,-420]，x[676,700]，z[32,260]；净宽 80.0u，净高 228.0u，墙厚 24u。
- 铰链脚 P=(688,-500,32)；偏差 0.0u。
- origin 676 -500 32 → 688 -500 32；字段已齐，对齐 origin/axis。
- 门框刷 4 条：铰链垛 y[-500,-492]、对侧垛 y[-428,-420]、门楣 z[252,260]、门槛 z[32,40]。

## 四、闸门逐项判定

| 闸门项 | 结果 | 说明 |
|---|---|---|
| 门板在框内（hull 包络量级） | PASS ×4 | leaf reach 55.7≤开口 112/80，板高 105.8≤净高 128/228，板厚 9.3≤墙厚 16/24 |
| 铰链 origin 与洞口边偏差 ≤4u | PASS ×4 | 沿开口方向 0.0u |
| 字段完整 | PASS ×4 | spawnflags/distance/hardware/skin/speed/disableshadows/rendercolor/axis 齐全 |
| 门洞净宽=官方值±2u | NOT_MET | 112/80u 对官方样本 55u；禁删改既有 solid，本腿不收口，归生成器侧 |
| c32 原门实体 id 保留不改名 | PASS | 8441、8469 原样保留 |
| VMF 花括号配平 | PASS | c32 15670/15670；legh 499/499 |
| 未删既有 solid | PASS | 仅 +8/+8 刷子，实体数不变（1057→1057，50→50） |

## 五、文件与哈希（改前记、改后记）

基准输入（只读，改前 SHA256）：

| 文件 | 大小 | mtime | SHA256 |
|---|---|---|---|
| `_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf` | 3,457,777 B | 2026-12-13 19:17:35 | DD4D5D72E724E6DE18E01957EA2DA1532B24051BBB335770D0CEE48CB226A2C9 |
| `_r517\light_test\r523_light.vmf` | 79,558 B | 2026-12-13 18:13:36 | B904E03005C16DD17876307FB6A1A4396465F6C9B85BCAC3AE9F36B797F93F4A |

输出：

| 文件 | 大小 | SHA256 |
|---|---|---|
| `_r523\legB_door\r523_c32_doors.vmf` | 3,326,481 B | 84D9441053566F0C0A1472E8D7F603B8D7B53D9D05AC8370C5CF5457A673DE0C |
| `_r523\legB_door\r523_legh_doors.vmf` | 88,596 B | 866DB3E8B94BC0DE7829902DB92A0D7F80C82E8F3465D6049A1FF01D163662FE |

审计 JSON：`r523_c32_doors.audit.json`、`r523_legh_doors.audit.json`（同目录，含每门洞口/门框刷 bbox、包络判定、偏差、字段表、新增计数）。

## 六、可复制调用命令（本腿实际跑过的参数）

dry-run（只计划不落盘）：

```
python D:\L4D2_Work\repo_heavy\tool\r523_door_build.py -In D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf -Out D:\L4D2_Work\_r523\legB_door\r523_c32_doors.vmf -DryRun
python D:\L4D2_Work\repo_heavy\tool\r523_door_build.py -In D:\L4D2_Work\_r517\light_test\r523_light.vmf -Out D:\L4D2_Work\_r523\legB_door\r523_legh_doors.vmf -DryRun
```

apply（落盘 + 审计 JSON）：

```
python D:\L4D2_Work\repo_heavy\tool\r523_door_build.py -In D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf -Out D:\L4D2_Work\_r523\legB_door\r523_c32_doors.vmf --apply -AuditOut D:\L4D2_Work\_r523\legB_door\r523_c32_doors.audit.json
python D:\L4D2_Work\repo_heavy\tool\r523_door_build.py -In D:\L4D2_Work\_r517\light_test\r523_light.vmf -Out D:\L4D2_Work\_r523\legB_door\r523_legh_doors.vmf --apply -AuditOut D:\L4D2_Work\_r523\legB_door\r523_legh_doors.audit.json
```

接口：`-In` 输入 VMF、`-Out` 输出 VMF、`-DryRun` 显式干跑、`--apply` 落盘；脚本只插入门框刷与属性改写，不删既有 solid，可接在台阶补丁输出后二次叠加（幂等复跑零新增，已验证）。

## 七、未编译声明

本腿未启动 left4dead2（现有实例 PID 37076 未触碰、未 kill），未运行 vbsp/vvis/vrad，未生成 BSP，未实机取景。所有判定为离线几何/字段核对。
