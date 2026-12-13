# tool/ 目录治理清单（R337 盘点，2026-12-03 15:18）

> 只盘点、未删除、未移动任何文件。结论供后续拍板用。

## 一、结论摘要

- `tool/` 总脚本 **2,722 个**（`.ps1` 381 / `.mjs` 266 / `.py` 1,979 / `.nut` 50 / `.cjs` 43 / `.cs`）。
- 其中 **历史探针 2,600+ 个**，真正参与构建链的约 **25 个**（见第三节白名单）。
- 仓库 pack 体积 **4.38 MiB**——`.gitignore` 白名单已挡住所有大件（26.9 MB BSP、zip、html、vtf），
  **体积不是问题，可读性才是**：开源访客打开 `tool/` 会看到 1,187 个 `r1234_xxx.ps1`。

## 二、分类统计

| 类别 | 数量 | 说明 |
|---|---:|---|
| `r<轮次>_` 历轮探针 | 1,187 | `r88_lock.ps1` 是唯一还在用的；其余 `r112_`–`r336_` 全是当轮一次性验证脚本 |
| `_` 开头临时探针 | 381 | `_bspents.mjs`、`_vrad_*.log`、`_*.txt` 等 |
| probe 族 | 127 | `probe_ascent_views_v28…v80o`（同一脚本 60+ 次迭代版本） |
| patch 族 | 54 | `patch_*.mjs` 一次性 VMF 补丁 |
| sync_round | 52 | `sync_round7.ps1`–`sync_round40_maps.ps1` |
| shot / shoot / look | 38 | 截图类一次性脚本 |
| `p<阶段>_` | 15 | 早期阶段脚本 |
| play 族 | 11 | 走图测试 |
| 其他（含活跃链） | 857 | 含 `add_*.py` 一族（往 VMF 加灯/加草/加门牌）+ 少量活跃脚本 |

`tool/lib/` 34 个文件（含 4 个 `.bak-*`）：`vmf.mjs` 22,360 B、`terrain-proc.mjs` 17,169 B、
`urban_upgrade.mjs` 19,735 B、`weather.mjs` 7,186 B 等 —— **全部活跃，不能动**。

## 三、活跃链白名单（建议保留在 `tool/` 根）

| 文件 | 体积 | 作用 |
|---|---:|---|
| `coord2map.mjs` | 574,623 B | 主生成器 |
| `lib/*.mjs`（30 个） | — | 生成器模块 |
| `make_maze_alone.py` | 194,422 B | 迷宫生成器 |
| `build_type_campaign.ps1` | 33,787 B | 单类三关构建 |
| `build_all_15maps.ps1` | 6,430 B | 15 图统一入口 |
| `build_campaign.ps1` | 23,548 B | 单图构建 |
| `fix_lighting_both.ps1` | 8,471 B | 光照重烘 |
| `nav_generate_map.ps1` | 29,082 B | NAV 生成 |
| `pack_campaign_vpk.ps1` | 15,249 B | VPK 打包 |
| `audit_15maps.mjs` | 47,368 B | 15 图审计 |
| `r88_lock.ps1` | 3,951 B | 并发锁 |
| `mapgen-gui.ps1` / `MapGenApp.cs` / `app.ico` / `app.manifest` | — | 桌面控制台 |
| `r335_metro_gen_smoke.py` | — | 三关 smoke（可复用模板） |
| `r144_launch_capture.py` | — | 启动抓图模块（smoke 依赖） |

## 四、三档处置方案（待拍板，本轮不动手）

- **保守档（只做记录）**：维持现状，README 里说明「`tool/` 混有历轮探针，以 `build_all_15maps.ps1`
  为入口」。零风险。
- **稳健档（推荐）**：新建 `tool/_archive/`，把 `r<轮次>_*`（1,187）、`probe_*`（127）、
  `sync_round*`（52）、`patch_*`（54）、`play_*`（11）、`shot/shoot/look`（38）、`_*`（381）
  整体移入，加一份 `_archive/README.md` 说明来由。**移动不删除**，可随时回滚。
  风险：少数脚本里有相对路径引用（如 `r144_launch_capture.py` 被 smoke 脚本 `import`），
  移之前需先跑 `Grep` 确认无活跃脚本引用。
- **激进档（不推荐）**：直接删除探针与 `.bak-*`。违反「可回滚」原则，且历史探针里有
  一次性诊断价值（如 `_vrad_*.log` 是光照对比证据）。

## 五、附：明显的非脚本垃圾（仍在 `tool/` 根）

| 类型 | 数量 | 体积 | 处置 |
|---|---:|---:|---|
| `.bak-*` 备份 | 50 | — | 可移入 `_archive` |
| `*.log`（vbsp/vrad 日志） | 25 | — | 可移入 `_archive` |
| `*.zip` | 3 | 7.2 MB | 已在 `.gitignore` 排除，本地留存 |
| `_yt_*.html`（YouTube 抓取页） | 4 | 4.0 MB | 已在 `.gitignore` 排除 |
| `_obsolete/*.exe`（旧 GUI） | 2 | 0.4 MB | 已在 `_obsolete/`，可整目录删 |

> 注：`tool/maps/*.bsp`（26.9 MB）与 `tool/maze_vmf/` 已被 `.gitignore` 排除，不在仓库内，
> 属本地 staging，无需处理。
