# R649 桌面控制台 `-Package` 三关战役 VPK 素材闭包自包含化与干净环境打包验收

- 日期：2026-12-27
- 基线提交：`d52c5f3925485c1bd9a7c45b8297de3308511efc`（R648）
- 结论：**PASS（6/6 类型、18 张地图；`r649_verify.json` 为 `ALL_PASS=True`，0 错误）**
- 范围：控制台 `-Package` 三关战役 VPK 的素材闭包、冲突策略、credits 来源与干净环境实跑；不改动正式发布包、不推送
- 统计与逐类原始数字：`reports/r649_console_package_self_contained_stats.json`（24,824 B，SHA256 `B58216C7DC85286B150E42C8A88D7CE751A3DAE45E04E427062F8CC052A24870`）

## 1. 问题与目标

R648 已验证默认真实游戏目录的只读编译链路，但干净克隆中执行 `tool/build_type_campaign.ps1 -Package` 仍存在自包含缺口：

1. 旧逻辑只把每张图自己的 `.assets` 复制进打包目录，并依赖 `maps\_pack_island` 兜底公共材质；干净仓库没有 `generated`、`.cache` 与 `_pack_island`，island / metro / bridge / maze / highrise 等主题的自制 VMT / VTF / 模型 / 脚本会缺失。
2. 真实 Steam 安装（`D:\SteamLibrary\steamapps\common\Left 4 Dead 2`）没有 loose `maps/credits.bsp`，官方 VPK 内也没有该地图；仅靠游戏目录回退会让终局地图在干净真实游戏上打包失败。

R649 的目标：让控制台默认参数下的 `-Compile -Package` 在“只有仓库 + 只有干净游戏模板”的环境里，只靠仓库内素材与夹具即可打出与 R631 正式包素材闭包逐条一致的自包含三关战役 VPK。

## 2. 代码与夹具改动

| 文件 | 字节 | SHA256 | 改动要点 |
|---|---:|---|---|
| `tool/deploy_compile_assets.mjs` | 20,881 | `BB713F4A86865ECB213AA81D978D65F70B5322F0428E032470DD143796A3A421` | 新增可选 `--stage-dir <dir>` 打包 staging 模式：写入根切到 stageDir 且仍做路径逃逸校验；manifest 标 `round:'R649'`、`mode:'package-stage'`、`source.package_stage_dir`、`source.write_root`、`summary.package_stage:true`。stage 模式遇同名异内容不静默覆盖：保留先入（首图）版本，记录 `stage_conflicts`（`rel`/`kept_sha256`/`incoming_sha256`/`incoming_source`），summary 增 `files_conflict_kept`，冲突行 `action='conflict_kept_existing'` 且 `sha256` 为 staging 实际哈希、另存 `incoming_sha256`。计数口径 `planned = copied + unchanged + conflict_kept`，日志打印“冲突保留=”。 |
| `tool/build_type_campaign.ps1` | 107,740 | `C273C967F6651E03FAEACC1973E1DC8CD04DF72DCEC6F3F84AF68CA201FCBE73` | 新增 `Invoke-StagePackageAssets`：逐图调用 deployer `--stage-dir $stageRoot`，manifest 写 `<map>.packassets.json`（兼容 `Out\<map>.packassets.json`）；新增 `Test-SeedHintOnlyScriptDiff` 白名单，只允许 `scripts/vscripts/urban_random.nut` 的 `// Seed hint: N` 与 `SEED_HINT <- N;` 两行差异，其余任何冲突硬失败；替换旧 `.assets` 复制与 `_pack_island` 兜底；报告新增 `pack_asset_results`、`pack_resolved_conflicts`、`pack_stage_root`、`credits_bsp_source`。 |
| `tool/fixtures/credits.bsp` | 1,398,632 | `CDDA253EE964D71554D7454C395BAC3F8DFAE3B9232833D024E37CFA952A19B7` | 新增官方终局地图夹具（`VBSP` 魔数），供真实游戏无 loose `credits.bsp` 时回退；与 R631–R638 正式包同哈希。 |
| `tool/fixtures/README_credits.md` | 1,214 | `18C74C19D9D550F6523C7A6F7D0680024F71771208DB0A8DAD8E9E3235BE85B7` | 记录夹具来源、读取优先级（游戏 side loose → 仓库夹具）、哈希表与用途。 |
| `.gitignore` | 3,748 | `5A0EEFAE094BE0A4F5C013C7E5FD1E96B26DB9CDB135ECAA80F0AFEE01B0F97D` | 在 `*.bsp` 后增加 `!/tool/fixtures/credits.bsp` 例外，确保夹具随仓库分发。 |

补充说明：新增代码均带中文注释；deployer 仅新增 staging 分支，不改变既有 `--compile` 部署语义；构建器优先游戏侧 loose `credits.bsp`，否则回退 `$Work\tool\fixtures\credits.bsp`，复制前校验 `VBSP` 魔数并写入 `credits_bsp_source`。

## 3. 干净环境与实跑方法

- **影子仓库**：从 HEAD `d52c5f3` 用 `git archive` 解出 692 个文件，叠加最终 5 个仓库文件（deployer、build 脚本、`.gitignore`、`credits.bsp`、`README_credits.md`），初始无 `tool/generated`、无 `tool/.cache`、无 `maps/_pack_island`。这是提交前的干净解包叠加最终文件（提交后即为仓库内容），不是已提交克隆。
- **隔离游戏目录**：`final\iso_game` 初始 147 个文件 = 146 个干净模板硬链接 + `bin\vpk.exe`，**无 loose `credits.bsp`**（`loose_credits_initial=false`），不触碰真实游戏安装。
- **控制台默认参数**：`-Type <t> -Name <t> -Center 22.8170,108.3665 -OutDir final\out_<t> -GameDir final\iso_game -Compile -Package -Weather auto -TimeOfDay auto`；顺序 bridge → maze → metro → island → wheat → highrise；设置 `NODE_OPTIONS=--import=file:///D:/L4D2_Work/_r647_work/offline_fetch_guard.mjs` 禁止离线环境外网抓取。
- **独立验收脚本**：`_r649_work\verify_r649.py`，用 `srctools.vpk.VPK` 独立解包比对：stage manifest 与磁盘文件哈希、VPK 条目与 staging 全文件逐字节相等、必需条目、`maps/credits.bsp` 固定哈希与来源、冲突仅 Seed hint 两行差异、与 R631 正式包自制闭包逐条对照。
- 最终证据一律取 `D:\L4D2_Work\_r649_work\final\`；根目录下较早的 pre-final 产物已被最终证据取代，不作为本报告依据。

## 4. 六类实跑结果

| 类型 | 耗时 s | exit | VPK 字节 | VPK 条目 | 自定义条目 | 冲突保留 | R631 正式包闭包对照 | credits 来源 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| bridge | 22.671 | 0 | 45,242,581 | 20 | 14（materials 14） | 0 | 14/14 逐条一致 | 仓库夹具 |
| maze | 53.728 | 0 | 92,543,240 | 18 | 12（materials 12） | 0 | 12/12 逐条一致 | 仓库夹具 |
| metro | 187.223 | 0 | 101,946,131 | 80 | 74（materials 73、scripts 1） | 2 | 74/74 逐条一致 | 仓库夹具 |
| island | 117.145 | 0 | 207,280,780 | 62 | 56（materials 55、scripts 1） | 0 | 56/56 逐条一致 | 仓库夹具 |
| wheat | 408.952 | 0 | 186,378,361 | 71 | 65（materials 49、models 15、scripts 1） | 0 | 65/65 逐条一致 | 仓库夹具 |
| highrise | 364.408 | 0 | 345,355,086 | 143 | 137（materials 132、models 4、scripts 1） | 2 | 137/137 逐条一致（对照 R631 city） | 仓库夹具 |
| **合计** | **1,154.127** | **6/6=0** | **978,746,179** | **394** | **358** | **4** | **6/6 类型一致** | **6/6 夹具** |

- 六类 stderr 均为 0 B，日志错误关键词命中均为 0。
- highrise 即控制台六类中的 city 主题；R631 正式包以 `city` 命名该主题三关，两者素材闭包均为 137 条且逐条路径/字节/哈希一致（missing 0、extra 0、mismatch 0），因此按 R631 city 正式包对照。
- 六套 VPK SHA256：bridge `F440722C9A2AFBB43952BAEC174A4199DFDC8CCE7BF36881E2D3FEB14CB82075`；maze `BAF01B4A7409617EE8D4FCDF77E612177FF0E3E305FF8B706EB1E3C5BE79255E`；metro `248BF7D0E4B3AD66E62D4659B24D49593DFB11C24FA24BA43B1D1E4DA1570540`；island `E77F3E5A983D07D68E0F88ED9F58312084F6DA6005F40CED4762BA03EA1B00DD`；wheat `2BC69BD93D373A05C37D394EC13AE2FA78741FAF9435583516D2EBF19967F314`；highrise `77644A3EEA816497B147B03D2585455E299DB6BEE48DA881F43256AC87E18892`。

### 4.1 staging 规划与冲突

- 18 张地图 staging 操作合计：`planned 1,063 = copied 358 + unchanged 701 + conflict_kept 4`，逐条磁盘核对 `verified 1,063`；六套 staging 去重文件字节合计 582,217,137 B。各图 `planned` 为其去重素材闭包大小：bridge 14、maze 12、metro 74、island 56、wheat c1/c3 为 65 且 c2 为 54、highrise 137；同一主题后两关大量条目与首图同哈希，计入 `unchanged` 而不重复复制。
- 全量仅 4 条同名异内容冲突，全部命中白名单 `scripts/vscripts/urban_random.nut` 的 Seed hint 两行差异，均保留首图版本并记录入/保留哈希：
  - metro_c2、metro_c3 对 metro_c1（保留 `2caa29c3457c…`；incoming `411ff4562db7…` / `435777e873a5…`）
  - highrise_c2、highrise_c3 对 highrise_c1（保留 `4fc02e46bb9a…`；incoming `cf55f9eef8fe…` / `76f0574f2160…`）
- 其余任何同名异内容都会硬失败，不存在静默覆盖。

### 4.2 VPK 与 staging 一致性

`r649_verify.json` 6/6 PASS、errors=0：六套 VPK 共 394 个条目（含 BSP、概览、终局地图、元数据与 358 条自制素材）与各自 staging 全量文件逐字节一致，staging 文件与 manifest 哈希一致；六套 `maps/credits.bsp` 哈希均为 `CDDA253EE964D71554D7454C395BAC3F8DFAE3B9232833D024E37CFA952A19B7`，`credits_from_repo_fixture=True`，`credits_bsp_source` 指向影子仓库夹具。

## 5. 只读与环境不变量

| 对象 | 前后文件数 | 快照 SHA256（前=后） | 结论 |
|---|---:|---|---|
| 真实游戏 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2` | 84,441 → 84,441 | `0CEDAA8D248F9CFE6C33E1D66013EEECBE2BCDA41EB9256C99989E31FFA1987F` | 0 新增 / 0 删除 / 0 修改 |
| 干净模板 `_r643_work\compilegame_clean` | 146 → 146 | `ED20E949BFB391BFA9615C934269332CDA5FAF3E3E89797B6220E9CA208FA395` | 未改动 |
| 隔离 GameDir `final\iso_game` | 147 → 427 | 逐文件清单比对 | 新增 280 / 删除 0 / 修改既有 0 |

- 隔离 GameDir 新增 280 项全部在 `left4dead2\materials|models|scripts` 白名单：`materials\coord2map` 243、`materials\models` 11、`materials\skybox` 6、`models\coord2map` 4、`models\props_foliage` 15、`scripts\vscripts` 1；无 `addons` 新增。
- 影子仓库 692 → 734（+42）：仅 6 份 `reports/r148_campaign_<type>.json` 与 36 个 `maps/overviews` 运行产物；运行后仍无 `tool/generated`、`tool/.cache`、`maps/_pack_island`；canonical `tool/asset-index.json` SHA256 `38CD24122D6CE3FA27D06B699CED04F37CF9C418214D19F87A9810E3CD11FDDA` 前后不变。
- 运行前后残留编译/游戏/vpk 进程数均为 0；未启用 `-NavGenerate`。

## 6. 边界与未覆盖项

1. 六类以 `build_type_campaign.ps1` ValidateSet / 控制台 Catalog 为准：bridge、maze、metro、island、wheat、highrise。`city` 不是控制台 `-Type` 名（highrise 即 city 主题）；`-Type city` 会直接参数校验失败、不产生编译，本轮未重试。
2. `cruise` / `skyisle` 属实验分支，不在控制台六类面板，本轮未实跑。
3. 本轮验证素材闭包自包含与 VPK 打包，不启用 `-NavGenerate`；六套 fresh VPK 不含 `.nav` 条目，正式可玩包仍按既有 NAV 流程生成/并入。
4. 正式发布 VPK / NAV / 实机沿用 R638 终验；本轮产物全部在 `_r649_work` 隔离目录，不覆盖正式交付包，也未对 fresh VPK 做游戏内挂载实拍（本轮为打包链路验收）。
5. R644–R649 仅本地提交；12:00–24:00 授权窗口内直连 push 并用 `git ls-remote origin refs/heads/main` 核验成功后才统一改 QUEUE 为 DONE。
6. 影子仓库是 HEAD 干净解包 + 最终 5 文件叠加；测试时 R649 尚未产生提交，因此不等于“提交后的全新 clone”。代码文件在影子仓库与工作仓库的 SHA256 逐一相同（deployer、build 脚本、asset-index、credits 夹具）。

## 7. 验证来源

| 证据 | 路径 | SHA256 |
|---|---|---|
| 独立验收结果（6/6 PASS） | `D:\L4D2_Work\_r649_work\final\r649_verify.json`（16,833 B） | `30921C59CE9AEC8722BA68417D0F12DBBC612645E75EBF8358D3741396537332` |
| 环境不变量 | `D:\L4D2_Work\_r649_work\final\env_verify.json`（1,573 B） | `40F23DF45895B7F1C73F129F88785E1EBB88133BE430B7CDE0E6EAF714F1E12D` |
| 六类耗时/退出码 | `D:\L4D2_Work\_r649_work\final\logs\full_<type>.meta.json`、`full_<type>.out.log`、`full_<type>.err.log` | 由统计 JSON `builds[]` 汇总 |
| 六类构建报告 | `D:\L4D2_Work\_r649_work\final\repo_shadow\reports\r148_campaign_<type>.json` | 含 `pack_asset_results` 与 `credits_bsp_source` |
| staging manifest | `D:\L4D2_Work\_r649_work\final\out_<type>\<map>.packassets.json` | 每图逐条文件记录与冲突记录 |
| 六套成品 VPK | `D:\L4D2_Work\_r649_work\final\out_<type>\<type>_campaign.vpk` | 见 4 节逐类哈希 |
| 统计 JSON | `D:\L4D2_Work\repo\reports\r649_console_package_self_contained_stats.json` | `B58216C7DC85286B150E42C8A88D7CE751A3DAE45E04E427062F8CC052A24870` |

说明：本报告所有耗时、字节、条目、冲突、文件数与哈希均来自上述落盘证据文件，未手填估算；统计 JSON 由 `final\build_stats_r649.py` 从 `r649_verify.json`、六类 meta 日志、构建报告、`env_verify.json` 与快照自动汇总生成。

## 8. 信心指数

**9.4 / 10**。扣分点仅在于：① 干净环境为“HEAD archive + 最终文件叠加”而非提交后的全新 clone（文件哈希已验证一致）；② fresh VPK 未在本轮做游戏内挂载与 NAV 实机回归，正式可玩性仍由 R638 终验覆盖。