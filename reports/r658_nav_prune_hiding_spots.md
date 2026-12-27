# R658 修复 `nav_prune_orphans.py` 裁剪后 `Missing Hiding Spot` 告警

日期：2026-12-28（Asia/Shanghai）
范围：`cruise_c2`、`cruise_c3` 两图 NAV 裁剪修复与 `cruise_c1` 回归；源码改动 `tool/nav_prune_orphans.py`（+56/−1，全中文注释）；新增报告与统计 JSON。
结论性质：**R658 队列目标已完成并可复核**——根因定位到 L4D2 引擎源码 `CNavArea::PostLoad` 解析遭遇路径 `SpotOrder` 时找不到被裁剪掉的全局唯一 HidingSpot ID；裁剪器改为按保留区现有隐藏点过滤 `SpotOrder`、重写 `spot_count` 并加源/输出双向自检。`cruise_c2/c3` 重新裁剪后遭遇路径隐藏点悬空引用由 **237/27 → 0/0**，区域数、几何、连通、可见性、隐藏点本体和遭遇端点均保持不变；新 VPK 38/38 条目 CRC 通过；实机进 `cruise_c2/c3/c1` 三图 console 复测 **`Missing Hiding Spot = 0 / 0 / 0`**、`Corrupt navigation = 0`、致命错误模式 0、存活检查均 `true`，三张 1280×720 实拍均为真实游戏内画面。

数据总表：`reports/r658_nav_prune_hiding_spots_stats.json`（由只读收集器汇总事实文件，缺失记 null 不补零）。原始证据根：`D:\L4D2_Work\_r658_work`。

---

## 1. 用户要求、主代理裁定与子代理建议

- **用户要求（队列 R658 验收判据）**：① 定位 HidingSpot 引用问题并在裁剪器修复（中文注释）；② `cruise_c2/c3` 重新裁剪并核对 NAV 文件字节/连通性保持不变或更优；③ 重打包/最终门禁/实拍 console 复测告警=0 且不引入崩溃；④ 报告 + 隐私复扫 + 本地提交。
- **主代理裁定**：
  1. **根因裁定**：问题在 R655 裁剪器删除了孤立区的 HidingSpot 记录，却原样保留其余区域 `SpotOrder` 中指向这些隐藏点的 5 字节引用；不是区域 ID 重编号问题，也**不能把隐藏点 ID `0` 当空值跳过**（ID `0` 属于保留区，是真实有效引用）。修复必须在通用裁剪器内完成，不能以保留孤岛连通域绕过。
  2. **修复边界**：只过滤悬空的 `SpotOrder` 引用并收缩 `spot_count`，不删除整条遭遇路径（`encounters_removed=0`），不改区域几何/连接/可见性/继承可见性/区域编号逻辑；增加源 NAV 校验与输出自检，异常直接拒绝写盘。
  3. **NAV 头 BSP 字节同步**：R656 最终 BSP 比旧 NAV 头记录的 `bsp_size` 大 280 B（`c1` 实际 10,512,472 / 旧头 10,512,192；`c2` 10,333,716 / 旧 R656 NAV 10,333,436；`c3` 10,209,312 / 旧 R656 NAV 10,209,032）。严格打包器会校验 NAV 头 offset12..15 等于 BSP 实际字节数；本轮仅同步这 4 字节头字段，不改变 NAV 区域数据与尺寸，再走严格打包。
  4. **打包与实拍口径**：复制 R656 构建目录生成 `_r658_work/out_cruise_build_r658`，不覆盖 R656 原目录；仅替换新 NAV 并同步三图 NAV 头后重打包。实机测试复用 R656 夹具：临时保管 13 个正式 addons、只装本轮 VPK、**不敲任何键盘按键**、进入地图并等待 18 秒至真实游戏内画面后先读 console 预检、再用 `capture-game.ps1` 抓窗口图；测试后恢复原 addons/addonlist。
  5. **证据诚实性**：5 秒等待的首次尝试只拍到加载界面，已归档至 `_r658_work/staged/attempt1_20261228_041328/`，不作为最终实拍证据；最终采用 18 秒等待的运行，三张截图逐张 Read 目检。console 中既有引擎/输入法/脚本性能等非致命行（如 `SCRIPT PERF WARNING`、`Commentary` 缺文件、`Can't recreate dictionary ... not be writable`、`ChromeHTMLController`）与 R656/R657 同期存在，不计入 `Missing Hiding Spot`/致命错误；本报告只宣称该 NAV 告警归零且无新增崩溃。
- **子代理建议**：本轮未派子代理，无子代理建议。

---

## 2. 根因定位（源码级）

- 本地 L4D2 源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main`：
  - `game\server\nav_mesh.cpp` 第 2920–2942 行：`HidingSpot::Save/Load` 每条记录为 **17 字节**（`u32 m_id` + 3×`float` 位置 + `u8 flags`），隐藏点 ID 全局唯一；加载时不会按区域重新映射 ID。遭遇路径中的 `SpotOrder` 每项为 **5 字节**（`u32 id` + `u8 t`），只保存隐藏点 ID 与顺序字节。
  - `game\server\nav_file.cpp` 第 737–747 行：`CNavArea::PostLoad()` 对每条 `SpotEncounter` 的每个 `SpotOrder` 调用 `GetHidingSpotByID(order->id)`，为 NULL 时输出 `CNavArea::PostLoad: Corrupt navigation data. Missing Hiding Spot` 并置 `error = NAV_CORRUPT_DATA`。
- 旧 R655 裁剪器的行为：丢弃孤立区时连带删除这些区内的 HidingSpot 记录，但保留其余区域的遭遇路径 `spots_raw` 原始字节。被裁隐藏点 ID 仍留在 `SpotOrder` 中，引擎 `PostLoad` 解析即报错。旧 R655/R656 实机 console 告警数精确等于这些悬空引用数（`cruise_c2=237`、`cruise_c3=27`）。
- 本轮只读结构复核（`_r658_work/validate_nav_r658.py` → `logs/nav_validate_r658.json`）事实表：

| 图 | 源 raw 区/隐藏点 | 源 raw 遭遇 spot 引用（悬空） | 旧 R656 区/隐藏点 | 旧 R656 遭遇 spot 引用（悬空） | 旧悬空唯一 ID | 新 R658 遭遇 spot 引用（悬空） | 减少引用 |
|---|---:|---:|---:|---:|---|---:|---:|
| cruise_c2 | 1468 / 524 | 15,068（0） | 1166 / 347 | 13,480（**237**） | 8 个：`46,47,108,109,266,267,288,319` | 13,243（**0**） | 237 |
| cruise_c3 | 1257 / 453 | 11,138（0） | 930 / 262 | 9,592（**27**） | 4 个：`18,208,367,407` | 9,565（**0**） | 27 |

- 说明：旧 R655 日志 `_r655_work\logs\console_after_cruise_c2_20261227_183756.log` 与 `..._c3_20261227_183930.log` 均数出 237/27 条 `Missing Hiding Spot`；R656 的 `cruise_reset_console.log`/`cruise_ch3_console.log` 同样为 237/27，`cruise_success_console.log`（c1）为 0。源 raw NAV 自身遭遇引用悬空数为 0，证明问题由裁剪引入而非引擎/源数据损坏。
- `cruise_c2/c3` 区域本身也保持：源 raw 连通分量 56/51、主分量占比 79.43%/73.99%；旧 R656 与新 R658 均 **1 个连通分量、主分量占比 100%、outside=0**，区域数 1166/930 未变。

---

## 3. 裁剪器修复：`tool/nav_prune_orphans.py`

改动位置（`git diff --stat`：`56 insertions(+), 1 deletion(-)`，全中文注释）：

1. **源 NAV 强校验**：在保留区计算前遍历全部区域 `hs_chunks`，确认 HidingSpot ID 全局无重复；逐条验证源遭遇路径 `len(sraw) == sc*5` 且每个 `SpotOrder` 的隐藏点 ID 均存在于源隐藏点集合，否则直接抛错拒绝裁剪。
2. **过滤 `SpotOrder`**：由保留区 `hs_chunks` 构造 `kept_hs_ids`；对每条遭遇路径按 5 字节步进逐个检查 `u32` 隐藏点 ID，只保留 ID 在 `kept_hs_ids` 的完整 5 字节块（含 `t` 字节），同步重写 `spot_count` 与 `spots_raw`；所有 `SpotOrder` 被滤空时保留空遭遇路径，结构等价于引擎常见空列表。新增统计字段 `encounter_spot_refs_removed`。
3. **输出自检**：写盘前再用 `read_nav_struct(tmp)` 解析输出 NAV，确认：隐藏点 ID 无重复；所有遭遇路径起终点区域 ID 存在；`spot_count*5 == len(sraw)`；每个 spot 引用均存在于输出隐藏点集合；任一失败拒绝写盘。
4. 保留原有区域重编号、连接/可见性重映射、继承可见性归零、`ladder_count==0`、单连通域/outside/ID 连续/bsp_size 不变等校验；未改变裁剪器对 BSP 头的透传逻辑，头同步由打包前独立步骤完成。
5. `python -m py_compile tool\nav_prune_orphans.py` 通过。

---

## 4. 重新裁剪、结构复核与 NAV 头同步

### 4.1 新裁剪 NAV 与旧版对比

证据：`_r658_work\logs\prune_cruise_c2.json`、`prune_cruise_c3.json`、`logs\nav_validate_r658.json`（`all_pass=true`，两图 10 项检查全 true）。

| 图 | 旧 R656 NAV B | 新 R658 NAV B | 字节差 | 区域数 | 连通/主占比 | 隐藏点数（唯一） | 遭遇路径条数 | 新 SHA256 |
|---|---:|---:|---:|---:|---|---:|---:|---|
| cruise_c2 | 838,525 | 837,340 | −1,185（−237×5） | 1166（不变） | 1 / 100% | 347（347） | 17,332（不变） | `f73686f7d52a8df60d1ecf29b82f3fd888d98f3bc15443613f0a780c90891e41` |
| cruise_c3 | 624,755 | 624,620 | −135（−27×5） | 930（不变） | 1 / 100% | 262（262） | 14,340（不变） | `8bfb76dd9fbf35784aa98890a30125c4f5b2ef9948c3c82fe2b6b2da5de8f9b8` |

- `validate_nav_r658.py` 对比旧 R656 NAV 与新 R658 NAV 的 10 项检查均为 true：区域数相同、几何字段摘要相同、四方向连接摘要相同、可见性摘要相同、隐藏点计数/ID 列表/原始字节摘要相同、遭遇路径条数与端点签名相同、新悬空引用=0、源 raw 悬空引用=0、新 NAV 单连通分量、主占比 1.0。
- 裁剪报告字段：`cruise_c2` `encounters_removed=0`、`encounter_spot_refs_removed=237`、`visibility_entries_trimmed=18279`、`inherit_visibility_zeroed=0`；`cruise_c3` `encounters_removed=0`、`encounter_spot_refs_removed=27`、`visibility_entries_trimmed=16733`、`inherit_visibility_zeroed=0`。

### 4.2 打包前 NAV 头 BSP 字节同步

证据：`_r658_work\logs\nav_header_sync_r658.json`（仅修改头 offset12..15 的 4 字节，其余字节断言完全不变）。

| 图 | 实际 BSP B | 新裁剪输出旧头 BSP 值 | 最终 NAV 头 BSP 值 | NAV B | 同步前 SHA256 | 同步后 SHA256 |
|---|---:|---:|---:|---:|---|---|
| cruise_c1 | 10,512,472 | 10,512,192 | 10,512,472 | 918,374 | `563f10ee705ae7636d6ad6547d8c18f52e6ca26ad15bca36fbed4f813744865b` | `c2d894c09c25325e95080c68c0357bd6d51b98206d24bf942c7a3c3e58891995` |
| cruise_c2 | 10,333,716 | 10,331,428 | 10,333,716 | 837,340 | `fecfe91cd3bcc72635cdfc80c9f352be897d12c893d51e755f9ecfbb2fb5bbef` | `f73686f7d52a8df60d1ecf29b82f3fd888d98f3bc15443613f0a780c90891e41` |
| cruise_c3 | 10,209,312 | 10,207,024 | 10,209,312 | 624,620 | `c2613fe3734c8bc0e99fde1ca71f6d16dd8db8e09dbbb9c6d76b81178930ca71` | `8bfb76dd9fbf35784aa98890a30125c4f5b2ef9948c3c82fe2b6b2da5de8f9b8` |

- `cruise_c1` 未重新裁剪，仅同步 NAV 头 4 字节，文件尺寸保持 918,374 B；`cruise_c2/c3` 同步了 `out_cruise_build_r658` 与 `_r658_work/nav` 两份副本。旧 R656 原目录与其 VPK 未被本轮修改，保留作对照。

---

## 5. 重打包与 VPK 终检

- **构建方式**：`shutil.copytree` 复制 `_r656_work\out_cruise_build_r656` 为 `_r658_work\out_cruise_build_r658`，替换 `cruise_c2/c3.nav` 并同步三图 NAV 头，再通过 `build_type_campaign.ps1 -ReuseArtifacts -Package` 严格打包。
- **打包日志**：`_r658_work\logs\package_cruise_r658.log`，退出码 0，`##PROG|100|三关战役完成（3/3）`；三关 BSP 大小 c1 `10,512,472` / c2 `10,333,716` / c3 `10,209,312` B，状态均 `REUSED`，VMF/材质/脚本资产校验缺失 0。
- **新 VPK**：`_r658_work\out_cruise_build_r658\cruise_campaign.vpk`，**41,848,575 B**（旧 R656 `41,849,895 B`，差 **−1,320 B**），**38 条目**；整包 SHA256 `86b5b648818da31a614c4b11fd0beda1a0d9b2f873388b5c684af7170f12dff0`。
- **VPK 终检**：`_r658_work\verify_vpk_r658.mjs` → `logs\verify_vpk_r658.json`，退出码 0：
  - 38/38 条目 CRC 通过；条目数 38 vs 旧 38，`countDelta=0`；全部 BSP 魔数 `VBSP`；
  - 构建目录/VPK 关键条目对比 `compared=7, mismatch=0`；VPK 内 `cruise_c2/c3.nav` SHA256 与最终裁剪 NAV 完全一致（`navMatchesFinalPruned` 两图均 true）；
  - 与旧 R656 VPK 逐条目 SHA 对比差异仅 3 个 NAV，其余 35 条目一致：

| 差异条目 | 旧 R656 字节/SHA256 | 新 R658 字节/SHA256 | 差异性质 |
|---|---|---|---|
| `maps/cruise_c2.nav` | 838,525 / `f61bad6dcab1c7f347e009133e0d86b8c899226a0b710886bf6025460cbb1c09` | 837,340 / `f73686f7d52a8df60d1ecf29b82f3fd888d98f3bc15443613f0a780c90891e41` | 去 237 条 spot 引用 + 头同步 |
| `maps/cruise_c3.nav` | 624,755 / `6de4910b957277a3ad222d3c931cb567341c8e2ae989caf5839e9986456304b3` | 624,620 / `8bfb76dd9fbf35784aa98890a30125c4f5b2ef9948c3c82fe2b6b2da5de8f9b8` | 去 27 条 spot 引用 + 头同步 |
| `maps/cruise_c1.nav` | 918,374 / `563f10ee705ae7636d6ad6547d8c18f52e6ca26ad15bca36fbed4f813744865b` | 918,374 / `c2d894c09c25325e95080c68c0357bd6d51b98206d24bf942c7a3c3e58891995` | 仅头 4 字节同步 |

- 说明：`build_type_campaign.ps1` 打包过程按既有行为覆盖了未跟踪的 `reports/r148_campaign_cruise.json`；该文件不属于本轮提交范围，最终提交明确排除。

---

## 6. 实机 console 复测与实拍目检

- **夹具脚本**：`_r658_work\run_console_retest_r658.py`（全中文注释）。流程：先确认无 `left4dead2/vbsp/vvis/vrad` 残留进程 → 备份 `addonlist.txt` 与 `console.log` → 把 `left4dead2\addons` 下 13 项临时移到 `_r658_work\addons_hold_20261228_041501` → 只安装 `r658_console_test.vpk`（即新 `cruise_campaign.vpk`）→ 依次启动 `cruise_c2`、`cruise_c3`、`cruise_c1`（`-insecure +sv_lan 1 -console -game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay +sv_cheats 1 +map <map> coop`）→ `Map:` 行出现后等待 **18 秒**至真实游戏内 → 读 console 预检 → `capture-game.ps1 -Once -OutDir <shots> -MaxShots 1 -KeepShots 100` 抓窗口图 → 再读 console + 存活检查 → 杀进程存档 → 全部结束恢复原 addons/addonlist。
- **安全/规则遵守**：全程无键盘输入、无 `setpos`、无游戏内 `screenshot` 命令；截图由 PrintWindow 抓窗口 DC，不写入游戏 `screenshots` 目录；每张图在确认 console 无告警/致命错误后才抓图；测试后 addons 恢复 **13/13**，addonlist 不含 `r658`，残留进程 `[]`。
- **最终复测结果**（`_r658_work\logs\console_retest_r658.json`，`all_pass=true`）：

| 地图 | 进图成功 | console 行数 | `Missing Hiding Spot` | `Corrupt navigation` | 致命模式命中 | 抓图后仍存活 | 实拍 PNG | 字节 | 旧 R656 对应告警 |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| cruise_c2 | true | 74 | **0** | 0 | `[]` | true | `_r658_work\shots\cruise_c2_r658.png` | 2,053,157 | 237（`cruise_reset`） |
| cruise_c3 | true | 74 | **0** | 0 | `[]` | true | `_r658_work\shots\cruise_c3_r658.png` | 2,190,571 | 27（`cruise_ch3`） |
| cruise_c1（回归） | true | 74 | **0** | 0 | `[]` | true | `_r658_work\shots\cruise_c1_r658.png` | 1,966,468 | 0（`cruise_success`） |

- 每图最终 console 文件：`_r658_work\logs\console_cruise_c2_r658.log`、`console_cruise_c3_r658.log`、`console_cruise_c1_r658.log`；三份均包含 `Map: cruise_cX`、`Players: 1 (0 bots) / 4 humans`，无 `Missing Hiding Spot`/`Corrupt navigation`。
- **主代理逐张 Read 目检**：
  - `cruise_c2_r658.png`：室内走廊/休息区实景，天花板、墙面、桌椅、地面、HUD 与持手枪视角清晰，画面正常；
  - `cruise_c3_r658.png`：仓库/房间实景，卷帘门、绿植、桌柜、地面与 HUD 清晰，画面正常；
  - `cruise_c1_r658.png`：甲板与灯塔实景，红白灯塔、3 名队友、黄黑警示条与 HUD 清晰，画面正常。
  三张均非加载界面、非黑屏、非崩溃退出画面；无一帧出现引擎报错弹窗。
- **首轮 5 秒尝试的透明披露**：`_r658_work\staged\attempt1_20261228_041328\` 保存了 5 秒等待的 3 张加载界面截图与旧日志（当时 console 告警同样 0/0/0）；由于截图只到「载入中」界面，主代理裁定不把它作为最终实拍证据，改用 18 秒等待重跑并覆盖最终 `shots/` 与 `logs/console_retest_r658.json`。

---

## 7. 证据、隐私复扫、提交边界与遗留

- **证据根**：`D:\L4D2_Work\_r658_work`；关键文件：
  - 裁剪/复核：`nav\cruise_c2.nav`、`nav\cruise_c3.nav`、`backup_nav\cruise_c2_r656.nav`、`backup_nav\cruise_c3_r656.nav`、`validate_nav_r658.py`、`logs\{prune_cruise_c2.json,prune_cruise_c3.json,nav_validate_r658.json,nav_header_sync_r658.json}`；
  - 打包/VPK：`out_cruise_build_r658\cruise_campaign.vpk`、`verify_vpk_r658.mjs`、`logs\{package_cruise_r658.log,verify_vpk_r658.json}`；
  - 实机：`run_console_retest_r658.py`、`logs\{console_retest_r658.json,console_cruise_c1_r658.log,console_cruise_c2_r658.log,console_cruise_c3_r658.log}`、`shots\cruise_c{1,2,3}_r658.png`；
  - 统计汇总：`_r658_work\collect_r658_stats.py` → `reports\r658_nav_prune_hiding_spots_stats.json`（40,730 B）。
- **隐私复扫**：对本轮 3 个提交文件（`tool\nav_prune_orphans.py`、`reports\r658_nav_prune_hiding_spots.md`、`reports\r658_nav_prune_hiding_spots_stats.json`）扫描用户目录路径、账户名、邮箱、密钥/令牌等敏感模式，结果与命中明细见 `_r658_work\logs\privacy_scan_r658.json`（**0 命中**；不把门禁 token、用户目录或本机账户名写入提交物）。
- **提交边界**：只暂存本轮 `tool\nav_prune_orphans.py` 与新增报告/统计 JSON；不加入既有未跟踪的 `reports\r148_campaign_*.json`，不 push，不清空回收站、不永久删除文件（所有临时夹具只移动/归档）。提交后核对 `git status --short` 仅剩余既有未跟踪 r148 JSON。
- **进程与夹具清理**：测试后确认无 `left4dead2/vbsp/vvis/vrad` 进程；正式 `addons` 13 项全部恢复，`addonlist.txt` 恢复原内容；`addons_hold_*` 内仅剩备份文件与空目录，保留作审计。
- **遗留/风险（如实披露）**：
  1. 本轮只重打了 `cruise` 独立战役包；R656 原构建目录/旧 VPK 原样保留，后续若使用 cruise 战役包应指向 `_r658_work\out_cruise_build_r658\cruise_campaign.vpk`。
  2. `cruise` 三张实拍只为 console 回归抓帧（18 秒等待进图），不是多机位全量视觉复拍；R658 未改动 BSP/美术/光照，几何与 R656/R657 一致，视觉回归以既有 R656/R657 证据为准。
  3. 本轮未对全 18 图重新执行 NAV 裁剪；`nav_prune_orphans.py` 已加源/输出校验，若未来对其他图运行裁剪会自动阻断悬空引用。
  4. 队列现状：R658 完成后无 READY/TODO 项；R634 仍为历史 BLOCKED（`credits` 512 VPK 问题已由 R635 原生 `game_end` 方案替代），另见 `QUEUE.md` 记录。