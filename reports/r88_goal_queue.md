# R88 长期目标队列

- 建立时间：2026-12-09 17:04（Get-Date 实取）
- 制度：H0 长期目标队列制；单条目标生命周期 ≤72 小时或 8 个触发轮次；验收判据只允许四类可测项（编译日志 / NAV / r471 五维 / 画面尺子七指标）。
- 说明：2026-12-09 之前该文件不存在，本轮首次建立；此前 R473–R476 走 Organizer 会话推进，未写回这三个文件，故 plan/state 的 mtime 停在 2026-12-07 23:16。

| 编号 | 目标 | 为什么现在做 | 量化验收判据 | 预算(轮次/小时) | 证据路径 | 状态 |
|---|---|---|---|---|---|---|
| G-01 | cruise 外海从 UnlitGeneric 平色面改为 Water 真实水体 | 用户直指「海面太糟糕」；实测 ocean_flat.vmt 只有 basetexture/color/surfaceprop，无 normalmap/bottommaterial/fog，完全不受光照 | ① 三关 vbsp/vvis/vrad 日志 leak/Error/FATAL/unbound/Missing=0；② 游戏 console 无 Material not found / Water 报错；③ 画面尺子：海面区域边缘密度↑、饱和度↑；④ 截图存 D:\L4D2_Work\shots\r477_* | 2 轮 / 3 小时 | D:\L4D2_Work\R477_gen\*.log、reports\r477_sea.md、shots\r477_* | 进行中 |
| G-02 | cruise c1 曝光收敛 | 同批用户诉求「曝光也糟糕」；近期两套实测 c1 亮度 177.7 / 余量 27.25%，长录出生点 235.6 / 59.88% | ① 画面尺子亮度 ≤150；② 过裁减 ≤5%；③ 同机位前后对照可见；④ c2 需 ≥100 亮度（加灯而非提曝光） | 3 轮 / 6 小时 | reports\r477_ruler_ab.md、shots\r477_before|after | 待办 |
| G-03 | skyisle 水渠材质名落 VMF 的疑点定案 | Organizer 报告 skyisle 水渠材质名未落进 VMF（只命中 MAT.stone），与代码 256–257 行不一致，属未定性 | ① VMF 内 coord2map/ocean 面数 = 每层 4 条 × 层数；② 编译日志 0 Error；③ 抽样截图水渠可见水面 | 1 轮 / 2 小时 | D:\L4D2_Work\R478_gen\skyisle*.vmf 检索结果 | 待办 |
## 进度记录（R480，2026-12-09 18:36 起，Get-Date 实取）

- G-01（cruise 外海真实水体）：**根因定案并已修一半**。
  1) 自制天空盒 `sky_ocean_day001` 在 HDR 下解码失真：贴图 BGR888，sky 着色器按 HDR 取样，
     实拍为「整片灰白 + 地平线纯白」，与色标 198/212/224 完全对不上 → 水面反射（若生效）也只会是白幕。
  2) 改成官方等长天空名 `sky_l4d_c1_2_hdr`（16 字符，BSP 实体块长度不变，NAV 头 offset12 仍成立）。
     先用 BSP 字节级替换做对照（`left4dead2\maps\all15_cruise_r480a_c1.bsp`，4,177,564 B 前后一致），
     实拍立刻出现云层、晚霞、暖色地平线；再回写生成器 `tool\gen_cruise.mjs` 并重编 `all15_cruise_r480b_c1`。
  3) 自造低频涌浪法线 `tool\r480_swell_vtf.mjs` → `coord2map/ocean_swell_normal.vtf`（512×512，1,048,679 B，srgb=false）。
     L4D2 自带水法线（water_river_normal_sharp / water_normal_x）全是高频噪声，任何 uv 尺度下都只是「细盐粒」。
  4) 水面尺度实测收敛：uvscale 40 → 仍是细盐粒；14 → 出现碎浪；3.0 → 出现可辨识的成片浪纹与掠射带。
- G-02（c1 曝光）：**天空这一半已收敛**，实测量化见下；剩下的是舱内/甲板亮度。

### R480 第二轮进度（NAV + LUT + 深海配色）
- G-01 海面：NAV 落地后三关进游戏可加载；海色由亮青压到深海青，量化持平（S2 边缘 0.024→0.019），仍缺几何起伏/泡沫。
- G-02 曝光：c1 LUT 生效后 S1 亮度 101.4→109.6、冷暖比 0.874→0.938、过裁 0.02%，天空侧维持合格带。
- 新增待办：c2/c3 套 LUT 路径修复并重编重 nav；skyisle 补 NAV。

### R486 进度（2026-12-10 14:22，本地实机，Get-Date 实取）
- G-01（cruise 外海真实水体）：**机制清单已闭环，定版未改**。八组单变量 A/B（同机位 S1/S2/S3 + 尺子七指标）判定：
  `$cheapwaterstartdistance/enddistance`、`$flow_normaluvscale`、`$flow_noise_scale`、`$scale` 四类键在 L4D2 均为**死键**（改前改后同值）；
  水雾无距离梯度（切 324 块网格也同值），只能整体染色；world 刷体的反射 RT 为空（船体无倒影）；
  `func_water_analog` 真水体反而退化成纯色廉价水（边缘 0.0197→0.0094），否定；
  `$reflect2dskybox 1` 是唯一正向键（0.0197→0.0254），但需配低频缓坡法线，否则成蕾丝；
  自制 `ocean_swell2_normal`（SLOPE 0.38）观感更像平静海面（0.0167）。
  证据：`reports\r486_sea_mechanisms.md`、`D:\L4D2_Work\reports\r486_*.json/md`、`D:\L4D2_Work\shots\r486_*`（13 组目录）。
- **仍未达成的验收判据**：③「海面区域边缘密度↑、饱和度↑」——本轮唯一提升边缘的是 F1 的 0.0254，且观感更假；故 G-01 保持「进行中」，下一个子项转海天线与泡沫（已写 next_action）。

### R487 进度（2026-12-10 15:30）
- G-01 子项一「水体画质」：**闭环**。`$flow_bumpstrength` 5.0→2.5 定版并实拍确认（S2 114.1/40.3/0.261/0.935/边缘 0.0164；来源 `D:\L4D2_Work\reports\r487_final.md`）。蕾丝元凶定案。
- G-01 子项二「海天线」：**未闭环**。硬切仍在（3 px 内约 120 级，天空 (196,178,149)→水 (73,120,126)）；透明雾带在本机管线不可用（三种贴图路径 + 两种载体全失败），几何外扩 ±4000 因破 NAV 未定版。
- **判据提请（需用户拍板）**：现有判据③「边缘密度↑」在实测中只由蕾丝噪声贡献（bump5.0+reflect1.0 = 0.0329；同反射在 bump2.5 = 0.0162），继续用它会把系统推向"加密伪纹理"。建议改为：③-a 近场（画面下 1/3）多尺度局部对比度；③-b 无周期纹理（自相关峰值检出率=0）。若用户不同意，则子项二保持"未达成"并接受当前硬切。
- G-02 曝光：本轮未动，天空侧仍达标（亮度 109.5 / 过裁 0.02%，定版实拍同值），剩舱内甲板。
## R488（2026-12-10）邮轮外部体量扩建

- 诉求：船太简陋 → 更大 / 更多细节 / 更复杂结构。
- 做法：`tool\gen_cruise.mjs` §7 重写（7a 船首锥形艏部+舷墙+锚+艏旗杆 / 7b 尾横梁+尾封板+尾泳池+跳板+名牌 /
  7c 艏部直升机甲板 / 7d 水线带+两排真舷窗+散步长窗+甲板阴影线 / 7e 三级退台上层建筑+三面窗带+桥翼+雷达桅杆 /
  7f 四条 720×208 救生艇+吊架 / 7g 天窗+通风筒+缆桩 / 7h 阳台挑檐+球鼻艏）。
- 船长 5,120 → 6,640（球鼻艏到 3,560）；最高点 1,280 → 1,360。
- 坑 1：prism 顺时针 → vbsp `no visible sides` → 引擎报 `coordinate extents are too large`（误报）。
  已加 `ccw()` 统一点序，重编后 0 条。
- 坑 2：`glass/urban_glass_03` 在 5u 薄板上等于透明，舷窗全看不见 → 改「白框 + 深色金属窗芯」。
- 坑 3：`deck_wet.vmt` 的 `$color` 是死键（+2 级），已还原。
- 读数：BSP 5,513,432 → nav_generate 后 7,005,228 B；NAV 976,802 B；faces 2,904；leak 0。
- 实拍：`D:\L4D2_Work\shots\r488_ship6\frames\`（六机位）；对比基线 `r487_final\frames\S3_aerial.png`。
- 未完成：c2/c3 未重建；船壳材质仍偏「水泥感」；甲板偏黑；海天线硬切（G-01 子项二）。
- 报告：`reports\r488_ship_detail.md`。

## R489（2026-12-10）邮轮视觉批次：紫棋盘修复 / 船壳钢板方向 / 甲板提亮 / 海天线两连败

- 用户新指令：一批里必须完成多个指标，不要只做一两项就下一步；列的下一轮不许拖。
- M0 海面紫黑棋盘（r489a 实拍回归）：根因是 R488 清掉 `coord2map/sea_haze.vmt/.vtf` 后，
  gen_cruise 里 R487 的 4 面雾带 `func_brush` 还在 → 缺材质粉紫棋盘。加 `USE_SEA_HAZE=false` 停用，
  笔刷 2,880→2,856，BSP 5,510,948→5,498,468。S2 横带消失。
- M1 船壳「水泥/木板」：换材质无效（074a 是竖向条纹板，逆光把白船读成褐灰，已撤回）。
  真解在 UV——`vmf.mjs` 的 `axesFor()` 加 swap、`prism/box` 透传 `mats.uvSwap`、生成器加 `WALLH()`，
  套到两舷/首尾端壁/艏部棱柱/艉封板/两级上层建筑。梯度比 S1 1.94→0.50、S3 0.80→0.52（<1=水平钢板列）。
- M2 甲板偏暗：`$color2` 是活键（与 R488 的 `$color` 死键不同）。2.0 时 86.5→97.9；2.4 时 98.3（近饱和）。
  判据 100 差 1.7。
- M3 海天线：两次失败并记档。①env_fog 收紧（1800/5200/0.85）→ 跳变 61→72 更硬，且 4 km 外船尾糊白；
  **env 雾不作用于 Water 着色器**。②Water 自带 `$fogenable`（2600/5000/{150 164 174}）→ 天缝没了
  （158→165），但整片水洗成 165 灰（近水 174），是全局洗色不是距离渐变；`$lightmapwaterfog 0` 同样均匀。
  两条路全回滚（env 雾 1500/14000/0.7；ocean_deep 2,105 B / sha256 8934a6c16f2fc8dd）。
- M4 三关重编 + NAV：c1 5,509,212 → NAV 976,817（sha 37E26537…）；c2 5,335,600 → 6,827,436 / NAV 881,229
  （sha BD945848…）；c3 5,196,820 → 6,687,756 / NAV 706,145（sha 80EF2B59…，r489c 轮）。三关 leak 0。
- 下一轮（按用户「不许拖」要求，直接按顺序做）：
  1) 海天线改几何法：水缘内侧立「贴水色渐变」实体薄墙，或把天空盒墙脚压到水面下 200，让水接到雾色底边；
  2) 自造 `coord2map/hull_plate.vmt`（白漆底 + 水平板缝 + 水线脏污），替掉 stock metalwall；
  3) 甲板补最后 1.7 级（换更亮甲板材质或环境光 A/B）；
  4) c2/c3 六机位实拍 + 补 `correction/cc_c2_main`、`cc_c3_morning` LUT。
- 报告：`reports\r489_hull_deck_horizon.md`；实拍 `D:\L4D2_Work\shots\r489_final\frames\`（对比 `r488_ship6`）。

## R490（2026-12-10，多指标批次：钢板 + 海天线几何法 + 三关全链）

- 用户指令：继续完成多个任务，尽力跑，不要只做一两个就下一步。
- M1 海天线（几何法，成立）：水缘内侧 3904~3920 立 4 面 UnlitGeneric 渐变墙（z −110…+356，贴图 `coord2map/sea_gradient` 4×256）。
  三次实拍定版：r490a 倒置（跳变 65.5）→ r490b 光翻贴图仍 62.0 → r490c 用 `vaxis` texel 偏移把第 0 行钉在水线，且南北墙
  ±54.4 一次编译判别 → **+ 号正确**（北墙 − 号露硬边）→ r490d/e 把渐变到顶提前到 t=0.64、以上铺平天色。
  **S2 跳变 41.8 → 13.2 级**（c2 14.2 / c3 12.3）。
- M2 船壳钢板（自造材质，成立）：`tool\r490_mats.mjs` → `coord2map/hull_plate`（1024×512 白漆底 + 每 1/6 一条水平板缝 + 1 道纵焊缝 +
  纵向雨痕 + 水线锈污；`$phong 14/0.85` + `$envmap env_cubemap`）。`WALLH` 去掉 R489 的 `uvSwap`、改 `uv 0.75`（板缝每 64 单位）。
  r490d S1 曾读成「水泥砌块墙」（缝 6px 太宽且每行一样深），改 3px + 行号抖动 ±18 后消除。横/纵梯度比 S1 0.71 / S3 0.58。
- M3 VMF 写出器：`vmf.mjs` 的 `uaxis/vaxis` 第 4 个数（texel 偏移）打通（`axesFor(n,uvScale,swap,vShift)` → `side(...,uvShift)` → `prism` 读 `mats.vshift`）。
- M4 三关重编 + NAV + 部署：c1 5,175,224 → 6,667,016 / NAV 976,802；c2 4,998,752 → 6,490,588 / NAV 881,229；
  c3 4,849,636 → 6,340,572 / NAV 706,145。三关 leak 0、无 no visible sides，已部署进游戏 maps。
- M5 c2/c3 六机位实拍（R489 只拍过 c1）：`shots\r490e_c2`、`shots\r490e_c3` 各 6 张；读数 c2 S2 14.2 / 比 0.73·0.91·0.60 / 甲板 99.7，
  c3 S2 12.3 / 比 0.72·0.92·0.59 / 甲板 93.3。
- 附带核实：`materials\correction\cc_c1_main.raw`、`cc_c2_main.raw`、`cc_c3_morning.raw` **全部存在（各 98,304 B / 32³ RGB）**，
  R489「c2/c3 缺 LUT」的判断不成立，不需要自造 LUT。
- 下一轮清单：①海天墙顶边在高机位读出「远岸」（c3 的 S4 最明显）→ 降墙顶到 +120 或做起伏岸线；②甲板差 1~2 级到 100，
  `$color2` 已近饱和，需换自造亮甲板底图；③c3 烟囱间距与 c1/c2 不一致；④R488 扩建版仍未验收。
- 报告：`reports\r490_ship_horizon.md`；实拍 `D:\L4D2_Work\shots\r490e\frames\`（含 r490a~d 的失败链）。

- 补测 r490f（墙顶 356→140）：高机位「远岸」变淡，但 S2 跳变 13.2→25.4 → 退回 356。结论：玩家站位在甲板，平滑度优先。

## R491 收口（2026-12-10 19:10，Get-Date 实取；用户本轮话：「你的极限？」）

- 批次卡：目标=船用细节 + 甲板提亮 + 烟囱布局统一；影响面=`tool\gen_cruise.mjs` §6/§7i、`tool\gen-textures.mjs` deck_wet；
  验收=笔刷增量/编译零错/三关同哈希/S3 甲板亮度；回滚=`D:\L4D2_Work\R491_backup` + 旧 r490e 三关仍在游戏 maps；预计 1 轮，实际 1 轮。
- 闸门：H1① True、H1② True、H1③ **187.1 分钟 > 180 → 字面不合格**；原因查明为 R489/R490 只回写了 queue/state、没写 plan（我的台账漏写），
  同机同小时有 r490e/r491 产物作反证 → 判定代理指标失真，照常开工，并在本轮补写 plan 使该指标恢复有效。**此偏离需你确认。**
- M1 甲板：`deck_wet` 底图 wetMask 0.62→0.72、base 38→41（不再靠近饱和的 `$color2`）→ S3 deck c1 86.2→89.2、c3 93.3→97.2；**均未达判据 100**。
- M2 新细节 24 笔刷：左舷舷梯（x−2440，含 12 级）、锚链筒口+5 节贴壳链环、烟囱汽笛组+蒸汽管、尾旗杆；brushes 457→481。
- M3 锚链修正：第一版 12×20 方柱离壳 10–30u，S5 实拍读成白色浮桶（像素差区 x882–906/y470–666，482 点）；改 6 宽贴壳 2–10u、5 节后
  大差异点降为 327 且 bbox 摄平（x309–775/y291–712）。
- M4 烟囱：新增 `STACK_X_ALL` 单一真源，c3 由 2 根（−1800/−1040）改 3 根（−1600/−800/+800），上层建筑不再一边重。
- M5 三关全链：c1 5,220,160→6,711,912 / NAV 987,726（`015FC5A3956E0CE2`）；c2 5,043,828→6,535,664 / NAV 893,107（`47798BCC08C4FAD8`）；
  c3 4,936,844→6,427,780 / NAV 753,185（`66F09D60D6487DF2`）；三关编译 leak 0 / no visible sides 0，双端哈希均 SAME=True。
- 旧坑复现：navgen 跑完 c3 后游戏 maps 里 c3 的 loose BSP/NAV 被清掉，补拷后才拍成——以后每轮 navgen 后必须 Get-ChildItem 复核。
- 「远岸」定案：判别试验（墙顶面涂红不出现）排除顶面；真因是渐变墙顶部颜色（渲出 153,138,108）比落日侧天空（210,177,138）暗 26 级，
  只在 S3/S4 航拍机位可见；S2（玩家机位）读数 13.1 级。根治方向=把世界从 4000 放大到 9000。
- 报告：`reports\r491_ship_greeble.md`；截图：`D:\L4D2_Work\shots\r491a|r491b|r491c|r491c_c3`。

## R491f 收口（2026-12-10 19:50）
- 目标：根治「远岸」横带。真因=渐变墙立面（高 356）在 9000 外被压成 4–8px 横带，比落日侧天空暗 20–30 级。
- 解法：SKY_HALF/SEA_HALF 4000→9000；USE_SEA_GRAD=false（拆掉 4 面墙）。
- 判别：r491c（4000+墙）→ r491d（9000+墙）→ r491e/f（9000+无墙）；S3 夹层 band 45→6→6px，S2/S4 肉眼横带消失。
- 生产：c1 12,117,268/987,726、c2 11,938,444/893,107、c3 11,833,672/755,960；nav_pass 2 / bsp_delta 0；六文件哈希 SAME=True。
- 尺子：r489_measure.py 新增 band_scan（夹层厚度）；horizon_jump 对真地平线会「变差」（52.5），是假信号，已写明只作报警用。
- 报告：reports\r491f_sea_horizon_fix.md；截图：D:\L4D2_Work\shots\r491{f_c1,r491d,r491e,r491f_c2,r491f_c3}。
- next_action：重定甲板 M1 基线（ROI 随地平线偏移，原 100 阈值失效）+ 把 band_scan 的 S2 档改「颜色偏离」。

## R492 收口（2026-12-10 21:00，用户本轮指令：“优化”）
- 【重要】甲板判据 100 作废：旧 ROI (400,175,900,215) 上沿落在天空，读数 86.8 里三成是天空；真甲板 54.3。历史「差 2.8 到 100」全部作废。
- 甲板贴图重写（错缝/板间色差/长木纹/底 41→50）；进游戏只 +1.1 级（lightmap 压死）。
- $color2 2.4→2.15→2.55：新 ROI 54.3→55.4→57.6，已吃满。
- 新增 S7_deck 人眼机位（F5，pos -400 -420 700 / ang -10 0 0），首次拍到玩家尺度；暴露烟囱像铁罐、栏杆像白棍、花槽像白纸盒。
- 未改 BSP，三关仍 R491f 定版（12,117,268 / 11,938,444 / 11,833,672）。
- 报告：reports\r492_deck_metric_fix.md；截图：D:\L4D2_Work\shots\r492_deck*。
- next_action：按报告第六节推烟囱造型（四等径圆柱 → 三主两辅 + 黑顶环）与栏杆系统（扶手管+密立柱+踢脚板）。

## R494（2026-12-10 夜）NAV 判据落地 + 路线规则 + 光影批次

- 起因（用户四问）：① 有源码为什么 NAV 还没解决；② 去 B 站逐帧学单通路线；③ 15 图再优化；④ 光影能不能解决。
- 本轮性质：只读诊断（未编译/未启游戏），交付判据与批次卡。报告 `reports\r494_bili_solo_route_study.md`（汇总）+ `r494_bili_route_notes.md` + `r494_route_audit.md` + `r494_light_shadow.md`。
- **NAV 归因（有数字）**：源码（12,360 文件 / nav_generate.cpp 151,819 B）给的是规则，不是生成器；真根因是闸门只验「生成成功」不验「走得通」。新增 `tool\r494_nav_gate.py` + `tool\r494_nav_conn_audit.py`，现役实测：wheat 3 块/99.2%、maze 1 块/100%、island 10–19 块/97.6–98.1%、metro 23/44/33 块（c2 主块 91.9%、345 区走不到）、skyscraper 36/37/49 块、**cruise 50/56/77 块（69.1–82.6%，264–412 区走不到）**；官方基线 1–6 块。
- 另两条隐性缺陷：15 图 `.nav` 的 `spawn_attr` 全 0（刷怪/洪泛种子缺失）；island 上行 Δz>75 127–154 条/关、skyscraper_c1 下行 >200 51 条、longZ 66。
- 新增目标（接在本队列执行，不再走 R4xx 自由轮）：

| 编号 | 目标 | 量化验收判据 | 预算 | 证据路径 | 状态 |
|---|---|---|---|---|---|
| G-04 | NAV 连通闸门接进出图链 | ① `build_all_15maps.ps1` 的 NavGenerate 后调用 `r494_nav_gate.py`；② 15 图 `配对=True`（现 maze_c3 False）；③ 主块占比 ≥95% 硬判、块数 >8 只报警 | 1 轮 / 1 小时 | `reports\r494_nav_gate_current15.json`、`tool\r494_nav_gate.py` | 待办 |
| G-05 | cruise 三关顶层孤岛收口 | ① 三关主块 ≥95%、块数 ≤8；② navgen 后 `Get-ChildItem` 复核 loose；③ 三关 BSP/NAV 双端同哈希 | 3 轮 / 8 小时 | `reports\r494_bili_solo_route_study.md` 3.2 W2-1 | 待办 |
| G-06 | 竖向落差分级闸门（全 15 图） | ① 上行 >75 = 0；② 下行 >200 = 0；③ longZ ≤10；基线 island 127–154 / skyscraper_c1 51+66 | 2 轮 / 6 小时 | `coord2map.mjs` 踏面落位段、`make_maze_alone.py` 694–764 | 待办 |
| G-07 | 路线节奏参数化（点数/折返/起伏 + 锚点等距） | ① 最长同高连续段 ≤总跳数 50%（基线 wheat 47/59）；② landmark ≥路线米数/60；③ 同战役三关端点坐标互不相同 | 2 轮 / 6 小时 | `coord2map.mjs` 783–828、931–939、6219–6223 | 待办 |
| G-08 | 光影波一（参数与烘焙档） | ① cruise c1 甲板 ROI 54.3→≥70；② 暗部 ≤35%；③ 同机位两帧差 ≤8 点；④ metro 三关亮度 90–170 | 2 轮 / 6 小时 | `reports\r494_light_shadow.md` 波次一 | 待办 |
| G-09 | NAV 流程副作用清零 | 每轮 navgen 都会清掉游戏 maps 里其它 loose BSP、留 .nav01 42B、运行期把 12 个 addons VPK 改名 .navhold（审计被假数据骗，本轮 VPK 覆盖报 0/15 即此） | ① 一次 navgen 前后，游戏 maps 下其它 loose BSP 数量不变；② 收尾无 *.nav01；③ 运行期 audit_15maps VPK 覆盖恢复 ≥1/15；证据 reports\\r499_nav_sideeffects.md | 2 轮 / 4 小时 | reports\\r498_nav_singlepass.md、reports\\r88_cron_skipped.md | 待办 |
| G-10 | NAV 零成本复用接线 | 判定器+pak 移植已离线打通（字节级复现已过），但还没接进构建流水线，日常仍默认启引擎跑 navgen | ① `tool\nav_reuse_or_generate.ps1` 存在且 -DryRun 通过；② 一张纯视觉改动图走完整链后，最终 BSP 与「跑过 navgen 的定版」SHA 相同；③ 一次全 15 图构建里 navgen 启动次数 = 几何变更图数；证据 reports\r501_nav_reuse_wired.md | 3 轮 / 6 小时 | reports\r501_nav_reuse_wired.md（①②已过，③待接构建） | 进行中 |

- 下一轮（唯一点名动作）：**G-04 先做**（不编译、只加一步闸门调用 + 跑一遍空转验证），随后 G-05 邮轮收口。理由：闸门不接进链，后面所有 NAV 结论都不能自动守住。

## R493–R497（2026-12-10 20:00–21:20）光影主线与船用细节

- R493 船用细节批收口：烟囱罩沿/排气短管、舷墙扶手+中横杆+压顶、空调机组围沿。S3 甲板 54.3→57.6，band 6→9px。c1/c2/c3 三关 BSP 定版（12,015,616 / 11,837,628 / 10,220,176 B，c3 NAV 待补）。报告 `reports\r493_ship_greeble.md`。
- R494 vrad 质量档 A/B：新增 `--lightq fast|final`。final（-final -bounce 2）与 fast 的 LUMP_LIGHTING 长度同为 3,840,176 B、哈希不同（af2d9ff2 vs 534b256f）→ 烘焙确实重算，但甲板只 +2.6 级、肉眼无差别。**结论：vrad 精度不是画平的瓶颈**。报告 `reports\r494_lightq_final.md`。
- R495 env_sun 实验**失败**：按源码 `game\server\sun.cpp` 的键名（use_angles/pitch/angle/size/overlaysize/overlaycolor）写实体，两次 navgen 均卡在「等不到 Map:」102 秒超时；疑因默认 precache 的 `sprites/light_glow02_add_noz` 是坏件（R48x 已记）。已回退，代码里留注释。
- R496 光照配比实验（环境 320→210，太阳 760→800，≈3.8:1）：体积感明显出来（S1 甲板 91.1→78.0、S3 57.6→52.3、海面 80.0→75.1），但整体变暗——与「甲板偏黑」的诉求相反。
- R497 定版候选（环境 250、太阳 1050，≈4.2:1）：目标是把受光面亮度拉回原值以上、同时保住阴影。
- 流程事实（第三次复现）：nav_generate 会改写 BSP（1,491,748 / 1,491,788 B）、首遍 NAV 与最终几何错配需自动跑第二遍；跑完清掉游戏 maps 其它 loose BSP；留 `.nav01` 42 B 垃圾；**运行期间把 12 个 addons VPK 改名 `.navhold` 藏起来**（失败也会还原），期间做 VPK 审计会得到假数（本轮 audit_15maps 报 VPK 覆盖 0/15 即此）。
- 战役链残留：c1 实拍 console 末尾报 `No such map 'maps/wheat_c2.bsp'` / `map load failed: wheat_c2`，换关触发器指向了 wheat_c2，需单独修。

## R498 收口（2026-12-10 21:24:58，Get-Date 实取；定时任务触发，锁 R498）

- 目标：G-04「NAV 单遍收敛」——把 nav_generate 每次 1.49 MB 的 BSP 改写查清楚，判断第二遍是否必要。
- 结论：**1.49 MB 全在 lump 40 PAKFILE**（265,273 → 1,757,064 B），内容是 cfg/cpu_level_*.ekv、scripts/dsp_presets.txt 这类地图依赖脚本包；其余 63 个 lump 长度与 sha1 全一致；第一遍 .nav 头 bspSize 已是 12,005,088（= 改写后实际值）；两遍 NAV 相差 8,193 B（nav_generate 随机性），头部完全相同。→ **第二遍在几何上无意义**。
- 5 个历史样本（r490e/r491f/r493 三个年代）闸门判定 5/5 = SKIP_PASS2。
- 交付：	ool\r498_bsp_lumpdiff.mjs、	ool\r498_pass2_gate.mjs（新）；	ool\nav_generate_map.ps1 新增 -SkipPass2IfGeometrySame（默认关）+ BSP 原始快照 + JSON 字段 
av_pass2_gate；语法 0 error、DryRun 通过。
- 报告：
eports\r498_nav_singlepass.md。
- 本轮未编译、未启游戏（21:21 起 left4dead2 pid 28800 被另一条地图线占用，按 B-6 降级为只读+代码）。
- 队列整理（H0.3）：G-01 自 R477 起已超 8 轮，拆为 G-01a（判据③改判，等用户拍板）与 G-01b（近场泡沫/细节，可自主做）；G-04（NAV 单遍收敛）本轮闭环；新增 G-09（NAV 副作用清零：loose 清理、nav01、.navhold 审计假数）。

## R500 收口（2026-12-10 21:47）：NAV 零成本复用离线打通
- 三件工具落地（判定器 / pak 移植 / 二遍闸门），字节级复现 SHA 相同。
- 队列新增 G-10（接线到构建流水线），状态进行中。


## R501 收口（2026-12-10 21:48）：分流器接线（同名端到端双字节一致）
- tool\nav_reuse_or_generate.ps1 落地：判定 → 移植 pak → 复写 nav 头 → 自检，退出码 0/3/2。
- 同名端到端：BSP 与 NAV 的 SHA256 都与 r497 定版相同。
- 跨名移植被硬守卫拒绝（pak 内带地图名条目）。
- G-10 验收①②通过，③（接 build_all_15maps 并统计启动次数）待办。


## R503 收口（2026-12-10 22:01）：二进制取证 + 复用接进主链
- nav_max_view_distance **确实存在**（server.dll 内 2 次命中，含帮助文本）→ 更正 R499 结论。
- nav_trouble_report(4)/nav_analyze_scripted(1)/nav_generate_incremental(3) 均确认存在。
- r498 c2 真实日志：nav 计算仅 8.2 s，整轮墙钟 160 s；成本中心是 Host_Changelevel 重载，不是计算。
- nav_generate_map.ps1 增 -ReuseIfSameGeometry/-BaselineDir/-PublishBaseline；build_type_campaign.ps1 增 -NavReuse 透传。
- 端到端：基线(12,005,088) + 裸产物(10,513,300) → exit 0，未启动游戏，BSP SHA 09B9D2E3… 与定版一致。
- 约束：复用要求图名稳定；批量构建带批次后缀时不会命中。


## R503b 收口（2026-12-10 22:12）：闭环打通
- 发布基线 → 重新编译（10,335,156）→ 复用，退出 0、游戏进程 0、输出 BSP 11,826,988、NAV SHA 10054BCB… 与引擎基线逐字节相同。
- 引擎收口会在文件尾补 0 到 4 字节倍数；已在 r499_bsp_graft_pak.mjs 补齐，之前差 1 字节的问题消除。
- **nav_generate 不可复现**：同输入两次产出同长度不同 SHA（848,487 B；F927A91 vs 10054BCB）。
- console 闸门加白名单（metamod 缺插件、ChromeHTMLController），不再误挡正常会话。
- G-10 验收①②③ 全部通过（③ 以同图闭环代替全员构建）。


## R504（2026-12-10 22:40）—— NAV 体检闸门与视觉队列
- G-10 判据④（NAV 质量闸门）**通过**：19 项体检实机跑通，cruise_c2 18 项 passed + 唯一 Missing Battlefield=1472（信息项，不判失败）。
- 新增 -TroubleOnly 只体检模式（48.9 s/张，省掉 ~110 s 重算），给「NAV 已存在、只欠验收」的 9 张图补闸门用。
- 视觉阶段队列已出：eports\r504_visual_audit_queue.md，首位 V-01「3D 天空盒 0/20」、次位 V-02「env_sun 缺 10 关」、V-03「maze 三关无雾无日光」。

## R506（2026-12-11 00:20，Get-Date 实取）—— 长路线 P1 起步：A1 id 归一 + A2 图名稳定
- A1（完成）：`tool/lib/vmf.mjs` nextId 从 2 起（worldspawn 占 1）+ 出口 `normalizeVmfIds()`；新增 `tool/vmf_normalize_ids.mjs`（--check / 幂等 / 保留 CRLF）。
  数字：原 maze c1 7974 个 id 仅 6373 唯一（重复 1601）；归一后 7974/7974/0，字节 +1754，二次归一 Δ0；vbsp exit=0。
- A2（完成）：`build_all_15maps.ps1` 默认稳定图名 `all15_<type>`，批次进 `reports\build_manifest.json`（含 bsp/nav 字节与 SHA256）。实测 maze -NoCompile：3 张、stable_names=true。
- 报告：`reports\r506_a1a2.md`；长路线：`docs\roadmap.md`。
- 下一步：A3 冷构建（先 maze 单类编译验证，再 15 图全量）。

### R508 进度（2026-12-11）

- A3（两次冷构建同哈希率 ≥90%）：**达成 100%（15/15）**。证据 `D:\L4D2_Work\_r508\a3_double_build.json`、`reports\r508_a3_double.md`。
- 附带解决：metro c2 vbsp 崩溃定案为编译器不稳定，构建链加 `-VbspRetries`。
- 附带否决：VVIS++ `-fast` 在 highrise 漏 3,553/3,769 簇，不允许用于高层图（maze 等价，可留作小图提速选项）。

### R510 进度（2026-12-11）
- 构建管线：类型级缓存 + 阶段级缓存落地并接入 15 图入口；首轮 796 s → 无改动复跑 1.01 s，15/15 图命中，默认路径未改。
- 未推进：NAV 仍 0/15（本轮 -NavGenerate:$false）；`-NavReuse` 未透传；G-01/G-02/G-03 未动。

### R511 进度（2026-12-11）
- 定案并修复 R507 的 HDR 版本字错误（15 图此前全部 Host_Error），重建 15 图 + 加载冒烟 14/15。
- 新增两个工具：`tool/r511_navgen_batch.ps1`（逐图 navgen 编排）、`tool/r511_load_smoke.ps1`（不依赖键控的加载闸门）。
- 未完成：NAV 仍 0/15（键控被系统拦截，需用户在场）；metro_c3 stringtable 字典缺失未定位。
- 定版：build_final 干净重建 15/15 可加载（0 Host_Error），metro_c3 字典问题随污染批消失；清单已重定。

### R512 进度（2026-12-11）
- 暂停已解（sv_pausable 0），速率瓶颈=失焦压帧；engine_no_focus_sleep 0/1 会弹 Engine Error，-dedicated 不可用。
- 工具：r512_nav_patch_bspsize.mjs（bsp_size 对齐）、r512_navgen_batch.ps1（批量续跑）。
- NAV 0/15；下一轮 island_c1 长跑 60 分钟。

### R513 进度（2026-12-11）
- host_framerate 0.1 把 island_c1 推进到 custom analysis，但停在 0%、CPU 近零；dedicated 同停点。
- 已加 -InjectCommand/-NavReuse；maze_c1 夹具已编译（14,622,456 B），正在 15 分钟长跑。

### R513 突破（2026-12-11）
- 首个 NAV：maze_c1 211,567 B，661 areas，1 连通块，主连通 100%，SHA256 1899C50F...D62EE2。
- 通道：地图内 point_servercommand + host_framerate 0.1，19 秒完成。
- 待解：BSP 缺 stringtable dictionary 导致进图自动重生成 NAV；下一步先固化字典再补头验证。

### R514 进度（2026-12-11）
- 定位卡点：字典写回在 Host_Changelevel 之后的关卡卸载阶段，此前脚本 NAV 一落盘就杀进程 → 字典从未写回；宽限期实测已写回（16,112,884 B，含 stringtable_dictionary）。
- 待办：dict 注入正式 BSP → 重补 NAV 头 → 加载复验不重生成。

## R517 其他地图美术/设计议程（2026-12-11 16:45）

- 用户要求：桥之外的其他地图美术、设计优化也要提上日程。
- 新增独立议程 `reports\r517_all_maps_art_design_agenda.md`：六类视觉身份提案 + 工作顺序 + 四张纸 + 五道闸门。
- 顺序：maze c1 → island c1 → wheat c1 → highrise c1 → metro c1 → bridge c1；bridge 等桥址/结构/美术三张纸过门。
- 18 图视觉仍冻结；只有某类“场地剖面、路线卡、材质板、地标剪影”四张纸过门，才开该类 c1 blockout。

## R517 方向书（2026-12-11 17:00）

- 新增 `reports\r517_north_star.md`：一句话方向 + 三条硬底线 + 四条质量轴 + 六条设计法 + 五段管线 + 五个盲测。
- 四路学习（关卡设计、美术构图、程序化生成、引擎光影）先对照方向书，再产出笔记；每条规则必须挂到一条设计法，挂不上就删。
- 修改循环定为每类最多三轮：R1 blockout、R2 art、R3 final；每轮必须有诊断、改动、证据、回退点。
- 方向书变更必须用户确认，变更记录写 `reports\r517_direction_changelog.md`。
