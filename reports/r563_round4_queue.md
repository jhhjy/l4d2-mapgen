# R563 队列推进（2026-12-16 晚 20:36–21:5x）：city_c3 / island_c1 / maze / wheat / metro

按用户 20:30 指令的 5 项队列，单实例串行、每项 20 分钟时间盒。记录每项结论、数据来源、下一步。
环境：Steam 客户端 20:40 重启后重登（见 `r563_steam_fix.md`），之后全链无 STEAMAUTH。

---

## 1) city_c3 D3_u 低位灯（20:36–20:51，15 min）— 失败，未破 40 线，已回退

- 依据上轮定性（D3 机位上方 z[427,447] 压顶板挡住 z=520/600 的灯），把 D3 侧两盏灯从 z=520 挪到 z=340/380（相机 (-4512.5,1150,303) 正上方，同竖井敞空），`coord2map.mjs` 5438–5460 行 `_r563FillPts`；D6 两盏不动。
- `batch15.ps1 -Only 3`（20:37:32 → 20:50:25，773 s）：36/36 帧、无 STEAMAUTH。
- `gate_full.json`（generated 20:50:25）：counts 22 PASS / **1 NOT_MET** / 1 INFO，score 92.5，unknown 0。
  - 唯一 NOT_MET：`shot.too_dark(mean>=40)` → `city_c3_shot_D3_u_-4512.5_1150.0_303.0_上.png` mean **37.97**（第二/三轮：39.69 / 37.84）；D3 其余五向 81–107，D6_b 85.77。
  - group_mean 105.38，worst_over 0.1154（限 0.25），nav 0.9852（areas 8289）。
- 结论：低位灯无效（±2 摆动属自动曝光噪声量级），**"同层被挡"假设不成立**。看实拍图（`shots\b1` 的那张已归档，见下）：D3_u 画面 60% 是抬头看到的深色底面（压顶板底面/深色体块），灯加在下方也没抬起来。
- 已回退 `coord2map.mjs` 到第二轮 4 盏 @160 配置（`node --check` exit 0）。
- 证据：`_r563_final\city_c3\gate_full.json`、`shots_b1_score.json`；本轮 shots 归档 `_r563_archive\city_c3_shots_round4_lowlight\`；锁归档 `stale_locks\batch_lock_organizer_city_r4_done.txt`。
- 下一步建议：D3_u 的内容本身（深色底面）靠加灯不行，需改那个体块的材质/几何或用补光以外的办法（如给该面换更亮材质/加自发光），或重新评估该机位。

## 2) island_c1（20:52–21:02，10 min）— 失败：新地形参数产出退化楔形，引擎拒载

- island 代理用第二轮改动（`terrainFeature` 95→150）跑 `batch15.ps1 -Only 7`：生成→编译完成，**gate_static 60 分，pass 18 / NOT_MET 2 / UNKNOWN 3**。
  - `vbsp.dup+bounds+notloaded=0` → **NOT_MET，bounds=1**（Brush 19532，`nature/dirt_ext_01` 地形土坡楔形，岛西部 x[-747,-573] y[-107,87] z[643,721]）；
  - `visual.family_ok≥5` → NOT_MET，4 类（缺 glass）；
  - nav/曝光/暗片 UNKNOWN（阶段未走到）。
- 引擎侧：`Map coordinate extents are too large!!` 拒载（vbsp 给近退化平面补 ±99,999 封口面 → world 包围盒越界）。nav 未重生成（`navgen\island_c1.gen.nav` 仍是 18:42 旧件），实拍未执行。
- 结论：featureM 150 的改法把第一轮修好的 bounds 又打回来了；原 nav 0.9487 / 4 暗片的问题没有变化（未复测）。
- 证据：`_r563_final\island_c1\gate_static.json`、`island_c1.vbsp.log`；报告 `r563_island_c1_fix.md` 第 9 节。
- 下一步：生成侧收口退化地形/路肩楔形（不能只靠 sanitize 事后删，本轮漏 1 把）；修干净再复测。

## 3) maze_c1（21:04–21:17，13.5 min）— nav 挂死已解；gate_full 21/24，剩 2 条实拍

- `batch15.ps1 -Only 13`（21:04:06 → 21:17:32，806 s）：
  - 静态 60 分，not_met 0。
  - **nav：areas 8103，edges 35265，comps 82，main_ratio 0.973 → PASS**（旧 VPK 遮蔽的根因已在上轮修掉）。
  - 36 帧，整组 mean 68.9 → **gate_full 92.5，counts 21 PASS / 2 NOT_MET / 1 INFO**。
  - NOT_MET ①：`shot.overexposed<=0.25` → **worst 35.12%**（`maze_c1_shot_D1_b_-450.0_250.0_545.0_后.png`，该帧 mean 213.24）；
  - NOT_MET ②：`shot.too_dark(mean>=40)` → **暗片 4/36**：D4_b 37.91、D4_u 38.14、D6_l 37.55、D6_u 34.54。
- maze_c2 / c3 未跑（时间盒到点）。
- 证据：`_r563_final\maze_c1\gate_full.json`；`reports\evidence\r563_maze_nav\round4_*.json`；报告 `r563_maze_nav_fix.md` 第 10 节。
- 下一步：c2、c3 同链（`-Only 14/15`）；maze_c1 过曝 + 4 暗片（曝光控制/机位朝上朝下）。

## 4) wheat 平地全黑（21:00–21:32）— **根因找到并修好，wheat_c1 gate_full 100 分 / not_met=0 全绿**

- 离线实验（详见 `r563_wheat_flat_black_rootcause.md`）：
  - 平地 delete hay001 地块 → lightdata 3.19%（无效）；
  - **平地 + ±2u 棋盘微起伏（256u 周期）→ lightdata 非零 81.24%、Bounce #1 RGB(836092,569329,339323)**（与"非平地"85.04% 同量级）→ 根因是"高度严格同一常数"。
- 代码：`coord2map.mjs` flat-ground 块加 `_fgJit`（**仅 opt.farm 生效**，city/maze 的平地几何不动），`node --check` exit 0。
- 全链复核 `batch15.ps1 -Only 10`（21:19:06 → 21:31:16，694 s）：
  - **nav main_ratio 0.9837**（areas 1346 / comps 16）→ PASS（平地前 0.738/0.744 已修好）；
  - 36 帧，group mean **108.03**，最暗 **47.23**，最曝 **1.38%**，**暗片 0/36**；
  - **gate_full：24 项 pass 23 / not_met 0 / unknown 0 / info 1，quality_score 100**（`_r563_final\wheat_c1\gate_full.json`，generated 21:31:41）。
  - 插曲：batch15 没清旧 shots（13:59–14:07 的 31 个文件）→ 首算 66 帧、notmet=1；移旧帧到 `_r563_archive\wheat_c1_shots_stale_1359\` 后重跑 shot_score+gate.ps1 得 100 分，`batch_status.jsonl` 追加修正行（带 note）。
- 下一步：wheat_c2 / c3 用同一代码跑 `-Only 11`、`-Only 12`（预期同样恢复；c3 之前 25.32% 过曝待复核）。

## 5) metro（第 3 轮，20 分钟时间盒）— 失败：收窄底板后 nav 0.7403，劣于基线 0.8769，已回退

- 改动：全图铺满底板收窄到"站厅包络 + 隧道 L 形走廊（半宽 TW+40=160）"；静态编译无泄漏、无 bounds。
- 静态 `gate_static.json`（`_r563_recheck\build_r3\`）：counts 21 → PASS 14 / NOT_MET 1 / UNKNOWN 5 / INFO 1；
  - mat.dominant **25.49% PASS**（基线 46.76%）；top3 61.57%、distinct 23、family 5 类、roof 0%、determinism 3/3；
  - `light.brush_luma` 零 **4.8% / 纯黑 65 / 17760 面 PASS**（基线 19.1%/1624；第二轮 44.8%/2806 的回归确系填充遮挡，本轮消除）；
  - 唯一静态 NOT_MET：`geometry.door_clear` qprobe min=18.0u/2 门（缺 sidecar；全链 auth=56，Δ 遗留）。
- 引擎 nav：**main_ratio 0.7403 NOT_MET**（areas 3439 / comps 38 / main 2546）——站厅 A→B 西南、C 月台、D 西侧竖条孤立，隧道连接被切断；劣于基线 0.8769（5321/36）。
- 未跑全链实拍（时间盒硬停）：fog.end / shot.too_dark / D2 暗片未取。
- 已整段回退 `coord2map.mjs`（`node --check` 通过，残留 0；阈值未动）；锁归档 `stale_locks\batch_lock_metro_r3_2142.lock`。
- 证据：`_r563_recheck\build_r3\gate_static.json`、`nav_stats_r3.json`、`metro_c1.gen.nav`、`gen_r3\metro_c1.vmf`、`probe19_navr3.py`；报告 `r563_metro_fix.md` 第三轮。
- 下一步：先在基线用 VMF 探针核对隧道底板/侧壁拐角衔接再定口径（接缝断裂根因未坐实）；空地孤立分量不再走几何收窄地板。

---

## 本轮结束时的代码状态（`coord2map.mjs`，`node --check` exit 0）

- **已落盘且已验证**：farm 平地 ±2u 微起伏 `_fgJit`（仅 `opt.farm`）→ wheat_c1 gate_full 100。
- **已落盘未验证**：island `terrainFeature` 95→150（会把 bounds 打回来，需修退化楔形后再跑）。
- **已回退**：city D3 低位灯（回第二轮 4 盏 @160）；metro 收窄底板（回全图铺地）。
- 现场：无 left4dead2 / vbsp / vvis / vrad 进程，`.batch_lock` 无残留。