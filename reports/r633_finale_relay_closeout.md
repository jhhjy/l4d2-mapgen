# R633 六类 18 图终局 relay / 换关链路静态复核与受影响旧 BSP 重编收口报告

日期：2026-12-26（本机 Windows 环境）
范围：六类 18 图最终交付 VMF/生成器链路静态审计；对 5 张受影响交付图（`city_c1/c2/c3`、`metro_c1/c2`）完成修复、重编、NAV 对齐、字典核验、门禁与发布 VPK 重打。
数据总表：`reports/r633_finale_relay_closeout_stats.json`；审计脚本：`tool/r633_finale_relay_audit.py`；审计台账：`reports/r633_finale_relay_audit.json`（修复后）、`_r633_work/audit_before_rebuild.json`（修复前基线）。

---

## 1. 验收判据与结果

| 队列验收项 | 结果 | 证据 |
|---|---|---|
| ① 18 图现存最终 VMF/生成器输出逐一静态核查 `FinaleTrigger→FinaleRelay` 链与 `Finale*` `StartDisabled`，出 18 行台账 | 完成：修复前 **13 PASS / 5 FAIL**，修复后 **18 PASS / 0 FAIL** | `reports/r633_finale_relay_audit.json`、`_r633_work/audit_before_rebuild.json` |
| ② 对存在 `FinaleRelay.StartDisabled=1`/等价断链的图列影响与重编清单 | 完成：锁定 5 图与三类根因（见第 2 节） | 本报告第 2 节、基线台账 `affected` |
| ③ 受影响且属交付六套 VPK 的图完成重编+NAV+字典+门禁并更新对应 VPK | 完成：5 图全部重编/烘焙/字典修复/NAV 对齐/门禁 100 分；city、metro 两套 VPK 重打且 `ALL_MATCH=True` | 第 3–4 节、`r633_finale_relay_closeout_stats.json` |
| ④ 报告/统计/STATE/QUEUE/精确提交更新 | 完成：本报告 + 统计 JSON + STATE/QUEUE 更新 + 精确提交 | 本报告、`autopilot/STATE.md`、`autopilot/QUEUE.md` |

修复前基线（`audit_before_rebuild.json`，共 18 图）：
- `changelevel_trigger` 8 图：6 PASS / 2 FAIL（`metro_c1`、`metro_c2` 终局输出 `changelevel credits`，期望分别 `metro_c2`、`metro_c3`）。
- `finale_relay` 4 图：1 PASS / 3 FAIL（`island_c3` PASS；`city_c1/c2/c3` 均 `FinaleRelay StartDisabled=1` 且无 Enable 入边；`city_c3` 另缺 `TruckProp`、`TruckPath01/02`，`TruckEngine.target=TruckPath01` 悬空）。
- `maze_exit` 3/3 PASS、`bridge_exit` 3/3 PASS；`island_c1/c2`、`wheat_c1–c3`、`metro_c3` 等 8 图 `changelevel_trigger` 合格。
- 修复后 `reports/r633_finale_relay_audit.json`：`all_pass=true`，`changelevel_trigger 8/8`、`finale_relay 4/4`、`maze_exit 3/3`、`bridge_exit 3/3`。

---

## 2. 根因与修复

### 2.1 city_c1 / city_c2：旧 VMF 残留 `FinaleRelay StartDisabled=1`
- 现象：R626 旧最终 VMF 的 `FinaleRelay` 带 `"StartDisabled" "1"`，而 `FinaleTrigger` 只发 `Trigger` 不发 `Enable`，Source 引擎会忽略禁用 relay 的 `Trigger`，终局链路在运行时断链。
- 根因：当前 `tool/coord2map.mjs` 已在 R618 移除该行（`FinaleRelay` 只由 `FinaleTrigger` 驱动，不应初始禁用），但 R626 旧产物是残留旧口径。
- 修复与最小性：用当前生成器按 R626 原参数（seed 2001 oval / 2002 h，夜景参数不变）重生成并注入 16 点 cubemap。与 R626 旧 VMF 逐行 diff：`city_c1` 仅删除 1 行 `"StartDisabled" "1"`（484,000→483,999 行）；`city_c2` 同样仅删除 1 行（454,675→454,674 行）；其余内容逐位一致。`finale_east` 车道判定采用 legacy 模式，节点坐标完全沿用旧口径。

### 2.2 city_c3：宽形状终点贴边导致载具撤离链出界丢实体
- 现象：旧 VMF 缺 `TruckProp`、`TruckPath01`、`TruckPath02`；`TruckEngine.target=TruckPath01` 悬空。
- 根因：`mapShape=wide` 的 `RECT` 东界 `x=4724`，旧版固定 `tx=ex+360=5004.41`，`endRoomCenter=(4644.41,3009.11)`。`path01=5004.41`、`path02=4846` 超出可玩区被点实体过滤；`TruckProp` 在界外/埋实体被 `propClamp` 剔除；`TruckCheck` 也在玩家不可达区。
- 生成器修复（`tool/coord2map.mjs`，中文注释）：
  1. 非海岛/非灯塔终局先在终点周围做净空车道搜索：`inRegion` 采样 6 节点及每段中点（含两侧 96u 净空），并用 `occAt` 避建筑；第一候选严格复刻旧版正东口径（阈值 `legacyStep>4u` 以兼容 c1/c2 贴近东缘的 31.4u/17.5u 小步长），通过则逐位复用旧坐标；否则在 8 方向 × 半径 360/420/480/540 × 步长 158.4→96u 中选第一条完整净空直线。
  2. `city_c3` 搜索结论 `mode=auto_lane`：起点 `(4286.41, 3009.11)`，方向正西 `(-1,0)`，步长 `158.4u`；6 个节点全部落在可玩区内：`4286.41 / 4128.01 / 3969.61 / 3811.21 / 3652.81 / 3494.41`（y 均为 3009.11，z=471，`TruckProp` origin z=487）。
  3. 新 VMF 实体复核：`TruckProp`（`startdisabled=1`，由 `FinaleRelay` 启用）、`TruckPath01–06` 全部存在；`TruckPath06` `OnPass→FinaleRelay2.Trigger`；`TruckEngine.target=TruckPath01`；`FinaleRelay` 无 `StartDisabled`；`FinaleTrigger→FinaleRelay`、`FinaleRelay→TruckCheck/ReturnBlock/ReturnNav`、`TruckCheck→FinaleRelay2→FinaleEnd` 全链路 checks 全 `true`。
  4. 生成统计新增 `finaleRoute` 字段（模式/起点/方向/步长/节点数），便于后续回归核对。

### 2.3 metro_c1 / metro_c2：冷生成脚本漏传 `--next-map`
- 现象：R629/R630 最终 VMF 的 `finale_end_trigger.OnStartTouch → finale_endcmd.Command` 均为 `changelevel credits`，c1/c2 战役无法进入下一关。
- 根因：`coord2map.mjs` 已支持 `--next-map`（`changelevel ${opt.nextMap || "credits"}`），战役构建器 `tool/build_type_campaign.ps1` 已对 c1/c2 自动传 `--next-map`（关卡表 `Next` 字段）；仅 R629/R630 的一次性冷生成脚本未传该参数，属脚本调用遗漏而非生成器/构建器缺陷。
- 修复：对三图最终 VMF 做唯一精确字节替换并记录哈希（`_r633_work/metro/patch_metro_nextmap.json`）：
  - `metro_c1`：`finale_endcmd,Command,changelevel credits,0,-1` → `changelevel metro_c2`（替换 1 处）。
  - `metro_c2`：同样替换为 `changelevel metro_c3`（替换 1 处），保留 R630 降灯终版内容。
  - `metro_c3`：末关保持 `changelevel credits`，原样复制（SHA256 不变）。
- 二进制 BSP 复核（字典修复后）：`metro_c1.bsp` 含 1 处 `changelevel metro_c2`、0 处 `changelevel credits`；`metro_c2.bsp` 含 1 处 `changelevel metro_c3`、0 处 `changelevel credits`；`metro_c3.bsp` 含 1 处 `changelevel credits`。

---

## 3. 重编、NAV、字典与门禁

### 3.1 city 三图（重生成 → 正式编译 → cubemap 烘焙 → NAV 对齐）

| 图 | 新 VMF B | 编译 prebake BSP B | 烘焙后正式 BSP B | 最终 NAV B | 编译墙钟 s | 烘焙 s | Gate | city 探针 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| city_c1 | 11,118,622 | 46,020,788 | 65,865,496 | 9,371,796 | 465.5 | 22 | 100 分 / 24 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO | 16/16 PASS |
| city_c2 | 10,460,543 | 42,393,336 | 62,238,316 | 17,581,327 | 311.9 | 20 | 100 分 / 24 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO | 16/16 PASS |
| city_c3 | 12,327,880 | 34,484,016 | 54,329,000 | 11,155,126 | 300.8 | 21 | 100 分 / 24 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO | 16/16 PASS |

- cubemap 烘焙：复用 R626 已验证的 `bake_city_r626.ps1`，三图均 `sample 16/16 DONE=True`，结束时 `COPIED_BAKED_TO_WORKDIR`；烘焙后 BSP 均含 `stringtable_dictionary`（字节标记 2 处）。
- NAV：几何未变，沿用 R627 已终审的单连通剪枝拓扑，仅用 `tool/r512_nav_patch_bspsize.mjs` 同步 `bsp_size` 头（日志 `_r633_work/city/logs/final_nav_align_city_cN.log`：c1 `65,865,516→65,865,496`、c2 `62,238,336→62,238,316`、c3 `54,328,448→54,329,000`）；未用旧几何 NAV 冒充新几何 NAV。
- 门禁实拍沿用 R626 54 机位（`_r626_work/shots/city/city_cN` key54+elev12）：本次改动仅不可见终局实体/链路及 `StartDisabled` 行，几何/光照/可见模型未变；c3 `TruckProp` 初始 `startdisabled=1` 隐藏，不改变实拍画面。四步收尾均 exit=0，日志 `_r633_work/city/logs/finalize_city_r633.log`。

### 3.2 metro 三图（修补 VMF → 正式编译 → 引擎字典回写 → NAV 对齐）

| 图 | 最终 VMF B | 编译 BSP B | 字典修复 BSP B | 最终 NAV B | 编译墙钟 s | 字典增量 B | Gate |
|---|---:|---:|---:|---:|---:|---:|---|
| metro_c1 | 4,917,493 | 14,630,944 | 16,124,328 | 1,361,092 | 106.6 | 1,493,384 | 100 分 / 23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO |
| metro_c2 | 4,863,542 | 14,780,980 | 16,274,364 | 1,280,257 | 108.2 | 1,493,384 | 100 分 / 23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO |
| metro_c3 | 4,942,716 | 14,847,088 | 16,340,472 | 1,550,536 | 106.8 | 1,493,384 | 100 分 / 23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO |

- 字典修复：沿用 R629 已验证的“松散地图加载→F10 切图卸载回写”批处理（适配路径 `_r633_work/dictfix/r633_dictfix_batch.ps1`，日志 `batch_stdout_r633.log` / `batch_retry_stdout_r633.log`）；三图 `SWITCH_TARGET=True dict=True`，最终 BSP `stringtable_dictionary` 标记 2 处；所有 9 个 addons VPK 在批处理前后均恢复（`HOLD=0`、`VPK_RESTORED=9`）。
- 批处理首跑中 c1 修复后锚点 `maps/metro_c1.bsp` 被移走导致 c2/c3 切图报 `metro_c1 not found`；保留 c1 产物作锚点、以 `-Maps metro_c2,metro_c3` 续跑后全部成功（首跑失败产物移入 loose_archive，未丢失）。
- NAV 复用 R629/R630 终审单连通拓扑，仅对齐 `bsp_size` 头（c1/c2/c3 头旧值本就与字典修复后 BSP 等字节：`16,124,328 / 16,274,364 / 16,340,472`）。
- 门禁实拍沿用 R627（c1/c3）与 R630 降灯终版（c2）key66；仅终局命令字符串变化，几何/光照未变；补齐旧几何 sidecar `.gen.stats.json` 后消除 3 项 UNKNOWN，三图均 100 分。

### 3.3 六图 NAV 连通性终审（`r494_nav_gate.py`）

| 图 | areas | components | main_share | outside | 判定 |
|---|---:|---:|---:|---:|---|
| city_c1 | 6,388 | 1 | 100.0% | 0 | PASS |
| city_c2 | 8,531 | 1 | 100.0% | 0 | PASS |
| city_c3 | 6,761 | 1 | 100.0% | 0 | PASS |
| metro_c1 | 1,591 | 1 | 100.0% | 0 | PASS |
| metro_c2 | 1,514 | 1 | 100.0% | 0 | PASS |
| metro_c3 | 1,685 | 1 | 100.0% | 0 | PASS |

证据：`_r633_work/nav_gate_r633.json`（6/6 PASS，退出码 0）。

---

## 4. 发布 VPK 重打与六包汇总

打包器：`tool/r631_pack_final_campaigns.py`；`map_paths()` 已切换到 R633 新产物（city 新 `gen/city_cN.{vmf,bsp,nav,assets}`；metro 新 VMF、字典修复 BSP、对齐 NAV + 原 R629/R630 assets）。命令：`python tool\r631_pack_final_campaigns.py --only city,metro`（退出码 0，自动备份旧 stage/VPK 为 `stage_bak_20261226_1600*` / `vpk_bak_20261226_1600*`）。

| 类型 | VPK 字节 | 条目 | ALL_MATCH | conflicts / resolved | missing_texture_refs |
|---|---:|---:|---|---|---:|
| city | 441,593,190 | 146 | True | 0 / 2 | 0 |
| metro | 109,220,468 | 83 | True | 0 / 2 | 0 |
| **六包合计** | **1,113,486,240** | **412** | **6/6 True** | 0 / — | 0 |

- 其余四包（island 221,995,888 B / wheat 195,461,327 B / maze 96,450,065 B / bridge 48,765,302 B）未改动，`six_pack_summary_r631.json` 同步更新。
- 合计较 R618 六包 1,113,485,728 B 增加 512 B；条目数保持 412。
- SHA256 与逐包明细见 `_r631_pack/six_pack_summary_r631.json` 与 `r633_finale_relay_closeout_stats.json`。

---

## 5. 变更文件与后续影响

- 仓库代码：
  - `tool/coord2map.mjs`：新增终局净空撤离车道搜索与 `finaleRoute` 统计；c1/c2 legacy 兼容、c3 auto_lane；全部中文注释。
  - `tool/r633_finale_relay_audit.py`：新增 18 图终局/换关链路静态审计器（可重复运行，退出码 0=全过）。
  - `tool/r631_pack_final_campaigns.py`：`map_paths()` 切换到 R633 最终产物路径（中文注释）。
- 仓库报告：`reports/r633_finale_relay_audit.json`、`reports/r633_finale_relay_closeout.md`、`reports/r633_finale_relay_closeout_stats.json`。
- 历史快照保留：R626/R629/R630 原 VMF/BSP/NAV 未覆盖；R633 新产物集中在 `_r633_work`（city 三图 `gen/`，metro `metro/` + `dictfix/bsp` + `nav`），重打旧 stage/VPK 已备份，无永久删除。
- 生成器后续口径：city 经 `build_type_campaign.ps1` 或 `coord2map.mjs` 正常生成即带修复后的终局布点；metro 构建器已自动传 `--next-map`，不会复现 credits 误写。旧冷脚本仅作历史证据保留。
- 未受影响 13 图未重编：审计全 PASS，且 `six_pack_summary_r631.json` 对应四包哈希/体积未变；符合“逐图证据充分则不改旧包”的最小回归原则。

---

## 6. 证据路径索引

- 审计：`reports/r633_finale_relay_audit.json`、`_r633_work/audit_before_rebuild.json`、`_r633_work/build_r633_stats.py`。
- city：`_r633_work/city/logs/compile_city_r633_summary.txt`、`compile_all_r633.log`、`bake_all_r633.log`、`finalize_city_r633.log`、`final_gate_city_cN.json`、`final_nav_align_city_cN.log`；各图 `cN/final/{drawings_r633.json,nav_gate.json,city_probe_r633.json}`。
- metro：`_r633_work/metro/patch_metro_nextmap.json`、`logs/compile_metro_r633_summary.txt`、`finalize_metro_r633.log`、`final_gate_metro_cN.json`、`final_nav_align_metro_cN.log`；`_r633_work/dictfix/logs/batch_stdout_r633.log`、`batch_retry_stdout_r633.log`。
- NAV 连通：`_r633_work/nav_gate_r633.json`。
- 打包：`_r631_pack/six_pack_summary_r631.json` 及 `_r631_pack/{city,metro}/*.vpk`。

*本报告数字均来自上述 JSON/日志/文件实际读取；`r633_finale_relay_closeout_stats.json` 由只读脚本自动汇总。*