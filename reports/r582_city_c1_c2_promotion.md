# R582 — city 黄昏紫雾霓虹推广到 city_c1 / city_c2 + 刷数预算修复 + 机位 z 偏移纠偏

## 1. 背景与结论

R580/R581 已在 city_c3 完成霓虹灯管/灯箱/灯带与黄昏紫雾夜景全链验收（HEAD `b42b1b8`）。本轮把同一套参数推广到 city_c1 / city_c2，并解决两个卡点：

1. **c1 超出引擎 MAX_MAP_BRUSHES=8192**：R581 代码下 c1 生成 8324 刷（超 132），vbsp 6 次重试均 0xC0000005 未产出 BSP。根因是城市线合成楼数量随种子变化（c1 30 栋 / c2 25 栋 / c3 26 栋），每栋 33 个 detail 刷（入口踏步 12 + 女儿墙/角柱/勒脚/店招/竖向分格带 21）。
2. **机位 z 误加 +96 导致 c1 首轮暗片**：三张图 `cityTower.groundZ` 实测均为 483（c3 并非 387），c1/c2 计划把全部 origin.z +96 后，F8 机位穿进天花，出现 down 向下 mean=24.70 暗片（gate shot.too_dark NOT_MET，质量分 92.5）。已改为与 c3 同坐标并全量重拍。

最终结果：city_c1 / city_c2 均为 **门禁 100/100（23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO）**、**city 探针 16/16 PASS**、**54/54 实拍 0 判废**；c1/c2 新 BSP 已归档并作为游戏 `sgmb_city_c1.bsp` / `sgmb_city_c2.bsp`，R581 的 `sgmb_city_c3.bsp` 未动。

## 2. 代码改动（全中文注释）

- `tool/coord2map.mjs`（城市线合成楼细节）：**移除城市线合成楼 8 根中面竖向分格带**（每面 2 根 × 4 面），非城市主题保持原逻辑不变。保留真透明玻璃幕墙、四角通高铝柱、女儿墙压顶、勒脚踢脚、店招、双坡金属屋面与入口三级踏步。
  - c1：8324 → **8084 刷 / 48232 面**（-240，距 8192 上限余 108）；
  - c2：8006 → **7806 刷 / 46564 面**（-200，余 386）；
  - 注：c3 已验收 R581 仍是带竖带的全细节版（8172 刷）；用当前生成器重跑 c3 同种子会得到约 7964 刷的紧凑版，仅少相同竖带，其余逻辑等价。后续若要三图重新统一再补一次 c3 全链即可。
- `tool/r511_make_navharness.ps1`：外露 `-VbspRetries` 参数并传给 `build_stage_compile.ps1`（默认仍 3；本轮夹具传 6，匹配本机 vbsp 偶发崩溃重试预算）。
- `tool/r575_contact_sheet.py`：文件名 dim 段正则由 `([^_]+)` 放宽为 `(.+?)`，支持 `R582_c1` 这类含下划线的 dim，联络表可正常生成。

## 3. 生成命令（c1/c2 同参，仅 seed/name/out 不同）

```powershell
node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 2001 --name city_c1 --no-osm `
  --out D:\L4D2_Work\_r581_c1\gen_r582 --no-compile --terrain proc --flat-ground --curbs --crosswalks `
  --fog-end 7100 --fog-start 2130 --time-of-day dusk --weather clear --fog-color "92 70 146"
# c2: --seed 2002 --name city_c2 --out D:\L4D2_Work\_r581_c2\gen_r582
```

- 天空盒/天气/雾：与 R581 c3 同源参数；`sky_l4d_c4m1_hdr`、dusk/clear、雾 `92 70 146 · 2130~7100 · 密度0.85`。
- 编译：`tool\build_stage_compile.ps1 -Vmf ...\gen_r582\city_cN.vmf -VbspRetries 6 -LogDir ...\gen_r582\stage_logs`
  - c1：vbsp 7.20s（第 6 次成功）、vvis 18.84s（numportals 13436）、vrad `-both` 286.07s，合计 312.11s，BSP **43,337,172 B**；vrad Warning0/Error0/parallel0。
  - c2：vbsp 7.88s（第 6 次成功）、vvis 12.21s（numportals 11316）、vrad `-both` 250.49s，合计 270.58s，BSP **40,496,092 B**；vrad Warning0/Error0/parallel0。

## 4. NAV 生成与连通

用 `r511_make_navharness.ps1 -VbspRetries 6` 生成并编译夹具（c1 43,337,416 B / c2 40,496,336 B），以 `r511_navharness_run.ps1 -KeepLoose -WaitSeconds 280` 触发引擎 `nav_generate`，再把松散 `.nav` 拷入 `gen_r582/navgen`、归档并移走游戏目录松散 `city_cN.bsp/.nav`，最后用 `r512_nav_patch_bspsize.mjs` 按正式 BSP 重量补丁：

| 图 | gen.nav 字节 | 生成耗时 | patched nav 字节 | areas | comps | main | outside_main |
|---|---:|---:|---:|---:|---:|---:|---:|
| city_c1 | 16,524,795 | 84.4 s | 16,524,795 | 8726 | 96 | 97.08% | 255 |
| city_c2 | 15,875,393 | 80.5 s | 15,875,393 | 8591 | 94 | 97.07% | 252 |

r494 严口径 `comps > 8` 仍判 FAIL（与 c3 98/97.01% 同类的历史已知非阻塞条；门禁口径 `nav.main_ratio>=0.95` PASS）。`nav_stats.json` 由 `nav_gate.json` 首条结果直出（旧 `_r526\navtool\navtool.py` 已随目录迁移不可用）。

## 5. 门禁 / 探针 / 实拍汇总

| 项目 | city_c1 | city_c2 |
|---|---|---|
| gate QUALITY_SCORE | **100 / 100** | **100 / 100** |
| gate counts | PASS 23 / NOT_MET 0 / UNKNOWN 0 / MISMATCH 0 / INFO 1 | 同左 |
| mat.dominant / top3 / distinct | 12.95% / 38.19% / 52 | 13.88% / 39.65% / 52 |
| corridor.repeat_adjacent / max_group | 17.74% / 0.18% | 18.08% / 0.27% |
| roof.flat_ratio | 0.00%（0 张可走面 / 90,015,823 u²） | 0.00%（0 张 / 79,587,940 u²） |
| 门净宽 / 3 门 | 56.0u PASS | 56.0u PASS |
| light.vrad_parallel_warns | 0 | 0 |
| brush_luma 零占比 / 面均亮 | 12.4% / 128.5 / 16540 面 | 12.4% / 128.0 / 15087 面 |
| solids / faces / dupPlanes | 8084 / 48232 / 0 | 7806 / 46564 / 0 |
| shots overexp worst / mean | 9.16% / 105.81 | 12.06% / 107.28 |
| shots too_dark | 0/54，最暗 mean 69.04 | 0/54，最暗 mean 68.97 |
| determinism.golden | match=3 mismatch=0 | match=3 mismatch=0 |
| city 探针 | **PASS 16/16**（UNKNOWN0/FAIL0） | **PASS 16/16**（UNKNOWN0/FAIL0） |
| P10b 主分量 F1–F8 area | 46/20/21/38/11/41/18/20 | 45/20/21/38/11/41/18/20 |
| 实拍张数（key54） | 54/54 ok，判废 0 | 54/54 ok，判废 0 |

- 实拍统一用纠偏后的 `plan_c{1,2}_key54_r582.json`（9 站 × 6 向，z 与 R581 c3 完全一致，三图 groundZ=483；仅 dim/pvc 改为 `R582_c1` / `R582_c2`）。
- c1 首轮 `z+96` 的错位实拍已整体归档在 `D:\L4D2_Work\_r581_c1\{shots,preview,verify_key54}_badz96`（未进最终证据）；纠偏后重拍 54 张并重跑 gate/probe 达 100/16-16。

## 6. 目视判读（联络表 640px 3×2，已逐张读取）

- c1 / c2 `s1_front`、`s2_entry_close`：城市中心/夜市/24H 便利店/霓虹酒店/电玩城灯箱均正读，雨棚包边与门柱霓虹、F1 通高玻璃橱窗、玻璃塔楼反射与暮色紫雾天空均在；正面可透过玻璃看到室内楼层与接待背景墙。
- `s3_west_sign`、`s4_east_sign`：NEON HOTEL / ARCADE 灯箱正读，沿街玻璃幕墙、灯带踢脚、暮色蓝紫幕墙楼群可见；侧向远处边界仍有雾色地平线，但属于地图边界外视角。
- `s5_east_aerial`：蓝紫玻璃幕墙塔楼天际线、退台塔冠、双坡金属屋面与街道网格完整，c1（30 栋合成楼）与 c2（25 栋）均具备城市中心体量。
- `s6_lobby`、`s7_f5_rest`、`s8_f7_at`、`s9_f8_obs`：F1 暖色大堂+玻璃反光，F5 餐厅暮色窗景+吧台青线，F7 天花青/品红灯槽与木饰面，F8 观景层青色灯槽+真透明落地窗+水磨石地面均正常曝光，无暗片/过曝超线。
- 联络表位置：`D:\L4D2_Work\_r581_c1\preview\key54\s1_front.jpg … s9_f8_obs.jpg`（c2 同名位于 `_r581_c2\preview\key54\`）。

## 7. 证据路径

- c1：`D:\L4D2_Work\_r581_c1\gen_r582\`（`city_c1.vmf/.bsp`、`stage_logs\`、`navgen\city_c1.gen.nav`、`patched\city_c1.nav`）、`nav_gate.json`、`nav_stats.json`、`nav_polys.json`、`gate_r582.json`、`city_probe_r582.json/.md`、`shots\key54\`（54 图+`run_wide.json`）、`preview\key54\`（9 张联络表）、`logs\`。
- c2：`D:\L4D2_Work\_r581_c2\` 同名结构（`gen_r582\`、`gate_r582.json`、`city_probe_r582.json/.md`、`shots\key54\`、`preview\key54\`）。
- 通用脚本：`D:\L4D2_Work\_r581_c1\make_plans_r582.py`、`run_r582_shoot.ps1`、`run_r582_gate_probe.ps1`。
- 游戏目录现状：`left4dead2\maps\sgmb_city_c1.bsp` 43,337,172 B、`sgmb_city_c2.bsp` 40,496,092 B、`sgmb_city_c3.bsp` 46,479,864 B（均为最终版，R582 恢复校验 `match=True`）；无松散 `city_c1/city_c2` 文件，无 `left4dead2` 进程残留，addons 已全部还原（9 个）。

## 8. 复现要点与残留

```powershell
# 1) 生成（以 c1 为例，c2 改 seed/name/out）
node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 2001 --name city_c1 --no-osm `
  --out D:\L4D2_Work\_r581_c1\gen_r582 --no-compile --terrain proc --flat-ground --curbs --crosswalks `
  --fog-end 7100 --fog-start 2130 --time-of-day dusk --weather clear --fog-color "92 70 146"
# 2) 编译
tool\build_stage_compile.ps1 -Vmf ...\gen_r582\city_c1.vmf -VbspRetries 6 -LogDir ...\gen_r582\stage_logs
# 3) NAV：r511_make_navharness.ps1 -VbspRetries 6 → r511_navharness_run.ps1 -KeepLoose → 拷贝 gen.nav
#    → r512_nav_patch_bspsize.mjs --nav gen.nav --bsp final.bsp --out patched\city_c1.nav
# 4) 实拍：make_plans_r582.py → run_r582_shoot.ps1 -Plan plan_c1_key54_r582.json -Prefix R582b
# 5) 门禁探针：run_r582_gate_probe.ps1 -Tag c1 -Map city_c1
```

- 历史残留（未清理，留档）：`_r581_c1\shots\smoke12`、`_r581_c1\shots\key54_badz96`、`_r581_c1\preview\smoke12`、`_r581_c1\preview\key54_badz96` 及对应 verify 目录；c2 中间目录只有 `gen_r582` 与最终证据。重拍前旧错位目录均为 Move-Item 归档，未做永久删除。
- c3 R581 的 `shots\key54` 仍为 c3 最终 54 张；本轮未改 c3 产物，未 push GitHub（仅本地提交）。