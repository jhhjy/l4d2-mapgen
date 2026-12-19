# R571h：维保楼梯净空修复 + 天台 NAV 打通（city_c1/c2/c3）

日期：2026-12-20（夜间无人值守续跑）

## 1. 问题定案

R571g 探针 `X3` FAIL：city_c3 主分量覆盖 8/9 层、天台（world z≈2703）无任何 NAV area。
根因不是引擎 NAV 采样，而是 `tool/lib/city_tower.mjs` 内两处实体几何与维保楼梯冲突：

1. `buildRealFacade` 的 9F+ 4 道装饰楼板（z=1296/1584/1872/2160）原为整片满铺（±784），
   直接横切 R1/R2/R3 坡道与 P1/P2 平台（净空 0 乃至负值），玩家不可能走到天台。
2. 北/东两面内衬（`sLiner`，±728 附近）纵向切断北环带 R1/R2/P1 与东环带 R3/P0/P2/P3。

## 2. 修复内容（主代理裁定，按质量优先口径）

- 按各层实际穿越范围在 9F+ 装饰楼板切洞（`cutRects`，留 10–20u 安全边）：
  - `z=1296`：`[-260,496]–[400,648]`（R1 穿板段）
  - `z=1584`：`[-790,496]–[-240,790]` + `[-240,640]–[-70,790]`（P1 平台 + R2 起步）
  - `z=1872`：`[350,640]–[514,790]`、`[514,500]–[790,790]`、`[630,-280]–[790,500]`（R2 顶段 + P2 + R3）
  - `z=2160`：`[630,-280]–[790,45]`（R3 穿板段）
- 取消北/东内衬（与维保楼梯冲突），保留南/西内衬；玻璃外皮与 guardGlass 仍封闭。
- 副作用（正向）：北/东立面透过玻璃可直见楼梯坡道与楼板开洞，立面进深更真实，不再是均匀反光贴片感。

## 3. 三图重建与验证

三图均重新生成 → `build_stage_compile.ps1` 编译 → `r511_make_navharness.ps1` 夹具编译 → `r511_navharness_run.ps1 -Dedicated -KeepLoose` 生成新 NAV → `r512_nav_patch_bspsize.mjs` 对齐 bsp_size → 部署游戏目录。

| 图 | seed | solids | BSP 字节 | NAV 字节 | areas | comps | main% | outside | 天台主分量 area |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| city_c1 | 2001 | 7759 | 36,631,432 | 15,343,601 | 8317 | 70 | 97.02% | 248 | 121（另有孤立 1） |
| city_c2 | 2002 | 7619 | 35,513,732 | 14,972,742 | 8258 | 74 | 97.17% | 234 | 129（另有孤立 1） |
| city_c3 | 3004 | 7599 | 35,550,488 | 14,602,735 | 8413 | 74 | 97.27% | 230 | 129（另有孤立 1） |

- 三图 brushAudit：`dupPlanes=0 / boundsOut=0 / badIds=[]`。
- 三图 `gate.ps1`（带 5 站实拍）：**QUALITY_SCORE=85**，PASS 21 / NOT_MET 0 / UNKNOWN 1（仍为 qprobe 缺失导致 roof.flat_ratio UNKNOWN）/ INFO 1。
- NAV 严口径 `r494_nav_gate.py` 因城市图 70–74 个装饰/室内孤立块仍 FAIL（同 R571g 口径，如实记录）；主连通率 97.0–97.3% ≥95% 达标。
- 天台 NAV：三图 world z>2600 均出现 122–130 个 area，且主分量占 121–129 个；以 c3 计 max z=2719.28，天台 z=2703.03。
- `r564_city_probe.py`（city_c3）：**PASS 14/16（UNKNOWN 1 / FAIL 1）**，`X3 PASS`（主分量覆盖 9/9 层，缺：无）；`P10` 仍 FAIL（gate=85 且 require gate=100，源于 qprobe 缺失，属已知外部依赖），`P11` UNKNOWN（--elev-probe off）。

## 4. 实拍与目检

- city_c3：`shots\facade5h`（FirstSec 72，5 站按计划顺序落名正确）+ `shots\roof1`（天台单站）。
  - 目检：仰视/南立面可见 9F+ 玻璃后楼板开洞与楼梯坡道斜线，进深真实；天台单站画面确认站在 P3 天台平台（水池/尖塔/围栏/城市天际线可见），无穿模/掉出世界。
  - 说明：`shots\roof6` 为 FirstSec 60 抢拍失败样本（游戏/相机链尚未就绪，前三张停留在 hero 画面）；已弃用，判定为拍摄参数问题，非几何问题，正式复验一律 FirstSec 72。
- city_c1：`shots\facade5h` 5 站均 ok（`bridge_in` 暗 44% 为旧机位朝向问题，与 R571g 一致，非回归）。
- city_c2：`shots\facade5h` 5 站均 ok（`bridge_in` 朝地面为旧机位问题；一张右上角含 Steam 提示角标，不影响曝光判定）。

## 5. 证据路径

- 代码：`tool/lib/city_tower.mjs`（R571h 修改）、`tool/make_nav_polys.py`（新，nav→连通分量 polys）、`tool/r564_city_probe.py`（nav_parser 回退，兼容 --nav-polys）。
- c1：`D:\L4D2_Work\_r571h_c1\{gate_r571h.json, nav_gate.json, nav_polys.json, shots\facade5h\run_wide.json, preview\contact_facade5h.jpg}`；生成目录 `_r571h_c1\gen`。
- c2：`D:\L4D2_Work\_r571h_c2\{gate_r571h.json, nav_gate.json, nav_polys.json, shots\facade5h\run_wide.json, preview\contact_facade5h.jpg}`；生成目录 `_r571h_c2\gen`。
- c3：`D:\L4D2_Work\_r571h_c3\{gate_r571h.json, nav_gate.json, nav_stats.json, nav_polys.json, city_probe_r571h.json, city_probe_r571h.md, shots\facade5h\run_wide.json, shots\roof1\run_wide.json, preview\contact_facade5h.jpg, preview\s_roof1.jpg}`；生成目录 `_r571h_c3\gen`。
- 游戏目录当前 `sgmb_city_c1/c2/c3.bsp/.nav` 均为 R571h 正式版（尺寸见上表）。

## 6. 未收尾项（下一批）

- qprobe.py/navtool.py 缺失导致 gate 卡 85、P10 FAIL 与 roof UNKNOWN（需补离线探针，不改阈值）。
- P11 电梯实拍序列（≥6 张）。
- 216 机位 plan 尚未按 R571h 塔心/NAV 重算；旧 `bridge_in` 两图机位需重排。
- c1/c2 天台单站目检未拍（NAV 数字已证明连通，视觉待补）。
- F1 大堂橱窗后裸墙/白板、广场配楼、街道界面密度继续美术精修。
