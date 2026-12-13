# R525 lineB：生成器归属核查 + relief 三层接线（离线 dry-run）

> 范围：离线线 B。全程未启动 left4dead2 / vbsp / vvis / vrad 任何进程；
> 未编译、未进图；现役 C: harness 文件零改动（哈希前后一致，见 §5）。
> 执行时间：2026-12-14 03:30–03:40（本机）。

---

## 一、任务一：coord2map.mjs 现行归属 —— 结论：唯一现行

### 1.1 结论

**唯一现行**：`C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\coord2map.mjs`
- 字节数 622900；修改时间 2026-12-13 17:27:41；非软链（LinkType 空）；
- SHA256：`7E8079747D61A9C8E317333E6B60B9B6914B0A80AB943CC8324EED6904612104`。

被调用证据（调用链可复核）：
1. `…\tool\build_type_campaign.ps1`：L107 `$Tool = Join-Path $Work 'tool'`；L857 argv 首项 `'coord2map.mjs'`；L882 `Push-Location $Tool`；L884 `Invoke-Native -Exe $Node -Argv $argv` —— 相对文件名在 harness\tool 下解析，即上面这份。
2. `…\tool\build_all_15maps.ps1` L56：`$tool = Join-Path $PSScriptRoot 'build_type_campaign.ps1'`（同目解析，指向 harness\tool）。
3. `…\tool\mapgen-gui.ps1`（桌面控制台）L685–686 注册 `tool\build_type_campaign.ps1` 与 `tool\coord2map.mjs`；L907 直接以 `tool/coord2map.mjs` 调核心。
4. D: 侧近期跑批脚本佐证：`D:\L4D2_Work\R429_build\run_island.ps1` 调 `$w\tool\build_type_campaign.ps1`（`$w=C:\Users\<user>\Documents\agent-workspace\default-workspace`）；`R427_build\run_sample.ps1` Push-Location 到该 tool 目录后跑 `coord2map.mjs`；`run_r292_edit2.ps1` L3 直接引用同一绝对路径。

### 1.2 任务书指定的四个 D: 根目录检索结果（均无现行正名副本）

检索范围（递归，精确名 `coord2map.mjs`，非仅通配）：
- `D:\L4D2_Work`、`D:\L4D2_GitHub`、`D:\L4D2_EliteV2_VScript`、`D:\r517_staging` —— 正名 `coord2map.mjs` 命中 **0**。
- 补查 `D:\l4d2-data`、`D:\L4D2三方图`、`D:\rail_user_data`、`D:\SteamLibrary`、`D:\System*` 等其余 D: 根 —— 命中 0。
- `C:\Users\<user>\Documents` 全递归 —— 仅 harness 这一份正名副本；harness 同级 `maps\` 目录只有历史 `.coord2map-history.json`。
- 软链/快捷方式：D: 全域 `.lnk` 扫描，无指向 coord2map 的链接；live 文件 LinkType 为空（普通文件）。

D: 侧只存在备份/实验/存档件（均不被调用，按时间排列）：

| 文件 | 字节 | 修改时间 | SHA256 前16 |
|---|---|---|---|
| `D:\L4D2_Archive\20261128_r138_cleanup\dist\地图生成器-20261021\tool\coord2map.mjs`（存档旧版） | 101319 | 2026-10-21 20:13:10 | E491C7E48F456592 |
| `D:\L4D2_Archive\20261128_github_source_transition\dist\地图生成器-demo-20261122\tool\coord2map.mjs`（存档） | 524146 | 2026-11-22 15:49:21 | 8F7EEABD8308FF2E |
| `D:\L4D2_Work\R315_backup_coord2map.mjs`（R315 备份） | 572782 | 2026-12-03 02:20:29 | CCF8F3CC6E2B87A1 |
| `D:\L4D2_Work\R410_build\coord2map.rounding_experiment.mjs`（圆角实验件，非正名） | 591550 | 2026-12-05 13:09:16 | 2AC25E94AAF9887A |
| `D:\L4D2_Work\_r517\_archive\bak\20261213\coord2map.mjs.bak_r517_legI_172316`（r517 归档备份） | 620560 | 2026-12-13 13:08:30 | 60CCE74C1D2633DD |

两份存档哈希不同（524146B vs 101319B），无重复现役；harness\tool 内另有 17 个 `.bak-*` 历史备份，均非调用目标。

### 1.3 定位说明（与任务书预期的偏差）

任务书假设 `build_type_campaign.ps1` 在 D: 工程内，实际 D: 四根检索 0 命中；该脚本位于 C: harness\tool（77624B，2026-12-11 14:38:30，SHA256 `DA85934193F55ADF8723E2C703419D2FC9C7853697B6CB62C81B39C0A161B2F4`），由 `$PSScriptRoot` 同目解析，与 mjs 同居 harness\tool。

---

## 二、任务二：relief 三层接线

### 2.1 schema：properties.site 新增 relief（原地改，已留 .bak-r525）

文件：`D:\L4D2_Work\repo_heavy\reports\r517_field_schema.json`
备份：`D:\L4D2_Work\repo_heavy\reports\r517_field_schema.json.bak-r525`（37501B，改前原样）。

**键数对账（Python json 重解析核对）：**
- site 组：旧 11 键 → 新 12 键（+relief），旧键零丢失；
- 全文档 properties 子键合计：71 → 72；其余 9 组（shoreline/abutment/approach/route/room/landmark/material_zone/atmosphere/meta）键数全部不变；
- JSON 重解析 OK；文件 UTF-8 无 BOM（首字节 `7B 0D 0A`，无 EF BB BF）。

**偏差说明（重要）**：任务书建议 enum `off|low|mid|high`，但生成器白名单 `tool\lib\relief.mjs` L18 `RELIEF_TYPES=["terraced","canyon","settlement"]`、L19 `RELIEF_MODES=["off", ...RELIEF_TYPES]`，且 coord2map.mjs L9181–9183 对白名单外档位直接 throw「未知 --relief 档位」。若照写 low/mid/high，传参即崩。故 enum 以代码真值为准：`off|terraced|canyon|settlement`，默认 `off`。

新增键（diff 见 `schema\r517_field_schema.r525.diff`）：

```json
"relief": {
  "description": "地形起伏档位（R525 lineB 接入链）：off=平地（默认，行为与旧版完全一致）；terraced=缓坡台地；canyon=峡谷；settlement=坡地聚落。取值与 tool\lib\relief.mjs 的 RELIEF_TYPES、coord2map.mjs L9181 白名单严格对齐；生成器未收到 --relief 时内部按 off 处理，不在此填值不等于启用地形层。",
  "x-unit": "档",
  "x-dependency": "site.bounds（短边 shortSideM 由生成器按 bounds 实算）",
  "x-origin": "r517_learn_relief_probe.md §2 / tool\lib\relief.mjs",
  "x-default": "off",
  "type": "string",
  "enum": ["off", "terraced", "canyon", "settlement"],
  "default": "off"
}
```

### 2.2 builder：--relief 透传（仅 lineB 副本，未改现役脚本）

补丁副本：`D:\L4D2_Work\_r525\lineB\builder\build_type_campaign.r525.ps1`；diff：`builder\build_type_campaign.r525.diff`。

改动一（param 块，L91–95，紧跟 -TimeOfDay）：

```powershell
    # 【R525 lineB】地形起伏档位透传（仅 coord2map 系：island/wheat/highrise/metro）。
    # 取值 off|terraced|canyon|settlement；默认空＝不传参（生成器内部按 off 处理，行为不变）。
    # 注意：生成器白名单不含 low/mid/high，传错会在 coord2map.mjs L9181 抛“未知档位”。
    [ValidateSet('off','terraced','canyon','settlement')]
    [string]$Relief = '',
```

改动二（argv 拼装，L880–881，紧跟 VVIS++ 透传）：

```powershell
        # 【R525 lineB】relief 透传：仅当显式 -Relief 时追加；空＝不传（生成器默认 off，地形不变）。
        if ($Relief -ne '') { $argv += @('--relief', $Relief) }
```

原件 relief 命中复核 = 0（未动现役）；补丁副本 PowerShell AST 解析错误数 = 0；纯逻辑模拟 `-Relief terraced` 时 argv 尾部正确追加 `--relief terraced`。

### 2.3 mjs：默认可配 + 仍默认 off（现状已满足，lineB 副本补注释与 dry-run 钩子）

复核现役 L233 原文即 `relief: str(args.relief, "off")` —— 早已是「可配 + 默认 off」，无需把默认改 on。lineB 副本只做两件事，不改默认值：
1. L233 上方补中文注释说明可传档位与「默认仍 off、不擅自改 on」；
2. opt 闭合后（L458 起）新增 `--dry-run` 离线钩子：只回显 `{mode,name,outDir,relief,compile}` 后 `process.exit(0)`，不生成 VMF、不写盘、不编译。

补丁副本：`mjs\coord2map.r525.mjs`；diff：`mjs\coord2map.r525.diff`；`node --check` 通过（EXIT=0）；CRLF 换行保留（10362→10376 行）。

---

## 三、dry-run 证据（未写 VMF / 未编译 / 未进图）

命令均在 `D:\L4D2_Work\_r525\lineB\mjs\` 下对补丁副本执行，node v22.23.2，EXIT=0。

用例1 `--dry-run --relief terraced` → `dryrun\case1_terraced.txt`：

```json
{
  "mode": "dry-run",
  "name": "r525_lineb_dry",
  "outDir": "",
  "relief": "terraced",
  "compile": false
}
```

用例2 `--dry-run --relief mid` → `dryrun\case2_mid.txt`：

```json
{
  "mode": "dry-run",
  "name": "r525_lineb_dry",
  "outDir": "",
  "relief": "mid",
  "compile": false
}
```

用例3 不传 --relief → `dryrun\case3_default_off.txt`：`"relief": "off"`（默认不变）。

**两点如实说明：**
1. `mid` 在配置层（args→opt）确实进入回显 JSON（用例2），但它不在装配层白名单：隔离核验 `RELIEF_MODES=[off, terraced, canyon, settlement]`，`mid 命中=false`，真正跑到地形装配（L9181）会被拒收。正式使用应填 terraced/canyon/settlement。
2. 生成器原生 preview JSON（L9397–9413）不序列化 relief 键，故原生产物里看不到 relief；上述回显来自 lineB 临时 dry-run 钩子，用于证明参数已进入 opt 配置层。本任务未走原生出图路径。

写盘复查：lineB\mjs 目录无新增 .vmf/.json；未触达 maps/、游戏目录与编译链。

---

## 四、进程自查（判据④）

证据文件：`dryrun\process_check.txt`。
- 本任务（lineB）自启的游戏/编译进程：**0**。三次 node dry-run 均自行退出，无残留。
- 基线（dry-run 前）：left4dead2/vbsp/vvis/vrad/hammer 匹配数 = 0。
- 自查时刻观测到 1 个外部 vrad（PID 37484，03:36:39 启动），父进程为 `D:\L4D2_Work\_r523\legL_mat2\tool\r523_compile_chain.ps1`，属主线 r523 编译链，非本任务启动，未触碰、未结束。

---

## 五、改动范围与现役文件保护

| 对象 | 处理方式 | 备份 | 现役哈希复核 |
|---|---|---|---|
| schema `r517_field_schema.json` | 原地改（D: reports，非编译产物） | 旁置 `.bak-r525`（37501B） | 新哈希 376B4D6E…；备份完好 |
| `build_type_campaign.ps1`（C: 现役） | **未改**，仅 lineB 副本 | 副本 orig 留存 | DA859341…（前后一致） |
| `coord2map.mjs`（C: 现役） | **未改**，仅 lineB 副本 | 副本 orig 留存 | 7E807974…（前后一致） |

选择理由：C: harness 是主线正在用的现役工作副本，lineB 只做离线验证，避免与主线并发冲突；schema 为 D: 侧设计侧车、不在编译链上，按任务要求原地改并留备份。

---

## 六、交付清单（绝对路径）

报告：`D:\L4D2_Work\repo_heavy\reports\r525_lineB_generator_relief.md`
补丁与证据目录：`D:\L4D2_Work\_r525\lineB\`
- `schema\apply_schema_relief.py`（schema 插入/对账脚本，中文注释）
- `schema\r517_field_schema.orig.json`（37501B 原件副本）
- `schema\r517_field_schema.r525.json`（38344B 补丁副本）
- `schema\r517_field_schema.r525.diff`
- `builder\build_type_campaign.orig.ps1`（77624B 原件副本）
- `builder\build_type_campaign.r525.ps1`（78241B 补丁副本）
- `builder\build_type_campaign.r525.diff`
- `mjs\coord2map.orig.mjs`（622900B 原件副本）
- `mjs\coord2map.r525.mjs`（623529B 补丁副本，含 dry-run 钩子）
- `mjs\coord2map.r525.diff`
- `mjs\lib\`（43 个依赖副本，仅供 dry-run 解析，非补丁）
- `dryrun\case1_terraced.txt` / `case2_mid.txt` / `case3_default_off.txt` / `process_check.txt`
- `apply_builder_mjs_patch.py`（builder/mjs 补丁脚本，中文注释）

## 七、验收判据对照

1. 生成器归属三选一：**唯一现行**，路径 + 调用链证据见 §1.1；D: 四根检索范围全列见 §1.2。
2. schema 旧键零丢失、新增 1 键、JSON 可解析：site 11→12、全文档 71→72，重解析 OK，见 §2.1。
3. `--relief` 进入 JSON：三组 dry-run 落盘见 §3（mid 配置层可见、装配层被白名单拒收，已如实标注）。
4. 全程 0 个本任务游戏/编译进程：见 §4；外部 vrad 归属主线 r523，已归因。

---

信心指数：8/10。扣分项：原生 preview JSON 不含 relief，§3 证据来自 lineB 自建 dry-run 钩子而非生成器原生输出；`--relief mid` 的装配层拒收结论依据静态白名单与 L9181 代码，未做真实出图验证（本线禁止编译）。
