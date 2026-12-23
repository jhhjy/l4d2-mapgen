# R614：city 三关战役 VPK 重打（含 R613 三图 BSP/NAV + 三图 .assets + 安装说明）

- 日期：2026-12-23
- 结论：**已基于 R613 最终成品重打 `city_r613_campaign.vpk`：252,227,405 B，SHA256 `78D28B6ABE2C6B7DD20D8EB7AA6988961E1F34B60548BA3C4D0457423CB151E6`，包内 105 个条目全部逐字节校验通过（3 BSP + 3 NAV + 3×32 assets + addoninfo + mission + README_INSTALL）。**
- 产物目录：`D:\L4D2_Work\_r614_city_pack\`
  - `city_r613_campaign.vpk`（成品包）
  - `verify_city_r613.json`（逐条目校验结果，`all_match=true`）
  - `pack_summary_r613.json`（输入/产物 SHA256 汇总）
  - `安装说明_R613.md`（包外安装说明，与包内 `README_INSTALL.txt` 同文）
  - `city_r613_campaign\`（打包舞台，保留供复核）
  - `vpk_build.log`（vpk.exe 日志）
- 新增仓库工具：`tool\r614_pack_city_campaign.ps1`（中文注释，UTF-8 with BOM）、`tool\r614_verify_city_vpk.py`（中文注释）。

## 1. 用户指令 / 主代理裁定 / 子代理建议

### 1.1 用户指令（任务书与长期授权）
1. 仅本机 Windows 执行；只本地提交不 push；代码全中文注释；质量优先；不设时间/额度上限；技术问题主代理直接裁定；不中途请示。
2. 队列 Q5 下一批：重打含 R613 三图 BSP/NAV 的 `city_r613_campaign.vpk`，补 `.assets` 入包与安装说明。

### 1.2 主代理裁定
1. **独立城市打包脚本**：不改旧的 `pack_campaign_vpk.ps1` 五类主题逻辑（避免回归其它已交付战役），新增 `tool\r614_pack_city_campaign.ps1` 专用于带每图 `<map>.assets` 的 city 三关战役；验证逻辑独立为 `tool\r614_verify_city_vpk.py`。
2. **每图 assets 独立挂载路径**：按 Source/L4D2 的 `<map>.assets` 约定，将 c1/c2/c3 各自的 32 个资产分别放入 `maps/city_cN.assets/materials|models|scripts/...`（共 96 条），不合并成单套；这样三图各自 `urban_random.nut` 随机化脚本随图加载。
3. **`urban_random.nut` 允许三图不同**：逐字节核对发现 31 个材质/模型/skybox 文件三图哈希一致，仅 `scripts/vscripts/urban_random.nut` 三图各不相同（c1 `4FC02E46…7799B61`、c2 `CF55F9EE…0AD82`、c3 `76F0574F…2EC08A1`）。该脚本为程序化随机化脚本，按图独立生成属预期；校验脚本改为“结构 32×3 全在 + 31 个共享文件逐字节一致 + 三图脚本均存在”口径，不误报。
4. **路径小写口径**：`vpk.exe` 会把包内路径全部转小写（`README_INSTALL.txt`→`readme_install.txt`），校验脚本统一按小写键匹配并保留在报告中说明。
5. **不自动安装进游戏**：只在 `_r614_city_pack` 生成包与校验，不改动游戏 `addons/`、`missions/`、Steam 根目录；安装步骤写入包内 `README_INSTALL.txt` 与包外 `安装说明_R613.md`。

### 1.3 子代理建议
- 本轮无子代理参与，无子代理建议。

## 2. 包内输入（全部来自 R613 最终成品）

来源：`pack_summary_r613.json` 与 `verify_city_r613.json`（两者均由脚本对磁盘源文件重新计算 SHA256）。

| 关卡 | BSP 源 | BSP 字节 | BSP SHA256 | NAV 源 | NAV 字节 | NAV SHA256 | NAV header offset12 |
|---|---|---|---|---|---|---|---|
| city_c1 | `_r613_functional_fix\c1\gen\city_c1.bsp` | 62,264,768 | `E2BD2173E53CF558863FF2EF4851EF73075806031A146BF60D28F40B75D33B84` | `c1\gen\patched\city_c1.nav` | 15,286,622 | `F6F04020B5D2C7E6F0EB5BFEE224CF196373D53D438D5A1B7BC64DBA45A5FF18` | 62,264,768（=BSP） |
| city_c2 | `_r613_functional_fix\c2\gen\city_c2.bsp` | 59,396,744 | `0CB3897BBDB1721283824652FD7B2AFDFD8AA07B2B0A4FB8E64645FE54340547` | `c2\gen\patched\city_c2.nav` | 16,601,674 | `041D8427846C3F8515A34FA406F1C60593205248994055C94E53798E4E7A6330` | 59,396,744（=BSP） |
| city_c3 | `_r613_functional_fix\c3\gen\city_c3.bsp` | 63,397,980 | `BD27BF497B36A5144B9CC0F5D33B61292459A472526C686E208B7EC34BFD2B0D` | `c3\gen\patched\city_c3.nav` | 16,182,346 | `9AD3180A58DE82639384AEBBED1C6CBFCEE129E18591DA4416E93A42E4CE82D3` | 63,397,980（=BSP） |

- 三图 BSP 均以 `VBSP` 魔数开头（`verify_city_r613.json` 各 `magic_vbsp=true`）；三份 NAV 魔数均 `0xFEEDFACE` 且 `nav_header.ok=true`。
- 三图 BSP/NAV 大小与 R613 报告一致；本表 SHA256 与 R613 报告 MD5 为不同摘要算法，互不冲突。

### 2.1 每图 assets（三图各 32 文件，6,363,270 B；三图合计 96 文件，19,089,810 B）

来源：`verify_city_r613.json` 的 `assets` 与 `entry_results`（`kind=asset`）。

- `materials/` 27 个：`coord2map/` 的 `ac_outdoor_clean.vtf`、`city_comp3/5/7.vmt` + 对应 3 张 `_mask.vtf`、`frame_alu.vmt`、`metal_panel.vmt`、`metal_roof_charcoal/graphite/slate.vmt`、`neon_breath/flicker/pulse.vmt`、`shopfront.vmt`、`tower_clad.vmt`、`walnut_fluted.vtf` + `_normal.vtf`、`window_lit.vmt`；`models/coord2map/ac_outdoor_clean001.vmt`；`skybox/sky_city_night2_hdr{bk,dn,ft,lf,rt,up}.vmt` 6 个。
- `models/` 4 个：`models/coord2map/ac_outdoor_clean001.{dx90.vtx,mdl,phy,vvd}`。
- `scripts/` 1 个：`scripts/vscripts/urban_random.nut`（三图各自独立版本）。
- 31 个共享材质/模型/skybox 文件三图逐字节一致（`assets_shared_identical=true`）；`urban_random.nut` 三图 sha256 各不相同且三图均存在（`urban_random_present_all_maps=true`）。

## 3. 包结构、大小与逐字节校验

- 包内条目 **105 = 3 BSP + 3 NAV + 96 assets + 3 元数据**（`addoninfo.txt`、`missions/city_r613.txt`、`readme_install.txt`）。
- 包大小：**252,227,405 B**（R612 包 233,115,239 B；增加 19,112,166 B，其中三图 assets 19,089,810 B + 元数据/对齐 22,356 B）。
- SHA256：**`78D28B6ABE2C6B7DD20D8EB7AA6988961E1F34B60548BA3C4D0457423CB151E6`**（`verify_city_r613.json` 与 `pack_summary_r613.json` 同值）。
- `srctools.vpk.VPK` 校验（`verify_city_r613.json`）：
  - `entries_expected=105`、`entries_actual=105`、`missing=[]`、`extra=[]`；
  - 105 个条目全部 `match_src=true`（`entry_results` 105/105 `ok=true`）；
  - `map_files` 6 项全 `match_src=true`，3 个 NAV `nav_header.ok=true`，3 个 BSP `magic_vbsp=true`；
  - `metadata_checks`: `mission_ok=true`、`mission_order_ok=true`（city_c1→city_c2→city_c3 顺序正确）、`addon_ok=true`、`readme_ok=true`、`meta_ok=true`；
  - `all_match=true`。
- 另外用游戏自带 `bin\vpk.exe l` 列包，非 CDynamicFunction 输出行数 **105**，与 srctools 条目数一致（`pack_summary_r613.json` 旁证；命令输出未另存文件，可用 `vpk.exe l city_r613_campaign.vpk` 复现）。

### 3.1 元数据内容
- `addoninfo.txt`：`addonTitle="城市：三关战役（R613 功能终态）"`、`addonName="city_r613"`、`addonVersion="613"`；字节 297。
- `missions/city_r613.txt`：mission 名 `cityr613`，合作模式三章 `city_c1`（1: 街区入口）→`city_c2`（2: 楼群推进）→`city_c3`（3: 天台终局）。
- `readme_install.txt`（源 `README_INSTALL.txt`，1,975 B）：含包内清单、三图 BSP/NAV 字节、安装到 `left4dead2\addons\`、战役不显示时把 `missions/city_r613.txt` 解到 `left4dead2\missions\`、控制台 `map city_c1`、旧包冲突提示与回收站删除提示。

## 4. 工具脚本与复现

### 4.1 `tool\r614_pack_city_campaign.ps1`（新增，全中文注释，UTF-8 with BOM）
- 参数：`-WorkRoot D:\L4D2_Work\_r613_functional_fix`、`-OutDir D:\L4D2_Work\_r614_city_pack`、`-GameRoot`、`-Python`、`-Base city_r613_campaign`。
- 步骤：输入校验（BSP/NAV/assets 存在、NAV 魔数与 offset12==BSP 长度、每图 assets 恰 32 文件）→ 拷贝到舞台 `city_r613_campaign\maps\city_cN.{bsp,nav}` 与 `maps\city_cN.assets\` → 写 addoninfo/mission/README → 调用 `bin\vpk.exe` → 调用 `r614_verify_city_vpk.py` 校验 → 输出 `pack_summary_r613.json`。
- 安全：旧舞台/旧 VPK 存在时用 `Move-Item` 改名为 `stage_bak_*`/`vpk_bak_*`（不永久删除）；不写游戏目录；不调用编译/游戏。
- 复现命令：
  ```powershell
  & 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -NoProfile -ExecutionPolicy Bypass -File 'D:\L4D2_Work\repo\tool\r614_pack_city_campaign.ps1'
  ```
  实测输出 `PACK_EXIT=0`，端到端耗时 3s（含复制/打包/105 条校验）。

### 4.2 `tool\r614_verify_city_vpk.py`（新增，全中文注释）
- 用 `srctools.vpk.VPK` 读取包内 105 条，逐条与源文件 SHA256 比对；校验 BSP `VBSP` 魔数、NAV `FEEDFACE`+`offset12`、mission 章节顺序、addoninfo/README 关键字段、assets 结构（32×3、31 共享一致、`urban_random.nut` 三图均存在）。
- 失败即返回退出码 1；`ALL_MATCH=True` 才 0。

### 4.3 调试中修复的三处真实问题（均已验证）
1. `OutDir` 首次不存在时脚本直接报“路径不存在”→ 改为自动 `New-Item` 创建。
2. 校验脚本把 `city_c1.assets` 映射成 `asset_summary['city_c1']`（键实际为 `c1`）→ `KeyError`；改为 `split('.')[0].replace('city_','')`。
3. `vpk.exe` 小写化路径导致 `README_INSTALL.txt`/`readme_install.txt` 被误报缺失+多余，且 README 文本按大写键取不到 → 统一小写键匹配；同时发现 `urban_random.nut` 三图不同，修正 assets 一致性判据为“除该随机脚本外 31 个文件一致”。

## 5. 未做/风险/后续

- **未安装进游戏做选图/进图实测**：本轮只做本地成品 VPK 与逐字节/结构校验，未修改游戏 `addons/`/`missions/`，未启动游戏，Steam 目录零写入。安装步骤已写入包内 README 与包外 `安装说明_R613.md`。
- 包内三图 BSP/NAV/资产与 R613 工作目录逐字节一致；但 R613 的实拍/门禁证据仍引用各自工作目录 `gate_r613.json` 等，本包本身不重复携带实拍图。
- 备份：迭代中旧舞台/旧 VPK 已 `Move-Item` 为 `stage_bak_20261223212337`、`stage_bak_20261223212427`、`vpk_bak_20261223212337_city_r613_campaign.vpk`、`vpk_bak_20261223212427_city_r613_campaign.vpk`（未删，用户可后续统一清理）。
- 后续队列：metro M26 真锁钥/第二废车厢（需先离线平面+NAV 试算，R603 M26 评估已列方案）；city `TruckPath01` 缺失小修；Q6 216 全量实拍与最终 GitHub 隐私清洗。
- 本地提交：`git add tool/r614_pack_city_campaign.ps1 tool/r614_verify_city_vpk.py reports/r614_city_campaign_vpk.md`，未 push。
- 2026-12-23 后续授权：用户明确表示“我允许提交了”，据此允许把本地提交推送至 `origin/main`；推送前隐私复核发现本脚本默认参数含本机用户目录路径，已改为留空时从 `$env:LOCALAPPDATA` 自动推导（未写死用户名），并 amend 进 R614 提交，避免新推送历史泄露本机路径。

## 6. 信心指数

**9.5 / 10**。VPK 条目、BSP/NAV/96 资产均由独立 srctools 校验与源文件逐字节一致，且用游戏自带 `vpk.exe l` 复核条目数 105；扣 0.5 为本轮未安装进游戏做选图实测（按任务范围只要求重打/补资产/安装说明，未冒充实测通过）。