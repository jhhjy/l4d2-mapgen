# R601–R603b city 三图最终验收报告

- 日期：2026-12-22（本地 Windows，收口时段 01:19–03:00）
- 范围：`city_c1` / `city_c2` / `city_c3`（R601 + R602b 改动，加 R603b 主代理裁定回退合成楼玻璃）
- 结论：**三图最终 gate 均 `QUALITY_SCORE=100/100`**（22 PASS + 1 历史 `fog` NOT_MET + 1 INFO，0 UNKNOWN），NAV 主连通 96.96% / 97.62% / 97.04%，54 机位实拍各 54 张无判废、逐图 9 张 preview 拼板已 Read 目检；本地提交、未 push。
- 未完成硬标准：第 1–3 张图要求的 **216 张全量实拍尚未做**，本轮为 key54 阶段快检，已如实记入 `QUEUE.md` Q6；电梯 12 张沿用同源几何已验证的 `_r580_c3\shots\elev12`。

## 0. 指令与裁定区分

| 类别 | 内容 |
|---|---|
| 用户要求 | city（高楼）为重点精修；真实城市中心感与霓虹夜场氛围；真透明玻璃、宽幅门厅、内部楼层充实；安全屋 checkpoint 门落地；先学后做、质量优先、不设时间/额度上限；本地提交不 push；所有代码带中文注释 |
| 主代理裁定 | ① R603b：把 `_cityMats` 合成楼外墙由不透明 `window_glass` **回退为真透明 `pavilion_glass`**（依据 R600 与 R603a 同机位实拍对比，见 §2）；② R601/R602b 其他改动全部保留；③ 不改任何门禁判据；历史 `fog.end>=0.55*短边` 0.487 与探针 P10 FAIL 按 R598/R599/R600 已接受的历史遗留记录；④ key54 不能冒充 216 全量，列入 Q6 |
| 子代理建议 | R603 metro 只读研究给出 32 条改造清单（M01–M32）与 R-1–R-4 建议；主代理已逐项裁定并落盘 `D:\L4D2_Work\_r603_metro_study\r603_metro_rulings.md`：月台高差 96→44u、先 A 段不动骨架再 B 段三层、隧道收低到 340u 且灯下移、月台缘内移 PF=60u；本轮未动 metro 代码 |

## 1. 本轮落地改动（全部带中文注释，R601/R602b）

### 1.1 `tool/coord2map.mjs`
- 城市主题街景净化：`_CITY_DENY` 扩充（巨型公交棚 `bus_stop`/`bus_canopy_frame`、平躺铁架招牌 `company_sign01`、深色块 `mega_phone001`、铁丝网、加油站/露营/工地/室内件、独立门、空花箱 `planter001_128` 等）；`AUTO_ADDITIONS` 城市主题按 `street/urban/downtown/signs/barricades/debris/crates` 七类白名单收口；随机街景池夜景禁 `awning_short`/`awning_department_store`。
- 合成楼与 OSM 店招四档全部改深金属体系（`CITY_METAL` / `tower_clad` / `metal_roof_slate` / `metal_roof_charcoal`），消除夜间被暖光打爆的 20m 白亮带/发光红砖带。
- 立面挂件基准纠偏：雨棚/外机高度以 `max(楼基, 当地地表 H)` 为基准，标记 `facade_fixture` 不再被 `propClamp` 吸附到地面；楼基低于地表 1.2m 以上不生成雨棚；夜景不生成 `awning_short`。
- R603b：城市线合成楼 `_cityMats` 恢复 `coord2map/pavilion_glass`（只换材质名，不改刷数与随机流）。
- 灌木池城市线过滤 `mall_bush01`/`urban_bush02`（原模型原点偏低只露尖叶），不改变 `diversePick` 的 rng 调用次数。

### 1.2 `tool/lib/city_center.mjs`
- R602b 亮窗“逐间开灯”三档：每栋先抽 1–2 个热层（热层立面开灯概率 0.78，普通层 0.20），同一立面相邻开间成片亮；三档 `hi` 46% / `dim` 32% / `sil` 22%；暖色偏置按楼栋角色 0.42–0.68。使用独立 LCG，不耗主 rng。
- R601 广场：4 个花箱内补植（灌木/大叶植物交替）；四角暖光 `255 214 158 150/480` → `190/420`；新增 5 棵选景树上照灯（`255 214 160 105`，`_distance 280`）。

### 1.3 `tool/lib/city_tower.mjs`
- T1 上部腔灯 6 盏由同色同距改 4 暖 + 2 冷交错（索引 1/4 冷白），亮度 150→130（冷白 110）。
- 塔冠：两处角塔顶红色航空障碍灯 + `env_sprite` 红色光晕，中心暖白泛光，形成“暖芯 + 冷轮廓 + 红点”。
- 1F 大堂：新增悬浮深炭灰铝板吊顶 + 4 条琥珀灯槽；接待台改 `mall_counter_entrance.mdl`；四组沙发各补椭圆茶几 + 两把单椅；吊顶嵌 8 个 `light_inset`；电梯厅门洞补暖白小灯；洗墙灯 190/460 → 230/520。
- F8 观景层：`mall_display_06*` / `furnituretable001a` 白线框模型全部替换为已实拍验证的 `mall_bench` / `mall_big_plant01` / `sofa_chair01` / `coffee_table_oval`；展台顶改大绿植；补 2 组咖啡桌椅；补 3 盏暖白功能光并下调最暗两盏彩色补光约 20%。保留 rng 调用次数。

### 1.4 亮窗变体贴图与材质
- 新增 `tool/make_r603_litwindows.py`：生成 6 张 1024×512 UnlitGeneric 变体（warm/cool × hi/dim/sil），VTF 由脚本生成并部署到仓库与游戏目录（`.gitignore` 忽略 `*.vtf`，仓库仅提交脚本 + 6 张 VMT）。
- 新增 `materials/coord2map/window_lit_{warm,cool}_{hi,dim,sil}.vmt`。

### 1.5 生成与构建参数
- 三图命令：`node tool/coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 2001/2002/3004 --name city_cX --no-osm ... --time-of-day night --weather clear --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88`。
- 三图 VMF 重生成后均通过 `--check`；`solids = 8045 / 7865 / 8094`（均 ≤8192），`faces = 47998 / 46918 / 48292`，`dup=0`、`out=0`。
- 三图最终主 BSP 编译日志（vbsp 6 次重试、vvis、vrad `-both`）：无 Error/FATAL/leaked；最终 BSP 大小 c1 40,662,768 B、c2 38,068,468 B、c3 41,811,996 B。
- 三图 NAV 补丁重打：`areas/comps/main_ratio` = c1 9271/104/96.96%、c2 9257/97/97.62%、c3 9251/102/97.04%。

## 2. R603b 裁定依据：合成楼玻璃回退

- R603a（不透明 `window_glass` 合成楼）54 机位重拍后，c1/c2 出现 `shot.too_dark(mean>=40)` NOT_MET：c1 有 8 张 <40、最暗 26.1；c2 有 6 张、最暗 24.17；c2 `quality_score=92.5`、probe P10 FAIL。
- 同机位对比 R600 旧图（合成楼为蓝色真透明 `pavilion_glass`）：`east_aerial_d` 48.2 / `east_aerial_f` 45.8；R601 r603a 降为 26.1 / 36.6。
- 直接原因：夜景 VMF 实测 `_ambient=72 84 120 26`，不透明 `window_glass` 在环境光 26 下整栋读成近黑方块，压黑俯瞰画面；透明幕墙可透出主塔灯光与街面反光，天际线层次明显更好。
- 裁定：只回退合成楼材质名为 `pavilion_glass`；主塔/6 栋配楼/廊桥的真透明玻璃不动。回退后 c1/c2/c3 最暗 mean 分别为 41.82 / 40.35 / 41.07，均通过 `shot.too_dark`。
- 证据：`D:\L4D2_Work\_r601_c1\shots\archive\key54_20261222_0149_r603a_dark\`、`_r601_c2\shots\archive\key54_20261222_0149_r603a_dark\`、`gate_archive_20261222_0149_r603a_dark_*`；R600 对照 `D:\L4D2_Work\_r600_c1\preview\key54\s6_east_aerial.jpg`。

## 3. 最终门禁与探针结果（R603b 最终构建）

| 项目 | city_c1 | city_c2 | city_c3 |
|---|---|---|---|
| gate 生成时刻 | 2026-12-22 02:12:51 | 02:33:11 | 02:55:18 |
| `quality_score` | **100** | **100** | **100** |
| 计数（PASS/NOT_MET/INFO/UNKNOWN） | 22 / 1 / 1 / 0 | 22 / 1 / 1 / 0 | 22 / 1 / 1 / 0 |
| `shot.too_dark` 最暗 mean | 41.82 | 40.35 | 41.07 |
| 暗片数 | 0/54 | 0/54 | 0/54 |
| `shot.overexposed` worst | 1.19% | 0.69% | 0.44% |
| 整组 mean | 68.94 | 67.97 | 66.85 |
| `nav.main_ratio`（areas/comps/outside） | 96.96%（9271/104/282） | 97.62%（9257/97/220） | 97.04%（9251/102/274） |
| 材质 dominant / top3 / distinct | 13.90% / 39.62% / 53 | 13.40% / 39.99% / 54 | 13.26% / 39.61% / 53 |
| `brush_luma` 零占比 / 面均亮 | 13.3% / 126.1 | 13.5% / 125.1 | 12.9% / 126.0 |
| `vvis.portal` | 13761 | 12261 | 14233 |
| `solids` / `faces` | 8045 / 47998 | 7865 / 46918 | 8094 / 48292 |
| `geometry.door_clear` / `vrad` 平行面警告 / `determinism.golden` | 56.0u（3 门） / 0 / match=3 | 56.0u（3 门） / 0 / match=3 | 56.0u（3 门） / 0 / match=3 |
| 探针结果 | 15/16，仅 P10 FAIL | 15/16，仅 P10 FAIL | 15/16，仅 P10 FAIL |
| P10 当前值 | nav=0.9696 gate=100 not_met=1 | nav=0.9762 gate=100 not_met=1 | nav=0.9704 gate=100 not_met=1 |
| P10b 主分量 area F1–F8 | 121/231/84/164/112/150/104/126 | 136/231/83/164/112/150/104/131 | 130/231/89/164/112/150/104/134 |

- **唯一 NOT_MET（三图相同）**：`fog.end>=0.55*短边` = 0.487（fogend 7,271u / 短边 14,926u）。该项自 R537 起下线 0.55，R598/R599/R600 均记录为已知历史遗留，本轮未改判据。
- **唯一 INFO**：`visual.facade_coverage>=60%`，c1 96%（23/24 栋）、c2 91%（20/22 栋）、c3 96%（24/25 栋），仅证明有立面面片、非视觉验收。
- **探针 P10 FAIL 原因**：P10 判据同时要求 `not_met=0`，唯一 not_met 即上述历史 fog 项；P10b/X3/X2 及其余 14 项均 PASS（三图主分量覆盖 9/9 层）。
- 证据：`D:\L4D2_Work\_r601_c1\gate_r601.json`、`city_probe_r601.json/.md`；`_r601_c2\gate_r601_c2.json`、`city_probe_r601_c2.json/.md`；`_r601_c3\gate_r601_c3.json`、`city_probe_r601_c3.json/.md`；各图 `nav_stats.json`、`nav_polys.json`。

## 4. 54 机位实拍与目检

- 三图均用 `run_shoot_r601.ps1 -Prefix r603b -Plan <plan_city_cX_key54_r601.json> -Expect 54` 重拍；拍摄脚本 `Get-FileHash` 兼容问题已改为 .NET `MD5.Create()`，收尾均打印 `RESTORED final city_cX bsp match=True` 与 `ALL_r601_cX_SHOOT_DONE`。
- 结果：c1 54/54 判废 0（02:12 完成）；c2 54/54 判废 0（02:32 完成）；c3 54/54 判废 0（02:54 完成）。run_wide 最暗分别 41.6 / 40.4 / 40.9，与 gate 计算一致（阈值 40）。
- console 归档 `_r601_cX\logs\console_after_shoot_r603b.log`：c1 156 行、c2 155 行、c3 159 行；仅有历史良性信息（`Unable to access ChromeHTMLController` 19 次、`Invalid counterterrorist spawnpoint` 15 次、`nav_show_area_info`、`metamod` 插件未载入等），无新的 Error/FATAL/leaked。
- 逐图 Read 9 张拼板（`preview\key54\s1_main_street.jpg` … `s9_f8_obs.jpg`，三图均 9 张）：
  - 通过项：无黑屏、无白线框、无旧版遮挡；主街/广场玻璃塔楼蓝色通透，天际线可读；`NEON HOTEL`/`24H` 等霓虹与亮窗可读；广场花箱有绿植；大堂吊顶、木格栅、接待台、沙发茶几正常；F8 无白线框，大绿植/长椅/咖啡桌椅就位。
  - 遗留观感问题（不影响本轮门禁，转 Q3/Q5）：主街/立面等机位仍见白色斑点大墙面与米色/棕色外机箱体；俯瞰画面边缘有巨大米色/灰色平面（R600 已存在）；大堂 `s8` 木格栅近景占比偏大；F8 后向墙角仍偏暗。

## 5. 已知技术债与后续

1. 216 全量实拍未做（Q6 硬标准）。
2. `_boostLight` 在显式 `--ambient-boost` 时仍把 ambient 与 `lightBoost` 相乘（VMF `_ambient` 26 而非 119），属 R563 以来历史行为，本轮未改；后续若要修需回归三图曝光。
3. `_cityMats` 合成楼透明玻璃的“空壳感”与白色斑点墙/米色箱体立面问题，归 Q3 图纸规则（实体裙房、街道断面）与 Q5 二轮视觉处理。
4. metro A 段（Q2）已 READY，本轮未动代码。

## 6. 证据索引

| 内容 | 路径 |
|---|---|
| 代码改动 | `D:\L4D2_Work\repo\tool\coord2map.mjs`、`tool\lib\city_center.mjs`、`tool\lib\city_tower.mjs`、`tool\make_r603_litwindows.py`、`materials\coord2map\window_lit_*_*.vmt` |
| 三图 VMF/BSP/NAV | `D:\L4D2_Work\_r601_cX\gen\city_cX.vmf/.bsp`、`gen\patched\city_cX.nav` |
| 三图编译日志 | `D:\L4D2_Work\_r601_cX\gen\stage_logs\vbsp_city_cX.retry5.log`、`vvis_city_cX.log`、`vrad_city_cX.log.both` |
| 三图 gate/probe | `D:\L4D2_Work\_r601_c1\gate_r601.json`、`city_probe_r601.json/.md`；`_r601_c2\gate_r601_c2.json`、`city_probe_r601_c2.json/.md`；`_r601_c3\gate_r601_c3.json`、`city_probe_r601_c3.json/.md` |
| 三图 NAV 统计 | `D:\L4D2_Work\_r601_cX\nav_stats.json`、`nav_polys.json` |
| 三图实拍 54 张 | `D:\L4D2_Work\_r601_cX\shots\key54\r603b_*.png`、`run_wide.json` |
| 三图 preview 拼板 | `D:\L4D2_Work\_r601_cX\preview\key54\s1..s9*.jpg` |
| 拍摄/console 日志 | `D:\L4D2_Work\_r601_cX\logs\shoot_key54_r603b.stdout.log`、`console_after_shoot_r603b.log` |
| 旧版归档 | `_r601_cX\shots\archive\key54_*`、`preview\archive\key54_*`、`gate_archive_*` |
| 过程稿/研究 | `reports\r603_city_metro_progress.md`；`D:\L4D2_Work\_r603_metro_study\*`；`D:\L4D2_Work\_r602_study\drawings\r603_drawings_study.md` |

## 7. 信心指数

- **总信心：8/10**。
  - gate/编译/NAV/探针数字直接取自最终 JSON 与日志：9/10。
  - 视觉观感结论基于每图 9 张 preview 拼板 Read 目检，未做 216 全量逐张检查，且“城市中心真实感”仍有主代理主观判断成分：8/10（低于 7 才需标注，本项不触发标注，但边界如实说明）。
  - metro 研究可信度 8/10（仅静态/离线，未在引擎内验证）。