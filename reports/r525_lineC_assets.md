# r525 C线：资产错误定位与补丁脚本报告

- 快照时间：2026-12-14 03:35 (+08:00)
- 闸门声明：本轮未启动 left4dead2 / vbsp / vvis / vrad，未编译，未弹授权窗；所有脚本默认 dry-run，未写任何原始 VMF。
- 日志源：`D:\L4D2_Work\_r523\legG_nav\console_pre_20261213-223753.log`（共 27305 行）。

---

## 一、日志三类错误取证（原文直摘，未转述）

### 1. wood_pallet（命中 1104 行，首次 L860，末次 L24765）

拆分为两类消息：

- `Failed to load ...wood_pallet...mdl!`：40 行（wood_pallet_01.mdl 20 行，首次 L863 / 末次 L24348；wood_pallet_debris_01.mdl 20 行，首次 L860 / 末次 L24345）。
- `prop_physics ... DELETED`（无 propdata 被引擎删除）：1064 行，首次 L861 / 末次 L24765。
- 40 + 1064 = 1104，与总数吻合。

原文样本：

```
860: Failed to load models/props_de_prodigy/wood_pallet_debris_01.mdl!
861: prop_physics at -2244 -223 2330 uses model models/props_de_prodigy/wood_pallet_debris_01.mdl, which has no propdata which means it must be used on a prop_static. DELETED.
862: prop_physics at -2227 -193 2321 uses model models/props_de_prodigy/wood_pallet_debris_01.mdl, which has no propdata which means it must be used on a prop_static. DELETED.
863: Failed to load models/props_de_prodigy/wood_pallet_01.mdl!
```

末次样本：

```
24345: Failed to load models/props_de_prodigy/wood_pallet_debris_01.mdl!
24348: Failed to load models/props_de_prodigy/wood_pallet_01.mdl!
24763: prop_physics at -1042 2602 2515 uses model models/props_de_prodigy/wood_pallet_01.mdl, which has no propdata which means it must be used on a prop_static. DELETED.
24764: prop_physics at 2632 -445 -256 uses model models/props_de_prodigy/wood_pallet_01.mdl, which has no propdata which means it must be used on a prop_static. DELETED.
24765: prop_physics at 2655 -467 -256 uses model models/props_de_prodigy/wood_pallet_01.mdl, which has no propdata which means it must be used on a prop_static. DELETED.
```

### 2. PhysModelParseSolid（命中 1160 行，首次 L1080，末次 L24839）

原文样本：

```
1080: C_PhysPropClientside::Initialize: PhysModelParseSolid failed for entity 343.
1081: C_PhysPropClientside::Initialize: PhysModelParseSolid failed for entity 341.
1082: C_PhysPropClientside::Initialize: PhysModelParseSolid failed for entity 341.
1087: C_PhysPropClientside::Initialize: PhysModelParseSolid failed for entity 340.
24838: C_PhysPropClientside::Initialize: PhysModelParseSolid failed for entity 340.
24839: C_PhysPropClientside::Initialize: PhysModelParseSolid failed for entity 340.
```

运行时实体号分布（正则 `failed for entity (\d+)` 全量统计，合计 1160）：

| 运行时 entity 号 | 次数 |
|---|---|
| 340 | 432 |
| 341 | 624 |
| 342 | 64 |
| 343 | 36 |
| 344 | 4 |

注意：用户口述为 340/341，实际还含 342/343/344。该编号是客户端生成实体的运行时序号，**不是 VMF 里的 `"id"` 字段**（见第三节核对）。

### 3. func_playerclip（命中 1748 行，首次 L814，末次 L24735）

两类成对消息各 874 行（874 + 874 = 1748）：

- `Attempted to create unknown entity type func_playerclip!`：874 行，首次 L814 / 末次 L24734。
- `Can't init func_playerclip`：874 行，首次 L815 / 末次 L24735。

原文样本：

```
814: Attempted to create unknown entity type func_playerclip!
815: Can't init func_playerclip
816: Attempted to create unknown entity type func_playerclip!
817: Can't init func_playerclip
24734: Attempted to create unknown entity type func_playerclip!
24735: Can't init func_playerclip
```

### 旁证（不属于本线，供其他线处理）

同日志另有两类未知实体：`camera` 38 行（首次 L812）、`func_checkpoint` 1 对（L5275/L5276）：

```
812: Attempted to create unknown entity type camera!
813: Can't init camera
5275: Attempted to create unknown entity type func_checkpoint!
5276: Can't init func_checkpoint
```

---

## 二、FGD 实证：func_playerclip 是否存在

检索文件：

- `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd`（72232 字节，含 `@include "base.fgd"`）
- `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd`（366361 字节）

结论：**`func_playerclip` 在两份 FGD 中均为 0 命中，不存在该实体类。**

两份 FGD 中所有名称含 clip 的类（实证行号）：

| 类名 | 文件 | 行号 | 性质/说明 |
|---|---|---|---|
| func_playerinfected_clip | left4dead2.fgd | 1139 | @SolidClass，"blocks player infected movement"，只挡普通感染者，不挡幸存者 |
| func_playerghostinfected_clip | left4dead2.fgd | 1161 | @SolidClass，只挡幽灵特感 |
| func_clip_vphysics | base.fgd | 1422 | @SolidClass，"considered solid to vphysics"，只挡物理 props |
| func_brush | base.fgd | 1428 | @SolidClass，通用实心包裹体；**rename 目标** |
| func_wall | base.fgd | 1416 | 旧版实心墙，原文注释 "Legacy support. Use func_brush instead." |

其他相关但不可替代的类：

- `func_useableladder`：base.fgd L1353，@PointClass（梯子），不是遮挡类，不能替代 playerclip。
- `env_player_blocker`：left4dead2.fgd L1278，@PointClass，盒状定点阻挡，非 brush 实体。
- `func_ladder`：left4dead2.fgd L259，梯子。

材质旁证：VPK 松散树 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir\materials\tools\` 下存在 `toolsplayerclip.vmt / toolsplayerclip.vtf / toolsplayerclip-dx10.vtf`。VMF 中这些 brush 的面材质本来就是 `TOOLS/TOOLSPLAYERCLIP`，玩家碰撞由材质决定；实体外壳类名非法才导致 init 失败，因此 rename 为合法的 `func_brush` 即可，不改变遮挡行为。

---

## 三、VMF 实体定位

扫描范围：递归 `D:\L4D2_Work\_r523\` 全部 25 个含命中的 VMF；脚本默认只处理 `_build\r523_*.vmf`（11 个）。全量逐实体清单见附录 CSV（每个引用均含实体 id 与 VMF 绝对路径）。

### 3.1 各文件命中计数（递归全量，快照时刻）

| VMF（绝对路径见 CSV） | pallet_01 | debris_01 | pallet 小计 | func_playerclip |
|---|---|---|---|---|
| _build\r523_ch4samp.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain1.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain2.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain3.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain4.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain4dim.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain4shot.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain5.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain6.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain6shot.vmf | 16 | 12 | 28 | 23 |
| _build\r523_chain7.vmf | 16 | 12 | 28 | 23 |
| _build\r525_dim.vmf | 16 | 12 | 28 | 23（不匹配默认 r523_* glob，需 --files 指定） |
| _build\tA.vmf / tB.vmf / tC_vc.vmf / tD_rl.vmf / tF.vmf | 16 | 12 | 28 | 23（不匹配默认 glob，需 --dir/--files） |
| _build\tE_all.vmf | 32 | 24 | 56 | 46（合并文件，同一套实体重复出现两遍，id 相同） |
| legA_steps\r523_c32_steps.vmf / r523_c32_navhook_steps.vmf | 16 | 12 | 28 | 23 |
| legB_door\r523_c32_doors.vmf | 16 | 12 | 28 | 23 |
| legE_p0seq\r523_p0_seq2.vmf | 16 | 12 | 28 | 23 |
| legI_cp\r523_c32_navhook_cp.vmf | 16 | 12 | 28 | 23 |
| legJ_mat\r523_c32_mat.vmf | 16 | 12 | 28 | 23 |

全量合计：pallet 700 行实体记录、func_playerclip 575 行实体记录（含 tE_all 重复份）。各标准文件实体 id 集合相同（快照下逐文件比对 SAME）。

### 3.2 代表文件 r523_chain6.vmf 完整清单

绝对路径：`D:\L4D2_Work\_r523\_build\r523_chain6.vmf`

pallet 实体（28 个，全部 classname=prop_physics，targetname=street_furniture）：

| entity id | classname | model | origin | targetname | VMF 行 |
|---|---|---|---|---|---|
| 12322 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 2655.42 -466.75 -255.5 | street_furniture | L140342 |
| 12323 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 2632.4 -444.52 -255.5 | street_furniture | L140361 |
| 12334 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -1041.83 2601.64 2514.82 | street_furniture | L140570 |
| 12335 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -1042.95 2569.66 2514.82 | street_furniture | L140589 |
| 12350 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 2597.77 287.93 846.47 | street_furniture | L140874 |
| 12351 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 2582.87 318.49 846.47 | street_furniture | L140893 |
| 12352 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | 1776.11 207.08 -255.5 | street_furniture | L140912 |
| 12353 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | 1761.2 237.64 951.53 | street_furniture | L140931 |
| 12364 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 1279 1234.01 -255.5 | street_furniture | L141140 |
| 12365 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 1264.1 1264.57 -255.5 | street_furniture | L141159 |
| 12366 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | 1976.4 1571.6 1406.54 | street_furniture | L141178 |
| 12367 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | 1961.49 1602.16 1410.54 | street_furniture | L141197 |
| 12382 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 905.94 2472.12 2008.05 | street_furniture | L141482 |
| 12383 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | 871.99 2473.9 2008.05 | street_furniture | L141501 |
| 12384 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | 564.23 1716.27 2138.99 | street_furniture | L141520 |
| 12385 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | 530.27 1718.05 2138.99 | street_furniture | L141539 |
| 12400 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -618.68 1786.59 2510.05 | street_furniture | L141824 |
| 12401 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -652.63 1788.37 2512.33 | street_furniture | L141843 |
| 12402 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | -572.7 2560.03 2510.05 | street_furniture | L141862 |
| 12403 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | -606.65 2561.81 2510.05 | street_furniture | L141881 |
| 12418 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -1541.17 1587.62 2513.99 | street_furniture | L142166 |
| 12419 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -1557.65 1557.89 2508.66 | street_furniture | L142185 |
| 12420 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | -1466.95 1187 2487.5 | street_furniture | L142204 |
| 12421 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | -1483.43 1157.26 2487.5 | street_furniture | L142223 |
| 12436 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -2301.24 207.4 2340.23 | street_furniture | L142508 |
| 12437 | prop_physics | `models/props_de_prodigy/wood_pallet_01.mdl` | -2317.72 177.66 2334.07 | street_furniture | L142527 |
| 12438 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | -2227.02 -193.23 2320.89 | street_furniture | L142546 |
| 12439 | prop_physics | `models/props_de_prodigy/wood_pallet_debris_01.mdl` | -2243.51 -222.97 2329.5 | street_furniture | L142565 |

func_playerclip 实体（23 个，无 origin/targetname，每个 6 面，面材质均为 TOOLS/TOOLSPLAYERCLIP）：

| entity id | classname | 面数 | 面材质 | VMF 行 |
|---|---|---|---|---|
| 12624 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L145768 |
| 12632 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L145856 |
| 12640 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L145944 |
| 12648 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146032 |
| 12656 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146120 |
| 12664 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146208 |
| 12672 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146296 |
| 12680 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146384 |
| 12688 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146472 |
| 12696 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146560 |
| 12704 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146648 |
| 12712 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146736 |
| 12720 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146824 |
| 12728 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L146912 |
| 12736 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147000 |
| 12744 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147088 |
| 12752 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147176 |
| 12760 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147264 |
| 12768 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147352 |
| 12776 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147440 |
| 12784 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147528 |
| 12792 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147616 |
| 12800 | func_playerclip | 6 | TOOLS/TOOLSPLAYERCLIP | L147704 |

### 3.3 关于日志 entity 340/341 的核对结论

在全部已扫描 VMF 中，**不存在 id=340/341/342/343/344 的实体**（VMF id 段为 12322–12439、12624–12800）。日志里的 `entity 340` 等是客户端 `C_PhysPropClientside` 生成实体的运行时序号，会随加载顺序漂移，不能与 VMF `"id"` 对齐。定位以 model 路径 + origin 为准：例如日志 L861 `prop_physics at -2244 -223 2330` 对应 chain6 id=12439（origin -2243.51 -222.97 2329.5），位置吻合。

---

## 四、候选模型 VPK 目录树核对

核对根：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir`（VPK 松散目录树）。

错误路径（VMF 当前写法）→ 正确路径（松散树实证存在，含 .mdl/.phy/.vvd/.dx90.vtx 全套）：

| VMF 中的错误路径 | VPK 树中实证存在的正确路径 |
|---|---|
| `models/props_de_prodigy/wood_pallet_01.mdl` | `models/props/de_prodigy/wood_pallet_01.mdl`（注意 props 与 de_prodigy 之间多一级目录） |
| `models/props_de_prodigy/wood_pallet_debris_01.mdl` | `models/props/de_prodigy/wood_pallet_debris_01.mdl` |

备用官方托盘（正确路径缺失时回退，松散树实证存在全套文件）：`models/props_junk/wood_pallet001a.mdl`。

NOT_VERIFIABLE：`scripts/propdata.txt` 的真实内容封在 pak01_*.vpk 包内，松散树里的 propdata.txt 是 HUD 布局资源，无法据此核对这两个模型是否登记 propdata；以运行时日志 "no propdata ... DELETED" 为准。因此 replace 只修路径，prop_physics 仍可能被引擎删；脚本另提供 `--to-static` 把 prop_physics 一并改为 prop_static，或直接用 remove 模式。

---

## 五、补丁脚本（dry-run 已跑通）

交付目录：`D:\L4D2_Work\_r525\lineC\`

- `r525_asset_fix.py`：wood_pallet 系，`--mode replace / remove / keep`；replace 前逐个在 VPK 松散树核对候选存在；`--to-static` 可选转 prop_static。
- `r525_playerclip_fix.py`：func_playerclip，`--mode rename / remove / keep`；rename 目标类先过 FGD 实证，非法类直接退出码 2。

共同安全设计：默认 dry-run；`--apply` 才写盘；写盘 UTF-8 无 BOM、保留 CRLF；写盘前后做整文件花括号配平自检，块级删除前校验被删块自身配平；打印改动实体 id 清单与前后计数。

### 5.1 dry-run 输出摘录（默认 11 个 r523_*.vmf）

A 脚本 replace 开头（完整日志见 `dryrun_A_replace.txt`）：

```
扫描文件数=11  模式=replace  DRY-RUN 不写盘
VPK 核对目录=D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir

### r523_ch4samp.vmf  (D:\L4D2_Work\_r523\_build\r523_ch4samp.vmf)
  模式=replace  BOM=无  括号 15723/15723 -> 15723/15723  配平=True
  错误模型串出现次数 28 -> 0；命中实体 28 个
  --- 将改动的实体清单 ---
    id=12322   class=prop_physics   origin='2655.42 -466.75 -255.5' tgt='street_furniture'
        old: models/props_de_prodigy/wood_pallet_01.mdl
        new: models/props/de_prodigy/wood_pallet_01.mdl  VPK核对=...\pak01_dir\models\props\de_prodigy\wood_pallet_01.mdl
```

汇总：

```
A replace：命中实体 308；改写后错误串 0；警告/错误 0；DRY-RUN 未写盘
A remove ：命中实体 308；改写后错误串 0；警告/错误 0；DRY-RUN 未写盘
B rename ：命中实体 253；改写后 func_playerclip 串 0；警告/错误 0；DRY-RUN 未写盘
B remove ：命中实体 253；改写后 func_playerclip 串 0；警告/错误 0；DRY-RUN 未写盘
A keep   ：命中实体 308；改写后错误串 308（只报告）；警告/错误 0
```

B 脚本 FGD 实证行：

```
FGD 实证通过：'func_brush' 声明于 D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd 第 1428 行
```

负例（rename 到非法类被拒，退出码 2）：

```
FGD 实证失败：类 'func_playerclip' 在 left4dead2.fgd; base.fgd 中均未声明，拒绝 rename。
```

### 5.2 --apply 副本自检（在 _selftest 副本上验证，原始 VMF 未动）

| 副本 | 模式 | BOM | 括号配平 | 旧串残留 | 结果 |
|---|---|---|---|---|---|
| A_replace.vmf | replace | 无 | 15753/15753 平 | props_de_prodigy 0；新路径 28 处 | 通过 |
| A_remove.vmf | remove | 无 | 15697/15697 平（删 28 块减 56 括号） | props_de_prodigy 0 | 通过 |
| B_rename.vmf | rename | 无 | 15753/15753 平 | func_playerclip 0；func_brush 23 处 | 通过 |

原始 `r523_chain6.vmf` 复核：错误串仍为 28 / 23，未被改动。

---

## 六、编译后 console 清零判据

以修复后全新一次编译+启动的 console 日志为准（旧日志含多轮加载重复计数，不可直接对比）：

| 错误串 | 旧日志行数 | 目标 | 理由 |
|---|---|---|---|
| `func_playerclip`（含 unknown entity type + Can't init 成对） | 1748（874+874） | **0** | rename 把类名改成 FGD 合法类，或整块删除，日志不再出现该类名，无残留来源。 |
| `PhysModelParseSolid failed for entity` | 1160 | **0** | 该报错来自失败 prop_physics 的客户端物理初始化；pallet 实体 remove 或转 prop_static 后不再走 C_PhysPropClientside 物理解析。仅修路径而保留 prop_physics 时可能残留，故必须配合 remove/--to-static。 |
| `wood_pallet`（Failed to load + DELETED） | 1104（40+1064） | **0**（验收下限 ≤10） | 路径修正后 Failed-to-load 归零；DELETED 来自无 propdata 的 prop_physics，配合 remove/--to-static 后归零。保留 ≤10 仅作安全余量：防止其他合法 wood_pallet 资产（如 props_junk 托盘）或多轮加载回显被误计；主目标仍为 0。 |

说明：未采用 ≤10 作为 wood_pallet 主目标，是因为当前 VMF 内除这两个错误路径外没有任何合法 wood_pallet 引用，证据支持归零；≤10 只是验收容错地板。

---

## 七、NOT_FOUND / 未决项

1. propdata 登记情况：松散树无法核对（真实 propdata 在 VPK 包内），NOT_VERIFIABLE，以运行时日志为准。
2. 日志 entity 340–344 与 VMF id 无对应关系，已按 model 路径+origin 定位，不做 id 猜测。
3. `camera`（38 行）、`func_checkpoint`（1 对）未知实体不属于本线，未处理，留其他线核查。
4. `tE_all.vmf` 为重复合并版（56/46），`r525_dim.vmf`、`t*.vmf`、leg 目录 VMF 不在默认 glob，需 `--dir`/`--files` 显式纳入。

## 附：交付物清单

- 本报告：`D:\L4D2_Work\repo_heavy\reports\r525_lineC_assets.md`
- 脚本：`D:\L4D2_Work\_r525\lineC\r525_asset_fix.py`、`r525_playerclip_fix.py`
- 全量实体清单 CSV：`inventory_pallet.csv`（700 行）、`inventory_playerclip.csv`（575 行），每行含 VMF 绝对路径、行号、entity id、classname、model/origin。
- dry-run 完整日志：`dryrun_A_keep.txt`、`dryrun_A_replace.txt`、`dryrun_A_remove.txt`、`dryrun_B_rename.txt`、`dryrun_B_remove.txt`。
- `_selftest\`：--apply 副本自检产物，可留作复核，可弃。
