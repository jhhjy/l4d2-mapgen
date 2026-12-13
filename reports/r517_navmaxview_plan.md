# R517 nav_max_view_distance 对照实验计划（裁定 26，排队中）

## 状态栏
**排队中 · 等首图收口**（不许现在跑；首图收口之后、不插队，排在 15 图放量之前）。

## 实验对象
- 探针 BSP：`D:\L4D2_Work\_r517\terrain\r517_takeover_a.bsp`（5,576,136 B），seed 701。
- 固定条件：同一张探针 BSP、同一 seed、其余生成参数不动，只改 nav_max_view_distance 一个变量。
- 三档：6000（默认）/ 4000 / 2000；每档跑两遍 navgen（pass1 / pass2）。

## 三档命令模板（navgen，固定开关 -Map / -BspPath / -WaitSeconds / -Force；调参开关以 navgen 帮助为准）
- 6000：`navgen -Map <map> -BspPath <probe.bsp> -WaitSeconds 0 -Force`（6000 为默认，不显式传）
- 4000：同模板，追加 nav_max_view_distance=4000
- 2000：同模板，追加 nav_max_view_distance=2000

## 产物命名（全部落盘）
- JSON：`reports\navgen_navmaxview_<6000|4000|2000>_pass1.json` / `_pass2.json`
- NAV：另存 `D:\L4D2_Work\_r517\probe_navmaxview\<档位>.nav`
- 三档原始 JSON 全留；参数、命令、输出 JSON 不许只在会话里说。

## 结果记录表
| 档位 | NAV 字节 | 区数 | 主连通% | navgen 秒 | 与 6000 档连通差（点） |
| --- | --- | --- | --- | --- | --- |
| 6000（默认） |  |  |  |  | — |
| 4000 |  |  |  |  |  |
| 2000 |  |  |  |  |  |

## 判定规则（照抄裁定 26）
- 2000 档 NAV 体积显著下降且主连通变化 <1 点 → 采纳进生成器默认参数；
- 连通随参数变化 >2 点 → 判「该参数影响拓扑、不可用于批量」，记录后放弃；
- 三档原始 JSON 全留。
- 书里经验值一律不进判据（只作同类问题参考，不写硬门）。
