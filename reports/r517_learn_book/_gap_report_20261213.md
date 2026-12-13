# r517_learn_book 缺口复扫报告（2026-12-13 本地纯离线，腿E 书稿补章）

> 口径：只搬不写。章节稿仅做字节级复制（SHA256 前后比对），拿不到就如实记缺失；不重写、不代笔、不改名冒充。本轮不吃 CPU、不联网、不下载。
> 复扫时间：2026-12-13 16:05–16:12 CST（Asia/Shanghai）。

## 一、11 个缺口逐项状态

| # | 应到项 | 状态 | 本地结论 |
| --- | --- | --- | --- |
| 1 | chapter-01（第1章 求生之路及起源引擎，印刷页 1–13） | 确认缺失 | 本地无副本；云端缺链接 |
| 2 | chapter-02（第2章 地图制作流程概述，14–20） | 确认缺失 | 本地无副本；云端缺链接 |
| 3 | chapter-03（第3章 第一个地图，28/54/56 节选） | 确认缺失 | 本地无副本；云端缺链接 |
| 4 | chapter-07（第7章 VScript，139–151） | 确认缺失 | 本地无副本；云端缺链接 |
| 5 | chapter-08（第8章 地图制作实例，152–158） | 确认缺失 | 本地无副本；云端缺链接 |
| 6 | chapter-10（第10章 实体列表 565 条，162–182） | 确认缺失 | 本地无副本；云端缺链接 |
| 7 | appendix（附录 工具与参考资料，185–200） | 确认缺失 | 本地无副本；云端缺链接 |
| 8 | entities_565.tsv（565 条实体名册） | 确认缺失 | 全树无任何 .tsv；本地无 565 行实体名册；云端缺链接 |
| 9 | entity_schema_gap.csv（schema 缺口对照） | 确认缺失 | 本地无此表；`r517_validate_schema.md` 为本工程 JSON Schema 交付物，非此书表；云端缺链接 |
| 10 | entity_gap_summary.md（能补/补不了说明） | 确认缺失 | 本地无副本；云端缺链接 |
| 11 | 腿6 CSV（文件名未指明） | 本体确认缺失；本地仅近似表可替代不等价 | 见 §四，未改名冒充 |

合计：可搬 0 份；确认缺失 11 项；可替代但不等价 2 份近似 CSV。

## 二、本轮搜索根与关键词记录

### 搜索根（本地，递归）
1. `D:\L4D2_Work\repo_heavy\reports\`（全树，8919 文件；按扩展名 541 md / 334 txt / 47 csv / 44 vtt / 2250 json / 2945 log / 2178 png 等筛名+内容）。
2. `D:\L4D2_Work\reports\`（66 文件，全列）。
3. `D:\L4D2_Work\loose_archive\`（430 文件；236 bsp / 118 nav / 其余 navNN 分卷；文本仅 1 manifest.csv + 1 nav 转储 txt）。
4. `D:\L4D2_Work\bili\`（4541 文件；4331 jpg / 82 mp4 / 110 meta json / 13 py，课程素材，无章节文本）。
5. `D:\L4D2_Work\_r503_proj`、`_r505_ab`、`_r505_pre`、`_r506`、`_r507`、`_r508`、`_r509`、`_r510`、`_r511`、`_r512`、`_r513`、`_r514`、`_r516`、`_r517`（各目录文本件全列；receipt / selfcheck / seed / 工程 CSV）。
6. 全树复核：`D:\L4D2_Work\` 全量递归，按精确名（含全部扩展名，不限 md/tsv/csv）+ 章节内容词双路复核。
7. 补扫：`Documents`、`Downloads`、`Desktop`、`Pictures`、`C:\Users\<user>\Doubao\chats`、agent workspace（精确名零命中）。

### 关键词
- 精确名：`chapter-01` `chapter-02` `chapter-03` `chapter-07` `chapter-08` `chapter-10`（另查 `chapter01…chapter10` 无连字符变体）、`appendix`、`entities_565`、`entity_schema_gap`、`entity_gap_summary`、`leg6` `leg_6` `leg-6`。
- 内容词：`第1章/第2章/第3章/第7章/第8章/第10章`、`第一章/第二章/第三章/第七章/第八章/第十章`、`附录`、`印刷页`、`起源引擎`、`流程概述`、`第一个地图`、`VScript`、`制作实例`、`实体列表`、`565`、`census`、`area_metrics`。
- 格式补查：全树 `.tsv`（0 命中）、`.doc/.docx/.rtf/.odt/.mdx/.epub`（仅 l4d2_src 内无关 fontmaker.doc）、`.pdf/.epub/.mobi/.azw3`（均为 Squirrel VM / FHWA / PCG 技术文献，非本书章节）。

### 方法说明
精确名走 `Get-ChildItem -Recurse -Filter/*-like*` 全扩展名扫描；内容词走 Grep（md/txt/vtt/csv/tsv）；两份近似 CSV 与实体 corpus 逐表头、逐行数核对。未联网、未下载、未改动任何已有文件。

## 三、候选文件清单（路径 / 字节 / mtime / 判定）

### 3.1 腿6 CSV 近似表（可替代但不等价，不改名、不冒充）

| 路径 | 字节 | mtime | 判定 |
| --- | --- | --- | --- |
| `D:\L4D2_Work\repo_heavy\reports\r517_official_nav_census.csv` | 11,491 | 2026-12-13 03:00:17 | 可替代不等价：25 行（含表头）×28 列，官方图 NAV 普查表（map/bsp_version/bsp_bytes/nav_file_bytes/ent_total/areas/hiding_spots/links_*/isolated/walk_area_m2/bbox_area_m2/spawn_pct/basic_bits/ladders 等），非书内腿6 表 |
| `D:\L4D2_Work\repo_heavy\reports\r517_area_metrics_official.csv` | 4,325 | 2026-12-13 14:19:14 | 可替代不等价：24 行（含表头）×17 列，面积分位统计（name/areas_n/main_n/total_m2/p25/p50/p75/mean/max/main_*/b_per_m2/file），非书内腿6 表 |

差哪些列：目标腿6 CSV 的列结构本轮未拿到、未知；上述两份均为本工程 r517 官方图实测工程表，主题（NAV 普查 / 面积分位）与书内表格无法对应，缺目标表全部列，仅可作参考，不等价。

### 3.2 实体 / schema 类素材（素材-不等价，不计入清单）

| 路径 | 字节 | mtime | 判定 |
| --- | --- | --- | --- |
| `D:\L4D2_Work\repo_heavy\reports\r517_official_checkpoint_entities.csv` | 49,457 | 2026-12-13 13:03:57 | 素材-不等价：本工程 checkpoint 实体 486 行，非 565 名册 |
| `D:\L4D2_Work\_r517\official_route_entities.csv` | 2,968 | 2026-12-11 17:52:07 | 素材-不等价：28 行路线实体，非名册 |
| `D:\L4D2_Work\_r517\five_families\addendum_entity_counts.csv` | 4,825 | 2026-12-11 16:09:07 | 素材-不等价：实体计数附录，非名册 |
| `D:\L4D2_Work\repo_heavy\reports\r517_validate_schema.md`（+ 同名 json/example/broken） | 16,428（md） | 2026-12-11 | 素材-不等价：本工程 Validate 段 JSON Schema 交付物，非 entity_schema_gap.csv |

### 3.3 工程学习笔记族（素材-不等价，非章节稿）

| 路径 | 字节 | mtime | 判定 |
| --- | --- | --- | --- |
| `D:\L4D2_Work\repo_heavy\reports\r517_learn_*.md`（共 36 份） | 例：site_grammar 39,981 / pcg_fields 34,259 / route_combat 31,255 / level_design 17,566 / art_direction 19,112 | 2026-12-11~13 | 素材-不等价：本工程研究笔记，非云端章节稿；代表：`r517_learn_site_grammar.md`、`r517_learn_level_design.md`、`r517_learn_art_direction.md`、`r517_learn_bridge_dimensions.md` |

### 3.4 其余根目录（无关 / 素材，全列或抽样复核）

| 路径 | 规模 | 判定 |
| --- | --- | --- |
| `D:\L4D2_Work\reports\`（r477/r480/r486/r487/r488/r489/r517_texture_audit 等 66 文件） | 66 | 无关/素材：ruler 配色、天空、纹理审计工程笔记，非章节稿 |
| `D:\L4D2_Work\loose_archive\20261210-2214\manifest.csv` | 21,240 B | 无关：打包清单 |
| `D:\L4D2_Work\loose_archive\20261210-2214\all15_cruise_r493_c2_nav.txt` | 442,268 B | 无关：nav 文本转储 |
| `D:\L4D2_Work\bili\**` | 4541 文件 | 无关：B站视频帧/元数据课程素材 |
| `D:\L4D2_Work\_r517\observe\batch15\*_selfcheck.md`、`_r517\reports\*_receipt*.md`、`ledger_append_*.md` 等 | 若干 | 素材/无关：批次自检与 receipt，非章节稿 |
| `D:\L4D2_Work\refs\**`（FHWA / PCG / GDC 等 PDF、源码） | 若干 | 无关：技术参考文献 |

### 3.5 已落盘未动（本轮未触碰）

`04_第4章_导航网格与AI系统.md`（22,984 B）、`05_第5章_检查点安全室_IO_恐慌事件.md`（13,688 B）、`06_第6章_关卡设计与优化.md`（16,273 B）、`09_第9章_逆向工程.md`（4,128 B）保持原状，未复制、未改写。

## 四、搬运回执

- 本轮字节级复制：0 份。
- 因无复制，无 SHA256 前/后比对记录项；目标目录未新增任何文件。
- 已有 4 章的 SHA256 以 `_index.md` 第一节记录为准，本轮未重算、未改动。

## 五、还能不能靠别的手段拿到

- 本地：无任何章节稿 / 实体表 / gap 表 / 腿6 CSV 副本；纯离线条件下本地无其他手段。
- 本轮禁联网，未做云端检索；云端缺失项需主代理补云盘位置或文件链接后，按原口径字节级下载落盘（不重写、不代笔）。
- 腿6 CSV 需主代理指明具体文件名与列结构，方可判定本地两份近似表是否可归入；在此之前按本体缺失登记。
