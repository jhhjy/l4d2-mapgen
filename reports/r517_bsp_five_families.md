# R517 官方 BSP 五族补充结论（23 关 / 只读扫描）

口径：与 `r517_bsp_corpus.py` 一致——prop_static/prop_physics/prop_dynamic，
2D(x/y) 坐标；nn 样本≥3 才计；220u 并查集成簇、簇样本≥6；family 级为各图值再取中位，
跨图不配对。1u=0.0254m。扫描 23 关全部 OK、失败 0（逐张见验收脚本输出）。

## 五族结论

- **sign 招牌**：总数 42，出现 14 图；最近邻中位 718.8u / 18.26m（7 图样本）；簇心间距中位 718.8u / 18.26m（仅 1 图样本）；簇内件数中位 1.0（仅 1 图样本）。14 图复现≥3，可作跨图通则对象，但间距/簇统计仅单图支撑，不能当定量规律。ext 行号 2,3,5,8,10,14,15,17,20,22,25,26,29,32；family_models 行 2–18。
- **planter 花箱**：总数 56，出现 6 图；最近邻中位 92.0u / 2.34m（6 图样本）；簇心间距中位 2658.3u / 67.52m（6 图样本）；簇内件数中位 2.0（6 图样本）。6 图复现≥3，可谈通则。ext 行号 13,19,21,24,28,30；family_models 行 19–21。
- **railing 栏杆**：总数 113，出现 11 图；最近邻中位 65.9u / 1.67m（9 图样本）；簇心间距中位 740.4u / 18.81m（4 图样本）；簇内件数中位 1.0（4 图样本）。11 图复现≥3，可谈通则；间距/簇仅 4 图支撑，引用需留余。ext 行号 4,6,7,9,11,12,16,18,23,27,31；family_models 行 22–48。
- **sandbag 沙袋**：0 件 / 0 图。23 关 prop 模型中无沙袋模型，无样本，不足以立通则（最接近的防御构件为木板路障/混凝土护栏，非沙袋，未计入）。
- **streetlight 路灯**：0 件 / 0 图。23 关 prop 模型中无路灯灯柱；仅有室内台灯、壁灯、探照灯，不计入。无样本，不足以立通则。

## 数值读法提醒

- sign 的 718.8u 是 7 个单图最近邻中位的再中位，单图 nn 从 80u 到 1679u 跨度极大，只说明"零散散布、不等距"，不是可靠间距值。
- planter 的 67.52m 是簇间大空档，本地成簇约 2 件，属点缀式摆放，不是连续花坛。
- railing 的 65.9u≈1.67m 是相邻栏板/栏桩的贴合间距；簇间距 18.81m 仅 4 图。

## 产物清单

- `C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_bsp_family_models.csv`（47 数据行：sign 17 / planter 3 / railing 27）
- `C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_bsp_prop_corpus_ext.csv`（31 数据行，原 10 列 + family_tag）
- `C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_bsp_prop_corpus_v2.csv`（3302 数据行 = 原表 3271 + ext 31；原表未改动）
- 原表 `r517_bsp_prop_corpus.csv` mtime 保持 2026-12-11 15:19:03.144，未覆盖。

## 范围说明

- 扫描 23 关：c1 四关、c2 五关、c3 四关、c4 五关、c5 五关。
- 未扫：`c5m1_waterfront_sndscape.bsp`（音效占位图，非关卡）、`chengdu_cam/chengdu_min/curling_stadium`（自制图）。
