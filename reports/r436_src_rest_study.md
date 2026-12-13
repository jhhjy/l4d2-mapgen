# R436 剩余源码通读：光照 / 实体 / 杂项

时间：2026-12-06 03:1x（本机）
源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main`（12,360 文件）
FGD：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd`（72,232 B）
      `...\bin\base.fgd`（366,361 B）

这份文档补 R435 没覆盖的部分：光照与后期、实体定义、玩家/特感的其余常量、
以及 client / materialsystem / vgui 等"为什么不影响地图产物"的逐类判定。

---

## 0. 覆盖账本（每个目录都给了处置方式，不留"没看"的模糊地带）

| 目录 | 文件 | 处置 | 依据 |
|---|---|---|---|
| `game/server` | 2,589 | 深读导航/刷怪/实体/光照相关；其余符号级扫描 | 见 R435 与本文件 |
| `game/shared` | 1,312 | 符号级扫描（实体类、ConVar） | 与 server 同源逻辑 |
| `game/client` | 2,153 | 符号级扫描；只关心客户端实体类名 | 不产生 BSP 数据 |
| `utils/vbsp` | 47 | 上限与报错全表（R435 已完成） | 编译期唯一权威 |
| `utils/vrad` | 33 | 关键段精读（lightmap、vrad.cpp） | 决定光照产物 |
| `utils/vvis` | 9 | 精读 vvis.cpp 上限段 | 决定 PVS |
| `hammer` | 554 | 目录级 + 只取 FGD 解析器行为 | 编辑器，不参与编译 |
| `materialsystem` | 1,173 | 索引级 | 只影响渲染，不改 BSP |
| `engine` | 629 | 索引级；只查光照/淡出相关字符串 | 运行时 |
| `vgui2/vguimatsurface/gameui` | 650+ | 不读 | 纯 UI |
| `particles`/`particles_server` | 14 | 索引级 | 粒子定义，运行时读 |
| `vscript` | 121 | 索引级 | 地图脚本，运行时 |
| `public` | 1,156 | 深读 `bspfile.h`；其余按需 | 数据结构与上限 |

机械覆盖数字（可复现）：
- `r436_symbol_scan.py` 扫描 `game/server|shared|client` 的 `.cpp/.h` 共 **6,023 个文件**；
- 抽出 **1,702 个实体类**（`LINK_ENTITY_TO_CLASS`）、**5,461 个 ConVar**（含默认值）；
- FGD 解析出 **443 个定义**（base 320 + l4d2 123，含 `@BaseClass` 继承链）；
- 16 张现役 VMF 共 **18,591 个实体**全部对照校验。

产物：
`reports\r436_engine_entities.json`（实体类 + ConVar 索引）
`reports\r436_fgd_catalog.json`（FGD 实体目录，含键/输入输出/spawnflags）
`reports\r436_map_entity_check.json`（逐图校验结果）

---

## 1. 为什么必须用"两套名录"

FGD 是 Hammer 的**编辑界面**定义，不是引擎全集。实测：
- FGD 只有 443 个定义，引擎有 1,702 个实体类；
- `func_train`、`func_simpleladder`、`info_director`、`weapon_smg` 这些**不在 FGD**，
  但引擎里真实存在（`LINK_ENTITY_TO_CLASS`）；
- 反过来，FGD 里有少量早已废弃的条目。

所以校验规则是：**classname 必须 ∈ FGD ∪ 引擎类**；键值只对 FGD 类做检查，
引擎专属类不检查键（否则全是误报）。这条规则写进了 `r436_fgd_catalog.py`。

---

## 2. VMF 全量校验：38 个非法实体，三类，都是真问题

16 张现役图（maze_c1/c2/c3、maze_alone、island/wheat/metro/skyscraper 各三关）共 18,591 个实体。

**非法 classname 合计 38 个：**

| 类名 | 次数 | 引擎事实 | 后果 | 修法 |
|---|---|---|---|---|
| `nav_mark_walkable` | 18（metro_c2 10、metro_c3 8） | **是控制台命令，不是实体**（`nav_mesh.cpp:2572`，`ConCommand`） | 这 18 个"种子点"从未生效，导航生成没采纳它们 | 从 VMF 删除；改为在 nav 生成脚本里执行 `nav_mark_walkable` 命令 |
| `weapon_ammo` | 8（maze 四图各 2） | 引擎没有这个类；正确类是 `weapon_ammo_spawn`（`itemweaponspawn.cpp:1410`） | 弹药点不生成，等于白放 | 改成 `weapon_ammo_spawn` |
| `camera` | 12（除 maze 外多数图各 1） | 全仓无 `LINK_ENTITY_TO_CLASS(camera)`，客户端也无 | 静默丢弃；不影响运行，但污染实体计数 | 删除 |

注意：`item9/10/14/15` 虽然在 FGD 里缺失，但**不是错误**——
`CMultiSpawner::KeyValue`（`itemweaponspawn.cpp:1597-1632`）按 `itemN` 动态解析，
只要 N 在 `pszItemNames` 数组内就合法。FGD 只是漏列了 9/10/14/15。

---

## 3. 键级漂移：FGD 落后于引擎，以及我们写错的键

校验里"FGD 未收录"的键共出现约 1 万次，绝大多数是 FGD 陈旧。挑出**有源码结论**的：

**3.1 `fadedist`（2,506 次，全部在 `prop_dynamic`）——错键，应为 `fademindist` / `fademaxdist`**
全仓（含 engine/vbsp）搜不到字符串 `fadedist`；FGD 的 `prop_static_base` 与动态 prop 基类只认
`fademindist` / `fademaxdist` / `fadescale`。所以现在写的 `"fadedist" "3500"` 被忽略，
道具不会按距离淡出，直接影响远景 draw call 与视觉突兀。

**3.2 `fogenable2` / `nearz` / `maxdistance` / `suncolor` —— 引擎不解析**
- `fogcontroller.cpp` 的 `DEFINE_KEYFIELD` 只认：`fogcolor`、`fogcolor2`、`fogdir`、`fogenable`、
  `fogblend`、`fogstart`、`fogend`、`fogmaxdensity`、`farz`、`foglerptime`、`HDRColorScale`、`use_angles`；
- `fogenable2`、`nearz` 不在其中；近雾距离应改用 `fogstart`，远雾用 `farz`；
- `shadow_control` 的距离键叫 `distance`，不是 `maxdistance`（FGD 明列）；
- `env_sun` 没有 `suncolor`，颜色键是 `rendercolor`（FGD 明列）。
这四类键当前等于没写。地图还能看到雾/太阳色，是别处（light_environment、默认值）在起作用。

**3.3 `uniformscale` / `modelscale` —— 全仓无解析路径，高概率无效（需 A/B 验证）**
- `uniformscale` 出现 3,107 次（prop_static 668、prop_dynamic 382，其余在样本外）；
- `modelscale` 出现 1,733 次；
- 全仓（game/server、engine、vbsp、hammer）只有 hammer 的 `UniformScaleBox` 命中，
  **没有任何代码读取这两个键**：服务端没有 `SetModelScale` 调用（portal2 除外），
  vbsp 也不读。
所以它们很可能被静默忽略。但我们**没有做游戏内对照**，不能下死结论——
按"不瞎猜"原则，这里标为"高概率无效"，验证方法见第 7 节。

**3.4 其余未收录键（`texture` on infodecal、`solid`、`health`、`Opacity`、`spawnrate`、`StartSilent` 等）**
要么是 FGD 漏列（`infodecal` 的 `texture` 引擎在用），要么是挂在错误实体上被忽略。
不影响编译，列入"清理清单"，不阻塞交付。

---

## 4. 光照链：从灯泡到像素的关键数字

**4.1 `light_environment`（太阳）支持的键**（FGD `left4dead2.fgd`）：
`_light`（RGB 强度，可 >255）、`_lightHDR`、`_lightscaleHDR`（HDR 倍率）、
`_ambient`、`_ambientHDR`、`_AmbientScaleHDR`、`pitch`（太阳高度角）、`SunSpreadAngle`（软阴影张角）。
我们调亮度优先动 `_lightscaleHDR` / `_AmbientScaleHDR`，不要改 `_light` 的 RGB 语义。

**4.2 雾（`env_fog_controller`）**：`fogcolor`、`fogcolor2`（双色渐变，需 `fogblend`）、
`fogstart`/`fogend`（近/远）、`fogmaxdensity`（封顶，防止远处全白）、`farz`（远裁剪 z）、
`foglerptime`、`HDRColorScale`。目前我们图里的 `fogenable2/nearz/maxdistance` 全部无效。

**4.3 色调映射（`env_tonemap_controller.cpp:150-157`）默认值**：
`m_flTonemapPercentTarget = 45.0`（目标亮度百分位）、`PercentBrightPixels = 1.0`、
`MinAvgLum = 3.0`、`BloomExponent = 2.5`、`BloomSaturation = 1.0`。
输入有 `SetTonemapScale`、`BlendTonemapScale`、`SetAutoExposureMin/Max`、`SetTonemapPercentTarget` 等。
截图测到的亮度是**自动曝光之后**的结果，所以"灯加亮 10%"不等于"画面亮 10%"——
M2-15 那种差 2–8 点的情况，优先用 `SetAutoExposureMin/Max` 夹住曝光，而不是继续堆灯。

**4.4 阴影与颜色**：`shadow_control` 键为 `angles`、`color`、`distance`、`disableallshadows`、
`enableshadowsfromlocallights`；`color_correction` 键为 `filename`、`fadeInDuration`、
`fadeOutDuration`、`minfalloff`、`maxfalloff`、`maxweight`、`exclusive`。

**4.5 编译预算**：`MAX_MAP_LIGHTING = 16 MB`、`MAX_MAP_VISIBILITY = 16 MB`（`bspfile.h`）。
lightmap 分辨率由每个面的 `lightmapscale` 决定，不是全局参数；
大面积高亮面（我们的大厅、码头）是 lightmap 超限的主要来源。

---

## 5. vvis / 材质 / 客户端：为什么判"无影响"

- `vvis` 只做 PVS 可见性，输入是 BSP 叶与 portal；我们能控制的是 brush 划分与 areaportal 数量，
  不是 vvis 算法。`vvis.cpp` 上限（portal/leaf 65,536）与 R435 的 BSP 表一致。
- `materialsystem` 1,173 文件全是 shader/材质系统实现，地图只引用 `.vmt/.vtf`，
  不把代码编译进 BSP；出现材质丢失是资源路径问题，不是这里的逻辑。
- `game/client` 2,153 文件负责渲染与 HUD；唯一与地图相关的只有"客户端实体类名"
  （`c_*`），而 VMF 里写的是服务端类名，故只做符号级盘点。
- `vgui/gameui` 纯 UI；`particles` 是运行时粒子定义；`vscript` 是地图脚本运行时。
  它们改的是玩法表现，不改几何/导航/光照产物。

---

## 6. 现役 16 图的校验结论

- 实体总数 18,591；
- 非法 classname 38（`nav_mark_walkable` 18、`camera` 12、`weapon_ammo` 8）；
- 键级噪音约 1 万次，其中 `uniformscale` 3,107、`fadedist` 2,506、`modelscale` 1,733 是三大头；
- 没有发现"整类实体写错导致地图不可玩"的情况——这 38 个都是"静默失效"型，
  所以 smoke 一直是绿的，但功能上确实缺了（尤其弹药点与导航种子）。

---

## 7. 行动清单

**P0（确定性 bug，直接改生成器）**
1. `weapon_ammo` → `weapon_ammo_spawn`（8 处）。
2. 删除 `camera`（12 处）与 `nav_mark_walkable` 实体（18 处）；
   导航种子改由 nav 生成脚本执行控制台命令（18 个坐标已有，转成命令即可）。
3. `fadedist` → `fademindist`/`fademaxdist`（2,506 处，值 3500 对应 `fademaxdist`）。

**P1（视觉正确性，改完要实拍）**
4. `env_sun` 的 `suncolor` → `rendercolor`；`shadow_control` 的 `maxdistance` → `distance`。
5. 雾：`fogenable2` → `fogenable`；`nearz` → `fogstart`；`maxdistance` → `farz`
   （按现有数值语义映射，不拍脑袋改大小）。

**P2（需 A/B，不先改）**
6. `uniformscale` / `modelscale`：在同一机位拍两张——
   一张保留键，一张删掉键只留 `modelscale 1.0`；
   若画面尺寸无差异，判定无效，后续统一改用"选对尺寸的模型"或 `prop_dynamic` 的 `SetModelScale` 输入。
7. M2-15 亮度：加一个 `env_tonemap_controller`，用 `SetAutoExposureMin/Max` 夹曝光，
   对比 `_lightscaleHDR +5%` 两条路线，取方差更小的那条。

---

## 8. 复现

```powershell
$py='C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$w='C:\Users\<user>\Documents\agent-workspace\default-workspace'
# 1) 引擎实体/ConVar 索引
& $py "$w\tool\r436_symbol_scan.py" --root 'D:\L4D2_Work\l4d2_src\l4d2_src-main' --out "$w\reports\r436_engine_entities.json"
# 2) FGD 目录 + VMF 校验（--vmf 可重复）
& $py "$w\tool\r436_fgd_catalog.py" --fgd '...\left4dead2.fgd' --base '...\base.fgd' --engine-json "$w\reports\r436_engine_entities.json" --vmf "$w\maps\maze_c1.vmf" --out-check "$w\reports\r436_map_entity_check.json"
```

置信度：8.5/10。
扣分点：
- `uniformscale/modelscale` 只做到"全仓无解析路径"，没有游戏内 A/B，按高概率无效处理；
- 键级校验对 FGD 继承链的覆盖仍有少量误报（如 `solid`），所以只把有源码佐证的键写进结论；
- `camera` 在客户端侧的最终处置没有逐行确认（服务端确无此类）。
