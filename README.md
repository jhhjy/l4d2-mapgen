# L4D2 随机地图生成器（Left 4 Dead 2 程序化战役地图）

把现实坐标/随机地形变成可玩的 L4D2 三关战役：一条命令生成 VMF → 编译 BSP → 生成 NAV →
打包 VPK → 装进游戏。仓库同时维护 15 张战役图（五类 × 三关）作为回归样本。

当前形态：**命令行 + 桌面控制台**（`地图生成器.exe` 是本地构建产物，不入库）。最终目标是把
生成器做成可开源的桌面控制台，源码放 GitHub，不提供便携包；所有代码带中文注释。

## 目录结构（只列入库部分）

```
tool/
  coord2map.mjs            主生成器：OSM/随机地形 → VMF（最大单文件，约 574 KB）
  lib/                     生成器模块：地形、城市升级、地铁、VMF 清理等
  make_maze_alone.py       迷宫三关专用生成器（Python）
  build_type_campaign.ps1  五类三关战役构建器（VMF → BSP）
  build_campaign.ps1       单图构建器（vvis + 正式档 vrad）
  fix_lighting_both.ps1    光照重烘器（vbsp → vvis -fast → vrad -fast -both，强制校验 lightmap）
  nav_generate_map.ps1     进游戏跑 nav_generate 生成 .nav（键控 F7，需前台窗口）
  pack_campaign_vpk.ps1    只读 staging 打包战役 VPK（不重编译，避免把 NAV 作废）
  audit_15maps.mjs         15 图三方一致性审计（工程 ↔ 游戏 ↔ VPK 包内）
  planner/                 早期关卡规划器（含 out/ 生成产物，已在 .gitignore 排除）
missions/                  战役入口（island / wheat / maze / metro / skyscraper 五份 .txt）
materials/                 自定义材质定义（.vmt 入库；.vtf 贴图因体积与版权不入库）
```

## 构建前置

1. Left 4 Dead 2 正版客户端 + SDK 工具（`vbsp.exe` / `vvis.exe` / `vrad.exe` / `vpk.exe`）。
2. Node.js 22（`.mjs` 工具链）、PowerShell 7（构建脚本）、Python 3（迷宫生成器）。
3. 约定路径：游戏根 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`；重型临时目录
   `D:\L4D2_Work`（staging / 备份 / 截图，全部不入库）。

## 五类三关（15 张回归样本）

| 类型 | 关卡 | 说明 |
|---|---|---|
| island | island_c1/c2/c3 | 海岛，热带植被 + 沙滩 + 山脊 |
| wheat | wheat_c1/c2/c3 | 麦田农场，阔叶树 + 谷仓 |
| maze | maze_alone(=c1)/c2/c3 | 迷宫仓库，室内为主 |
| metro | metro_c1/c2/c3 | 地下地铁，143–186 盏灯，主玩法在 z<0 |
| skyscraper | skyscraper_c1/c2/c3 | 城市高楼街道 |

构建示例（在工程根执行）：

```powershell
pwsh -File tool\build_type_campaign.ps1 -Type island     # 生成 + 编译三关 VMF/BSP
pwsh -File tool\fix_lighting_both.ps1 -Map island_c1     # 重烘光照并校验 lightmap
pwsh -File tool\nav_generate_map.ps1 -Map island_c1 -Force # 进游戏生成 NAV（需前台）
pwsh -File tool\pack_campaign_vpk.ps1 -Type island -Base island -SourceDir <绝对路径>\maps\campaign -Install -Force
node tool\audit_15maps.mjs                               # 15 图一致性总表
```

## 已知限制（如实记录）

- 15 张成品里 13 张用 `-fast -both` 烘焙，maze_c2 已提档 `-final`；`-final` 与 `-fast` 的差异
  只在 luxel 取值（室内图约 +10% 亮度），体积与覆盖面不变，耗时 +50%~130%。是否对室内/地下
  图全量提档仍待定。
- `build_type_campaign.ps1` 的编译段仍只跑 `vrad -fast`、且不跑 `vvis`，用它新生成的图没有
  有效 lightmap（历史成品是后续单独重烘的）。这是待修项（M1-05 一键入口）。
- `nav_generate_map.ps1` 依赖前台窗口与键控（F7），锁屏或前台被抢时不可用。
- 生成器以 L4D2 官方素材为基础，不含任何第三方地图素材；`.vtf` 贴图与 `.bsp/.vpk` 产物不入库。

## 许可证

待定（作者保留权利）。在确定许可证前，请勿分发本仓库内容与由其生成的产物。