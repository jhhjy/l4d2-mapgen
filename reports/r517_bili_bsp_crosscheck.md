# R517 B 站视频 ↔ 官方 BSP 双源对照（r517_bili_bsp_crosscheck）

> 本线只做「B 站视频 ↔ 官方 BSP 双源对照」。只读解析 BSP，不改 BSP/VMF、不编译、不启游戏、不写进 addons、不新增下载；统计脚本留在代理临时目录，reports 内不留脚本。全文中文，字段名英文。

## 0. 口径与图名映射

- 图名映射（前序已核实，此处写明依据）：死亡中心第二关 = `c1m2_streets`（c1m2，BV1b4411872g 300–420s 试点段同源）；暴风骤雨 / Hard Rain 的 Milltown = `c4m1_milltown_a`（c4 战役首关，BV16G411t7XG 0–120s 同源）；教区终章桥 = `c5m5_bridge`（c5m5，BV1saaazYEUX 1260–1400s 同源）。
- 单位：1 u = 0.0254 m；距离一律 u 与 m 双写。
- 物件族：只统计 GameLump 静态道具（`bsp.props`，即编译期 prop_static）；归族规则 = model 路径 basename 去扩展名后截到首个数字之前的前缀（去尾下划线、小写），同前缀一族（如 `cara_95sedan.mdl`/`cara_84sedan.mdl` 归 `cara`；`bridge_gratesupports_01` 归 `bridge_gratesupports`）。实体 lump 的 prop_physics/prop_dynamic（多数停放车辆）不在本口径，仅作旁注，不据此判推翻。
- 族 count < 3 不做间距统计（写 n<3 跳过 NN/簇/簇心间距）；同坐标皮肤/玻璃副本去重后算间距，count 保留原始实体数。
- NN 中位 = 族内成员三维(x,y,z)最近邻距离中位数；簇 = 220u 单链并查集聚类，簇心 = 成员三维均值；簇心间距中位 = 簇心两两三维距离中位。
- 分段方法（BSP 侧）：优先实体锚点（`info_player_start`、`prop_door_rotating_checkpoint`、`info_survivor_position`、`trigger_finale`/`helicopter_rescue` 等 finale 相关）；锚点不足时沿锚点连线/主轴三等分，并明确标注是几何切分、非路线切分。
- 视频侧硬纪律：视频只给次序与高低层次，任何精确距离只来自 BSP；视频侧距离只写目测区间 + confidence=low，不写精确米。

## A. 9 单元对照总表（图 × 段 × count × NN 中位 × 簇数 × 簇心间距中位 × 结论）

说明：每格选 1 个与视频观察对应的主对照族列数；段内其余族见 B 节与 JSON。结论三分类：**支持** = 视频被 BSP 支持；**推翻** = 视频被 BSP 推翻；**看不到** = 视频看不到但 BSP 有。

| 图 | 段(视频时间) | 段范围(坐标/锚点) | 视频侧左右观察(仅次序,low) | 主对照族 | count(唯一) | NN 中位 | 簇数 | 簇心间距中位 | 结论 |
|---|---|---|---|---|---|---|---|---|---|
| c1m2_streets | 进场路(148–264s(A组)) | A=checkpoint_entrance[-7504,-4584,438] → 1/3界[-4238,-1409]；锚点双门连线三分位 | L:抬高树池/绿篱/围墙/铁丝网/木托盘；R:路灯杆/围墙/停放车辆(厢货/警车)/交通锥/垃圾箱/带刺铁丝网 | fence | 55(u=55) | 256.0u/6.5m | 32 | 2749.1u/69.83m | 支持：视频绿篱/铁丝网/带刺铁丝网/围墙在静态族齐备；停放车辆主体在实体lump(旁注) |
| c1m2_streets | 战斗主路(300–420s(BatchA)) | 1/3界[-4238,-1409] → 2/3界[-972,1767]；锚点双门连线三分位 | L:厢货/皮卡/轿车；R:铁丝网围栏/沙袋墙/轮胎木箱/花箱/行道树/路灯 | fence | 31(u=31) | 186.1u/4.73m | 19 | 2268.8u/57.63m | 支持：围栏/铁丝网/路灯在静态族支持；「连续沙袋墙」静态族 n=0(见D反例)；车辆主体在实体lump |
| c1m2_streets | 离场段(视频无此段(400–960s全室内)) | 2/3界[-972,1767] → B=checkpoint_exit[2294,4942,500]；几何补格，仅BSP无视频 | 视频无此段(400–960s全室内)，无左右观察 | urban_hedge | 59(u=59) | 256.0u/6.5m | 52 | 2329.6u/59.17m | 看不到：视频无此段；BSP几何切分补格，结论=视频看不到但BSP有 |
| c4m1_milltown_a | 进场段(视频无独立进场段(0s出生即落街)) | A=survivorPos_intro质心[-6980,7835] → 1/3界[-3315,4746]；几何补格，仅BSP无视频 | 视频无独立进场段(0s出生即落街)，无左右观察 | fence | 24(u=24) | 192.0u/4.88m | 15 | 2413.0u/61.29m | 看不到：视频无独立进场段；BSP几何切分补格，结论=视频看不到但BSP有 |
| c4m1_milltown_a | 战斗主路(0–120s(BatchA)) | 1/3界[-3315,4746] → 2/3界[349,1657]；intro质心→checkpoint_entrance连线三分位 | L:船坞木甲板/岸边灌木；R:停放车辆/农舍/电线杆 | wood_railing | 37(u=37) | 97.6u/2.48m | 11 | 1985.5u/50.43m | 支持：船坞木栏杆/木围栏/岸边灌木/电线杆族在；停放车辆主体在实体lump(旁注) |
| c4m1_milltown_a | 离场段(560–632s(A组)) | 2/3界[349,1657] → B=checkpoint_entrance[4014,-1432,284]；连线三分位 | L:木屋/轿车/皮卡；R:电线杆/树木/棚屋/房车/码头栏杆 | wood_fence | 43(u=43) | 192.0u/4.88m | 23 | 1657.4u/42.1m | 支持：木围栏/码头木栏杆/电线杆/皮卡族在；房车/轿车主体在实体lump(旁注) |
| c5m5_bridge | 桥前引道(进场路)(1184–1256s(A组)) | A=近端簇质心[-11559,6072] → 1/3界[-5250,5325]；近端簇→heli_rescue连线三分位 | L:混凝土墙扶手/消防栓/花丛；R:红集装箱/商铺立面/铁丝网/混凝土立柱/隔离墩 | bridge_gratesupports | 55(u=55) | 256.0u/6.5m | 55 | 1280.0u/32.51m | 看不到：BSP进场端为桥体钢构族；视频所述镇街商铺/集装箱不在静态族(几何错位，见缺口) |
| c5m5_bridge | 桥面主段(战斗主路)(1260–1400s(BatchA)) | 1/3界[-5250,5325] → 2/3界[1059,4579]；近端簇→heli_rescue连线三分位 | L:皮卡/长途客车/红半挂；R:白色半挂/出租/油罐车/黑轿车/拖车残骸；中:格栅步道/路灯 | bridge_gratesupports | 83(u=83) | 256.0u/6.5m | 83 | 1942.6u/49.34m | 支持：格栅步道/两侧栏杆/桥面残骸结构族强支持；停放车辆主体在实体lump(旁注) |
| c5m5_bridge | 桥后撤离段(离场段)(1400–1418s(A组)) | 2/3界[1059,4579] → B=heli_rescue[7368,3832,166]；连线三分位 | L:红色沙袋/金属隔离栏；R:绿色帐篷/移动厕所/停放车；中:巴士/交通锥/吊机塔 | scaffolding | 35(u=26) | 100.4u/2.55m | 11 | 699.3u/17.76m | 支持：脚手架/临边栏杆/隔离墩在静态族支持；沙袋/帐篷静态族 n=0；巴士/直升机在实体lump |

**结论计数**：视频被BSP支持 6（c1m2进场、c1m2战斗、c4m1战斗、c4m1离场、c5m5战斗、c5m5撤离）；视频看不到但BSP有 3（c1m2离场、c4m1进场、c5m5引道）；视频被BSP推翻 0 条。9 个单元 BSP 侧全部有数据，视频侧 7 格有观察、2 格视频空缺由 BSP 几何补格。

## B. 三张图族分布表（走廊内；count / 占比 / 是否够统计）

占比 = 该族 count / 走廊内静态道具总数；够统计 = count≥3（可做 NN/簇）。n<3 族不做间距统计，末尾汇总一行。

### B.1 c1m2_streets（死亡中心 c1m2）

走廊内静态道具 2043 件，走廊外(未计入) 150 件；走廊长 13665.6u/347.1m；共 161 族。

| 族 | count | 占比 | 够统计(≥3) |
|---|---|---|---|
| `wrongway_sign` | 201 | 9.8% | 是 |
| `hotel_stair_trim` | 165 | 8.1% | 是 |
| `urban_hedge` | 125 | 6.1% | 是 |
| `fence` | 110 | 5.4% | 是 |
| `light_shop` | 75 | 3.7% | 是 |
| `curb_straight` | 71 | 3.5% | 是 |
| `barricade_razorwire` | 68 | 3.3% | 是 |
| `shelvinggrocery` | 53 | 2.6% | 是 |
| `barricade` | 50 | 2.4% | 是 |
| `bridge_rail_tall` | 37 | 1.8% | 是 |
| `concrete_barrier` | 37 | 1.8% | 是 |
| `urban_tree_giant` | 31 | 1.5% | 是 |
| `fence_cover` | 31 | 1.5% | 是 |
| `concrete_car_stop` | 31 | 1.5% | 是 |
| `police_barrier` | 28 | 1.4% | 是 |
| `urban_vine` | 27 | 1.3% | 是 |
| `acvent` | 26 | 1.3% | 是 |
| `concrete_wall` | 24 | 1.2% | 是 |
| `outhouse` | 22 | 1.1% | 是 |
| `storefront_window_neutral` | 22 | 1.1% | 是 |
| `sign_post` | 21 | 1.0% | 是 |
| `guardrail` | 18 | 0.9% | 是 |
| `garbage_pile_straight` | 18 | 0.9% | 是 |
| `curb_curve` | 17 | 0.8% | 是 |
| `storefront_window_left` | 17 | 0.8% | 是 |
| `storefront_window_right` | 17 | 0.8% | 是 |
| `hotel_rooftop_equip` | 17 | 0.8% | 是 |
| `plywood` | 16 | 0.8% | 是 |
| `streetlight` | 15 | 0.7% | 是 |
| `concrete_block` | 15 | 0.7% | 是 |
| `oval` | 15 | 0.7% | 是 |
| `shelvingstore` | 14 | 0.7% | 是 |
| `urban_pot_large` | 14 | 0.7% | 是 |
| `telephone_pole` | 14 | 0.7% | 是 |
| `fence_post` | 14 | 0.7% | 是 |
| `metal_door` | 14 | 0.7% | 是 |
| `mill_railing` | 14 | 0.7% | 是 |
| `urban_small_palm` | 13 | 0.6% | 是 |
| `highway_sign` | 13 | 0.6% | 是 |
| `op_colsb` | 13 | 0.6% | 是 |
| `stair_railing_long` | 13 | 0.6% | 是 |
| `urban_bush_angled` | 12 | 0.6% | 是 |
| `hospital_bed` | 12 | 0.6% | 是 |
| `urban_palm` | 11 | 0.5% | 是 |
| `garbage` | 10 | 0.5% | 是 |
| `concrete_post` | 10 | 0.5% | 是 |
| `scaffolding_bracing_short` | 10 | 0.5% | 是 |
| `telephone_streetlight` | 10 | 0.5% | 是 |
| `static_crate` | 10 | 0.5% | 是 |
| `bus` | 9 | 0.4% | 是 |
| `urban_tree_base_bushes` | 9 | 0.4% | 是 |
| `garbage_can` | 9 | 0.4% | 是 |
| `bridge_rail` | 9 | 0.4% | 是 |
| `trashcluster` | 9 | 0.4% | 是 |
| `lightsconce` | 9 | 0.4% | 是 |
| `cage_light_fixture` | 9 | 0.4% | 是 |
| `entry_facade` | 8 | 0.4% | 是 |
| `urban_trees_dryleaves` | 8 | 0.4% | 是 |
| `op_straight_u` | 8 | 0.4% | 是 |
| `cooler` | 8 | 0.4% | 是 |
| `shelves_metal` | 8 | 0.4% | 是 |
| `parkinglot_light` | 8 | 0.4% | 是 |
| `scaffolding` | 8 | 0.4% | 是 |
| `hotel_ceiling_vent` | 8 | 0.4% | 是 |
| `door_rotate` | 8 | 0.4% | 是 |
| `chimney` | 8 | 0.4% | 是 |
| `urban_tree` | 7 | 0.3% | 是 |
| `acunit` | 7 | 0.3% | 是 |
| `swamp_shrubwall_block` | 6 | 0.3% | 是 |
| `van` | 6 | 0.3% | 是 |
| `telephone_connector_bracket` | 6 | 0.3% | 是 |
| `wirespout` | 5 | 0.2% | 是 |
| `entry_canopy` | 5 | 0.2% | 是 |
| `grocerystorechiller` | 5 | 0.2% | 是 |
| `firepipe` | 5 | 0.2% | 是 |
| `electrical_box` | 5 | 0.2% | 是 |
| `boxes_garage_lower` | 5 | 0.2% | 是 |
| `stair_railing_medium` | 5 | 0.2% | 是 |
| `floodlight_generator_pose` | 5 | 0.2% | 是 |
| `wall_light_off` | 5 | 0.2% | 是 |
| `conduit` | 5 | 0.2% | 是 |
| `urban_pot_xlarge` | 4 | 0.2% | 是 |
| `ceda_trailer_closed` | 4 | 0.2% | 是 |
| `highway_sign_post` | 4 | 0.2% | 是 |
| `snack_machine` | 4 | 0.2% | 是 |
| `electricalbox` | 4 | 0.2% | 是 |
| `train_signalbox` | 4 | 0.2% | 是 |
| `storefront_door_straight` | 4 | 0.2% | 是 |
| `petfoodbag` | 4 | 0.2% | 是 |
| `billboard` | 4 | 0.2% | 是 |
| `gazebo` | 4 | 0.2% | 是 |
| `scaffolding_end` | 4 | 0.2% | 是 |
| `ceda_truck_a` | 4 | 0.2% | 是 |
| `conduit_bend` | 4 | 0.2% | 是 |
| `vent_large` | 4 | 0.2% | 是 |
| `sign_street` | 4 | 0.2% | 是 |
| `trailermessageboard` | 4 | 0.2% | 是 |
| `metal_door_doublewide` | 4 | 0.2% | 是 |
| `cashregister` | 3 | 0.1% | 是 |
| `bridge_rail_tall_end` | 3 | 0.1% | 是 |
| `concretebags` | 3 | 0.1% | 是 |
| `bbq_grill` | 3 | 0.1% | 是 |
| `pickup_truck` | 3 | 0.1% | 是 |
| `table_folding` | 3 | 0.1% | 是 |
| `swamp_shrubwall` | 3 | 0.1% | 是 |
| `warehouse_shelf` | 3 | 0.1% | 是 |
| `triage_tent` | 3 | 0.1% | 是 |
| `firehydrant` | 3 | 0.1% | 是 |
| `camera` | 3 | 0.1% | 是 |
| `antenna` | 3 | 0.1% | 是 |
| `corrugated_panel` | 3 | 0.1% | 是 |
| 其余 50 个 n<3 族(合计 70 件) | 70 | 3.4% | 否(跳过) |

### B.2 c4m1_milltown_a（暴风骤雨 Milltown）

走廊内静态道具 1621 件，走廊外(未计入) 98 件；走廊长 14379.7u/365.2m；共 181 族。

| 族 | count | 占比 | 够统计(≥3) |
|---|---|---|---|
| `wood_fence` | 81 | 5.0% | 是 |
| `urban_tree_base_bushes` | 71 | 4.4% | 是 |
| `trim_exterior_edge` | 67 | 4.1% | 是 |
| `wood_railing` | 57 | 3.5% | 是 |
| `window_urban_sash` | 52 | 3.2% | 是 |
| `door_trim` | 52 | 3.2% | 是 |
| `urban_trees_dryleaves` | 46 | 2.8% | 是 |
| `swamp_shrubwall_block` | 44 | 2.7% | 是 |
| `swamp_shrubwall` | 44 | 2.7% | 是 |
| `fence` | 39 | 2.4% | 是 |
| `window` | 37 | 2.3% | 是 |
| `burnt_building_wall` | 34 | 2.1% | 是 |
| `urban_tree_giant` | 29 | 1.8% | 是 |
| `urban_hedge` | 29 | 1.8% | 是 |
| `trailer_skirting` | 28 | 1.7% | 是 |
| `telephone_pole` | 22 | 1.4% | 是 |
| `wirespout` | 21 | 1.3% | 是 |
| `plywood` | 21 | 1.3% | 是 |
| `wood_railing_post` | 19 | 1.2% | 是 |
| `stair_treads_single` | 19 | 1.2% | 是 |
| `urban_trees_cluster` | 18 | 1.1% | 是 |
| `door_urban` | 18 | 1.1% | 是 |
| `gutter_downspout_straight` | 18 | 1.1% | 是 |
| `wrongway_sign` | 18 | 1.1% | 是 |
| `shutter` | 16 | 1.0% | 是 |
| `concrete_barrier` | 16 | 1.0% | 是 |
| `pickup_truck` | 15 | 0.9% | 是 |
| `semi_flush` | 15 | 0.9% | 是 |
| `barricade_razorwire` | 15 | 0.9% | 是 |
| `window_urban_bars_med` | 14 | 0.9% | 是 |
| `fence_cover` | 14 | 0.9% | 是 |
| `roof` | 14 | 0.9% | 是 |
| `urban_bush` | 13 | 0.8% | 是 |
| `table_cafeteria` | 13 | 0.8% | 是 |
| `traffic_barrel` | 13 | 0.8% | 是 |
| `washer_box` | 12 | 0.7% | 是 |
| `stair_railing_single` | 12 | 0.7% | 是 |
| `stove` | 12 | 0.7% | 是 |
| `dresser_short` | 11 | 0.7% | 是 |
| `bed` | 11 | 0.7% | 是 |
| `bathroomsink` | 11 | 0.7% | 是 |
| `medicinecabinet` | 11 | 0.7% | 是 |
| `table_bedside` | 11 | 0.7% | 是 |
| `urban_bush_angled` | 11 | 0.7% | 是 |
| `dumpster` | 11 | 0.7% | 是 |
| `stoop` | 11 | 0.7% | 是 |
| `urban_vine` | 11 | 0.7% | 是 |
| `window_interior_frame` | 11 | 0.7% | 是 |
| `concrete_debris` | 11 | 0.7% | 是 |
| `oval` | 10 | 0.6% | 是 |
| `sink_kitchen` | 10 | 0.6% | 是 |
| `antenna` | 9 | 0.6% | 是 |
| `stovehood` | 9 | 0.6% | 是 |
| `bathtub` | 9 | 0.6% | 是 |
| `storefront_window_left` | 8 | 0.5% | 是 |
| `balcony_post_base` | 8 | 0.5% | 是 |
| `toilet` | 8 | 0.5% | 是 |
| `trashcluster` | 7 | 0.4% | 是 |
| `clothing_pile` | 7 | 0.4% | 是 |
| `urban_puddle_model` | 7 | 0.4% | 是 |
| `ladderaluminium` | 6 | 0.4% | 是 |
| `wood_stairs` | 6 | 0.4% | 是 |
| `stair_railing_damage` | 6 | 0.4% | 是 |
| `dining_table_round` | 6 | 0.4% | 是 |
| `sofa_chair` | 6 | 0.4% | 是 |
| `bookcase` | 6 | 0.4% | 是 |
| `refrigerator` | 6 | 0.4% | 是 |
| `suv` | 6 | 0.4% | 是 |
| `lightbulb` | 6 | 0.4% | 是 |
| `plastic_chair` | 6 | 0.4% | 是 |
| `balcony_post_upper` | 6 | 0.4% | 是 |
| `canopy_support` | 6 | 0.4% | 是 |
| `table_folding` | 6 | 0.4% | 是 |
| `c` | 6 | 0.4% | 是 |
| `trailer_wheels` | 6 | 0.4% | 是 |
| `shutters` | 5 | 0.3% | 是 |
| `chimney` | 5 | 0.3% | 是 |
| `storefront_window_neutral` | 5 | 0.3% | 是 |
| `roll-up_door_full` | 5 | 0.3% | 是 |
| `table_kitchen` | 5 | 0.3% | 是 |
| `mail_box` | 5 | 0.3% | 是 |
| `porch_light` | 4 | 0.2% | 是 |
| `acunit` | 4 | 0.2% | 是 |
| `bollards` | 4 | 0.2% | 是 |
| `semi_trailer` | 4 | 0.2% | 是 |
| `table_picnic` | 4 | 0.2% | 是 |
| `air_conditioner` | 4 | 0.2% | 是 |
| `gas_meter` | 4 | 0.2% | 是 |
| `garden_hose` | 4 | 0.2% | 是 |
| `electrical_box` | 4 | 0.2% | 是 |
| `metal_door` | 4 | 0.2% | 是 |
| `telephone_streetlight` | 4 | 0.2% | 是 |
| `sawhorse` | 4 | 0.2% | 是 |
| `fire_hydrant` | 4 | 0.2% | 是 |
| `trailer_hitch` | 4 | 0.2% | 是 |
| `floodlight_generator_pose` | 3 | 0.2% | 是 |
| `barricade_a` | 3 | 0.2% | 是 |
| `ceiling_fan` | 3 | 0.2% | 是 |
| `storefront_door_straight` | 3 | 0.2% | 是 |
| `acvent` | 3 | 0.2% | 是 |
| `trailer_small` | 3 | 0.2% | 是 |
| `flatnose_truck_glass` | 3 | 0.2% | 是 |
| `shelves_wood` | 3 | 0.2% | 是 |
| `screen_door` | 3 | 0.2% | 是 |
| `storefront_window_right` | 3 | 0.2% | 是 |
| `phone_booth` | 3 | 0.2% | 是 |
| `concertinawire` | 3 | 0.2% | 是 |
| `urban_pot_bigplant` | 3 | 0.2% | 是 |
| `flatnose_truck` | 3 | 0.2% | 是 |
| `fence_post` | 3 | 0.2% | 是 |
| `boat` | 3 | 0.2% | 是 |
| `steps` | 3 | 0.2% | 是 |
| 其余 69 个 n<3 族(合计 103 件) | 103 | 6.4% | 否(跳过) |

### B.3 c5m5_bridge（教区终章桥）

走廊内静态道具 843 件，走廊外(未计入) 881 件；走廊长 19062.2u/484.2m；共 65 族。

| 族 | count | 占比 | 够统计(≥3) |
|---|---|---|---|
| `bridge_gratesupports` | 167 | 19.8% | 是 |
| `bridge_rail` | 96 | 11.4% | 是 |
| `scaffolding` | 57 | 6.8% | 是 |
| `bridge_beam_bottom` | 50 | 5.9% | 是 |
| `bridge_straight` | 44 | 5.2% | 是 |
| `beam_damaged` | 39 | 4.6% | 是 |
| `concrete_debris` | 38 | 4.5% | 是 |
| `bridge_pipe` | 31 | 3.7% | 是 |
| `bridge_beam_top` | 30 | 3.6% | 是 |
| `bridge_sec_cross` | 21 | 2.5% | 是 |
| `rebar_cluster` | 19 | 2.3% | 是 |
| `scaffolding_railing_end` | 18 | 2.1% | 是 |
| `bridge_rail_tall` | 16 | 1.9% | 是 |
| `scaffolding_cantilever` | 15 | 1.8% | 是 |
| `scaffolding_bracing_medium` | 12 | 1.4% | 是 |
| `bridge_column` | 11 | 1.3% | 是 |
| `concrete_barrier` | 11 | 1.3% | 是 |
| `bridge` | 11 | 1.3% | 是 |
| `bridge_pier` | 11 | 1.3% | 是 |
| `cara` | 8 | 0.9% | 是 |
| `streetlight` | 8 | 0.9% | 是 |
| `scaffolding_end` | 8 | 0.9% | 是 |
| `semi_trailer` | 7 | 0.8% | 是 |
| `boxes_garage_lower` | 7 | 0.8% | 是 |
| `hmmwv` | 6 | 0.7% | 是 |
| `hmmwv_glass` | 6 | 0.7% | 是 |
| `bridge_beam_top_damaged` | 5 | 0.6% | 是 |
| `rebar` | 5 | 0.6% | 是 |
| `scaffolding_base_end` | 5 | 0.6% | 是 |
| `longnose_truck` | 4 | 0.5% | 是 |
| `flatnose_truck` | 4 | 0.5% | 是 |
| `longnose_truck_glass` | 4 | 0.5% | 是 |
| `flatnose_truck_glass` | 4 | 0.5% | 是 |
| `bridge_rail_tall_end` | 4 | 0.5% | 是 |
| `dock` | 4 | 0.5% | 是 |
| `scaffolding_cantilever_end` | 4 | 0.5% | 是 |
| `bridge_sec_cross_damaged` | 3 | 0.4% | 是 |
| `utility_truck_windows` | 3 | 0.4% | 是 |
| `bus` | 3 | 0.4% | 是 |
| `utility_truck` | 3 | 0.4% | 是 |
| `highway_sign` | 3 | 0.4% | 是 |
| `scaffolding_bracing_short` | 3 | 0.4% | 是 |
| 其余 23 个 n<3 族(合计 35 件) | 35 | 4.2% | 否(跳过) |

## C. 5 条规则（规则 / 样本数+覆盖图数 / 支撑设计法）

覆盖 <3 图的标「假设」，不写法则。设计法编号见 `r517_north_star.md` §四六条设计法。

### C1 路侧围护族沿主路多簇散布，NN 中位约 98–256u(2.5–6.5m)，簇心间距 750–3100u(19–79m)
- 样本数：5 段(c1m2进场 fence55/razorwire34、c1m2战斗 fence31/razorwire23、c4m1战斗 wood_railing37/wood_fence27、c4m1离场 wood_fence43、c5m5战斗 bridge_rail62)；覆盖 3 图(c1m2/c4m1/c5m5)。
- 支撑设计法 **2 结构先于装饰**：围栏/铁丝网/木栏杆是边界围护结构，先于标牌灯具等装饰落位；簇心间距大说明围护是分段断续、不是密排一面墙。

### C2 桥面承重构件族等距网格重复，NN 中位恒为 256u/6.50m，逐件独立成簇〔假设〕
- 样本数：c5m5 战斗主路 bridge_gratesupports 83、bridge_rail 62；覆盖 1 图。
- 支撑设计法 **2 结构先于装饰**：承重/栏杆构件按模数重复，结构件齐了才谈桥面装饰；覆盖仅 1 图，写假设。

### C3 灯杆/电线杆族稀疏，NN 中位 625–1404u(15.9–35.7m)，远疏于围护族〔假设〕
- 样本数：c1m2战斗 streetlight10(NN625.7u/15.89m)、c4m1战斗 telephone_pole5(NN1404.3u/35.67m)、c4m1离场 telephone_pole9(NN1004.5u/25.51m)；覆盖 2 图。
- 支撑设计法 **5 地标先于细节**：高杆作远端视线锚点，不密排、不与围护争密度；覆盖 2 图，写假设。

### C4 进场端路侧密度高于离场端，三段沿行进方向递减
- 样本数：9 段路侧族件/100u——c1m2 进场7.6→战斗5.6→离场4.9；c4m1 进场4.8→战斗3.8→离场4.2；c5m5 进场0.8→战斗0.9→离场0.4；覆盖 3 图。
- 支撑设计法 **3 路线先于房间**：节奏与密度由路线分段(进场/战斗/离场)决定，三图进场端密度均为各自最高档、末端最低，不是全图平均撒满。

### C5 停放车辆主体在实体 lump(prop_physics/prop_dynamic)，静态 lump 仅零星 bus/van/pickup/hmmwv/semi_trailer
- 样本数：3 图实体 lump 均见 cara_* sedan/van/police_car/bus01_2 等；静态 lump c1m2 bus4/van4、c4m1 pickup_truck7(进场)/6(离场)、c5m5 hmmwv6/semi_trailer3；覆盖 3 图。
- 支撑设计法 **1 场地先于物件**：统计前先分清静态道具/实体道具/世界几何三类归属，车辆掩体不能只扫静态族，否则漏判。

## D. 1 个反例

**单元：c5m5_bridge 桥面主段(战斗主路)，视频 1312s「黄色出租车×2 桥面中央成簇」；族 = `taxi_city`。**

- 视频侧(BatchA)：1312s 桥面中央「黄色出租车×2，两辆成簇」，confidence=low，仅目测次序，无精确距离。
- BSP 侧：静态族 `taxi_city`(含 taxi_city/taxi_city_glass)全图仅 2 件(count=2, unique=2)，按口径 n<3 不做 NN/簇统计；且 2 件落点在进场端几何格、不在战斗主路。口径内 BSP 不支撑「桥面成簇出租车」。
- 说明：桥面停放轿车主体在实体 lump(cara_95sedan/cara_84sedan 等，旁注不入主表)，静态族仅 2 件、构不成 220u 内成簇；这正说明视频「成簇」表述在静态口径下被同族 count=2 证伪，车辆类观察必须连实体 lump 一起核。

## E. 1 个生成器字段（挂已存在的 `route.segments` 组，不开新组）

| 字段名 | 类型 | 区间 | 依赖 | 验收 |
|---|---|---|---|---|
| `route.segments[].prop_density` | float（路侧族件 / 100u 段长） | 0.4–8.0 件/100u（三图九段实测 0.4–7.6；桥体段偏低，街巷段偏高） | `route.segments[].length_units`、本段路侧族(fence/hedge/shrub/barricade/barrier/tree/pole/light/vehicle 白名单)count | ①按 length_units 实算路侧族件/100u，非手填；②同 seed 复算偏差 0；③进场/战斗/离场三段密度递减或按 C4 排序；④n<3 族不计入分子；⑤与官方三图回归偏差 ≤20% |

说明：挂在现有 `route.segments`（见 `r517_learn_pcg_fields.md` §5.5）上，不新开组；密度只计路侧族，建筑结构 trim（hotel_stair_trim/window_* 等）不计入。

## F. 1 张图（c1m2_streets 三段沿主轴排开，标左右侧族与 count）

行进方向：checkpoint_entrance(A, 西南) → checkpoint_exit(B, 东北)；L = cross>0 侧，R = 另一侧。数字为该族在本段 count。

```
c1m2_streets 走廊 13665.6u/347.1m（锚点双门连线三分位，非路线切分）

[进场路 A→1/3] n=937 边界[[-7504, -4584], [-4238, -1409]]
  L侧: wrongway_sign×53  light_shop×54  fence×53  shelvinggrocery×40  hotel_stair_trim×47
  R侧: wrongway_sign×33  light_shop×13  fence×2  shelvinggrocery×13  curb_straight×1

[战斗主路 1/3→2/3] n=606 边界[[-4238, -1409], [-972, 1767]]
  L侧: hotel_stair_trim×80  wrongway_sign×49  bridge_rail_tall×33  fence×30  urban_hedge×29
  R侧: wrongway_sign×9  fence×1  barricade_razorwire×3  barricade×5  guardrail×9

[离场段 2/3→B] n=500 边界[[-972, 1767], [2294, 4942]]
  L侧: urban_hedge×38  wrongway_sign×22  hotel_stair_trim×38  curb_straight×11  fence×13
  R侧: urban_hedge×21  wrongway_sign×35  curb_straight×18  fence×11  police_barrier×9

A=checkpoint_entrance[-7504,-4584,438] ──────► B=checkpoint_exit[2294,4942,500]
```

## 与方向书冲突 / 缺口

1. **两格视频空缺用 BSP 几何补格**：c1m2 离场段（视频 400–960s 全室内、无街道离场段）与 c4m1 进场段（0s 出生即落街、无独立进场段）按 A 组补丁用 BSP 几何切分补格，结论仅写「视频看不到但BSP有」，不冒充视频对照。
2. **车辆口径缺口**：停放轿车/面包车/警车/巴士主体在实体 lump(prop_physics/prop_dynamic)，本线固定口径只扫静态 GameLump，车辆类视频观察只能旁注，无法在主表定量；生成器侧车辆掩体需另建实体道具通道（见 C5）。
3. **c5m5 引道几何错位**：BSP 近端锚点簇(控制室/finale开关)→heli_rescue 连线的进场格落在桥体钢构段，视频 1184–1256s 的镇街商铺/集装箱/下穿段在走廊外(全图 outside=881 件)，未纳入分段；镇街侧需另找锚点或放宽走廊再核。
4. **沙袋/帐篷为世界几何**：c1m2「连续沙袋墙」、c5m5「红色沙袋堆/绿色帐篷」在静态 lump n=0，属 func_brush 世界几何或实体，本口径不计数，不据此判推翻。

## 信心指数

**7.5/10**。BSP 侧 count/NN/簇/簇心间距全部由脚本从只读解析结果实算，可复算；扣分项：①视频侧全部 confidence=low、仅次序无米数；②两格为 BSP 补格无视频；③车辆/沙袋/帐篷跨 lump 口径未全核；④c5m5 走廊外 881 件未纳入。
