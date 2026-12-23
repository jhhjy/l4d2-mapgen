# R619-M4 城市材质 M-P0 审计与地面材质升级报告

- 时间：2026-12-24 04:00–06:00（Asia/Shanghai）
- 依据：`reports/r617_refinement_plan_all_types.md` 的“城市 M-P0 逐张材质审计，按 R611 分级继续提升反照率层次与粗糙度”要求；用户要求“材质升级跨类型最高优先级、所有材质含地面都要优化升级扩展、美感要好”。
- 范围：城市地面家族 10 张反照率（广场 2 / 人行道 3 / 沥青 3 / 路缘 1 / 斑马线 1）与对应 8+1 张法线（广场 2 张首次补法线，其余 8 张重做）；不改几何、VMF、布局与光照。复验以 R613 最终 BSP/NAV 为基线，c1 工作副本做过一次 cubemap 重烘焙排查（几何与 NAV 尺寸不变，见第四节）。

## 一、审计发现（改前）

对城市核心 18 张 VTF 逐张解码 256px 预览并拼板目检（`_r619_city_mat\preview\sheet_city_textures.jpg`），同时用 srctools 读取尺寸/格式：

1. **分辨率达标但材质语义有硬缺口**：18 张城市关键材质均为 1024×1024，其中 59 张 coord2map 材质里 VTF 体积 4.19 MB 为 BGR888 未压缩，分辨率不是主要问题。
2. **广场两张（ground_plaza_city / _b）完全没有法线与高光**：VMT 只有 `$basetexture` + `$surfaceprop`，无 `$bumpmap`、无 `$phong`、无 `$envmap`；实拍 `s1_main_street`/`s2_hero_plaza`/`s8_lobby` 中广场大板呈单调灰米色平涂，棋盘网格呆板，夜景缺少湿石反光层次。
3. **人行道 a/b 是模糊斜向杂色拼块**：a 的 RGB std 高达 30.5–34.3，色块大且边界糊，像迷彩地毯；b std 35.8–40.4、花斑更重；c 虽有网格但 std 19–21 的云雾灰缺少细骨料；三者 VMT 均无 `$phong`。
4. **沥青 a/b/c 缺陷明显**：a 是“闪电”式高对比裂纹 + 漫散云；b 颗粒盐噪 std≈24–26，近看像磨砂噪点；c 大片土褐云裂，均缺少可信细骨料、修补块与轮迹油斑；VMT 只有 `$phongboost 0.05`，无克制湿夜反射。
5. **路缘/斑马线**：路缘 RGB std≈19–21 的大块云渍，缺少孔隙/扫帚纹；斑马线是粗盐噪白条、边缘硬切、反照率均值 152.7 偏白。
6. **立面组**（tower_clad / curtain_glass / facade_concrete / shopfront / metal_panel / frame_alu / roof / brick）已在 R565/R569/R611 完成 1024 HQ、BGR888 法线与 R611 高光收敛，本轮作基线保留；后续 M-P0 立面精修再按“R611 分级”推进。

## 二、升级实现（`tool/make_r619_city_ground.py`，全中文注释）

- 全部使用**周期 FFT 频谱噪声 + 周期图块坐标 + 周期差分法线**，保证 1024 贴图四方无缝；`normal_from_height` 输出 DirectX 切线法线（BGR888+`VTFFlags.NORMAL`+10 级 mip），复用 `hq_r565_to_vtf.write_vtf` 已验证写法。
- 关键做法：
  - 广场 A/B：4×4 大板，A 冷蓝灰花岗岩（[93,99,104]）、B 暖灰花岗岩（[105,109,113]），块间 ±5~6% 明度/冷暖微差，细矿物亮暗点、扫帚直纹、潮湿云斑、2.2px 凹缝 + 5.5px 倒角，法线强度 46；VMT 首次加 `$bumpmap` 与 `$phong 34 / 0.16` + fresnel 柔和高光。
  - 人行道：A 改为 4×8 错缝长条石砖（暖灰 123/116/106），B 改为 8×8 小方石（冷灰 103/103/101），C 改为 4×4 大块现浇混凝土板（暖灰 120/119/115，细扫帚纹）；三张统一 `$phong 24~26 / 0.11~0.12` + fresnel。
  - 沥青：三张以细骨料（亮石/暗孔双阈值）+ 沥青修补矩形块 + 随机游走分叉裂缝（四向复制跨边界连续）+ 油斑轮迹重做；A 冷炭灰 55/58/61、B 磨损中灰 68/70/72、C 暖深灰 58/56/54；`$phong 20 / 0.10` + fresnel。
  - 路缘：浅灰混凝土 135/133/127，细孔隙/骨料/扫帚纹/雨渍；法线强度 34。
  - 斑马线：以 A 类冷灰沥青为底，4 条周期竖条（宽 156px、间隔 100px，与旧 UV 四竖条节奏一致），边界噪声扰动 + 热熔漆大块磨薄/针孔剥落 + 轮胎磨蚀，白漆暖白 208 并压轮胎灰，法线随 alpha 抬高。
- **关于 envmap（主代理裁定）**：最初 10 张 VMT 写入 `$envmap env_cubemap` + `$envmaptint`，实拍时引擎对未重编 vbsp 的 BSP 报 `env_cubemap used on world geometry without rebuilding map ... ignoring` 并忽略反射；c1 重烘焙 16 点 cubemap 后仍报同警告，证明仅重烘焙不能登记新增 VMT 的 envmap 材质。为不把“被引擎忽略的配置”当效果交付，最终 10 张 VMT 统一移除 `$envmap/$envmaptint`，以 1024 反照率 + 切线法线 + `$phong/$phongfresnelranges` 实现夜景柔和高光与石板层次；真正湿夜镜面反射留待后续全量 vbsp 重编批次。
- VMT 全部带中文注释与 `%keywords "l4d2,city,ground"`；`$basetexture` 名称/UV 不变，因此不改 VMF。

### 2.1 前后外观统计（来源：`reports/r619_city_ground_stats.json`，改前由主代理同口径解码旧 VTF 统计）

| 材质 | 旧 L / RGB std | 新 L / RGB std | 说明 |
|---|---|---|---|
| ground_plaza_city | 103.2 / 11.0–12.2 | 97.8 / 6.1–7.5 | 大面云斑收敛为每块石板微差+细颗粒，新增法线 |
| ground_plaza_city_b | 110.5 / 10.6–11.3 | 108.0 / 7.4–8.1 | 同上，冷暖与 A 区分 |
| ground_sidewalk_a | 121.9 / 30.5–34.3 | 116.9 / 11.6–12.1 | 去掉迷彩大花斑，改错缝石砖+倒角 |
| ground_sidewalk_b | 114.9 / 35.8–40.4 | 102.7 / 11.3–11.9 | 去掉高噪盐斑，改 8×8 小方石 |
| ground_sidewalk_c | 119.1 / 19.4–20.8 | 118.7 / 8.3–8.5 | 保留大板，补细扫帚纹与可控块差 |
| ground_asphalt_a | 66.3 / 14.5–15.0 | 56.8 / 9.6–9.7 | 炭灰细骨料+修补块+细裂缝，去闪电大裂 |
| ground_asphalt_b | 62.5 / 23.9–26.2 | 69.7 / 10.2–10.3 | 去暴噪盐粒，中灰磨损骨料 |
| ground_asphalt_c | 55.4 / 14.0–15.5 | 55.4 / 9.3–9.9 | 暖深灰+修补带+分叉裂纹 |
| ground_curb | 105.2 / 18.3–20.7 | 132.8 / 12.5–13.2 | 提亮为现浇路缘浅灰，去大块污云 |
| ground_crosswalk | 152.7 / 38.3–42.6 | 136.8 / 59.4–69.0 | 白漆去纯白/过亮，掉漆边缘提高局部对比 |

> 口径说明：std 下降是因为去掉旧的模糊大花斑，细节转为 1–4px 细骨料；实拍放大与 1:1 裁剪目检确认颗粒/倒角/裂缝清晰，不是“变平”（1:1 临时图已随预览回收，改前/改后总览图保留在报告目录）。

## 三、落盘与部署

- 生成器：`tool/make_r619_city_ground.py`；统计：`reports/r619_city_ground_stats.json`；前后对比图：`reports/figures/r619_city_ground_before.png`（旧 18 张城市关键材质）、`reports/figures/r619_city_ground_after.png`（新 10 套反照率+法线总览）。
- 改前 28 个旧文件已完整备份 `D:\L4D2_Work\_r619_city_mat\backup_old_materials`。
- 最终版（去 envmap 后）新 VTF/VMT 已写入 `repo\materials\coord2map` 并同步游戏 loose `left4dead2\materials\coord2map`；30 个文件 SHA256 对比 `COMPARE_FILES=30 MISMATCH_COUNT=0`；全部 1024×1024、10 mip、BGR888，法线带 `VTFFlags.NORMAL`；10 张 VMT 均含 `$bumpmap`、`$phong`，`$envmap` 键 0 行。
- 未改动 BSP/NAV/VMF；VPK 重打包留待城市三图材质验收后统一处理。**已发现待办**：R614 `verify_city_r613.json` 的 105 个 entry 中 `maps/city_cN.assets` 仅含 32 个文件，不含 `materials/coord2map/ground_*` 的 10 张 VMT/VTF；下次重打城市 VPK 时必须把该地面材质组补入 assets，否则仅靠 VPK 分发时游戏仍读旧材质。

## 四、c1 材质实拍、cubemap 排查与门禁（2026-12-24 04:35–05:30）

1. **复验链**：R613 最终 `city_c1` 基线复制到 `_r619_city_mat\c1`；`mk_chain36.py --base ... --plan plan_key54.json --dst verify_key54\city_c1.bsp --markers --no-disable` 注入 54 站 + WARM；`r512_nav_patch_bspsize.mjs` 同步 NAV 头 -> verify BSP 62,280,825 B；`r526_shoot36.ps1 -MapName sgmb_city_c1 -UseMarker -ExpectShots 54` 实拍。
2. **cubemap 重烘焙排查**：首轮（04:35–04:48）54/54 实拍后在 `console.log` 发现 8 张地面材质共 16 条 `env_cubemap used on world geometry without rebuilding map ... ignoring`；用 `_r613_functional_fix\scripts\bake_city.ps1` 对 c1 重烘焙 16 个 cubemap 采样（F7/F5 均 attempt 1 成功、sample 16/16、约 15s；BSP 原地重写 62,264,768 B，SHA256 由 `E2BD…` 变为 `34CEA01B…D74B`）。新 BSP 重新进图仍报同 16 条警告，结论：**只重烘焙 cubemap 不重编 vbsp 无法让新增 VMT 的 envmap 被引擎采用**；随后按裁定移除 `$envmap` 并重生成 VMT。注：`bake_city.ps1` 原完成条件等 BSP 文件体积变化，而尺寸未变导致脚本空转，已 TaskStop 并在工作目录手动拷贝 BSP 收口（脚本坑已记录，后续不再以体积变化判定烘焙完成）。
3. **去 envmap 冒烟**：VMT 更新后跑 1 机位冒烟（计划 `plan_smoke1.json`，54 站计划第 1 机位，`logs\smoke1.log`）：`main_street_f 亮度=109 暗=1% 过曝=1% -> ok`；控制台 `env_cubemap used` 命中 **0**；冒烟图与 54 站同机位 `L=108.9` 一致，确认移除无效 envmap 不改变画面。冒烟图目录已回收。
4. **最终 54 机位**：`_r619_city_mat\c1\shots\key54\run_wide.json` **54/54 ok、判废 0**；9 站各 6 方向齐全（main_street / hero_plaza / entry_close / west_facade / neon_hotel / east_aerial / west_aerial / lobby / f8_obs）。主代理逐张 Read 9 张拼板 `_r619_city_mat\c1\preview\key54\sheet_*.jpg` 目检：
   - 主街/广场/入口/西立面/霓虹酒店：新花岗岩大板纹理与分缝清晰，广场冷暖两套大板有层次、不再发死平涂；人行道错缝石砖/方砖与路缘干净可辨，夜景灯下有柔和石板高光；俯拍无黑洞/漏底。
   - 大堂/f8_obs：灰色大板与细骨料水磨石质感清楚，与木格栅墙、玻璃幕墙对比成立。
   - 未解决观感：只改了地面材质，建筑体块/夜景霓虹氛围未变；夜间广场整体仍偏暖亮，湿冷地面反射氛围不足（待全量 vbsp 重编+envmap 批次）。
5. **门禁**：`gate.ps1 -Vmf gen\city_c1.vmf -Nav gen\patched\city_c1.nav -Bsp gen\city_c1.bsp -VbspLog ...retry5.log -VvisLog ... -VradLog ...both -Shots shots\key54 -DrawingsProbe drawings_r613.json -Json gate_r619m4.json` 退出码 0：**QUALITY_SCORE = 100/100**（nav 25 / mat 20 / expo 15 / door 15 / vrad 10 / roof 15），counts `total=25 pass=23 not_met=1 unknown=0 mismatch=0 info=1`；唯一 NOT_MET 为与 R613 完全相同的既有 `fog.end>=0.55*短边`（0.487），INFO 为 `facade_coverage 96%`；材质主导 13.95%、前三 39.87%、distinct 55、crosscheck PASS；NAV 主连通 97.54%；vrad parallel=0；brush_luma 零 12.9% / 均 127.4 PASS；曝光 worst 1.78% PASS、暗片 0/54 最暗 42.82 PASS、组均 81.66；determinism 3/3；drawings 25/25。
6. **证据索引**：门禁 `_r619_city_mat\c1\gate_r619m4.json`、`logs\gate_r619m4.log`；实拍 `shots\key54\` + `run_wide.json`；拼板 `preview\key54\sheet_*.jpg`；烘焙日志 `logs\run_bake_progress.log`；冒烟 `logs\smoke1.log`。
7. **图片上限与清理**：本轮临时套材/预烘焙图曾使活动图片升至 581>500；已用 `tool\recycle_delete.ps1` 回收临时预览、预烘焙 54 图、冒烟图，以及被 R619 新材质取代的 R613 c1 旧 key54 实拍与旧拼板（共 155 张）；清理后 `_r6*` 活动图片 **492 ≤ 500**。

## 五、c2 / c3 材质实拍与门禁复验（2026-12-24 05:27–05:58）

沿用 R613 最终 `city_c2` / `city_c3` 基线复制到 `_r619_city_mat\c2|c3`，各走 `mk_chain36.py --markers --no-disable` 注入 54 站 + WARM → `r512_nav_patch_bspsize.mjs` 同步 NAV 头（c2 59,396,744→59,412,796 B、NAV 16,601,674 B；c3 63,397,980→63,414,037 B、NAV 16,182,346 B）→ `r526_shoot36.ps1 -UseMarker -ExpectShots 54` → 9 站拼板目检 → `gate.ps1`（同 c1 口径，`-DrawingsProbe drawings_r613.json`）。结果：

| 图 | 实拍 | 门禁 | 组均曝光 / worst over / 最暗 | NAV 主连通 | 材质 dominant / top3 / distinct | brush_luma 零/面均 | console env_cubemap 警告 |
|---|---|---|---|---|---|---|---|
| c1 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 81.66 / 1.78% / 42.82 | 97.54% | 13.95% / 39.87% / 55 | 12.9% / 127.4 | 0 |
| c2 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 81.55 / 1.50% / 42.91 | 97.68% | 13.52% / 40.26% / 56 | 13.5% / 126.6 | 0 |
| c3 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 81.81 / 2.69% / 42.32 | 97.14% | 13.36% / 39.86% / 55 | 12.5% / 127.1 | 0 |

- 三图唯一 NOT_MET 均为既有 `fog.end>=0.55*短边`（0.487）；INFO 分别为 `facade_coverage 96% (23/24)`、`91% (20/22)`、`96% (24/25)`；vrad parallel 全部 0；determinism 全部 match=3/mismatch=0；drawings 全部 25/25。
- 主代理逐张 Read c2/c3 各 9 张拼板（`_r619_city_mat\c2|c3\preview\key54\sheet_*.jpg`）：两图地面石板分缝、人行道错缝砖、入口/霓虹酒店广场冷暖大板与路缘细节均正常生效；c2/c3 大堂灰色大板与 f8 水磨石骨料清晰；俯拍无黑洞/漏底/穿帮。与 c1 相同，整体夜景氛围仍受限于“只换地面材质”，湿冷反射未启用。
- 证据路径：`_r619_city_mat\c{1,2,3}\gate_r619m4.json`、`logs\gate_r619m4.log`、`shots\key54\run_wide.json`、`preview\key54\sheet_*.jpg`、`logs\shoot_key54.log`。

## 六、后续待办（已登记 QUEUE）

1. 城市战役 VPK 重打：将 10 套地面材质（VMT+VTF+法线）补入 `city_cN.assets` 并重验 105+ 条 entry（R614 verify 现只有 32 文件/图，不含地面组）。
2. 湿夜 cubemap 反射主线化：需对 city 三图全量 vbsp 重编（含 `env_cubemap` 注册）→ buildcubemaps → NAV → 实拍门禁；本轮 c1 重烘焙排查已证明仅烘焙不够，后续按主代理裁定单独批次推进，不在本材质批次冒险混入。
3. city 立面 M-P0 精修（8 组立面已在 R565/R569/R611 完成基线，下批次逐张按 R611 分级继续提升）。
4. 清理与残留：本轮游戏临时 maps（`city_c1`、`sgmb_city_c1/2/3`）与旧 c1/c2/c3 key54 图、临时预览/试生成目录均已走回收站；`_r6*` 活动图片 492 ≤ 500。