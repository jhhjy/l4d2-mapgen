# Diescraper Redux 逆向摘要（三方图）

| 地图 | 灯 | props | 电梯 | simpleladder | func_ladder | 电梯楼层 | 门 |
|---|---|---|---|---|---|---|---|
| l4d2_diescraper1_apartment_36.vmf | 191 | 1208 | 1 | 0 | 28 | 2 | 30 |
| l4d2_diescraper2_streets_36.vmf | 156 | 1181 | 0 | 0 | 37 | 0 | 62 |
| l4d2_diescraper3_mid_36.vmf | 154 | 1248 | 0 | 0 | 16 | 0 | 63 |
| l4d2_diescraper4_top_36.vmf | 130 | 750 | 0 | 0 | 11 | 0 | 67 |

## 电梯/梯子尺寸样本

- l4d2_diescraper1_apartment_36.vmf 电梯 brush bbox: 10604 7524 328 10732 7640 480

## 可抄规则（初判）

- 每张图电梯 1~4 部，均有 info_elevator_floor 楼层标记；电梯轿厢是 brush，不是模型
- 垂直通道以 func_simpleladder 为主，func_ladder 为辅；高层每层都留梯口
- 室内灯/props 密度随楼层增加，商场/办公层 props 明显多于公寓层
- 楼顶/观景层单独一张图（diescraper4_top），可玩区域在屋顶平台