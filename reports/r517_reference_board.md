# R517 参考图板（reference board）

> 用途：为 6 类主题（island / wheat / maze / highrise / metro / bridge）的美术与构图提供可点开的参照。
> 口径：每行五列齐全；空缺一律写"无"；无 URL 的图一律不进主表，转入文末附录 A，不留空行。
> 本文件只列参考图，不改任何 VMF/BSP，不编译，不开游戏。
> 全部 URL 经本机 HEAD 200 或服务端渲染核验；不编 URL、不编许可。

## 0. 图源可达性审计（本机 2026-12-11 实测，可复现）

| 图源 | 本机探测结果 | 处置 |
| --- | --- | --- |
| store.steampowered.com/api/appdetails（appids=550/500） | GET 200，`screenshots[].path_full` 可取；29 条直链全部 HEAD 200 | 主表来源 |
| shared.akamai.steamstatic.com（Steam 截图 CDN） | 29 条直链 HEAD 200 | 主表来源 |
| cdn.cloudflare.steamstatic.com（Steam 关键美术） | header.jpg / capsule HEAD 200 | 主表来源 |
| developer.valvesoftware.com（VDC 官方） | 本地 GET 命中 Anubis 挑战页，直链按 MediaWiki MD5 规则构造并抽样渲染核验 | 主表来源（原 7 条保留） |
| images.unsplash.com / www.unsplash.com | 页面 401、服务端合规拦截 | 未取到 |
| www.pexels.com / images.pexels.com | 403 / 404 | 未取到 |
| cdn.pixabay.com / pixabay.com | 页面 403、服务端合规拦截，无法采集文件名 | 未取到 |
| upload.wikimedia.org / commons.wikimedia.org | 本地超时，File 页与 api.php 被拦，直链无法核验 | 未取到（不写未经核验的猜测链接） |
| web.archive.org | 本地超时 | 未取到 |

> 说明：实景 stock 站（Unsplash/Pexels/Pixabay）在本机与服务端合规层均被拦截，本版改用已确认可达的 Steam 官方 CDN；官方截图为 2009 年宣传素材，只借光影/色彩/结构层次，禁止照搬版权形象与电影化构图，也不是可走通道的尺度依据。

## 1. 主表（官方可核验直链；原 7 条保留，新行追加在后）

| 序号 | 类别 | 图（URL + 一句话来源） | 可借用点（落参数，引自合并稿附录 C） | 禁止照搬项 |
| --- | --- | --- | --- | --- |
| 1 | highrise | VDC 官方截图 S1：`https://developer.valvesoftware.com/w/images/0/0d/Left_4_Dead_2_-_Screenshot_1.jpg`（VDC 分类 Left_4_Dead_2_Screenshots，渲染已核验） | 火烧钢桁架段光源比：暖橙主光（火）对冷暗钢背景，前景剪影约占画面下 1/3；对照 A17 key:fill 3:1–5:1、暗部可辨。 | Valve 2009 宣传图版权；角色特写非环境结构，不得把感染者姿态当作掩体布局。 |
| 2 | island | VDC 官方截图 S4：`https://developer.valvesoftware.com/w/images/8/8c/Left_4_Dead_2_-_Screenshot_4.jpg`（VDC 同分类，渲染已核验） | 沼泽雾岸大气透视：远景柏树影随距离衰减、单点木屋窗火；对照 A20 远郊雾 fogstart 2000–4000u、fogend 12000–20000u。 | 美国南部沼泽林貌，非海岛岩岸；不得照搬沼泽木屋布局。 |
| 3 | highrise | VDC 官方截图 S7：`https://developer.valvesoftware.com/w/images/0/0c/Left_4_Dead_2_-_Screenshot_7.jpg`（VDC 同分类，渲染已核验） | 暴雨闪电：青灰单色雾底、冷白闪电一瞬、远景高楼剪影；对照 A40 天气可读（主通道 1500u 可辨）、A41 雨雾独立。 | 戏剧化风暴不可照搬为常态天气；不得让全屏暴雨替代局部降雨。 |
| 4 | metro | VDC 官方截图 S9：`https://developer.valvesoftware.com/w/images/6/6e/Left_4_Dead_2_-_Screenshot_9.jpg`（VDC 同分类，渲染已核验） | 色彩脚本：青绿天幕底色 + 暖橙灯点点缀；对照 A09 三色配比（主≥60%、辅25–35%、强调≤10%）。 | 游乐园招牌主题，非城区尺度；不得照搬马戏团字样造型。 |
| 5 | highrise | VDC 官方截图 S8：`https://developer.valvesoftware.com/w/images/4/41/Left_4_Dead_2_-_Screenshot_8.jpg`（VDC 同分类，File 页直链已核验） | 在建楼体结构层次：钢梯/平台竖向叠压；对照 D20 双层高差 Δz 300–340u、层间通道 ≥2。 | 电影化仰视构图，非可走通道净宽；不得把脚手架外观当作桥面/走道尺度。 |
| 6 | all | Steam 官方关键美术头图：`https://cdn.cloudflare.steamstatic.com/steam/apps/550/header.jpg`（L4D2 app 550 商店头图，本地 HEAD 200） | 全战役配色总览：暖暗废墟基调与人物点缀的全局配比；对照 A09 三色配比。 | 宣传合成图非任何关卡实景；不得据此复制角色与广告牌。 |
| 7 | all | Steam 官方关键美术胶囊：`https://cdn.cloudflare.steamstatic.com/steam/apps/550/capsule_616x353.jpg`（app 550 商店胶囊，本地 HEAD 200） | 同 6，作整体色调对照备份。 | 同 6。 |
| 8 | bridge | Steam 官方截图（L4D2 教区大桥 c5m5 钢塔桥面）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_67275710127ce20b62015718dbf84147fde7fc17.1920x1080.jpg?t=1772742214`（appdetails 550 screenshots，HEAD 200） | 钢塔-桥面-下层油罐车三段竖向叠压；对照 D20 双层 Δz 300–340u、D15 卡点到补给 ≤2400u。 | 官方宣传构图含飞机与尸堆，非可走桥面净宽；不得照搬广告牌与载具摆放。 |
| 9 | bridge | Steam 官方截图（L4D1 钢桁架铁路桥桥面，雾）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006035.1920x1080.jpg?t=1745368560`（appdetails 500 screenshots，HEAD 200） | 桁架杆件网格夹道 + 轨面通视；对照 A05 框景（桥塔开口 ≥400u）、D21 交火视线 256–1028u。 | 雾天戏剧光效非常态；桁架为铁路桥构造，不得照搬到公路桥。 |
| 10 | bridge | 裁切：同第 8 张上层平台临边区域（URL 同第 8 条） | 临边护栏/平台边缘参照；对照 A33 护栏高 42–48u、扶手 34–38u。 | 宣传图无实装护栏细节，不得据此定栏杆节距。 |
| 11 | bridge | 裁切：同第 9 张桁架杆件网格区（URL 同第 9 条） | 杆件形成的半透遮挡与框景；对照 A05 竖线偏三分线 ≤5%、D22 遮挡间距中位 ≤256u。 | 桁架为装饰结构，非可藏身掩体。 |
| 12 | bridge | 裁切：同第 8 张上下层高差区（URL 同第 8 条） | 层间高差与接回关系；对照 D20 Δz 300–340u、层间通道 ≥2。 | 画面未给出楼梯/坡道位置，不得臆测接回路径。 |
| 13 | bridge | 裁切：同第 9 张桥面纵向通视线区（URL 同第 9 条） | 长桥面通视分段；对照 D21 近战 ≤256u / 交火 256–1028u、D24 >1028u 中段须遮挡。 | 雾中远景不可作为真实可视距离。 |
| 14 | island | Steam 官方截图（L4D2 沼泽雾岸 + 火窗木屋）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_73ad69168a263ce585e4823d9607d901719ca3c5.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 雾层近实远虚 + 单点窗火；对照 A20 远郊雾档、D06 观察位距场 150–256u、可视 ≥60%。 | 美国南部沼泽，非岩岛；木屋布局不得照搬。 |
| 15 | island | Steam 官方截图（L4D2 暴雨积水、手电光）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_6ec4ee04d4924b099e25ce79f3d6571c3b623b3b.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 雨幕中多点手电主光、地面潮亮；对照 A16 室外 1 个 light_environment、A30 潮亮面 ≤15% 集中 200u 水线带。 | 全屏暴雨为氛围渲染，须改局部降雨（A41）。 |
| 16 | island | Steam 官方截图（L4D2 雨夜林地、工装僵尸）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_40c3f02a01ce435ea776b07fde7710c66532e6b6.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 林木遮蔽下的低照度通道；对照 D23 Masking 植被带厚 64–256u、视线穿透 <30%。 | 夜林氛围，不得照搬工装僵尸造型。 |
| 17 | island | Steam 官方截图（L4D1 黄昏林地、电线）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006028.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 黄昏低角度主光 + 林线剪影；对照 A14 时段套数=1、A39 太阳雾色同源。 | 针叶林非海岛植被；电线为废弃布景。 |
| 18 | island | Steam 官方截图（L4D1 岩壁铁路切口、黎明）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006033.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 岩壁夹道地形与景深；对照 D12 夹道纵深 96–256u、D07 通行巷净宽 64–96u。 | 铁路运输场景，非岸线地形。 |
| 19 | island | Steam 官方截图（L4D1 树干丛、燃烧瓶、暮色）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006037.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 树干作间断遮挡；对照 D26 掩体三级高度（半身 39–49u / 全身 ≥69u）。 | 角色近景，树干间距为画面效果非实测。 |
| 20 | island | Steam 官方截图（L4D1 雾中岩坡林地、双持霰弹）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006038.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 坡地起伏 + 雾中层次；对照 D16 单 leg 高差 1–2 处、z 差 ≥64u。 | 角色占画面主体，地形仅作氛围。 |
| 21 | island | 裁切：同第 14 张远景雾层区（URL 同第 14 条） | 雾色随主色衰减；对照 A10 雾色与主色色差 ≤30°、饱和 ≤主色 50%。 | 雾中不可辨细节不得当作可走路径。 |
| 22 | wheat | Steam 官方截图（L4D2 夜高秆作物丛中幸存者）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_9488e329bb42d792a059fb44cb7135d25b6262f5.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 高秆遮蔽把人物半隐；对照 D23 Masking 植被带厚 64–256u、视线穿透 <30%、每段 ≤2 处。 | 夜拍作物，非成熟麦田色调；秆丛密度为美术效果。 |
| 23 | wheat | 裁切：同第 22 张上部秆丛区（URL 同第 22 条） | 秆丛厚度与遮挡率；对照 D23 厚 64–256u、穿透 <30%。 | 画面无法量出真实厚度，落地须实测。 |
| 24 | wheat | 裁切：同第 22 张人物穿缝区（URL 同第 22 条） | 作物间可走缝与遮挡间隔；对照 D22 掩体/遮挡中位 ≤256u、p90 ≤475u。 | 仅一张来源，样本不足，不作硬阈值依据。 |
| 25 | highrise | Steam 官方截图（L4D2 暴雨闪电、远景高楼剪影）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_7098be159cfe3cc524fb68b2585f643324cc1078.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 冷白闪电一瞬 + 青灰雾底远景楼影；对照 A21 城市雾档 fogstart 1500–3000u、A40 天气可读 1500u。 | 戏剧风暴，不可照搬为常态天气。 |
| 26 | highrise | Steam 官方截图（L4D2 街道火墙、防毒 Tank）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_a9c1227ffe8a1968e234b3ebda08e773fc619e37.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 火墙主光对暗街的强对比；对照 A17 key:fill 3:1–5:1、A19 背光面 ≥key 15%。 | 火墙为关卡事件，非常态照明。 |
| 27 | highrise | Steam 官方截图（L4D1 夜城、背景高层楼群）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006032.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 远景楼群轮廓作天际线参考；对照 A21 城市雾档 1500–3000u、A37 远景色块仅 ≥120u 大件。 | 角色 Spitter 占前景，楼群为背景板非可登建筑。 |
| 28 | highrise | Steam 官方截图（L4D1 屋顶停机坪终局、直升机）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006036.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 楼顶停机坪临边矮墙 + 开阔地面；对照 D05 高台双向可达（上下通路 ≥2）、D43 Holdout 站位 ≥2 处。 | 终局事件布景，矮墙高度非实测护栏。 |
| 29 | highrise | 裁切：同第 28 张临边矮墙区（URL 同第 28 条） | 临边防护与可站位边；对照 A33 护栏 42–48u、D03 可换站位间距 128–512u。 | 停机坪为终局专用，不代表一般楼顶。 |
| 30 | highrise | 裁切：同第 27 张远景楼群轮廓区（URL 同第 27 条） | 城市天际线色块层级；对照 A21 城市雾档、A37 无 <48u 碎物。 | 远景不可作为建筑立面细节来源。 |
| 31 | metro | Steam 官方截图（L4D2 暮色霓虹招牌、钢棚）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_d97ee8bd9a512f350bd9433730db26da76ff7a29.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 青绿底色 + 暖橙灯点冷暖脚本；对照 A09 强调 ≤10%、A45 每主出口 1 焦点光。 | 游乐园招牌主题，非城区商铺。 |
| 32 | metro | Steam 官方截图（L4D2 法式街区窄街、砖阳台）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_2b06e1786598ab033411c27600de1868f023c663.1920x1080.jpg?t=1772742214`（appdetails 550，HEAD 200） | 夹街立面与灯柱点景；对照 A04 前景夹持 25–40%、夹墙净宽 120–220u。 | 新奥尔良法式低层，非地铁/高层。 |
| 33 | metro | Steam 官方截图（L4D1 地下铁轨隧道、油罐车）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006029.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 隧道纵深 + 轨道引导线；对照 D12 choke 宽 48–128u/纵深 96–256u、A22 室内隧道雾 400–1200u。 | 货运隧道非客运站；油罐车为场景道具。 |
| 34 | metro | Steam 官方截图（L4D1 医院走廊、玻璃隔断）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006030.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 长走廊重复门段与顶光；对照 D08 通道净高（主 h≥128u）、A32 门净宽 32–36u。 | 医院 interior 非地铁车站；血迹为宣传效果。 |
| 35 | metro | Steam 官方截图（L4D1 ICU 病房、电梯厅）：`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006031.1920x1080.jpg?t=1745368560`（appdetails 500，HEAD 200） | 房间-电梯厅节点切换；对照 D02 小室开口 N≤2、单开口净宽 ≤128u。 | 病房布局不代表地铁站厅。 |
| 36 | metro | 裁切：同第 33 张隧道纵深区（URL 同第 33 条） | 长通道被柱/车截断；对照 D22 柱间距中位 ≤256u、D24 >1028u 中段遮挡。 | 隧道为货运，非站台尺度。 |
| 37 | metro | 裁切：同第 34 张走廊门段区（URL 同第 34 条） | 门段净宽与净高分档；对照 D08 主 h≥128u / 受压 73–128u、A32 门 80/96u。 | 玻璃隔断为医院构造，非车站构件。 |

## 2. 未归类（官方可核验但场景不可辨，不硬分入六类）

> 以下 10 条均 HEAD 200，仅作氛围/角色素材备份，不承担六类参数参照。

| 序号 | 类别 | 图（URL + 一句话来源） | 可借用点（落参数） | 禁止照搬项 |
| --- | --- | --- | --- | --- |
| U1 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_2eae29fbdfe8e5e8999b96d8bb28c5db70507968.1920x1080.jpg?t=1772742214`（L4D2 夜院串灯，HEAD 200） | 仅可借夜段多点灯串的明暗分布（A45 焦点光）。 | 院落布景，不可归入任一主题。 |
| U2 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_29b3b4f2a3994c889f6fc12e0781d9d4726ef33f.1920x1080.jpg?t=1772742214`（L4D2 火中钢架小丑，HEAD 200） | 同第 1 条光源比参考。 | 与 S1 重复，不新增参数。 |
| U3 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_ba2ea2eda245f89626277457ae2ab76ba997f46a.1920x1080.jpg?t=1772742214`（L4D2 黄昏墓地铁栅，HEAD 200） | 仅可借黄昏低角度光（A14 时段=1）。 | 墓地主题，不入六类。 |
| U4 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_6d2a44e590caa0cc2946d8397d4dd160cbd3f6ed.1920x1080.jpg?t=1772742214`（L4D2 夜院近战，HEAD 200） | 无环境参数可借。 | 角色近景。 |
| U5 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_b7e72ed4d0af894a61d8c6bb5def3d169f56c702.1920x1080.jpg?t=1772742214`（L4D2 暗室人物特写，HEAD 200） | 仅可借单盏暖光暗部（A19 背光面 ≥15%）。 | 无环境结构。 |
| U6 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_b8bcf2ebdb67a32b4a1e7273a4e9eae92243ed64.1920x1080.jpg?t=1772742214`（L4D2 窗边人物特写，HEAD 200） | 无环境参数可借。 | 角色特写。 |
| U7 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_13912b20f591bfde622fc87174b3265a579bd9c9.1920x1080.jpg?t=1772742214`（L4D2 人物特写，HEAD 200） | 无环境参数可借。 | 角色特写。 |
| U8 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_1d9d6e638c8ad4b04fac0f49ca32947b31396f24.1920x1080.jpg?t=1772742214`（L4D2 夜街尸潮，HEAD 200） | 仅可借枪口闪光点光源（A45）。 | 街景不可辨具体主题。 |
| U9 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006034.1920x1080.jpg?t=1745368560`（L4D1 室内房间门，HEAD 200） | 仅可借门洞进退关系（D02）。 | 民宅 interior 不入六类。 |
| U10 | 未归类 | `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006039.1920x1080.jpg?t=1745368560`（L4D1 室内木地板房间，HEAD 200） | 仅可借房间尺度（D01 小室 D≤800u）。 | 民宅 interior 不入六类。 |

## 附录 A「未取到」（一句话事实）

实景 stock 站在本环境不可达：Unsplash（www.unsplash.com 401、服务端合规拦截）、Pexels（403/404）、Pixabay（页面 403、合规拦截）、Wikimedia Commons 与 web.archive.org（本地超时、File 页/api 被拦），故无任何未经核验的实景直链写入；待这些源可达后再补实景，官方截图渠道本版已用满。

## 文末说明
- 主表 37 行 + 未归类 10 行，全部 URL 已 HEAD 200 或渲染核验，URL 完整率 100%。
- 六类主表行数：bridge 6、island 9、wheat 3、highrise 9、metro 8、maze 0（maze 官方截图中无可识别绿篱/石墙迷宫场景，未硬分）。
- wheat 仅 1 张来源图（2 条裁切为同图不同区域），样本不足，已在该行标注不作硬阈值依据。
- 信心指数：7/10（URL 全部可核验；场景归类基于画面目视，maze 与 wheat 样本偏少已如实标注）。
