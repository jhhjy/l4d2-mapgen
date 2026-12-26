# R637 仓库优先生成链干净克隆端到端复现报告

- 日期：2026-12-26
- 性质：R636 披露缺口收口（主代理复核发现并新增队列项）
- 结论：**完成**。干净克隆（无 `tool/generated`）+ 隔离 fake game（无 `bin/studiomdl.exe`、无旧 loose）下冷生成 `city_c1` 与 `wheat_c3` 均 exit 0；两份 VMF 分别与 R633、R635 最终 VMF **逐字节一致**；生成 `.assets` 内自制材质/模型与仓库 SHA256 **100% 一致**；真实仓库与真实游戏零改动、无残留进程。

## 一、用户要求 / 主代理裁定 / 子代理建议

- **用户要求**：定时巡航轮次继续实际推进精修；沿用 2026-12-26 已授权：质量优先、不设时间/额度上限、可上传 GitHub（QUEUE 顶部口径）、技术问题主代理直接裁定。
- **主代理裁定**：R636 只做生成器语法与静态路径审计，未端到端实跑；复核发现干净克隆下田类资产判定仍依赖 `tool/generated/farm` 与 `bin/studiomdl.exe`，属明确的仓库优先缺口。新增 **R637** 并在 `QUEUE.md` 标 IN_PROGRESS；验收必须做到 VMF 字节级一致 + `.assets` 逐条哈希 + 零污染隔离环境，不用“日志无报错”替代结果正确。
- **子代理建议**：无（本轮未派子代理）。

## 二、根因与修改（全中文注释）

1. `tool/coord2map.mjs`（+11/−2，`node --check` exit 0）
   - 旧：`_needFarmAssets` 只检查 `tool/generated/farm/models/props_foliage/coord2map_<crop>_s01.mdl` 是否存在；干净克隆无此忽略目录，即使仓库已带 5 套作物模型仍会调用 `make_r618_farm_assets.py`。
   - 新：按 5 种作物逐套检查 `mdl/vvd/dx90.vtx` 三件套，优先查仓库 `models/props_foliage`，缺失再回退 `tool/generated/farm`；两处都不齐才调用资产编译脚本。
2. `tool/make_r618_farm_assets.py`（+19/−5，`py_compile` exit 0）
   - 新增 `REPO_MODELS = REPO / "models" / "props_foliage"`。
   - `compile_crops` 在非 `--force` 且仓库三件套齐全时，直接复制仓库文件到生成缓存与游戏 loose，标记 `skipped=True, source="repo"` 并跳过 studiomdl；`bin/studiomdl.exe` 检查移到真正需要现编译时，避免“仓库模型齐全但仍因缺 studiomdl 报错”。
3. `README.md` 补充 R637 干净克隆口径；`docs/roadmap.md` 追加 R637 条目。

## 三、隔离复现方法与结果

**隔离环境**：`git archive HEAD`（基线 `1ab145b`，tar 553,922,560 B）解出 657 文件影子仓库，覆盖本轮两份修改后的工具源码；影子仓库无 `tool/generated`。fake game 仅把真实游戏的 42 个官方 `*.vpk` 硬链接进 `left4dead2/`，无 `bin`、无 `materials/models` 旧 loose。生成过程只写影子仓库、fake game 与 `_r637_work\out_clean`。

| 验证项 | 结果 | 验证来源 |
|---|---|---|
| `city_c1` 冷生成 | exit 0；pre-cubemap 10,632,495 B；注入 R610 16 点 cubemap 后 **11,118,622 B / SHA256 `5C30B9F1551AF5C1DDD102B24A59DFC0DB99C31199AB2D6175727627AE3474A9`**，与 R633 最终 VMF 逐字节一致 | `_r637_work\r637_verify_e2e.json`、`_r637_work\logs\gen_city_c1_clean.log`、`inject_city_c1_clean.log` |
| `wheat_c3` 冷生成 | exit 0；**4,274,533 B / SHA256 `A4D70ACC3A5AE6F2834D948A5C643A4022D505DD17587043CBC0F552F32445A8`**，与 R635 最终 VMF 逐字节一致 | `_r637_work\r637_verify_e2e.json`、`_r637_work\logs\gen_wheat_c3_clean.log` |
| 田类就绪检查未触发资产脚本 | 生成后影子仓库 `tool/generated` 不存在；`gen_wheat_c3_clean.log` 无“田类资产自动生成失败” | `r637_verify_e2e.json`、上述日志 |
| `wheat_c3.assets` | 42 文件 / 61,586,860 B：41 个自制材质/模型全部仓库命中且 SHA 一致（41/41，失配 0，非仓库 0）+ 1 个 `scripts/vscripts/urban_random.nut`（仓库已跟踪） | `r637_verify_e2e.json` `wheat_assets` |
| `city_c1.assets` | 32 文件 / 12,654,828 B：25 个自制材质/模型全部仓库命中且 SHA 一致（25/25，失配 0，非仓库 0）+ 6 个 `ensureCityNightSky` 按官方 night02 现生成的夜景天空盒包装 VMT（1,194 B，沿用 R636 kind=asset 口径不计自制材质）+ 1 个 VScript | `r637_verify_e2e.json` `city_assets` |
| fake game 落盘模型 | 19 个模型文件（城市空调外机 4 + 田类 5 作物×3 件套 15），均来自仓库 | `r637_verify_e2e.json` `fakegame_model_files` |
| 资产脚本直测 | `make_r618_farm_assets.py --game fakegame` exit 0（fake game 无 `bin`）；5/5 作物 `skipped=True, source="repo"` | `_r637_work\logs\farm_assets_direct.log` |
| 真实环境零污染 | 真实游戏 `left4dead2` 在测试开始后被修改文件数 **0**；真实仓库仅两份工具源码的预期未提交改动；无游戏/编译进程 | `r637_verify_e2e.json`、`git status` |

## 四、边界与如实披露

- 本轮只验证到 **VMF + `.assets` + 仓库素材哈希** 层：未启动游戏、未编译 BSP/NAV、未重打六套 VPK；两处修改不改变生成结果，故六套 VPK 仍为 R636 终验版本（6/6 `ALL_MATCH=True`，1,121,879,026 B / 418 条）。
- 隔离测试是直接调用 `coord2map.mjs`（参数与 R626/R627 正式命令一致）并注入 R610 cubemap，未执行 `build_type_campaign.ps1` 全脚本、未跑完整编译链。
- `city_c1` 首跑因漏传 `--map-shape oval` 在临时目录触发 R626 雾终终检失败（未产出 VMF）；补齐正式形状参数后 exit 0，首跑失败日志不进入最终证据 JSON。
- city 的 6 个天空盒包装 VMT 不是仓库自制材质，而是生成器按官方贴图现生成的 `kind=asset` 文件；已单列而非混入自制材质计数。
- 两份 `.assets` 中的 `urban_random.nut` 为 VScript（仓库已跟踪），不是材质/模型。
- 未启用 Git LFS（沿用 R636）；未派子代理。

## 五、提交与证据

- 本轮精确提交文件：`tool\coord2map.mjs`、`tool\make_r618_farm_assets.py`、`README.md`、`docs\roadmap.md`、`reports\r637_repo_first_e2e.md`、`reports\r637_repo_first_e2e_stats.json`。
- 统计：`reports\r637_repo_first_e2e_stats.json`（由 `_r637_work\make_r637_stats.py` 从真实校验 JSON/日志生成）。
- 逐条资产哈希与 VMF 对比：`_r637_work\r637_verify_e2e.json`；隔离环境：`_r637_work\shadow_repo_clean\`、`_r637_work\fakegame_clean\`、`_r637_work\out_clean\`；直测第一套影子仓库：`_r637_work\shadow_repo\`、`_r637_work\logs\farm_assets_direct.log`。
- 信心指数：**9/10**（扣分项：未做编译/实机挂载；核心 VMF 与资产哈希结论均为字节级证据）。