# R636 自制材质/模型上传与打包/生成源仓库优先收口

- 日期：2026-12-26
- 基线 HEAD：`6f54f44`（R635 已推送）
- 用户要求：2026-12-26 用户询问“自制的材质是否有上传”，并明确授权“允许自制的材质上传和使用”；同时确认允许上传 GitHub。
- 主代理裁定：质量优先，把自制材质/模型的仓库真源补齐到“仓库内全部 VMT 本地依赖 0 缺口、六套最终 VPK 所有自制材质/模型条目来源仓库且哈希一致”；不启用 Git LFS；新增素材直接进入 Git 对象库；不改地图几何、BSP、NAV、门禁或探针阈值，不启动游戏、不重新编译。
- 结论：**已完成并提交**。198 个新增素材/模型/脚本文件（534,844,892 B）入库；`.gitignore` 放行自制 VTF/模型；生成器与最终打包器改为仓库优先；六套 VPK 已重打并终验，6/6 `ALL_MATCH=True`、`warnings_clean=True`、非仓库来源自制材质/模型 0、哈希不一致 0；仓库自制材质闭包审计 `local_missing=0`。

## 一、入库前基线（来源：`_r636_work/r636_inventory.json`）

- GitHub 原先仅跟踪 125 个 `.vmt`、0 个 `.vtf`；盘上 `repo/materials/coord2map` 已有 155 个 VTF（470,319,926 B）被 `.gitignore` 忽略。
- `_r633_work/city/c1/gen/city_c1.assets` 带 4 个 `models/coord2map/ac_outdoor_clean001.*`；`tool/generated/materials/coord2map/hazard_stripe.vmt/.vtf` 被 bridge 使用；`materials/decals/coord2map_tower_emblem.vtf` 1,398,320 B 已在盘但未跟踪。
- `wheat_c3.assets` 缺失 33 项（61,582,419 B）：13 个 VTF（8 个 coord2map 农田/水田/土壤 + 5 个 `materials/models/props_foliage/coord2map_*field.vtf`）+ 4 个 VMT（`neon_breath/flicker/pulse`、`window_lit`）+ 15 个田类作物模型文件（5 作物 × `.mdl/.vvd/.dx90.vtx`）+ 1 个 `scripts/vscripts/urban_random.nut`（5,626 B）。
- 六套最终 VPK 内 `materials/coord2map/` 条目数已为 wheat 39 / maze 12 / metro 73 / bridge 14 / city 125 / island 55；重打前六包合计 1,121,879,022 B / 418 条、6/6 ALL_MATCH。

## 二、实际改动

### 1. 素材入库（脚本 `_r636_work/r636_import_assets.py`，逐项源/目标/SHA256）

| 分组 | 文件数 | 字节数 | 来源与去向 |
|---|---:|---:|---|
| `wheat_c3_assets_missing` | 33 | 61,582,419 | `_r633_work/wheat/c3/gen/wheat_c3.assets` → `repo/materials/...`、`repo/models/props_foliage/...`、`repo/scripts/vscripts/urban_random.nut` |
| `city_derived_model` | 4 | 57,926 | city_c1.assets → `repo/models/coord2map/ac_outdoor_clean001.*` |
| `bridge_hazard_stripe` | 2 | 262,362 | `tool/generated/materials/coord2map/hazard_stripe.vmt/.vtf` → `repo/materials/coord2map/` |
| `island_damp_dependency`（主代理追加闭包） | 3 | 1,223,939 | 游戏 loose `materials/coord2map/island_sand.vmt/.vtf/_n.vtf` → `repo/materials/coord2map/` |
| `decals/coord2map_tower_emblem.vtf` | 1 | 1,398,320 | 盘上已有，仅解除忽略并首次跟踪 |

- 入库执行结果：首轮 PLAN 39 / COPIED 39 / SKIPPED_SAME 0 / ERRORS 0；追加闭包后 PLAN 42 / COPIED 3 / SKIPPED_SAME 39 / ERRORS 0，逐项 SHA256 校验一致（`_r636_work/r636_import_plan.json`）。
- 新增待跟踪文件合计 **198 个 / 534,844,892 B**：172 VTF + 6 VMT + 19 模型文件（6 `.mdl` + 6 `.vtx` + 6 `.vvd` + 1 `.phy`）+ 1 VScript。细分：`materials/coord2map` 166 VTF / 505,362,153 B 与 124 VMT；`materials/decals` 1 VTF / 1,398,320 B；`materials/models` 5 VTF / 27,963,120 B（另有既有 6 VMT）；`models/` 19 文件 / 114,455 B；`scripts/vscripts/urban_random.nut` 5,626 B。
- 未纳入：既有未跟踪 `reports/r148_campaign_{bridge,island,maze,wheat}.json` 始终排除；`scripts/vscripts/r88_weather*.nut` 6 个历史实验脚本保持被 `.gitignore` 忽略。

### 2. `.gitignore` 与 README

- 保留白名单制：新增只放行 `/models/` 与窄白名单 `/scripts/vscripts/urban_random.nut`（`/scripts/*` 忽略、仅放行单一 `.nut`）；第四节删除 `/materials/*.vtf`、`/materials/**/*.vtf`，第五节删除全局 `*.vtf`；`/tool/generated/` 与 `/tool/*.vtf` 继续忽略。
- `README.md` 第 34 行更新为 `materials/`（`.vmt` + R636 起自制 `.vtf` 均入库）与新增 `models/` 行；第 154–156 行“已知限制”改为自制 `.vmt/.vtf/模型` 自 R636 起随仓库上传，`.bsp/.nav/.vpk` 仍不入库。

### 3. 生成源 `tool/coord2map.mjs`（全中文注释，`node --check` exit 0）

- city 派生空调模型源改为优先 `models/coord2map`，缺失才回退 `tool/generated/models/coord2map`。
- 田类材质源改为优先 `materials/coord2map`、`materials/models/props_foliage`，再回退两处 `tool/generated/materials/...`；用 `_farmMatSeen` 去重，仓库同名不再被 generated 覆盖。farm 模型先查 `models/props_foliage`，再回退 `tool/generated/farm/models/props_foliage`。
- `--package` 舞台先放仓库 `materials/coord2map` 的 `.vmt/.vtf`，再用 generated 补齐仓库未收录文件；过滤 rain/snow 与非 vmt/vtf 缓存；地图本地 `assets/materials` 改为 `copyTreeNoOverwrite`，不覆盖已从仓库放入的同名素材。

### 4. 最终打包器 `tool/r631_pack_final_campaigns.py`（全中文注释，`py_compile` exit 0）

- docstring 增 R636 素材口径；`find_vmt` / `find_vtf` 搜索顺序改为 `(REPO, *asset_roots, gen_root)`；模型多件套搜索改为 `(REPO, *asset_roots)`。
- 六包仍从各 `.assets` 取脚本/天空盒等非仓库素材；VMT/VTF/模型全部优先仓库，仓库缺失才回退旧 `.assets` 或 generated 兜底。

## 三、仓库材质闭包审计（来源：`_r636_work/r636_repo_audit.py` → `r636_repo_audit.json`）

- 仓库 `materials/` 共 131 个 VMT、172 个 VTF（534,723,593 B）、2 PNG、1 JSON；全部 VMT 的本地贴图依赖 187 条，`local_missing=0`、`unknown_non_official_refs=0`（官方 VPK 索引 38,004 条）。
- 初次审计发现已跟踪的 `materials/coord2map/island_damp.vmt` 引用 `coord2map/island_sand` 与 `island_sand_n`，仓库缺失；已从游戏 loose 补齐 `island_sand.vmt/.vtf/_n.vtf` 3 文件后闭包清零。
- 说明：`wheat_c3.assets` 的 33 项实际含 1 个 VScript，报告与统计按真实构成披露；`urban_random.nut` 只作为文件入库，不改变打包器“按各图 `.assets` 取 VScript、仅 SEED_HINT 冲突取 c1 规范版”的既有策略。

## 四、六包重打与终验（来源：`_r631_pack/six_pack_summary_r631.json`、`_r636_work/r636_verify.json`）

重打命令：`python tool\r631_pack_final_campaigns.py`（全六类），exit 0，日志 `_r636_work/logs/pack_r636_six.log`（`ALL_DONE 6/6`）。

| 类型 | 重打后 VPK 字节 | R635 字节 | 变化 | 条目 | `materials/coord2map` 条目 | 相对 R635 SHA/内容 |
|---|---:|---:|---:|---:|---:|---|
| island | 223,394,673 | 223,394,671 | +2 | 66 | 55 | SHA 变化，仅 `readme_install.txt` 不同 |
| wheat | 196,860,092 | 196,860,092 | 0 | 75 | 39 | SHA 完全相同 |
| maze | 97,848,906 | 97,848,906 | 0 | 22 | 12 | SHA 完全相同 |
| metro | 110,619,233 | 110,619,233 | 0 | 84 | 73 | SHA 完全相同 |
| bridge | 50,164,147 | 50,164,147 | 0 | 24 | 14 | SHA 完全相同 |
| city | 442,991,975 | 442,991,973 | +2 | 147 | 125 | SHA 变化，仅 `readme_install.txt` 不同 |
| **合计** | **1,121,879,026** | **1,121,879,022** | **+4** | **418** | — | 4 包 SHA 相同，2 包仅 README 不同 |

- 六包全部 `ALL_MATCH=True`、`warnings_clean=True`、`conflicts=0`、`missing_texture_refs=0`、`missing_material_refs=0`、`missing_model_refs=0`；`resolved_conflicts` 为 metro 2 / city 2，`official_texture_refs` city 3（`buildings/composite003/005/007`）。
- 终验：`six_all_match=true`、`six_warnings_clean=true`、`six_non_repo_material_model_zero=true`、`six_repo_hash_mismatch_zero=true`；六包 manifest 内 317 条材质/模型条目全部位于 `repo/materials` 或 `repo/models` 下且逐条 SHA 与仓库一致（非仓库 0、哈希不一致 0）；`coord2map` 条目数 39/12/73/14/125/55 与 R635 完全一致，无条目增删。
- island / city 的 +2 B：经 VPK 条目级比对，仅 `readme_install.txt` 一处不同——旧包 README 仍带 R634 旧文案，新包为 R635/R636 打包器“不依赖游戏侧或外部旧 addon 的 credits 地图”文案（UTF-8 多 2 B）；其余 65 / 146 条目内容逐字节一致。

## 五、披露与未做项

1. **未做生成器端到端实跑**：`coord2map.mjs` 每次生成前仍会向游戏 loose 目录同步材质；本轮只做 `node --check` 语法通过、代码路径审计与打包器真实重打/逐条哈希终验，未运行完整生成器验证仓库优先复现。风险等级低（改动集中在素材查找顺序与舞台复制），但已如实记为未实跑项。
2. **未启动游戏、未重编 BSP/NAV**：本轮只重打 VPK 内容并复用 R635 最终地图/终局产物；六包 ALL_MATCH 由打包器与 `r636_verify.py` 逐条核验。
3. **仓库体积**：新增约 534.8 MB 直接进入 Git 对象库，未启用 Git LFS；单文件最大 16,777,436 B（`tower_facade_*.vtf`），低于 GitHub 100 MB 单文件限制，但克隆体积会明显增大。
4. **旧包/旧 stage 备份**：重打前 19 个 summary/manifest/verify 备份在 `_r636_work/before_repack/`；`.assets` 与旧的 `vpk_bak_20261226_185*` / `stage_bak_20261226_185*` 用改名保留，未删除。
5. **`island_damp` 依赖追加**：属主代理为“仓库 VMT 本地依赖 0 缺口”追加的闭包文件（3 文件 1,223,939 B），不影响六包（六包未使用该组，六包终验仍在追加后全量通过）。
6. **未改项**：未改 `TICK.md`/`RULES.md` 中历史“不 push / 忽略 vtf”旧文本（实际执行以用户最新授权与 `QUEUE.md` 顶部口径为准）；`docs/roadmap.md` 已追加 R636 条目；R634 历史 BLOCKED 与 R618 pending 保持原记录不动。
7. **隐私复扫**：提交前用 `_r636_work/r636_privacy_scan.py` 对本轮 205 个修改/新增文件（文本与本机用户名/令牌高置信模式，VTX/VTF 等二进制仅扫路径/令牌前缀）扫描，`HITS=0`；仓库既有未跟踪 `r148_*` 与 `r88_weather*.nut` 不在本次暂存范围。

## 六、证据路径

- 盘点：`D:\L4D2_Work\_r636_work\r636_inventory.json`、`r636_inventory.py`、`r636_show.py`
- 入库：`_r636_work\r636_import_assets.py`、`r636_import_plan.json`
- 闭包审计：`_r636_work\r636_repo_audit.py`、`r636_repo_audit.json`
- 重打日志：`_r636_work\logs\pack_r636_six.log`、`pack_r636_six_exit.txt`
- 终验：`_r636_work\r636_verify.py`、`r636_verify.json`
- 六包汇总与成品：`D:\L4D2_Work\_r631_pack\six_pack_summary_r631.json`、`_r631_pack\<type>\<type>_r631_campaign.vpk`
- 重打前基线：`_r636_work\before_repack\six_pack_summary_r631.json`
- 机器可读统计：`repo\reports\r636_self_made_materials_upload_stats.json`
- 本轮修改源码：`repo\.gitignore`、`repo\README.md`、`repo\tool\coord2map.mjs`、`repo\tool\r631_pack_final_campaigns.py`、`repo\docs\roadmap.md`

## 七、信心指数

**9/10**（验收链：入库哈希、仓库闭包审计、六包重打、逐条 VPK/来源/哈希终验均实跑留证；扣分项为生成器未做完整端到端复现实跑。）