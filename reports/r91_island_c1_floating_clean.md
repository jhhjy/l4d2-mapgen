# R91-5 海岛 c1：高差植被清理

## 本轮唯一改动

目标图：`island_c1`。

用 BSP 面向下射线找到最近可站立/可承接的地面，删除**基座离地高差大于 40 单位**的 12 个 `prop_static` / `props_foliage`（树丛、蕨、草簇、岩石草）。不是按坐标范围盲删。

- 删除前：static props 616，VMF 3,627,349 B，BSP 9,700,420 B。
- 删除后：static props 604，VMF 3,622,658 B，BSP 9,699,518 B。
- ENTITIES 1160 未变；LIGHTING / LIGHTING_HDR / VISIBILITY 三个 lump 的 SHA256 前后完全一致。
- 新 BSP SHA256：`6D1AE08BC37DF5286B13FD3212A04B47D09EA1FCBEA4EE5702084100785FFC73`
- 新海岛战役包：`island_campaign.vpk` 86,731,600 B / `29DAE5A666043FE8750B7F6641C3C57D6104E89028F77777B8C31CE7AE4A31FB`
- 源包与游戏 `addons` 包哈希一致；`left4dead2/maps/island_c1.bsp` 也已同步为新 BSP。
- 没有改 mission 文本、换关链、天气、光照、HDR 或 PVS。

## 验证

- 同机位对照：
  - `reports/r91_island_c1_before_fixed.png`
  - `reports/r91_island_c1_after_fixed.png`
  - 拼接图：`reports/r91_island_c1_before_after.png`（左 616 props / 右 604 props）
- 机位：`-2155 -2450 950`，朝向山脊；两张都在 1280×720。
- 对照结果：画面是山脊草坡，前后差异很细。这说明删掉的 12 个高差植被**不是** `r89_island_c1_tropical.png` 里最显眼的“高空叶簇”主因；本轮不能宣称旧截图里的叶簇已经全部修好。
- `console.log`：`Map: island_c1`、`CONSOLE_OK`，无材质缺失、泄漏、`No Steam logon` 或引擎错误。
- 游戏与编译进程均已关闭：无残留 `left4dead2/vbsp/vvis/vrad`。

## 诚实边界

这一轮解决的是“基座与最近地面高差 40–78 单位”的静态植被，避免它们从低处看像挂在看不见的台地边缘。

`r89_island_c1_tropical.png` 中满天的棕色叶片仍未定位来源：可能是高空树冠/棕榈冠、叶片粒子，或从特定仰角看到的 canopy 边缘。下一轮应先用相机复现那张仰视图，再判断是删树冠、调机位，还是保留为正常树冠。

## 下一步

1. 定位并复现 `island_c1` 的“仰视满天叶片”来源。
2. `island_c3` 同法审计高差植被与灯塔/码头轮廓。
3. `metro_c1` PVS 0 的可行性评估。

## 数据来源

- `reports/r91_island_c1_floating_clean.json`
- `reports/r88_pack_hashes.txt`
- `reports/r83_console_post.txt`
- `reports/r91_island_c1_before_fixed.png` / `reports/r91_island_c1_after_fixed.png`
