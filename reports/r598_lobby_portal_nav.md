# R598：修复首层入口封堵导致的塔内 NAV 断流，并同步 city_c2 / city_c3 夜景与入口

## 1. 根因与修改

R571i 的大堂精装把南入口封死：胡桃木接待背景墙横跨 x[-220,220]，接待台台面横梁高 z72–76u 又正好卡在入口中轴，导致引擎 NAV 洪水只能到达塔基外侧，塔内 F1–F8 与天台全部脱离主分量（R597 探针 P10b / X3 FAIL）。

修改文件：`tool/lib/city_tower.mjs`（lobby 分支）。

- 背景墙改为中央门洞：门洞半宽 `gateHalf=96`（净宽 192u），门楣底标高 120u（净高 120u）；左右翼墙 x[-220,-96] / x[96,220]。
- 拉丝钢标识板从门洞中轴移到左翼墙面 x[-200,-116] z28–108；铝条收边改到门洞两侧 x=±102、±216。
- 接待台整体移到门洞东侧 x[300,620]、y[-704,-640]，台面顶 z42–46u（约 1.1m），两条 16u 钢腿落地；入口中轴 x±96 零遮挡。
- 所有新增件仍为 func_detail，不改 world 墙体/楼板/外门洞。

## 2. 三图全链结果

| 指标 | city_c1 | city_c2 | city_c3 |
|---|---:|---:|---:|
| VMF 字节 | 14,065,127 | 13,854,625 | 13,963,626 |
| solids / faces | 8014 / 47,812 | 7898 / 47,116 | 7965 / 47,518 |
| BSP 字节 | 40,266,072 | 40,104,096 | 40,632,464 |
| NAV 字节 | 18,824,268 | 19,164,196 | 19,586,988 |
| NAV areas | 9053 | 9270 | 9335 |
| components | 95 | 95 | 100 |
| 主连通率（gate 口径） | 97.61% | 97.63% | 97.49% |
| outside_main | 216 | 220 | 234 |
| gate PASS / NOT_MET / UNKNOWN | 22 / 1 / 0 | 22 / 1 / 0 | 22 / 1 / 0 |
| QUALITY_SCORE | 100 | 100 | 100 |
| 探针 PASS | 15/16 | 15/16 | 15/16 |
| P10b 主分量 F1–F8 area | 127/231/82/164/112/150/104/138 | 130/231/82/164/112/150/104/130 | 134/231/84/164/112/150/104/134 |
| X3 主分量楼层覆盖 | 9/9 | 9/9 | 9/9 |
| 54 机位实拍判废 | 0/54 | 0/54 | 0/54 |
| 实拍最暗（gate） | 40.63 | 40.67 | 40.07 |
| 最坏过曝（gate） | 1.63% | 0.49% | 1.76% |

三图共用同一份 R590–R598 生成器源码：c1 seed 2001，c2 seed 2002，c3 seed 3004，center 22.817,108.3665，radius 120，夜景参数 `--time-of-day night --weather clear --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88`。

### 2.1 唯一 NOT_MET 与探针唯一 FAIL

- gate 唯一 NOT_MET 仍是历史 `fog.end>=0.55*短边`：fogend 7,271u / 短边 14,926u = 0.487，三图一致；本轮未改判据。
- 探针唯一 FAIL 为 P10（要求 gate not_met=0），根因同上；NAV 主连通率三图均 ≥95%，P10b 与 X3 已全部 PASS。
- r494 严格门仍对 components>8 报 FAIL（95/95/100），主连通率达标在 gate `nav.main_ratio>=0.95` 判定。

## 3. 入口修复目检

- c1 快速目检（`_r598_c1/preview/peek2/s1_portal_out.jpg`、`peek/view_portal_out.jpg`）确认南入口中央门洞已通透，门外可透过门洞看到大堂内部及另一侧玻璃幕墙与城市灯光。
- 三图正式 `shots/key54` 的 `lobby` 六向接触表 `preview/key54/s8_lobby.jpg` 均可见：大堂内面向南入口时，门洞居中通透，透过门洞可见广场、车辆与街道；左右木饰面翼墙和门楣完整。
- 快速 2 站拍摄存在“第二站不切机位、两图同景”的问题（正式 54 站无此现象），故快速目检仅作为入口通透性的辅助证据，验收以正式 54 机位为准。

### 3.1 c2 / c3 机位重建说明

R598 重新生成后实测 c2/c3 塔心在 (-1200,1200)，与 c1 一致；旧的 c2/c3 54 机位计划（塔心 -3404.4,-3370）已失效。本轮按 c1 已验收的 9 站×6 向机位重建了 c2/c3 计划（`_r598_c2/plan_city_c2_key54_r598.json`、`_r598_c3/plan_city_c3_key54_r598.json`），54 张实拍全部 ok。

## 4. 证据路径

- c1：`D:\L4D2_Work\_r598_c1\gate_r598.json`、`city_probe_r598.json`、`nav_gate.json`、`nav_stats.json`、`nav_polys.json`、`shots\key54\`（54 张）、`preview\key54\s1…s9`。
- c2：`D:\L4D2_Work\_r598_c2\gate_r598_c2.json`、`city_probe_r598_c2.json`、`nav_gate.json`、`nav_stats.json`、`nav_polys.json`、`shots\key54\`、`preview\key54\s1…s9`。
- c3：`D:\L4D2_Work\_r598_c3\gate_r598_c3.json`、`city_probe_r598_c3.json`、`nav_gate.json`、`nav_stats.json`、`nav_polys.json`、`shots\key54\`、`preview\key54\s1…s9`。
- 编译日志：各目录 `gen\stage_logs\`（vbsp 第 6 次成功、vvis、vrad -both）；NAV：`gen\navgen\*.gen.nav` 与 `gen\patched\*.nav`。

## 5. 遗留与下一轮（R599 候选）

- 历史遗留：fog 下限 NOT_MET 0.487；P11 电梯 12 张沿用 `_r580_c3\shots\elev12` 归档，本轮未重拍；电梯实际乘坐仍未游戏内验证；旧 addons VPK 材质覆盖风险未清；216 全量实拍未做。
- 本轮目检新发现：塔楼南广场存在不合适的滨水道具 `models/props_urban/boat002.mdl`（c1 实体位于世界坐标约 (-1063,202,484)，来自街景道具池 `MATERIAL_POOLS.urban`），且入口外有一块过曝的发白折叠告示牌；R599 优先清理城市街景池中的 boat/buoy 类道具并处理白牌过曝。
- 仍仅本地提交，不 push GitHub。