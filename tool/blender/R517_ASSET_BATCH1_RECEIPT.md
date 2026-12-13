# R517 资产批 1 交付回执（B 腿）

结论：PASS。立方体通路测试通过；九变体（草3/灌3/树3）全部 studiomdl 0 error，四件套齐全（.phy 静态道具省略，显式记录）。

## 一、任务1 立方体通路测试
- 模型：`assets\models\test\r517_cube.mdl`（1720B）/ `.vvd`（1856B）/ `.dx90.vtx`（465B）；无 `.phy`（$staticprop，collision 0 bytes，静态道具可省）。
- studiomdl 日志：`D:\r517_staging\cube\r517_cube_build.log`、`D:\r517_staging\cube_repro\r517_cube_build.log`，均 ERROR=0。
- 复现：双跑 SMD/QC SHA256 一致（见 `repro_check.py` 输出 ALL_REPRO=True）。
- 自研 SMD/QC 生成器：`tool\blender\r517_smd_writer.py`；编排：`tool\blender\build_cube.py`。

## 二、任务2 九变体（全部 ERROR=0）
交付目录：`assets\models\vegetation\`；材质：`assets\materials\props_r517_veg\`。

| 变体 | 家族 | seed | LOD0 三角 | LOD1 三角 | 材质（共享） |
|---|---|---|---|---|---|
| r517_grass_01 | 草簇 | 11 | 20 | — | r517_grass（3 个草共用） |
| r517_grass_02 | 草簇 | 22 | 20 | — | r517_grass |
| r517_grass_03 | 草簇 | 33 | 20 | — | r517_grass |
| r517_shrub_01 | 灌木 | 101 | 52 | — | r517_shrub（3 个灌共用） |
| r517_shrub_02 | 灌木 | 202 | 52 | — | r517_shrub |
| r517_shrub_03 | 灌木 | 303 | 52 | — | r517_shrub |
| r517_tree_01 | 树·轮生 | 701 | 124 | 56 | r517_tree（3 个树共用） |
| r517_tree_02 | 树·单侧主干 | 702 | 84 | 56 | r517_tree |
| r517_tree_03 | 树·双分叉 | 703 | 100 | 56 | r517_tree |

面数预算复核：草 20≤120；灌 52≤300；树 LOD0 124/84/100≤600，LOD1 56≤150。

## 三、硬要求对照
- LOD0 上限：草≤120（实20）、灌≤300（实52）、树≤600（实124/84/100）；树 LOD1≤150（实56）。✓
- cutout：三套 VMT 均 `$alphatest 1`、`$nocull 1`，无 `$translucent`。✓
- 同族共享贴图：草3→r517_grass、灌3→r517_shrub、树3→r517_tree，各一套 VTF/VMT。✓
- 确定性随机：Random(seed)，同 seed 复现（ALL_REPRO=True）。✓
- 树三变体枝干实质不同：01 轮生放射、02 单侧主干领导枝、03 双分叉 Y 形。✓
- studiomdl 0 error；四件套 mdl/vvd/dx90.vtx 齐，.phy 静态道具省略。✓
- 对照板：`assets\models\vegetation\r517_nine_variants_board.png`（同相机方位角35°、同光照、3×3、标注名+面数）。✓

## 四、编译日志（绝对路径）
- `D:\r517_staging\veg\r517_grass_01\r517_grass_01_build.log` … 03
- `D:\r517_staging\veg\r517_shrub_01\r517_shrub_01_build.log` … 03
- `D:\r517_staging\veg\r517_tree_01\r517_tree_01_build.log` … 03
全部 ERROR=0、Completed=1。
