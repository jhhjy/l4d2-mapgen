# R517 编译/崩溃工程问题清单（engine fix list）

> 范围：按冻结指令，本清单只记录**不改外观的工程问题**（vbsp/vvis 崩溃、NAV 缺失、game lump/HDR/包围盒闸门不过、entity model 缺失）。
> 不含光照美化、道具贴花、实拍亮度指标。本轮未改任何布局、未调光照参数、未重烘 vrad、未新拍实拍图。
> 生成时间：2026-12-11。证据均在 `D:\L4D2_Work\_r517\light\` 与 `D:\L4D2_Work\_r517\`。

## 一、未解决（待后续处理）

### 1. all15_metro_c1 —— vvis 退出码 1（vbsp 泄漏，未产出 PRT，无 BSP）
- 现象：vbsp 退出码 0 但日志报 `**** leaked ****`，实体 `prop_static` 在 `(-187.37 -2687.00 -750.57)` 泄漏出世界，未写出 `.prt`；vvis 读取 `all15_metro_c1.prt` 失败（`LoadPortals: couldn't read ...prt`），退出码 1，vrad 及后续闸门未执行。
- 证据：
  - 编译记录：`D:\L4D2_Work\_r517\light\compile\all15_metro_c1.json`（`stage=vvis`、`vvis_exit=1`、`result=FAIL`、`error=vvis 退出码=1`）
  - vbsp 日志：`D:\L4D2_Work\_r517\light\logs\all15_metro_c1.vbsp.log`（含 `**** leaked ****` 与泄漏实体坐标）
  - vvis 日志：`D:\L4D2_Work\_r517\light\logs\all15_metro_c1.vvis.log`（`LoadPortals: couldn't read ...all15_metro_c1.prt`）
  - 源 VMF：`D:\L4D2_Work\_r511\build_final\metro\all15_metro_c1.vmf`
- 判定：**需重构后再修**。泄漏为既有几何问题（本轮 env_sun 修复前后 VMF 差异仅 env_sun 写法，未动墙体/封闭性），按冻结口径不改几何去凑，待 P3 样板重构后重新封闭世界、再走编译链。

### 2. all15_metro_c2 —— vvis 退出码 1（vbsp 泄漏，未产出 PRT，无 BSP）
- 现象：与 c1 同类。vbsp 泄漏未写 `.prt`，vvis `LoadPortals: couldn't read ...all15_metro_c2.prt`，退出码 1，无 BSP、未冒烟。
- 证据：
  - 编译记录：`D:\L4D2_Work\_r517\light\compile\all15_metro_c2.json`（`stage=vvis`、`vvis_exit=1`、`result=FAIL`）
  - vbsp 日志：`D:\L4D2_Work\_r517\light\logs\all15_metro_c2.vbsp.log`
  - vvis 日志：`D:\L4D2_Work\_r517\light\logs\all15_metro_c2.vvis.log`（`LoadPortals: couldn't read ...all15_metro_c2.prt`）
  - 源 VMF：`D:\L4D2_Work\_r511\build_final\metro\all15_metro_c2.vmf`
- 判定：**需重构后再修**。既有几何泄漏，非光照修复引入；待重构封闭后重编。

### 3. NAV 缺失 —— 8 张成品 BSP 均无配套 .nav（导航不可用）
- 现象：本轮产物目录 `D:\L4D2_Work\_r517\light\bsp\` 递归检索无任何 `.nav` 文件；冒烟 JSON 记录 `nav_before=0 nav_after=0 overwritten=False`，装载时未检测到配套导航。
- 证据：
  - 冒烟汇总：`D:\L4D2_Work\_r517\light\compile\smoke_final.json`（8 条 OK_LOADED）
  - 各冒烟 JSON：`D:\L4D2_Work\_r517\light\smoke\smoke_<map>_r517final_*.json`（nav_before/nav_after=0）
- 判定：**可修（工程项，不涉及外观）**。后续走地图导航生成/导入流程补齐 .nav 即可，本轮冻结范围内不处理。

## 二、本轮已修复并归档（不需重复动手）

### 4. env_sun 单键 `"angle" "Y"` 导致引擎 Director init 后静默退出（启动崩溃类，已修）
- 现象：首批重编 BSP 在冒烟约 10.6s 静默退出，console 停在 "Initializing Director's script"，无 minidump、无 engine error；逐块对比 lump 后定位为光影审计工具把 env_sun 写成单键 `"angle"`，引擎在 Director 初始化后退出。
- 修复：改回 `"angles" "P Y 0"`（highrise c1/c2、metro c3 整块替换参考 BSP env_sun；highrise c3、maze c1/c2/c3、island c3 就地改格式）。修复后 8 张冒烟全部 `verdict=OK_LOADED / map_line=true / engine_error_seen=false`。
- 证据：
  - 冒烟汇总：`D:\L4D2_Work\_r517\light\compile\smoke_final.json`
  - 修复脚本：`D:\L4D2_Work\_r517\light\agent\patch_env_sun_full.mjs`、`D:\L4D2_Work\_r517\light\agent\patch_sun_format.mjs`
- 判定：**已修复，归档**。后续新图生成器应直接输出 `"angles"` 三键格式，避免复发。

### 5. maze 三关空 model 实体（历史审计问题，重编前已补，重编后 missing_model=0）
- 现象：参考 BSP 全量审计 `D:\L4D2_Work\_r517\ent_model_audit_18.txt` 中 `_r516/build_fixed/maze/` 三关曾记录 `missing_model=3`（武器/道具实体 `model=''`）。
- 处理：重编前已由 `tool\r517_fix_gascan_model.py`（父级提供）补模型路径，本轮重编后实体模型审计 `missing_model=0`。
- 证据：`D:\L4D2_Work\_r517\ent_model_audit_18.txt`（历史参考 BSP 记录）。
- 判定：**已修复，归档**。生成器模板需在实体导出阶段强制写 model 路径。

## 三、已通过、无问题项（8 张）

以下 8 张（highrise c1/c2/c3、maze c1/c2/c3、metro c3、island c3）编译后三项工程闸门与冒烟均通过：
- HDR：`status=equal`、`hdr_bad=[]`（`bsp_ldr_to_hdr.mjs --check`）；
- game lump：`consistent=True`（`fix_bsp_gamelump_offsets.py --check`）；
- 冒烟：`verdict=OK_LOADED`、`map_line=true`、`engine_error_seen=false`（证据 `compile\smoke_final.json` 及 `smoke\` 下各 JSON）。

说明：`compile\all15_maze_c1.json`（及同类旧记录）中 `extent_consistent=False / Z 世界过小` 是包围盒工具修复前的旧样本；`r517_bsp_extent_check.py` 已由父级修好（"世界过小"降为 WARN，仅 ±99999/超 ±16384/包围盒全 0 判 FAIL），现役 maze 三关 BSP 复跑为 consistent=True。本轮按冻结指令未重跑该闸门，旧 JSON 勿当作现役 FAIL。

## 四、没做到的（冻结项，不再继续）

- 未做 C5 机位实拍、PIL 亮度量化、晴/雾对照（用户冻结指令停止）。
- metro c1/c2 未重编、未补 NAV、未做几何封闭（需重构后再修）。
- 本清单仅工程问题，不含光照美术 pass 素材证据。

信心指数：8/10。metro c1/c2 泄漏证据、冒烟 8/8、NAV 缺失均为本次实测读取；maze 旧 extent JSON 与现役状态的区别依据父级已修复说明，本轮未重跑包围盒闸门复核（已在文中标注）。
