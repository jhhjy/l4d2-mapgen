# R686：metro_c3 Tank 入环专项、终局导视实机整改与全链回归验收

- 轮次：R686（autopilot，2026-12-30 凌晨，承接 R685）
- 结论：**通过**。最终版 metro_c3 BSP/NAV 上完成终局全链实机回归与 Tank 定向入环实证；导视灯箱/环带地贴/导视柱实机抓图整改完成；学习线揪出的 `func_brush` 无碰撞键名错误（P0）与光晕配置缺陷（P1）已在本轮修正并实机复验；VPK 重打与 `final_packages` 更新完成。
- 统计 JSON：`reports/r686_metro_c3_tank_guide_visual_stats.json`
- 只读学习记录：`reports/r686_study_tank_guide.md`、`reports/r686_study_sources.json`

## 0. 结论（先给裁定）

1. **Tank 入环专项 PASS（最终版 BSP 上复测）**：`r686_tank_ring_probe` 在 final7 上 `ok=true, reason=tank_ring_reach_ok, elapsed_sec=138.8`；第二只 Tank 在 `t=111` 踏入官方登车环带内 `pos=4277,2668,-723 area38 ring=1 plat=1`（`TANK_REACH idx=2`），两只 Tank 各采样 51/49 点、`script_errors=[]`。另在 R685 基线（与 R686 几何等价的 R685 成品）上首次取得同类入环证据（`t=56, pos=4297,2649,-721 area38`），R686 最终版独立复现。
2. **终局完整链 PASS（最终版 BSP）**：`r686_tank_probe` 在 final7 上 `ok=true, reason=finale_full_gameplay_ok, elapsed_sec=253.0`；真实 +USE 启动、Director 4 波 / 2 Tank、3 BOT 于 `t=4` 自行入环（3/3）、HOST 入环触发 4/4 强制站位、`VEHICLE_READY dt=121`、`FINALE_WON`、outtro 离图、`script_errors=[]`。Tank 观察窗 25s 内两只各 50 点（共 100 点）无 `TANK_REACH`（幸存者停在终局屋 area12 时 Tank 直接进屋，不经过环带），与定向探针结论互补。
3. **导视实机整改 PASS（含最终版 6 机位实拍）**：
   - 出口灯箱改为自研 `coord2map/metro_exit_sign`（VTF 7.4 RGBA8888 512×256，场景内上下翻转存储）外挂双面薄刷 4 块（14×7×0.5u，UV 按整周期对齐），`guide_approach_east.png` 与 `guide_west_post_front.png` 均清晰可见正向白底绿框 `< EXIT >`；`guide_approach_se.png` 为东南斜视窄条白绿边，可接受。
   - 环带地贴按方向换用 `neon_bar_amber`（南北横条）/`neon_tube_amber`（东西竖条）并把 64px 渐变恰好铺满 6u 条宽，厚度压到 0.3u；`guide_ring_south.png`/`guide_ring_west.png` 呈连续平滑单芯琥珀线，R685 的黑黄梯格与竖条虚线消失。
   - **残余**：`guide_ring_north.png` 显示北横条位于既有站台抬高台基（NAV 坡台 z≈-719.5，而站台面 -724）投影内，自环带中心视角被混凝土台基遮挡；不影响登车/寻路/触发，但北边导视线不可见，列入下一轮候选。
4. **学习线 P0/P1 已核实并修复**：只读学习报告指出 R685/R686 早先导视把 `func_brush` 无碰撞写成了无效键 `solid "0"`（FGD 有效键为 `Solidity`，值为 `1` 才是 Never Solid）；本轮实测旧 BSP 中确无 `Solidity` 键，已在源码把 **10 个导视 func_brush 全部改为 `solidity: "1"`**，成品 BSP 实体块复核 10/10 `solidity=1` 且旧 `solid` 键清零；同时 2 个 `env_sprite` 补齐 `sprites/light_glow03.vmt`、`rendermode=5`、`spawnflags=1`、`GlowProxySize=10`，避免默认 Start off 与代理球被灯柱几何剔除。
5. **VPK / `final_packages` 更新 PASS**：新包 113,203,025 B、SHA256 `d48b4e97febb6641a69c11ad4c555599f7cbcd19d81960aa947f56c60cfb1b78`、92 条目、全条目 CRC 通过；相对 R685 包仅替换 `maps/metro_c3.bsp`/`maps/metro_c3.nav`，新增 `materials/coord2map/neon_bar_amber.vmt/.vtf` 与 `materials/coord2map/metro_exit_sign.vmt/.vtf` 4 条，其余 86 条逐字节一致；`final_packages/metro_campaign.vpk`、`SHA256SUMS.txt`、`README.md` 已同步，其余 8 套包哈希未变。
6. **无回归边界**：官方 `trigger_finale` 链、`TruckCheck`、0x40/0x8000 属性盒、4 站位与 171/171 0x40→环带 BFS 可达、NAV 拓扑（1773 区/45 分量/最大 1714）与 R685 一致；c1/c2 canonical VMF 哈希与 R684/R685 完全相同。

## 1. 本轮做了什么

1. **Tank 入环与终局全链双探针**：在 R685 基线上取得两项 PASS 基线证据；随后完成导视实机整改，在最终版 BSP 上重新跑通终局全链探针与 Tank 定向入环探针，确保不是只在旧版地图上验收。
2. **导视视觉六轮迭代**：修复环带贴图方向/密度/厚度 → 定位出口灯箱不可见根因为灯箱埋在顶棚/梁体内 → 改用自研刷体灯箱（VTF 7.2 读取失败→升级 VTF 7.4）→ 改为灯带外侧双面挂板 → 解决 UV 相位十字接缝 → 最终 14×7u 整周期对齐，东西视角均正向可读。
3. **学习线 P0/P1 修正落地**：`coord2map.mjs` 中 10 个导视刷体全部 `solidity:"1"`；导视柱光晕改 `light_glow03` + Additive + Start on + GlowProxySize 10，并补 targetname 便于审计；`audit_static_r686.py` 同步改为审计 `Solidity=1`（VMF + BSP 双层）及光晕配置。
4. **最终构建、NAV 重烘与静态审计**：final7 重建 metro 三关（c1/c2 canonical 未变）、metro_c3 重烘 NAV 并通过 VMF 28 项 / NAV 17 项 / BSP 12 项检查。
5. **重新打包与归档**：R686 VPK 审计通过；写入 `final_packages` 与清单；创建本报告、统计 JSON、学习记录副本。

## 2. 关键设计/数据

### 2.1 导视最终几何与材质

| 项目 | 最终参数 |
|---|---|
| 环带东西竖条 | `metro_finale_guide_ring`（func_brush，Solidity=1），`neon_tube_amber`，uvScale=6/64，厚 0.3u（z=`_pz+0.3..+0.6`） |
| 环带南北横条 | 同名第二段 func_brush，`neon_bar_amber`，uvScale=6/64，厚 0.3u |
| 导视柱 | `post_w/e` 12×12×150，`metal/metalwall003a`，Solidity=1；`lamp_w/e` 14×14×46，`neon_tube_amber`，uvScale=14/64 |
| 出口灯箱 | 每柱灯带外侧 ±X 各 1 块，共 4 块 `sign_w/e_east/west`，14×7×0.5u，`coord2map/metro_exit_sign`，Solidity=1 |
| 灯箱 UV 相位 | `_signUv=2585/(512×185)`；`_signW=512×_signUv≈13.973u`，`_signH=256×_signUv≈6.986u`；`_signY0=2585`，`_signZ0=-88×_signH≈-614.81` |
| 灯箱材质 | `metro_exit_sign.vmt` 189 B（UnlitGeneric，`$surfaceprop glass`）；`metro_exit_sign.vtf` 699,264 B，VTF 7.4 RGBA8888 512×256，上下翻转存储 |
| 光晕 | 2 个 `env_sprite`：`sprites/light_glow03.vmt`、`rendermode=5`、`spawnflags=1`、`GlowProxySize=10`、`scale=3.0`、`renderamt=190`、`rendercolor 255 176 64` |
| 点光 | 2 个 `light`：`255 176 72 70`，`_distance 340`，z=`_pz+124` |

### 2.2 最终产物哈希

| 文件 | 字节数 | SHA256 |
|---|---:|---|
| `out_r686/metro/metro_c1.vmf` | 5,184,638 | `3bb050733a4e476f224c091ac2878e7476894fb276fa25485da9bd3706301a7b` |
| `out_r686/metro/metro_c1.bsp` | 15,125,020 | `7f011ad64af2437b810ca31157f0a024c7e884c8455a8d88cc516bcc924baa4d` |
| `out_r686/metro/metro_c2.vmf` | 5,159,306 | `1b1c74696bc1b624f9c807afdb0ab8433a5f825ed5dd1fd5849a4b9204f02948` |
| `out_r686/metro/metro_c2.bsp` | 15,668,668 | `b35a62feae082d85149fb54e6fdf5fb6b3f5da11e27102595bfe284b06b4a2a3` |
| `out_r686/metro/metro_c3.vmf` | 5,255,951 | `65a029ffdb654fc17a036a602f22a169facb110cd1a1185431bc0c1c0913fde9` |
| `out_r686/metro/metro_c3.bsp` | 18,113,964 | `0db5891691de6f8f45fccf37616b1b8a7f1a34a4673b15b74514b5b270a55143` |
| `out_r686/metro/metro_c3.nav` | 1,700,412 | `b67f4b5bb3eb0be8e3d4ed4e19d080d84219a67b5a289fcab853a3a2cbe47879` |
| `final_packages/metro_campaign.vpk` | 113,203,025 | `d48b4e97febb6641a69c11ad4c555599f7cbcd19d81960aa947f56c60cfb1b78` |

## 3. 静态审计（R686 final7）

- `ALL_VMF_CHECKS_PASS: True`（28/28），导视相关新增检查：`guide_entities_all_present`、`guide_brushes_solidity1`（10 个 func_brush 全为 `solidity=1` 且无旧 `solid` 键）、`guide_signs_solidity1`（4 块灯箱）、`guide_sprites_visible_config_ok`（2 个光晕）、`guide_no_trigger_outputs` 全 true。
- `NAV_KEY_OK: True`（17/17）：
  - 总览：**1773 区、45 连通分量、最大分量 1714**，与 R685/R684 拓扑基线逐项一致（`topology_same_as_old_nav=true`）。
  - 0x40 终局刷怪区：**171 区、101 平地、平地面积 1,011,875.0 u²**；z 分布 `-724:88、-722.5:18、-721:4、-719.5:20` 等；`out_of_box=13` 为 R684 起既有边界采样余量（与 R685 报告 13 一致，本轮只要求不增且 `upper=0`）。
  - 0x8000 救援属性区：**15 区全平地、z 全 -724.0、ramp=0**，`out_of_ring=0`、`room_overlap=0`。
  - 起点 0x2880：14 区；4 个登车站位（area 49/452/454/38）全部平地且带 `0x8040`；171/171 个 0x40 区 BFS 可达环带（最大 45 跳、均值 19.23 跳、170 条路线触达 0x8000）；3 件终局前补给落在 room area12、平地、0x40 内。
- `BSP_KEY_OK: True`（12/12）：BSP 内 `trigger_finale=1、game_end=0、env_outtro_stats=1、func_brush=13、env_sprite=5、func_nav_attribute_region=4`；`guide_brushes_solidity1_in_bsp=true`（10 个导视刷体 `solidity=1`）、`guide_sprites_glow_config_in_bsp=true`、`has_metro_finale_guides=true`。
- c1/c2 canonical：`c1=3bb050…1a7b`、`c2=1b1c74…2948`，与 R684/R685 完全一致。

## 4. 实机验收（均在最终版 final7 BSP 上）

### 4.1 metro_c3 终局完整链 + 25s Tank 观察窗

- 脚本：`_r686_work/r686_tank_probe.py --map metro_c3 --src-root D:\L4D2_Work\_r686_work\out_r686`
- 结果：`logs/tank_probe_result_metro_c3.json`：`ok=true, reason=finale_full_gameplay_ok, elapsed_sec=253.0, tank_probe_ok=true, tank_window_completed=true, script_errors=[]`
- 关键行：`REAL_USE_OK dt=1`；4 条 `WAVE_SPAWN`；2 条 `TANK_SEEN`（idx1 t=31 起点 `4400,2507,-723 area455`；idx2 t=92 起点 `3850,3012,-720 area4436`）；`BOTS_IN_RING t=4 inside=3/3`；`VEHICLE_READY dt=121 tanks=2 waves=4`；`BOARD_TRIGGERED t=0`；`BOARD_POS active_saved=4 abandoned_left=0`；`FINALE_WON t=2`；`OUTRO_TICK` 40 次至 `t=84`、`outro_disconnected=true`。
- Tank 观察窗：两只各 50 样本跑满 25s，100 点无 `TANK_REACH`（`tank_reach_count=0`）；Tank1 首采样 `4408,2532,-723 area455` → 末 `4677,3001,-747 area12`，min 距 318.3u；Tank2 首采样 `3870,3013,-720 area4436` → 末 `4495,3096,-747 area12`，min 距 273.1u。两只均直接进屋，符合幸存者全在终局屋时的行为，不证明也不能否定环带不可入。

### 4.2 Tank 定向入环探针（最终版）

- 脚本：`_r686_work/r686_tank_ring_probe.py --map metro_c3 --src-root D:\L4D2_Work\_r686_work\out_r686`
- 布置（仅探针脚本）：host 放官方环带点 `(3925,2625,-723.97)`（area49），3 BOT 放 `(3950,2762.5)` area452、`(4200,2762.5)` area454、`(4212.5,2612.5)` area38；`EntFire("TruckCheck","Kill")` 防提前结算；`TANK_REACH` 后保留观察余量并早停。
- 结果：`logs/tank_ring_probe_result_metro_c3.json`：`ok=true, reason=tank_ring_reach_ok, tank_reach_evidence=true, elapsed_sec=138.8, ring_reach_early_stop=true, tank_probe_ok=true, script_errors=[]`
- 入环证据：`[R686_TK] TANK_REACH idx=2 t=111 pos=4277,2668,-723:a38:az-723:d230248 ring=1 plat=1`（50 采样中在 area38 环带内、站台平地）；Tank2 采样 49 点，末次 `4236,2615,-723 area38 ring=1 plat=1`，min 距 173.9u；Tank1 采样 51 点，末次 `4207,2568,-723 area38 ring=0 plat=0`，min 距 173.9u（紧贴环带东边界外寻路但未跨入）。两只 Tank 均有真实 +USE 起终局、`tank_seen_count=2`、`tank_pos_count=100`、`script_errors=[]`。
- 与 R685 基线对比：R685 上 `tank_ring_probe_result_metro_c3_r685baseline.json` 为 `t=56 pos=4297,2649,-721 area38` PASS；最终版复测虽然入环时刻延后到 `t=111`（A* 随机寻路差异），但同样进入 area38 且血量/站位/触发链无回退。

### 4.3 导视 6 机位视觉探针（最终版）

- 脚本：`_r686_work/r686_guide_visual_probe.py`；结果：`ok=true, reason=guide_visual_ok, elapsed_sec=93.3, script_errors=[]`；截图 `_r686_work/shots/guide_*.png`。
- 逐图目检：
  - `guide_approach_east.png`：东柱金色灯带完整，柱身中部白底绿框 `< EXIT >` 正向清晰可读；背景站台蓝色站名牌正常。
  - `guide_west_post_front.png`：西柱正面 `< EXIT >` 正向清晰可读，金色灯带无梯纹。
  - `guide_approach_se.png`：东南斜视灯箱仅露窄条白绿边，符合透视；灯柱/环带正常。
  - `guide_ring_south.png`：南横条为连续平滑琥珀细线，站台砖面与黄色盲道正常，无黑黄梯格。
  - `guide_ring_west.png`：西竖条连续平滑、西南转角完整，无竖条虚线。
  - `guide_ring_north.png`：北横条位置被站台既有抬高台基遮挡，从中心看不到（残余项，未影响触发/寻路）。

## 5. 打包与 `final_packages`

- 重打脚本：`_r686_work/repack_metro_vpk_r686.mjs`；审计：`_r686_work/logs/repack_metro_vpk_r686.json`。
- 基线：R685 `metro_campaign.vpk` 111,567,066 B、SHA `468018dc…77fab`、88 条目。
- 新包：113,203,025 B、SHA `d48b4e97febb6641a69c11ad4c555599f7cbcd19d81960aa947f56c60cfb1b78`、**92 条目**、`materials/` 81 条。
- 替换：`maps/metro_c3.bsp`（18,113,964 B，sha `0db589…55143`）、`maps/metro_c3.nav`（1,700,412 B，sha `b67f4b…47879`），与磁盘成品逐字节一致。
- 新增：`materials/coord2map/neon_bar_amber.vmt`（188 B）、`neon_bar_amber.vtf`（16,604 B）、`metro_exit_sign.vmt`（189 B）、`metro_exit_sign.vtf`（699,264 B），均与仓库源文件逐字节一致。
- 未变：其余 86 条与 R685 包逐字节一致（含 c1/c2 BSP+NAV、addoninfo、其余材质）；全条目 CRC 通过、`issues=[]`。
- `final_packages`：`metro_campaign.vpk` 已替换为新包；`SHA256SUMS.txt` 仅 metro 行改为新哈希；`README.md` 标题更新为 R686，追加 R686 说明段并替换 metro 表格行；其余 8 套包哈希原样保留。

## 6. 代码与回归边界

- `repo/tool/coord2map.mjs`：R686 导视段修改：
  - 环带两段 func_brush 拆 tube/bar 材质、uvScale 6/64、厚 0.3u；
  - 10 个导视 func_brush 全部 `solidity:"1"`（修复无效 `solid:"0"`）；
  - 灯箱 4 块外挂双面 14×7×0.5u、UV 整周期相位对齐、材质 `coord2map/metro_exit_sign`；
  - 2 个 `env_sprite` 补 `targetname`、`light_glow03.vmt`、`rendermode:5`、`spawnflags:1`、`GlowProxySize:10`；2 个 `light` 补 `targetname`。
- 新增 `repo/materials/coord2map/metro_exit_sign.vmt/.vtf`。
- 未改任何触发实体/输出/属性盒尺寸/站位/官方 train/trigger_finale 链；c1/c2 canonical VMF 哈希未变；metro_c3 VMF 仅导视视觉局部变化。
- 回归边界确认：静态审计 VMF/NAV/BSP 全过；最终版终局全链与 Tank 定向入环双探针 PASS；6 机位视觉 PASS；VPK 条目审计 PASS。

## 7. 学习线与信息缺口

- **已完成**：只读学习线 `o_0004taofC32` 落盘 `_r686_study/r686_study_tank_guide.md`（41,603 B）与 `r686_study_sources.json`（21,007 B），并归档到 `reports/r686_study_tank_guide.md`、`reports/r686_study_sources.json`。其核心可执行发现：
  - **P0**：`func_brush` 无碰撞必须用 FGD 定义的 `Solidity="1"`；`solid="0"` 是无效键。本轮在旧 BSP 中核实存在无效键并已修复，最终 BSP 10/10 通过。
  - **P1**：`env_sprite` 光晕需 `rendermode=5`、`spawnflags=1`、`GlowProxySize>=10`（大于灯柱半宽 7u），且用本图已有的 `sprites/light_glow03.vmt`；已照此修正。
  - 其关于旧 `prop_dynamic exit_sign001.mdl` 朝向角度的建议因本轮改为刷体灯箱而作废；关于探针观察窗≥30s 的建议记录为下一轮可选优化（当前 25s 已在定向探针 t=111 命中，且早停保留观察余量）。
- **未完成**：R685 全量视频学习线 `o_00047nSdSak` 仍在执行（约 45%），尚无落盘报告；本轮未伪造、未将其计入完成项，后续轮次继续追踪或重派只读学习线。
- **其他战役遗留**：本轮 grep 发现 `coord2map.mjs` 其他战役 builder 中亦存在若干 `func_brush` 用 `solid:"0"` 的历史写法（不在 R686 改动范围）；建议下轮做只读审计 + 分战役评估是否统一改为 `Solidity=1`，避免潜在实心导视/装饰刷体问题。

## 8. 验收门槛对照

| 门槛 | 要求 | 结果 |
|---|---|---|
| 学习线 | 至少一条只读学习线并落盘 | PASS：`o_0004taofC32` 完成并归档（P0/P1 已落地修正）；视频线 `o_00047nSdSak` 未完成单列 |
| Tank 专项 | 终局全链不破坏 + Tank 入环证据 | PASS：final7 全链 PASS；final7 定向探针 `TANK_REACH idx=2 area38` PASS |
| 导视目检 | 6 机位实拍并按需整改 | PASS：灯箱正向可读、环带平滑；北横条遮挡列为残余 |
| 无碰撞 | 导视不参与碰撞/NAV | PASS：10 个 func_brush `Solidity=1`（VMF+BSP 双层审计） |
| 官方链/属性盒 | trigger_finale/TruckCheck/0x40/0x8000 不回退 | PASS：静态 28+17+12 项全过；1773/45/1714、0x40 171/101/1,011,875 u²、0x8000 15 平地 |
| 打包 | VPK 审计 + `final_packages` 更新 | PASS：92 条、CRC 全过、86 条未变、4 条新增、2 条替换；`final_packages` 已更新 |
| 隐私/提交 | 本地提交不推送，提交前隐私复扫 | 见提交记录与隐私扫描日志 |

## 9. 遗留与下一批候选

1. **北侧环带地贴被站台台基遮挡**：可考虑把北横条改为两段可见翼条（避让既有抬高台基）或放至台基顶面；需先实测台基表面高度，属于视觉精修，不影响功能。
2. **视频全量学习线 `o_00047nSdSak`**：仍在执行；下轮收集其落盘结果或重派小范围只读视频学习线，避免大任务长期挂起。
3. **全战役 `solid:"0"` 历史写法审计**：只读扫描其余战役是否有 `func_brush` 使用无效键；若有，制定低风险修复批次（每次改动仅实体键，避免触碰 canonical 已验收哈希）。
4. **出口灯箱第二次实拍补强**：可加“平台中心看东柱西面”机位，验证东柱西向板（-X 面）在平台内侧正向可读（当前 west_post_front 已验证西柱东面，construction 对称但未实拍东柱西面）。

## 10. 证据文件索引

- 构建/NAV：
  - `_r686_work/logs/build_metro_r686_final7.log`
  - `_r686_work/logs/nav_metro_c3_r686_final7.log`
  - `repo/reports/r148_campaign_metro.json`
  - `repo/reports/navgen_metro_c3_20261230-015919.json`（final7 第二遍对齐报告）
- 静态审计：
  - `_r686_work/audit_static_r686.py`
  - `_r686_work/logs/static_audit_r686_final7.stdout.log`
  - `_r686_work/logs/static_audit_r686.json`
- 实机探针：
  - `_r686_work/logs/guide_visual_result_metro_c3.json`、`guide_visual_r686_final7.stdout.log`、`guide_visual_console_metro_c3.log`
  - `_r686_work/logs/tank_probe_result_metro_c3.json`、`tank_probe_r686_final7.stdout.log`、`tank_probe_console_metro_c3.log`
  - `_r686_work/logs/tank_ring_probe_result_metro_c3.json`、`tank_ring_probe_r686_final7.stdout.log`、`tank_ring_probe_console_metro_c3.log`
  - R685 基线备份：`tank_probe_result_metro_c3_r685baseline.json`、`tank_ring_probe_result_metro_c3_r685baseline.json`
  - 截图：`_r686_work/shots/guide_{approach_east,approach_se,west_post_front,ring_south,ring_north,ring_west}.png`
- 打包：
  - `_r686_work/repack_metro_vpk_r686.mjs`
  - `_r686_work/logs/repack_metro_vpk_r686.json`
  - `_r686_work/original/metro_campaign_r685.vpk`（R685 基线备份）
  - `final_packages/metro_campaign.vpk`、`SHA256SUMS.txt`、`README.md`
- 学习：
  - `_r686_work` 外同级：`_r686_study/r686_study_tank_guide.md`、`_r686_study/r686_study_sources.json`
  - 仓库归档：`repo/reports/r686_study_tank_guide.md`、`repo/reports/r686_study_sources.json`
- 统计：`repo/reports/r686_metro_c3_tank_guide_visual_stats.json`

## 11. 信心指数与未验证项

- 总体信心：**9.1 / 10**。
- 未验证/限制：
  1. 视频全量学习线 `o_00047nSdSak` 仍在执行，无最终报告；本报告不引用其任何未落盘结论。
  2. VPK 审计为全条目 CRC + 源文件逐字节核对；实机探针使用与 VPK 内逐字节相同的 loose BSP/NAV/材质文件，未另做仅挂 VPK 的全流程实机（与 R685 打包验收口径一致）。
  3. 北环带地贴被既有站台台基遮挡，仅影响北侧导视线可见性，不影响触发/NAV/玩法。
  4. 2 个光晕 `env_sprite` 的加法混合亮度在白天站台截图中不单独量化，仅确认键值配置与 BSP 收录正确；如需强化可后续调 `scale/renderamt` 并对比截图。