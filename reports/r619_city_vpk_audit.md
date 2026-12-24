# R619 城市三关自包含战役 VPK 重打审计

- 批次：`R619-city-vpk`（2026-12-24）
- 产物：`D:\L4D2_Work\_r619_city_vpk\city_r619_campaign.vpk`
- 大小：**455,581,477 B**（约 434.5 MiB）
- SHA256：`7BF64AE867435E9DDA8DE6C29E1061E8D53F04BB5876A26322BEAD3C25ED6968`
- 结论：**144/144 条目逐字节 SHA256 校验通过；自定义材质闭包完整；3 张 BSP/NAV 与 R613 干净基线逐字节一致；元数据与战役顺序有效。**
  唯一未闭合项是 R613 输入 BSP/VMF 里已经存在的 2 个错误官方模型路径（`external_refs_complete=false`），已在安装说明、`verify_city_r619.json` 与 `pack_manifest_r619.json` 中单列告警；本批**未改 BSP、未进游戏安装实测**。

## 1. 背景：旧 R614 包为什么不能继续用

| 项目 | 旧 R614 `city_r613_campaign.vpk` | 本批 R619 `city_r619_campaign.vpk` |
|---|---:|---:|
| 文件大小 | 252,227,405 B | 455,581,477 B（+203,354,072 B） |
| VPK 条目数 | 105 | **144** |
| 自定义资产位置 | `maps/city_cN.assets/` 子目录（非 Source 自动挂载路径） | VPK 根标准路径 `materials/`、`models/`、`scripts/vscripts/` |
| 每图材质资产 | 约 32 文件/图，且缺 R619-M4–M7 新材质/VTF | 根目录闭包 59 VMT + 71 VTF，一次覆盖三图 |
| 校验脚本 | `r614_verify_city_vpk.py` 硬编码每图 32 文件 | 新独立校验器按 VMF/VMT 依赖闭包复算 |

旧包把材质塞进 `maps/*.assets/`，Source 不会自动挂载，装进游戏后 R619-M4（地面）、M5（立面）、M6（窗玻璃/室内）、M7（六档亮窗）的实际效果无法被引擎加载；本次重打改为标准 VPK 根路径并纳入完整闭包。

## 2. 打包器设计（`tool/r619_pack_city_campaign.py`）

新增 `D:\L4D2_Work\repo\tool\r619_pack_city_campaign.py`（全中文注释），流程：

1. **只读三图源 VMF**：`D:\L4D2_Work\_r613_functional_fix\c{1,2,3}\gen\city_cN.vmf`；同时解析 brush 面材质、`infodecal` 贴花、`env_sprite`/模型材质、`worldspawn` 天空盒材质、VScript 引用。
2. **递归闭包解析 VMT/VTF**：自定义 `coord2map/*` 优先从仓库 `materials/` 取，缺省回退 `_r613_functional_fix\c1\assets`；解析 VMT 内 `$basetexture`、`$bumpmap`、`$envmapmask`、`$envmap` 等键及 `include`；官方 VMT/VTF 不复制，只记外部依赖并用 `OfficialIndex` 在所有官方 `*_dir.vpk` 与 `left4dead2\pak01_dir` 中验证存在性。
3. **生成 stage**：复制 3 BSP + 3 NAV + 4 模型文件 + 1 规范版 VScript + 全部自定义 VMT/VTF，写 `addoninfo.txt`、`missions/city_r619.txt`、`README_INSTALL.txt`、`安装说明_R619.md`、`pack_manifest_r619.json`。若输出目录已有旧 stage/VPK，按回收站原则先 `Move-Item` 改名为 `stage_bak_*` / `vpk_bak_*`（本轮中间备份已走 `tool\recycle_delete.ps1` 回收，当前仅留最终产物）。
4. **调用游戏 `bin\vpk.exe`**：在输出目录内以相对 stage 目录名打包，生成 VPK；随后自动调用独立校验器。

打包过程中已修复的实际缺陷（每个均在 4 次重跑中验证）：

- `env_sprite` 的 `"model" "sprites/glow01.vmt"` 被错误拼成 `.vmt.vmt`；
- 夜空盒 VMT 无引号键（`sky_city_night2_hdr*`）未计入官方天空贴图依赖，漏了 5 张 `sky_l4d_night02_hdr*.vtf` 与 `sky_l4d_c4m1_hdrup.vtf`；
- 模型引用计数误用去重集合，导致每图模型数恒为 1；改为 `Counter(model_counts)` 后恢复为每图 22/18 等真实次数；
- 安装说明模板重复章节“四”，改为按告警数动态生成“四/五”；
- 备份文件名补全原 stage/VPK 名，避免无意义覆盖。

## 3. VPK 内容清单

来源：`D:\L4D2_Work\_r619_city_vpk\pack_manifest_r619.json`、`vpk_list_r619.txt`、`reports/r619_city_vpk_stats.json`。

| 类别 | 条目数 | 字节数 | 说明 |
|---|---:|---:|---|
| BSP | 3 | 185,059,492 | city_c1/c2/c3，R613 最终干净基线（无 54 实拍相机实体） |
| NAV | 3 | 48,070,642 | 与对应 BSP 头部长度一致 |
| VMT | 59 | 21,482 | coord2map 51 + 贴花 1 + 模型 1 + 夜空盒 6 |
| VTF | 71 | 222,357,332 | coord2map 70（220,959,012 B）+ 贴花 1（1,398,320 B） |
| 模型 | 4 | 57,926 | `models/coord2map/ac_outdoor_clean001.{mdl,vvd,dx90.vtx,phy}` |
| VScript | 1 | 5,632 | `scripts/vscripts/urban_random.nut`（c1 规范版） |
| 元数据 | 3 | 3,842 | `addoninfo.txt`、`missions/city_r619.txt`、`README_INSTALL.txt`（stage 另含中文安装说明，不计入 VPK 内） |
| **合计** | **144** | — | `vpk.exe l` 原始 150 行，去掉 6 行 `CDynamicFunction:` 后为 144 条 |

三张地图 SHA256（VPK 内实抽与源文件一致，见 `verify_city_r619.json.map_checks`）：

| 地图 | BSP 字节 | BSP SHA256 | NAV 字节 | NAV SHA256 | NAV 头 `nav_bsp_size` |
|---|---:|---|---:|---|---:|
| city_c1 | 62,264,768 | `E2BD2173E53CF558863FF2EF4851EF73075806031A146BF60D28F40B75D33B84` | 15,286,622 | `F6F04020B5D2C7E6F0EB5BFEE224CF196373D53D438D5A1B7BC64DBA45A5FF18` | 62,264,768 ✓ |
| city_c2 | 59,396,744 | `0CB3897BBDB1721283824652FD7B2AFDFD8AA07B2B0A4FB8E64645FE54340547` | 16,601,674 | `041D8427846C3F8515A34FA406F1C60593205248994055C94E53798E4E7A6330` | 59,396,744 ✓ |
| city_c3 | 63,397,980 | `BD27BF497B36A5144B9CC0F5D33B61292459A472526C686E208B7EC34BFD2B0D` | 16,182,346 | `9AD3180A58DE82639384AEBBED1C6CBFCEE129E18591DA4416E93A42E4CE82D3` | 63,397,980 ✓ |

## 4. 独立校验器与结果（`tool/r619_verify_city_vpk.py`）

新增 `D:\L4D2_Work\repo\tool\r619_verify_city_vpk.py`（全中文注释），使用 `srctools.vpk.VPK` 读取成品 VPK（不信任打包器内存状态），逐项核对：

- **条目完整性**：`expected=144 actual=144 missing=0 extra=0 duplicates=0 bad_paths=0`；禁止 `.assets/`、反斜杠、`..` 路径；全部条目与 manifest/源文件 SHA256 逐字节一致。
- **地图文件**：三张 BSP 魔数 `VBSP` 正确；NAV 魔数 `0xFEEDFACE`、版本 16、子版本 14，`nav_bsp_size` 等于包内 BSP 字节数。
- **自定义闭包**：独立重解析三图 VMF + 包内全部 59 VMT，`CUSTOM_MATERIAL_REFS=52`（含贴花）、`OFFICIAL_VMT_REFS=13`；`VMT_CLOSURE vtms=59 vtfs=71 referenced=71 official_vtfs=9 orphans=0 missing_deps=0`。即包内 71 张 VTF 全部被 VMT 引用、无孤立贴图、无缺依赖。
- **官方外部依赖（不复制进 VPK）**：13 个官方 VMT（`concrete/blacktop_ext_01` 仅 c2；其余 12 个三图均引用，含 `tools/toolsnodraw`、`tools/toolsskybox`、`tools/toolstrigger`、`sprites/glow01`、`sprites/light_glow03`、`glass/urban_glass_03`、`concrete/concrete_floor_01`、`concrete/street_overlay_parkingstripe`、`tile/yellow02`、`decals/blood1`、`decals/checkpointarrow01_orange`、`decals/dirt/dirt1`）与 9 张官方 VTF（`buildings/composite003/005/007`、`skybox/sky_l4d_night02_hdr{bk,ft,lf,rt,up}`、`sky_l4d_c4m1_hdrup`）。这些由游戏本体提供，校验确认存在。
- **元数据**：`mission_ok=true mission_order_ok=true addon_ok=true readme_ok=true meta_ok=true`，战役顺序为 `city_c1 → city_c2 → city_c3`。
- **最终布尔值**：`ALL_MATCH=True`、`CUSTOM_CLOSURE_OK=True`、`MAPS_OK=True`、`ENTRIES 144/144`、`EXTERNAL_REFS_COMPLETE=False`（原因见第 6 节）。

统计 JSON：`D:\L4D2_Work\repo\reports\r619_city_vpk_stats.json`（28,650 B，由 `manifest`/`verify`/`summary` 机械汇总，生成时间 `2026-12-24 09:56:25`），含各 kind 计数/字节、地图哈希、闭包、VMT/VTF 分类与 R619-M4–M7 覆盖核对。

### 4.1 R619-M4–M7 材质覆盖核对

`material_upgrade_coverage` 全部 `all_covered=true` 且 `all_vtf_in_vpk=true`：

- **M4 地面 8 个实际引用组合**：`ground_asphalt_a`、`ground_crosswalk`、`ground_curb`、`ground_plaza_city`、`ground_plaza_city_b`、`ground_sidewalk_a/b/c`；VMT 与全部 VTF（含法线）均在包内。
- **M5 立面 9 组**：`curtain_glass`（真透明，RGBA8888）、`tower_clad`、`facade_concrete`、`brick`、`roof`、`shopfront`、`metal_panel`、`frame_alu`、`walnut_fluted`。其中 `roof` 由 VMF 实际引用的 `materials/coord2map/tower_cap.vmt` 消费，包内不要求单独 `roof.vmt`，但 `roof` 反照率/法线 VTF 均在包内。
- **M6 窗玻璃/室内 6 组**：`window_glass`、`shop_glass`、`tower_win_lit_cool`、`floor_terrazzo`、`wall_interior`、`ceiling_tile`；反照率与周期法线均在包内。
- **M7 六档亮窗 6 组**：`window_lit_warm_hi/dim/sil`、`window_lit_cool_hi/dim/sil`；1024×512 BGR888 未压缩 VTF 与 UnlitGeneric VMT 均在包内。

## 5. VScript `urban_random.nut` 处理与披露

- 三图各自生成的 `urban_random.nut` 逐字节比较，仅 `// Seed hint` 注释与 `SEED_HINT <-` 两行不同（c1=2001、c2=2002、c3=3004）；去掉该两行后三图逐字节一致（`only_seed_hint_differs=true`）。
- `SEED_HINT` 在脚本内仅用于日志/复现提示，不参与随机数/事件判定。
- 标准 VPK 只能放一份 `scripts/vscripts/urban_random.nut`，本包采用 **c1 规范版**，SHA256 `4FC02E46BB9ABF30EE4B817C8A4A065BD9C0511B83A9134A106E9ACBA7799B61`（5,632 B）；c2/c3 原脚本 SHA256 分别为 `CF55F9EEF8FE2CE804E362D38AB332FA90C522C906266AFADB7C97650EA0AD82` / `76F0574F21605A16A29B6679B029F6F0B9BB30F45228CEC3B30D4E3AF2EC08A1`。该取舍已写入安装说明第三节。

## 6. 外部缺失引用警告（重要）

校验结果 `EXTERNAL_REFS_COMPLETE=False`，来源是现有 R613 三图 VMF/BSP 中的 2 个官方模型路径实际不存在：

| 缺失路径 | 每图引用次数（c1/c2/c3） | 官方实际路径 |
|---|---:|---|
| `models/props_de_prodigy/wood_pallet_01.mdl` | 22 / 22 / 22 | `models/props/de_prodigy/wood_pallet_01.mdl`（斜杠目录，而非下划线 `props_de_prodigy`） |
| `models/props_de_prodigy/wood_pallet_debris_01.mdl` | 18 / 18 / 18 | `models/props/de_prodigy/wood_pallet_debris_01.mdl` |

三图 BSP 字符串中 `props_de_prodigy` 各出现 42 次（40 次模型引用 + 2 次同前缀其他字符串）；`models/props_de_prodigy` 在官方 pak 与 loose 目录均不存在。根因在 `tool/coord2map.mjs` 原 3 处错误路径，**本批已修正生成器**（`models/props_de_prodigy/...` → `models/props/de_prodigy/...`，并补中文注释），但**未重编现有 R613 VMF/BSP**，因此旧错误路径仍留在包内 BSP 中。处理原则：

- 不在打包阶段伪造/复制模型到错误路径（会掩盖源错误）；
- 在 `安装说明_R619.md`、`verify_city_r619.json`、`pack_manifest_r619.json` 与本报告中明确告警；
- 留待下一次 city 全量 `vbsp` 重编（计划与 `env_cubemap` 湿夜反射同批）统一消除。运行时引擎对缺失模型可能显示 ERROR 占位或跳过实体，属于既有 R613 基线问题，非本批打包引入。

## 7. 复现命令

```powershell
# 0) 本机 Python（避免在仓库写入用户名路径）
$py = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'

# 1) 打包（读取三图 VMF/V613 干净 BSP/NAV，写 stage → vpk.exe → 自动校验）
& $py `
  'D:\L4D2_Work\repo\tool\r619_pack_city_campaign.py' `
  --work-root 'D:\L4D2_Work' --repo-root 'D:\L4D2_Work\repo' `
  --game-root 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2' `
  --out-dir 'D:\L4D2_Work\_r619_city_vpk' --base 'city_r619_campaign'

# 2) 仅独立校验（参数与打包器内部调用一致）
& $py `
  'D:\L4D2_Work\repo\tool\r619_verify_city_vpk.py' `
  --vpk 'D:\L4D2_Work\_r619_city_vpk\city_r619_campaign.vpk' `
  --manifest 'D:\L4D2_Work\_r619_city_vpk\pack_manifest_r619.json' `
  --stage 'D:\L4D2_Work\_r619_city_vpk\city_r619_campaign' `
  --work-root 'D:\L4D2_Work' `
  --game-root 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2' `
  --out 'D:\L4D2_Work\_r619_city_vpk\verify_city_r619.json'
```

（打包器参数以 `--help` 为准；本轮实际共跑 4 次，最终 `PACK_EXIT=0`、`verify` 退出码 0。`vpk.exe` 会先在输出目录生成 `city_r619_campaign\city_r619_campaign.vpk` 再整理到目标路径；旧 stage/VPK 自动改名备份，本轮备份已走回收站。）

## 8. 证据路径

- 成品 VPK：`D:\L4D2_Work\_r619_city_vpk\city_r619_campaign.vpk`
- 最终 stage：`D:\L4D2_Work\_r619_city_vpk\city_r619_campaign\`
- 打包清单：`D:\L4D2_Work\_r619_city_vpk\pack_manifest_r619.json`（60,430 B）
- 打包摘要：`D:\L4D2_Work\_r619_city_vpk\pack_summary_r619.json`（2,379 B）
- 校验结果：`D:\L4D2_Work\_r619_city_vpk\verify_city_r619.json`（101,495 B）
- VPK 列举：`D:\L4D2_Work\_r619_city_vpk\vpk_list_r619.txt`（144 条目，原始 150 行）
- VPK 构建日志：`D:\L4D2_Work\_r619_city_vpk\vpk_build_r619.log`
- 安装说明：`D:\L4D2_Work\_r619_city_vpk\安装说明_R619.md`
- 汇总统计：`D:\L4D2_Work\repo\reports\r619_city_vpk_stats.json`
- 打包器：`D:\L4D2_Work\repo\tool\r619_pack_city_campaign.py`
- 校验器：`D:\L4D2_Work\repo\tool\r619_verify_city_vpk.py`
- 生成器路径修正：`D:\L4D2_Work\repo\tool\coord2map.mjs`（3 处 `props/de_prodigy`）
- 过程审计目录：`D:\L4D2_Work\_r619_vpk_audit\`（`audit_city_deps.py`、`make_stats.py`、`audit_result.json`、`pack_run1..4.log`、`vpk_list.txt`）
- 输入源地图：`D:\L4D2_Work\_r613_functional_fix\c{1,2,3}\gen\city_cN.{vmf,bsp}`、`gen\patched\city_cN.nav`
- 上一版包（未改动）：`D:\L4D2_Work\_r614_city_pack\city_r613_campaign.vpk`

## 9. 口径与遗留

- **未做游戏内安装/进图实测**：本批遵守不改游戏 `addons/`、不启动游戏、不编译的边界，仅做离线逐字节与闭包校验；实际安装选图、加载材质与缺失模型表现待后续专门实测。
- **数字口径**：所有条目数/字节数来自 `pack_summary_r619.json`、`verify_city_r619.json` 与 `pack_manifest_r619.json`；`vpk_list_entries=144` 来自 `vpk_list_r619.txt` 人工剔除 6 行 `CDynamicFunction:`；`kind_bytes` 来自 manifest 对 VPK 内部条目源文件字节求和；VPK 文件总大小/SHA256 由独立脚本直接读取成品计算。
- **下一步**：① 全量 city `vbsp` 重编：开启 `env_cubemap` 湿夜反射，并顺带修正上述 `props_de_prodigy` 路径（生成器已改）；② 其他类型（metro/island/wheat/maze/bridge）材质 M-P1；③ Q5/Q6 技术债与 city 216 全量实拍；④ R620–R624 形状与总回归。中间目录 `_r619_vpk_audit` 暂保留作证据，后续按回收站清理。

---

验证来源：本报告全部数字均由 `D:\L4D2_Work\_r619_city_vpk\pack_summary_r619.json`、`verify_city_r619.json`、`pack_manifest_r619.json`、`vpk_list_r619.txt` 与 `D:\L4D2_Work\repo\reports\r619_city_vpk_stats.json` 直接读取或汇总，未估算。