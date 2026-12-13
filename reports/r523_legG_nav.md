# r523 legG：15 图 NAV 缺口复核与 relief 未启用定位、补 NAV 排队方案

> 性质：只读核查。未启动 left4dead2、未跑 vbsp/vvis/vrad/navgen、未改任何正式代码、未建定时任务。
> 交付物：
> - `D:\L4D2_Work\_r523\legG_nav\r523_nav_inventory_15.csv`（实测清单）
> - `D:\L4D2_Work\_r523\legG_nav\r523_nav_queue.json`（排队方案）
> - `D:\L4D2_Work\_r523\legG_nav\r523_relief_patch.md`（relief 两草案）
> - `D:\L4D2_Work\_r523\legG_nav\tool\r523_nav_inventory.py`（清点脚本，可复跑）

## 一、NAV 清单复核（脚本实测，不抄旧报告）

### 1.1 方法与命令
扫描五个根：P0 引擎 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps`、P1 `D:\L4D2_Work\_r517`、P2 `D:\L4D2_Work\repo_heavy`、P3 `D:\L4D2_Work\_r511`、P4 `D:\L4D2_Work\_r516`。

复跑命令：

```
python D:\L4D2_Work\_r523\legG_nav\tool\r523_nav_inventory.py
```

实测输出（stdout 原文）：

```
=== r523 15 图 NAV 清点摘要（脚本实测）===
all15_highrise_c1      BSP=  27273914 NAV=           42B=—   analyzed=    root=P1:active    -> 缺失
all15_highrise_c2      BSP=  30556881 NAV=           42B=—   analyzed=    root=P1:active    -> 缺失
all15_highrise_c3      BSP=  29130705 NAV=           42B=—   analyzed=    root=P1:active    -> 缺失
all15_island_c1        BSP=  15309148 NAV=        42 42B=是   analyzed=0   root=P3:history   -> 空网42B
all15_island_c2        BSP=  16667320 NAV=           42B=—   analyzed=    root=P3:history   -> 缺失
all15_island_c3        BSP=  16729277 NAV=           42B=—   analyzed=    root=P1:active    -> 缺失
all15_maze_c1          BSP=  14679474 NAV=    211567 42B=否   analyzed=1   root=P4:history   -> 可用
all15_maze_c2          BSP=  15614265 NAV=    245277 42B=否   analyzed=1   root=P4:history   -> 可用
all15_maze_c3          BSP=  21286286 NAV=    179668 42B=否   analyzed=1   root=P4:history   -> 可用
all15_metro_c1         BSP=   3161260 NAV=           42B=—   analyzed=    root=P1:active    -> 缺失
all15_metro_c2         BSP=   4482020 NAV=           42B=—   analyzed=    root=P1:active    -> 缺失
all15_metro_c3         BSP=  13261028 NAV=           42B=—   analyzed=    root=P1:active    -> 缺失
all15_wheat_c1         BSP=  11108944 NAV=   1216642 42B=否   analyzed=1   root=P4:history   -> 可用
all15_wheat_c2         BSP=  24031456 NAV=   3689784 42B=否   analyzed=1   root=P4:history   -> 可用
all15_wheat_c3         BSP=  25371488 NAV=   4346886 42B=否   analyzed=1   root=P4:history   -> 可用

汇总：可用 6 / 空网42B 1 / 缺失 8
```

### 1.2 结果表（与 CSV 一致）

| 图名 | BSP 字节 | NAV 字节 | 42B | analyzed | 命中根 | 判定 |
|---|---|---|---|---|---|---|
| all15_highrise_c1 | 27,273,914 | — | — | — | P1:active | 缺失 |
| all15_highrise_c2 | 30,556,881 | — | — | — | P1:active | 缺失 |
| all15_highrise_c3 | 29,130,705 | — | — | — | P1:active | 缺失 |
| all15_island_c1 | 15,309,148 | 42 | 是 | 0 | P3:history | 空网42B |
| all15_island_c2 | 16,667,320 | — | — | — | P3:history | 缺失 |
| all15_island_c3 | 16,729,277 | — | — | — | P1:active | 缺失 |
| all15_maze_c1 | 14,679,474 | 211,567 | 否 | 1 | P4:history | 可用（661 区） |
| all15_maze_c2 | 15,614,265 | 245,277 | 否 | 1 | P4:history | 可用（801 区） |
| all15_maze_c3 | 21,286,286 | 179,668 | 否 | 1 | P4:history | 可用（657 区） |
| all15_metro_c1 | 3,161,260 | — | — | — | P1:active | 缺失 |
| all15_metro_c2 | 4,482,020 | — | — | — | P1:active | 缺失 |
| all15_metro_c3 | 13,261,028 | — | — | — | P1:active | 缺失 |
| all15_wheat_c1 | 11,108,944 | 1,216,642 | 否 | 1 | P4:history | 可用（1640 区） |
| all15_wheat_c2 | 24,031,456 | 3,689,784 | 否 | 1 | P4:history | 可用（3996 区） |
| all15_wheat_c3 | 25,371,488 | 4,346,886 | 否 | 1 | P4:history | 可用（3529 区） |

补充复核：P0 引擎 maps 根与 P2 repo 根对 15 图 bsp/nav 命中均为 0（单独 walk 实测）。可用 6 张 NAV 全部落在 P4 `_r516\navclose2`（maze_c1 在 `_r516\maze_c1\`），analyzed 头字节=1，区数经工程侧 `nav_parser.parse_nav` 复核。

### 1.3 备注行（非 15 图）
今天新增首图变体 `r535_navhook`，不进 15 图判定，实测：

- 引擎根：`D:\SteamLibrary\...\left4dead2\maps\r535_navhook.bsp` 6,099,184B；`r535_navhook.nav` 2,406,039B。
- active 根：`D:\L4D2_Work\_r517\rp5_takeover\r535_navhook.bsp` 4,001,544B（无 nav）。

与 r517 旧报告（6 可用 / 1 空网 / 8 缺失）结论一致；本次新增 BSP 字节、analyzed 头字节、区数与路径级证据。

## 二、relief 未启用定位（行号实测，原文见 patch 文件）

三因叠加（详见 `r523_relief_patch.md`）：

1. **默认关**：`tool\coord2map.mjs` L233 `relief: str(args.relief, "off")`，不传即关。
2. **批量不传参**：`tool\build_type_campaign.ps1` L856–879 组装 argv，`$Common`（L445–449）与 `$TypeArgs`（L452–479）均无 `--relief`（全文件 grep relief 命中 0）。
3. **schema 缺键**：城市侧车 JSON 只存 bounds/route/terrain，无 `relief/seed/shortSideM` 键，离线复算三输入不落盘。

闸门两处：纯计算 L994 `if (opt.relief && opt.relief !== "off")` → `reliefField`；笔刷发射 L9181 同闸门 → `addRelief`（`tool\lib\relief.mjs` L244/L358，档位白名单 L18–19）。种子 L396，未传 `--seed` 时 L996 回退 `hashSeed(bbox)`。

两套最小改动草案（改哪几行、默认值怎么设、BSP/NAV 哈希预期）已写入 `r523_relief_patch.md`，正式代码未动。推荐草案 B（批量脚本显式传参，不改全局默认）。

## 三、15 图补 NAV 排队清单

完整机器可读版：`r523_nav_queue.json`（9 条待办，6 张可用跳过）。

### 3.1 墙钟算法（有实测锚点）
- 公式：`T_chain = WaitSeconds + T_fixed`。
- `T_fixed = 44.6s`：`repo_heavy\reports\navgen_*.json` 561 条成功样本，Δ=finished_at−文件名起始戳，`median(Δ−wait_seconds)=44.6s`（mean 43.3 / p10 38.1 / p90 57.2）。
- WaitSeconds 分档（历史同工具中位数）：wait=160→Δ≈204s（n=409）；wait=220→Δ≈265s（n=12）；wait=260→Δ≈304s（n=5）。
- 引擎侧生成锚点（被盲等窗口吸收，不计加项）：r535 nav_generate 20.9s；裁定31-1 约2960区图 79.9s/147.9s；r513 maze_c1 5.6s。
- 诚实声明：T_chain 是盲等预算+固定开销的脚本墙钟，非实测生成时长；首跑后用新 json finished_at 回标校准。

### 3.2 串行顺序（先小后大，按实测 BSP 字节升序）

| # | 图 | BSP 字节 | 档 | Wait | 预计墙钟 |
|---|---|---|---|---|---|
| 1 | all15_metro_c1 | 3,161,260 | S | 160 | ≈205s |
| 2 | all15_metro_c2 | 4,482,020 | S | 160 | ≈205s |
| 3 | all15_metro_c3 | 13,261,028 | M | 220 | ≈265s |
| 4 | all15_island_c1（42B 覆盖重建） | 15,309,148 | M | 220 | ≈265s |
| 5 | all15_island_c2 | 16,667,320 | M | 220 | ≈265s |
| 6 | all15_island_c3 | 16,729,277 | M | 220 | ≈265s |
| 7 | all15_highrise_c1 | 27,273,914 | L | 260 | ≈305s |
| 8 | all15_highrise_c3 | 29,130,705 | L | 260 | ≈305s |
| 9 | all15_highrise_c2 | 30,556,881 | L | 260 | ≈305s |

合计规划和 ≈2,381s（T_fixed=44.6s 精确值：2×204.6+4×264.6+3×304.6；按取整档和为 2,385s，约 39.7 分钟），不含失败重试与 nav_analyze。每条可复制命令在 JSON `queue[].command` 字段，用现有 `nav_generate_map.ps1` 参数（-Map/-BspPath/-WaitSeconds/-Force）。

### 3.3 零键控 NAV 链（备选路径B）
证据：r535_navhook 实机中 point_servercommand 的 OnTimer 回调跑通 nav_generate（`r523_legE_p0seq.md` §二.4：console.log L3145 “Generation complete! 20.9 seconds elapsed.”、L3149 落盘，NAV=2,406,039B，全日志 0 拒绝），证明无需键盘即可在游戏内发出 nav_generate。
链：`sv_cheats 1 → nav_generate → nav_edit 1 → nav_analyze → nav_save`（注入产物在 `D:\L4D2_Work\_r523\legE_p0seq\`）。
**仍需 nav_analyze 补齐**：本批 psc 链未实机跑过 analyze，nav_edit=1 门控待首跑标定，输出特征待采集，首跑须回写 START/LOADED_AT/NAV_BYTES。

## 四、闸门与未做声明
- 清单全部数字由 `r523_nav_inventory.py` 实测（命令与输出见 §1.1）；relief 行号已贴原文于 patch 文件；墙钟均带锚点算法，无拍脑袋时间。
- 未启游戏、未杀进程（当前实例在跑，严禁 kill）、未跑编译/navgen、未改正式代码、未建定时任务。
- 待办：生产窗口执行前复核各源 BSP 几何版本；relief 草案待主代理裁定；首跑后回标墙钟公式与 analyze 门控。
