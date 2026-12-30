# R695 maze_c1 雨可见性收口与渲染实体审计规则补全

- 轮次：R695（2026-12-30，本机 Windows 本地执行、本地提交不 push）
- 范围：maze_c1 雨可见性实机确认与修复；`tool/audit_render_entities.py` 按 R694 学习线 §4.3 补 5 项规则 + 单测；九套正式包复扫；只读学习线 1 条
- 规则：质量优先；所有结论以实机抓帧与工具原始 JSON 为准（统计原始数据见 `repo/reports/r695_maze_rain_visibility_stats.json`）
- 结论：**全部验收项 PASS**；`final_packages/maze_campaign.vpk` 已更新为 106,221,203 B / SHA256 `e58643e6871d37b39d2254360146b9a5a93b3e5473e8e5fa289b427043d993dc`；九套正式包最终复扫 `errors=0 / warnings=0 / infos=34`

## 1. 本轮目标与完成摘要

| # | 目标 | 结果 | 证据 |
|---|---|---|---|
| 1 | 实机确认并修复 `maze_c1` 的 `maze_rain` 可见性 | PASS：把 maze 外圈围墙与天空封壳从 z 480~512 抬到 z 1632~1664，`maze_rain` 改 `preciptype=6` 粒子雨风暴、`renderamt=100`、4 分量 `rendercolor "180 200 230 100"`、刷体 z -64~1536；中央露天广场实拍 4 帧可见下落雨丝 | `_r695_work/logs/rain_probe_v4_r695.json`、`_r695_work/shots_probe_v4/r695v4_profile_1..4.png` |
| 2 | 审计工具补 5 项规则并加单测 | PASS：补 `prop_door_rotating` 并入 checkpoint 分支、`env_sun`/门 `renderamt` warning、`func_precipitation` `preciptype` 0..8 分型与越界处理（含 9 特例）、`renderamt>100` byte 截断、未归类混合模式 alpha=0 升级 error/常见类白名单降级、`preciptype` 0/1 追加 RUNTIME info；23 条 unittest 全过 | `repo/tool/audit_render_entities.py`、`repo/tool/test_audit_render_entities.py` |
| 3 | 用新规则复扫九套正式包 | PASS：9 packages / 36 maps / 0 errors / 0 warnings / 34 infos（中间态 3 分量颜色曾报 1 warning，已改回 4 分量重建清零） | `_r695_work/logs/render_entities_audit_final_r695.json`、`render_entities_audit_final_r695_console.txt` |
| 4 | 重建、NAV、重打包、正式包更新与复验 | PASS：三关编译退出 0；PAK 注入 3/3 PASS；NAV 三关真重生成并对齐；VPK 21→21 条、15 条非地图条目逐字节一致；三关正式包实机复验 `load/precheck=true`、`all_maps_pass=true` | `build_maze_r695.exit`、`pak_inject_r695.json`、`nav_reuse_r695.json`、`repack_maze_vpk_r695.json`、`rain_verify_r695.json` |
| 5 | 至少 1 条只读学习线 | PASS：`_r695_study/` 4 文件已归档至 `repo/reports/r695_study_rain_static_frame_visibility.md` 等 | 本报告 §6 |

## 2. maze_c1 雨可见性排查与最终方案

### 2.1 关键定位：前几版探针都在有顶棚的出生走廊

- 前几版（雨刷体 20u/456u、白色加法材质覆盖、type6/type4/type8、`info_particle_system` 等）实拍机位都在**出生走廊**；事后核对 VMF：出生走廊上方有实体顶棚（世界刷 959 金属顶 z≈380~404、天空小顶 888 z≈400~424），因此画面无雨不能判定粒子雨无效。
- 旧版整图在 z=480~512 封了世界刷天空封壳，低于粒子雨生成平面（第五版 z=1024），理论上会拦截下落粒子。最终把外圈围墙同步抬到 1632，天空封壳抬到 z 1632~1664：外圈仍密封不泄漏，迷宫内部成为真正露天场景；可玩区地面/墙体/碰撞/NAV 承重面完全不变。
- 源码/反汇编核实：`client.dll` 在 `preciptype>3` 转粒子路径；分型映射 5=ash、6=rain_storm、7=bugs、8=smoke，默认=rain；`r_RainParticleDensity` 只在构造处注册、无游戏逻辑引用（控制台报 Unknown command）。

### 2.2 最终实体配置与卫生修正

- 最终 `maze_rain`（`func_precipitation`，model `*26`，hammerid 7464）：`preciptype=6`、`renderamt=100`、`rendercolor "180 200 230 100"`；雨刷体 z -64~1536（高 1600u，生成平面 z=1024）。
- 卫生修正过程：先按官方 `color255` 写 3 分量 `"180 200 230"`，复扫审计立即报 1 warning（3 分量 + 键序敏感，R694 已知风险）；随后改为 4 分量且第 4 值=100（与 `renderamt=100` 一致），完整重建/NAV/重打包/实拍复验，最终审计 0 warning。`preciptype=6` 只把最终 alpha 当密度，4 分量写法不改变可见表现。

### 2.3 最终实机验证

- `rain_probe_v4_r695.py` 从最终 `out_r695/maze/maze_campaign.vpk` 提取 `maze_c1`，仅追加只读 `logic_script` 诊断，测试用瞬移到中央露天广场（`setpos 1920 1920 150`、`setang 8 45 0`）：`ok=true`、`done=true`、`elapsed_sec=38.0`，4 帧 1280×720 中清晰可见多条下落雨丝；读回实体与最终配置一致（`rendercolor="180 200 230 100"`、`renderamt=100`、`preciptype=6`）。
- `verify_maze_r695.py` 对最终正式包三关实机复验：`maze_c1/c2/c3` 全部 `load_ok=true`、`precheck_ok=true`、`missing_hiding_spot=0`、`corrupt_navigation=0`、无错误、`all_maps_pass=true`。
- 口径说明：`verify_maze_r695.py` 的 `rain_dynamic=false` 是旧脚本按**出生走廊**帧差做的启发式判断；走廊上方有实体顶棚，本就不应看到雨，因此该字段不作为回归依据，露天雨可见性以中央广场探针图为准。`maze_c2/c3` 主题为室内/地下关，源配置不生成 `func_precipitation`，无降雨属设计预期。

## 3. 生成器与审计工具改动

- `tool/make_maze_alone.py`：① 外圈四面墙 height 由 480 提到 1632、天空封壳 z 1632~1664；② `maze_rain` 改为粒子雨风暴（`preciptype=6`）、`renderamt=100`、4 分量颜色、刷体 z -64~1536；全部改动带中文注释，记录五版排查过程与“出生走廊顶棚”误判来源。
- `tool/audit_render_entities.py` 5 项规则：
  1. `prop_door_rotating` 并入 `prop_door_rotating_checkpoint` 分支（3 分量 Normal info、带 `renderamt`/非 0 `rendermode` warning、混合模式 alpha=0 error）。
  2. `env_sun` 带 `renderamt`/`rendermode` warning（C_Sun 只读 RGB），混合模式 alpha=0 error；门类带 `renderamt`/`rendermode` warning；精灵 `renderamt`/有效 alpha 细分 warning。
  3. `func_precipitation`：`preciptype` 合法范围 0..8；非整数 warning 按 0；越界 warning（9 为 off-by-one 特例，客户端走 default 粒子型；其余服务端归一回 RAIN）；3 分量颜色 warning；`density` 无效键 warning；3/4..8/0/1/2 分别输出 info；`minspeed/maxspeed` 仅 Snowfall(3) 有效。
  4. `renderamt>100` 模拟 byte 截断：原值≠截断后 warning（截到 0 会停雨）；alpha>100 且类型 0/1/3 追加密度不 clamp info（255→2.55、256→0）。
  5. 未归类实体：混合模式 alpha=0 升级 error；常见渲染类白名单降级 info；其余 warning；`preciptype` 0/1 追加 RUNTIME info（静态无法判断是否被非 SURF_SKY 几何阻断，需实机 `r_RainProfile`/`r_RainDebugDuration`）。
- `tool/test_audit_render_entities.py`：23 条 unittest，覆盖规则新增分支与边界，`Ran 23 tests ... OK`。

## 4. 构建、PAK、NAV 与 VPK 重打包

| 项目 | 结果 | 说明 |
|---|---|---|
| maze 三关编译 | PASS：`BUILD_EXIT=0` | `run_build_r695.ps1` 调 `tool/build_type_campaign.ps1 -Type maze -Name maze -Center 22.8170,108.3665` |
| PAK 注入 | 3/3 PASS | `maze_c1 23,065,207 B`、`maze_c2 18,804,360 B`、`maze_c3 28,463,211 B`；复用同图基线完整 PAKFILE（含 DCT/cubemap），非 PAKFILE lump 逐项不变 |
| NAV 重生成 | 3/3 PASS | 抬顶改了几何，三关用 `tool/nav_generate_map.ps1` 真重生成：c1 290,327 B（sha `41133C9D…FE97183`）、c2 433,876 B（sha `B5903C7A…241D9FAC`）、c3 205,399 B（sha `159AD5B3…477E7E5`）；`nav_reuse_r695.json` 三关 `NAV_REGEN`、NAV 头 `bspSize` 精确等于新 BSP、`all_ok=true` |
| VPK 重打包 | PASS：`ok=true` | 以 R695 前正式包（100,150,894 B / `56c4793c…46d61296`）为基线：21→21 条，仅替换 6 条 `maps/maze_c*.bsp|nav`，其余 15 条逐字节一致，无新增条目；新包 106,221,203 B / SHA256 `e58643e6871d37b39d2254360146b9a5a93b3e5473e8e5fa289b427043d993dc` |
| 正式包与清单 | 已同步 | `final_packages/maze_campaign.vpk` 同哈希；`SHA256SUMS.txt` 与 `README.md` 已更新为 R695 记录 |

## 5. 九套正式包新规则复扫

最终扫描（`--vpk-dir final_packages`，不启用 `--strict`）：**9 packages / 36 maps / 0 errors / 0 warnings / 34 infos**，退出码 0。

| 战役 | 地图数（含 credits） | errors | warnings | infos |
|---|---:|---:|---:|---:|
| bridge | 4 | 0 | 0 | 0 |
| city | 4 | 0 | 0 | 6 |
| cruise | 4 | 0 | 0 | 0 |
| highrise | 4 | 0 | 0 | 6 |
| island | 4 | 0 | 0 | 7 |
| maze | 4 | 0 | 0 | 1 |
| metro | 4 | 0 | 0 | 6 |
| skyisle | 4 | 0 | 0 | 0 |
| wheat | 4 | 0 | 0 | 8 |
| **合计** | **36** | **0** | **0** | **34** |

- `maze_c1` 唯一 info：`maze_rain: preciptype=6 粒子型：只把 alpha 当密度，rendercolor RGB 不读`（合法粒子雨提示，无 error/warning）。
- 扫描源路径为 `final_packages`（更新后正式包），时间 2026-12-30T21:16:24；JSON 与 console 输出见 `_r695_work/logs/render_entities_audit_final_r695.{json,txt}`。

## 6. 只读学习线

学习线仅读源码/数据与做静态模型计算，不启动游戏、不编译、不写 repo/autopilot/游戏目录，4 文件已归档入仓：

- `reports/r695_study_rain_static_frame_visibility.md`（26,401 B）：雨/降水静态帧可见性学习报告。
- `reports/r695_visibility_model.mjs`（12,855 B）与 `reports/r695_visibility_model_result.json`（13,183 B）：静态可见性模型与结果。
- `reports/r695_study_sources.json`（6,471 B）：来源清单。

核心结论：官方 `particle/rain` 贴图 alpha 均值仅 12.55/255（+VMT `srgb alpha 0.2`），单靠旧 type0 贴图雨很难肉眼可见；L4D2 `func_precipitation` 分型含 Particle Rain(4) / Particle Rain Storm(6)；粒子雨刷体需 ≥1024u 高，且顶部 512u 为空带（雨从 top-512 以下生成），这为最终刷体 z -64~1536 提供了静态依据。

## 7. 隐私复扫与提交

- 候选提交文件（`tool/audit_render_entities.py`、`tool/test_audit_render_entities.py`、`tool/make_maze_alone.py`、本报告、统计 JSON、学习线 4 文件）已做隐私正则复扫：本机用户名路径、主机名、内网地址、常见密钥/私钥/密码赋值模式均 0 命中；原始结果见 `_r695_work/logs/privacy_scan_r695.json`。
- 本地提交仅纳入上述文件；工作区既有大量未跟踪 `reports/navgen_*.json` 等历史产物不入本轮提交，不使用 `git add -A`，不 push。

## 8. 残留与后续

- 本轮无未解决阻塞项。
- 已披露的口径边界：① `verify_maze_r695.py` 的 `rain_dynamic` 为出生走廊帧差启发式，不适用露天雨可见性判定（见 §2.3）；② 抬顶方案与前几版走廊无雨之间未做“旧封壳 + 广场机位”的隔离对照，最终以组合方案和广场实拍为准；③ 生成器重编后三关 NAV 均重新生成，c2/c3 的 NAV 字节与旧版略有差异（属 nav_generate 非确定性），但均与最终 BSP 头对齐且实机加载通过。
- 后续按 `QUEUE.md` 继续推进 metro 等战役精修；审计工具后续可考虑把 `func_brush` 携带渲染键从 warning 进一步分型。
