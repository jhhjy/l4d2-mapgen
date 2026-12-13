# -*- coding: utf-8 -*-
# r515_write_obs.py —— 把本轮30条真抽帧观察落盘为 observations.jsonl（全中文注释）
# 每条记录 = 一个 BV（一张片），内含 1~3 个已 Read 确认的时间戳画面事实。
# src 标注来源：catalog=本轮200清单下载片；local_official=本地旧素材官方片；team=团队片仅取几何；ent=娱乐/白盒图仅取结构。
import json, os

ROOT = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
OUT = os.path.join(ROOT, r"reports\r515_observations.jsonl")

# 观察数据：每条含 bv/map/up/src 与 obs 列表（ts秒、mmss、phase、file、fact画面事实、hint可提取参数线索）
ROWS = [
{
 "bv":"BV15DG6z9EpX","map":"死亡中心(Dead Center,官方)","up":"(本地旧素材)","src":"local_official",
 "obs":[
  {"ts":157,"mmss":"02:37","phase":"birth","file":"BV15DG6z9EpX_0237_birth.jpg","fact":"横向火墙封死室内通道，火墙作为不可穿越的硬边界与视觉阻隔","hint":"热源封堵边界/禁通行面"},
  {"ts":353,"mmss":"05:53","phase":"birth2","file":"BV15DG6z9EpX_0553_birth2.jpg","fact":"昏暗仓库地下室，白栏杆临边，墙角红色补给包","hint":"临边栏杆+墙角补给点"},
  {"ts":1666,"mmss":"27:46","phase":"finale","file":"BV15DG6z9EpX_2746_finale.jpg","fact":"商场挑空中庭，圆柱林立，INFORMATION服务台，散落补给","hint":"挑空中庭开阔场地+立柱阵列"}
 ]
},
{
 "bv":"BV1saaazYEUX","map":"教区(The Parish,官方)","up":"(本地旧素材)","src":"local_official",
 "obs":[
  {"ts":295,"mmss":"04:55","phase":"birth2","file":"BV1saaazYEUX_0455_birth2.jpg","fact":"铁丝网街区，灯泡箭头作行进指引，远端烟囱水塔为地标","hint":"箭头指引实体+远端高轮廓地标"},
  {"ts":1394,"mmss":"23:14","phase":"finale","file":"BV1saaazYEUX_2314_finale.jpg","fact":"钢桁架高架桥，右侧废弃大巴连续排列作掩体","hint":"桥面连续车辆掩体序列"}
 ]
},
{
 "bv":"BV16M4y1L7hL","map":"死亡丧钟(Dead Air,官方)","up":"(本地旧素材)","src":"local_official",
 "obs":[
  {"ts":119,"mmss":"01:59","phase":"birth","file":"BV16M4y1L7hL_0159_birth.jpg","fact":"深夜隧道近乎全黑，唯远端圆形洞口透光","hint":"暗段+远端洞口光锚点"},
  {"ts":671,"mmss":"11:11","phase":"mid","file":"BV16M4y1L7hL_1111_mid.jpg","fact":"夜视门框暗室，门框为进出节点","hint":"门洞节点+夜视兜底"},
  {"ts":1050,"mmss":"17:30","phase":"finale2","file":"BV16M4y1L7hL_1730_finale2.jpg","fact":"木屋架空木阳台带栏杆，俯瞰雾中水域","hint":"架空阳台高差+临雾眺望"}
 ]
},
{
 "bv":"BV12SenzuEsN","map":"暴风骤雨(Hard Rain,官方)","up":"(本地旧素材)","src":"local_official",
 "obs":[
  {"ts":135,"mmss":"02:15","phase":"birth","file":"BV12SenzuEsN_0215_birth.jpg","fact":"素水泥室内窄廊，两侧门框夹出通道","hint":"素水泥窄廊门框节奏"},
  {"ts":1438,"mmss":"23:58","phase":"finale","file":"BV12SenzuEsN_2358_finale.jpg","fact":"暴雨夜密林，低能见度，视野被雨幕与林木压缩","hint":"天气降能见度/密林遮挡"}
 ]
},
{
 "bv":"BV1QuymzmE8k","map":"暴雨(Downpour,官方)","up":"(本地旧素材)","src":"local_official",
 "obs":[
  {"ts":84,"mmss":"01:24","phase":"birth","file":"BV1QuymzmE8k_0124_birth.jpg","fact":"黄昏后院，木栅栏围合，远端一棵独立大树","hint":"栅栏围合院落+孤立树地标"},
  {"ts":889,"mmss":"14:49","phase":"finale","file":"BV1QuymzmE8k_1449_finale.jpg","fact":"夜间洪水区，斜立木桩/电线杆为通道标记","hint":"水位环境+桩杆标记"}
 ]
},
{
 "bv":"BV1Gx411z71H","map":"刺骨寒溪(Swamp Fever,官方)","up":"(本地旧素材)","src":"local_official",
 "obs":[
  {"ts":54,"mmss":"00:54","phase":"birth","file":"BV1Gx411z71H_0054_birth.jpg","fact":"木屋板缝透出雨林，手电照明起步","hint":"木屋间隙+手电起步"},
  {"ts":302,"mmss":"05:02","phase":"mid","file":"BV1Gx411z71H_0502_mid.jpg","fact":"河滩湿卵石浅滩，可涉水通过","hint":"浅滩涉水地形"},
  {"ts":571,"mmss":"09:31","phase":"finale","file":"BV1Gx411z71H_0931_finale.jpg","fact":"两侧高岩夹峙的峡谷隘口，尽头为亮口","hint":"峡谷隘口夹道+尽头亮出口"}
 ]
},
{
 "bv":"BV18C411x7MB","map":"军事工厂2","up":"mmi开心","src":"catalog","solo":"是",
 "obs":[
  {"ts":385,"mmss":"06:25","phase":"birth","file":"BV18C411x7MB_0625_birth.jpg","fact":"黑暗工业钢架与锈蚀钢板，低矮照度","hint":"黑暗钢架工业段"},
  {"ts":1443,"mmss":"24:03","phase":"mid","file":"BV18C411x7MB_2403_mid.jpg","fact":"Witch蹲坐于金属网格平台，需绕行避让","hint":"Witch避让点+网格平台"},
  {"ts":2629,"mmss":"43:49","phase":"finale","file":"BV18C411x7MB_4349_finale.jpg","fact":"车库NO PARKING标牌、皮卡、红油桶、地面斜纹导向线","hint":"车库掩体群+导向线"}
 ]
},
{
 "bv":"BV1ZvTc6XE4f","map":"广州增城v8.05","up":"路边一条果子喵","src":"catalog","solo":"是",
 "obs":[
  {"ts":1204,"mmss":"20:04","phase":"mid","file":"BV1ZvTc6XE4f_2004_mid.jpg","fact":"城中村红砖/水泥夹道，远端独立高楼","hint":"城中村夹道+远端高楼"},
  {"ts":2195,"mmss":"36:35","phase":"finale","file":"BV1ZvTc6XE4f_3635_finale.jpg","fact":"高地俯视下方尸群空地，居高临下","hint":"高地俯瞰防守位"}
 ]
},
{
 "bv":"BV1Abh66eEFt","map":"流影沧波","up":"毅沁きしん","src":"catalog","solo":"是",
 "obs":[
  {"ts":229,"mmss":"03:49","phase":"birth","file":"BV1Abh66eEFt_0349_birth.jpg","fact":"院落货堆，黄色『打开大门』交互提示","hint":"交互大门节点+货堆"},
  {"ts":858,"mmss":"14:18","phase":"mid","file":"BV1Abh66eEFt_1418_mid.jpg","fact":"全黑竖条隧道，唯远端一点青光","hint":"全黑隧道+远端光点"},
  {"ts":1563,"mmss":"26:03","phase":"finale","file":"BV1Abh66eEFt_2603_finale.jpg","fact":"梦核白空间线框楼梯，超现实结构","hint":"线框楼梯垂直段(风格特殊)"}
 ]
},
{
 "bv":"BV1YaJq6yEnh","map":"防线","up":"识_宝_","src":"catalog","solo":"是",
 "obs":[
  {"ts":321,"mmss":"05:21","phase":"birth","file":"BV1YaJq6yEnh_0521_birth.jpg","fact":"开局尸群贴身涌出，出生即接战","hint":"出生点近身压力"},
  {"ts":1203,"mmss":"20:03","phase":"mid","file":"BV1YaJq6yEnh_2003_mid.jpg","fact":"地下通道，黄黑警示边线+方柱","hint":"警示线引导+方柱掩体"},
  {"ts":2192,"mmss":"36:32","phase":"finale","file":"BV1YaJq6yEnh_3632_finale.jpg","fact":"厂房公路，车辆掩体，远端火光门洞","hint":"公路段车辆掩体+火光门洞"}
 ]
},
{
 "bv":"BV1894y147qQ","map":"幽灵船2","up":"pc迷你猪","src":"catalog","solo":"是",
 "obs":[
  {"ts":135,"mmss":"02:15","phase":"birth","file":"BV1894y147qQ_0215_birth.jpg","fact":"船舱桌上医疗包补给","hint":"船舱桌面补给点"},
  {"ts":508,"mmss":"08:28","phase":"mid","file":"BV1894y147qQ_0828_mid.jpg","fact":"货舱缆线卷筒作掩体，远端灯泡照明","hint":"缆线卷筒掩体+灯泡锚点"},
  {"ts":925,"mmss":"15:25","phase":"finale","file":"BV1894y147qQ_1525_finale.jpg","fact":"狙击镜下海滩沙岸","hint":"海滩开阔岸线"}
 ]
},
{
 "bv":"BV1bmuu6eEjE","map":"末日天堂","up":"墨染玄黎","src":"catalog","solo":"是",
 "obs":[
  {"ts":940,"mmss":"15:40","phase":"mid","file":"BV1bmuu6eEjE_1540_mid.jpg","fact":"酒店红金壁纸长廊，双开门对开","hint":"酒店长廊+双开门"},
  {"ts":1714,"mmss":"28:34","phase":"finale","file":"BV1bmuu6eEjE_2834_finale.jpg","fact":"『我们安全了…暂时』安全屋章节间歇提示","hint":"安全屋间歇段文本提示"}
 ]
},
{
 "bv":"BV12MMv6AEiG","map":"狂潮珠江","up":"Diksava7","src":"catalog","solo":"是",
 "obs":[
  {"ts":799,"mmss":"13:19","phase":"mid","file":"BV12MMv6AEiG_1319_mid.jpg","fact":"临江栈道，对岸天际线与斜拉桥塔为锚点","hint":"临江栈道+桥塔远景地标"},
  {"ts":1455,"mmss":"24:15","phase":"finale","file":"BV12MMv6AEiG_2415_finale.jpg","fact":"桥底白色钢桁架通道","hint":"桥底桁架下穿通道"}
 ]
},
{
 "bv":"BV1jPhk6bELr","map":"乌托邦","up":"彼岸乄花落","src":"catalog","solo":"是",
 "obs":[
  {"ts":157,"mmss":"02:37","phase":"birth","file":"BV1jPhk6bELr_0237_birth.jpg","fact":"黑白格瓷砖浴室房间","hint":"小房间方格地"},
  {"ts":587,"mmss":"09:47","phase":"mid","file":"BV1jPhk6bELr_0947_mid.jpg","fact":"高处俯瞰石砌下沉广场","hint":"下沉广场高差"},
  {"ts":1070,"mmss":"17:50","phase":"finale","file":"BV1jPhk6bELr_1750_finale.jpg","fact":"沙土隧洞尽头发光门","hint":"隧洞尽头发光门出口"}
 ]
},
{
 "bv":"BV1Q3rhB6EPK","map":"冰封峡谷","up":"pc萌新酱","src":"catalog","solo":"是",
 "obs":[
  {"ts":183,"mmss":"03:03","phase":"birth","file":"BV1Q3rhB6EPK_0303_birth.jpg","fact":"雪原覆雪松，开阔雪地","hint":"雪原开阔段"},
  {"ts":688,"mmss":"11:28","phase":"mid","file":"BV1Q3rhB6EPK_1128_mid.jpg","fact":"冰壁围合盆地","hint":"冰壁围合洼地"},
  {"ts":1253,"mmss":"20:53","phase":"finale","file":"BV1Q3rhB6EPK_2053_finale.jpg","fact":"木屋瓦顶贴纸落点","hint":"屋顶落点标记"}
 ]
},
{
 "bv":"BV13H1NzYEXF","map":"叛乱","up":"凌三丶_","src":"catalog","solo":"是",
 "obs":[
  {"ts":111,"mmss":"01:51","phase":"birth","file":"BV13H1NzYEXF_0151_birth.jpg","fact":"半开放广场，木柱顶棚","hint":"木柱顶棚半开放广场"},
  {"ts":415,"mmss":"06:55","phase":"mid","file":"BV13H1NzYEXF_0655_mid.jpg","fact":"两侧波纹铁皮墙狭长夹道","hint":"铁皮墙狭长夹道"},
  {"ts":756,"mmss":"12:36","phase":"finale","file":"BV13H1NzYEXF_1236_finale.jpg","fact":"红黄大厅，双圆柱，红地毯，木托盘坡道","hint":"大厅圆柱+坡道连接"}
 ]
},
{
 "bv":"BV14bG768EvR","map":"天梯2","up":"失--语","src":"catalog","solo":"是",
 "obs":[
  {"ts":330,"mmss":"05:30","phase":"birth","file":"BV14bG768EvR_0530_birth.jpg","fact":"高空雾中窄平台，外侧悬空","hint":"高空窄平台临边"},
  {"ts":1236,"mmss":"20:36","phase":"mid","file":"BV14bG768EvR_2036_mid.jpg","fact":"高层百叶窗走廊，左右墙夹道直线延伸","hint":"高层狭长走廊"},
  {"ts":2252,"mmss":"37:32","phase":"finale","file":"BV14bG768EvR_3732_finale.jpg","fact":"大瓷砖空厅，远端双开门","hint":"空厅远端门节点"}
 ]
},
{
 "bv":"BV1Et411L7cA","map":"故乡","up":"pc迷你猪","src":"catalog","solo":"是",
 "obs":[
  {"ts":206,"mmss":"03:26","phase":"birth","file":"BV1Et411L7cA_0326_birth.jpg","fact":"雾中高墙石巷夹缝，左上屋檐探出","hint":"高墙夹缝+雾"},
  {"ts":772,"mmss":"12:52","phase":"mid","file":"BV1Et411L7cA_1252_mid.jpg","fact":"黑暗废墟窄巷，木梁斜撑，拾取燃烧弹，远端门洞透光","hint":"暗巷拾取点+门洞光"},
  {"ts":1406,"mmss":"23:26","phase":"finale","file":"BV1Et411L7cA_2326_finale.jpg","fact":"高架工业平台栈道，远处烟柱为终点引导，右侧油罐车","hint":"烟柱终局锚点+车辆"}
 ]
},
{
 "bv":"BV12K41127Jy","map":"阴暗森林","up":"账号已注销","src":"catalog","solo":"是",
 "obs":[
  {"ts":330,"mmss":"05:30","phase":"birth","file":"BV12K41127Jy_0530_birth.jpg","fact":"手电圆形光斑照湿岩坡，周围全黑，坡上红布标记","hint":"黑暗岩坡+手电锥光"},
  {"ts":1238,"mmss":"20:38","phase":"mid","file":"BV12K41127Jy_2038_mid.jpg","fact":"混凝土地下长廊，字幕『Get to the elevator!即将发起攻击』电梯crescendo","hint":"地下长廊+电梯crescendo触发"},
  {"ts":2257,"mmss":"37:37","phase":"finale","file":"BV12K41127Jy_3737_finale.jpg","fact":"黑暗中手电俯照下方浅水洼凹地","hint":"高处俯瞰水洼"}
 ]
},
{
 "bv":"BV1qx411A79k","map":"17号城市","up":"账号已注销","src":"catalog","solo":"是",
 "obs":[
  {"ts":212,"mmss":"03:32","phase":"birth","file":"BV1qx411A79k_0332_birth.jpg","fact":"血墙房间手持药瓶，门洞内尸体堆积","hint":"室内医疗补给+尸体堆门"},
  {"ts":796,"mmss":"13:16","phase":"mid","file":"BV1qx411A79k_1316_mid.jpg","fact":"夜视废墟暗巷，绿色调","hint":"夜视暗段"},
  {"ts":1451,"mmss":"24:11","phase":"finale","file":"BV1qx411A79k_2411_finale.jpg","fact":"混凝土高层边缘，左侧网格地板平台悬空，靠墙角掩体","hint":"高楼平台边缘防守"}
 ]
},
{
 "bv":"BV1vw4m197a1","map":"2019(未来都市)","up":"彼岸乄花落","src":"catalog","solo":"是",
 "obs":[
  {"ts":105,"mmss":"01:45","phase":"birth","file":"BV1vw4m197a1_0145_birth.jpg","fact":"多层钢构架楼梯井/中庭，青绿金属护栏与斜梯交错","hint":"钢构楼梯井垂直结构"},
  {"ts":394,"mmss":"06:34","phase":"mid","file":"BV1vw4m197a1_0634_mid.jpg","fact":"手电光斑内空超市，成排空置货架、购物车，白瓷砖地","hint":"空超市货架通道"},
  {"ts":717,"mmss":"11:57","phase":"finale","file":"BV1vw4m197a1_1157_finale.jpg","fact":"现代商场电梯厅，一排电梯门，蓝色方柱，亮白瓷砖，刚杀Tank","hint":"电梯厅crescendo防守点"}
 ]
},
{
 "bv":"BV1ju4y1M7jb","map":"飞溅山之旅(童话乐园)","up":"鱼丸zi_","src":"catalog","solo":"是",
 "obs":[
  {"ts":349,"mmss":"05:49","phase":"birth","file":"BV1ju4y1M7jb_0549_birth.jpg","fact":"美式小镇主街，两侧两层临街商铺(冰淇淋招牌)，行道树，沥青街面向远收束","hint":"城镇主街商铺夹道"},
  {"ts":1308,"mmss":"21:48","phase":"mid","file":"BV1ju4y1M7jb_2148_mid.jpg","fact":"昏暗水泥楼梯间，尸群贴身堵在楼梯转角近战混战","hint":"楼梯间狭窄卡点"},
  {"ts":2384,"mmss":"39:44","phase":"finale","file":"BV1ju4y1M7jb_3944_finale.jpg","fact":"林间土路旁军绿悍马，『Bring gascan to vehicles』油桶搬运crescendo，车辆为终局载具","hint":"油桶搬运crescendo+车辆终点"}
 ]
},
{
 "bv":"BV1MWzCBPEv5","map":"死亡2号街","up":"pc萌新酱","src":"catalog","solo":"是",
 "obs":[
  {"ts":131,"mmss":"02:11","phase":"birth","file":"BV1MWzCBPEv5_0211_birth.jpg","fact":"茂密棕红树林/灌木丛内，视野被枝叶遮蔽，刚杀Boomer","hint":"密林遮挡起步"},
  {"ts":490,"mmss":"08:10","phase":"mid","file":"BV1MWzCBPEv5_0810_mid.jpg","fact":"土黄混凝土墙，墙上黄色手绘房子+十字指引涂鸦，小窗门洞内射击","hint":"墙绘指引+窗洞射击位"},
  {"ts":894,"mmss":"14:54","phase":"finale","file":"BV1MWzCBPEv5_1454_finale.jpg","fact":"大雾天仓库平顶/货箱屋顶，左侧货运集装箱长条排列，黄黑边线沿屋顶边缘，远景全雾","hint":"雾天屋顶平台+集装箱掩体"}
 ]
},
{
 "bv":"BV1HaCazXEpR","map":"玫瑰粉(童话彩虹)","up":"Diksava7","src":"catalog","solo":"是",
 "obs":[
  {"ts":136,"mmss":"02:16","phase":"birth","file":"BV1HaCazXEpR_0216_birth.jpg","fact":"粉绿棋盘格亲水栈道桥，两侧白护栏，海面，粉云小屋，尸群迎面","hint":"开放式栈桥+双侧护栏"},
  {"ts":508,"mmss":"08:28","phase":"mid","file":"BV1HaCazXEpR_0828_mid.jpg","fact":"白色带护栏架空栈道/廊桥，两侧栏杆夹道，下望粉色小屋院落","hint":"架空窄桥栏杆走廊"},
  {"ts":926,"mmss":"15:26","phase":"finale","file":"BV1HaCazXEpR_1526_finale.jpg","fact":"彩虹海边开阔绿地，两侧台阶下沉平台，对称小屋沿中轴排列","hint":"开放终局草坪+中轴对称"}
 ]
},
{
 "bv":"BV18TkHzKEQS","map":"极简主义(白盒几何)","up":"Diksava7","src":"catalog","solo":"是",
 "obs":[
  {"ts":142,"mmss":"02:22","phase":"birth","file":"BV18TkHzKEQS_0222_birth.jpg","fact":"粉白几何方块悬空于云海，白色立柱+粉顶构成通道","hint":"白盒块体通道"},
  {"ts":531,"mmss":"08:51","phase":"mid","file":"BV18TkHzKEQS_0851_mid.jpg","fact":"灰色瓷砖平台，红色长条坡道(滑梯式)连接上下层，多层错台","hint":"斜坡道连接层间错台"},
  {"ts":969,"mmss":"16:09","phase":"finale","file":"BV18TkHzKEQS_1609_finale.jpg","fact":"白墙夹缝尽头红色横条+天空出口，贴墙前行","hint":"夹缝窄道+顶部天光出口"}
 ]
},
{
 "bv":"BV1TAkfzeEKX","map":"津门末渡(天津)","up":"忍冬藤Z91","src":"catalog","solo":"否(团队片,仅取几何)",
 "obs":[
  {"ts":127,"mmss":"02:07","phase":"birth","file":"BV1TAkfzeEKX_0207_birth.jpg","fact":"中式多层木构/红砖街巷，『紧急疏散RIVERSIDE EVACUATION』橙色指示牌+箭头，『快进入安全室』，沙包","hint":"疏散指示牌+安全室引导"},
  {"ts":477,"mmss":"07:57","phase":"mid","file":"BV1TAkfzeEKX_0757_mid.jpg","fact":"红白砖墙夹出极窄夹缝(仅容一人侧身)，头顶一线天","hint":"单人侧身窄缝通道"},
  {"ts":870,"mmss":"14:30","phase":"finale","file":"BV1TAkfzeEKX_1430_finale.jpg","fact":"夜天津码头步道，右侧巨大摩天轮白色钢架作地标，左砖墙，远处高层居民楼，枯树","hint":"摩天轮巨型地标终局"}
 ]
},
{
 "bv":"BV1pRytzLE2G","map":"海啸城市5：逆潮","up":"忍冬藤Z91","src":"catalog","solo":"否(团队片,仅取几何)",
 "obs":[
  {"ts":386,"mmss":"06:26","phase":"birth","file":"BV1pRytzLE2G_0626_birth.jpg","fact":"昏暗破碎高楼室内，对话『关上灯』，Witch呻吟，需黑灯避让","hint":"黑灯室内+Witch避让"},
  {"ts":1447,"mmss":"24:07","phase":"mid","file":"BV1pRytzLE2G_2407_mid.jpg","fact":"现代办公楼大厅，方柱+门洞通道，收集任务『2/8』计数，黑白拼花地","hint":"柱廊门洞+收集计数crescendo"},
  {"ts":2637,"mmss":"43:57","phase":"finale","file":"BV1pRytzLE2G_4357_finale.jpg","fact":"夜城市街面，方柱列，收集『0/4』，车辆残骸","hint":"终局多目标收集crescendo"}
 ]
},
{
 "bv":"BV1ot421T7mn","map":"Culling of Azeroth(魔兽风RPG)","up":"野鹤穿竹林_","src":"catalog","solo":"否(团队挑战,仅取几何)",
 "obs":[
  {"ts":354,"mmss":"05:54","phase":"birth","file":"BV1ot421T7mn_0554_birth.jpg","fact":"夜间林地广场，Tank冲锋贴身，计时挑战模式，开阔空地接战","hint":"开阔空地+Tank战"},
  {"ts":1327,"mmss":"22:07","phase":"mid","file":"BV1ot421T7mn_2207_mid.jpg","fact":"巨柱/树干夹出木栈道门廊，远端尖顶木屋，夜间松林","hint":"巨柱夹道栈道"},
  {"ts":2419,"mmss":"40:19","phase":"finale","file":"BV1ot421T7mn_4019_finale.jpg","fact":"夜河岸边木栈道，两侧异形弯枝悬挂蓝灯笼照明，远端主建筑","hint":"灯笼照明引导+河岸栈道终局"}
 ]
},
{
 "bv":"BV1Zz421Q7iU","map":"Baka 2(二次元娱乐)","up":"AYin゛","src":"catalog","solo":"是(娱乐图,仅取结构)",
 "obs":[
  {"ts":135,"mmss":"02:15","phase":"birth","file":"BV1Zz421Q7iU_0215_birth.jpg","fact":"水边木吧台，吧台后一排Q版模型装饰，深蓝水面","hint":"吧台家具围合小室"},
  {"ts":505,"mmss":"08:25","phase":"mid","file":"BV1Zz421Q7iU_0825_mid.jpg","fact":"厂房内绿色大型机箱/管道遮挡物，黑色高架栏杆走道","hint":"大型设备掩体+高架走道"},
  {"ts":920,"mmss":"15:20","phase":"finale","file":"BV1Zz421Q7iU_1520_finale.jpg","fact":"木板墙办公室，长桌靠墙，黑影，昏暗","hint":"室内办公间"}
 ]
},
{
 "bv":"BV1D74CeeEz7","map":"作兴(新砚州,国风)","up":"作兴叫做喜欢","src":"catalog","solo":"否(团队片,仅取几何)",
 "obs":[
  {"ts":365,"mmss":"06:05","phase":"birth","file":"BV1D74CeeEz7_0605_birth.jpg","fact":"夜雾江边公路，路灯锥形光柱，废弃红车，右侧临江护栏，枯树","hint":"夜路路灯点光+临江护栏"},
  {"ts":1368,"mmss":"22:48","phase":"mid","file":"BV1D74CeeEz7_2248_mid.jpg","fact":"雾中开阔水面广场，尽头中式红柱廊桥/牌坊挂红灯笼，石栏杆环绕","hint":"中式廊桥地标+水面开敞"},
  {"ts":2492,"mmss":"41:32","phase":"finale","file":"BV1D74CeeEz7_4132_finale.jpg","fact":"土黄粗糙岩壁夹道，木栈道/台阶向上延伸，壁灯照明，Spitter酸液","hint":"岩壁夹道+上行栈道"}
 ]
}
]

# 写 jsonl
count = 0
with open(OUT, "w", encoding="utf-8") as f:
    for r in ROWS:
        # 校验帧文件落盘存在
        for o in r["obs"]:
            fp = os.path.join(ROOT, r"reports\r515_frame_shots", o["file"])
            o["frame_exists"] = os.path.exists(fp)
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
        count += 1

# 统计
n_frames = sum(len(r["obs"]) for r in ROWS)
missing = [o["file"] for r in ROWS for o in r["obs"] if not o["frame_exists"]]
print(f"写出观察条目 {count} 条；含时间戳画面 {n_frames} 个；缺帧 {len(missing)}")
for m in missing:
    print("缺帧:", m)
