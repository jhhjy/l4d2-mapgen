# r517 设计基准 A：L4D2 官方关卡桥梁/开阔地形节奏与战斗节拍量化拆解

实测对象（本机只读，未启游戏、未编译、未改 tool\ 脚本）：
- `D:\L4D2_Work\loose_archive\20261210-2214\c5m5_bridge.bsp / .nav`（The Parish 第5关，Gauntlet Finale 大桥）
- `D:\L4D2_Work\loose_archive\20261210-2214\c5m4_quarter.bsp / .nav`（The Parish 第4关，城区收尾，对照）
- `D:\L4D2_Work\loose_archive\20261210-2214\c1m4_atrium.bsp / .nav`（Dead Center 第4关，室内大厅 finale，对照）
- `D:\L4D2_Work\loose_archive\20261210-2214\c2m5_concert.bsp / .nav`（Dark Carnival 第5关，体育场 finale，对照）

口径：长度单位 Source unit（u），1m≈39.37u。NAV 宽度取主连通块沿主轴 100u 分箱的横向角点跨度；补给点沿轴 50u 聚簇后算簇间距；掩体含静态道具（b.props）与实体 prop_dynamic/prop_physics。原始中间产物存 `D:\L4D2_Work\_r517\`（gate.json、conn.json、nav_analysis.json、ent_geom2.json、static.json、tactical 输出）。

## 一、本机实测法则表

| 编号 | 参数名(英文标识) | 数值区间(含单位) | 样本数 | 来源(文件路径+行/字段 或 URL) | 桥类可执行映射 |
|---|---|---|---|---|---|
| A01 | deck_net_width 桥面可通行净宽 | 275–730u（7.0–18.5m），中位 500u（12.7m），四分位 450–522u（11.4–13.3m） | 187 个 100u 分箱（x=-12110~6588 甲板段） | `D:\L4D2_Work\_r517\nav_analysis.json` c5m5_bridge.special.deck_width；源 `c5m5_bridge.nav` 主块 nw/se 角点 | 生成器桥面净宽取 450–520u 基线，局部会车/加宽段放到 650–730u，不低于 275u |
| A02 | open_floor_width 开阔场地横向净宽 | quarter 中位 3075u/p90 4555u（78–116m）；atrium 中位 1625u/p90 2125u（41–54m）；concert 中位 1900u/p90 2400u（48–61m） | 87/44/45 分箱 | `D:\L4D2_Work\_r517\nav_analysis.json` 三张对照图 width_median/width_p90 | 非桥开阔区（广场/停机坪/看台）横向净宽 1600–2400u 起步，城区街区可到 3000–4500u |
| A03 | deck_total_span 主通道总长（Gauntlet 跨度） | 实测 checkpoint_exit→trigger_heli 沿轴 19373u（492m），3D 19496u；官方脚本 BridgeSpan=20000u，实际刷写刷体 20096u | 1 图（桥）+1 官方脚本参数 | `bridge_ents.json` key_points（checkpoint_exit [-12003,6002,564]、trigger_heli [7370,3834,251]）；https://developer.valvesoftware.com/wiki/Gauntlet_Finale（BridgeSpan=20000，刷体 20096u） | 单线冲刺桥总长 19000–20100u（483–510m），脚本进度条按 20000u 归一 |
| A04 | checkpoint_spacing 安全屋/节点间距 | quarter 入口 checkpoint_entrance→exit 沿轴 8109u（206m）/3D 9419u（239m）；atrium checkpoint→trigger_finale 沿轴 2461u（62.5m）/3D 2971u；concert checkpoint_exit→finale 按钮 沿轴 840u（21.3m）/3D 1479u；桥为 finale 图，发电机在起点（checkpoint_exit→finale_gen 沿轴 473u） | 4 图 6 组节点 | `ent_geom2.json` node_dist；实体：c5m4_quarter checkpoint_entrance [1473,-3360,116]、checkpoint_exit [-3318,4749,120]；c1m4_atrium checkpoint [-1991,-4766,588]、finale [-4452,-3208,2]；c2m5_concert checkpoint_exit [-1072,2160,-204]、finale [-1912,3376,-149] | 普通关两安全屋间距 8100–9400u；室内 finale 节点间距 2400–3000u；体育场短 finale 800–1500u |
| A05 | tank_trigger_position 坦克强制触发位置 | 桥 trigger_forcetankspawn 在起点后 15433u 处（沿轴占比 80.7%），距停机坪 3940u（100m）；官方规则：救援载具就绪前只允许 1 只坦克 | 1 实体 +1 官方规则 | `bridge_ents.json` trigger 组 trigger_forcetankspawn [3430,6309,666]；https://developer.valvesoftware.com/wiki/Gauntlet_Finale（"Only one tank is allowed before the escape vehicle is ready"） | 强制坦克触发点放在通道 75%–82% 处，距终点 3900–4000u；首坦击杀前不刷第二只 |
| A06 | supply_cluster_spacing 武器补给簇间距 | 桥甲板段 8 簇，间距 178–3638u，中位 1589u（40m）；quarter 38 簇 69–904u 中位 150u；atrium 18 簇 62–643u 中位 202u；concert 16 簇 66–577u 中位 193u | 8/38/18/16 簇 | `ent_geom2.json` weapon_spawn；桥簇位 -12077/-11899/-4598/-4356/-3818/-2230/-634/3004 | 长桥中段补给簇间距 1500–3600u；城区/室内短关 150–200u 一簇，p90 不超 700u |
| A07 | medkit_spacing 急救包簇间距 | 桥仅起点簇（x≈-11920）与停机坪簇（x≈7457/8870），甲板中段 0 个；quarter 5 簇中位 2140u；atrium 2 簇相距 2259u；concert 2 簇相距 1561u | 3/5/2/2 簇 | `bridge_ents.json` weapon_first_aid_kit_spawn 坐标；`ent_geom2.json` medkit_spawn | 长桥中段不设急救包，只在起终点各放一簇；普通关急救包簇间距 1500–2300u |
| A08 | ammo_spacing 弹药点间距 | 桥 4 簇中位 712u（p90 8935u，末簇在坪上）；quarter 4 簇中位 274u；atrium 3 簇中位 1588u；concert 3 簇中位 718u | 4/4/3/3 簇 | `ent_geom2.json` ammo_spawn；桥 weapon_ammo_spawn [-703,...] 等 | 弹药点沿通道 270–1600u 一簇，长桥可放到 700–900u |
| A09 | cover_density_deck 桥面战术掩体密度 | 桥头段 6.42 个/1000u，桥面中央 9.63 个/1000u，近坪段 7.38 个/1000u（路障/混凝土墩/铁丝网/车辆，甲板带 y=6312.5±400，x=-12110~6588） | 146 个战术掩体 | `D:\L4D2_Work\_r517\r517_tactical.py` 输出（静态 props 491 + 实体 134 中筛战术类） | 桥面中央掩体密度 7–10 个/1000u，桥头不高于 7 个/1000u，中央略密于两端，不做连续掩体墙 |
| A10 | cover_density_open 开阔场地掩体密度 | concert 中段 57.51 个/1000u，quarter 中段 34.30，atrium 中段 23.78，桥全图中段 22.86（含静态+实体，全 bbox 三段口径） | 4 图 | `D:\L4D2_Work\_r517\static.json` cover_density_full_bbox | 开阔 finale 场地掩体密度 24–58 个/1000u，约为长桥甲板的 2–6 倍 |
| A11 | vehicle_spacing 车辆掩体间距 | 桥甲板带 69 个车辆簇，间距 52–1337u，中位 211u（5.4m），p90 475u（12.1m） | 69 簇 | `static.json` deck_vehicle_spacing；模型含 cara_82hatchback/cara_84sedan/cara_95sedan/bus01_2/flatnose_truck/semi_trailer 等 | 甲板车辆掩体中位间隔 200–220u，p90 不超 480u，单点最大空档 1337u |
| A12 | guardrail_pitch 护栏节距 | bridge_rail.mdl 重复节距中位 256u（6.5m，p90 256u）；bridge_rail_tall_128 段长 128u（3.25m）；bridge_straight_1024_side 板长 1024u（26m） | 189/28/19 件 | `r517_tactical.py` rail_families；模型名 props_highway/bridge_rail.mdl、bridge_rail_tall_128.mdl、bridge_straight_1024_side.mdl | 护栏按 256u 节距排列，高栏段 128u 一件，长侧板 1024u 一块；不连续处留缺口 |
| A13 | rail_gap 护栏缺口 | 桥头引桥段存在 2048u（52m）高栏空缺；桥上最大无栏段 4034u（102m，临水面，不设栏） | 2 处实测 | `r517_tactical.py` 缺口表（-11264~-9216 长 2048u；max 4034u） | 临水面段可无栏；引桥/接驳段允许 2000u 级缺口，桥上连续段不超过 4000u 无栏 |
| A14 | connectivity_standard 连通性合格基准 | 桥 3 连通块/主块 99.9%（9 块外区域）；quarter 9 块/98.7%（41 块外）；atrium 1 块/100%；concert 4 块/98.2%（37 块外） | 4 图 | `D:\L4D2_Work\_r517\gate.json`（r494_nav_gate.py 输出）；`conn.json`（r494_nav_conn_audit.py） | 主块占比≥98.2%，连通块≤9 即为官方合格水平；生成器闸门阈值可放宽到 9 块/98% |
| A15 | ladder_count 梯子/层间通道数 | 桥 62 把，quarter 65 把，atrium 17 把，concert 33 把（双层桥面靠梯子/坡道连接） | 4 图 | `conn.json` ladder 字段（r494_nav_conn_audit.py 输出） | 双层长桥配 60 把量级层间通道；单层开阔场 17–33 把 |
| A16 | tier_z_span 双层高差 | 桥主块 z=128~985u，中位 z=459，90 分位 z=792；上下层差约 330u（8.4m） | 6084 主块区域 | `conn.json` c5m5_bridge #1 块 z 128.0~985.0；nav z 分位统计 | 双层桥面高差 300–340u，上层为桁架/走道，下层为车行面 |
| A17 | script_horde_params 脚本尸潮节拍（官方 director_gauntlet.nuc） | RelaxMinInterval=25s / RelaxMaxInterval=35s，SpecialRespawnInterval=20s，MobSpawnSize 5→20（随进度线性），CommonLimit 5→30，ZombieSpawnRange=3000u（76m），MobSpawnMin/MaxTime=5s，minSpeed=50/maxSpeed=200（u/s），GauntletMovementThreshold=500u/5s | 1 官方脚本 | https://developer.valvesoftware.com/wiki/Gauntlet_Finale（director_gauntlet.nuc 源码段） | 尸潮间隔 25–35s 放松窗，特感 20s 复活，普通怪刷出半径 3000u，Mob 规模随进度 5→20 |

## 二、网络资料补充

| 编号 | 参数名(英文标识) | 数值区间(含单位) | 样本数 | 来源(URL) | 桥类可执行映射 |
|---|---|---|---|---|---|
| B01 | bridge_span_script 脚本桥长归一值 | BridgeSpan=20000u，Hammer 刷体实测 20096u | 1 | https://developer.valvesoftware.com/wiki/Gauntlet_Finale（"the brush entity will be 20096.0 units wide. So the script is set to 20000 units"） | 进度百分比按 20000u 归一，与 A03 互证 |
| B02 | tank_rule 坦克刷新规则 | 救援就绪前仅 1 只坦克；后一只须等前一只死亡才刷 | 1 | https://developer.valvesoftware.com/wiki/Gauntlet_Finale；https://left4dead.miraheze.org/wiki/The_Bridge_(Left_4_Dead_2)（"these Tanks will not spawn until the previous one was killed"） | 坦克串行刷新，不叠坦 |
| B03 | tank_trigger_line 坦克音乐触发线 | 经过卡车后方隐形线即触发坦克音乐（wiki 描述，无坐标数值） | 1 | https://left4dead.miraheze.org/wiki/The_Bridge_(Left_4_Dead_2) | 触发线用 trigger_multiple 贴边放置，与 A05 实体对应 |
| B04 | bridge_holes 桥面断口 | wiki 称中段有两个大洞、需贴边绕行，未给宽度数值 | 1 | https://left4dead.miraheze.org/wiki/The_Bridge_(Left_4_Dead_2)；https://primagames.com/eguides/left-4-dead-2-eguide/walkthrough/the-parish/a-bridge-too-far | 断口为绕行结构，NAV 主块仍连通（A14），非跳跃缺口 |
| B05 | supply_in_truck 补给点位 | 白卡车车厢内放装备（定性，无坐标） | 1 | https://primagames.com/eguides/left-4-dead-2-eguide/walkthrough/the-parish/a-bridge-too-far | 补给点挂在车辆模型内部 |

未取得可靠数值的项：c5m1–c5m4 普通关 scripted_crescendo 的触发间距与波次强度——crescendo 事件由 VPK 内打包的 VScript/mission 文件驱动，四张 BSP 实体块内无任何 crescendo classname（实测为 0），本机未解包 VPK，不给数字。

## 三、未实测项（不编造）

- 护栏高度：实体/静态道具块不含模型竖向包围盒，未渲染无法量高，仅得节距与段长（A12）。
- 桥塔间距：c5m5_bridge 为高架公路桥，无斜拉桥塔，仅引桥段有 28 根 onramp_column/bridge_column 且集中在桥头，跨中无柱，不适用桥塔间距参数。
- 缺口跳跃距离：桥图无 trigger_push、无 ladder 跨断口，断口可绕行，未测得必须跳跃的缺口宽度。
- 侧风强度：BSP/NAV 无对应实体或 cvar，无数据。
- c2m5_concert.nav 头 bsp_size=19498760 与 BSP 文件长 22039116 不一致（其余三图完全相等），该图实体坐标仅作参考，宽度/连通以 NAV 为准。

## 数据可得性说明

- 实测：A01–A16 全部来自本机 loose_archive 内官方 BSP/NAV 的只读解析（r494_nav_gate.py、r494_nav_conn_audit.py、srctools 实体与静态道具读取、自写只读分析脚本，均在 `D:\L4D2_Work\_r517\`），未启动游戏。
- 检索：A17、B01–B05 来自 Valve Developer Community 官方 Gauntlet Finale 文档、Left 4 Dead Wiki（miraheze）、Prima Games 攻略页，URL 已逐行附在来源列。
- 未覆盖：crescendo 波次时序、护栏高度、桥塔间距、跳跃距离、侧风，原因见上节。

## 信心指数

8/10。扣分点：(1) 桥面净宽用 nav 角点跨度代理，非 brushes 实测路面宽，与视觉净宽可能差一个区域余量；(2) 掩体密度含装饰道具两次口径（战术/全量），已分列但模型归类带主观判断；(3) c2m5_concert 的 NAV/BSP 尺寸不一致，未纳入关键结论；(4) crescendo 时序无本地数据源，未给数字。A01–A06、A12、A14、A17 可信度高（有实体坐标或官方脚本原文支撑）。
