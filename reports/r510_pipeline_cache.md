# R510：构建管线提速——类型级缓存接入 15 图入口

- 时间：2026-12-11（紧接 R509）
- 目标：把「构建管线提速」从单图试验推到 `build_all_15maps.ps1` 正式入口，并回答一个 R509 没回答的问题：
  为什么只按 VMF 指纹缓存，对「每天重跑 15 图」几乎没用。

## 1. 先定案：生成器不是确定性的

- 实测 `build_type_campaign.ps1 -Type metro` 连跑两次（`D:\L4D2_Work\_r510\det`），日志里天气抽签种子两次不同（2440597725 → 另一次），
  布局、天气、道具数量都变。
- 结论：**同一命令重跑 = 一张新图**。所以「VMF 字节指纹」在重跑场景永远命中不了；
  真正稳定的是「生成器源码 + 参数」，不是产物。

## 2. 三层改动

### 2.1 类型级缓存（`tool/build_all_15maps.ps1`，新）

- 构建输入指纹 = `tool/` 目录（`.mjs/.js/.py/.ps1/.json/.nut`，排除 generated/node_modules/_cache）+ `lib/` 的「相对路径|字节数|mtime」清单哈希；
- 缓存键 = `输入指纹 | 类型 | 图名 | 半径 | 是否要 NAV`，存 `<OutRoot>\.buildcache\<type>.json`；
- 命中条件：键一致 **且** 三关 `BSP`（要 NAV 时连 `.nav`）都在 → 整类跳过：不生成、不编译、不打包；
- 只在该类 exit=0 时写缓存，失败不落盘，下次仍会重建；表里新增 `Cached` 列。

### 2.2 阶段级缓存下沉到主构建器（`tool/build_type_campaign.ps1`，新 `-SkipUnchanged`）

- 三个分支（maze / coord2map / cruise+skyisle）都改成统一入口 `Invoke-StageCompileCached`：
  - vbsp / vvis / vrad 各写 `<map>.bsp.<stage>.vmfsha` 边车；
  - 指纹 = VMF SHA256；若存在 `<map>.assets` 目录，再拼上 assets 清单哈希前 16 位
    （补 R509 报告点名的缺口：改材质 VMT 不触发重编）；
  - vbsp 加 0xC0000005 有界重试（R508 定案），其它非 0 立刻抛错。
- 缓存模式下生成器不再内编（不传 `--compile` / `--light`），编译统一放在 VMF 后置步骤之后，
  指纹对应「真正交给 vbsp 的那份 VMF」；不开 `-SkipUnchanged` 时行为与 R507 完全一致。

### 2.3 入口配套

- `build_all_15maps.ps1` 透传 `-SkipUnchanged` 时自动加 `-Force`（否则会卡在「VMF 已存在，拒绝覆盖」）；
- 新增 `-ElevatorFixLenient` 透传（批量构建放行 R458 门面探针失败，需要人工复核 G-06）；
- 新增 `-ManifestPath`：试验批次写自己的清单，不再覆盖 `reports\build_manifest.json`（本轮第一版测试踩过，已隔离）。

## 3. 实测（15 图，`D:\L4D2_Work\_r510\final`）

| 项 | 数字 |
|---|---|
| 首轮（生成 + vbsp/vvis/vrad + 打包，`-NavGenerate:$false`） | **796 s（13 分 16 秒）** |
| 分类耗时 | island 122 / wheat 231 / maze 46 / highrise 278 / metro 118 s |
| 原样复跑同一命令 | **1.01 s**，5/5 类全部命中缓存（15/15 图跳过） |
| 编译日志口径 | leak 0 / LEAK 0 / Error 0 / FATAL 0 |
| 产物 | 15 BSP + 5 VPK；45 个阶段边车（15×3）；5 个类型缓存文件 |
| 参照：R508 A3 单遍（仅编译，已备好 VMF） | 728.8 s |

对照：

- 默认路径（不带 `-SkipUnchanged`）实测 maze 三关 **45.8 s 全量重编**，产物目录里 0 个 `.vmfsha`、无 `.buildcache` → 默认行为未被改动。
- 失效测试：touch `tool/make_maze_alone.py` 后复跑，输入指纹变（`2821A5E6…`），maze 重建 3.11 s ——
  因 VMF 恰好逐字节相同，只有 vbsp 跑了，vvis/vrad 命中阶段缓存。
- 反向失效：改 `tool/build_all_15maps.ps1` 后复跑变成全量重建（tool 目录在指纹里），这是刻意的保守设计。

## 4. 边界与风险

1. **缓存命中 = 沿用上次的随机布局**，不会生成新图。要新布局：换 `-Tag`、删 `<OutRoot>\.buildcache` 或改任一生成器源码——写在这里避免被误当 bug。
2. 本轮测试全部 `-NavGenerate:$false`，**15 图 NAV 仍 0/15**，可玩性判据未推进；NAV 复用（`-NavReuse`）还没透传到入口。
3. metro c2 的电梯门面固化在随机布局下再次失败（`floor_probe=0.0`），靠 `-ElevatorFixLenient` 放行 → G-06 仍未解，不是本轮回归。
4. 本轮首版测试把 `reports\build_manifest.json` 覆盖成了 `_r510\full` 的产物；已加 `-ManifestPath` 隔离，现役清单需要时按现役目录重扫。
5. 缓存键基于 mtime，`git checkout` / 复制文件会改 mtime → 触发一次多余重建（只慢一次，不会出错）。

## 5. 结论

构建管线的「无改动重跑」从 796 s（含生成）降到 1 s；R508 的 728 s 纯编译也一并省掉。
单类改动只重编该类（maze 3.11 s、单图改动场景 R509 已测 15.65 s）。
默认链未改，-SkipUnchanged 是显式开关。
