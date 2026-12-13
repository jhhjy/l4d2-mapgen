# R217 maze_alone 街牌假杆清理

## 本轮目标

清掉中央主路 40 秒机位里反复出现的白色细杆。

## 实际查到的原因

- 中央 6 块 `sign_street` 原角度为西侧 90°、东侧 270°，牌面顺着主路；改成 0°/180° 后牌面朝路，但主路仍能看到白杆。
- 把 6 块改成双面（正反各一块）后，白杆没有减少。
- 把街牌抬到墙顶后，天空里反而多出一根悬空杆，说明 `sign_street` 这套模型在当前图里只稳定渲染出杆体，牌面不可见。
- 外围 9 块 `_DETAIL_WALL_PROPS` 贴墙街牌和随机街牌同样只露杆，位置固定在 z=210–230，而城市外墙高 280–400，牌体整体埋在墙里。
- 施工灯 `light_construction` 也固定在墙内 z=0，杆体穿出墙顶，灯头被墙挡住，同样只露白杆。

## 本轮改动

- 移除全部 `sign_street` 静态街牌：随机 8 块、中央 6 块、贴墙 9 块。
- 移除中央主路 6 个 `light_construction` 静态施工灯，并从城市随机陈设里删掉该模型。
- 保留破车、停车牌、垃圾箱、通风管、消防栓、台板静态件和全部动态件。

结果：

- VMF `prop_static=92`，`prop_dynamic=19`。
- BSP 静态件 `92`，与 VMF 首次完全对齐；街牌 `0`，施工灯 `0`。
- 主路 18 秒机位里中间那根白杆消失；左右两根仍在，已排除街牌、施工灯、随机 stopsign、随机通风管。
- 剩余两根不冒充已修好：它们不是街牌也不是施工灯，下一轮继续用 `r_drawstaticprops 0` 和实体探针定位真实来源，不再靠猜。

## 发布产物

- BSP `maps/maze_alone.bsp`：`15,846,327 B`，SHA256 `CC645B3BD30F3726FAA4DCE6997BCE7716EFDE620B85F1CBB2029CB93CE66D53`。
- NAV `maps/maze_alone.nav`：`262,400 B`，SHA256 `66292CB54837C64B33A63C01B5BED88E74B0679F94E20FD99444DF2813819501`。
- 独立包 `maps/maze_alone.vpk`：`16,109,388 B`，4 entries。
- 战役包 `maps/maze_campaign.vpk`：`80,482,141 B`，191 entries。
- BSP 已补 `stringtable_dictionary.dct`，pakfile 条目为 `ZIP_STORED`。

## 验证

- 15 图巡检：`75/75` 全过，`maze_alone` 工程 BSP、游戏 loose BSP、战役包条目三处 SHA256 一致。
- 最终 `console.log`：`BAD=0 DICT=0 STUCK=0 ENGINE=0`。
- 完整主路 BOT：18 秒教练、罗谢尔、埃利斯三人入场；40 秒被 Charger 扑倒但三人均在台板，未出现卡住。
- 关键图：
  - `reports/r217_sign_clean.png`：清理后主路机位。
  - `reports/r217_fullroute_final_18s.png`：三人入场。
  - `reports/r217_fullroute_final_40s.png`：40 秒回归。
  - `reports/r217_ent_probe.png`：实体标签尝试，静态件不显示标签。

## 回滚

- R216 基线：`D:\L4D2_Work\r216_final_before_r217`。
- R217 各次中间 BSP：`D:\L4D2_Work\r217d_before_dict.bsp`、`r217e_before_dict.bsp`、`r217f_before_dict.bsp`、`r217g_before_dict.bsp`、`r217h_before_dict.bsp`、`r217i_before_dict.bsp`、`r217j_before_dict.bsp`。
- 有效字典：`D:\L4D2_Work\r217_good_stringtable.dct`；含字典 BSP 来源 `D:\L4D2_Work\r217_pack_bsp.bsp`。
