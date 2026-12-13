# R516 结案：CModelLoader::FindModel: NULL name 真因 = 构建链把 game lump 偏移改坏

日期：2026-12-11
状态：**已定案、已修复、已 15/15 复验**；NAV 覆盖 6/15 已收口（maze×3 + wheat×3）。

## 一、结论（一句话）

不是实体问题、不是 addons、不是 NAV、不是 dictionary：`bsp_ldr_to_hdr.mjs` 的 HDR 补齐按 lump 编号重排了整个 BSP，lump 表 offset 重算了，但 **lump 35（game lump：静态道具 prps/prpd）条目内部 fileofs 的绝对偏移没有回填**。引擎按旧偏移读静态道具模型名，实际读到 lightmap 字节 → 模型名解析成空串 → `CModelLoader::FindModel: NULL name` → `Sys_Error`。

## 二、为什么之前的二分全是假结论（教训要留住）

| 假结论 | 真实情况 |
|---|---|
| 「删 gascan / 删军火库 / 删 prop_dynamic 半区 仍崩 ⇒ 这些无罪」 | 崩的是 game lump 偏移，跟实体无关；怎么删都崩，删法本身不构成证据 |
| 「c1 做同样删除也崩 ⇒ 删除工具污染」 | 一半对：工具确实不可信（srctools 读不了 v21 static prop 表；「尾插 + 改 lump0」未经验证），但**根本原因是所有 build_final 的图都带这个偏移错**，c1 一样中招 |
| 「maze_c1 字典注入版 PASS=True ⇒ 闭环成功」 | **假 PASS**：v1 闸门只看 console.log 里的 `Map:` 行。`Sys_Error` 弹的是模态框，根本不写 console.log，所以崩了也判 PASS |
| 「gascan 缺 model 是元凶」 | `game\server\props.cpp:344-362` 对空模型名有兜底（换 `models/error.mdl`），`Spawn()` 288-294 再兜底并 `UTIL_Remove`，不可能 `FindModel(NULL)` |

## 三、修复（已落地）

1. `tool\bsp_ldr_to_hdr.mjs`：重排后新增 `fixGameLumpOffsets()`，按条目长度顺序回填 prps/prpd 真实偏移，越界直接报错（提交 3410bf2）。
2. `tool\fix_bsp_gamelump_offsets.py`：`--check` 校验 / `--apply` 修已有 BSP，可给历史产物补锅。
3. 15 图已修好：`D:\L4D2_Work\_r516\build_fixed\<campaign>\all15_<campaign>_c<n>.bsp`，`--check` 复验 15/15 `consistent=True`。
4. **闸门焊进构建脚本**（本轮新做）：
   - `tool\build_type_campaign.ps1`：`Invoke-VradFast()` 里 `bsp_ldr_to_hdr.mjs --ensure`（以及 `-both` 回退）之后立刻 `Assert-GameLumpOffsets`，不 consistent 直接 `throw`，这一类判失败。
   - `tool\build_all_15maps.ps1`：每类构建完，对盘上该类的全部 BSP 逐张 `Test-GameLumpOffsets`，任一张不过把退出码改成 4 → 本类失败，且**不写成功缓存**（否则坏产物会被缓存锁死）。

## 四、判定工具修正（这是本轮最重要的一处方法改进）

`tool\r516_loadsmoke2.ps1`（v2）取代 v1，判据三条缺一不可：

1. 全程 1.5s 轮询 `MainWindowTitle`，**任何一次出现 `Engine Error` 即判 CRASH**；进程直接退出也判 CRASH；
2. console.log 出现 `Map: <图名>`；
3. 结束时进程存活且 `Responding`。

校准实验（证明 v2 抓得住 v1 漏掉的崩溃）：

```
未修复的 build_final\maze\all15_maze_c2.bsp
POLL t=18.2 map=True title=[Left 4 Dead 2 - Direct3D 9]
POLL t=21.2 map=True title=[Engine Error]
VERDICT=CRASH PASS=False engine_error_seen=True@21.2s map_line=True alive=True responding=True
→ D:\L4D2_Work\_r516\smoke\calib\smoke_all15_maze_c2_calib_unfixed_20261211-125831.json
```

同一时刻 `map_line=True` 且 `missing_dict=1`——v1 在 dict 注入版上正是「map_line 有、dict_miss=0」时判 PASS 的。

## 五、15 图冒烟结果：15/15 OK_LOADED

输入 `build_fixed`（已修 game lump），无 NAV、无字典注入（只为验证「能不能进图」）：

| 图 | verdict | 窗口标题出现 Engine Error | Map 行 | 进程存活 | dict_miss | gen |
|---|---|---|---|---|---|---|
| all15_island_c1 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_island_c2 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_island_c3 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_wheat_c1 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_wheat_c2 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_wheat_c3 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_maze_c1 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_maze_c2 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_maze_c3 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_highrise_c1 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_highrise_c2 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_highrise_c3 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_metro_c1 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_metro_c2 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |
| all15_metro_c3 | OK_LOADED | 否 | 有 | 是 | 1 | 0 |

`dict_miss=1` 是预期的（这批 BSP 未注入字典），`gen=0` 说明引擎也没有偷偷重生成 NAV。
汇总：`D:\L4D2_Work\_r516\smoke\smoke15_consolidated.json`；批量日志 `smoke15_gamelump_fixed_20261211-130421.log`。

## 六、NAV 覆盖：1/15 → 6/15（maze×3 + wheat×3）

每张图流水线（全串行，单游戏实例）：
① `r516_navgen_fixed.ps1` 装夹具 → `nav_generate` → 出 `.gen.nav` + 引擎写回字典的 `.dict.bsp`
② `r516_dict_inject.py` 把字典注入「已修 game lump 的正式 BSP」
③ `r512_nav_patch_bspsize.mjs` 按注入后长度重签 NAV 头 `bsp_size`
④ `r516_loadsmoke2.ps1` 进图验证（标题判据 + dict_miss/gen 计数）
⑤ `r494_nav_gate.py` 连通性闸门

| 图 | 进图 dict_miss | gen | NAV 字节 | areas | 连通块 | 主块占比 | 连通闸门 |
|---|---|---|---|---|---|---|---|
| all15_maze_c1 | 0 | 0 | 211,567 | 661 | 1 | 100.00% | PASS |
| all15_maze_c2 | 0 | 0 | 245,277 | 801 | 1 | 100.00% | PASS |
| all15_maze_c3 | 0 | 0 | 179,668 | 657 | 1 | 100.00% | PASS |
| all15_wheat_c1 | 0 | 0 | 1,216,642 | 1640 | 15 | 98.96% | FAIL（块数 15 > 8） |
| all15_wheat_c2 | 0 | 0 | 3,689,784 | 3996 | 31 | 95.20% | FAIL（块数 31 > 8） |
| all15_wheat_c3 | 0 | 0 | 4,346,886 | 3529 | 25 | 97.11% | FAIL（块数 25 > 8） |

**判读**：6 张全部满足「进图 0 次 missing dictionary、0 次 Generating Navigation Mesh、NAV 未被覆盖」，也就是 NAV 闭环本身是通的；按验收线「areas>0 且主连通 ≥95%」，6 张也都过（wheat_c2 最低 95.20%）。wheat 三张只是过不了 r494 更严的「连通块 ≤8」，属**地图质量待优化项**（麦田边界碎岛），不阻塞 NAV 闭环结论，已进队列。

## 七、本轮新写的工具（全中文注释）

| 工具 | 作用 |
|---|---|
| `tool\r516_loadsmoke2.ps1` | 进图冒烟闸门 v2，标题判据（取代只看 console 的 v1） |
| `tool\r516_smoke15.ps1` | 15 图批量冒烟（预检 game lump + 串行跑 + 汇总 json） |
| `tool\r516_navgen_fixed.ps1` | 夹具跑 nav_generate，带崩溃判据、回收站删除、产物留档 |
| `tool\r516_navclose_batch.ps1` | 批量收口：navgen → 字典注入 → NAV 重签 → 进图验证 → 连通闸门 |
| `tool\r516_make_harness_nocompile.py` | 夹具注入 v3（BSP 实体格式：无 `entity` 关键字、输出用 `\x1b` 扁平分隔、`\0` 结尾） |
| `tool\r516_ent_drop.py` | 改为**原地等长空白填充**（不动文件长度与 lump 表），二分不再改坏图 |

## 八、踩到的两个格式坑（记下来别再犯）

1. **BSP 实体块不能带 `entity` 关键字**：那是 VMF 写法。BSP 的 entity lump 是纯 `{ "key" "value" }` 序列，且以 `\0` 结尾；新文本必须拼在 `\0` **之前**。v1 把新块接在 `\0` 之后 → 引擎按 C 字符串读，读到 `\0` 就停，夹具从未生效（`gen=0`）。
2. **实体输出（outputs）在 BSP 里是扁平键 + `\x1b` 分隔**：
   `"OnMapSpawn" "target\x1binput\x1bparam\x1bdelay\x1btimes"`。
   写成 VMF 的嵌套 `connections { }` 块，引擎直接报
   `MapEntity_ParseAllEntities: found } when expecting {` 然后弹 Engine Error。

## 九、现场归零确认

跑完时：`procs=0`、`addons` 下 `.vpk.navhold=0`（12 个 vpk 全部还原）、`maps\` 下 `all15_*` 残留文件（引擎 nav 调试产物 `*_nav.txt`、`.nav01`）已全部走回收站清理，剩余 0。

## 十、证据清单

- 校准（v2 抓得住崩溃）：`D:\L4D2_Work\_r516\smoke\calib\smoke_all15_maze_c2_calib_unfixed_20261211-125831.log/.json`
- 15 图冒烟：`D:\L4D2_Work\_r516\smoke\smoke15_gamelump_fixed_20261211-130421.log`、`D:\L4D2_Work\_r516\smoke\smoke15_consolidated.json`
- 单图冒烟 json：`D:\L4D2_Work\_r516\smoke\gamelump_fixed\smoke_all15_<map>_gamelump_fixed_*.json`（部分因脚本变量名大小写缺陷嵌套进了子目录，内容有效）
- navgen 产物：`D:\L4D2_Work\_r516\navgen2\<map>\<map>.pre.bsp / .dict.bsp / .gen.nav / navgen_*.json / .log`
- 收口产物：`D:\L4D2_Work\_r516\navclose2\<map>\<map>.bsp`、`<map>.nav`、`dict_inject.json`、`smoke_*.json`、`nav_gate.json`
- 批量日志：`D:\L4D2_Work\_r516\navclose2\navclose_batch_20261211-132038.log`
- 用户侧修复提交：`3410bf2`（`bsp_ldr_to_hdr.mjs` fixGameLumpOffsets + `fix_bsp_gamelump_offsets.py`）
