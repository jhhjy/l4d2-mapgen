# R603 metro 三图 A 段精修（W0–W3 / M01–M22）最终验收报告

- 日期：2026-12-22（本地 Windows；收口时段 06:12–06:50）
- 范围：`metro_c1` / `metro_c2` / `metro_c3`（R603 A 段 W0–W3 / M01–M22；B 段 W4–W5 尚未实施）
- 结论：**三图最终 gate 均 `QUALITY_SCORE=100/100`**（22 PASS + 1 项与基线一致的旧 `visual.family_ok>=5` NOT_MET + 1 INFO，0 UNKNOWN / 0 MISMATCH）；NAV 主连通 97.83% / 98.79% / 98.63%；三图最终各 36 格实拍 0 判废、0 暗片，拼板已逐张 Read 目检；`r603_metro_probe.py` 三图 `checks_fail=0`；本地提交、未 push。
- 尚未完成的硬标准：① B 段 W4–W5（三层站体 / 三层电梯 / 可进入废车厢 / M27–M32）未做；② 第 1–3 张图 216 张全量实拍仍属 Q6，本轮为 key36 阶段快检。

## 0. 指令与裁定区分

| 类别 | 内容 |
|---|---|
| 用户要求 | 精修 metro（地铁）图，先学后做、质量优先；不设时间/额度上限；只在本机 Windows 执行；本地提交不 push；所有代码带中文注释；技术分歧由主代理直接裁定 |
| 主代理裁定 | R-1 月台高差 96→44u；R-2 先做 A 段不动骨架，全绿验收后再做 B 段三层；R-3 隧道净高收低到 340u、隧道灯下移到 zF+284；R-4 月台缘 PF 160→60u；门洞半宽 `_portalHalf` 60→80 对齐疏散平台；第三轨压平为 zF..zF+4；拱肋材质 `mF`（红砖）→ `mTunConc`（管片混凝土）；实拍机位修订：c1 D4 改第三站北月台、三图 D6 改末站南月台内侧（避开安全屋砖墙 / 行李堆） |
| 子代理建议 | `D:\L4D2_Work\_r603_metro_study\r603_metro_checklist.json` 给出 M01–M32 清单与 R-1–R-4 建议；主代理已全部采纳并落盘 `r603_metro_study\r603_metro_rulings.md`；B 段建议在 A 段验收后实施 |

## 1. 本轮落地改动（全部带中文注释，R603 A 段）

### 1.1 `tool/coord2map.mjs`（+859 / −163 行，`git diff --stat`）
- **W0 卫生 M01–M07**：补仓库缺失的 `window_glass_lit` VMT；材质索引 missing 4 项清理（最终 `mat.mjs audit` 三图 `missing=0`）；4360–4365 玻璃灯箱被吊顶填实层埋住 → 抬出；4354–4355 墙面灯箱被吊顶截 170u 并与 4600–4610 重叠 → 调整；门洞 `_dhw=TW+60` 的两侧 20u 缝改 `_dhw=TW+_wt`；地下图残留 `swamp_rock` / 路灯等模型清零；启用 `metro_tactile_yellow` 盲道。
- **W1 站厅/站台识别度 M08–M16**：站厅白瓷砖 A/B（`metro_wall_tile_a/_b`，按厅号交替）；月台水磨石防滑砖（`metro_platform_floor`）；吊顶铝板 + 连续灯槽（`metro_ceiling_panel` / `metro_light_tube`）；半高玻璃安全栏 + 金属顶杆 + 开口（每侧 ≥4 处）；官方 `subwaycar_all_onetexture` 车厢 6 节压轨（`spawnflags=256`）；可读站名灯箱 56 面、导向牌 81 面、线路色带 64 面、线网图 16 面、竖版海报 32+32 面，旧 `coord2map/shopfront` 清零；末站两间功能房带观察窗、旋转门；应急出口牌 14 个；照度分级。
- **W2 隧道 M17–M19**：净高 `TZ=zF+340`；隧道侧壁 `metro_tunnel_liner`、吊顶 `metro_ceiling_panel`；拱肋层随净高下移 `zb=TZ−44*(r+1)`；隧道灯 zF+284；补充第三轨、电缆桥架、疏散平台、竖井牌；拱肋材质由 `mF`（metro 分支即 `coord2map/brick` 红砖）改 `mTunConc`，消除 D5 仰拍红砖悬块。
- **W3 闸机/TVM/声景 M20–M22**：4 厅闸机每厅 6 台（机间净通道设计 40u、外侧 36u，均 ≥35u）；2 组 TVM；末站 2 间功能房；`env_soundscape` 20 个（`urban.subway` 8 / `urban.underground_1` 8 / `urban.underground_2` 4）+ `ambient_generic` 3 个。
- **尺度裁定 R-1/R-3/R-4**：`_PH=44`（1.12m）、`TZ=zF+340`、`PF=60`；站厅尺寸 40×28m 骨架未动。
- **NAV 连通修复 v4–v8**：L 形隧道拐角边界、轨床/枕木/钢轨压平、站内到站入口楼梯槽、`_metroArrivalX`（P1=px+400、末站=px−400、其余居中）、门台阶深 40 从墙内皮起、`_portalHalf` 由 60 提至 80（净宽 160 对齐隧道中央可走带 150）；第三轨横段/竖段由 zF+16..42 高箱压平为 zF..zF+4（消除 75 个 area 的第三轨保护盖板孤岛）。

### 1.2 地铁 W1 材质生成器与仓库资产
- 新增 `tool/make_r603_metro_materials.py`：生成 18 个基础材质（平铺 LightmappedGeneric + 法线，512×512：白/米白瓷砖、月台防滑砖、吊顶铝板、隧道管片）与 UnlitGeneric 自发光件（灯槽、4 张站名灯箱、导向牌、线网图、2 张海报、2 条线路色带），同步写入仓库 `materials/coord2map/` 与游戏 loose，并登记 `materials/materials_index.json` 的 `project_owned`。
- `.gitignore` 第 42 行忽略 `*.vtf`，仓库提交 18 个 metro VMT + `window_glass_lit.vmt` + 索引；VTF 由脚本可重建。
- 新增 `tool/r603_metro_probe.py`（M01–M22 只读量化探针）与 `tool/r603_navharness_inject.py`（NAV harness BSP 注入）。

### 1.3 生成与编译
- 三图 `coord2map.mjs` 参数：`--center '22.817,108.3665' --radius 120 --seed 2011/2012/2013 --name metro_cX --no-osm --out ...\gen --no-compile --no-terrain --metro`。
- 最终 BSP：c1 23,825,640 B、c2 23,818,792 B、c3 23,897,532 B；vbspp / vvis / vrad 日志无 Error / FATAL / leaked / parallel 警告。
- NAV：三图走 `build.ps1` → `r603_navharness_inject.py` → `r511_navharness_run.ps1 -KeepLoose` → `run_patch_nav.ps1`（`r512_nav_patch_bspsize.mjs` + `r494_nav_gate.py` + `make_nav_polys.py`）；材质重编后因碰撞/NAV 几何未变，复用同几何 `gen.nav` 重 patch，并核对 BSP 大小与 `.nav` 偏移。

## 2. 最终门禁与探针结果（R603 A 段最终构建）

| 项目 | metro_c1 | metro_c2 | metro_c3 |
|---|---|---|---|
| gate 生成时刻 | 2026-12-22 06:37:22 | 2026-12-22 06:40:59 | 2026-12-22 06:50:21 |
| `quality_score` | **100** | **100** | **100** |
| 计数（PASS/NOT_MET/INFO/UNKNOWN） | 22 / 1 / 1 / 0 | 22 / 1 / 1 / 0 | 22 / 1 / 1 / 0 |
| `shot.overexposed` worst / 整组 mean | 14.48% / 102.65 | 14.48% / 103.44 | 14.48% / 104.15 |
| `shot.too_dark` 暗片数 / 最暗 mean | 0/36 / 75.34 | 0/36 / 75.33 | 0/36 / 75.34 |
| `nav.main_ratio`（areas/comps） | 97.83%（1473 / 10） | 98.79%（1482 / 8） | 98.63%（1465 / 10） |
| 材质 dominant / top3 / distinct / missing | 22.81% / 51.55% / 40 / 0 | 22.81% / 51.55% / 40 / 0 | 22.80% / 51.54% / 40 / 0 |
| `brush_luma` 零占比 / 面均亮 / 面数 | 7.9% / 156.0 / 11208 | 7.9% / 156.0 / 11208 | 7.9% / 156.3 / 11219 |
| `vvis.portal` | 19139 | 19138 | 19168 |
| `gen.bbox` maxCoord / faces | 5,386u / 14804 | 5,386u / 14804 | 5,386u / 14810 |
| `solids` / `door_clear` / `vrad` 平行面警告 | 2462 / 56.0u（3 门） / 0 | 2462 / 56.0u（3 门） / 0 | 2463 / 56.0u（3 门） / 0 |
| `determinism.golden` | match=3 mismatch=0 | match=3 mismatch=0 | match=3 mismatch=0 |
| 探针 `r603_metro_probe.py` | checks_fail=0 | checks_fail=0 | checks_fail=0 |

- **唯一 NOT_MET（三图相同）**：`visual.family_ok>=5` = 3 类（glass / metal / structure）。基线旧图 `_r563_final\metro_c1\gen\metro_c1.vmf` 跑同一 `r567_visual_probe.py` 同样只有 3 类（glass/metal/structure），非本轮回归；判据未改。
- **唯一 INFO**：`visual.facade_coverage>=60%`（无 faceTags，informational）。
- **NAV 说明**：c1/c3 `nav_gate.json` 按旧 `r494` 严格口径 `comps>8` 为 FAIL（10 块），但主连通 97.83% / 98.63% 均 ≥95%，c2 comps=8 PASS；三图主连通已达既定硬指标。
- **探针覆盖**：自动核 M02/M05/M06/M07/M08/M09/M10/M12/M14/M16/M17/M20/M21/M22 共 14 项；其中 M02 在探针中为常量 PASS，真实材料缺失证据以三图 `mat_audit_r603m.json missing=0` 补核。M11/M13/M15/M18/M19 由代码常量 / 尺寸 / VMF 统计与实拍人工复核，见 §5。
- 证据：`D:\L4D2_Work\_r603_metro_cX\gate_r603m.json`、`logs\gate_cX_ribs.log` / `gate_c2_final.out` / `gate_c3_final.out`、`metro_probe_r603m.json/.md`、`nav_stats.json`、`mat_audit_r603m.json`。

## 3. 36 格实拍、机位修订与目检

- 实拍均走 `tool\lightprobe\r526_shoot36.ps1 -UseMarker`（`run_shoot.ps1` 内），PVC 注入走 `mk_chain36.py --markers --no-disable`，收尾均打印 `RESTORED final metro_cX bsp match=True`。
- 机位修订（主代理裁定，均因原机位被静物完全遮挡）：
  - **D4**：原第三站南月台机位在 c1 落在随机行李堆内（仅 c1 出现），c1 改到第三站北月台 `[575.35, 2622.29, -660]` 面向西；c2/c3 南月台实拍清晰（可见闸机排、线网图、TVM、车厢、导向牌），保留。
  - **D6**：原末站北月台机位 `[4266.46, 4646.46, -660]` 在三图都正对安全屋红砖墙（完全遮挡），统一改到末站南月台内侧 `[3896.46, 4126.46, -660]` 面向东；候选实拍对比过 `[4046.46, 4046.46]`（上/下视角被门洞混凝土梁占据）与 `[4860, 3976]`（正对功能房窗但过曝 1 张），最终采用 `[3896.46, 4126.46]`。
- 拍摄结果：c1/c2 首次全拍后做 D4/D6 定向补拍并替换（旧图归档 `shots\archive\r603m_pre_d46` / `r603m_pre_d6`），c3 用更新后 `plan_key36.json` 全量 36 格重拍；三图 `shots\key36` 均为 36 张、`run_wide.json` 判废 0 / 暗片 0；`r575_contact_sheet.py` 重生成 6 张拼板 `preview\key36\s1_D1_01.jpg` … `s6_D6_01.jpg`。
- 逐张 Read 目检结论：
  - 通过：三图无黑屏、无白线框、无旧版砖肋悬块；站厅白瓷砖 A/B、水磨石月台、半高玻璃安全栏 + 金属立柱、蓝底白字站名/导向/出口吊牌、橙色海报、黄色盲道条、线网图、官方 subwaycar 车厢与车门/车窗、长椅/垃圾桶/地图台、吊顶灯槽可读；D5 隧道为混凝土管片侧壁、钢轨、第三轨、疏散平台、管片拱肋与吊顶，修拱肋后不再出现红砖悬块；D6 末站南月台可见车厢、线网图、导向牌、长椅与安全栏。
  - 遗留观感问题（不影响门禁，转 Q3/Q5）：站厅长椅体量偏大偏方，D6 前向被长椅占据中央；个别随机道具（行李堆、桶、红色砖块堆）贴近机位，D3 第二站一侧出现安全屋红砖墙大面积入镜；车厢为静态模型，尚不可进入。
- 引擎控制台：c3 实拍后 `left4dead2\console.log` 169 行，仅有历史良性 `Invalid counterterrorist spawnpoint` 提示，无 Error / FATAL / leaked。

## 4. M01–M22 逐项验收证据（A 段）

| 项 | 状态 | 证据 |
|---|---|---|
| M01–M07 W0 卫生/素材 | PASS | `mat_audit_r603m.json missing=0`；probe M06 `leftover_models` 全 0；M07 `metro_tactile_yellow` 145 面；坐标与灯箱修复见 `tool/coord2map.mjs` |
| M08 站厅墙砖 A/B | PASS | probe counts：`metro_wall_tile_a` 264、`_b` 384 |
| M09 月台地面分区 | PASS | `metro_platform_floor` 121 面 |
| M10 吊顶铝板+灯槽 | PASS | `metro_ceiling_panel` 32、`metro_light_tube` 24 |
| M11 照度分级 | 代码/实拍 | 站厅 `light` 263、`_tone` 分级常量；实拍三图均无暗片 / 过曝 ≤14.48%；均值 102.65–104.15 |
| M12 官方车厢入图 | PASS | probe `subwaycar_mdl=6`、`metro_train_targetname=6` |
| M13 安全栏/月台尺度 | 代码/实拍 | `PF=60`、`_PH=44`、`_portalHalf=80`、`_baseOpen` 开口每侧 ≥4 处；安全栏见 D1/D2/D4/D6 实拍 |
| M14 站名/导向/线路色可读、shopfront 清零 | PASS | station 56 / direction 81 / line 64 / shopfront 0 |
| M15 36 帧均值 105–135 | **未达 checklist 下限** | 实拍组均值 c1 102.65 / c2 103.44 / c3 104.15；非门禁项，记录为已知偏差 |
| M16 出口牌/应急灯 | PASS | `exit_sign001.mdl=14` |
| M17 隧道材质/灯位（340u 断面） | PASS | `metro_tunnel_liner=308`；`TZ=zF+340`、灯 zF+284 |
| M18 拱肋随净高下移/混凝土材质 | 代码/实拍 | `zb=TZ−44*(r+1)`、`mTunConc`；D5 最终拼板目检无砖肋 |
| M19 第三轨/电缆/竖井牌 | 代码/NAV/实拍 | 第三轨压平 zF..zF+4；probe `metro_line_any` 64；D5 实拍可见第三轨/疏散平台 |
| M20 闸机机间净通道 ≥35u | PASS | 设计值机间 40u / 外侧 36u；4 厅×6 台 SOLID 闸机；代码常量+坐标复核 |
| M21 TVM 2 组 + 末站功能房 2 间带观察窗 | PASS | `metro_room_door_targetname=2`、`door_interior_mdl=2`；房间坐标 `x=615..787,y=±270..470`，室内灯 2 盏 |
| M22 分层声景 | PASS | `env_soundscape=20`：`urban.subway` 8 / `urban.underground_1` 8 / `urban.underground_2` 4；`ambient_generic=3` |

## 5. 已知技术债与后续

1. **B 段 W4–W5 未做**：三层站体（B1/B2/B3）、三层可乘电梯、可进入废车厢/侧巷/锁钥门、`tool/lib/metro_station.mjs` 拆分、三图差异化（seed 进 routePts）、CLI 参数化、overview 平面图、golden 重锁均属后续目标，清单在 `r603_metro_study\r603_metro_checklist.json`（M23–M32）。
2. **216 全量实拍未做**：Q6 硬标准；本轮为 36 格关键机位阶段验收，不可冒充 216。
3. **`visual.family_ok>=5` 历史 NOT_MET**：基线同为 3 类，非本轮引入；后续若补材质家族应通过真实地铁材质（如石材/木材/织物）而非改判据。
4. **M15 均值偏低 0.85–2.35**：三图均低于 checklist 105–135 下限约 1–2 个亮度点；若上调站厅照度需重编 + 重拍，转 Q3 决定。
5. **NAV 严格口径 comps>8**：c1/c3 因 10 个连通块显示 FAIL，主连通均 ≥97.8%；后续可研究把边缘孤立区并入或调整口径，但需单列裁定，不得擅改判据。
6. **未核实**：`subwaycar` 的 `spawnflags=256` 引擎碰撞实际效果、三层电梯在 metro 场景的 NAV 稳定性、声景实际分层听感需引擎内人工验证（本轮未进图走查）。
7. **实拍随机道具**：旧城行李/桶/砖堆仍随机出现在地铁站厅内，属 W1 白名单未收口的部分，转 Q3/Q5 继续清理。

## 6. 信心指数

- 总体 9/10：门禁、NAV、材质、探针、实拍、拼板目检均为本轮实测数据，证据路径完整；扣 1 分因 M11/M13/M18/M19 部分依赖代码常量/静态统计，且未做引擎内人工走查与 216 全量实拍。