# 地图统一审计（2026-11-22）

| 地图 | BSP MB | 实体 | PVS 字节 | 光照字节 | brush | plane/face | prop静/动 | start/幸存者 | nav | 风险 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| skyscraper_c1 | 24.51 | 352 | 0 | 9421304 | 2485 | 7388/15153 | 0/3 | 1/4 | 6568KB | BSP>20MB,无PVS |
| skyscraper_c2 | 28.04 | 336 | 0 | 10869192 | 2553 | 6428/17157 | 0/2 | 1/4 | 3520KB | BSP>20MB,无PVS |
| skyscraper_c3 | 29.70 | 315 | 0 | 11595808 | 2649 | 6460/17873 | 0/3 | 1/4 | 3282KB | BSP>20MB,无PVS |
| metro_c1 | 10.84 | 389 | 0 | 2498936 | 1324 | 6724/10859 | 0/2 | 1/4 | 3519KB | 无PVS |
| metro_c2 | 15.25 | 595 | 0 | 2973256 | 2980 | 13918/15273 | 0/5 | 1/4 | 2654KB | 无PVS |
| metro_c3 | 15.59 | 516 | 0 | 3195420 | 3864 | 12936/15980 | 0/5 | 1/4 | 3493KB | 无PVS |
| maze_alone | 19.06 | 453 | 0 | 7396976 | 1349 | 2162/11159 | 0/59 | 1/4 | 297KB | 无PVS |
| island_c1 | 5.79 | 177 | 0 | 3048352 | 1800 | 12088/5769 | 0/2 | 1/4 | 9602KB | 无PVS |
| island_c2 | 6.09 | 150 | 0 | 3460688 | 1714 | 12958/5756 | 0/2 | 1/4 | 6625KB | 无PVS |
| island_c3 | 9.04 | 157 | 0 | 3141548 | 1674 | 12110/4926 | 0/2 | 1/8 | 9559KB | 无PVS |

## 出生点摘要

### skyscraper_c1
- sky: ``，mapversion: ``，mission: `595B`
- info_player_start: ['-1346.2 -1309.97 607']
- info_survivor_position: ['-1436.2 -1369.97 607', '-1256.2 -1369.97 607', '-1436.2 -1239.97 607', '-1256.2 -1239.97 607']
- fog=1，landmark=3，finale=0

### skyscraper_c2
- sky: ``，mapversion: ``，mission: `595B`
- info_player_start: ['-2957.71 -151.32 388']
- info_survivor_position: ['-3047.71 -211.32 388', '-2867.71 -211.32 388', '-3047.71 -81.32 388', '-2867.71 -81.32 388']
- fog=1，landmark=3，finale=0

### skyscraper_c3
- sky: ``，mapversion: ``，mission: `595B`
- info_player_start: ['-1455.39 2444.98 392']
- info_survivor_position: ['-1545.39 2384.98 392', '-1365.39 2384.98 392', '-1545.39 2514.98 392', '-1365.39 2514.98 392']
- fog=1，landmark=3，finale=0

### metro_c1
- sky: ``，mapversion: ``，mission: `493B`
- info_player_start: ['-2444.37 4026.01 -736']
- info_survivor_position: ['-2534.37 3966.01 -736', '-2354.37 3966.01 -736', '-2534.37 4096.01 -736', '-2354.37 4096.01 -736']
- fog=1，landmark=3，finale=0

### metro_c2
- sky: ``，mapversion: ``，mission: `493B`
- info_player_start: ['-3724.56 2796.69 -736']
- info_survivor_position: ['-3814.56 2736.69 -736', '-3634.56 2736.69 -736', '-3814.56 2866.69 -736', '-3634.56 2866.69 -736']
- fog=1，landmark=3，finale=0

### metro_c3
- sky: ``，mapversion: ``，mission: `493B`
- info_player_start: ['-794.39 -2019.36 -736']
- info_survivor_position: ['-884.39 -2079.36 -736', '-704.39 -2079.36 -736', '-884.39 -1949.36 -736', '-704.39 -1949.36 -736']
- fog=1，landmark=3，finale=0

### maze_alone
- sky: ``，mapversion: ``，mission: `239B`
- info_player_start: ['2432.0 -200 32']
- info_survivor_position: ['2132.0 -300 32', '2732.0 -300 32', '2132.0 -100 32', '2732.0 -100 32']
- fog=0，landmark=0，finale=0

### island_c1
- sky: ``，mapversion: ``，mission: `653B`
- info_player_start: ['2841.51 -339.78 745.6']
- info_survivor_position: ['2751.51 -399.78 745.6', '2931.51 -399.78 745.6', '2751.51 -269.78 745.6', '2931.51 -269.78 745.6']
- fog=1，landmark=3，finale=0

### island_c2
- sky: ``，mapversion: ``，mission: `653B`
- info_player_start: ['-2318.26 -2374.84 1237.86']
- info_survivor_position: ['-2408.26 -2434.84 1237.86', '-2228.26 -2434.84 1237.86', '-2408.26 -2304.84 1237.86', '-2228.26 -2304.84 1237.86']
- fog=1，landmark=3，finale=0

### island_c3
- sky: ``，mapversion: ``，mission: `653B`
- info_player_start: ['-2122.047 -2122.047 640.41']
- info_survivor_position: ['-2200 -2200 640.41', '-2050 -2200 640.41', '-2200 -2050 640.41', '-2050 -2050 640.41', '2866.39 2770.39 337.01', '2770.39 2866.39 337.01', '2674.39 2770.39 337.01', '2770.39 2674.39 337.01']
- fog=1，landmark=3，finale=0
