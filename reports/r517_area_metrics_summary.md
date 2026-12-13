# r517 区面积基线测量汇总（离线，单一产出脚本）

## 口径声明（矩形口径）
本报告全部数字为**矩形口径**：单区 = nw/se 轴对齐包围盒矩形投影 |dx|·|dy|（u²，nav_parser 无多边形角点），非鞋钉多边形/三角化可走面面积；1u=0.0254m，1u²=0.00064516m²；总可走面积=各区 m² 直接求和（相邻区可能重叠，为上界，不去重）；B/m² = NAV 文件字节数 ÷ 总可走面积 m²；百分位线性插值。
产出脚本（唯一）：`tool\r517_area_metrics.py`（绝对路径：C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r517_area_metrics.py）；数据源：`reports\r517_area_metrics_ours.csv` / `reports\r517_area_metrics_official.csv`。
判据源：`reports\r517_criteria.json`（区面积节），本脚本不写死任何阈值。

## 作废与挂起
- 历史给定四套数（官方 P50、我们 P50、最粗、双方 B/m²）**一律作废**，禁止作为判据或对照基准；作废清单与原因以 `r517_criteria.json` 区面积.作废数字 / 作废原因 为准，本报告不复述、不引用。
- 原目标「每区面积 P50 ≤3 m²」**挂起·不作判据**，待口径统一后另行裁定。

## 我们（_r517，正式纳入 40 图，矩形口径）
- 全部区合并池：区数 110419，P25 0.403 / P50 0.806 / P75 3.226 / 均值 12.843 / 最大 1008.062 m²
- 各图 P50 的中位：0.806 m²；各图均值的中位：13.109 m²
- 分组 B/m²（全部区，总 119369512B / 1418145.68m²）：84.17；主连通块口径：87.15

## 官方（战役图，纳入 23 图，矩形口径）
- 全部区合并池：区数 116390，P25 0.484 / P50 1.21 / P75 3.226 / 均值 4.135 / 最大 635.079 m²
- 各图 P50 的中位：1.21 m²；各图均值的中位：4.03 m²
- 分组 B/m²（全部区，总 145392822B / 481253.95m²）：302.11；主连通块口径：317.71

## 口径说明
以上数字均由 nav_parser 的 nw/se 包围盒（矩形口径）推出；与腿 6 来源口径（按区数/按面积/分母）未对齐，腿 6 CSV 及口径定义本侧未拿到，无法逐条列差异；拿到后按同口径重算，不反推、不改算法去凑数。

## 排除清单（我们 _r517）
- D:\L4D2_Work\_r517\control\r517navtest.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest2.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest3.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest4.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest5.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest6.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest7.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest8.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\r517navtest9.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\relief_control.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\relief_diag2.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\relief_diag3.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\relief_diag4.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\relief_diag6.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\relief_diag7.nav（control 探针目录）
- D:\L4D2_Work\_r517\control\relief_diag8.nav（control 探针目录）
- D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.nav（仅 42B，空/探针）

## 排除清单（官方 20261210-2214）
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r480b_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r480b_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r480c_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r489d_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r489d_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r489d_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r490e_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r490e_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r490e_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491c_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491c_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491c_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491d_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491e_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491f_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491f_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r491f_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r493_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r493_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r494_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r496_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r497_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r498_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_wheat_r425w_c2_holes.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_wheat_r425w_c2_r456walk.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_wheat_r425w_c2_r457exit.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\all15_wheat_r425w_c2_r458walk.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\chengdu_min.nav（按要求排除）
- D:\L4D2_Work\loose_archive\20261210-2214\citytest.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\curling_stadium.nav（按要求排除）
- D:\L4D2_Work\loose_archive\20261210-2214\elevator_test4.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\island_beauty9_20261124.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\island_beauty_20261124.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\island_c1_nav.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\island_c2_nav.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\island_c3_nav.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\island_c3_nogen_gen.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_alone.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_ascent.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_ascent_navtest.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_deck_view.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_clean.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_clean2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_ground.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_deck.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_decktele.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_ground.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_ground_support.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_navgen.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_northwalk.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_stairfoot.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_telewalk.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_telewalk2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_under.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_walk.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_walk2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_shape_walk3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_test.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_v_nomvc.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\maze_route_zig2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\navtest.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r327t_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r327t_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r327t_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r330t_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r330t_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r330t_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r331w_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r331w_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r331w_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r332m_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r332m_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r332m_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r333h_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r333h_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r333h_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r334mt_c1.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r334mt_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r334mt_c3.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r440_scale_nokeys.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r440_scale_probe.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\r452_padprobe_c2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\skyscraper_c1_cars.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial01.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial02.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial03.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial05.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial05_part2.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial06.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial06a.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial_standards.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\tutorial_standards_vs.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\xian_8548.nav（非战役图命名（探针/测试/自制））
- D:\L4D2_Work\loose_archive\20261210-2214\xian_rain.nav（非战役图命名（探针/测试/自制））