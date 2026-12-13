> **【已结案 2026-12-11 13:35】真因不是实体，是构建链把 game lump（lump35 的 prps/prpd）绝对偏移改坏。**
> 结论、15 图冒烟 15/15、NAV 6/15 见 eports\r516_gamelump_rootcause_and_smoke15.md。
> 本文保留为「定案前的排查过程与作废方法」记录，其中「删实体仍崩」类结论均已被证伪，勿再引用。

# R516 maze_c2 进图 Sys_Error「CModelLoader::FindModel: NULL name」定案进度

日期：2026-12-11
状态：**未定案**。本轮已作废两批错误方法、排除两类嫌疑、重建了可信的二分工具，并锁定下一步判据。

## 一、现象与判据（已固定）

- 报错：L4D2 弹模态 `Engine Error`，内容 `CModelLoader::FindModel: NULL name`。
- 触发点：`-condebug` 下 console.log 尾部停在 `Redownloading all lightmaps`（`engine\gl_rmain.cpp:1183`，即 `R_CheckForLightingConfigChanges()` 在 `CRender::DrawSceneBegin()` 里打印），之后 2~3 秒弹窗、CPU 冻结、WS ~797MB。
- 正确判据：进程 `MainWindowTitle -match 'Engine Error'`。console.log 里**没有**这行文本，grep 日志判「不崩」是假阴性（早期误判已纠正）。
- 源码：`engine\modelloader.cpp:3470-3475`，`!pName || !pName[0]` 才 Sys_Error → 一定是**真为空**的模型名，不是「文件名拼错」。

## 二、已作废的方法（勿重试）

| 方法 | 作废原因 | 证据 |
|---|---|---|
| srctools 读改 BSP 实体后再存盘 | srctools 2.7.0 读本机 L4D2 v21 static prop 表直接 `struct.error`，`BSP.save()` 把 GAME_LUMP 带歪 | 早期 c2_dynA/dynB/c2_minimal 全部崩，c1 同样处理也崩 |
| 「实体块追加到文件尾、只改 lump0 指针」 | 结构被改动，无法证明不是改坏图；对照组 c1 最小实体版本也崩 | `crash_all15_maze_c1_c1_minimal_control_20261211-124310.json`：`VERDICT=CRASH`，21.1s 弹 Engine Error |
| 「删掉 X 还崩 ⇒ X 无罪」的排除逻辑 | 因为上面的工具本身会崩，任何「删了还崩」都不能作无罪证据 | 同上，c1 对照组已崩 |

## 三、已排除的嫌疑（源码级）

- **weapon_gascan 缺 model**：`game\server\props.cpp:344-362` `CBaseProp::Precache()` 对空模型名有兜底（写日志 + 换 `models/error.mdl`），`Spawn()`（288-294）兜底并 `UTIL_Remove`。不会 `FindModel(NULL)`。
- **军火库 15 把枪缺 model**：同上（且 `weapon_*` 是武器实体，本来不靠 model 键）。
- **prop_dynamic / prop_physics 的空模型名**：三图逐实体审计，`model` 键为空 = 0，缺键者里没有一类是道具实体。
  - c1：prop_dynamic 23（8 种模型）、prop_physics 20、prop_static 0
  - c2：prop_dynamic 126（10 种模型）、prop_physics 20、prop_static 0
  - c3：prop_dynamic 98、prop_physics 20、prop_static 0
  - 全部模型名均带 `models/` 路径且以 `.mdl` 结尾，无大小写/斜杠/空格异常。
- **模型文件缺失**：c2 独有模型（`corner_rubble1`/`floor_rubble1`/`swamp_rock01/02`/`wood_crate002a`/`light_construction`）在 `pak01_dir.vpk`（22,273 条目）均存在。

## 四、本轮新增的结构事实（继续查要用的）

1. **c2 的 static prop 是空的**：game lump（lump35）只有 60 字节，`prps`/`prpd` 两个子块各 12 字节（count=0）。
   c1 同位置 9,170 字节，`prps` 字典 13 个模型（如 `models/props_crates/static_crate_40.mdl`）。
   → 三图的 `prop_static` 实体数都是 0 是正常的：vbsp 会把 prop_static 实体烘进 game lump，实体本身消失。**真正异常的是 c2 的 game lump 里一条静态道具都没有**，它的垃圾/岩石是当 `prop_dynamic` 出的（126 个）。
2. **BSP lump 表差异**（`all15_maze_c1` vs `all15_maze_c2`，其余 lump 结构一致，仅尺寸差异）：lump35 game lump 9,170→60；lump6（face 相关）4,752→3,168；lump1 48,760→134,960；lump4 737,340→1,866,328。未见缺失 lump。
3. **c2/c1 的 worldspawn 完全一致**（`world_maxs/world_mins/skyname/mapversion/hammerid`），两张图都没有 `model` 键，靠引擎按文件名铺 world 模型 → worldspawn 不是元凶。

## 五、新工具：原地等长实体改动（这才是可信二分）

`tool\r516_ent_drop.py` 已重写：删实体不再是「删走 + 追加到文件尾」，而是把被删实体块**整块替换成等字节数空白**（非换行字符变空格，换行保留）。实体块之间空白会被解析器跳过，所以：

- lump0 的 offset/length 不变（c2：`(1036, 68683)` 三份文件完全一致）
- 其余 63 个 lump 不变
- 文件总长一个字节不变（c2 三份均 15,545,056 B）

已验证产出：

```
ENT_PAD_OK=1 before=483 after=480 bytes=15545056 same_len=True
  blanked=3  weapon_gascan            -> bisect\c2_nogascan_pad.bsp
ENT_PAD_OK=1 before=483 after=334 bytes=15545056 same_len=True
  blanked=126 prop_dynamic / 20 prop_physics / 3 weapon_gascan
                                      -> bisect\c2_nomodel_pad.bsp
花括号 480/480、334/334 与 classname 计数一致，结构自洽
```

用法：

```
py -3 tool\r516_ent_drop.py --bsp <源.bsp> --out <出.bsp> --drop-class weapon_gascan
py -3 tool\r516_ent_drop.py --bsp <源.bsp> --out <出.bsp> --only-class info_player_start
py -3 tool\r516_ent_drop.py --bsp <源.bsp> --out <出.bsp> --drop-armory
```

## 六、生成器侧确定性修复（已落地，与崩溃定案无关也照修）

`tool\make_maze_alone.py:2029` 的 `vmf.create_ent("weapon_gascan", ...)` 缺 `model`，已补
`model="models/props_junk/gascan001a.mdl"`（带中文注释说明为什么必须给）。
后果修正：不给 model 时 `CBaseProp::Precache` 会退回 `models/error.mdl` 并在 `Spawn` 里被 `UTIL_Remove`，
玩家进迷宫看不到油桶，quest_gascan 玩法直接失效——这是真 bug，不只是「不崩」问题。三图（c1/c2/c3）下次生成一起生效。

## 七、下一步（待 pristine 对照跑完）

1. `pristine c1`（`build_final\maze\all15_maze_c1.bsp`，不做任何编辑）→ 必须 PASS，作为「裸图能开」基准。
2. `c1 + 字典注入版`（`_r516\maze_c1\all15_maze_c1.bsp`，16,199,351 B）→ 必须 PASS，排除 crashcheck 脚本差异。
3. `pristine c2`（`build_final\maze\all15_maze_c2.bsp`）→ 必须 CRASH，确认现象仍在。
4. 之后才用**原地等长**变体二分：`c2_nogascan_pad` → `c2_nomodel_pad` → 若仍崩，按 `prop_dynamic` 模型分组逐组 blank（共 10 组模型，按 126 个实例按模型名切半）。
5. 若所有实体级变体都不动结果，转做「渲染/静态道具侧」判据：c2 的 game lump 为空 vs c1 有 13 个静态道具模型，尝试把 c1 的 `prps/prpd` 段搬进 c2 副本或在 VMF 层用 `StaticizeProps` 重编一版 c2。

## 八、证据清单

- `D:\L4D2_Work\_r516\bisect\crash_all15_maze_c1_c1_minimal_control_20261211-124310.log/.json` — 对照组崩溃（工具污染证据）
- `D:\L4D2_Work\_r516\bisect\` 下 `c2_nogascan*` / `c2_noarmory*` / `c2_dynA*` / `c2_dynB*` / `c2_min*` / `c1_min_b.bsp` 及各自 `crash_*.json`
- `D:\L4D2_Work\_r516\bisect\c2_nogascan_pad.bsp`、`c2_nomodel_pad.bsp` — 新方法产物（等长未改结构）
- `D:\L4D2_Work\_r516\loadsmoke_all15_maze_c1_20261211-121346.log/.json` — maze_c1「字典注入 + NAV 重签」PASS 证据（`dict_miss=0 gen=0 nav_before=nav_after=211567`）
- 源码：`engine\modelloader.cpp:3470-3475`、`engine\gl_rmain.cpp:1131-1183`、`game\server\props.cpp:288-294 / 344-362`

