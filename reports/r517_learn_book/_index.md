# r517_learn_book 书稿合并不索引（2026-12-13，裁定 31 二次复核后更新）

> 口径：只下载云端副本落本地，内容一字不改、不重写；文件名按「章号_标题」可读形式。
> 目标：11 份章节稿（chapter-01 ~ chapter-10 + appendix，按云端原索引分章表口径）+ 腿6 CSV。
> 检索穷尽记录：① 云盘根目录全量枚举 468 项（has_more=false，仅 1 个空文件夹「豆包对话文件」，已复核 0 子项）；② `wiki +space-list` 返回空，无知识库空间；③ 关键词四轮检索（第1章/第一章/第2章/第3章/第7章/第8章/第10章、附录、学习稿、AI Director、关卡设计、逆向、导航网格、检查点、文字记录、P1~P10、实体、VScript、semantic 召回、标题宽搜）；④ 本地扫描 D:\L4D2_Work、Documents、Downloads、Desktop、agent workspace；⑤ 裁定 31 二次复核：根目录重新枚举仍为 468 项，目标精确名（chapter-01/02/03/07/08/10、appendix、entities_565、entity_schema_gap、entity_gap_summary、腿6/leg6）枚举与检索双零命中。
> 云端原索引：`r517_learn_book_index.md`（https://my.feishu.cn/file/LURFbFDftoyxWnxPXvAcvTNJnNc）。其「章节稿清点」自称 chapter-01~10/appendix/entities_565.tsv 等「全部已落盘」指当时本地目录状态，不等于云端有副本；云端实际仅见 04/05/06/09 四份。

## 一、已落盘（4 份，云端下载，裁定 31 二次重下逐字节比对，SHA256 一致，原文未改）

| 章号 | 标题（云端原索引口径） | 本地文件 | 字节 | SHA256（前16位） | 来源链接 | 齐 |
| --- | --- | --- | --- | --- | --- | --- |
| 第4章 | 导航网格与 AI 系统（印刷页 61–101） | `04_第4章_导航网格与AI系统.md` | 22,984 | 0fb98a5e1b137121 | https://my.feishu.cn/file/EC6IbFXHToAwYbxnnSncmzBPnIh | ✓ |
| 第5章 | 检查点（安全室）/IO/恐慌事件（印刷页 104–116） | `05_第5章_检查点安全室_IO_恐慌事件.md` | 13,688 | a119575d83af1167 | https://my.feishu.cn/file/PT0ebz51doR38QxlGjQcbLQwnFh | ✓ |
| 第6章 | 关卡设计与优化（印刷页 117–138） | `06_第6章_关卡设计与优化.md` | 16,273 | 83d2ddd4a611bb5f | https://my.feishu.cn/file/WqRiblJpFowSdxxwEA6cwA3dnjd | ✓ |
| 第9章 | 逆向工程（印刷页 160–161） | `09_第9章_逆向工程.md` | 4,128 | aa318ad765bc0af5 | https://my.feishu.cn/file/LE3ibYfpuo7vsxx8eXKcRb81nPC | ✓ |

## 二、本地已有（扫描后确认：无章节稿本地副本）

- 已扫 `D:\L4D2_Work\repo_heavy\reports\` 与 `docs\`（repo_heavy 下无 docs 目录）、D:\L4D2_Work 全树、Documents/Downloads/Desktop/agent workspace：无 `chapter-01/02/03/07/08/10.md`、无 `appendix.md`、无 `entities_565.tsv`、无 `entity_schema_gap.csv`、无 `entity_gap_summary.md`。
- `reports\` 下 `r517_learn_*.md`（art_direction / bridge_dimensions / level_design 等）为本工程研究笔记，非本书章节稿，不计入清单。
- 结论：本地已有 = 0 份章节稿。
- 2026-12-13 16:10 CST 本轮纯离线复扫（不吃 CPU、不联网、不下载）：复扫根 `repo_heavy\reports` 全树（541 md / 334 txt / 47 csv / 44 vtt 按名+内容筛）、`D:\L4D2_Work\reports`（66 文件全列）、`loose_archive`（430 文件，仅 1 manifest.csv + 1 nav 转储 txt）、`bili`（4541 文件，jpg/mp4/meta json 课程素材）、`_r503_proj/_r505_ab/_r505_pre/_r506/_r507/_r508/_r509/_r510/_r511/_r512/_r513/_r514/_r516/_r517` 各目录文本件，并以 `D:\L4D2_Work` 全树精确名（含全扩展名）+ 章节内容词复核，另补扫 Documents/Downloads/Desktop/Pictures/chats/agent workspace；结论不变：本地 0 份章节稿、0 份实体表、0 份 gap 表；全树无 .tsv。详见 `_gap_report_20261213.md`。

## 三、云端命中待下载（非章节稿，未下载，待主代理确认是否需要）

### 3.1 p 系列备查稿（早先已发现，归属待确认，未并入章节文件夹）
- `p1-nav.md`：https://my.feishu.cn/file/TjCKbWM1KoruRSx1l9BcCwKTnbh
- `p2-bsp.md`：https://my.feishu.cn/file/ATJdbUYBkoEPdVxI6p4cKxVknWb
- `p4-site.md`：https://my.feishu.cn/file/YmxUbekhxoKzRTxCJjZcvVuxnSd

### 3.2 来源课程录音与 AI 文字记录/智能纪要（P 系列，是 B 站原课音视频转写，非书章节稿）
- `P1_你的第一个求生之路地图.mp3`：https://my.feishu.cn/file/MbwGbmdh7ovU4ix0EsMcbexjndb
- 文字记录：P1_你的第一个求生之路地图 2026-10-28：https://my.feishu.cn/docx/X7vWdAqwUotBuCx3bp2cbzDQnfg
- 智能纪要：P1_你的第一个求生之路地图 2026-10-28：https://my.feishu.cn/docx/HSRUdZ4g8oLvxDx6IemctohQnEb
- `P2_梯子.mp3`：https://my.feishu.cn/file/ARgGbkYFvoE6i6xJGPRc0DxJnmh；`P2_part2.mp3`：https://my.feishu.cn/file/EcVjb8MKQoUJ31xpnIdciiv3nOh
- 文字记录：P2_梯子 2026-10-28：https://my.feishu.cn/docx/GOg5dhfAco0VR9xmh9WcOmHMnSg；文字记录：P2_part2：https://my.feishu.cn/docx/IzordIPGjoPoIuxShhTc9kORnVf；智能纪要：P2_part2：https://my.feishu.cn/docx/RDdUdSwiAoE4CjxQgQ6cAjiUn9e
- `P3_导航网格.mp3`：https://my.feishu.cn/file/J7gvbJLeeogargx15SecVBz5nOd；`P3_导航网格_boost.mp3`：https://my.feishu.cn/file/I9LjbXbHfoU8IkxLRmfcZTSGnAN
- 文字记录：P3_导航网格 2026-10-28：https://my.feishu.cn/docx/A6wadQW9coEARlx7JgEc4PivnMe；文字记录：P3_导航网格_boost 2026-10-28：https://my.feishu.cn/docx/IaQVd7JyToYqNJxCAChcbc5YnNf
- `P4_安全室.mp3`：https://my.feishu.cn/file/JSErbxjaNonkdSxWkqEcU8RRnoh；文字记录：P4_安全室：https://my.feishu.cn/docx/SImCd4RZVoRqcgxfo3Ych2l0nFe；智能纪要：P4_安全室：https://my.feishu.cn/docx/G000d6lIqosnRBxfMacceqbknRg
- `P5_室外场景.mp3`：https://my.feishu.cn/file/DPArbZOq2oSbifx9pmUckMHRnle；文字记录：P5_室外场景：https://my.feishu.cn/docx/YXAYdzWKGoWxloxaCIsc9WCsnpc；智能纪要：P5_室外场景：https://my.feishu.cn/docx/Br9XdeTDFoHfK8xTc8zcefeDnyb
- `P6_场景组织.mp3`：https://my.feishu.cn/file/XAn5bDA0movDzSx6nL1cFbqgncd；文字记录：P6_场景组织：https://my.feishu.cn/docx/M0Ugd1NSrogdstxmlSqcTQX2nTd；智能纪要：P6_场景组织：https://my.feishu.cn/docx/TpN7dGAFEouiAyxSL0Qc139unaf
- `P7_空气墙笔刷.mp3`：https://my.feishu.cn/file/QLzrb86yQoKvszxxo5ccgAEBnwg；文字记录：P7_空气墙笔刷：https://my.feishu.cn/docx/LGdbdBGTWow8FBx5PSIcaatCnfc；智能纪要：P7_空气墙笔刷：https://my.feishu.cn/docx/HH88dyZCXo77NvxfLKocf955nVd
- 另有 p2/p3/p4/p5/p6/p7 2026-10-27 当日通用「文字记录：pN」与大量 bilibili 单集 mp3/记录，均为课程素材，未逐一列入。

## 四、确认缺失（裁定 31 二次复核仍未见，缺链接，未编造、未重写补位）

| 应到项 | 云端检索结果 |
| --- | --- |
| chapter-01（第1章 求生之路及起源引擎，印刷页 1–13） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核 + Documents/Downloads/Desktop/Pictures/chats/workspace 补扫；关键词 chapter-01、第1章、第一章、起源引擎、印刷页；时间 2026-12-13 16:10 CST；云端侧仍缺链接） |
| chapter-02（第2章 地图制作流程概述，14–20） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核 + Documents/Downloads/Desktop/Pictures/chats/workspace 补扫；关键词 chapter-02、第2章、第二章、流程概述、印刷页；时间 2026-12-13 16:10 CST；云端侧仍缺链接） |
| chapter-03（第3章 第一个地图，28/54/56 节选） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核 + Documents/Downloads/Desktop/Pictures/chats/workspace 补扫；关键词 chapter-03、第3章、第三章、第一个地图、印刷页；时间 2026-12-13 16:10 CST；云端侧仍缺链接） |
| chapter-07（第7章 VScript，139–151） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核 + Documents/Downloads/Desktop/Pictures/chats/workspace 补扫；关键词 chapter-07、第7章、第七章、VScript、印刷页；时间 2026-12-13 16:10 CST；云端侧仍缺链接） |
| chapter-08（第8章 地图制作实例，152–158） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核 + Documents/Downloads/Desktop/Pictures/chats/workspace 补扫；关键词 chapter-08、第8章、第八章、制作实例、印刷页；时间 2026-12-13 16:10 CST；云端侧仍缺链接） |
| chapter-10（第10章 实体列表 565 条，162–182） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核 + Documents/Downloads/Desktop/Pictures/chats/workspace 补扫；关键词 chapter-10、第10章、第十章、实体列表、565、印刷页；时间 2026-12-13 16:10 CST；云端侧仍缺链接） |
| appendix（附录 工具与参考资料，185–200） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核 + Documents/Downloads/Desktop/Pictures/chats/workspace 补扫；关键词 appendix、附录、工具与参考资料、印刷页；时间 2026-12-13 16:10 CST；云端侧仍缺链接） |
| entities_565.tsv（565 条实体名册，云端原索引列名） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核；全树无任何 .tsv 文件；关键词 entities_565、565、实体名册、entity；时间 2026-12-13 16:10 CST；云端侧 468 项无 tsv，仍缺链接） |
| entity_schema_gap.csv（schema 缺口对照，云端原索引列名） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核；关键词 entity_schema_gap、schema_gap、entity、缺口；时间 2026-12-13 16:10 CST；云端侧 468 项未见，仍缺链接；本地 r517_validate_schema.md 为本工程 JSON Schema 交付物，非此书表） |
| entity_gap_summary.md（能补/补不了说明，云端原索引列名） | 确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核；关键词 entity_gap_summary、gap_summary、entity、缺口；时间 2026-12-13 16:10 CST；云端侧未见，仍缺链接） |
| 腿6 CSV（本侧未拿到「腿6 CSV」具体文件名，待主代理指明是上述哪份或另有其物） | 本体确认缺失（本地复扫：搜索根 repo_heavy\reports 全树、D:\L4D2_Work\reports、loose_archive、bili、_r503~_r517 各目录 + D:\L4D2_Work 全树复核；关键词 leg6、leg_6、leg-6、腿6、腿六、census、area_metrics；时间 2026-12-13 16:10 CST）。本地仅见近似工程表、可替代但不等价、不改名冒充：`r517_official_nav_census.csv`（11,491 B，25 行×28 列，官方图 NAV 普查）、`r517_area_metrics_official.csv`（4,325 B，24 行×17 列，面积分位统计）；目标表列结构未知，两份均缺目标表全部列。云端侧仍缺链接 |

> 说明：本侧未拿到「11 份章节稿 + 腿6 CSV」已知清单原文，缺项按云端原索引（chapter-01~10 + appendix + entities_565.tsv + entity_schema_gap.csv + entity_gap_summary.md）口径列出；若主代理清单篇目不同，以清单为准。缺链接项请补云盘位置或文件链接后再补下载，本侧不编造、不重写。

## 五、登录/授权

lark-cli 已登录（identity=user），检索/下载全程无需人点；无待人点项。

## 六、清点小计（裁定 31 复核口径）

- 章节稿：已落盘 4 / 11（04、05、06、09，SHA256 二次比对一致）；本地已有 0；云端命中待下载 0（3.x 为课程素材非章节）；确认缺失 7 份章节稿（01、02、03、07、08、10、appendix）。
- 腿6 CSV：本体确认缺失（文件名未指明，云端缺链接）；本地仅 2 份近似工程表可替代但不等价，未改名冒充。
- 2026-12-13 16:10 CST 本地复扫小计：可搬 0 份；确认缺失 11 项（7 章节稿 + entities_565.tsv + entity_schema_gap.csv + entity_gap_summary.md + 腿6 CSV）；可替代不等价 2 份近似 CSV；本轮无字节复制、无新增 SHA 记录。
