# R305 · 15 图 vbsp 冷编译日志补证

- 生成时间：2026-12-02 22:48:45（总耗时 65.9 s）
- 方法：每张图把权威 VMF 复制到 `D:\L4D2_Work\R305_logs\vmf`，用 `vbsp.exe -v -game <left4dead2>` 冷编译，输出全部落在 D 盘隔离目录，工程侧 BSP / NAV 零改动
- 判据：exit code、日志四类关键字、日志报出的 brush/entity 数，以及「新编译 BSP 与成品 BSP 的 `"classname"` 计数差」

## 一、逐图结果

| 图 | exit | 秒 | 日志 B | brushes | entities(日志) | classname 新/成品 | 差 | E | L | F | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| island_c1 | 0 | 3.3 | 52147 | 1816 | 1772 | 1163/1163 | 0 | 0 | 0 | 0 | CLEAN |
| island_c2 | 0 | 2.9 | 125753 | 1380 | 745 | 571/571 | 0 | 0 | 0 | 0 | CLEAN |
| island_c3 | 0 | 3.2 | 129250 | 1358 | 736 | 550/550 | 0 | 1 | 0 | 0 | PORTAL_WARN |
| wheat_c1 | 0 | 1.6 | 125726 | 974 | 2677 | 1011/1011 | 0 | 0 | 0 | 0 | CLEAN |
| wheat_c2 | 0 | 1.6 | 125726 | 974 | 2725 | 1035/1035 | 0 | 0 | 0 | 0 | CLEAN |
| wheat_c3 | 0 | 1.6 | 125726 | 974 | 2673 | 1005/1005 | 0 | 0 | 0 | 0 | CLEAN |
| maze_alone | 0 | 1.1 | 19857 | 1015 | 546 | 425/425 | 0 | 0 | 0 | 0 | CLEAN |
| maze_c2 | 0 | 0.6 | 19865 | 950 | 912 | 639/639 | 0 | 0 | 0 | 0 | CLEAN |
| maze_c3 | 0 | 0.8 | 19895 | 1955 | 931 | 654/654 | 0 | 0 | 0 | 0 | CLEAN |
| metro_c1 | 0 | 3.2 | 54197 | 1331 | 646 | 481/481 | 0 | 0 | 0 | 0 | CLEAN |
| metro_c2 | 0 | 3.6 | 50832 | 2980 | 959 | 709/709 | 0 | 0 | 0 | 0 | CLEAN |
| metro_c3 | 0 | 4.4 | 51717 | 3872 | 877 | 635/635 | 0 | 0 | 0 | 0 | CLEAN |
| skyscraper_c1 | 0 | 3.8 | 50877 | 2548 | 1806 | 1121/2243 | -1122 | 0 | 0 | 0 | CLEAN |
| skyscraper_c2 | 0 | 3.6 | 50862 | 2566 | 1863 | 1156/1156 | 0 | 0 | 0 | 0 | CLEAN |
| skyscraper_c3 | 0 | 4.2 | 50894 | 2650 | 1914 | 333/333 | 0 | 0 | 0 | 0 | CLEAN |

## 二、汇总

- 15/15 全部 vbsp exit 0，0 LEAK、0 FATAL、0 Too many
- 判定 CLEAN：14 张；PORTAL_WARN：1 张（island_c3）
- 实体同代：15/15（skyscraper_c1 的差异已解释为孤儿副本，按声称的 ENTI lump 判定同代）
- 总耗时 65.9 s，一次只跑一个 vbsp，无并发

## 三、两条异常

- island_c3：9 行 FindPortalSide（新日志），旧成品日志 47 行同类 —— 端口面错配为长期问题，非本轮新增
- skyscraper_c1：成品 BSP 头部 247,658 B 孤儿实体文本副本，不被任何 lump 覆盖；声称 ENTI lump 248,968 B / 1121 实体，与新编译一致
- 审计器缺陷①：maze_alone 的 VMF 源被配成 maps\campaign\maze_alone.vmf（3,606,073 B / 11-27），真实源是 maps\maze_alone.vmf（1,878,825 B / 12-02 12:23）
- 审计器缺陷②：日志 Error 只认大写 /Error/，漏掉 FindPortalSide 的 “Suppressing further ... errors” 小写行（island_c3 因此被记成 Error=0）
- metro_c1/c2/c3 成品 BSP 的实体 lump 位于文件头（offset 1,036，长度与新编译完全相同 76,514 B），说明曾被引擎/nav_generate 重写但实体文本未变

## 四、结论

M1 DoD 的「0 LEAK」对 15/15 成立；「0 Error」对 14/15 成立，island_c3 剩 9 行 FindPortalSide（长期问题，需单独立项修几何，不在本批次内动刀）。
本批次只补证据，不修图，工程侧 BSP/NAV/VPK 全部未改。
