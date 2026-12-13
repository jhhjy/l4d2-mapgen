# 三方图 BSP 二进制解析

共 171 张图。

## 零、怎么读这张表（三条须知）

1. **僵尸刷新点列几乎全是 0，不代表图上没有僵尸。** L4D2 的 AI 出生位置
   主要由 **nav 网格** 决定，实体里的 `info_zombie_spawn` 只是部分图用的补充手法。
   所以这一列低是正常的，真正的密度要读 .nav，不是读实体块。
2. **检查点列全 0 同理。** 战役检查点由章节边界与 `func_checkpoint` 决定，
   而且每关通常单独一个 BSP，检查点在关与关之间，不落在本关实体里。
3. **面数 / 平面数来自 lump 字节量除以固定结构体大小**，整除校验通过才填数，
   不通过一律标 `?`。**道具数**是实体块里所有 `prop_*` 的总和，
   **唯一模型**是不重复的模型路径数——这两列才反映场景装点密度。
   注意 `MODELS` lump 记的是 brush model（世界刷 + func_brush），**不是道具模型**，别混。

## 一、规模与玩法密度总表

| 地图 | BSP 大小 | 实体 | 面数 | 平面 | 道具 | 唯一模型 | 光源 | panic/潮 |
|---|---|---|---|---|---|---|---|---|
| 01_upside_down_01.bsp | 38.4 MB | 1152 | 16635 | 12796 | 58 | 38 | 160 | 21 |
| 01_upside_down_02.bsp | 34.8 MB | 1104 | 26616 | 11086 | 183 | 70 | 162 | 29 |
| 01_upside_down_03.bsp | 53.2 MB | 1961 | 28773 | 16126 | 121 | 49 | 232 | 49 |
| 02_upside_down_01.bsp | 40.1 MB | 1311 | 17511 | 13604 | 88 | 55 | 171 | 23 |
| 02_upside_down_02.bsp | 40.6 MB | 1322 | 29072 | 22560 | 262 | 84 | 184 | 32 |
| 02_upside_down_03.bsp | 53.8 MB | 1753 | 32630 | 29678 | 140 | 52 | 180 | 16 |
| 02_upside_down_04.bsp | 56.2 MB | 2422 | 35174 | 21216 | 121 | 41 | 562 | 12 |
| 02_usd_propzoo2.bsp | 2.2 MB | 2 | 561 | 64 | 0 | 0 | 0 | 0 |
| 03_upside_down_01.bsp | 40.2 MB | 1283 | 17573 | 13632 | 89 | 55 | 171 | 23 |
| 03_upside_down_02.bsp | 40.7 MB | 1330 | 29136 | 22564 | 263 | 84 | 186 | 32 |
| 03_upside_down_03.bsp | 54.3 MB | 1771 | 32844 | 29712 | 141 | 53 | 183 | 17 |
| 03_upside_down_04.bsp | 54.4 MB | 1988 | 34285 | 31208 | 172 | 54 | 510 | 23 |
| 03_upside_down_05.bsp | 60.4 MB | 1913 | 34462 | 31378 | 245 | 59 | 393 | 28 |
| 03_upside_down_06.bsp | 1.8 MB | 29 | 279 | 232 | 11 | 3 | 8 | 3 |
| 04_fct_k1a1.bsp | 6.1 MB | 425 | 3042 | 20316 | 41 | 19 | 15 | 11 |
| 04_fct_k1b1.bsp | 15.5 MB | 413 | 8189 | 16016 | 67 | 33 | 21 | 11 |
| 04_fct_k1c1.bsp | 15.1 MB | 400 | 8871 | 21026 | 36 | 18 | 32 | 10 |
| 04_fct_k1d1.bsp | 15.4 MB | 876 | 8497 | 37332 | 244 | 220 | 46 | 12 |
| 04_fct_k1d2.bsp | 12.5 MB | 1106 | 10187 | 50772 | 245 | 193 | 30 | 9 |
| 04_fct_k1d3.bsp | 11.7 MB | 612 | 7605 | 41538 | 61 | 17 | 38 | 11 |
| 04_fct_k1e1.bsp | 14.1 MB | 783 | 12018 | 26448 | 152 | 77 | 43 | 18 |
| 04_m_fct_k1a1_hard.bsp | 6.1 MB | 425 | 3042 | 20316 | 41 | 19 | 15 | 11 |
| 04_m_fct_k1b1_hard.bsp | 15.5 MB | 413 | 8189 | 16016 | 67 | 33 | 21 | 11 |
| 04_m_fct_k1c1_hard.bsp | 15.1 MB | 400 | 8871 | 21026 | 36 | 18 | 32 | 10 |
| 04_m_fct_k1d1_hard.bsp | 15.4 MB | 876 | 8497 | 37332 | 244 | 220 | 46 | 12 |
| 04_m_fct_k1d2_hard.bsp | 12.5 MB | 1106 | 10187 | 50776 | 245 | 193 | 30 | 9 |
| 04_m_fct_k1d3_hard.bsp | 11.7 MB | 612 | 7605 | 41538 | 61 | 17 | 38 | 11 |
| 04_m_fct_k1e1_hard.bsp | 14.1 MB | 783 | 12018 | 26448 | 152 | 77 | 43 | 18 |
| 05_lf1_one_backrooms.bsp | 36.0 MB | 1068 | 15396 | 13726 | 158 | 55 | 701 | 3 |
| 05_lf2_two_backrooms.bsp | 21.4 MB | 591 | 7127 | 14524 | 16 | 10 | 352 | 3 |
| 05_lf3_three_poolrooms.bsp | 63.3 MB | 348 | 16745 | 14678 | 19 | 11 | 221 | 12 |
| 05_lf4_unknown.bsp | 14.3 MB | 1108 | 15630 | 11088 | 805 | 25 | 176 | 2 |
| 05_lf5_end.bsp | 62.5 MB | 538 | 22983 | 21616 | 275 | 28 | 89 | 4 |
| 06_l4d_find_gnome_1.bsp | 11.5 MB | 393 | 4344 | 6932 | 82 | 56 | 36 | 14 |
| 06_l4d_find_gnome_2.bsp | 10.8 MB | 738 | 4718 | 3712 | 253 | 53 | 127 | 12 |
| 06_l4d_find_gnome_3.bsp | 12.5 MB | 403 | 6759 | 11832 | 85 | 37 | 65 | 21 |
| 07_hellishjourney01.bsp | 10.7 MB | 806 | 6744 | 6118 | 336 | 132 | 54 | 26 |
| 07_hellishjourney01_l4d2.bsp | 10.3 MB | 728 | 6737 | 6072 | 333 | 132 | 17 | 23 |
| 07_hellishjourney01_overhaul.bsp | 6.5 MB | 436 | 5082 | 4116 | 212 | 60 | 22 | 16 |
| 07_hellishjourney02.bsp | 4.6 MB | 421 | 2823 | 3010 | 199 | 70 | 30 | 20 |
| 07_hellishjourney02_l4d2.bsp | 4.6 MB | 378 | 2823 | 3010 | 199 | 70 | 13 | 21 |
| 07_hellishjourney03.bsp | 4.6 MB | 147 | 3494 | 1068 | 56 | 20 | 14 | 14 |
| 07_hellishjourney03_l4d2.bsp | 4.6 MB | 145 | 3494 | 1068 | 56 | 20 | 13 | 12 |
| 08_kap_chinadocks.bsp | 11.0 MB | 438 | 6265 | 3584 | 61 | 16 | 93 | 2 |
| 08_kap_chinafinale.bsp | 8.0 MB | 106 | 4813 | 4502 | 5 | 8 | 11 | 1 |
| 08_kap_chinaoutdoors.bsp | 11.5 MB | 108 | 6665 | 5216 | 4 | 6 | 18 | 3 |
| 09_ss1latest8.bsp | 37.8 MB | 2034 | 15311 | 14510 | 88 | 15 | 254 | 124 |
| 10_fs1m1.bsp | 49.7 MB | 270 | 21303 | 19024 | 47 | 18 | 42 | 3 |
| 11_dc_street.bsp | 15.2 MB | 231 | 2731 | 3524 | 64 | 39 | 33 | 3 |
| 11_dc_town.bsp | 12.8 MB | 374 | 3656 | 4536 | 141 | 63 | 46 | 18 |
| 12_jm02_m01.bsp | 11.4 MB | 144 | 2972 | 3740 | 23 | 17 | 28 | 13 |
| 12_jm02_m02.bsp | 9.4 MB | 292 | 2477 | 1414 | 85 | 34 | 57 | 10 |
| 12_jm02_m03.bsp | 8.2 MB | 413 | 3304 | 2856 | 150 | 16 | 85 | 41 |
| 12_jm02_m04.bsp | 12.1 MB | 415 | 3018 | 2344 | 178 | 22 | 64 | 51 |
| 12_jm02_m05.bsp | 21.6 MB | 222 | 12595 | 2226 | 25 | 20 | 50 | 28 |
| 12_jm02_m06.bsp | 9.0 MB | 180 | 2946 | 3544 | 21 | 15 | 13 | 26 |
| 13_jm_m01.bsp | 9.5 MB | 226 | 2933 | 2808 | 35 | 24 | 33 | 13 |
| 13_jm_m02.bsp | 8.9 MB | 253 | 1937 | 7008 | 67 | 19 | 66 | 14 |
| 13_jm_m03.bsp | 10.0 MB | 271 | 2188 | 13090 | 33 | 13 | 63 | 23 |
| 13_jm_m04.bsp | 8.3 MB | 368 | 1954 | 2034 | 20 | 8 | 58 | 29 |
| 13_jm_m05.bsp | 9.2 MB | 113 | 3899 | 3488 | 11 | 14 | 18 | 6 |
| 14_other_in_blackmesa.bsp | 14.8 MB | 1978 | 4895 | 6936 | 117 | 33 | 387 | 3 |
| 15_pl1m1.bsp | 24.5 MB | 96 | 6583 | 1786 | 35 | 8 | 0 | 6 |
| 15_pl1m2.bsp | 27.9 MB | 180 | 9286 | 7458 | 4 | 4 | 2 | 13 |
| 15_pl1m3.bsp | 32.6 MB | 88 | 18294 | 29834 | 6 | 9 | 0 | 12 |
| 16_li_c1_m1_essalud_v5.bsp | 43.9 MB | 2159 | 17550 | 30838 | 948 | 156 | 158 | 21 |
| 17_l4d2_cotr1.bsp | 7.7 MB | 269 | 2463 | 4292 | 77 | 48 | 23 | 14 |
| 17_l4d2_cotr2.bsp | 1.7 MB | 13 | 87 | 98 | 2 | 3 | 1 | 0 |
| 18_m10_nightmarehollow.bsp | 13.2 MB | 83 | 5502 | 4612 | 1 | 3 | 26 | 14 |
| 18_m11_thederelict.bsp | 5.3 MB | 57 | 1471 | 936 | 1 | 3 | 23 | 10 |
| 18_m12_castlewall.bsp | 13.3 MB | 45 | 6129 | 966 | 1 | 3 | 0 | 12 |
| 18_m13_thestreets4.bsp | 41.2 MB | 51 | 6624 | 4078 | 1 | 3 | 0 | 16 |
| 18_m14_thestreets3.bsp | 12.3 MB | 66 | 4373 | 1818 | 5 | 6 | 0 | 24 |
| 18_m15_forestcavern.bsp | 23.6 MB | 58 | 2311 | 894 | 2 | 6 | 10 | 12 |
| 18_m16_thestreets5.bsp | 28.4 MB | 120 | 5967 | 2556 | 4 | 7 | 25 | 18 |
| 18_m17_thecampus2.bsp | 13.9 MB | 66 | 3237 | 804 | 3 | 5 | 13 | 20 |
| 18_m18_theswamp.bsp | 9.2 MB | 104 | 2461 | 1332 | 3 | 5 | 28 | 16 |
| 18_m19_nightmaremaze.bsp | 5.9 MB | 45 | 1938 | 422 | 1 | 3 | 15 | 16 |
| 18_m1_cliffsidecastle.bsp | 15.6 MB | 76 | 1814 | 348 | 2 | 5 | 0 | 0 |
| 18_m20_thestreets6.bsp | 18.7 MB | 48 | 7302 | 1022 | 4 | 6 | 0 | 16 |
| 18_m21_thecampus3.bsp | 11.4 MB | 53 | 3943 | 850 | 1 | 3 | 8 | 22 |
| 18_m22_swinglifeaway.bsp | 30.7 MB | 65 | 8902 | 1764 | 2 | 5 | 0 | 22 |
| 18_m23_thecosmodrome.bsp | 24.7 MB | 113 | 7270 | 3048 | 3 | 5 | 42 | 12 |
| 18_m24_thecosmodrome2.bsp | 7.2 MB | 109 | 2323 | 1334 | 1 | 4 | 10 | 17 |
| 18_m25_celestialkeep.bsp | 33.7 MB | 94 | 7967 | 11176 | 5 | 9 | 7 | 24 |
| 18_m26_shadelight.bsp | 25.1 MB | 70 | 5909 | 5128 | 2 | 5 | 13 | 18 |
| 18_m27_themaw.bsp | 19.3 MB | 269 | 5596 | 2146 | 4 | 6 | 61 | 41 |
| 18_m28_thestreets9.bsp | 15.4 MB | 98 | 5090 | 1292 | 9 | 10 | 13 | 33 |
| 18_m29_nightmarecastle2.bsp | 12.9 MB | 119 | 8031 | 2056 | 26 | 8 | 10 | 35 |
| 18_m2_thestreets.bsp | 15.0 MB | 45 | 3200 | 1348 | 2 | 5 | 0 | 10 |
| 18_m30_muchang.bsp | 20.4 MB | 110 | 12483 | 21122 | 47 | 13 | 3 | 22 |
| 18_m31_thestreets10.bsp | 14.7 MB | 79 | 5764 | 1944 | 4 | 7 | 0 | 19 |
| 18_m32_waterfall.bsp | 37.1 MB | 133 | 6938 | 4200 | 2 | 5 | 54 | 24 |
| 18_m33_furthestthing2.bsp | 14.8 MB | 120 | 5139 | 1136 | 3 | 7 | 30 | 24 |
| 18_m34_thestreets6remaster.bsp | 3.3 MB | 92 | 8524 | 1448 | 10 | 10 | 10 | 22 |
| 18_m35_thestreets11mansion.bsp | 12.8 MB | 117 | 4936 | 1752 | 3 | 6 | 47 | 22 |
| 18_m36_roversbunker.bsp | 9.8 MB | 100 | 2615 | 1170 | 10 | 8 | 34 | 12 |
| 18_m37_thestreets12docks.bsp | 19.6 MB | 82 | 6429 | 1514 | 3 | 7 | 8 | 15 |
| 18_m38_90210.bsp | 12.3 MB | 146 | 5944 | 2412 | 5 | 9 | 58 | 16 |
| 18_m39_basingse.bsp | 36.8 MB | 128 | 11423 | 8296 | 29 | 9 | 5 | 31 |
| 18_m3_thevoid.bsp | 9.3 MB | 46 | 2774 | 892 | 1 | 4 | 0 | 8 |
| 18_m40_westernairtemple.bsp | 20.7 MB | 126 | 5183 | 3292 | 2 | 6 | 41 | 26 |
| 18_m4_thecampus.bsp | 13.8 MB | 56 | 5339 | 1650 | 1 | 3 | 0 | 12 |
| 18_m5_thestreets2.bsp | 8.3 MB | 39 | 2378 | 884 | 1 | 5 | 0 | 12 |
| 18_m6_theruins.bsp | 8.0 MB | 51 | 2282 | 1376 | 3 | 5 | 0 | 12 |
| 18_m7_furthestthing.bsp | 7.9 MB | 48 | 2210 | 550 | 2 | 3 | 0 | 10 |
| 18_m8_castleofpantun.bsp | 12.9 MB | 44 | 7063 | 766 | 2 | 3 | 0 | 8 |
| 18_m9_quarantinezone.bsp | 15.7 MB | 91 | 5815 | 4522 | 1 | 3 | 19 | 14 |
| 19_l4d_apocalypse01.bsp | 14.4 MB | 1082 | 9431 | 18842 | 544 | 132 | 93 | 6 |
| 19_l4d_apocalypse02.bsp | 15.9 MB | 664 | 13999 | 8388 | 418 | 78 | 62 | 2 |
| 19_l4d_apocalypse03.bsp | 5.8 MB | 415 | 4701 | 3974 | 174 | 40 | 47 | 3 |
| 19_l4d_apocalypse04.bsp | 17.4 MB | 371 | 10832 | 7420 | 173 | 56 | 84 | 3 |
| 19_l4d_apocalypse05.bsp | 19.6 MB | 458 | 27406 | 12492 | 52 | 33 | 24 | 0 |
| 20_touhoumap.bsp | 19.4 MB | 955 | 7798 | 10868 | 63 | 38 | 55 | 21 |
| 21_cc1.bsp | 9.2 MB | 722 | 3355 | 2194 | 477 | 37 | 134 | 5 |
| 21_cc2.bsp | 13.9 MB | 649 | 7611 | 2224 | 232 | 16 | 155 | 4 |
| 21_cc3.bsp | 13.0 MB | 202 | 5635 | 3162 | 141 | 10 | 8 | 3 |
| 22_other.bsp | 3.1 MB | 122 | 814 | 444 | 5 | 5 | 69 | 2 |
| 22_other2.bsp | 2.9 MB | 189 | 633 | 560 | 2 | 3 | 80 | 2 |
| 22_other3.bsp | 3.3 MB | 73 | 941 | 874 | 3 | 4 | 24 | 3 |
| 23_ash1.bsp | 29.3 MB | 763 | 9179 | 6928 | 144 | 35 | 214 | 11 |
| 23_ash2.bsp | 28.5 MB | 272 | 20475 | 25664 | 62 | 12 | 47 | 18 |
| 23_ash3.bsp | 46.4 MB | 754 | 8721 | 6476 | 58 | 27 | 178 | 10 |
| 23_ash4.bsp | 23.3 MB | 260 | 7214 | 3490 | 12 | 6 | 64 | 8 |
| 23_ash5.bsp | 33.8 MB | 476 | 6872 | 4432 | 18 | 14 | 36 | 14 |
| 24_gensokyo_connection_m1.bsp | 36.4 MB | 185 | 11074 | 5842 | 72 | 23 | 37 | 3 |
| 25_touhoumap_m1_d.bsp | 39.5 MB | 379 | 7711 | 7074 | 45 | 43 | 25 | 18 |
| 25_touhoumap_m2.bsp | 31.5 MB | 1062 | 11751 | 20230 | 132 | 65 | 67 | 27 |
| 25_touhoumap_m3_fake.bsp | 0.2 MB | 7 | 37 | 94 | 1 | 1 | 1 | 0 |
| 26_ls_map1-2.bsp | 43.4 MB | 2030 | 26381 | 25576 | 335 | 71 | 201 | 13 |
| 27_night_megacity_1.bsp | 45.9 MB | 261 | 7592 | 9010 | 43 | 24 | 36 | 14 |
| 27_night_megacity_2.bsp | 48.9 MB | 412 | 9815 | 15328 | 61 | 26 | 122 | 10 |
| 27_night_megacity_3.bsp | 40.6 MB | 285 | 13673 | 23728 | 46 | 37 | 30 | 12 |
| 28_source2_m1.bsp | 32.5 MB | 383 | 9834 | 12536 | 77 | 48 | 110 | 9 |
| 28_source2_m2.bsp | 8.1 MB | 429 | 4093 | 2244 | 7 | 6 | 85 | 8 |
| 28_source2_m3.bsp | 4.7 MB | 425 | 1955 | 1698 | 44 | 16 | 81 | 21 |
| 28_source2_m4.bsp | 26.2 MB | 426 | 8372 | 7832 | 76 | 57 | 101 | 8 |
| 29_l4_shanghai1.bsp | 7.3 MB | 172 | 5604 | 6178 | 1 | 2 | 103 | 7 |
| 29_l4_shanghai2.bsp | 15.4 MB | 53 | 9339 | 6408 | 1 | 1 | 9 | 8 |
| 29_l4_shanghai3.bsp | 12.7 MB | 77 | 8615 | 7314 | 1 | 2 | 11 | 4 |
| 29_l4_shanghai4.bsp | 10.5 MB | 97 | 9131 | 9168 | 2 | 4 | 8 | 17 |
| 30_bh_z_m1.bsp | 25.2 MB | 336 | 16473 | 20432 | 77 | 22 | 6 | 13 |
| 30_bh_z_m2.bsp | 19.6 MB | 119 | 12473 | 11932 | 12 | 13 | 0 | 7 |
| 30_bh_z_m3.bsp | 18.1 MB | 301 | 8859 | 7182 | 46 | 14 | 20 | 6 |
| 30_bh_z_m5.bsp | 3.9 MB | 76 | 1327 | 1608 | 0 | 4 | 2 | 3 |
| 31_hystyria_m1_border.bsp | 19.9 MB | 415 | 4503 | 1486 | 117 | 62 | 29 | 16 |
| 31_hystyria_m2_forest.bsp | 31.9 MB | 320 | 5456 | 4620 | 94 | 65 | 28 | 29 |
| 31_hystyria_m3_base.bsp | 15.3 MB | 356 | 4333 | 3636 | 131 | 43 | 16 | 60 |
| 31_hystyria_m4_village.bsp | 11.3 MB | 215 | 3355 | 2682 | 35 | 23 | 5 | 13 |
| 32_winter.bsp | 14.6 MB | 406 | 7956 | 3072 | 20 | 9 | 59 | 2 |
| 33_landmark.bsp | 14.2 MB | 633 | 5102 | 5116 | 184 | 56 | 32 | 8 |
| 33_landmark2.bsp | 7.3 MB | 631 | 2990 | 3044 | 234 | 47 | 92 | 5 |
| 33_landmark3.bsp | 41.4 MB | 393 | 6171 | 2474 | 152 | 56 | 20 | 8 |
| 33_landmark4.bsp | 12.7 MB | 327 | 4499 | 6630 | 38 | 26 | 40 | 13 |
| 33_street.bsp | 5.3 MB | 150 | 1460 | 1108 | 22 | 23 | 23 | 11 |
| 34_wienerdinner_map.bsp | 14.3 MB | 541 | 4774 | 7344 | 20 | 12 | 28 | 17 |
| 35_enter.bsp | 18.8 MB | 73 | 8044 | 3972 | 7 | 6 | 1 | 10 |
| 35_map2bridge.bsp | 33.7 MB | 108 | 12282 | 7444 | 7 | 6 | 14 | 6 |
| 35_map3citystart.bsp | 37.1 MB | 84 | 16944 | 11752 | 3 | 5 | 8 | 6 |
| 35_map4stadium.bsp | 40.7 MB | 188 | 8846 | 4666 | 29 | 11 | 24 | 13 |
| 35_map5escape.bsp | 7.9 MB | 80 | 4593 | 4668 | 10 | 11 | 12 | 4 |
| 36_dw_complex.bsp | 50.0 MB | 2340 | 19332 | 19192 | 637 | 92 | 416 | 29 |
| 36_dw_final.bsp | 56.5 MB | 1046 | 17753 | 31716 | 311 | 72 | 79 | 16 |
| 36_dw_otherworld.bsp | 59.8 MB | 1575 | 21699 | 20456 | 234 | 44 | 162 | 47 |
| 36_dw_underground.bsp | 46.2 MB | 1790 | 14165 | 17106 | 381 | 79 | 186 | 26 |
| 36_dw_woods.bsp | 43.9 MB | 1089 | 10576 | 33744 | 170 | 69 | 90 | 18 |
| 37_gbt1testmap.bsp | 42.4 MB | 1783 | 18833 | 13060 | 301 | 81 | 207 | 97 |
| 38_lc1m1.bsp | 26.0 MB | 460 | 14390 | 5652 | 180 | 77 | 6 | 15 |
| 39_l4d_groundsofmurk01.bsp | 42.9 MB | 476 | 19927 | 40908 | 106 | 28 | 23 | 15 |
| 39_l4d_groundsofmurk02.bsp | 54.3 MB | 832 | 20823 | 61448 | 225 | 63 | 60 | 27 |
| 39_l4d_groundsofmurk03.bsp | 17.7 MB | 220 | 12598 | 28064 | 37 | 27 | 13 | 14 |

## 二、各图实体分布（前 12）

### 01_upside_down_01.bsp
- BSP 版本 21，实体 1152 个
- `weapon_item_spawn` × 154
- `func_simpleladder` × 146
- `light_spot` × 120（聚光灯）
- `func_breakable` × 70（可破物）
- `move_rope` × 54
- `ambient_generic` × 45
- `light` × 40（点光源）
- `infodecal` × 36
- `logic_relay` × 35（逻辑中继）
- `func_physbox` × 34
- `point_deathfall_camera` × 33
- `env_soundscape` × 28（声景）
- 高频模型：
  - 9 × `models/weapons/melee/w_fireaxe.mdl`
  - 5 × `models/props_junk/garbage_spraypaintcan01a.mdl`
  - 5 × `models/props_fairgrounds/traffic_barrel.mdl`
  - 5 × `models/editor/playerstart.mdl`
  - 4 × `models/w_models/weapons/50cal.mdl`
  - 4 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 3 × `models/props_junk/wood_crate002a.mdl`
  - 3 × `models/props_interiors/airportdeparturerampcontrol01.mdl`

### 01_upside_down_02.bsp
- BSP 版本 21，实体 1104 个
- `weapon_item_spawn` × 170
- `prop_physics` × 125（物理道具）
- `light_spot` × 106（聚光灯）
- `func_breakable` × 105（可破物）
- `light` × 56（点光源）
- `env_soundscape` × 56（声景）
- `info_particle_system` × 43
- `func_simpleladder` × 43
- `prop_dynamic_override` × 33
- `ambient_generic` × 30
- `env_sprite` × 28
- `logic_relay` × 24（逻辑中继）
- 高频模型：
  - 17 × `models/weapons/melee/w_fireaxe.mdl`
  - 17 × `models/props/cs_office/file_box.mdl`
  - 12 × `models/props_fortifications/orange_cone001_reference.mdl`
  - 12 × `models/props_windows/window_industrial.mdl`
  - 8 × `models/props_junk/cardboard_box03.mdl`
  - 8 × `models/editor/playerstart.mdl`
  - 6 × `models/props_vents/ventbreakable01.mdl`
  - 6 × `models/props_junk/cardboard_box04.mdl`

### 01_upside_down_03.bsp
- BSP 版本 21，实体 1961 个
- `weapon_item_spawn` × 578
- `light_spot` × 149（聚光灯）
- `env_sprite` × 146
- `func_breakable` × 109（可破物）
- `weapon_spawn` × 109（武器补给）
- `env_soundscape` × 101（声景）
- `func_brush` × 93（功能刷）
- `light` × 83（点光源）
- `func_simpleladder` × 66
- `prop_physics` × 63（物理道具）
- `info_particle_system` × 52
- `weapon_melee_spawn` × 45
- 高频模型：
  - 44 × `models/weapons/melee/w_fireaxe.mdl`
  - 22 × `models/props_windows/window_industrial.mdl`
  - 11 × `models/editor/spot.mdl`
  - 10 × `models/props/cs_office/file_box.mdl`
  - 10 × `models/editor/playerstart.mdl`
  - 8 × `models/props_industrial/brickpallets.mdl`
  - 4 × `models/props_junk/metal_paintcan001a.mdl`
  - 4 × `models/props_lab/monitor01a.mdl`

### 02_upside_down_01.bsp
- BSP 版本 21，实体 1311 个
- `weapon_item_spawn` × 154
- `func_simpleladder` × 149
- `light_spot` × 122（聚光灯）
- `func_breakable` × 91（可破物）
- `move_rope` × 58
- `ambient_generic` × 52
- `light` × 49（点光源）
- `env_sprite` × 47
- `infodecal` × 38
- `func_physbox` × 37
- `logic_relay` × 36（逻辑中继）
- `point_deathfall_camera` × 33
- 高频模型：
  - 16 × `models/editor/playerstart.mdl`
  - 11 × `models/weapons/melee/w_fireaxe.mdl`
  - 6 × `models/editor/axis_helper_thick.mdl`
  - 5 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 5 × `models/props_junk/garbage_spraypaintcan01a.mdl`
  - 5 × `models/props_fairgrounds/traffic_barrel.mdl`
  - 4 × `models/w_models/weapons/50cal.mdl`
  - 3 × `models/props_junk/wood_crate002a.mdl`

### 02_upside_down_02.bsp
- BSP 版本 21，实体 1322 个
- `weapon_item_spawn` × 170
- `prop_physics` × 138（物理道具）
- `light_spot` × 112（聚光灯）
- `func_breakable` × 109（可破物）
- `light` × 72（点光源）
- `env_sprite` × 70
- `env_soundscape` × 58（声景）
- `ambient_generic` × 53
- `prop_dynamic_override` × 48
- `func_simpleladder` × 45
- `prop_dynamic` × 42（动态道具）
- `info_particle_system` × 39
- 高频模型：
  - 19 × `models/propper/upsidedown/invisibleplatform_128.mdl`
  - 17 × `models/props/cs_office/file_box.mdl`
  - 16 × `models/weapons/melee/w_fireaxe.mdl`
  - 14 × `models/propper/upsidedown/exp_pipe_small_full01.mdl`
  - 12 × `models/props_fortifications/orange_cone001_reference.mdl`
  - 12 × `models/props_windows/window_industrial.mdl`
  - 12 × `models/editor/playerstart.mdl`
  - 10 × `models/props_industrial/pallet_barrels_water01_single.mdl`

### 02_upside_down_03.bsp
- BSP 版本 21，实体 1753 个
- `weapon_item_spawn` × 335
- `env_sprite` × 204
- `env_soundscape` × 188（声景）
- `func_brush` × 140（功能刷）
- `light_spot` × 135（聚光灯）
- `weapon_spawn` × 78（武器补给）
- `func_breakable` × 75（可破物）
- `prop_physics` × 72（物理道具）
- `func_simpleladder` × 62
- `light` × 45（点光源）
- `weapon_melee_spawn` × 39
- `weapon_first_aid_kit_spawn` × 36（医疗包）
- 高频模型：
  - 36 × `models/weapons/melee/w_fireaxe.mdl`
  - 22 × `models/editor/playerstart.mdl`
  - 20 × `models/props_windows/window_industrial.mdl`
  - 14 × `models/propper/upsidedown/exp_pipe_full01.mdl`
  - 12 × `models/propper/upsidedown/exp_pipe_small_full01.mdl`
  - 10 × `models/props/cs_office/file_box.mdl`
  - 10 × `models/props_urban/skylight.mdl`
  - 8 × `models/props/terror/ammo_stack.mdl`

### 02_upside_down_04.bsp
- BSP 版本 21，实体 2422 个
- `weapon_item_spawn` × 380
- `light_spot` × 319（聚光灯）
- `func_simpleladder` × 299
- `light` × 243（点光源）
- `weapon_spawn` × 104（武器补给）
- `env_entity_maker` × 104
- `func_breakable` × 84（可破物）
- `env_soundscape` × 73（声景）
- `env_sprite` × 65
- `weapon_melee_spawn` × 52
- `func_movelinear` × 46
- `prop_fuel_barrel` × 36
- 高频模型：
  - 52 × `models/weapons/melee/w_fireaxe.mdl`
  - 32 × `models/editor/playerstart.mdl`
  - 24 × `models/propper/upsidedown/dev_doorLatch.mdl`
  - 23 × `models/propper/upsidedown/exp_pipe_small_full01.mdl`
  - 19 × `models/props/terror/ammo_stack.mdl`
  - 13 × `models/propper/upsidedown/exp_pipe_full01.mdl`
  - 5 × `models/props_junk/wood_crate002a.mdl`
  - 5 × `models/props_street/electrical_box01.mdl`

### 02_usd_propzoo2.bsp
- BSP 版本 21，实体 2 个
- `worldspawn` × 1
- `light_environment` × 1

### 03_upside_down_01.bsp
- BSP 版本 21，实体 1283 个
- `weapon_item_spawn` × 154
- `func_simpleladder` × 151
- `light_spot` × 122（聚光灯）
- `func_breakable` × 91（可破物）
- `move_rope` × 58
- `ambient_generic` × 52
- `light` × 49（点光源）
- `env_sprite` × 47
- `infodecal` × 38
- `func_physbox` × 37
- `logic_relay` × 36（逻辑中继）
- `prop_dynamic` × 31（动态道具）
- 高频模型：
  - 16 × `models/editor/playerstart.mdl`
  - 11 × `models/weapons/melee/w_fireaxe.mdl`
  - 6 × `models/editor/axis_helper_thick.mdl`
  - 5 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 5 × `models/props_junk/garbage_spraypaintcan01a.mdl`
  - 5 × `models/props_fairgrounds/traffic_barrel.mdl`
  - 4 × `models/w_models/weapons/50cal.mdl`
  - 4 × `models/props_vents/ventbreakable01.mdl`

### 03_upside_down_02.bsp
- BSP 版本 21，实体 1330 个
- `weapon_item_spawn` × 170
- `prop_physics` × 138（物理道具）
- `light_spot` × 112（聚光灯）
- `func_breakable` × 109（可破物）
- `light` × 74（点光源）
- `env_sprite` × 70
- `env_soundscape` × 58（声景）
- `ambient_generic` × 53
- `prop_dynamic_override` × 50
- `func_simpleladder` × 45
- `info_particle_system` × 41
- `prop_dynamic` × 40（动态道具）
- 高频模型：
  - 19 × `models/propper/upsidedown/invisibleplatform_128.mdl`
  - 17 × `models/props/cs_office/file_box.mdl`
  - 16 × `models/weapons/melee/w_fireaxe.mdl`
  - 15 × `models/propper/upsidedown/exp_pipe_small_full01.mdl`
  - 12 × `models/props_fortifications/orange_cone001_reference.mdl`
  - 12 × `models/props_windows/window_industrial.mdl`
  - 12 × `models/editor/playerstart.mdl`
  - 10 × `models/props_industrial/pallet_barrels_water01_single.mdl`

### 03_upside_down_03.bsp
- BSP 版本 21，实体 1771 个
- `weapon_item_spawn` × 335
- `env_sprite` × 204
- `env_soundscape` × 188（声景）
- `func_brush` × 142（功能刷）
- `light_spot` × 137（聚光灯）
- `weapon_spawn` × 78（武器补给）
- `func_breakable` × 74（可破物）
- `prop_physics` × 72（物理道具）
- `func_simpleladder` × 62
- `light` × 46（点光源）
- `weapon_melee_spawn` × 39
- `weapon_first_aid_kit_spawn` × 36（医疗包）
- 高频模型：
  - 36 × `models/weapons/melee/w_fireaxe.mdl`
  - 30 × `models/editor/playerstart.mdl`
  - 20 × `models/props_windows/window_industrial.mdl`
  - 14 × `models/propper/upsidedown/exp_pipe_full01.mdl`
  - 12 × `models/propper/upsidedown/exp_pipe_small_full01.mdl`
  - 10 × `models/props/cs_office/file_box.mdl`
  - 10 × `models/props_urban/skylight.mdl`
  - 8 × `models/props/terror/ammo_stack.mdl`

### 03_upside_down_04.bsp
- BSP 版本 21，实体 1988 个
- `light_spot` × 292（聚光灯）
- `light` × 218（点光源）
- `env_sprite` × 186
- `env_soundscape` × 95（声景）
- `func_simpleladder` × 93
- `weapon_item_spawn` × 92
- `info_particle_target` × 86
- `info_particle_system` × 75
- `prop_fuel_barrel` × 69
- `func_breakable` × 66（可破物）
- `prop_dynamic` × 65（动态道具）
- `weapon_spawn` × 49（武器补给）
- 高频模型：
  - 45 × `models/propper/upsidedown/exp_pipe_small_full01.mdl`
  - 32 × `models/editor/spot.mdl`
  - 29 × `models/weapons/melee/w_fireaxe.mdl`
  - 24 × `models/propper/upsidedown/exp_pipe_full01.mdl`
  - 24 × `models/editor/playerstart.mdl`
  - 7 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 5 × `models/props/terror/ammo_stack.mdl`
  - 5 × `models/props_industrial/pallet_barrels_water01_single.mdl`

### 03_upside_down_05.bsp
- BSP 版本 21，实体 1913 个
- `light` × 239（点光源）
- `env_sprite` × 192
- `weapon_item_spawn` × 166
- `light_spot` × 154（聚光灯）
- `prop_physics` × 90（物理道具）
- `env_soundscape` × 90（声景）
- `weapon_spawn` × 72（武器补给）
- `prop_dynamic` × 67（动态道具）
- `ambient_generic` × 63
- `func_brush` × 59（功能刷）
- `func_simpleladder` × 48
- `prop_fuel_barrel` × 47
- 高频模型：
  - 38 × `models/weapons/melee/w_fireaxe.mdl`
  - 36 × `models/propper/upsidedown/exp_pipe_small_full01.mdl`
  - 32 × `models/editor/playerstart.mdl`
  - 28 × `models/propper/upsidedown/hotmetaldevblock_02.mdl`
  - 17 × `models/props_junk/garbage_beercan01a.mdl`
  - 16 × `models/props/cs_office/light_inset.mdl`
  - 14 × `models/propper/upsidedown/museum_smallerTrain.mdl`
  - 11 × `models/propper/upsidedown/exp_pipe_full01.mdl`

### 03_upside_down_06.bsp
- BSP 版本 21，实体 29 个
- `prop_dynamic` × 10（动态道具）
- `light` × 4（点光源）
- `light_spot` × 4（聚光灯）
- `worldspawn` × 1
- `info_landmark` × 1
- `env_soundscape` × 1（声景）
- `prop_door_rotating_checkpoint` × 1
- `env_sprite` × 1
- `trigger_multiple` × 1（多次触发）
- `info_director` × 1（AI 导演）
- `info_player_start` × 1（玩家起点）
- `trigger_finale` × 1
- 高频模型：
  - 10 × `models/survivors/info_ellis.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/props_fairgrounds/mr_mustachio.mdl`

### 04_fct_k1a1.bsp
- BSP 版本 21，实体 425 个
- `func_brush` × 132（功能刷）
- `trigger_multiple` × 36（多次触发）
- `point_template` × 34（模板）
- `math_counter` × 29
- `logic_relay` × 27（逻辑中继）
- `ambient_generic` × 24
- `prop_dynamic` × 21（动态道具）
- `prop_physics` × 15（物理道具）
- `light` × 12（点光源）
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `path_track` × 8
- `weapon_spawn` × 8（武器补给）
- 高频模型：
  - 8 × `models/props/terror/ammo_stack.mdl`
  - 7 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/props_junk/garbage_beancan01a.mdl`
  - 6 × `models/props_junk/garbage_metalcan002a.mdl`
  - 3 × `models/props_interiors/waterbottle.mdl`
  - 2 × `models/kk/gtfo/sc1/g_prop_vehicle_forklift_medium_001_0.mdl`
  - 2 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 2 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`

### 04_fct_k1b1.bsp
- BSP 版本 21，实体 413 个
- `func_brush` × 94（功能刷）
- `prop_physics` × 43（物理道具）
- `trigger_multiple` × 26（多次触发）
- `point_template` × 17（模板）
- `light_spot` × 15（聚光灯）
- `logic_relay` × 15（逻辑中继）
- `math_counter` × 15
- `ambient_generic` × 15
- `func_areaportal` × 15
- `func_simpleladder` × 14
- `prop_dynamic` × 13（动态道具）
- `env_soundscape` × 12（声景）
- 高频模型：
  - 7 × `models/props_vehicles/police_car_rural.mdl`
  - 7 × `models/props/terror/ammo_stack.mdl`
  - 7 × `models/weapons/melee/w_fireaxe.mdl`
  - 6 × `models/props_junk/garbage_beancan01a.mdl`
  - 6 × `models/props_junk/garbage_metalcan002a.mdl`
  - 6 × `models/props_junk/wood_crate001a.mdl`
  - 4 × `models/props_equipment/oxygentank01.mdl`
  - 3 × `models/props_interiors/waterbottle.mdl`

### 04_fct_k1c1.bsp
- BSP 版本 21，实体 400 个
- `func_brush` × 102（功能刷）
- `func_simpleladder` × 29
- `trigger_multiple` × 26（多次触发）
- `light` × 22（点光源）
- `prop_door_rotating` × 18（旋转门）
- `weapon_spawn` × 18（武器补给）
- `point_template` × 17（模板）
- `math_counter` × 16
- `logic_relay` × 15（逻辑中继）
- `weapon_melee_spawn` × 12
- `env_sprite` × 10
- `light_spot` × 10（聚光灯）
- 高频模型：
  - 16 × `models/props/terror/ammo_stack.mdl`
  - 12 × `models/weapons/melee/w_fireaxe.mdl`
  - 9 × `models/props_doors/doormainmetal01.mdl`
  - 8 × `models/props_downtown/metal_door_112.mdl`
  - 4 × `models/props_junk/propanecanister001a.mdl`
  - 2 × `models/props_vehicles/police_car_rural.mdl`
  - 2 × `models/kk/gtfo/sc1/g_prop_vehicle_forklift_medium_001_0.mdl`
  - 2 × `models/props_junk/gascan001a.mdl`

### 04_fct_k1d1.bsp
- BSP 版本 21，实体 876 个
- `prop_dynamic` × 241（动态道具）
- `func_brush` × 141（功能刷）
- `trigger_multiple` × 82（多次触发）
- `point_template` × 53（模板）
- `light` × 46（点光源）
- `logic_relay` × 46（逻辑中继）
- `math_counter` × 44
- `func_simpleladder` × 33
- `ambient_generic` × 26
- `path_track` × 24
- `func_areaportal` × 16
- `weapon_first_aid_kit_spawn` × 13（医疗包）
- 高频模型：
  - 11 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 7 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/kk/gtfo/sc1/g_hazardscreen_1.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoorframe_2.mdl`
  - 2 × `models/kk/gtfo/sc1/g_doorblade_4x4.mdl`
  - 2 × `models/props_junk/gascan001a.mdl`

### 04_fct_k1d2.bsp
- BSP 版本 21，实体 1106 个
- `func_brush` × 303（功能刷）
- `prop_dynamic` × 240（动态道具）
- `trigger_multiple` × 105（多次触发）
- `point_template` × 77（模板）
- `logic_relay` × 61（逻辑中继）
- `math_counter` × 56
- `func_simpleladder` × 26
- `path_track` × 24
- `func_button_timed` × 21
- `env_sprite` × 17
- `light_spot` × 17（聚光灯）
- `ambient_generic` × 16
- 高频模型：
  - 7 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 6 × `models/kk/gtfo/sc1/g_hazardscreen_1.mdl`
  - 6 × `models/kk/gtfo/sc1/g_generator_cell_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoorframe_2.mdl`
  - 4 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 4 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`
  - 4 × `models/props/terror/ammo_stack.mdl`

### 04_fct_k1d3.bsp
- BSP 版本 21，实体 612 个
- `func_brush` × 231（功能刷）
- `trigger_multiple` × 52（多次触发）
- `prop_dynamic` × 50（动态道具）
- `light` × 38（点光源）
- `point_template` × 32（模板）
- `func_simpleladder` × 28
- `logic_relay` × 28（逻辑中继）
- `math_counter` × 27
- `func_button` × 15（按钮）
- `weapon_first_aid_kit_spawn` × 12（医疗包）
- `ambient_generic` × 10
- `func_door` × 8（滑门）
- 高频模型：
  - 21 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/props/cs_office/cardboard_box01.mdl`
  - 6 × `models/kk/gtfo/sc1/g_env_weakdoor_rollerframe_8x4_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_doorblade_4x4.mdl`
  - 4 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 4 × `models/kk/gtfo/sc1/g_doorblade_8x4_blade_1_0.mdl`
  - 4 × `models/kk/gtfo/sc1/g_env_weakdoor_rollerframe_4x4_0.mdl`
  - 4 × `models/weapons/melee/w_fireaxe.mdl`

### 04_fct_k1e1.bsp
- BSP 版本 21，实体 783 个
- `prop_dynamic` × 138（动态道具）
- `func_brush` × 101（功能刷）
- `func_simpleladder` × 55
- `logic_relay` × 46（逻辑中继）
- `path_track` × 38
- `point_template` × 37（模板）
- `light` × 36（点光源）
- `trigger_multiple` × 36（多次触发）
- `math_counter` × 35
- `ambient_generic` × 26
- `func_button` × 22（按钮）
- `func_areaportal` × 22
- 高频模型：
  - 20 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 15 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 9 × `models/props/cs_office/cardboard_box01.mdl`
  - 8 × `models/kk/gtfo/sc1/g_doorblade_8x4_blade_1_0.mdl`
  - 8 × `models/kk/gtfo/sc1/g_hazardscreen_1.mdl`
  - 6 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`
  - 6 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 6 × `models/kk/gtfo/sc1/g_securitydoorframe_2.mdl`

### 04_m_fct_k1a1_hard.bsp
- BSP 版本 21，实体 425 个
- `func_brush` × 132（功能刷）
- `trigger_multiple` × 36（多次触发）
- `point_template` × 34（模板）
- `math_counter` × 29
- `logic_relay` × 27（逻辑中继）
- `ambient_generic` × 24
- `prop_dynamic` × 21（动态道具）
- `prop_physics` × 15（物理道具）
- `light` × 12（点光源）
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `path_track` × 8
- `weapon_spawn` × 8（武器补给）
- 高频模型：
  - 8 × `models/props/terror/ammo_stack.mdl`
  - 7 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/props_junk/garbage_beancan01a.mdl`
  - 6 × `models/props_junk/garbage_metalcan002a.mdl`
  - 3 × `models/props_interiors/waterbottle.mdl`
  - 2 × `models/kk/gtfo/sc1/g_prop_vehicle_forklift_medium_001_0.mdl`
  - 2 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 2 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`

### 04_m_fct_k1b1_hard.bsp
- BSP 版本 21，实体 413 个
- `func_brush` × 94（功能刷）
- `prop_physics` × 43（物理道具）
- `trigger_multiple` × 26（多次触发）
- `point_template` × 17（模板）
- `light_spot` × 15（聚光灯）
- `logic_relay` × 15（逻辑中继）
- `math_counter` × 15
- `ambient_generic` × 15
- `func_areaportal` × 15
- `func_simpleladder` × 14
- `prop_dynamic` × 13（动态道具）
- `env_soundscape` × 12（声景）
- 高频模型：
  - 7 × `models/props_vehicles/police_car_rural.mdl`
  - 7 × `models/props/terror/ammo_stack.mdl`
  - 7 × `models/weapons/melee/w_fireaxe.mdl`
  - 6 × `models/props_junk/garbage_beancan01a.mdl`
  - 6 × `models/props_junk/garbage_metalcan002a.mdl`
  - 6 × `models/props_junk/wood_crate001a.mdl`
  - 4 × `models/props_equipment/oxygentank01.mdl`
  - 3 × `models/props_interiors/waterbottle.mdl`

### 04_m_fct_k1c1_hard.bsp
- BSP 版本 21，实体 400 个
- `func_brush` × 102（功能刷）
- `func_simpleladder` × 29
- `trigger_multiple` × 26（多次触发）
- `light` × 22（点光源）
- `prop_door_rotating` × 18（旋转门）
- `weapon_spawn` × 18（武器补给）
- `point_template` × 17（模板）
- `math_counter` × 16
- `logic_relay` × 15（逻辑中继）
- `weapon_melee_spawn` × 12
- `env_sprite` × 10
- `light_spot` × 10（聚光灯）
- 高频模型：
  - 16 × `models/props/terror/ammo_stack.mdl`
  - 12 × `models/weapons/melee/w_fireaxe.mdl`
  - 9 × `models/props_doors/doormainmetal01.mdl`
  - 8 × `models/props_downtown/metal_door_112.mdl`
  - 4 × `models/props_junk/propanecanister001a.mdl`
  - 2 × `models/props_vehicles/police_car_rural.mdl`
  - 2 × `models/kk/gtfo/sc1/g_prop_vehicle_forklift_medium_001_0.mdl`
  - 2 × `models/props_junk/gascan001a.mdl`

### 04_m_fct_k1d1_hard.bsp
- BSP 版本 21，实体 876 个
- `prop_dynamic` × 241（动态道具）
- `func_brush` × 141（功能刷）
- `trigger_multiple` × 82（多次触发）
- `point_template` × 53（模板）
- `light` × 46（点光源）
- `logic_relay` × 46（逻辑中继）
- `math_counter` × 44
- `func_simpleladder` × 33
- `ambient_generic` × 26
- `path_track` × 24
- `func_areaportal` × 16
- `weapon_first_aid_kit_spawn` × 13（医疗包）
- 高频模型：
  - 11 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 7 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/kk/gtfo/sc1/g_hazardscreen_1.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoorframe_2.mdl`
  - 2 × `models/kk/gtfo/sc1/g_doorblade_4x4.mdl`
  - 2 × `models/props_junk/gascan001a.mdl`

### 04_m_fct_k1d2_hard.bsp
- BSP 版本 21，实体 1106 个
- `func_brush` × 303（功能刷）
- `prop_dynamic` × 240（动态道具）
- `trigger_multiple` × 105（多次触发）
- `point_template` × 77（模板）
- `logic_relay` × 61（逻辑中继）
- `math_counter` × 56
- `func_simpleladder` × 26
- `path_track` × 24
- `func_button_timed` × 21
- `env_sprite` × 17
- `light_spot` × 17（聚光灯）
- `ambient_generic` × 16
- 高频模型：
  - 7 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 6 × `models/kk/gtfo/sc1/g_hazardscreen_1.mdl`
  - 6 × `models/kk/gtfo/sc1/g_generator_cell_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_securitydoorframe_2.mdl`
  - 4 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 4 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`
  - 4 × `models/props/terror/ammo_stack.mdl`

### 04_m_fct_k1d3_hard.bsp
- BSP 版本 21，实体 612 个
- `func_brush` × 231（功能刷）
- `trigger_multiple` × 52（多次触发）
- `prop_dynamic` × 50（动态道具）
- `light` × 38（点光源）
- `point_template` × 32（模板）
- `func_simpleladder` × 28
- `logic_relay` × 28（逻辑中继）
- `math_counter` × 27
- `func_button` × 15（按钮）
- `weapon_first_aid_kit_spawn` × 12（医疗包）
- `ambient_generic` × 10
- `func_door` × 8（滑门）
- 高频模型：
  - 21 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 6 × `models/props/cs_office/cardboard_box01.mdl`
  - 6 × `models/kk/gtfo/sc1/g_env_weakdoor_rollerframe_8x4_0.mdl`
  - 5 × `models/kk/gtfo/sc1/g_doorblade_4x4.mdl`
  - 4 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 4 × `models/kk/gtfo/sc1/g_doorblade_8x4_blade_1_0.mdl`
  - 4 × `models/kk/gtfo/sc1/g_env_weakdoor_rollerframe_4x4_0.mdl`
  - 4 × `models/weapons/melee/w_fireaxe.mdl`

### 04_m_fct_k1e1_hard.bsp
- BSP 版本 21，实体 783 个
- `prop_dynamic` × 138（动态道具）
- `func_brush` × 101（功能刷）
- `func_simpleladder` × 55
- `logic_relay` × 46（逻辑中继）
- `path_track` × 38
- `point_template` × 37（模板）
- `light` × 36（点光源）
- `trigger_multiple` × 36（多次触发）
- `math_counter` × 35
- `ambient_generic` × 26
- `func_button` × 22（按钮）
- `func_areaportal` × 22
- 高频模型：
  - 20 × `models/kk/gtfo/sc1/g_main_12.mdl`
  - 15 × `models/kk/gtfo/sc1/g_ammopack.mdl`
  - 9 × `models/props/cs_office/cardboard_box01.mdl`
  - 8 × `models/kk/gtfo/sc1/g_doorblade_8x4_blade_1_0.mdl`
  - 8 × `models/kk/gtfo/sc1/g_hazardscreen_1.mdl`
  - 6 × `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl`
  - 6 × `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl`
  - 6 × `models/kk/gtfo/sc1/g_securitydoorframe_2.mdl`

### 05_lf1_one_backrooms.bsp
- BSP 版本 21，实体 1068 个
- `light_spot` × 418（聚光灯）
- `light` × 283（点光源）
- `prop_dynamic_override` × 63
- `prop_dynamic` × 40（动态道具）
- `prop_ragdoll` × 24
- `trigger_soundscape` × 23
- `func_simpleladder` × 21
- `prop_physics` × 20（物理道具）
- `func_rotating` × 18
- `weapon_item_spawn` × 15
- `ambient_generic` × 13
- `infodecal` × 12
- 高频模型：
  - 24 × `models/props/de_nuke/hr_nuke/wires_001/wires_002b_64.mdl`
  - 18 × `models/async_gen_mid001a.mdl`
  - 14 × `models/props/threshold/outpost_ceilinglight.mdl`
  - 8 × `models/infected/common_male_ceda_l4d1.mdl`
  - 6 × `models/props_downtown/metal_door_112.mdl`
  - 6 × `models/infected/common_male_ceda.mdl`
  - 5 × `models/weapons/melee/w_fireaxe.mdl`
  - 4 × `models/props_downtown/metal_door_112_static.mdl`

### 05_lf2_two_backrooms.bsp
- BSP 版本 21，实体 591 个
- `light_spot` × 232（聚光灯）
- `light` × 120（点光源）
- `func_physbox` × 46
- `func_simpleladder` × 18
- `weapon_scavenge_item_spawn` × 17
- `infodecal` × 14
- `prop_dynamic` × 10（动态道具）
- `weapon_item_spawn` × 10
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `weapon_ammo_spawn` × 8（弹药）
- `trigger_soundscape` × 7
- `ambient_generic` × 6
- 高频模型：
  - 17 × `models/props_junk/gascan001a.mdl`
  - 8 × `models/ff2_pool_bar001a.mdl`
  - 5 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props_debris/rebar_cluster001b.mdl`
  - 2 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/props_debris/rebar_cluster001a.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`

### 05_lf3_three_poolrooms.bsp
- BSP 版本 21，实体 348 个
- `light` × 138（点光源）
- `light_spot` × 83（聚光灯）
- `func_simpleladder` × 31
- `weapon_item_spawn` × 18
- `prop_dynamic` × 13（动态道具）
- `weapon_spawn` × 11（武器补给）
- `trigger_soundscape` × 5
- `info_survivor_position` × 4
- `env_instructor_hint` × 3
- `logic_timer` × 3
- `shadow_control` × 2
- `env_tonemap_controller` × 2
- 高频模型：
  - 10 × `models/jimonions/effects/vol_light_smallgrate.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/doorfreezer01.mdl`
  - 1 × `models/props_unique/generator_switch_01.mdl`
  - 1 × `models/props_interiors/medicalcabinet02.mdl`
  - 1 × `models/props_pipes/pipecluster16d_003a.mdl`

### 05_lf4_unknown.bsp
- BSP 版本 21，实体 1108 个
- `prop_physics` × 656（物理道具）
- `light` × 176（点光源）
- `prop_door_rotating` × 140（旋转门）
- `func_physbox` × 18
- `weapon_item_spawn` × 18
- `env_sprite` × 8
- `func_button` × 6（按钮）
- `func_brush` × 6（功能刷）
- `weapon_melee_spawn` × 5
- `info_survivor_position` × 4
- `env_fog_controller` × 4
- `trigger_multiple` × 4（多次触发）
- 高频模型：
  - 253 × `models/props_lab/bindergraylabel01a.mdl`
  - 110 × `models/props_lab/binderbluelabel.mdl`
  - 102 × `models/props/de_nuke/hr_nuke/metal_door_001/metal_door_001.mdl`
  - 98 × `models/props_lab/binderredlabel.mdl`
  - 84 × `models/props_lab/bindergreen.mdl`
  - 38 × `models/props_downtown/metal_door_112.mdl`
  - 30 × `models/props_c17/computer01_keyboard.mdl`
  - 30 × `models/props_lab/monitor02.mdl`

### 05_lf5_end.bsp
- BSP 版本 21，实体 538 个
- `prop_physics` × 232（物理道具）
- `light` × 89（点光源）
- `prop_dynamic` × 38（动态道具）
- `weapon_item_spawn` × 24
- `func_simpleladder` × 18
- `func_breakable` × 14（可破物）
- `weapon_first_aid_kit` × 12
- `weapon_spawn` × 7（武器补给）
- `weapon_defibrillator_spawn` × 6
- `prop_door_rotating` × 5（旋转门）
- `env_fire` × 4
- `weapon_ammo_spawn` × 4（弹药）
- 高频模型：
  - 64 × `models/props_lab/bindergraylabel01a.mdl`
  - 37 × `models/props_lab/monitor02.mdl`
  - 31 × `models/props_lab/binderbluelabel.mdl`
  - 30 × `models/props_c17/computer01_keyboard.mdl`
  - 25 × `models/props_lab/binderredlabel.mdl`
  - 20 × `models/props_lab/harddrive02.mdl`
  - 15 × `models/props_lab/bindergreen.mdl`
  - 10 × `models/props/de_prodigy/concretebags.mdl`

### 06_l4d_find_gnome_1.bsp
- BSP 版本 21，实体 393 个
- `infodecal` × 61
- `prop_physics` × 30（物理道具）
- `env_sprite` × 30
- `weapon_item_spawn` × 27
- `light_spot` × 24（聚光灯）
- `prop_dynamic_override` × 24
- `prop_dynamic` × 18（动态道具）
- `weapon_ammo_spawn` × 12（弹药）
- `light` × 12（点光源）
- `weapon_first_aid_kit_spawn` × 10（医疗包）
- `path_track` × 10
- `ambient_generic` × 9
- 高频模型：
  - 10 × `models/props/terror/ammo_stack.mdl`
  - 6 × `models/props_interiors/foldingchair.mdl`
  - 3 × `models/props_junk/garbage_beancan01a.mdl`
  - 3 × `models/props/terror/incendiary_ammo.mdl`
  - 3 × `models/w_models/weapons/w_eq_incendiary_ammopack.mdl`
  - 3 × `models/w_models/weapons/w_eq_explosive_ammopack.mdl`
  - 3 × `models/props/terror/exploding_ammo.mdl`
  - 3 × `models/props_crates/supply_crate01.mdl`

### 06_l4d_find_gnome_2.bsp
- BSP 版本 21，实体 738 个
- `infodecal` × 150
- `light` × 110（点光源）
- `prop_physics` × 108（物理道具）
- `prop_dynamic` × 105（动态道具）
- `prop_door_rotating` × 38（旋转门）
- `weapon_pistol_spawn` × 31（手枪补给）
- `light_spot` × 17（聚光灯）
- `weapon_pipe_bomb_spawn` × 16
- `weapon_first_aid_kit_spawn` × 15（医疗包）
- `env_sprite` × 14
- `weapon_molotov_spawn` × 14
- `weapon_ammo_spawn` × 9（弹药）
- 高频模型：
  - 94 × `models/props_lighting/light_shop.mdl`
  - 24 × `models/w_models/weapons/w_pistol_1911.mdl`
  - 19 × `models/props_interiors/chair_cafeteria.mdl`
  - 10 × `models/props_interiors/chair_office2.mdl`
  - 10 × `models/props/cs_office/computer_caseb.mdl`
  - 10 × `models/props_interiors/computer_monitor.mdl`
  - 10 × `models/props/cs_office/computer_mouse.mdl`
  - 10 × `models/props_interiors/computer_keyboard.mdl`

### 06_l4d_find_gnome_3.bsp
- BSP 版本 21，实体 403 个
- `light` × 45（点光源）
- `prop_dynamic` × 39（动态道具）
- `prop_physics` × 26（物理道具）
- `light_spot` × 20（聚光灯）
- `env_sprite` × 18
- `env_soundscape` × 18（声景）
- `prop_door_rotating` × 17（旋转门）
- `weapon_item_spawn` × 15
- `weapon_spawn` × 12（武器补给）
- `weapon_first_aid_kit_spawn` × 12（医疗包）
- `infodecal` × 12
- `ambient_generic` × 10
- 高频模型：
  - 20 × `models/props_lighting/light_shop.mdl`
  - 9 × `models/editor/playerstart.mdl`
  - 8 × `models/weapons/melee/w_fireaxe.mdl`
  - 7 × `models/props/terror/ammo_stack.mdl`
  - 6 × `models/props_doors/doormain_rural01.mdl`
  - 4 × `models/props/terror/incendiary_ammo.mdl`
  - 4 × `models/w_models/weapons/w_eq_incendiary_ammopack.mdl`
  - 4 × `models/w_models/weapons/w_eq_explosive_ammopack.mdl`

### 07_hellishjourney01.bsp
- BSP 版本 21，实体 806 个
- `prop_physics` × 174（物理道具）
- `prop_dynamic` × 72（动态道具）
- `prop_door_rotating` × 49（旋转门）
- `env_sprite` × 48
- `light` × 48（点光源）
- `infodecal` × 48
- `prop_dynamic_override` × 32
- `func_simpleladder` × 31
- `trigger_soundscape` × 28
- `weapon_item_spawn` × 27
- `ambient_generic` × 23
- `info_survivor_rescue` × 23
- 高频模型：
  - 24 × `models/editor/playerstart.mdl`
  - 23 × `models/props_windows/window_industrial.mdl`
  - 21 × `models/props_doors/doormain01.mdl`
  - 16 × `models/props_interiors/chair_cafeteria_atrium.mdl`
  - 11 × `models/props_interiors/table_bedside.mdl`
  - 9 × `models/props_interiors/lamp_table01.mdl`
  - 9 × `models/props_windows/window_farmhouse_small_frame.mdl`
  - 8 × `models/props_interiors/medicinecabinet01_mirror.mdl`

### 07_hellishjourney01_l4d2.bsp
- BSP 版本 21，实体 728 个
- `prop_physics` × 175（物理道具）
- `prop_dynamic` × 72（动态道具）
- `infodecal` × 48
- `prop_door_rotating` × 46（旋转门）
- `prop_dynamic_override` × 31
- `func_simpleladder` × 31
- `trigger_soundscape` × 28
- `weapon_item_spawn` × 27
- `logic_choreographed_scene` × 26
- `info_survivor_rescue` × 23
- `ambient_generic` × 16
- `env_sprite` × 16
- 高频模型：
  - 24 × `models/editor/playerstart.mdl`
  - 23 × `models/props_windows/window_industrial.mdl`
  - 19 × `models/props_doors/doormain01.mdl`
  - 16 × `models/props_interiors/chair_cafeteria_atrium.mdl`
  - 11 × `models/props_interiors/table_bedside.mdl`
  - 9 × `models/props_interiors/lamp_table01.mdl`
  - 9 × `models/props_windows/window_farmhouse_small_frame.mdl`
  - 8 × `models/props_interiors/medicinecabinet01_mirror.mdl`

### 07_hellishjourney01_overhaul.bsp
- BSP 版本 21，实体 436 个
- `prop_physics` × 152（物理道具）
- `infodecal` × 33
- `prop_door_rotating` × 30（旋转门）
- `prop_dynamic_override` × 25
- `light` × 19（点光源）
- `weapon_item_spawn` × 16
- `info_survivor_rescue` × 16
- `logic_choreographed_scene` × 16
- `env_sprite` × 14
- `weapon_spawn` × 14（武器补给）
- `weapon_melee_spawn` × 9
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- 高频模型：
  - 43 × `models/props_windows/window_industrial.mdl`
  - 31 × `models/props_windows/window_industrial_frame.mdl`
  - 24 × `models/props_windows/window_farmhouse_small_frame.mdl`
  - 16 × `models/editor/playerstart.mdl`
  - 10 × `models/props_downtown/door_interior_112_01.mdl`
  - 9 × `models/props_doors/doormain_rural01.mdl`
  - 8 × `models/props_urban/plastic_chair001.mdl`
  - 8 × `models/props_doors/doormain01.mdl`

### 07_hellishjourney02.bsp
- BSP 版本 21，实体 421 个
- `prop_physics` × 136（物理道具）
- `prop_dynamic` × 37（动态道具）
- `light` × 28（点光源）
- `env_sprite` × 23
- `infodecal` × 20
- `ambient_generic` × 19
- `prop_door_rotating` × 17（旋转门）
- `weapon_spawn` × 11（武器补给）
- `info_survivor_position` × 8
- `prop_dynamic_override` × 7
- `func_areaportalwindow` × 7
- `func_brush` × 7（功能刷）
- 高频模型：
  - 32 × `models/props_interiors/chair_thonet.mdl`
  - 18 × `models/props_windows/window_industrial.mdl`
  - 16 × `models/props_c17/furniturechair001a.mdl`
  - 12 × `models/props_interiors/table_motel.mdl`
  - 9 × `models/props_downtown/metal_door_112.mdl`
  - 9 × `models/props_crates/static_crate_40.mdl`
  - 8 × `models/props_furniture/cafe_barstool1.mdl`
  - 5 × `models/props/cs_office/computer_mouse.mdl`

### 07_hellishjourney02_l4d2.bsp
- BSP 版本 21，实体 378 个
- `prop_physics` × 136（物理道具）
- `prop_dynamic` × 37（动态道具）
- `infodecal` × 20
- `prop_door_rotating` × 17（旋转门）
- `light` × 13（点光源）
- `ambient_generic` × 12
- `weapon_spawn` × 11（武器补给）
- `env_sprite` × 8
- `info_survivor_position` × 8
- `prop_dynamic_override` × 7
- `func_areaportalwindow` × 7
- `func_brush` × 7（功能刷）
- 高频模型：
  - 32 × `models/props_interiors/chair_thonet.mdl`
  - 18 × `models/props_windows/window_industrial.mdl`
  - 16 × `models/props_c17/furniturechair001a.mdl`
  - 12 × `models/props_interiors/table_motel.mdl`
  - 9 × `models/props_downtown/metal_door_112.mdl`
  - 9 × `models/props_crates/static_crate_40.mdl`
  - 8 × `models/props_furniture/cafe_barstool1.mdl`
  - 5 × `models/props/cs_office/computer_mouse.mdl`

### 07_hellishjourney03.bsp
- BSP 版本 21，实体 147 个
- `prop_physics` × 36（物理道具）
- `light` × 14（点光源）
- `prop_dynamic` × 12（动态道具）
- `weapon_first_aid_kit_spawn` × 12（医疗包）
- `weapon_spawn` × 10（武器补给）
- `env_sprite` × 5
- `prop_door_rotating` × 4（旋转门）
- `infodecal` × 4
- `info_survivor_position` × 4
- `logic_relay` × 4（逻辑中继）
- `point_template` × 3（模板）
- `prop_dynamic_override` × 3
- 高频模型：
  - 12 × `models/props_urban/plastic_chair001_debris.mdl`
  - 12 × `models/props_junk/gascan001a.mdl`
  - 4 × `models/props_downtown/metal_door_112.mdl`
  - 4 × `models/props_interiors/lightsconce02.mdl`
  - 3 × `models/props_urban/round_table001.mdl`
  - 3 × `models/props_urban/round_table_umbrella001.mdl`
  - 3 × `models/props_urban/round_table_umbrella002.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`

### 07_hellishjourney03_l4d2.bsp
- BSP 版本 21，实体 145 个
- `prop_physics` × 36（物理道具）
- `light` × 13（点光源）
- `prop_dynamic` × 12（动态道具）
- `weapon_first_aid_kit_spawn` × 12（医疗包）
- `weapon_spawn` × 10（武器补给）
- `prop_door_rotating` × 4（旋转门）
- `env_sprite` × 4
- `infodecal` × 4
- `info_survivor_position` × 4
- `logic_relay` × 4（逻辑中继）
- `prop_dynamic_override` × 3
- `weapon_ammo_spawn` × 3（弹药）
- 高频模型：
  - 12 × `models/props_urban/plastic_chair001_debris.mdl`
  - 12 × `models/props_junk/gascan001a.mdl`
  - 4 × `models/props_downtown/metal_door_112.mdl`
  - 4 × `models/props_interiors/lightsconce02.mdl`
  - 3 × `models/props_urban/round_table001.mdl`
  - 3 × `models/props_urban/round_table_umbrella001.mdl`
  - 3 × `models/props_urban/round_table_umbrella002.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`

### 08_kap_chinadocks.bsp
- BSP 版本 21，实体 438 个
- `infodecal` × 123
- `light` × 77（点光源）
- `prop_physics` × 50（物理道具）
- `func_simpleladder` × 36
- `info_particle_system` × 21
- `info_particle_target` × 21
- `light_spot` × 16（聚光灯）
- `beam_spotlight` × 10
- `env_sprite` × 8
- `info_survivor_position` × 8
- `weapon_first_aid_kit_spawn` × 7（医疗包）
- `prop_dynamic` × 4（动态道具）
- 高频模型：
  - 43 × `models/props_interiors/chair01.mdl`
  - 4 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/lostcoast/props_wasteland/boat_wooden03a.mdl`
  - 3 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 2 × `models/lostcoast/props_wasteland/boat_wooden02a.mdl`
  - 2 × `models/props_junk/wheebarrow01a.mdl`
  - 2 × `models/props_downtown/metal_door_112_dm01_01.mdl`
  - 1 × `models/props_vehicles/cara_95sedan.mdl`

### 08_kap_chinafinale.bsp
- BSP 版本 21，实体 106 个
- `func_simpleladder` × 14
- `light` × 11（点光源）
- `logic_relay` × 11（逻辑中继）
- `logic_choreographed_scene` × 7
- `infodecal` × 4
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `info_survivor_position` × 4
- `weapon_melee_spawn` × 3
- `env_fade` × 3（渐黑）
- `prop_dynamic` × 3（动态道具）
- `info_game_event_proxy` × 3
- `func_breakable` × 3（可破物）
- 高频模型：
  - 1 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/w_models/weapons/w_minigun.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/ghostanim.mdl`
  - 1 × `models/npcs/rescue_pilot_01.mdl`
  - 1 × `models/hybridphysx/news_helicoptor_hoveranim.mdl`
  - 1 × `models/props/terror/hamradio.mdl`

### 08_kap_chinaoutdoors.bsp
- BSP 版本 21，实体 108 个
- `func_simpleladder` × 34
- `light` × 18（点光源）
- `info_survivor_position` × 7
- `weapon_first_aid_kit_spawn` × 6（医疗包）
- `infodecal` × 4
- `weapon_ammo_spawn` × 3（弹药）
- `prop_door_rotating_checkpoint` × 2
- `env_fog_controller` × 2
- `weapon_autoshotgun_spawn` × 2
- `weapon_melee_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- 高频模型：
  - 4 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/props_mill/freightelevatorbutton02.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`
  - 1 × `models/props_doors/doormain01_small.mdl`

### 09_ss1latest8.bsp
- BSP 版本 21，实体 2034 个
- `info_zombie_spawn` × 443（僵尸刷新点）
- `light` × 222（点光源）
- `env_fire` × 129
- `infodecal` × 112
- `env_sprite` × 104
- `func_breakable` × 89（可破物）
- `func_lod` × 87
- `trigger_once` × 71（一次性触发）
- `env_smokestack` × 68
- `prop_physics` × 68（物理道具）
- `func_movelinear` × 58
- `func_areaportal` × 55
- 高频模型：
  - 43 × `models/props_junk/gascan001a.mdl`
  - 25 × `models/props_junk/propanecanister001a.mdl`
  - 15 × `models/editor/playerstart.mdl`
  - 8 × `models/props/terror/ammo_stack.mdl`
  - 6 × `models/props_cemetery/cemetery_gate_64.mdl`
  - 4 × `models/props_industrial/barrel_fuel.mdl`
  - 3 × `models/props_unique/airport/atlas_break_ball.mdl`
  - 3 × `models/props_unique/spawn_apartment/coffeeammo.mdl`

### 10_fs1m1.bsp
- BSP 版本 21，实体 270 个
- `func_brush` × 49（功能刷）
- `func_simpleladder` × 46
- `light` × 42（点光源）
- `prop_physics` × 40（物理道具）
- `keyframe_rope` × 23
- `weapon_item_spawn` × 15
- `weapon_spawn` × 5（武器补给）
- `weapon_melee_spawn` × 5
- `prop_dynamic` × 4（动态道具）
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `func_movelinear` × 4
- `weapon_ammo_spawn` × 3（弹药）
- 高频模型：
  - 17 × `models/props_fortifications/orange_cone001_reference.mdl`
  - 7 × `models/props_unique/hospital/iv_pole.mdl`
  - 7 × `models/props_junk/trashbin01a.mdl`
  - 5 × `models/weapons/melee/w_fireaxe.mdl`
  - 4 × `models/props_unique/hospital/gurney.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_vehicles/police_car_city_glass.mdl`
  - 1 × `models/props_vehicles/police_car_rural.mdl`

### 11_dc_street.bsp
- BSP 版本 21，实体 231 个
- `prop_physics` × 54（物理道具）
- `light` × 17（点光源）
- `beam_spotlight` × 17
- `func_simpleladder` × 17
- `light_spot` × 16（聚光灯）
- `info_zombie_spawn` × 14（僵尸刷新点）
- `infodecal` × 9
- `env_sprite` × 8
- `func_breakable` × 8（可破物）
- `func_breakable_surf` × 7
- `prop_door_rotating` × 5（旋转门）
- `weapon_item_spawn` × 5
- 高频模型：
  - 8 × `models/props_junk/cardboard_box05.mdl`
  - 5 × `models/props_furniture/cafe_barstool1.mdl`
  - 3 × `models/props_debris/paintbucket01.mdl`
  - 3 × `models/props_interiors/trashcan01.mdl`
  - 3 × `models/props_fortifications/orange_cone001_reference.mdl`
  - 3 × `models/props_junk/cardboard_box04.mdl`
  - 3 × `models/props_junk/cardboard_box03.mdl`
  - 3 × `models/props_junk/cardboard_box07.mdl`

### 11_dc_town.bsp
- BSP 版本 21，实体 374 个
- `prop_physics` × 114（物理道具）
- `func_simpleladder` × 30
- `light_spot` × 25（聚光灯）
- `light` × 21（点光源）
- `prop_door_rotating` × 20（旋转门）
- `env_firesource` × 18
- `env_fire` × 18
- `weapon_item_spawn` × 12
- `beam_spotlight` × 12
- `point_spotlight` × 9
- `info_zombie_spawn` × 9（僵尸刷新点）
- `func_breakable` × 8（可破物）
- 高频模型：
  - 12 × `models/props_interiors/chair_cafeteria.mdl`
  - 9 × `models/props/cs_office/chair_office.mdl`
  - 8 × `models/props_interiors/computer_monitor.mdl`
  - 7 × `models/props_downtown/door_interior_112_01.mdl`
  - 6 × `models/props/terror/ammo_stack.mdl`
  - 6 × `models/props_interiors/computer_keyboard.mdl`
  - 6 × `models/props_plants/pottedplant_tall01.mdl`
  - 5 × `models/props_unique/hospital/iv_pole.mdl`

### 12_jm02_m01.bsp
- BSP 版本 21，实体 144 个
- `infodecal` × 28
- `light` × 27（点光源）
- `prop_physics` × 12（物理道具）
- `prop_dynamic` × 10（动态道具）
- `weapon_item_spawn` × 10
- `weapon_spawn` × 7（武器补给）
- `weapon_melee_spawn` × 5
- `weapon_first_aid_kit_spawn` × 5（医疗包）
- `func_breakable` × 5（可破物）
- `func_door_rotating` × 4
- `info_survivor_position` × 4
- `func_door` × 2（滑门）
- 高频模型：
  - 8 × `models/props_furniture/cafe_barstool1.mdl`
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props_junk/garbage_fastfoodcontainer01a.mdl`
  - 2 × `models/infected/hulk.mdl`
  - 1 × `models/props_interiors/bottles_shelf.mdl`
  - 1 × `models/props_unique/jukebox01_body.mdl`
  - 1 × `models/props_unique/jukebox01_menu.mdl`
  - 1 × `models/props_unique/jukebox01.mdl`

### 12_jm02_m02.bsp
- BSP 版本 21，实体 292 个
- `light_spot` × 54（聚光灯）
- `prop_physics` × 48（物理道具）
- `prop_dynamic` × 36（动态道具）
- `env_weaponfire` × 35
- `func_breakable` × 23（可破物）
- `func_door` × 13（滑门）
- `weapon_first_aid_kit_spawn` × 11（医疗包）
- `weapon_item_spawn` × 10
- `trigger_once` × 8（一次性触发）
- `weapon_melee_spawn` × 6
- `info_zombie_spawn` × 6（僵尸刷新点）
- `weapon_pain_pills_spawn` × 6（止痛药）
- 高频模型：
  - 35 × `models/infected/common_male_fallen_survivor.mdl`
  - 14 × `models/props_interiors/chair_cafeteria_atrium.mdl`
  - 4 × `models/props_junk/garbage_newspaper001a.mdl`
  - 4 × `models/weapons/melee/w_tonfa.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props_lab/monitor01a.mdl`
  - 2 × `models/props_interiors/styrofoam_cups.mdl`

### 12_jm02_m03.bsp
- BSP 版本 21，实体 413 个
- `prop_physics` × 135（物理道具）
- `light_spot` × 83（聚光灯）
- `info_zombie_spawn` × 22（僵尸刷新点）
- `func_physbox` × 21
- `weapon_spawn` × 20（武器补给）
- `func_door` × 17（滑门）
- `prop_dynamic` × 13（动态道具）
- `weapon_item_spawn` × 10
- `weapon_first_aid_kit_spawn` × 7（医疗包）
- `func_breakable` × 7（可破物）
- `func_button` × 7（按钮）
- `env_instructor_hint` × 6
- 高频模型：
  - 27 × `models/props/cs_office/chair_office.mdl`
  - 27 × `models/props/cs_office/trash_can.mdl`
  - 26 × `models/props_lab/monitor02.mdl`
  - 26 × `models/props/cs_office/computer_mouse.mdl`
  - 26 × `models/props_c17/computer01_keyboard.mdl`
  - 5 × `models/props_collectables/coin.mdl`
  - 4 × `models/editor/playerstart.mdl`
  - 4 × `models/infected/hulk.mdl`

### 12_jm02_m04.bsp
- BSP 版本 21，实体 415 个
- `prop_fuel_barrel` × 132
- `light_spot` × 64（聚光灯）
- `weapon_spawn` × 38（武器补给）
- `prop_physics` × 37（物理道具）
- `func_door` × 18（滑门）
- `weapon_item_spawn` × 17
- `trigger_once` × 15（一次性触发）
- `func_breakable` × 14（可破物）
- `weapon_melee_spawn` × 8
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `func_simpleladder` × 7
- `info_survivor_rescue` × 6
- 高频模型：
  - 132 × `models/props_industrial/barrel_fuel.mdl`
  - 13 × `models/props/cs_office/chair_office.mdl`
  - 8 × `models/weapons/melee/w_fireaxe.mdl`
  - 8 × `models/props_junk/wood_crate001a.mdl`
  - 6 × `models/editor/playerstart.mdl`
  - 4 × `models/infected/hulk.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/props/cs_office/file_box.mdl`

### 12_jm02_m05.bsp
- BSP 版本 21，实体 222 个
- `light_spot` × 50（聚光灯）
- `weapon_item_spawn` × 22
- `func_door` × 18（滑门）
- `prop_physics` × 16（物理道具）
- `func_breakable` × 13（可破物）
- `func_button_timed` × 11
- `trigger_once` × 8（一次性触发）
- `env_weaponfire` × 7
- `weapon_first_aid_kit_spawn` × 7（医疗包）
- `weapon_spawn` × 7（武器补给）
- `info_zombie_spawn` × 7（僵尸刷新点）
- `prop_dynamic` × 6（动态道具）
- 高频模型：
  - 5 × `models/props_junk/wood_crate001a.mdl`
  - 4 × `models/infected/common_male_fallen_survivor.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props_interiors/waterbottle.mdl`
  - 2 × `models/props_interiors/styrofoam_cups.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`

### 12_jm02_m06.bsp
- BSP 版本 21，实体 180 个
- `infodecal` × 28
- `weapon_item_spawn` × 28
- `prop_dynamic` × 17（动态道具）
- `path_track` × 12
- `weapon_spawn` × 10（武器补给）
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `light` × 7（点光源）
- `info_zombie_spawn` × 6（僵尸刷新点）
- `light_spot` × 6（聚光灯）
- `func_breakable` × 5（可破物）
- `logic_relay` × 4（逻辑中继）
- `info_survivor_position` × 4
- 高频模型：
  - 3 × `models/props_vehicles/police_car.mdl`
  - 3 × `models/props_vehicles/police_car_lightbar.mdl`
  - 3 × `models/props_vehicles/police_car_glass.mdl`
  - 2 × `models/props_junk/garbage_fastfoodcontainer01a.mdl`
  - 2 × `models/infected/hulk.mdl`
  - 1 × `models/props_unique/jukebox01_body.mdl`
  - 1 × `models/props_unique/jukebox01_menu.mdl`
  - 1 × `models/props_unique/jukebox01.mdl`

### 13_jm_m01.bsp
- BSP 版本 21，实体 226 个
- `info_zombie_spawn` × 38（僵尸刷新点）
- `light` × 32（点光源）
- `infodecal` × 19
- `commentary_zombie_spawner` × 18
- `prop_dynamic` × 17（动态道具）
- `prop_physics` × 16（物理道具）
- `weapon_rifle_ak47_spawn` × 12
- `weapon_item_spawn` × 10
- `weapon_molotov_spawn` × 7
- `weapon_spawn` × 6（武器补给）
- `weapon_melee_spawn` × 5
- `weapon_first_aid_kit_spawn` × 5（医疗包）
- 高频模型：
  - 11 × `models/props_furniture/cafe_barstool1.mdl`
  - 5 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props_junk/garbage_fastfoodcontainer01a.mdl`
  - 2 × `models/infected/hulk.mdl`
  - 1 × `models/npcs/rescue_pilot_01.mdl`
  - 1 × `models/props_urban/shopping_cart001.mdl`
  - 1 × `models/props_interiors/bottles_shelf.mdl`
  - 1 × `models/props_urban/fridge_door003.mdl`

### 13_jm_m02.bsp
- BSP 版本 21，实体 253 个
- `light` × 61（点光源）
- `prop_physics` × 53（物理道具）
- `func_door` × 28（滑门）
- `trigger_once` × 12（一次性触发）
- `prop_dynamic` × 12（动态道具）
- `func_breakable` × 9（可破物）
- `func_button_timed` × 7
- `weapon_spawn` × 6（武器补给）
- `weapon_item_spawn` × 5
- `light_spot` × 5（聚光灯）
- `commentary_zombie_spawner` × 5
- `weapon_rifle_spawn` × 4
- 高频模型：
  - 14 × `models/props/cs_office/chair_office.mdl`
  - 11 × `models/props_c17/chair_office01a.mdl`
  - 8 × `models/props/cs_office/computer_mouse.mdl`
  - 8 × `models/props_c17/computer01_keyboard.mdl`
  - 7 × `models/props_lab/monitor02.mdl`
  - 5 × `models/hybridphysx/animated_construction_lift_button.mdl`
  - 4 × `models/infected/hulk.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`

### 13_jm_m03.bsp
- BSP 版本 21，实体 271 个
- `light` × 62（点光源）
- `weapon_item_spawn` × 40
- `prop_physics` × 20（物理道具）
- `weapon_spawn` × 16（武器补给）
- `path_track` × 14
- `trigger_once` × 13（一次性触发）
- `func_breakable` × 12（可破物）
- `weapon_melee_spawn` × 11
- `trigger_hurt` × 7（伤害区）
- `func_door` × 6（滑门）
- `weapon_first_aid_kit_spawn` × 6（医疗包）
- `commentary_zombie_spawner` × 6
- 高频模型：
  - 12 × `models/props_fortifications/traffic_barrier001.mdl`
  - 11 × `models/weapons/melee/w_fireaxe.mdl`
  - 8 × `models/props_junk/wood_crate001a.mdl`
  - 5 × `models/props/terror/ammo_stack.mdl`
  - 4 × `models/props_doors/doorfreezer01.mdl`
  - 4 × `models/props_industrial/barrel_fuel.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props_unique/spawn_apartment/coffeeammo.mdl`

### 13_jm_m04.bsp
- BSP 版本 21，实体 368 个
- `info_zombie_spawn` × 116（僵尸刷新点）
- `light` × 54（点光源）
- `weapon_item_spawn` × 38
- `commentary_zombie_spawner` × 29
- `prop_dynamic` × 18（动态道具）
- `weapon_spawn` × 17（武器补给）
- `path_track` × 15
- `func_door` × 7（滑门）
- `logic_relay` × 6（逻辑中继）
- `weapon_first_aid_kit_spawn` × 6（医疗包）
- `weapon_melee_spawn` × 6
- `func_brush` × 4（功能刷）
- 高频模型：
  - 17 × `models/w_models/weapons/50_cal_broken.mdl`
  - 6 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/w_models/weapons/w_minigun.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_03.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`

### 13_jm_m05.bsp
- BSP 版本 21，实体 113 个
- `infodecal` × 22
- `light` × 18（点光源）
- `func_button_timed` × 12
- `prop_dynamic` × 6（动态道具）
- `func_door` × 5（滑门）
- `func_precipitation` × 5
- `func_precipitation_blocker` × 5
- `prop_physics` × 4（物理道具）
- `env_instructor_hint` × 3
- `env_fade` × 3（渐黑）
- `light_directional` × 2
- `light_environment` × 2
- 高频模型：
  - 2 × `models/props_junk/garbage_fastfoodcontainer01a.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/npcs/rescue_pilot_01.mdl`
  - 1 × `models/props_unique/jukebox01_body.mdl`
  - 1 × `models/props_unique/jukebox01_menu.mdl`
  - 1 × `models/props_unique/jukebox01.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/props_signs/burgersign.mdl`

### 14_other_in_blackmesa.bsp
- BSP 版本 21，实体 1978 个
- `info_node` × 715
- `light_spot` × 213（聚光灯）
- `light` × 174（点光源）
- `prop_dynamic` × 63（动态道具）
- `weapon_item_spawn` × 60
- `item_battery` × 47
- `infodecal` × 46
- `env_sprite` × 44
- `ambient_generic` × 41
- `prop_physics` × 34（物理道具）
- `npc_template_maker` × 31
- `weapon_frag` × 30
- 高频模型：
  - 22 × `models/weapons/w_medkit.mdl`
  - 20 × `models/props_crates/static_crate_40.mdl`
  - 14 × `models/props/de_nuke/emergency_lighta.mdl`
  - 12 × `models/props/terror/ammo_stack.mdl`
  - 11 × `models/props/cs_office/chair_office.mdl`
  - 10 × `models/props_junk/wood_crate001a.mdl`
  - 7 × `models/infected/common_police_male01.mdl`
  - 6 × `models/props_industrial/barrel_fuel.mdl`

### 15_pl1m1.bsp
- BSP 版本 21，实体 96 个
- `prop_physics` × 32（物理道具）
- `weapon_item_spawn` × 15
- `weapon_spawn` × 7（武器补给）
- `weapon_adrenaline_spawn` × 6
- `info_survivor_position` × 4
- `trigger_once` × 3（一次性触发）
- `weapon_melee_spawn` × 3
- `prop_dynamic` × 2（动态道具）
- `filter_activator_team` × 2
- `weapon_pistol_magnum_spawn` × 2
- `worldspawn` × 1
- `trigger_hurt` × 1（伤害区）
- 高频模型：
  - 31 × `models/lostcoast/props_wasteland/rock_cliff02d.mdl`
  - 1 × `models/props_vehicles/boat_cabin35ft.mdl`
  - 1 × `models/lostcoast/props_wasteland/rock_cliff02e.mdl`
  - 1 × `models/props_vehicles/deliveryvan_armored.mdl`
  - 1 × `models/weapons/melee/w_crowbar.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/weapons/melee/w_machete.mdl`
  - 1 × `models/w_models/weapons/w_eq_medkit.mdl`

### 15_pl1m2.bsp
- BSP 版本 21，实体 180 个
- `func_movelinear` × 67
- `weapon_item_spawn` × 13
- `commentary_zombie_spawner` × 12
- `info_survivor_position` × 10
- `trigger_push` × 10
- `trigger_hurt` × 6（伤害区）
- `func_button` × 5（按钮）
- `trigger_multiple` × 5（多次触发）
- `trigger_once` × 5（一次性触发）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `info_game_event_proxy` × 4
- `point_template` × 3（模板）
- 高频模型：
  - 1 × `models/props_office/vending_machine01.mdl`
  - 1 × `models/props_equipment/snack_machine.mdl`
  - 1 × `models/props_collectables/flower.mdl`
  - 1 × `models/props_vehicles/boat_cabin35ft.mdl`

### 15_pl1m3.bsp
- BSP 版本 21，实体 88 个
- `weapon_item_spawn` × 8
- `func_movelinear` × 7
- `func_button` × 6（按钮）
- `logic_relay` × 6（逻辑中继）
- `weapon_first_aid_kit` × 5
- `prop_dynamic` × 4（动态道具）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `info_survivor_position` × 4
- `env_instructor_hint` × 3
- `func_rotating` × 3
- `info_zombie_spawn` × 3（僵尸刷新点）
- `info_survivor_rescue` × 3
- 高频模型：
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_office/vending_machine01.mdl`
  - 1 × `models/props_equipment/snack_machine.mdl`
  - 1 × `models/props_collectables/flower.mdl`
  - 1 × `models/props_vehicles/boat_cabin35ft_glass.mdl`
  - 1 × `models/props_vehicles/boat_cabin35ft.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 16_li_c1_m1_essalud_v5.bsp
- BSP 版本 21，实体 2159 个
- `prop_physics` × 434（物理道具）
- `func_breakable` × 257（可破物）
- `prop_dynamic` × 218（动态道具）
- `func_areaportal` × 131
- `infodecal` × 114
- `prop_ragdoll` × 105
- `prop_door_rotating` × 101（旋转门）
- `light` × 98（点光源）
- `prop_dynamic_override` × 80
- `env_soundscape` × 70（声景）
- `light_spot` × 60（聚光灯）
- `point_spotlight` × 50
- 高频模型：
  - 86 × `models/props_downtown/metal_door_112.mdl`
  - 55 × `models/props_interiors/chair_cafeteria.mdl`
  - 51 × `models/props_interiors/chair_cafeteria_atrium.mdl`
  - 47 × `models/props_unique/hospital/gurney.mdl`
  - 37 × `models/props/li_p_airmechab.mdl`
  - 34 × `models/props_c17/handrail04_long.mdl`
  - 32 × `models/props_interiors/trashcankitchen01.mdl`
  - 24 × `models/props/cs_assault/Floodlight02.mdl`

### 17_l4d2_cotr1.bsp
- BSP 版本 21，实体 269 个
- `prop_physics` × 45（物理道具）
- `info_particle_system` × 14
- `infodecal` × 12
- `light` × 12（点光源）
- `light_spot` × 11（聚光灯）
- `prop_dynamic` × 11（动态道具）
- `trigger_hurt` × 11（伤害区）
- `func_simpleladder` × 9
- `logic_relay` × 8（逻辑中继）
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `prop_ragdoll` × 8
- `prop_door_rotating` × 7（旋转门）
- 高频模型：
  - 8 × `models/props_vehicles/carparts_wheel01a.mdl`
  - 5 × `models/props_unique/hospital/gurney.mdl`
  - 4 × `models/props_c17/furnituretable001a.mdl`
  - 4 × `models/props_junk/wood_crate001a.mdl`
  - 4 × `models/props_industrial/pallet01.mdl`
  - 3 × `models/props_windows/window_urban_apt.mdl`
  - 3 × `models/props_doors/doormainmetal01.mdl`
  - 3 × `models/props_c17/furniturechair001a.mdl`

### 17_l4d2_cotr2.bsp
- BSP 版本 21，实体 13 个
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `worldspawn` × 1
- `info_landmark` × 1
- `prop_door_rotating_checkpoint` × 1
- `prop_physics` × 1（物理道具）
- `point_spotlight` × 1
- `light_spot` × 1（聚光灯）
- `weapon_smg_mp5` × 1
- `weapon_ammo_spawn` × 1（弹药）
- `infodecal` × 1
- 高频模型：
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/props_industrial/tirestack.mdl`
  - 1 × `models/props_unique/spawn_apartment/coffeeammo.mdl`

### 18_m10_nightmarehollow.bsp
- BSP 版本 21，实体 83 个
- `light` × 26（点光源）
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `trigger_multiple` × 6（多次触发）
- `info_elevator_floor` × 4
- `func_elevator` × 2（电梯）
- `func_button` × 2（按钮）
- `logic_relay` × 2（逻辑中继）
- `weapon_ammo_spawn` × 2（弹药）
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- 高频模型：
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`

### 18_m11_thederelict.bsp
- BSP 版本 21，实体 57 个
- `light` × 23（点光源）
- `weapon_first_aid_kit` × 8
- `trigger_multiple` × 4（多次触发）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_molotov_spawn` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `prop_door_rotating_checkpoint` × 1
- `info_changelevel` × 1
- `info_director` × 1（AI 导演）
- 高频模型：
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`

### 18_m12_castlewall.bsp
- BSP 版本 21，实体 45 个
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `trigger_multiple` × 5（多次触发）
- `weapon_ammo_spawn` × 3（弹药）
- `path_track` × 2
- `weapon_molotov_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `func_tracktrain` × 1
- `func_button` × 1（按钮）
- `logic_relay` × 1（逻辑中继）
- 高频模型：
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`

### 18_m13_thestreets4.bsp
- BSP 版本 21，实体 51 个
- `weapon_first_aid_kit` × 12
- `trigger_multiple` × 7（多次触发）
- `weapon_vomitjar_spawn` × 2
- `weapon_molotov_spawn` × 2
- `weapon_adrenaline_spawn` × 2
- `weapon_pain_pills_spawn` × 2（止痛药）
- `weapon_ammo_spawn` × 2（弹药）
- `weapon_gascan_spawn` × 2
- `weapon_melee_spawn` × 2
- `weapon_rifle_m60_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- 高频模型：
  - 2 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m14_thestreets3.bsp
- BSP 版本 21，实体 66 个
- `weapon_first_aid_kit` × 12
- `trigger_multiple` × 11（多次触发）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_rifle_m60_spawn` × 4
- `weapon_adrenaline_spawn` × 4
- `prop_dynamic` × 2（动态道具）
- `weapon_vomitjar_spawn` × 2
- `weapon_ammo_spawn` × 2（弹药）
- `weapon_melee_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `prop_physics` × 1（物理道具）
- 高频模型：
  - 2 × `models/props_lighting/lampbedside01.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/props_interiors/tv.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`

### 18_m15_forestcavern.bsp
- BSP 版本 21，实体 58 个
- `light` × 10（点光源）
- `weapon_first_aid_kit` × 8
- `trigger_multiple` × 5（多次触发）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_rifle_m60_spawn` × 4
- `info_survivor_rescue` × 3
- `info_landmark` × 2
- `weapon_melee_spawn` × 2
- `weapon_molotov_spawn` × 2
- `weapon_ammo_spawn` × 2（弹药）
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- 高频模型：
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02_static.mdl`
  - 1 × `models/props_doors/doormain_rural01.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_02.mdl`

### 18_m16_thestreets5.bsp
- BSP 版本 21，实体 120 个
- `light` × 25（点光源）
- `weapon_first_aid_kit` × 9
- `weapon_pain_pills_spawn` × 8（止痛药）
- `trigger_multiple` × 8（多次触发）
- `info_survivor_rescue` × 6
- `info_elevator_floor` × 4
- `weapon_pipe_bomb_spawn` × 4
- `weapon_ammo_spawn` × 4（弹药）
- `weapon_rifle_m60_spawn` × 4
- `weapon_adrenaline_spawn` × 4
- `func_elevator` × 3（电梯）
- `func_button` × 3（按钮）
- 高频模型：
  - 6 × `models/editor/playerstart.mdl`
  - 4 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/props_downtown/metal_door_112_static.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`

### 18_m17_thecampus2.bsp
- BSP 版本 21，实体 66 个
- `light` × 13（点光源）
- `trigger_multiple` × 9（多次触发）
- `weapon_first_aid_kit` × 8
- `info_survivor_rescue` × 6
- `weapon_pain_pills_spawn` × 4（止痛药）
- `prop_door_rotating` × 2（旋转门）
- `weapon_melee_spawn` × 2
- `weapon_molotov_spawn` × 2
- `weapon_pipe_bomb_spawn` × 2
- `weapon_ammo_spawn` × 2（弹药）
- `info_landmark` × 2
- `worldspawn` × 1
- 高频模型：
  - 6 × `models/editor/playerstart.mdl`
  - 2 × `models/props_doors/doormain01.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m18_theswamp.bsp
- BSP 版本 21，实体 104 个
- `light` × 28（点光源）
- `info_elevator_floor` × 8
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `trigger_multiple` × 7（多次触发）
- `info_survivor_rescue` × 6
- `func_elevator` × 4（电梯）
- `func_button` × 4（按钮）
- `logic_relay` × 4（逻辑中继）
- `weapon_ammo_spawn` × 4（弹药）
- `func_simpleladder` × 3
- `info_landmark` × 2
- 高频模型：
  - 6 × `models/editor/playerstart.mdl`
  - 4 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/props_doors/doormain01.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m19_nightmaremaze.bsp
- BSP 版本 21，实体 45 个
- `light` × 15（点光源）
- `trigger_multiple` × 7（多次触发）
- `weapon_first_aid_kit` × 5
- `weapon_pain_pills_spawn` × 3（止痛药）
- `weapon_melee_spawn` × 2
- `weapon_molotov_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `weapon_smg_spawn` × 1
- `info_director` × 1（AI 导演）
- `weapon_ammo_spawn` × 1（弹药）
- 高频模型：
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m1_cliffsidecastle.bsp
- BSP 版本 21，实体 76 个
- `weapon_first_aid_kit` × 16
- `weapon_pipe_bomb_spawn` × 12
- `info_survivor_position` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `weapon_ammo_spawn` × 4（弹药）
- `weapon_adrenaline_spawn` × 4
- `weapon_molotov_spawn` × 4
- `info_survivor_rescue` × 3
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `weapon_smg_spawn` × 1
- `weapon_shotgun_chrome_spawn` × 1
- 高频模型：
  - 4 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/weapons/melee/v_fireaxe.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`

### 18_m20_thestreets6.bsp
- BSP 版本 21，实体 48 个
- `trigger_multiple` × 8（多次触发）
- `info_survivor_rescue` × 6
- `weapon_first_aid_kit` × 4
- `weapon_pain_pills_spawn` × 4（止痛药）
- `prop_door_rotating` × 3（旋转门）
- `path_track` × 2
- `weapon_melee_spawn` × 2
- `weapon_molotov_spawn` × 2
- `weapon_ammo_spawn` × 2（弹药）
- `weapon_pipe_bomb_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- 高频模型：
  - 6 × `models/editor/playerstart.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 2 × `models/props_doors/doormainmetalwindow01.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m21_thecampus3.bsp
- BSP 版本 21，实体 53 个
- `trigger_multiple` × 10（多次触发）
- `light` × 8（点光源）
- `weapon_pain_pills_spawn` × 8（止痛药）
- `weapon_first_aid_kit` × 4
- `weapon_molotov_spawn` × 4
- `weapon_ammo_spawn` × 4（弹药）
- `weapon_melee_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `prop_door_rotating_checkpoint` × 1
- `info_changelevel` × 1
- 高频模型：
  - 4 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m22_swinglifeaway.bsp
- BSP 版本 21，实体 65 个
- `trigger_multiple` × 10（多次触发）
- `weapon_pain_pills_spawn` × 8（止痛药）
- `func_simpleladder` × 7
- `weapon_first_aid_kit` × 4
- `weapon_melee_spawn` × 4
- `weapon_adrenaline_spawn` × 4
- `info_survivor_rescue` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `weapon_molotov_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- 高频模型：
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m23_thecosmodrome.bsp
- BSP 版本 21，实体 113 个
- `light` × 42（点光源）
- `weapon_first_aid_kit` × 11
- `weapon_pain_pills_spawn` × 8（止痛药）
- `weapon_molotov_spawn` × 5
- `weapon_ammo_spawn` × 5（弹药）
- `trigger_multiple` × 5（多次触发）
- `weapon_rifle_ak47_spawn` × 3
- `info_survivor_rescue` × 3
- `prop_door_rotating` × 2（旋转门）
- `path_track` × 2
- `func_simpleladder` × 2
- `weapon_pipe_bomb_spawn` × 2
- 高频模型：
  - 5 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 1 × `models/props_doors/doormainmetal01.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props_doors/doormainmetalsmall01.mdl`

### 18_m24_thecosmodrome2.bsp
- BSP 版本 21，实体 109 个
- `ambient_generic` × 15
- `func_breakable` × 13（可破物）
- `path_track` × 11
- `env_explosion` × 10
- `light` × 10（点光源）
- `env_fire` × 8
- `trigger_multiple` × 7（多次触发）
- `weapon_first_aid_kit` × 4
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_molotov_spawn` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `weapon_rifle_ak47_spawn` × 2
- 高频模型：
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_03.mdl`

### 18_m25_celestialkeep.bsp
- BSP 版本 21，实体 94 个
- `trigger_multiple` × 11（多次触发）
- `func_precipitation` × 9
- `weapon_first_aid_kit` × 8
- `light` × 7（点光源）
- `weapon_melee_spawn` × 6
- `info_survivor_rescue` × 6
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_ammo_spawn` × 4（弹药）
- `weapon_molotov_spawn` × 3
- `weapon_pipe_bomb_spawn` × 3
- `weapon_rifle_desert_spawn` × 2
- `weapon_smg_spawn` × 2
- 高频模型：
  - 6 × `models/weapons/melee/w_fireaxe.mdl`
  - 6 × `models/editor/playerstart.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/props_foliage/swamp_cypress_medium_grnd01.mdl`
  - 1 × `models/deadbodies/sugarmill/pose_d.mdl`
  - 1 × `models/props_doors/doormain01_small.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m26_shadelight.bsp
- BSP 版本 21，实体 70 个
- `light` × 13（点光源）
- `trigger_multiple` × 9（多次触发）
- `weapon_pain_pills_spawn` × 9（止痛药）
- `weapon_first_aid_kit` × 4
- `func_elevator` × 3（电梯）
- `info_survivor_rescue` × 3
- `weapon_molotov_spawn` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `info_elevator_floor` × 2
- `weapon_melee_spawn` × 2
- `weapon_shotgun_spas_spawn` × 2
- `info_landmark` × 2
- 高频模型：
  - 3 × `models/editor/playerstart.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m27_themaw.bsp
- BSP 版本 21，实体 269 个
- `light` × 61（点光源）
- `weapon_first_aid_kit` × 18
- `trigger_multiple` × 17（多次触发）
- `weapon_grenade_launcher_spawn` × 15（榴弹）
- `weapon_pipe_bomb_spawn` × 15
- `path_track` × 15
- `weapon_rifle_spawn` × 13
- `weapon_pain_pills_spawn` × 12（止痛药）
- `func_breakable` × 11（可破物）
- `env_explosion` × 10
- `weapon_ammo_spawn` × 8（弹药）
- `ambient_generic` × 8
- 高频模型：
  - 7 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 6 × `models/editor/playerstart.mdl`
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/props_doors/doormainmetal01.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_03.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m28_thestreets9.bsp
- BSP 版本 21，实体 98 个
- `trigger_multiple` × 15（多次触发）
- `light` × 13（点光源）
- `weapon_first_aid_kit` × 12
- `weapon_pain_pills_spawn` × 12（止痛药）
- `prop_dynamic` × 5（动态道具）
- `weapon_ammo_spawn` × 5（弹药）
- `func_simpleladder` × 5
- `weapon_melee_spawn` × 3
- `weapon_molotov_spawn` × 3
- `info_survivor_rescue` × 3
- `weapon_pipe_bomb_spawn` × 2
- `prop_physics` × 2（物理道具）
- 高频模型：
  - 4 × `models/props_street/police_barricade4.mdl`
  - 4 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 1 × `models/props_vehicles/car001a_phy.mdl`
  - 1 × `models/props_fairgrounds/sound_board2.mdl`

### 18_m29_nightmarecastle2.bsp
- BSP 版本 21，实体 119 个
- `prop_door_rotating` × 21（旋转门）
- `trigger_multiple` × 19（多次触发）
- `weapon_first_aid_kit` × 12
- `weapon_pain_pills_spawn` × 12（止痛药）
- `light` × 9（点光源）
- `path_track` × 5
- `prop_minigun_l4d1` × 4
- `func_button` × 3（按钮）
- `func_breakable` × 3（可破物）
- `weapon_molotov_spawn` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `ambient_generic` × 3
- 高频模型：
  - 20 × `models/props_doors/doormain01.mdl`
  - 4 × `models/w_models/weapons/w_minigun.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_fairgrounds/snake.mdl`

### 18_m2_thestreets.bsp
- BSP 版本 21，实体 45 个
- `weapon_first_aid_kit` × 8
- `weapon_melee_spawn` × 4
- `weapon_pain_pills_spawn` × 4（止痛药）
- `info_survivor_position` × 4
- `trigger_multiple` × 4（多次触发）
- `weapon_ammo_spawn` × 3（弹药）
- `weapon_molotov_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `prop_door_rotating` × 1（旋转门）
- `info_player_start` × 1（玩家起点）
- `weapon_smg_mp5_spawn` × 1
- 高频模型：
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_downtown/door_interior_128_01.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m30_muchang.bsp
- BSP 版本 21，实体 110 个
- `prop_physics` × 42（物理道具）
- `trigger_multiple` × 10（多次触发）
- `weapon_pain_pills_spawn` × 8（止痛药）
- `weapon_first_aid_kit` × 4
- `prop_dynamic` × 3（动态道具）
- `info_survivor_rescue` × 3
- `light` × 3（点光源）
- `weapon_ammo_spawn` × 3（弹药）
- `weapon_rifle_spawn` × 2
- `weapon_melee_spawn` × 2
- `weapon_molotov_spawn` × 2
- `weapon_pipe_bomb_spawn` × 2
- 高频模型：
  - 18 × `models/props_interiors/chair01.mdl`
  - 10 × `models/props_junk/wood_crate002a.mdl`
  - 9 × `models/props_c17/furnituretable001a.mdl`
  - 5 × `models/props_junk/wood_crate001a.mdl`
  - 3 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/props/de_nuke/truck_nuke.mdl`

### 18_m31_thestreets10.bsp
- BSP 版本 21，实体 79 个
- `weapon_pain_pills_spawn` × 12（止痛药）
- `trigger_multiple` × 9（多次触发）
- `weapon_first_aid_kit` × 8
- `weapon_ammo_spawn` × 5（弹药）
- `weapon_melee_spawn` × 4
- `weapon_molotov_spawn` × 4
- `weapon_pipe_bomb_spawn` × 3
- `prop_dynamic` × 2（动态道具）
- `func_elevator` × 2（电梯）
- `ambient_generic` × 2
- `env_weaponfire` × 2
- `info_landmark` × 2
- 高频模型：
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 2 × `models/props_vehicles/helicopter_rescue.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props/terror/hamradio.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_unique/spawn_apartment/coffeeammo.mdl`

### 18_m32_waterfall.bsp
- BSP 版本 21，实体 133 个
- `light` × 54（点光源）
- `func_simpleladder` × 12
- `trigger_multiple` × 9（多次触发）
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `func_button` × 6（按钮）
- `weapon_ammo_spawn` × 5（弹药）
- `func_breakable` × 4（可破物）
- `weapon_molotov_spawn` × 3
- `ambient_generic` × 3
- `info_survivor_rescue` × 3
- `weapon_pipe_bomb_spawn` × 2
- 高频模型：
  - 5 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props_doors/doormain01.mdl`

### 18_m33_furthestthing2.bsp
- BSP 版本 21，实体 120 个
- `light` × 30（点光源）
- `weapon_pain_pills_spawn` × 12（止痛药）
- `weapon_first_aid_kit` × 12
- `trigger_multiple` × 10（多次触发）
- `weapon_ammo_spawn` × 5（弹药）
- `func_simpleladder` × 3
- `func_button` × 3（按钮）
- `info_survivor_rescue` × 3
- `weapon_defibrillator_spawn` × 3
- `prop_door_rotating` × 2（旋转门）
- `weapon_smg_spawn` × 2
- `weapon_smg_silenced_spawn` × 2
- 高频模型：
  - 4 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse01.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`

### 18_m34_thestreets6remaster.bsp
- BSP 版本 21，实体 92 个
- `trigger_multiple` × 11（多次触发）
- `light` × 10（点光源）
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `weapon_ammo_spawn` × 6（弹药）
- `info_survivor_rescue` × 6
- `prop_dynamic` × 6（动态道具）
- `func_button` × 5（按钮）
- `prop_door_rotating` × 3（旋转门）
- `weapon_molotov_spawn` × 3
- `path_track` × 2
- `weapon_melee_spawn` × 2
- 高频模型：
  - 6 × `models/editor/playerstart.mdl`
  - 5 × `models/props_waterfront/footlocker01.mdl`
  - 4 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props_doors/doormainmetalwindow01.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_unique/spawn_apartment/coffeeammo.mdl`

### 18_m35_thestreets11mansion.bsp
- BSP 版本 21，实体 117 个
- `light` × 47（点光源）
- `weapon_first_aid_kit` × 12
- `trigger_multiple` × 10（多次触发）
- `weapon_pain_pills_spawn` × 8（止痛药）
- `weapon_molotov_spawn` × 3
- `weapon_pipe_bomb_spawn` × 3
- `info_survivor_rescue` × 3
- `weapon_rifle_spawn` × 2
- `weapon_melee_spawn` × 2
- `weapon_ammo_spawn` × 2（弹药）
- `info_landmark` × 2
- `worldspawn` × 1
- 高频模型：
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_c17/furnituretable001a.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props_doors/doormainmetal01.mdl`

### 18_m36_roversbunker.bsp
- BSP 版本 21，实体 100 个
- `light` × 34（点光源）
- `weapon_first_aid_kit` × 12
- `weapon_pain_pills_spawn` × 6（止痛药）
- `prop_door_rotating` × 5（旋转门）
- `trigger_multiple` × 5（多次触发）
- `weapon_ammo_spawn` × 4（弹药）
- `prop_dynamic` × 4（动态道具）
- `info_survivor_rescue` × 3
- `weapon_molotov_spawn` × 2
- `weapon_pipe_bomb_spawn` × 2
- `weapon_rifle_ak47_spawn` × 2
- `weapon_melee_spawn` × 2
- 高频模型：
  - 4 × `models/props_interiors/medicalcabinet02.mdl`
  - 4 × `models/props_doors/checkpoint_door_02.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02_static.mdl`
  - 1 × `models/props_doors/doormainmetalwindow01.mdl`

### 18_m37_thestreets12docks.bsp
- BSP 版本 21，实体 82 个
- `weapon_first_aid_kit` × 12
- `weapon_pain_pills_spawn` × 8（止痛药）
- `light` × 8（点光源）
- `trigger_multiple` × 6（多次触发）
- `func_simpleladder` × 5
- `weapon_ammo_spawn` × 4（弹药）
- `info_survivor_rescue` × 3
- `func_elevator` × 2（电梯）
- `func_breakable` × 2（可破物）
- `weapon_molotov_spawn` × 2
- `weapon_pipe_bomb_spawn` × 2
- `info_landmark` × 2
- 高频模型：
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/props_doors/doormainmetal01.mdl`
  - 1 × `models/props_vehicles/helicopter_rescue.mdl`
  - 1 × `models/props/terror/hamradio.mdl`

### 18_m38_90210.bsp
- BSP 版本 21，实体 146 个
- `light` × 58（点光源）
- `weapon_first_aid_kit` × 16
- `func_simpleladder` × 8
- `path_track` × 7
- `trigger_multiple` × 5（多次触发）
- `func_breakable` × 5（可破物）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_rifle_spawn` × 3
- `weapon_melee_spawn` × 3
- `weapon_molotov_spawn` × 3
- `info_survivor_rescue` × 3
- `prop_door_rotating` × 2（旋转门）
- 高频模型：
  - 3 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 1 × `models/props_c17/furnituretable001a.mdl`
  - 1 × `models/props_doors/doormainmetal01.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/w_models/weapons/w_minigun.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_02.mdl`

### 18_m39_basingse.bsp
- BSP 版本 21，实体 128 个
- `prop_physics` × 18（物理道具）
- `trigger_multiple` × 14（多次触发）
- `func_simpleladder` × 11
- `prop_dynamic` × 9（动态道具）
- `weapon_first_aid_kit` × 8
- `weapon_ammo_spawn` × 7（弹药）
- `light` × 5（点光源）
- `weapon_melee_spawn` × 4
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_adrenaline_spawn` × 4
- `env_explosion` × 3
- `info_survivor_rescue` × 3
- 高频模型：
  - 18 × `models/props/de_inferno/chairantique.mdl`
  - 9 × `models/props/de_inferno/tableantique.mdl`
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 3 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_03.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m3_thevoid.bsp
- BSP 版本 21，实体 46 个
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `trigger_proximity` × 4
- `weapon_ammo_spawn` × 3（弹药）
- `weapon_melee_spawn` × 3
- `weapon_molotov_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `upgrade_laser_sight` × 1
- `weapon_pipe_bomb_spawn` × 1
- `weapon_rifle_ak47_spawn` × 1
- `weapon_rifle_desert_spawn` × 1
- 高频模型：
  - 3 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_03.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`

### 18_m40_westernairtemple.bsp
- BSP 版本 21，实体 126 个
- `light` × 41（点光源）
- `weapon_first_aid_kit` × 12
- `trigger_multiple` × 11（多次触发）
- `info_survivor_rescue` × 6
- `weapon_ammo_spawn` × 5（弹药）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `func_elevator` × 3（电梯）
- `func_button` × 3（按钮）
- `logic_relay` × 3（逻辑中继）
- `env_fade` × 3（渐黑）
- `weapon_molotov_spawn` × 2
- `weapon_pipe_bomb_spawn` × 2
- 高频模型：
  - 6 × `models/editor/playerstart.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/props_doors/doormain01.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/weapons/melee/w_didgeridoo.mdl`

### 18_m4_thecampus.bsp
- BSP 版本 21，实体 56 个
- `weapon_first_aid_kit` × 13
- `func_simpleladder` × 8
- `trigger_multiple` × 5（多次触发）
- `weapon_melee_spawn` × 4
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_adrenaline_spawn` × 4
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `prop_door_rotating_checkpoint` × 1
- `weapon_molotov_spawn` × 1
- `weapon_smg_spawn` × 1
- 高频模型：
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`

### 18_m5_thestreets2.bsp
- BSP 版本 21，实体 39 个
- `weapon_first_aid_kit` × 8
- `trigger_multiple` × 5（多次触发）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_melee_spawn` × 3
- `weapon_molotov_spawn` × 2
- `weapon_ammo_spawn` × 2（弹药）
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `prop_door_rotating_checkpoint` × 1
- `weapon_vomitjar_spawn` × 1
- `weapon_smg_spawn` × 1
- 高频模型：
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`
  - 1 × `models/weapons/melee/w_tonfa.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/weapons/melee/w_frying_pan.mdl`

### 18_m6_theruins.bsp
- BSP 版本 21，实体 51 个
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 8（止痛药）
- `trigger_multiple` × 5（多次触发）
- `weapon_melee_spawn` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `prop_door_rotating` × 2（旋转门）
- `weapon_molotov_spawn` × 2
- `weapon_vomitjar_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `prop_door_rotating_checkpoint` × 1
- 高频模型：
  - 3 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`
  - 1 × `models/props_interiors/lamp_table02.mdl`

### 18_m7_furthestthing.bsp
- BSP 版本 21，实体 48 个
- `weapon_first_aid_kit` × 8
- `weapon_rifle_ak47_spawn` × 4
- `weapon_melee_spawn` × 4
- `weapon_rifle_m60_spawn` × 4
- `trigger_multiple` × 4（多次触发）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `weapon_ammo_spawn` × 2（弹药）
- `info_elevator_floor` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `info_survivor_position` × 1
- `prop_door_rotating` × 1（旋转门）
- 高频模型：
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 2 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`
  - 2 × `models/props/de_prodigy/ammo_can_02.mdl`

### 18_m8_castleofpantun.bsp
- BSP 版本 21，实体 44 个
- `weapon_first_aid_kit` × 8
- `weapon_pain_pills_spawn` × 4（止痛药）
- `info_survivor_rescue` × 3
- `trigger_multiple` × 3（多次触发）
- `weapon_rifle_spawn` × 2
- `weapon_rifle_desert_spawn` × 2
- `weapon_molotov_spawn` × 2
- `info_elevator_floor` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `weapon_vomitjar_spawn` × 1
- 高频模型：
  - 3 × `models/editor/playerstart.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 18_m9_quarantinezone.bsp
- BSP 版本 21，实体 91 个
- `light` × 19（点光源）
- `weapon_first_aid_kit` × 12
- `weapon_pain_pills_spawn` × 8（止痛药）
- `trigger_multiple` × 6（多次触发）
- `info_elevator_floor` × 4
- `weapon_adrenaline_spawn` × 4
- `func_button` × 3（按钮）
- `weapon_ammo_spawn` × 3（弹药）
- `func_elevator` × 2（电梯）
- `path_track` × 2
- `logic_relay` × 2（逻辑中继）
- `weapon_molotov_spawn` × 2
- 高频模型：
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/lighthouse/checkpoint_door_lighthouse02.mdl`

### 19_l4d_apocalypse01.bsp
- BSP 版本 20，实体 1082 个
- `prop_physics` × 293（物理道具）
- `prop_dynamic` × 147（动态道具）
- `prop_door_rotating` × 69（旋转门）
- `infodecal` × 64
- `func_button` × 59（按钮）
- `light_spot` × 51（聚光灯）
- `env_sprite` × 51
- `light` × 42（点光源）
- `func_brush` × 30（功能刷）
- `prop_car_glass` × 27
- `ambient_generic` × 24
- `weapon_first_aid_kit_spawn` × 14（医疗包）
- 高频模型：
  - 37 × `models/props_c17/chair_stool01a.mdl`
  - 32 × `models/props_doors/doormainmetalwindowsmall01.mdl`
  - 28 × `models/props_interiors/chair_cafeteria.mdl`
  - 25 × `models/llama/enclavetable.mdl`
  - 18 × `models/props_doors/doormainmetalsmall01.mdl`
  - 12 × `models/props_interiors/chair01.mdl`
  - 12 × `models/props_doors/doormain01.mdl`
  - 12 × `models/props_c17/hospital_cart01.mdl`

### 19_l4d_apocalypse02.bsp
- BSP 版本 20，实体 664 个
- `prop_physics` × 300（物理道具）
- `prop_dynamic` × 46（动态道具）
- `light` × 43（点光源）
- `infodecal` × 42
- `prop_door_rotating` × 33（旋转门）
- `prop_car_glass` × 31
- `env_sprite` × 26
- `light_spot` × 19（聚光灯）
- `point_spotlight` × 15
- `ambient_generic` × 12
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `keyframe_rope` × 8
- 高频模型：
  - 43 × `models/props_interiors/computer_keyboard.mdl`
  - 39 × `models/props_interiors/computer_monitor.mdl`
  - 33 × `models/props/cs_office/computer_mouse.mdl`
  - 32 × `models/props/cs_office/computer_caseb.mdl`
  - 26 × `models/props_c17/chair_office01a.mdl`
  - 24 × `models/props_doors/doormainmetal01.mdl`
  - 15 × `models/props_lab/binderbluelabel.mdl`
  - 15 × `models/props/cs_office/computer_caseB.mdl`

### 19_l4d_apocalypse03.bsp
- BSP 版本 20，实体 415 个
- `prop_physics` × 147（物理道具）
- `infodecal` × 34
- `func_breakable` × 30（可破物）
- `env_sprite` × 27
- `light_spot` × 24（聚光灯）
- `light` × 23（点光源）
- `prop_dynamic` × 12（动态道具）
- `prop_door_rotating` × 9（旋转门）
- `weapon_first_aid_kit_spawn` × 7（医疗包）
- `func_door_rotating` × 6
- `ambient_generic` × 5
- `move_rope` × 5
- 高频模型：
  - 18 × `models/props_interiors/computer_monitor.mdl`
  - 18 × `models/props/cs_office/computer_mouse.mdl`
  - 18 × `models/props_interiors/computer_keyboard.mdl`
  - 17 × `models/props/cs_office/computer_caseb.mdl`
  - 16 × `models/props_interiors/ibeam_breakable01.mdl`
  - 16 × `models/props_interiors/chair_cafeteria.mdl`
  - 14 × `models/props_c17/chair_stool01a.mdl`
  - 5 × `models/props_doors/doormainmetal01.mdl`

### 19_l4d_apocalypse04.bsp
- BSP 版本 20，实体 371 个
- `prop_physics` × 85（物理道具）
- `prop_car_glass` × 49
- `light_spot` × 44（聚光灯）
- `light` × 40（点光源）
- `env_sprite` × 39
- `prop_dynamic` × 24（动态道具）
- `point_spotlight` × 13
- `prop_door_rotating` × 13（旋转门）
- `weapon_first_aid_kit_spawn` × 10（医疗包）
- `beam_spotlight` × 9
- `func_door` × 4（滑门）
- `func_brush` × 4（功能刷）
- 高频模型：
  - 16 × `models/props_interiors/chair_cafeteria.mdl`
  - 12 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 12 × `models/props_vehicles/cara_69sedan_glass.mdl`
  - 11 × `models/props_doors/doormainmetalwindow01.mdl`
  - 8 × `models/props_vehicles/cara_69sedan.mdl`
  - 7 × `models/props_vehicles/utility_truck_windows.mdl`
  - 7 × `models/props_vehicles/cara_82hatchback_glass.mdl`
  - 7 × `models/props_furniture/cafe_barstool1.mdl`

### 19_l4d_apocalypse05.bsp
- BSP 版本 20，实体 458 个
- `func_door_rotating` × 130
- `move_rope` × 106
- `func_breakable` × 40（可破物）
- `prop_dynamic` × 33（动态道具）
- `light` × 24（点光源）
- `func_breakable_surf` × 16
- `func_door` × 11（滑门）
- `func_button` × 9（按钮）
- `func_rotating` × 8
- `prop_car_glass` × 7
- `prop_door_rotating` × 6（旋转门）
- `weapon_first_aid_kit_spawn` × 6（医疗包）
- 高频模型：
  - 12 × `models/props_wasteland/rockcliff_cluster01a.mdl`
  - 4 × `models/props_doors/doormainmetalwindow01.mdl`
  - 2 × `models/props_vehicles/cara_95sedan.mdl`
  - 2 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 2 × `models/props_vehicles/police_car_glass.mdl`
  - 2 × `models/props_vehicles/police_car.mdl`
  - 2 × `models/props_vehicles/police_car_lightbar.mdl`
  - 2 × `models/props_doors/doormainmetal01.mdl`

### 20_touhoumap.bsp
- BSP 版本 21，实体 955 个
- `func_brush` × 228（功能刷）
- `path_track` × 80
- `light` × 54（点光源）
- `beam_spotlight` × 44
- `ambient_generic` × 40
- `prop_physics` × 34（物理道具）
- `logic_relay` × 31（逻辑中继）
- `info_particle_system` × 29
- `prop_dynamic` × 28（动态道具）
- `trigger_teleport` × 23
- `func_simpleladder` × 23
- `info_particle_target` × 22
- 高频模型：
  - 13 × `models/props_lighting/searchlight_small_01.mdl`
  - 8 × `models/weapons/melee/w_electric_guitar.mdl`
  - 5 × `models/props_junk/explosive_box001.mdl`
  - 4 × `models/props_vehicles/floodlight_generator_pose02_static.mdl`
  - 4 × `models/props_junk/garbage_sodacan01a_fullsheet.mdl`
  - 3 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/props_street/trashbin01.mdl`
  - 2 × `models/deadbodies/dead_male_civilian_radio.mdl`

### 21_cc1.bsp
- BSP 版本 21，实体 722 个
- `prop_physics` × 440（物理道具）
- `light` × 68（点光源）
- `light_spot` × 66（聚光灯）
- `env_sprite` × 40
- `prop_dynamic` × 20（动态道具）
- `prop_door_rotating` × 12（旋转门）
- `ambient_generic` × 9
- `weapon_first_aid_kit_spawn` × 5（医疗包）
- `weapon_ammo_spawn` × 5（弹药）
- `weapon_chainsaw_spawn` × 5
- `prop_health_cabinet` × 4
- `info_survivor_position` × 4
- 高频模型：
  - 102 × `models/props_junk/garbage_beercan01a_crushed.mdl`
  - 69 × `models/props_windows/hotel_window_glass002.mdl`
  - 43 × `models/props_junk/garbage_glassbottle001a.mdl`
  - 32 × `models/props_urban/ashtray_stand001.mdl`
  - 21 × `models/props_downtown/phone_book.mdl`
  - 19 × `models/props_junk/garbage_plasticbottle001a_fullsheet.mdl`
  - 19 × `models/props_junk/garbage_coffeecup01a.mdl`
  - 18 × `models/props/de_train/light_security.mdl`

### 21_cc2.bsp
- BSP 版本 21，实体 649 个
- `prop_physics` × 226（物理道具）
- `light` × 149（点光源）
- `env_sprite` × 143
- `ambient_generic` × 39
- `func_brush` × 13（功能刷）
- `weapon_first_aid_kit_spawn` × 10（医疗包）
- `light_spot` × 6（聚光灯）
- `weapon_chainsaw_spawn` × 6
- `weapon_ammo_spawn` × 5（弹药）
- `weapon_grenade_launcher_spawn` × 3（榴弹）
- `weapon_rifle_m60_spawn` × 3
- `weapon_rifle_ak47_spawn` × 2
- 高频模型：
  - 122 × `models/props_debris/paintbucket01.mdl`
  - 50 × `models/props_junk/garbage_plasticbottle001a_fullsheet.mdl`
  - 23 × `models/props_junk/garbage_beercan01a_crushed.mdl`
  - 10 × `models/props_junk/propanecanister001a.mdl`
  - 6 × `models/props_junk/wood_pallet001a.mdl`
  - 5 × `models/props/terror/ammo_stack.mdl`
  - 4 × `models/props_windows/hotel_window_glass002.mdl`
  - 4 × `models/props_interiors/toiletpaperroll.mdl`

### 21_cc3.bsp
- BSP 版本 21，实体 202 个
- `prop_physics` × 110（物理道具）
- `prop_dynamic` × 28（动态道具）
- `func_brush` × 15（功能刷）
- `light_spot` × 4（聚光灯）
- `light` × 4（点光源）
- `weapon_first_aid_kit_spawn` × 3（医疗包）
- `weapon_hunting_rifle_spawn` × 2
- `postprocess_controller` × 2
- `env_fog_controller` × 2
- `color_correction` × 2
- `weapon_grenade_launcher_spawn` × 2（榴弹）
- `weapon_rifle_m60_spawn` × 2
- 高频模型：
  - 30 × `models/props_junk/garbage_plasticbottle001a_fullsheet.mdl`
  - 28 × `models/props/de_train/light_security.mdl`
  - 26 × `models/props_junk/garbage_beercan01a_crushed.mdl`
  - 25 × `models/props_debris/paintbucket01.mdl`
  - 22 × `models/props_urban/tire001.mdl`
  - 7 × `models/props_junk/wood_pallet001a.mdl`
  - 1 × `models/props_interiors/medicalcabinet02.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`

### 22_other.bsp
- BSP 版本 21，实体 122 个
- `light` × 69（点光源）
- `infodecal` × 8
- `func_breakable` × 4（可破物）
- `weapon_first_aid_kit` × 4
- `info_survivor_position` × 3
- `prop_dynamic` × 3（动态道具）
- `weapon_item_spawn` × 3
- `logic_auto` × 2（自动逻辑）
- `weapon_melee_spawn` × 2
- `weapon_pumpshotgun_spawn` × 2
- `prop_door_rotating_checkpoint` × 2
- `info_landmark` × 2
- 高频模型：
  - 2 × `models/props_c17/consolebox01a.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props/cs_italy/it_mkt_table2.mdl`

### 22_other2.bsp
- BSP 版本 21，实体 189 个
- `light` × 80（点光源）
- `env_explosion` × 44
- `infodecal` × 22
- `weapon_item_spawn` × 8
- `func_button` × 4（按钮）
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `weapon_ammo_spawn` × 3（弹药）
- `info_survivor_position` × 3
- `func_breakable` × 2（可破物）
- `info_landmark` × 2
- `prop_door_rotating_checkpoint` × 2
- `ambient_generic` × 2
- 高频模型：
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`

### 22_other3.bsp
- BSP 版本 21，实体 73 个
- `light` × 24（点光源）
- `info_survivor_position` × 5
- `weapon_first_aid_kit` × 4
- `func_button` × 4（按钮）
- `func_door` × 3（滑门）
- `weapon_ammo_spawn` × 2（弹药）
- `weapon_defibrillator_spawn` × 2
- `trigger_multiple` × 2（多次触发）
- `func_breakable` × 2（可破物）
- `prop_mounted_machine_gun` × 2
- `func_brush` × 2（功能刷）
- `worldspawn` × 1
- 高频模型：
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/w_models/weapons/w_minigun.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/props_mill/freightelevatorbutton02.mdl`

### 23_ash1.bsp
- BSP 版本 21，实体 763 个
- `light` × 141（点光源）
- `beam_spotlight` × 112
- `prop_door_rotating` × 107（旋转门）
- `func_simpleladder` × 80
- `light_spot` × 73（聚光灯）
- `env_sprite` × 52
- `func_brush` × 20（功能刷）
- `weapon_item_spawn` × 18
- `prop_physics` × 17（物理道具）
- `env_fire` × 16
- `prop_dynamic` × 9（动态道具）
- `logic_auto` × 7（自动逻辑）
- 高频模型：
  - 67 × `models/props/cs_office/light_ceiling.mdl`
  - 16 × `models/props_downtown/metal_door_112.mdl`
  - 13 × `models/weapons/melee/w_fireaxe.mdl`
  - 4 × `models/props_vehicles/car002a_physics.mdl`
  - 4 × `models/w_models/weapons/w_minigun.mdl`
  - 3 × `models/props_vehicles/cara_95sedan.mdl`
  - 3 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 3 × `models/props_vehicles/car005b_physics.mdl`

### 23_ash2.bsp
- BSP 版本 21，实体 272 个
- `prop_door_rotating` × 51（旋转门）
- `weapon_item_spawn` × 51
- `light` × 46（点光源）
- `func_simpleladder` × 17
- `prop_dynamic` × 8（动态道具）
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `func_button` × 6（按钮）
- `func_door` × 5（滑门）
- `info_game_event_proxy` × 5
- `ambient_music` × 5
- `weapon_melee_spawn` × 4
- `weapon_shotgun_chrome_spawn` × 4
- 高频模型：
  - 49 × `models/props_doors/doormain01.mdl`
  - 12 × `models/weapons/melee/w_fireaxe.mdl`
  - 4 × `models/props_equipment/elevator_buttons.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/props_lab/freightelevatorbutton.mdl`
  - 2 × `models/props_downtown/metal_door_112.mdl`
  - 2 × `models/editor/playerstart.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`

### 23_ash3.bsp
- BSP 版本 21，实体 754 个
- `light_spot` × 125（聚光灯）
- `beam_spotlight` × 108
- `env_sprite` × 89
- `func_simpleladder` × 71
- `light` × 53（点光源）
- `prop_physics` × 40（物理道具）
- `env_fire` × 31
- `func_brush` × 28（功能刷）
- `info_particle_target` × 26
- `info_particle_system` × 21
- `weapon_item_spawn` × 18
- `logic_relay` × 15（逻辑中继）
- 高频模型：
  - 11 × `models/weapons/melee/w_fireaxe.mdl`
  - 7 × `models/props_vehicles/cara_95sedan.mdl`
  - 7 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 6 × `models/props_unique/hospital/iv_pole.mdl`
  - 4 × `models/props_c17/hospital_cart01.mdl`
  - 4 × `models/props_vehicles/police_car_city.mdl`
  - 3 × `models/props_vehicles/car004a_physics.mdl`
  - 3 × `models/props_vehicles/police_car_city_glass.mdl`

### 23_ash4.bsp
- BSP 版本 21，实体 260 个
- `light` × 52（点光源）
- `weapon_item_spawn` × 33
- `func_brush` × 23（功能刷）
- `func_simpleladder` × 18
- `light_spot` × 12（聚光灯）
- `env_sprite` × 10
- `prop_door_rotating` × 10（旋转门）
- `func_breakable` × 10（可破物）
- `beam_spotlight` × 9
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `func_illusionary` × 9
- `env_fire` × 6
- 高频模型：
  - 11 × `models/weapons/melee/w_fireaxe.mdl`
  - 9 × `models/props_downtown/door_interior_128_01.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`
  - 1 × `models/props_industrial/warehouse_shelf004.mdl`

### 23_ash5.bsp
- BSP 版本 21，实体 476 个
- `func_simpleladder` × 114
- `weapon_item_spawn` × 57
- `beam_spotlight` × 38
- `light_spot` × 34（聚光灯）
- `logic_relay` × 30（逻辑中继）
- `env_sprite` × 24
- `info_particle_system` × 16
- `func_brush` × 13（功能刷）
- `info_particle_target` × 11
- `ambient_generic` × 10
- `logic_auto` × 8（自动逻辑）
- `weapon_spawn` × 8（武器补给）
- 高频模型：
  - 10 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/props_vehicles/cara_95sedan.mdl`
  - 3 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 2 × `models/props_downtown/door_interior_128_01.mdl`
  - 2 × `models/props_vehicles/police_car_city.mdl`
  - 2 × `models/props_vehicles/police_car_city_glass.mdl`
  - 1 × `models/props_vehicles/cara_95sedan_glass_alarm.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`

### 24_gensokyo_connection_m1.bsp
- BSP 版本 21，实体 185 个
- `prop_physics` × 47（物理道具）
- `light` × 29（点光源）
- `prop_dynamic` × 15（动态道具）
- `info_particle_system` × 9
- `light_spot` × 8（聚光灯）
- `prop_door_rotating` × 8（旋转门）
- `func_button_timed` × 8
- `logic_branch` × 7
- `weapon_pain_pills_spawn` × 4（止痛药）
- `keyframe_rope` × 4
- `trigger_once` × 2（一次性触发）
- `env_instructor_hint` × 2
- 高频模型：
  - 14 × `models/props/de_inferno/chairantique.mdl`
  - 12 × `models/props_interiors/chair01.mdl`
  - 10 × `models/props_junk/gascan001a.mdl`
  - 6 × `models/props_c17/furnituretable001a.mdl`
  - 4 × `models/props_unique/wooden_barricade.mdl`
  - 4 × `models/props_downtown/door_interior_112_01.mdl`
  - 3 × `models/props_doors/doormain_rural01.mdl`
  - 2 × `models/props_unique/wooden_barricade_gascans.mdl`

### 25_touhoumap_m1_d.bsp
- BSP 版本 21，实体 379 个
- `prop_dynamic` × 37（动态道具）
- `info_particle_system` × 25
- `func_brush` × 22（功能刷）
- `ambient_generic` × 20
- `light` × 19（点光源）
- `func_areaportal` × 15
- `func_simpleladder` × 15
- `func_rotating` × 15
- `func_nav_attribute_region` × 14
- `env_sprite` × 13
- `env_instructor_hint` × 13
- `move_rope` × 13
- 高频模型：
  - 5 × `models/props_lab/teleportring.mdl`
  - 4 × `models/survivors/survivor_gambler.mdl`
  - 3 × `models/props_junk/gnome.mdl`
  - 2 × `models/anim_wp/psphere_plug.mdl`
  - 2 × `models/props_interiors/medicalcabinet02.mdl`
  - 2 × `models/props_combine/combine_citadelcloudcenter.mdl`
  - 2 × `models/props_combine/combine_fence01b.mdl`
  - 2 × `models/props_critters/crow_group.mdl`

### 25_touhoumap_m2.bsp
- BSP 版本 21，实体 1062 个
- `infodecal` × 228
- `func_brush` × 72（功能刷）
- `prop_dynamic` × 68（动态道具）
- `light` × 50（点光源）
- `prop_physics` × 49（物理道具）
- `info_particle_system` × 47
- `env_sprite` × 46
- `ambient_generic` × 44
- `info_particle_target` × 41
- `logic_relay` × 32（逻辑中继）
- `func_areaportal` × 28
- `func_simpleladder` × 25
- 高频模型：
  - 9 × `models/props_junk/wood_crate001a.mdl`
  - 9 × `models/props_mining/antlion_detector_lights_lamp.mdl`
  - 9 × `models/props_junk/wood_crate002a.mdl`
  - 7 × `models/props_critters/crow_group.mdl`
  - 6 × `models/props_debris/concrete_debris256Pile001a.mdl`
  - 6 × `models/props_junk/gnome.mdl`
  - 6 × `models/props_canal/boat001a.mdl`
  - 5 × `models/props_combine/combine_fence01b.mdl`

### 25_touhoumap_m3_fake.bsp
- BSP 版本 21，实体 7 个
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）
- `prop_dynamic` × 1（动态道具）
- `func_button` × 1（按钮）
- `env_outtro_stats` × 1
- `info_landmark` × 1
- `light` × 1（点光源）
- 高频模型：
  - 1 × `models/props_unique/generator_switch_01.mdl`

### 26_ls_map1-2.bsp
- BSP 版本 21，实体 2030 个
- `infodecal` × 278
- `prop_dynamic` × 184（动态道具）
- `light` × 157（点光源）
- `move_rope` × 133
- `ambient_generic` × 120
- `trigger_once` × 115（一次性触发）
- `func_breakable` × 113（可破物）
- `env_explosion` × 103
- `trigger_hurt` × 101（伤害区）
- `filter_activator_team` × 82
- `prop_physics` × 62（物理道具）
- `logic_relay` × 58（逻辑中继）
- 高频模型：
  - 44 × `models/propper/72fanbubingdilei/72fanbubingdilei.mdl`
  - 31 × `models/propper/ls_map1-2/66fanbubingdingxiangdilei.mdl`
  - 31 × `models/propper/ls_map1-2/66fanbubingdingxiangdileibaohou.mdl`
  - 22 × `models/weapons/melee/w_fireaxe.mdl`
  - 18 × `models/msd_custom/chscm/zhuliche.mdl`
  - 18 × `models/props_doors/doormainmetal01.mdl`
  - 17 × `models/propper/72fanTANKdilei/72fanTANKdilei.mdl`
  - 15 × `models/props_doors/doormainmetalsmall01.mdl`

### 27_night_megacity_1.bsp
- BSP 版本 21，实体 261 个
- `func_simpleladder` × 45
- `light` × 36（点光源）
- `env_sprite` × 31
- `prop_physics` × 23（物理道具）
- `prop_dynamic` × 17（动态道具）
- `func_breakable` × 11（可破物）
- `ambient_generic` × 9
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `beam_spotlight` × 8
- `path_track` × 7
- `weapon_spawn` × 5（武器补给）
- `info_survivor_position` × 4
- 高频模型：
  - 16 × `models/props_vehicles/tire001a_tractor.mdl`
  - 6 × `models/props_junk/cardboard_box04.mdl`
  - 5 × `models/editor/gun_helper.mdl`
  - 4 × `models/survivors/survivor_gambler.mdl`
  - 3 × `models/props_mill/freightelevatorbutton01.mdl`
  - 3 × `models/weapons/melee/w_pitchfork.mdl`
  - 2 × `models/props_critters/crow_group.mdl`
  - 2 × `models/props_downtown/door_interior_112_01.mdl`

### 27_night_megacity_2.bsp
- BSP 版本 21，实体 412 个
- `light` × 115（点光源）
- `env_sprite` × 60
- `prop_physics` × 44（物理道具）
- `beam_spotlight` × 32
- `info_zombie_spawn` × 24（僵尸刷新点）
- `prop_dynamic` × 10（动态道具）
- `func_simpleladder` × 10
- `func_door` × 10（滑门）
- `func_brush` × 9（功能刷）
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `weapon_scavenge_item_spawn` × 8
- `func_breakable` × 8（可破物）
- 高频模型：
  - 24 × `models/infected/common_male_formal.mdl`
  - 14 × `models/props_junk/shoe001a.mdl`
  - 8 × `models/props_junk/gascan001a.mdl`
  - 6 × `models/props_interiors/book_gib06.mdl`
  - 5 × `models/props_doors/doorglassmain01.mdl`
  - 5 × `models/props_interiors/waterbottle.mdl`
  - 5 × `models/props_interiors/book_gib05.mdl`
  - 5 × `models/props_interiors/book_gib04.mdl`

### 27_night_megacity_3.bsp
- BSP 版本 21，实体 285 个
- `light` × 26（点光源）
- `info_particle_system` × 22
- `env_sprite` × 21
- `prop_dynamic` × 19（动态道具）
- `prop_physics` × 19（物理道具）
- `info_particle_target` × 16
- `info_zombie_spawn` × 14（僵尸刷新点）
- `func_breakable` × 10（可破物）
- `weapon_first_aid_kit_spawn` × 10（医疗包）
- `commentary_zombie_spawner` × 10
- `ambient_generic` × 9
- `move_rope` × 7
- 高频模型：
  - 14 × `models/infected/common_male_formal.mdl`
  - 10 × `models/infected/hunter.mdl`
  - 5 × `models/props_doors/doorglassmain01.mdl`
  - 5 × `models/props_interiors/waterbottle.mdl`
  - 4 × `models/survivors/survivor_gambler.mdl`
  - 4 × `models/props_urban/roof_tower001.mdl`
  - 4 × `models/props/de_prodigy/wood_pallet_01.mdl`
  - 4 × `models/props_equipment/fountain_drinks.mdl`

### 28_source2_m1.bsp
- BSP 版本 21，实体 383 个
- `light` × 84（点光源）
- `func_breakable` × 57（可破物）
- `prop_dynamic` × 38（动态道具）
- `light_spot` × 26（聚光灯）
- `prop_physics` × 18（物理道具）
- `env_sprite` × 16
- `info_particle_system` × 14
- `prop_door_rotating` × 10（旋转门）
- `func_brush` × 10（功能刷）
- `func_button` × 9（按钮）
- `prop_ragdoll` × 9
- `keyframe_rope` × 9
- 高频模型：
  - 7 × `models/props/terror/ammo_stack.mdl`
  - 6 × `models/infected/common_male_jimmy.mdl`
  - 5 × `models/props/lab_chair/lab_chair.mdl`
  - 4 × `models/props/de_nuke/hr_nuke/metal_door_001/metal_door_002_lock.mdl`
  - 4 × `models/darkwood/laptop_d.mdl`
  - 4 × `models/anim_wp/circle_shield/circle_shield.mdl`
  - 4 × `models/models/keymodel/key.mdl`
  - 3 × `models/weapons/melee/w_fireaxe.mdl`

### 28_source2_m2.bsp
- BSP 版本 21，实体 429 个
- `env_sprite` × 96
- `light` × 85（点光源）
- `func_brush` × 68（功能刷）
- `env_beam` × 48
- `trigger_hurt` × 37（伤害区）
- `trigger_teleport` × 18
- `func_simpleladder` × 14
- `trigger_once` × 9（一次性触发）
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `weapon_spawn` × 5（武器补给）
- `func_movelinear` × 5
- `info_teleport_destination` × 3
- 高频模型：
  - 17 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/props_interiors/waterbottle.mdl`
  - 2 × `models/props_industrial/barrel_fuel.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/props_downtown/metal_door_112_dm01_01.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`

### 28_source2_m3.bsp
- BSP 版本 21，实体 425 个
- `env_sprite` × 80
- `light` × 60（点光源）
- `env_beam` × 40
- `prop_dynamic` × 34（动态道具）
- `trigger_multiple` × 23（多次触发）
- `light_spot` × 21（聚光灯）
- `logic_relay` × 20（逻辑中继）
- `func_door` × 13（滑门）
- `ambient_generic` × 11
- `func_brush` × 11（功能刷）
- `weapon_first_aid_kit_spawn` × 10（医疗包）
- `weapon_spawn` × 8（武器补给）
- 高频模型：
  - 24 × `models/props/terror/ammo_stack.mdl`
  - 16 × `models/infected/common_male01.mdl`
  - 6 × `models/weapons/melee/w_fireaxe.mdl`
  - 6 × `models/editor/playerstart.mdl`
  - 4 × `models/props_junk/dumpster.mdl`
  - 4 × `models/infected/hunter.mdl`
  - 4 × `models/infected/jockey.mdl`
  - 4 × `models/infected/charger.mdl`

### 28_source2_m4.bsp
- BSP 版本 21，实体 426 个
- `light` × 79（点光源）
- `func_simpleladder` × 41
- `prop_door_rotating` × 36（旋转门）
- `env_sprite` × 36
- `keyframe_rope` × 23
- `light_spot` × 22（聚光灯）
- `prop_physics` × 21（物理道具）
- `prop_dynamic` × 16（动态道具）
- `move_rope` × 14
- `func_illusionary` × 11
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `func_button` × 7（按钮）
- 高频模型：
  - 19 × `models/props/de_train/hr_t/gate_fence_a/gate_fence_b.mdl`
  - 14 × `models/props/terror/ammo_stack.mdl`
  - 7 × `models/props_downtown/metal_door_112.mdl`
  - 5 × `models/weapons/melee/w_fireaxe.mdl`
  - 4 × `models/w_models/weapons/w_sniper_mini14.mdl`
  - 3 × `models/props_doors/doorfreezer01.mdl`
  - 3 × `models/w_models/weapons/w_rifle_m16a2.mdl`
  - 2 × `models/props/de_inferno/hr_i/step_b/step_b1.mdl`

### 29_l4_shanghai1.bsp
- BSP 版本 21，实体 172 个
- `light` × 103（点光源）
- `func_illusionary` × 27
- `weapon_item_spawn` × 7
- `info_survivor_position` × 4
- `weapon_first_aid_kit` × 4
- `info_zombie_spawn` × 4（僵尸刷新点）
- `light_environment` × 2
- `weapon_melee_spawn` × 2
- `trigger_once` × 2（一次性触发）
- `worldspawn` × 1
- `info_changelevel` × 1
- `info_landmark` × 1
- 高频模型：
  - 1 × `models/props_doors/checkpoint_door_-02_static.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`

### 29_l4_shanghai2.bsp
- BSP 版本 21，实体 53 个
- `light` × 9（点光源）
- `func_illusionary` × 9
- `weapon_item_spawn` × 9
- `info_survivor_position` × 4
- `light_environment` × 2
- `func_precipitation` × 2
- `trigger_once` × 2（一次性触发）
- `weapon_melee_spawn` × 2
- `info_landmark` × 2
- `worldspawn` × 1
- `weapon_spawn` × 1（武器补给）
- `infodecal` × 1
- 高频模型：
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`

### 29_l4_shanghai3.bsp
- BSP 版本 21，实体 77 个
- `func_illusionary` × 18
- `light` × 11（点光源）
- `info_zombie_spawn` × 6（僵尸刷新点）
- `infodecal` × 6
- `weapon_item_spawn` × 6
- `trigger_once` × 4（一次性触发）
- `info_survivor_position` × 4
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `weapon_ammo_spawn` × 3（弹药）
- `info_landmark` × 2
- `worldspawn` × 1
- `info_changelevel` × 1
- 高频模型：
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`

### 29_l4_shanghai4.bsp
- BSP 版本 21，实体 97 个
- `weapon_item_spawn` × 18
- `infodecal` × 11
- `func_illusionary` × 9
- `light` × 8（点光源）
- `trigger_once` × 7（一次性触发）
- `weapon_ammo_spawn` × 7（弹药）
- `info_zombie_spawn` × 5（僵尸刷新点）
- `info_survivor_position` × 4
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `weapon_spawn` × 4（武器补给）
- `func_wall_toggle` × 3
- `prop_physics_multiplayer` × 2
- 高频模型：
  - 7 × `models/props_unique/spawn_apartment/coffeeammo.mdl`
  - 1 × `models/props_c17/furniturechair001a.mdl`
  - 1 × `models/props_furniture/it_mkt_table2.mdl`
  - 1 × `models/shanghai/tree1.mdl`

### 30_bh_z_m1.bsp
- BSP 版本 21，实体 336 个
- `func_simpleladder` × 61
- `prop_dynamic` × 41（动态道具）
- `trigger_once` × 34（一次性触发）
- `func_rotating` × 33
- `prop_physics` × 29（物理道具）
- `weapon_spawn` × 17（武器补给）
- `trigger_hurt_ghost` × 14
- `weapon_first_aid_kit_spawn` × 10（医疗包）
- `weapon_ammo_spawn` × 8（弹药）
- `prop_door_rotating` × 5（旋转门）
- `info_survivor_position` × 4
- `point_viewcontrol_survivor` × 4
- 高频模型：
  - 33 × `models/prop_/pl_coin_01.mdl`
  - 25 × `models/props/terror/ammo_stack.mdl`
  - 15 × `models/props_vehicles/police_car_rural.mdl`
  - 5 × `models/props_urban/outhouse_door001.mdl`
  - 4 × `models/props_fairgrounds/alligator.mdl`
  - 4 × `models/weapons/melee/w_fireaxe.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props_junk/dumpster_2.mdl`

### 30_bh_z_m2.bsp
- BSP 版本 21，实体 119 个
- `func_simpleladder` × 47
- `weapon_spawn` × 8（武器补给）
- `prop_physics` × 7（物理道具）
- `weapon_first_aid_kit_spawn` × 5（医疗包）
- `func_brush` × 4（功能刷）
- `ambient_generic` × 4
- `weapon_ammo_spawn` × 4（弹药）
- `logic_relay` × 3（逻辑中继）
- `prop_door_rotating_checkpoint` × 2
- `prop_dynamic` × 2（动态道具）
- `env_soundscape` × 2（声景）
- `info_landmark` × 2
- 高频模型：
  - 12 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/props_vehicles/police_car_rural.mdl`
  - 2 × `models/props_junk/dumpster_2.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`
  - 1 × `models/props/de_prodigy/pushcart.mdl`
  - 1 × `models/props_urban/outhouse_door001.mdl`
  - 1 × `models/props_urban/shopping_cart001.mdl`
  - 1 × `models/editor/playerstart.mdl`

### 30_bh_z_m3.bsp
- BSP 版本 21，实体 301 个
- `func_simpleladder` × 59
- `prop_dynamic` × 37（动态道具）
- `trigger_once` × 36（一次性触发）
- `func_brush` × 32（功能刷）
- `func_rotating` × 30
- `light` × 18（点光源）
- `infodecal` × 14
- `prop_door_rotating` × 6（旋转门）
- `weapon_spawn` × 6（武器补给）
- `func_nav_blocker` × 5
- `func_nav_attribute_region` × 4
- `weapon_ammo_spawn` × 4（弹药）
- 高频模型：
  - 30 × `models/prop_/pl_coin_01.mdl`
  - 10 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/props_downtown/metal_door_112.mdl`
  - 3 × `models/editor/playerstart.mdl`
  - 2 × `models/props_unique/generator_switch_01.mdl`
  - 2 × `models/props_doors/emergency_exit_sign.mdl`
  - 2 × `models/props_doors/doormainmetal01.mdl`
  - 1 × `models/props/cs_assault/handtruck.mdl`

### 30_bh_z_m5.bsp
- BSP 版本 21，实体 76 个
- `func_simpleladder` × 15
- `beam_spotlight` × 8
- `weapon_first_aid_kit_spawn` × 5（医疗包）
- `weapon_spawn` × 5（武器补给）
- `info_survivor_position` × 4
- `func_nav_attribute_region` × 3
- `light` × 2（点光源）
- `weapon_melee_spawn` × 2
- `func_brush` × 2（功能刷）
- `trigger_multiple` × 2（多次触发）
- `info_game_event_proxy` × 2
- `weapon_pain_pills_spawn` × 2（止痛药）
- 高频模型：
  - 6 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props/terror/hamradio.mdl`
  - 1 × `models/weapons/melee/w_fireaxe.mdl`
  - 1 × `models/weapons/melee/w_electric_guitar.mdl`

### 31_hystyria_m1_border.bsp
- BSP 版本 21，实体 415 个
- `infodecal` × 149
- `prop_physics` × 56（物理道具）
- `prop_car_glass` × 45
- `light` × 21（点光源）
- `weapon_item_spawn` × 19
- `weapon_spawn` × 12（武器补给）
- `logic_relay` × 10（逻辑中继）
- `prop_door_rotating` × 9（旋转门）
- `func_brush` × 8（功能刷）
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `light_spot` × 8（聚光灯）
- `point_template` × 5（模板）
- 高频模型：
  - 7 × `models/props_doors/doormainmetal01.mdl`
  - 6 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 6 × `models/props/cs_office/computer_caseb.mdl`
  - 6 × `models/props_office/computer_monitor_01.mdl`
  - 6 × `models/props/cs_office/computer_mouse.mdl`
  - 5 × `models/props_vehicles/cara_69sedan_glass.mdl`
  - 5 × `models/props_vehicles/cara_84sedan_glass.mdl`
  - 5 × `models/props/cs_office/phone.mdl`

### 31_hystyria_m2_forest.bsp
- BSP 版本 21，实体 320 个
- `infodecal` × 46
- `prop_physics` × 41（物理道具）
- `weapon_item_spawn` × 31
- `weapon_spawn` × 18（武器补给）
- `prop_dynamic_override` × 17
- `light` × 16（点光源）
- `prop_car_glass` × 15
- `light_spot` × 12（聚光灯）
- `prop_door_rotating` × 9（旋转门）
- `trigger_once` × 9（一次性触发）
- `logic_relay` × 9（逻辑中继）
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- 高频模型：
  - 8 × `models/props_doors/doormainmetal01.mdl`
  - 3 × `models/props_junk/garbage_milkcarton002a_fullsheet.mdl`
  - 3 × `models/props_unique/hospital/iv_pole.mdl`
  - 2 × `models/props_vehicles/cara_69sedan_glass.mdl`
  - 2 × `models/props_vehicles/cara_84sedan_glass.mdl`
  - 2 × `models/props_vehicles/cara_95sedan_wrecked_glass.mdl`
  - 2 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`

### 31_hystyria_m3_base.bsp
- BSP 版本 21，实体 356 个
- `infodecal` × 90
- `prop_physics` × 69（物理道具）
- `prop_door_rotating` × 41（旋转门）
- `weapon_item_spawn` × 21
- `weapon_spawn` × 19（武器补给）
- `prop_dynamic` × 16（动态道具）
- `light` × 15（点光源）
- `logic_relay` × 13（逻辑中继）
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `commentary_zombie_spawner` × 6
- `info_zombie_spawn` × 6（僵尸刷新点）
- `func_brush` × 4（功能刷）
- 高频模型：
  - 25 × `models/props_interiors/chair_cafeteria.mdl`
  - 19 × `models/props_doors/doormainmetal01.mdl`
  - 14 × `models/props_doors/doormainmetalwindow01.mdl`
  - 10 × `models/props_junk/furnituremattress001a.mdl`
  - 7 × `models/props_doors/doorfreezer01.mdl`
  - 6 × `models/props_interiors/elevator_arrows.mdl`
  - 4 × `models/props_urban/hotel_bathroom_mirror001.mdl`
  - 3 × `models/props_equipment/elevator_buttons.mdl`

### 31_hystyria_m4_village.bsp
- BSP 版本 20，实体 215 个
- `logic_relay` × 29（逻辑中继）
- `point_template` × 26（模板）
- `prop_physics` × 17（物理道具）
- `weapon_first_aid_kit_spawn` × 16（医疗包）
- `weapon_item_spawn` × 12
- `info_zombie_spawn` × 10（僵尸刷新点）
- `prop_door_rotating` × 9（旋转门）
- `logic_case` × 9
- `prop_car_glass` × 6
- `func_simpleladder` × 6
- `weapon_ammo_spawn` × 4（弹药）
- `weapon_pistol_spawn` × 4（手枪补给）
- 高频模型：
  - 8 × `models/props_doors/doormain01.mdl`
  - 6 × `models/props_interiors/chair01.mdl`
  - 4 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/props_vents/ventbreakable01.mdl`
  - 1 × `models/props_interiors/tv.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/props_downtown/door_interior_112_01.mdl`
  - 1 × `models/props/terror/hamradio.mdl`

### 32_winter.bsp
- BSP 版本 21，实体 406 个
- `info_node` × 219
- `env_sprite` × 59
- `light` × 59（点光源）
- `prop_dynamic` × 20（动态道具）
- `weapon_scavenge_item_spawn` × 20
- `func_door_rotating` × 5
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `env_outtro_stats` × 2
- `ambient_generic` × 2
- `weapon_spawn` × 2（武器补给）
- `func_nav_attribute_region` × 2
- `weapon_defibrillator_spawn` × 2
- 高频模型：
  - 12 × `models/snow_grass.mdl`
  - 3 × `models/props/du_barl1.mdl`
  - 1 × `models/czeror/models/vehicles/snowcat.mdl`
  - 1 × `models/opfor/items/w_nest.mdl`
  - 1 × `models/forklift.mdl`
  - 1 × `models/props_vehicles/racecar_damaged.mdl`
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_placeable/gas_nozzle.mdl`

### 33_landmark.bsp
- BSP 版本 21，实体 633 个
- `prop_physics` × 164（物理道具）
- `func_breakable` × 73（可破物）
- `infodecal` × 67
- `func_simpleladder` × 42
- `weapon_molotov_spawn` × 29
- `keyframe_rope` × 24
- `light_spot` × 19（聚光灯）
- `weapon_pipe_bomb_spawn` × 19
- `func_areaportal` × 18
- `env_soundscape` × 17（声景）
- `func_illusionary` × 14
- `weapon_pain_pills_spawn` × 14（止痛药）
- 高频模型：
  - 23 × `models/props_junk/propanecanister001a.mdl`
  - 18 × `models/props_junk/gascan001a.mdl`
  - 14 × `models/props_c17/oildrum001.mdl`
  - 10 × `models/props_interiors/chair_office2.mdl`
  - 9 × `models/props_windows/window_industrial.mdl`
  - 9 × `models/props/cs_office/Cardboard_box01.mdl`
  - 7 × `models/props_lab/monitor02.mdl`
  - 6 × `models/props/cs_office/Cardboard_box02.mdl`

### 33_landmark2.bsp
- BSP 版本 21，实体 631 个
- `infodecal` × 150
- `prop_physics` × 108（物理道具）
- `prop_dynamic` × 90（动态道具）
- `light` × 88（点光源）
- `prop_door_rotating` × 34（旋转门）
- `weapon_pistol_spawn` × 31（手枪补给）
- `weapon_pipe_bomb_spawn` × 16
- `weapon_molotov_spawn` × 14
- `weapon_first_aid_kit_spawn` × 11（医疗包）
- `weapon_pain_pills_spawn` × 9（止痛药）
- `point_template` × 7（模板）
- `weapon_rifle_spawn` × 7
- 高频模型：
  - 85 × `models/props_lighting/light_shop.mdl`
  - 24 × `models/w_models/weapons/w_pistol_1911.mdl`
  - 19 × `models/props_interiors/chair_cafeteria.mdl`
  - 10 × `models/props_interiors/chair_office2.mdl`
  - 10 × `models/props/cs_office/computer_caseb.mdl`
  - 10 × `models/props_interiors/computer_monitor.mdl`
  - 10 × `models/props/cs_office/computer_mouse.mdl`
  - 10 × `models/props_interiors/computer_keyboard.mdl`

### 33_landmark3.bsp
- BSP 版本 21，实体 393 个
- `prop_physics_multiplayer` × 91
- `infodecal` × 39
- `prop_dynamic` × 35（动态道具）
- `env_soundscape` × 32（声景）
- `weapon_molotov_spawn` × 17
- `beam_spotlight` × 13
- `info_particle_system` × 13
- `light` × 11（点光源）
- `env_sprite` × 11
- `prop_door_rotating` × 11（旋转门）
- `weapon_pipe_bomb_spawn` × 10
- `light_spot` × 9（聚光灯）
- 高频模型：
  - 32 × `models/props_interiors/desk_metal.mdl`
  - 15 × `models/props_windows/window_industrial.mdl`
  - 9 × `models/props_doors/doormainmetal01.mdl`
  - 7 × `models/editor/playerstart.mdl`
  - 6 × `models/props_junk/wood_crate001a.mdl`
  - 5 × `models/props/cs_office/chair_office.mdl`
  - 5 × `models/props_c17/oildrum001.mdl`
  - 4 × `models/props/cs_office/computer_caseb.mdl`

### 33_landmark4.bsp
- BSP 版本 21，实体 327 个
- `env_fire` × 51
- `info_zombie_spawn` × 44（僵尸刷新点）
- `light` × 36（点光源）
- `path_track` × 29
- `prop_dynamic` × 14（动态道具）
- `prop_physics` × 13（物理道具）
- `weapon_spawn` × 12（武器补给）
- `weapon_first_aid_kit_spawn` × 12（医疗包）
- `info_survivor_position` × 9
- `weapon_ammo_spawn` × 7（弹药）
- `beam_spotlight` × 7
- `trigger_push` × 6
- 高频模型：
  - 7 × `models/w_models/weapons/w_pistol_1911.mdl`
  - 6 × `models/props_interiors/chair01.mdl`
  - 6 × `models/hybridphysx/apc_wheels.mdl`
  - 5 × `models/props/terror/ammo_stack.mdl`
  - 4 × `models/w_models/weapons/w_rifle_m16a2.mdl`
  - 4 × `models/w_models/weapons/w_autoshot_m4super.mdl`
  - 4 × `models/w_models/weapons/w_sniper_mini14.mdl`
  - 4 × `models/props_doors/doormainmetal01.mdl`

### 33_street.bsp
- BSP 版本 21，实体 150 个
- `light` × 23（点光源）
- `env_fire` × 20
- `infodecal` × 12
- `prop_physics` × 10（物理道具）
- `weapon_item_spawn` × 9
- `weapon_first_aid_kit_spawn` × 7（医疗包）
- `prop_dynamic` × 6（动态道具）
- `prop_ragdoll` × 5
- `func_simpleladder` × 5
- `weapon_spawn` × 4（武器补给）
- `info_survivor_position` × 4
- `point_viewcontrol_survivor` × 4
- 高频模型：
  - 4 × `models/props_junk/gascan001a.mdl`
  - 2 × `models/deadbodies/dead_police_male01.mdl`
  - 2 × `models/deadbodies/dead_military_male01.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/w_models/weapons/w_autoshot_m4super.mdl`
  - 2 × `models/w_models/weapons/w_rifle_m16a2.mdl`
  - 1 × `models/props_junk/garbage_spraypaintcan01a.mdl`
  - 1 × `models/props_junk/garbage_sodacan01a.mdl`

### 34_wienerdinner_map.bsp
- BSP 版本 21，实体 541 个
- `func_brush` × 73（功能刷）
- `logic_relay` × 54（逻辑中继）
- `func_button_timed` × 44
- `logic_case` × 38
- `func_occluder` × 38
- `func_breakable` × 29（可破物）
- `game_player_equip` × 29
- `ambient_generic` × 27
- `func_simpleladder` × 22
- `light_spot` × 17（聚光灯）
- `beam_spotlight` × 16
- `func_illusionary` × 16
- 高频模型：
  - 6 × `models/props_junk/gnome.mdl`
  - 3 × `models/props/de_nuke/light_red2.mdl`
  - 2 × `models/props_fairgrounds/gallery_button.mdl`
  - 2 × `models/props_vehicles/generatortrailer01.mdl`
  - 1 × `models/props_doors/doormain01.mdl`
  - 1 × `models/props_street/police_barricade2.mdl`
  - 1 × `models/props_unique/generator_switch_01.mdl`
  - 1 × `models/props_vehicles/truck003a.mdl`

### 35_enter.bsp
- BSP 版本 21，实体 73 个
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `prop_dynamic` × 5（动态道具）
- `move_rope` × 5
- `ambient_generic` × 5
- `info_survivor_position` × 4
- `path_track` × 4
- `weapon_spawn` × 4（武器补给）
- `env_fade` × 3（渐黑）
- `env_fog_controller` × 2
- `trigger_hurt` × 2（伤害区）
- `func_nav_blocker` × 2
- `env_fire` × 2
- 高频模型：
  - 2 × `models/props_wasteland/exterior_fence001a.mdl`
  - 1 × `models/props_vehicles/deliveryvan_armored.mdl`
  - 1 × `models/props_vehicles/boat_fishing02_static.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`
  - 1 × `models/props_mill/freightelevatorbutton01.mdl`
  - 1 × `models/props_vehicles/cara_82hatchback_wrecked.mdl`

### 35_map2bridge.bsp
- BSP 版本 21，实体 108 个
- `light` × 14（点光源）
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `info_particle_system` × 9
- `info_particle_target` × 9
- `move_rope` × 5
- `env_sprite` × 5
- `info_survivor_position` × 4
- `prop_dynamic` × 4（动态道具）
- `env_fire` × 3
- `weapon_spawn` × 3（武器补给）
- `weapon_melee_spawn` × 3
- `prop_door_rotating_checkpoint` × 2
- 高频模型：
  - 2 × `models/props_wasteland/exterior_fence001a.mdl`
  - 1 × `models/props_vehicles/boat_fishing02_static.mdl`
  - 1 × `models/props_doors/checkpoint_door_-01.mdl`
  - 1 × `models/props_vehicles/cara_82hatchback_wrecked.mdl`
  - 1 × `models/props_equipment/cargo_container01.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02.mdl`

### 35_map3citystart.bsp
- BSP 版本 21，实体 84 个
- `env_sprite` × 29
- `func_brush` × 6（功能刷）
- `weapon_first_aid_kit_spawn` × 6（医疗包）
- `info_survivor_position` × 4
- `light` × 4（点光源）
- `light_spot` × 4（聚光灯）
- `weapon_molotov_spawn` × 3
- `point_spotlight` × 3
- `prop_door_rotating` × 2（旋转门）
- `trigger_once` × 2（一次性触发）
- `weapon_spawn` × 2（武器补给）
- `worldspawn` × 1
- 高频模型：
  - 1 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/props_doors/door_rotate_112.mdl`
  - 1 × `models/props_downtown/metal_door_112_noskins_dm01_01.mdl`
  - 1 × `models/props/cs_militia/refrigerator01.mdl`
  - 1 × `models/props_doors/checkpoint_door_-02_static.mdl`

### 35_map4stadium.bsp
- BSP 版本 21，实体 188 个
- `env_sprite` × 22
- `beam_spotlight` × 18
- `light_spot` × 15（聚光灯）
- `prop_physics` × 15（物理道具）
- `light` × 9（点光源）
- `weapon_first_aid_kit_spawn` × 8（医疗包）
- `ambient_generic` × 6
- `prop_car_glass` × 6
- `trigger_hurt` × 6（伤害区）
- `info_particle_system` × 6
- `logic_auto` × 6（自动逻辑）
- `logic_relay` × 6（逻辑中继）
- 高频模型：
  - 9 × `models/props_unique/hospital/iv_pole.mdl`
  - 6 × `models/props_c17/hospital_cart01.mdl`
  - 3 × `models/props_vehicles/cara_95sedan.mdl`
  - 3 × `models/props_vehicles/cara_95sedan_glass_alarm.mdl`
  - 3 × `models/props_vehicles/cara_95sedan_glass.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`
  - 1 × `models/props_doors/checkpoint_door_02.mdl`
  - 1 × `models/hybridphysx/animated_construction_lift.mdl`

### 35_map5escape.bsp
- BSP 版本 21，实体 80 个
- `light` × 9（点光源）
- `func_brush` × 7（功能刷）
- `prop_dynamic` × 6（动态道具）
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `info_survivor_position` × 4
- `prop_door_rotating` × 4（旋转门）
- `env_sprite` × 3
- `light_spot` × 3（聚光灯）
- `weapon_ammo_spawn` × 2（弹药）
- `trigger_hurt` × 2（伤害区）
- `weapon_spawn` × 2（武器补给）
- `point_spotlight` × 2
- 高频模型：
  - 3 × `models/props_doors/door_rotate_112.mdl`
  - 1 × `models/props/de_prodigy/ammo_can_03.mdl`
  - 1 × `models/props_unique/generator_switch_01.mdl`
  - 1 × `models/props_downtown/door_interior_112_01.mdl`
  - 1 × `models/props_downtown/light01_32.mdl`
  - 1 × `models/props_street/signhotel01.mdl`
  - 1 × `models/props_equipment/elevator_buttons.mdl`
  - 1 × `models/props/cs_assault/light_shop2.mdl`

### 36_dw_complex.bsp
- BSP 版本 21，实体 2340 个
- `prop_physics` × 429（物理道具）
- `infodecal` × 293
- `light` × 284（点光源）
- `prop_dynamic` × 157（动态道具）
- `env_sprite` × 145
- `light_spot` × 132（聚光灯）
- `weapon_item_spawn` × 125
- `func_areaportal` × 110
- `func_breakable` × 69（可破物）
- `ambient_generic` × 51
- `info_particle_system` × 43
- `prop_door_rotating` × 40（旋转门）
- 高频模型：
  - 60 × `models/props/cs_office/light_inset.mdl`
  - 44 × `models/props_interiors/chair_office2.mdl`
  - 28 × `models/props_doors/door_sliding_112.mdl`
  - 27 × `models/props/cs_office/computer_caseb.mdl`
  - 25 × `models/props/cs_office/computer_mouse.mdl`
  - 25 × `models/props_doors/doormainmetalwindow01.mdl`
  - 23 × `models/props_office/computer_monitor_01.mdl`
  - 23 × `models/cire992/props2/containerkitchen01.mdl`

### 36_dw_final.bsp
- BSP 版本 21，实体 1046 个
- `prop_physics` × 285（物理道具）
- `func_brush` × 110（功能刷）
- `infodecal` × 86
- `light` × 65（点光源）
- `weapon_item_spawn` × 49
- `info_particle_system` × 44
- `env_sprite` × 40
- `env_soundscape` × 28（声景）
- `func_areaportal` × 25
- `prop_dynamic` × 24（动态道具）
- `ambient_generic` × 18
- `logic_relay` × 15（逻辑中继）
- 高频模型：
  - 34 × `models/props/debris/skeleton/skel_femurg.mdl`
  - 27 × `models/props/debris/skeleton/skel_crane.mdl`
  - 22 × `models/props/furnitures/gob/l6_pot/l6_pot.mdl`
  - 21 × `models/props_cemetery/grave_07.mdl`
  - 20 × `models/props/debris/skeleton/skel_humerusd.mdl`
  - 18 × `models/props/debris/skeleton/skel_thorax.mdl`
  - 13 × `models/props/terror/ammo_stack.mdl`
  - 13 × `models/props/tools/humans/jug/jug01.mdl`

### 36_dw_otherworld.bsp
- BSP 版本 21，实体 1575 个
- `weapon_item_spawn` × 298
- `infodecal` × 232
- `light` × 149（点光源）
- `env_sprite` × 113
- `prop_dynamic` × 101（动态道具）
- `prop_physics` × 101（物理道具）
- `func_areaportal` × 61
- `upgrade_spawn` × 49
- `func_brush` × 44（功能刷）
- `env_soundscape` × 44（声景）
- `weapon_melee_spawn` × 39
- `info_particle_target` × 33
- 高频模型：
  - 49 × `models/propz_wasteland/prison_slidingdoor001a.mdl`
  - 22 × `models/propz_doors/doormainmetalsmall01.mdl`
  - 20 × `models/propz_industrial/pallet01.mdl`
  - 15 × `models/props_lab/freightelevatorbutton.mdl`
  - 15 × `models/propz_wasteland/interior_fence002c.mdl`
  - 12 × `models/props_junk/cinderblock01a.mdl`
  - 11 × `models/propz_wasteland/prison_toilet01.mdl`
  - 7 × `models/propz_wasteland/prison_bedframe001a.mdl`

### 36_dw_underground.bsp
- BSP 版本 21，实体 1790 个
- `infodecal` × 429
- `prop_physics` × 332（物理道具）
- `weapon_item_spawn` × 148
- `light` × 139（点光源）
- `env_sprite` × 130
- `env_soundscape` × 63（声景）
- `func_areaportal` × 54
- `info_particle_system` × 51
- `light_spot` × 47（聚光灯）
- `weapon_pain_pills_spawn` × 43（止痛药）
- `ambient_generic` × 36
- `keyframe_rope` × 33
- 高频模型：
  - 32 × `models/props_c17/oildrum001.mdl`
  - 32 × `models/props_junk/garbage_sodacan01a_crushed.mdl`
  - 30 × `models/props_junk/propanecanister001a.mdl`
  - 24 × `models/props_junk/cardboard_box07.mdl`
  - 22 × `models/props_junk/wood_crate001a.mdl`
  - 17 × `models/props_doors/doormainmetal01.mdl`
  - 15 × `models/props_junk/cinderblock01a.mdl`
  - 13 × `models/props/de_prodigy/wood_pallet_01.mdl`

### 36_dw_woods.bsp
- BSP 版本 21，实体 1089 个
- `infodecal` × 383
- `prop_physics` × 147（物理道具）
- `info_particle_system` × 79
- `light` × 66（点光源）
- `env_sprite` × 45
- `keyframe_rope` × 38
- `env_soundscape` × 36（声景）
- `func_detail_blocker` × 32
- `weapon_item_spawn` × 31
- `light_spot` × 24（聚光灯）
- `point_spotlight` × 23
- `func_brush` × 17（功能刷）
- 高频模型：
  - 12 × `models/gibs/hgibs.mdl`
  - 8 × `models/props_interiors/waterbottle.mdl`
  - 7 × `models/props_junk/cardboard_box03.mdl`
  - 7 × `models/props_junk/plasticcrate01a.mdl`
  - 7 × `models/props_junk/cardboard_box07.mdl`
  - 7 × `models/props/terror/ammo_stack.mdl`
  - 6 × `models/props/de_prodigy/wood_pallet_01.mdl`
  - 6 × `models/editor/playerstart.mdl`

### 37_gbt1testmap.bsp
- BSP 版本 21，实体 1783 个
- `prop_dynamic` × 159（动态道具）
- `func_brush` × 119（功能刷）
- `light` × 112（点光源）
- `env_sprite` × 108
- `func_button` × 104（按钮）
- `light_spot` × 95（聚光灯）
- `ambient_generic` × 79
- `logic_relay` × 78（逻辑中继）
- `func_movelinear` × 71
- `trigger_once` × 64（一次性触发）
- `prop_physics` × 59（物理道具）
- `weapon_item_spawn` × 57
- 高频模型：
  - 48 × `models/props_fairgrounds/gallery_button.mdl`
  - 18 × `models/props_interiors/lightsconce02.mdl`
  - 18 × `models/props_doors/shackwall01.mdl`
  - 17 × `models/props_vehicles/floodlight_generator_switch02.mdl`
  - 14 × `models/props/terror/ammo_stack.mdl`
  - 14 × `models/props_mill/freightelevatorbutton02.mdl`
  - 13 × `models/props_lighting/lightfixture05.mdl`
  - 12 × `models/props/de_nuke/emergency_lighta.mdl`

### 38_lc1m1.bsp
- BSP 版本 21，实体 460 个
- `func_simpleladder` × 115
- `prop_dynamic_override` × 94
- `prop_physics` × 54（物理道具）
- `weapon_item_spawn` × 24
- `func_breakable_surf` × 23
- `prop_door_rotating` × 22（旋转门）
- `logic_choreographed_scene` × 22
- `func_movelinear` × 12
- `ambient_generic` × 12
- `prop_dynamic` × 8（动态道具）
- `light` × 6（点光源）
- `func_button` × 6（按钮）
- 高频模型：
  - 15 × `models/props_crates/supply_crate02.mdl`
  - 13 × `models/props_vehicles/army_truck.mdl`
  - 11 × `models/props_junk/trashbin01a.mdl`
  - 10 × `models/props_doors/doormain01_small.mdl`
  - 7 × `models/props_junk/cardboard_box05.mdl`
  - 7 × `models/props_fortifications/traffic_barrier001.mdl`
  - 6 × `models/props_doors/doormainmetal01.mdl`
  - 5 × `models/props_doors/doormain01.mdl`

### 39_l4d_groundsofmurk01.bsp
- BSP 版本 21，实体 476 个
- `prop_wall_breakable` × 69
- `infodecal` × 67
- `move_rope` × 67
- `logic_choreographed_scene` × 21
- `logic_relay` × 20（逻辑中继）
- `ambient_generic` × 17
- `prop_physics` × 16（物理道具）
- `env_fire` × 15
- `light` × 14（点光源）
- `env_sprite` × 11
- `light_spot` × 9（聚光灯）
- `prop_door_rotating` × 9（旋转门）
- 高频模型：
  - 64 × `models/props/cs_militia/militiawindow02_breakable.mdl`
  - 7 × `models/props_doors/doormainmetal01.mdl`
  - 5 × `models/props_buildables/plank_barricade01_gom.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/props/terror/hamradio.mdl`
  - 2 × `models/props_vehicles/cara_95sedan.mdl`
  - 2 × `models/props_interiors/tv.mdl`
  - 2 × `models/props_lighting/lampbedside01.mdl`

### 39_l4d_groundsofmurk02.bsp
- BSP 版本 21，实体 832 个
- `prop_wall_breakable` × 82
- `prop_physics` × 71（物理道具）
- `func_simpleladder` × 52
- `light` × 47（点光源）
- `ambient_generic` × 47
- `logic_relay` × 43（逻辑中继）
- `prop_dynamic` × 38（动态道具）
- `info_particle_system` × 33
- `func_nav_attribute_region` × 29
- `logic_choreographed_scene` × 27
- `beam_spotlight` × 22
- `move_rope` × 22
- 高频模型：
  - 71 × `models/props/cs_militia/militiawindow02_breakable.mdl`
  - 11 × `models/props_fairgrounds/traffic_barrel.mdl`
  - 10 × `models/props_doors/doormainmetal01.mdl`
  - 9 × `models/antlion_grub.mdl`
  - 8 × `models/props_windows/window_industrial.mdl`
  - 8 × `models/props_urban/plastic_chair001.mdl`
  - 7 × `models/props_debris/concrete_spawnchunk001a.mdl`
  - 7 × `models/props_vehicles/cara_84sedan.mdl`

### 39_l4d_groundsofmurk03.bsp
- BSP 版本 21，实体 220 个
- `ambient_generic` × 34
- `prop_physics` × 17（物理道具）
- `logic_relay` × 16（逻辑中继）
- `info_particle_system` × 16
- `prop_dynamic` × 14（动态道具）
- `info_particle_target` × 11
- `func_simpleladder` × 8
- `light` × 8（点光源）
- `light_spot` × 5（聚光灯）
- `weapon_first_aid_kit_spawn` × 5（医疗包）
- `logic_choreographed_scene` × 5
- `prop_door_rotating` × 4（旋转门）
- 高频模型：
  - 4 × `models/props_vehicles/cara_84sedan.mdl`
  - 3 × `models/props_doors/doormainmetal01.mdl`
  - 3 × `models/props_interiors/waterbottle.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/props_vehicles/police_car_city_glass.mdl`
  - 2 × `models/props_vehicles/cara_82hatchback_glass.mdl`
  - 2 × `models/props_vehicles/cara_82hatchback.mdl`
  - 2 × `models/props_junk/dumpster.mdl`

## 三、lump 字节量明细（最大图 05_lf3_three_poolrooms.bsp）

| lump | 名称 | 字节 | 计数 | 备注 |
|---|---|---|---|---|
| 8 | LIGHTING | 55,954,112 | - |  |
| 40 | LEAFAMBCLUSTERPORTALS | 4,913,038 | - |  |
| 29 | PHYSICSDISP | 1,262,494 | - |  |
| 7 | FACES | 937,720 | 16745 |  |
| 27 | DISPINFO | 473,928 | - | 元素大小不整除，拒绝报数 |
| 13 | SURFEDGES | 459,328 | 114832 |  |
| 3 | VERTEX | 311,544 | 8654 |  |
| 1 | PLANES | 293,560 | 14678 |  |
| 12 | EDGES | 269,548 | 67387 |  |
| 56 | DISPMULTIBLEND | 220,276 | - |  |
| 19 | BRUSHSIDES | 213,072 | 26634 |  |
| 31 | VERTEXNORMALINDICES | 162,220 | - |  |
| 6 | TEXINFO | 139,824 | 1942 |  |
| 0 | ENTITIES | 127,798 | - |  |
| 10 | LEAVES | 79,872 | 2496 |  |
| 4 | VISIBILITY | 79,482 | - |  |
| 5 | NODES | 78,400 | 2450 |  |
| 39 | LEAFAMBVERTS | 75,216 | - |  |
| 55 | LEAFAMBVERTEXNORMALS | 69,888 | - |  |
| 16 | LEAVEBRUSH | 40,708 | - |  |