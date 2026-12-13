# R517 残留治理总账（裁定 56 / 57）

> 口径：**只报告 + 只搬不删**。本文件不写"已清理"这类结论；每条都要能对上实际文件/进程，并给复查命令。
> 唯一判据来源：`reports\r517_criteria.json`（本文件不改判据）。
> 本文数字有效期：**2026-12-13 17:20 起**；之后新增残留请另起条目，不要覆盖历史。

---

## 一、进程残留

### 1.1 现存清单（2026-12-13 17:20 实测）

| 项 | 实测值 | 取证命令 |
|---|---|---|
| `left4dead2.exe` 进程数 | **0** | `@(Get-Process -Name left4dead2 -ErrorAction SilentlyContinue).Count` |
| 端口 27015 / 27005 占用 | **无** | `Get-NetTCPConnection -LocalPort 27015,27005` |
| 最近一个实例 | PID 25968，17:07:14 起，`+map r517_legH_light`；17:14 前后自行退出 | `Get-CimInstance Win32_Process -Filter "Name='left4dead2.exe'"` |

### 1.2 今日 force_kill 记账

| 次数 | 时刻 | PID | 谁做的 | 清残三项是否齐全 |
|---|---|---|---|---|
| 1 | 2026-12-13 17:02 前后 | 12836 | p0_seq 线（硬杀，未走三级） | **否**（当时无此规程，端口与 homedir 未回验） |

- 本日起强制：凡 `force_kill` 必写 `run.json`（`abort_reason` / 时间 / 端口回验），并记入本表。
- **判据**：同一自然日内 force_kill >3 次 → 判"启动方式有系统性问题"，回头查启动参数（`+sv_cheats` 位置、`-insecure`、`+sv_lan`、`-homedir`），不许继续杀下去。

### 1.3 已采取动作（工具落地）

| 工具 | 作用 | 实测结果 |
|---|---|---|
| `tool\r519_assert_single_instance.ps1` | 起游戏前的单实例闸门：查进程 + 查 27015/27005，任一不干净退出码 1 | CLEAN 分支实测 exit 0；NOT CLEAN 分支用 `-Ports 445` 实测 exit 1（`原因：端口占用：445`） |
| `tool\r519_stop_instance.ps1` | 退出三级降级：一级 `CloseMainWindow()`（等 90 s）→ 二级 `Stop-Process` 无 `-Force`（等 15 s）→ 三级 `-Force` + 清残三项 | "PID 不存在"分支实测 exit 0 并写 `run.json`（`abort_reason=already_gone`）；三级真跑未发生（本日无卡死实例） |

### 1.4 判据（写死）

1. 起任何游戏进程前必须 `r519_assert_single_instance.ps1` 退出码 0，否则不许起；
2. 退出一律走 `r519_stop_instance.ps1` 的三级路径，**不许直接 taskkill**；
3. 三级强杀后必须：① 查 27015/27005（30 s 重查）② 只清本次 `-RunDir` 内锁/句柄文件（清单落 `locks_to_clean.txt`，按偏好不直接删）③ 写 `run.json`；缺一不算完成；
4. `PORT_STUCK` 是唯一允许"停下来等人"的状态。

### 1.5 复查命令

```powershell
& "C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r519_assert_single_instance.ps1"
Get-CimInstance Win32_Process -Filter "Name='left4dead2.exe'" | Select-Object ProcessId,CreationDate,CommandLine
Get-NetTCPConnection -LocalPort 27015,27005 -ErrorAction SilentlyContinue
```

---

## 二、文件残留

### 2.1 现存清单

| 位置 | 数量 / 体积 | 说明 |
|---|---|---|
| `_r517` 全域 `.bak*`（治理前） | **65 个 / 198.00 MB** | `light_test\` 同一份 VMF 有 4 个 `bak_r517_legH_*`（其中 2 个各 3,494,532 B） |
| 已搬入 `_r517\_archive\bak\20261213\` | **58 个 / 187.94 MB** | 映射表：`_archive\bak\20261213\_move_map.tsv`（原相对路径 → 新名 → 字节） |
| 仍在工作目录 | **7 个** | 4 个 `light_test\r517_legH_light.vmf.bak_r517_legH_20261213-164922/165817/170340/170654`；3 个 `reports\.bak_r517_p0seq_20261213-170224/171022_*` —— 均为**在跑线的活文件**，跑完即搬 |
| `_r517\_runs\` | 已建（0 GB） | 每次实验独立目录 `_runs\<日期_主题_序号>\`，产物全在里面 |
| `repo_heavy\reports` 内 `.bak` | 8 个 | 报告类备份，按同一规则（>90 分钟）后续搬入 `_archive\bak\<日期>\` |

### 2.2 已采取动作

- 建 `D:\L4D2_Work\_r517\_archive\bak\20261213\`、`D:\L4D2_Work\_r517\_runs\`；
- 搬移 58 个 `.bak*`（**只搬不删**，保留原名 + 时间戳，扁平化时用 `__` 表示原目录分隔）；
- 保留 7 个在跑线活文件，**不做抢占式搬移**（避免搬走别的线正在引用的备份）。

### 2.3 判据

1. 工作目录（`_r517\*` 与 `repo_heavy\reports`）**不许留 `.bak`**；备份统一进 `_archive\bak\<日期>\`；
2. 每次实验独立 `_runs\<runid>\`，结束写 `status.json`（PASS/FAIL/ABORT + 一句原因 + 关键数字）再决定归档或丢弃；
3. 归档只搬不删；真要删一律送回收站（用户长期偏好，禁 `Remove-Item` 硬删）。

### 2.4 复查命令

```powershell
# 工作目录是否还有 .bak 残留（应为 0，除在跑线活文件）
Get-ChildItem -LiteralPath 'D:\L4D2_Work\_r517' -Recurse -File -Filter '*.bak*' |
  Where-Object { $_.FullName -notlike '*\_archive\*' } | Select-Object FullName,Length,LastWriteTime
# 归档总量
(Get-ChildItem -LiteralPath 'D:\L4D2_Work\_r517\_archive' -Recurse -File | Measure-Object Length -Sum).Sum/1MB
```

---

## 三、结论残留

### 3.1 现存清单（已作废但仍在文档/会话里的结论）

| 编号 | 旧结论 | 状态 | 替代结论（证据） |
|---|---|---|---|
| C1 | `light_test` 的 `Map coordinate extents are too large` 崩溃"未解"，怀疑 `func_detail` 平面外推 | **[作废 2026-12-13]** | `console.log` L731→L770：`Host_NewGame on map r517_legH_light` → `Creating dictionary` → `Map: r517_legH_light` → 重载 lightmap，**进图成功**；L522/L524 那次崩是旧构建。现 clean 版 BSP `r517_legh_light.bsp` **147,880 B** 可进图 |
| C2 | "坐标超界"是顶点问题 | **[作废 2026-12-13]** | `probe_bsp_bbox.py` 实测：p0_bypass `X -4321..4321 / Y -4321..4321 / Z -256..6944.5`；legH `X -400..1400 / Y -1000..1000 / Z 0..560`，**超大点 0 个** |
| C3 | "NAV 体积异常"（我方应削 nav 字节） | **[作废 2026-12-13]**（此前已撤回） | `reports\r517_learn_nav_census.md` §三 行 45–50：官方 .nav 最大 **14.82 MB**（c3m2_swamp，5680 区），我方最大 **9.25 MB**（c1m1_highrise，5797 区），官方 nav/bsp 占比中位 20.6% → 无体积超标；`reports\r517_progress_report_20261213.md` §5.1 已记撤回理由 |
| C4 | "cfg 里写 `sv_cheats 1` 即可让 cheat 命令通过" | **[作废 2026-12-13]** | 机制：`sv_cheats` 在建局 `Host_NewGame` 时被重置为 0，之后设置又被 `mode MP` 判定拦住（`console.log` L25 `mode MP, dedicated No`；L455–L467、L31–48 拒绝行）。只有命令行 `+sv_cheats 1` 置于 `+map` 前生效；cfg 路径无效 |

### 3.2 已采取动作

- 作废结论**不删**，正文就地加 `[作废 2026-12-13]` 前缀 + 替代结论（本表为索引）；
- 三份主文档已加"本文数字有效期"行：`r517_progress_report_20261213.md`（15:53 后失效）、`r517_t_stage_design.md`（机位口径已被裁定 50/51 取代）、`r517_direction_changelog.md`（逐条失效、旧条不删）；
- 阈值冲突一律以 `reports\r517_criteria.json` 为准并回写文档（判据源 14 键、当前 14,423 B、JSON 校验通过）。

### 3.3 判据

1. 作废结论必须带 `[作废 YYYY-MM-DD]` 前缀 + 替代结论，并登记到本表；
2. 任何文档阈值与判据源不一致 → 改文档，不改判据源（除非主代理批准并留版本记录）；
3. 每份报告开头必须有"本文数字有效期"一行。

### 3.4 复查命令

```powershell
# 找没加作废前缀却还写着旧结论的文档
Get-ChildItem -LiteralPath 'D:\L4D2_Work\repo_heavy\reports' -File -Filter 'r517*.md' |
  Select-String -Pattern 'extents|NAV 体积异常' | Select-Object Path,LineNumber,Line
```

---

## 四、磁盘残留

### 4.1 现存清单（2026-12-13 17:20 实测）

| 目录 | 占用 | 说明 |
|---|---|---|
| `D:\L4D2_Work\_r517\_archive` | **0.18 GB** | 含刚搬入的 58 个 `.bak`（187.94 MB）+ 既有归档 |
| `D:\L4D2_Work\_r517\_runs` | **0 GB** | 新建，自测 run 目录为空壳 |
| `D:\$Recycle.Bin` | **0.01 GB** | 回收站（清理归用户，脚本不许碰） |
| D 盘整体 | 已用 **402.3 GB / 空闲 141.2 GB** | 3,240 张拍摄量 ≈4–5 GB，放得下 |

### 4.2 已采取动作

- 只做统计，**未做任何清理**；
- 回收站容量数字由本文件每周报一次（下次报数时间：2026-12-20 前后）。

### 4.3 判据

1. 每周报一次三个数（`_archive` / 回收站 / `_runs`），只报不清；
2. 回收站清理归用户，脚本与子代理一律不碰；
3. 需要腾空间时只允许"搬到 `_archive`"，删除必须用户手动。

### 4.4 复查命令

```powershell
foreach ($p in @('D:\L4D2_Work\_r517\_archive','D:\L4D2_Work\_r517\_runs','D:\$Recycle.Bin')) {
  $s = (Get-ChildItem -LiteralPath $p -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
  "{0} = {1} GB" -f $p, [math]::Round($s/1GB,2)
}
Get-PSDrive D | Select-Object Used,Free
```

---

## 五、移交说明（后续线必须遵守）

- 任何要进图的线：先跑 `r519_assert_single_instance.ps1`；退出走 `r519_stop_instance.ps1`；实验产物放 `_runs\<runid>\`；结束写 `status.json`。
- 任何写备份的线：`.bak` 直接写进 `_archive\bak\<日期>\`，不写工作目录。
- 任何写结论的线：报告开头写有效期；作废条目加前缀并登记本文件 §3.1。
