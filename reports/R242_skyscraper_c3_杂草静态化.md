# R242 · skyscraper_c3 杂草动态实体静态化

- 执行时间：2026-12-01 06:06–06:20（Asia/Shanghai）
- 目标图：`skyscraper_c3`（15 图中的第 15 张）
- 本轮性质：性能/结构优化，不改几何、天气、NAV、材质
- 用户验收状态：**未声明验收**；本文只代表本地执行结果

## 结论

1. **1 个改动**：`skyscraper_c3` 807 个无动画杂草从 `prop_dynamic` 转为 `prop_static`；其中 `weed_clump01` 680 个、`weed_patch01` 127 个。
2. **1 张证据**：`reports/r242_skyscraper_c3_after.png`，1280×720，默认出生第一人称，地图正常载入，黄色垃圾箱/混凝土地面/队友渲染正常；console 无 DCT、无 fatal。
3. **1 个下一步**：R243 先只读审计 `metro_c3` 站台边缘与触觉警示带，再决定是否做一条连续黄线/盲道；不重复 R126/R110 的候车室细节。

## 1. 选图与选题

R241 已把 `maze_alone` 的钢构走道收口；按 R232 基线，`metro_c3` 与 `skyscraper_c3` 是两张最弱、最少被单图深挖的图。R242 先做只读审计：

- `metro_c3`：出生 `-794.39,-2019.36,-736`，默认出生帧有候车长椅、行李箱、垃圾桶、队友与手枪手电；1,500 单位内没有 `light` 实体，但环境光足够，**不是黑屋**。因此放弃“补灯”方案，避免重复 R126/R164。
- `skyscraper_c3`：默认出生在装卸区，黄色带盖箱体是同一只 `garbage_can002` 的打开箱盖，不是叠放悬浮；白圈是手枪手电，不是地面瑕疵。两处都否决“重复修”。
- 真正可做的单点：`skyscraper_c3` 有 810 个 `prop_dynamic`，其中 680 个 `weed_clump01` + 127 个 `weed_patch01` 杂草没有动画；两种 MDL 头部 flags 均为 `0x11`，含 `0x10` 静态道具位，且 `weed_patch01` 已有 65 个静态实例。把 807 个无动画杂草改为 `prop_static` 是低风险、可量化、对运行时实体数有直接收益的改动。

## 2. 改动内容

- 只改 `maps/campaign/skyscraper_c3.vmf` 中 807 个实体的 `"classname" "prop_dynamic"` → `"prop_static"`。
- 保留每个实体的 `origin`、`angles`、`modelscale`、`skin`、`solid`、`targetname`、`fadedist`，不改模型、不移动位置。
- 模型分布：
  - `models/props_foliage/weed_clump01.mdl`：680 个，全部转换。
  - `models/props_foliage/weed_patch01.mdl`：127 个转换；图内原本已有 65 个静态实例，所以最终静态 `weed_patch01` 为 192 个。
- 保留的 3 个 `prop_dynamic` 是三张 `bench001` 长椅；保留 1 个 `prop_dynamic_override` 是 `r173_skyscraper_c3_mopbucket` 拖把桶。它们不是本轮对象。
- 未改：世界刷、brush 实体、天气 VScript、NAV 节点、灯光、cubemap、其他道具。

## 3. 数值与结构

| 项目 | 改前 | 改后 |
|---|---|---|
| VMF 字节 | 5,616,691 | 5,615,884 |
| VMF SHA256 | `6EE95EF514A4BEDEDCBB82BD7C3ABEEF1B8BEAE03DE226D5725224EC3D7FCA02` | `2A6B2FE10411644C6CE60C2FFAE88732467C3D2D4478D54AFD8E599E39A817EE` |
| BSP 字节 | 23,182,884 | 32,163,772 |
| BSP SHA256 | `01DE57D30343CEC85775714652DE34E8A48EA639CE5653CFF21676779FD52367` | `82EF9BD7FFBC92478E926DFF386D6357BB46D6A3C058D47F7B9C32E6EF7EB824` |
| BSP entity lump | 1,144 | 332 |
| BSP static props | 737 | 1,544 |
| `prop_dynamic` | 810 | 3 |
| `prop_dynamic_override` | 6 | 1 |
| NAV 字节 | 3,360,887（未变） | 3,360,887 |
| NAV SHA256 | — | `F3365D8D982DE1FD3825E428E138C5B11E52E6C7C983511EC83AEC73509E804E` |

### 3.1 实体数对账（关键，避免“少实体”误解）

- 旧 BSP 1,144 → 新 BSP 332，少 812。
- 812 = 807 个杂草 `prop_dynamic`（移入 static prop lump，不再占 entity lump）+ 5 个旧 BSP 特有的 `prop_dynamic_override`。
- 旧 BSP 有 6 个 override，当前 VMF 只有 1 个；这 5 个是**旧 BSP 与当前 VMF 的历史差异**，不是本轮 807 转换造成。已保留当前 VMF 的 1 个拖把桶 override。
- 旧 static 737 + 807 = 新 static 1,544；旧 dynamic 810 − 807 = 新 dynamic 3。两条都对得上。
- `prop_static` 不再出现在 BSP entity lump，是 Source 的正常行为；静态道具在 static prop lump，不能用 entity lump 的 332 去否定 1,544 个静态道具。

### 3.2 模型计数

| 模型 | 改前静态 | 改后静态 | 说明 |
|---|---:|---:|---|
| `weed_clump01.mdl` | 0 | 680 | 全部由动态转换 |
| `weed_patch01.mdl` | 65 | 192 | 65 既有 + 127 转换 |
| `air_conditioner001.mdl` | 153 | 153 | 未动 |
| 静态道具总计 | 737 | 1,544 | +807 |

## 4. 编译与 DCT 打包回归

- 编译：VBSP exit 0、VVIS exit 0、VRAD `-hdr -final` exit 0；无 leak；pre-PAK BSP 5,251,964 B；VRAD 结束时 `FINAL_BSP_BYTES=30,672,224`。
- 编译日志 `reports/r242_skyscraper_c3_compile.log` 9,932 B；`leak=0`、`ERROR=0`，但仍有既有 `make_triangles:calc_triangle_representation: Cannot convert` 1 条、`unknown light specifier type -` 26 条；不是本轮新增，不能声称“完全干净”，只能声称三阶段退出码 0、无 leak。
- 资源：编译开始 4,871 MB、结束 4,786 MB；编译中间没有 `vbsp/vvis/vrad` 残留。

### 4.1 首次 smoke 的 DCT 回归

第一次安装脚本把 PAK 4 个条目用 `ZIP_DEFLATED` 重写，游戏报：

`Map skyscraper_c3 missing stringtable dictionary, don't ship this way!!!`

改前旧 BSP 的 PAK 条目全是 `ZIP_STORED`（`compress_type=0`）；新合并包变成 deflate（`compress_type=8`）。本图复现：**压缩后的 `stringtable_dictionary.dct` 会被引擎当作缺失**。修正为全 `ZIP_STORED` 后重写 PAK，DCT 警告变 0，地图正常载入并生成截图。这是发布阻断修复，不是第二个视觉改动；不能据此断言所有 PAK 条目都必须 stored，只有 DCT/cubemap 这类条目按旧包格式保持 stored 才稳。

最终 PAK 4 条，全部 `compress_type=0`：

- `materials/maps/skyscraper_c3/cubemapdefault.vtf` 9,832 B
- `materials/maps/skyscraper_c3/cubemapdefault.hdr.vtf` 76,528 B
- `materials/coord2map/city_asphalt_c3.vmt` 174 B
- `stringtable_dictionary.dct` 1,491,138 B

`vhv_count=0`；最终 BSP 32,163,772 B / `82EF9BD7...`。游戏 loose `left4dead2/maps/skyscraper_c3.bsp` 与工程同哈希；`left4dead2/maps/skyscraper_c3.nav` 3,360,887 B / `F3365D8D...`。NAV 头 `bsp_size` 从旧值 31,050,972 同步到 32,163,772，v16、subversion 0；几何未变，未跑 `nav_generate`，BOT/NAV 回归仍未做。

## 5. 实拍与 console

- 改后截图：`reports/r242_skyscraper_c3_after.png`，1280×720，单游戏实例，未切菜单；默认出生第一人称，黄色垃圾箱、混凝土地面、队友与手枪可见，无缺失材质紫黑块。
- 改前截图：`reports/r242_skyscraper_c3_before.png`；两帧出生位不同（默认 `info_survivor_position` 随机），**不能当逐像素对照**，只用于证明改前/改后都能正常载入。改前有白桶/地漏/工具，改后是同一装卸区的另一出生角度。
- 改后 console：`reports/r242_skyscraper_c3_after_console.log` 7,516 B；`Map: skyscraper_c3` 1、`missing stringtable dictionary` 0、`fatal` 0、`console_bad=[]`、`pass=true`。
- 既有非致命警告：`env_cubemap used on world geometry without rebuilding map ... metal/metal_corrugated03a/04a` 各 2 条；改前也有，未重建 cubemap，不能声称已修。
- 未拍 8–15 秒视频：本轮是静态化，视觉没有可对比的动态变化；不为了“有视频”而拍无意义素材。

## 6. 资源与清理

- 本轮开始/结束可用内存：4,871 MB / 4,786 MB（编译段）；测试后空闲 4,516 MB / 16,011 MB。
- 无残留 `left4dead2`、`vbsp`、`vvis`、`vrad`。
- 删除可再生成的 `maps/campaign/skyscraper_c3.prt` 1,958,407 B 与 `skyscraper_c3.log` 104,949 B；编译日志已另存 `reports/r242_skyscraper_c3_compile.log`。
- 备份保留：`D:\L4D2_Work\r242_skyscraper_c3_static_foliage_20261201-060652`（含改前 VMF/BSP 与游戏 BSP/NAV）。
- 回收站：本轮未再强试 `SHEmptyRecycleBin`（R241 已连续卡住 3 分钟）；当前 C 盘 17,109 文件 / 2,304,302,491 B，D 盘 8,606 文件 / 5,241,060,943 B，未清空。用户 SID 目录 ACL 显示 FullControl 但删除仍 `Access denied`，不宣称已清理。计数比 R241 有上升，含本轮删除与其他系统活动，不能当成“清理成功”。

## 7. 局限

- 未做 BOT/NAV/战斗/换关回归；NAV 只同步头，没有 `nav_generate`。
- 未验证 `prop_static` 对 `fadedist` 的远距淡出是否与动态版本完全一致；`targetname` 在静态道具上的行为也未做脚本回归。
- 未测 FPS/帧时间收益；本轮只证明结构从 810 个动态降到 3 个、静态 1,544 个，实体 lump 从 1,144 降到 332。
- 默认出生位随机，改前/改后截图不是同机位；不能据此判断“杂草外观完全一致”。
- 既有 `env_cubemap`、`make_triangles`、`unknown light specifier` 警告未修。
- 用户未验收 R222–R242；本报告不把“有记录”当成“已验收”。

## 8. 下一步

R243 目标图：`metro_c3`。先只读审计站台边缘、黄色警示线/盲道、站台灯与地面高差；只选一个可量化改动，优先补“站台边缘连续触觉警示带”或“边缘高差/防坠”，不重复 R126/R110 的候车室长椅/报纸/行李箱。若可用内存低于 2,200 MB，则只做审计与状态整理，不硬编译。

## 数据来源

- `reports/r242_staticify_weeds.json`
- `reports/r242_skyscraper_c3_compile.log`
- `reports/r242_skyscraper_c3_final_audit.json`
- `reports/r242_skyscraper_c3_before_console.log`
- `reports/r242_skyscraper_c3_after_console.log`
- `reports/r242_skyscraper_c3_after.png`
- `reports/r242_skyscraper_c3_before.png`
- `reports/r242_map_probe.json`
- `reports/r242_skyscraper_c3_spawn_props.json`
- 旧 BSP：`D:\L4D2_Work\r242_skyscraper_c3_static_foliage_20261201-060652\skyscraper_c3_pre.bsp`
