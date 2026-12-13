# R511 收口（2026-12-11）：HDR 版本字定案 —— R507 之后的 15 图其实进不了游戏

## 一句话

R507 的「LDR 单遍 + HDR 块补齐」把 **LDR 的数据版本字一并搬进 HDR 槽位**，引擎按错版本解析 `WORLDLIGHTS_HDR`，15 张图全部被 `Host_Error: Invalid worldlight lump version!` 顶回主菜单。本轮修掉 `tool/bsp_ldr_to_hdr.mjs`，重建 15 图，**15/15 版本字合格、15 图里 14 张实测可加载**（例外 metro_c3 见下）。

## 怎么发现的（A4 撞出来的）

按长路线 P1 的 A4 起 navgen，第一张 `all15_island_c1` 就进不去图，游戏 `console.log` 末尾是：

```
---- Host_NewGame ----
Can't use cheat cvar fog_start ...
Host_Error: Invalid worldlight lump version!
```

把同一张图的 lump 表与「-both 时代、游戏内确实能加载」的成品（cruise r474a c1/c2/c3、r498 c2/c3）逐项对比，问题立刻现形：数据字节一致，但 lump 表 off+12 的 fourCC（数据版本字）全错。

## 根因（实测值对照）

| lump | 含义 | 引擎期望 | R507/R510 产物 |
|---|---|---|---|
| 51 | LEAF_AMBIENT_INDEX_HDR | 0 | 1 |
| 53 | LIGHTING_HDR | 1 | 2 |
| 54 | WORLDLIGHTS_HDR | **1** | **0** ← 报错点 |
| 55 | LEAF_AMBIENT_LIGHTING_HDR | 1 | 0 |
| 58 | FACES_HDR | 0 | 1 |
| 57 | XZIPPAKFILE（弃用） | 1 | 0 |

原实现的关键三行：`data = lumpData(buf, src); dataVersion = src.version; dataFourcc = src.fourcc;` —— 把 LDR 块的版本字原样搬过去。R507 当时只核对了「数据逐字节相同」，没核对版本字，所以质量闸门漏过了这一层。

## 修复

`tool/bsp_ldr_to_hdr.mjs`：

- 新增 `HDR_FOURCC`（51→0、53→1、54→1、55→1、58→0）与 `EMPTY_FOURCC`（57→1），补齐时按表写 HDR 自己的版本字；
- 新增 `checkHdrVersions()`，`--check` 输出 `header_ok / hdr_bad`；
- `--ensure` 的幂等判据从「数据相同」改为「数据相同 **且** 版本字正确」，因此对已经补过但版本字错的旧产物可以**只改头部**修复（字节数不变）；
- 写完回读同时校验数据与版本字，任一不合格即非 0 退出。

回归证明（只改头、不动数据）：`_r511\navsrc\island\all15_island_c1.bsp` 修复前后均为 **15,309,148 B**，`repaired_version_only: true`。

## 验收（可核对）

1. **A/B 加载对照**（`D:\L4D2_Work\_r511\load_smoke.jsonl`）：
   - R510 原产物 `all15_maze_c1` → `loaded=False, host_error="Host_Error: Invalid worldlight lump version!"`（7.2 s）
   - R511 修复后同图 → `loaded=True`（16.9 s）
2. **版本字全检**：15/15 `--check` 返回 `equal` 且 `header_ok=true`，0 个 lump 不匹配。
3. **15 图重建**：`D:\L4D2_Work\_r511\build_run1.log` —— 5/5 类成功，总耗时 **13 分 21 秒**，批次 `20261211-060032`；编译日志 leak / Error / FATAL / `Fell out of small block heap` 均为 **0**。
4. **加载冒烟**（`tool/r511_load_smoke.ps1`，纯读 console，不发按键）：**14/15 loaded=True，0 个 Host_Error**，单图 17–59 s。
5. 现役清单 `reports/build_manifest.json` 已指向本批（`out_root=D:\L4D2_Work\_r511\build`、15 张图、batch `20261211-060032`）。

## 唯一例外：metro_c3 报 stringtable 字典缺失

- `all15_metro_c3` 冒烟两次（150 s / 320 s）都不出 `Map:` 行，console 末尾固定为
  `Map all15_metro_c3 missing stringtable dictionary, don't ship this way!!!`
- 对照：把 **R510 的 metro_c3 只修版本字**（不重建）后冒烟 → `loaded=True`（17.5 s）。
- 结论：与版本字无关，是本轮新布局独有的单图问题（BSP 内 ASCII 检索 `stringtable` / `.dct` 均 0 命中，来源未定），**单列跟进**，不阻塞本轮定案。

## NAV：本轮仍 0/15，且卡在环境而不是代码

navgen 的键控在这台机器的当前会话里完全失效，三级证据：

| 证据 | 结果 | 含义 |
|---|---|---|
| `CFG_EXEC_SEEN` | True | `+exec navgen285_<map>.cfg` 被引擎读到 |
| `SENDINPUT_EVENTS` | 0 | `SendInput` 直接被系统拒（UIPI/会话限制） |
| `KEY_ECHO_SEEN` | False（SendInput 与 keybd_event 两条路都试过） | 键一个都没进游戏 |
| `FOREGROUND_OK` | True | 窗口焦点回读是好的，所以不是「抢不到前台」 |

另外试了把 `+sv_cheats 1 +nav_generate +nav_save` 挂到启动命令行（`-NavCmdline`）：地图能加载，但 nav_generate 在关卡装载完成前就执行，console 只留一句 `The nav mesh needs a full nav_analyze`，没有产出 `.nav`。

→ 结论：**需要用户在场、桌面未锁定时再跑**。给下一轮的准备已就位：`tool/r511_navgen_batch.ps1`（逐图编排、退出码与体检判定入总账）+ `nav_generate_map.ps1` 的 `-NavCmdline` / SendInput 双通道。

## 风险与下一步

- 本轮只验到「能加载」，没有画面（截图需交互会话）；雾/光照观感仍待实拍。
- metro_c3 字典缺失需单独立案（优先查 pakfile 内嵌资源与 `-stringtable` 相关 vbsp 参数）。
- 新增闸门建议：**任何构建批次必须附 load smoke**（14/15 这类结果要直接进验收表，不能只看编译日志）。

## 定版复核（干净重建 build_final，2026-12-11 06:42 起）

前一轮的「14/15」结论作废，原因是混合批污染：`D:\L4D2_Work\_r511\build` 里 island×3 / wheat×3 / highrise c1-c2 被 06:16 那次全量重建覆盖。另起 `D:\L4D2_Work\_r511\build_final` 干净重建后复核结果如下。

- 产物：15/15 BSP 齐全，无中间产物（metro_c2 14,087,964 B、metro_c3 13,200,228 B，此前 4,470,784 B 的中间件已被成品替换）。清单 `D:\L4D2_Work\_r511\build_final.json`，batch `20261211-064207`，已覆盖写入 `reports\build_manifest.json`。
- 版本字：15/15 `bsp_ldr_to_hdr.mjs --check` = `equal` 且 `header_ok=true`，`header_bad=0`。
- 编译日志：`build_final.log`（14 次 vbsp）与 `build_final_resume.log`（3 次 vbsp，metro 类）合计 leak 0、Error/FATAL/`Fell out of small block heap` 0。
- 加载冒烟（`D:\L4D2_Work\_r511\load_smoke.jsonl`，15 条）：**15/15 loaded=True，0 个 Host_Error**。耗时 16.9–39.4 s，`all15_metro_c2` 29.7 s、`all15_metro_c3` 16.9 s。
- 结论修正：`all15_metro_c3` 的 `missing stringtable dictionary` 在干净重建后不再复现，归因为混合批里该图带的中间/串批产物，不是布局缺陷；此前「R510 版只修版本字可加载」的对照仍成立，但不再需要单列立案。
- 构建耗时口径：build_final 由两段组成（首段 06:27–06:38 产 14 图，续段 2 分 0 秒仅 metro 类真编 119 s、其余四类类型级缓存命中），**不宣称单一连续耗时**。
