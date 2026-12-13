# r523 legJ_mat —— 首图材质/接缝离线补丁（缺陷单 D2 / P1）

基准：D:\L4D2_Work\_r517\rp5_takeover\r535_navhook.vmf（3,458,341 B，SHA256 84E95155…，只读未改）
产物目录：D:\L4D2_Work\_r523\legJ_mat\
- r523_c32_mat.vmf（3,314,504 B）
- r523_mat_audit.json（审计数据）
- tool\r523_mat_build.py（-In/-Out/--DryRun/--apply，全中文注释）

范围声明：只做面材质/UV 层（改 side 的 material 与 uaxis/vaxis、加 info_overlay），
未动几何、未动其它实体、零新增 solid；未启动 left4dead2，未跑 vbsp/vvis/vrad。

## 1. 材质实测来源（禁止编造，逐个核对）

换面/错缝/贴花材质全部在本地实测存在，两条来源：
- 官方 VPK：D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk（用工程自带 tool/lib/vpk.mjs extractFile 抽 vmt/vtf 核对）。
- 本地 loose 树：left4dead2/materials/coord2map/（vmt+vtf 双存在）。

错缝同族（concrete/brick，VPK 实测）：
- concrete/cinderwall02（基底砖面，VTF 512×512，VPK 头 @16 实测）
- concrete/cinderwall03b（同系砖面，带 envmap）
- concrete/concretewall007a（混凝土墙，带 detail）
- concrete/blend_concrete_01（混凝土过渡面）
- concrete/blend_sidewalk_01（人行道混凝土）
- concrete/concrete_ext_08（外墙混凝土）

手段A换面（loose coord2map，vmt+vtf 实测）：
- coord2map/rust_metal（锈，门框金属小块）
- coord2map/wheat_soil（泥，墙脚积泥）
- coord2map/deck_wet（水膜，低洼返潮）
- coord2map/farm_rut（车辙泥痕）
注：recipe 里的 coord2map/island_damp 仅有 vmt 无 vtf，本次弃用，未引用。

手段B贴花（VPK vmt 实测）：
- decals/decalstain006a、decalstain005a、decalstain014a、stain008、drainage_stain_03

## 2. 面级盘点（平面三角面积代理口径，splitlines 解析）

总面 10,058；可见面（剔 tools 裁剪面）7,959；实体 1,059；已有 info_overlay 0、infodecal 52。

单位换算：16u=1ft=12in，1in=1.3333u，1m≈52.49u。
平铺重复次数 = 面边长 × scale（沿轴跨越的整图砖数 nu/nv）；单块整图周期 = 1/scale（u 与 m）。

按总面积排序（可见面，前 12）：
- concrete/cinderwall02            2433面  91,148,808.8u²  nu=155064.3 nv=159411.2  中值scale0.25 整图周期4.0u/0.076m（缺陷主体：砖墙重复）
- concrete/blend_sidewalk_01       1120面  36,440,324.0u²  nu=120858.1 nv=85735.6   周期4.0u/0.076m
- concrete/concrete_floor_01        39面  25,724,927.7u²  nu=10970.0  nv=8689.9    周期4.0u/0.076m
- coord2map/facade_office_night    600面  24,552,936.0u²  nu=122328.0 nv=240480.0  scale1.0 周期1.0u
- coord2map/facade_brick_night     400面  16,677,408.0u²  nu=80224.0  nv=165360.0  scale1.0 周期1.0u
- concrete/blacktop_ext_01         320面  11,071,952.6u²  周期4.0u
- concrete/blacktop_ext_02         555面   8,999,984.4u²  周期4.0u
- coord2map/facade_concrete        628面   7,013,012.0u²  周期4.0u
- coord2map/facade_glass_night     160面   6,567,000.0u²  scale1.0
- nature/dirt_ext_01                40面   5,239,757.0u²
- glass/urban_glass_03             368面   5,173,216.0u²
- metal/metalwall003a              335面     924,123.4u²

最大面积面（平面三角代理，外围壳墙，非走廊内）：
- sid 8053 concrete_floor_01 Lu3699.1×Lv2790.2 面积5,160,670.2 质心(616,-465,1280)
- sid 8177 cinderwall02 Lu8334.1×Lv920.0 面积3,830,662.1 质心(-3959,1387,1117) 法向(-1,0,0)
- sid 8189 cinderwall02 Lu8334.1×Lv920.0 面积3,830,662.1 质心(4060,1387,1117)
- sid 8172 cinderwall02 Lu8322.0×Lv920.0 面积3,828,120.0 质心(-3858,1387,1317)
- sid 8184 cinderwall02 Lu8322.0×Lv920.0 面积3,828,120.0 质心(4161,1387,1317)
（8177/8189/8172/8184 为远景包围壳墙，本次不动；实拍可见的起点间墙见第3节处理清单。）

## 3. 修法

选面带：起点 info_player_start(2325,-538,1312) ↔ 检查点(-2578,-564,1277) 走廊，
x∈[-2700,2450]、|y+540|≤450、z∈[1100,1500]；大面阈值 Lu·Lv≥40000。

3.1 UV 整数砖对齐 + 相位错格（17 面）
- 锚点 scale 0.25（任务“砖墙先从 0.25 起”）；u 向整砖 T=128u、v 向 T=64u。
- n=round(L/T) 取整砖数；s=0.25·nT/L 把 scale 锚回 0.25 档（例：Lu=400 → n=3 → s=0.240000）。
- 换算依据：4in=5.333u=0.1016m；cinderwall02 整图 512²，基线 0.25 时整图周期4.0u=0.076m、texel 密度128 texel/u。
  （注：未逐像素数纹理内砖格，砖格内部数量未主张，只对整图周期与密度负责。）
- 按面 id 的 MD5 哈希给 offset 加 ±0.06 砖相位（phu/phv），让相邻面网格错开，破除整张对齐。

3.2 错缝拼接（8 面换同族，相邻不同材质）
按质心 x 排序，奇数位轮换调色板，基底 cinderwall02 留多数：
- sid755→blend_concrete_01；1857→cinderwall03b；1872→concretewall007a；1790→blend_concrete_01；
  1780→blend_sidewalk_01；1851→concrete_ext_08；1782→cinderwall03b；1843→concretewall007a。

3.3 手段A换面（6 面，零新资源）
- sid8474/8475/8476 → coord2map/rust_metal（检查点门框金属连接小块·锈）
- sid751 → coord2map/wheat_soil（起点墙脚积泥带·泥）
- sid1827 → coord2map/deck_wet（低洼返潮·水膜）
- sid1902 → coord2map/farm_rut（地面车辙泥痕）

3.4 手段B info_overlay 贴花（5 张，半透明叠加不换基底，均未过512上限）
- id12802 sid755  decals/decalstain006a 半宽44 墙面晕染 法向(-0.855,-0.518,0) 原点(2405.9,-472.0,1173.3)
- id12803 sid1845 decals/decalstain005a 半宽40 墙面晕染 法向(0.265,-0.964,0) 原点(2258.5,-762.0,1180.0)
- id12804 sid1850 decals/decalstain014a 半宽32 墙脚小块斑 法向(-0.265,0.964,0) 原点(2391.8,-725.4,1180.0)
- id12805 sid1851 decals/stain008 半宽38 墙面补污 法向(0,-1,0) 原点(2258.5,-688.7,1186.7)
- id12806 sid753  decals/drainage_stain_03 半宽36 墙顶下沿竖向雨痕 法向(1,0,0) 原点(2325.2,-605.4,1173.3)

被处理的17面清单（sid, Lu×Lv, 法向, 错缝）：
753 400×320 (1,0,0) 保持；755 470×320 (-.86,-.52,0) blend_concrete_01；759 242×320 (0,-1,0) 保持；
1780 400×192 (0,1,0) blend_sidewalk_01；1782 400×192 (0,-1,0) cinderwall03b；1788 400×192 (-1,0,0) 保持；
1790 400×192 (1,0,0) blend_concrete_01；1821 400×400 (0,0,1) 保持（水平屋面，随带对齐）；
1843 400×320 (0,1,0) concretewall007a；1845 414×340 (.27,-.96,0) 保持；1850 414×340 (-.27,.96,0) 保持；
1851 400×340 (0,-1,0) concrete_ext_08；1855 400×192 (0,1,0) 保持；1857 400×192 (0,-1,0) cinderwall03b；
1870 400×192 (-1,0,0) 保持；1872 400×192 (1,0,0) concretewall007a；1896 400×400 (0,0,1) 保持（水平屋面）。

## 4. 审计前后对比

改面总数：面级改写 17（UV重算）+ 错缝8（含在17内）+ 手段A换面6 = 实改 23 面；新增 info_overlay 5。
涉及材质：基底 cinderwall02；错缝同族5种；换面4种；贴花5种。

同solid同材质≥3面重复块（指标：大块面积/可见总面积）：
- 全图：前 1601块/208,974,567.6u²/83.9% → 后 1598块/208,296,703.6u²/83.6%（全图含远景壳墙，变动极小，符合“只改走廊”预期）。
- 走廊带：前 73块/5,108,752.6u²/38.4%（最大块6面/508,144u²）→ 后 71块/4,719,156.2u²/35.4%（最大块5面/508,144u²）。

材质面数变化：cinderwall02 2433→2425（8面挪入同族）；farm_rut 32→33；blend_sidewalk_01 1120→1121；
新增/迁移均在已实测材质内。

## 5. 闸门核验（独立复核，非脚本自报）

- 零新增 solid：1712 → 1712 ✓
- 实体增量=新增overlay数：1059 → 1064（+5）✓
- info_overlay 总数 5 ≤512 ✓
- 花括号配平：{15616 = }15616 ✓
- 每面仍显式带 uaxis/vaxis scale：缺0面 ✓
- 几何零改动：全部 sid 的 plane 逐字一致，差异0 ✓
- 非允许键（除 material/uaxis/vaxis）差异0 ✓
- 基线文件未改写（SHA256 一致）✓

## 6. 局限与未做

- 面积为平面三角代理口径（VMF 不存裁剪后多边形顶点），远景壳墙面积被高估；报告中已与走廊处理面分开列。
- 未逐像素数 cinderwall02 纹理内砖格数量；整数砖对齐按整图周期处理，砖格内部观感留待回图验证。
- 远景包围壳墙（8177等）与整图83.9%重复块未动，属本次范围外；如需全图去重另立目标。
- 未编译、未进游戏，接缝/贴图观感待下一阶段实机取景复核。
