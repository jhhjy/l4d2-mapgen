# 官方/三方图垂直结构原理（学习笔记）

## 1. 官方 c1m1_hotel 电梯（func_elevator）
- 实体 solids 共 6 块，全是 **8 厚地板拼块**：208×7、32×192、208×32 等，材质 `metal/freezerwall01` + `buildings/carpet003`
- 也就是说：官方电梯**只让地板动**，井道墙、轿厢壁、门都是旁边静止的 brush/实体
- 楼层：`info_elevator_floor` targetname `stop1`/`stop2`/`top`，`top`/`bottom` 用坐标字符串
- 按钮不是 parentname 电梯；是固定在各层墙上

## 2. Diescraper Redux 电梯（三方图，更接近“可坐的轿厢”）
- `func_elevator` solids 11 块，含 **4×116×152 的侧壁、120×4×152 的壁板**，是完整轿厢
- `speed 600`，`top`/`bottom` 仅 Z 不同
- 按钮 `func_button` 带 **`parentname` = 电梯**，按钮跟轿厢走
- 电梯门是两扇 **`func_door`**（`spawnflags 393248`），由按钮 OnIn 输出 Close/Open
- 楼层 `info_elevator_floor` targetname 直接是 `top`/`bottom`

## 3. 门
- 电梯门：`func_door` 双扇滑门，spawnflags 393248
- 普通门：`prop_door_rotating`，`spawnflags 8192`（Use Opens），pivot 在门轴
- 不要用自拼金属贴图刷子冒充电梯门

## 4. 楼梯
- 官方图材料里确实有 `metal/stairrail01`、`metal/metalstair002a`、`metal/staircase_clean_beam_01` 等
- c1m1 楼梯不是“一级一个 brush”的简单堆叠；按 bbox 找台阶只能找到 44 个候选、连续段仅 1 级
- 结论：楼梯要**整间楼梯间预制体**（墙+梯段+平台+栏杆一起），不能逐级拼

## 5. 我们之前错在哪
- 克隆 c1m1 `func_elevator` 时只拿到 **地板拼块**，没有井道墙/轿厢壁/门 → 生成出来是一块悬空地板 + 按钮面板
- 消防梯用 `func_ladder + Tools/toolsinvisibleladder` → 透明 brush 堵门、堵路
- 室内没有真正的每层楼板/天花/隔墙 → 房间和室外连成一片，能看到草地和天空

## 6. 正确做法（下一步照抄）
1. **电梯**：抄 Diescraper 的完整轿厢 brush（11 块 solids），按钮 parentname 轿厢，门用双扇 func_door
2. **井道**：先建静态井道墙 + 每层门洞，再放移动轿厢；不能只放地板
3. **楼梯**：提取整间楼梯间（墙+梯段+平台+栏杆），不要按 bbox 猜台阶
4. **室内**：每层必须有楼板、天花、外墙、隔墙、门洞；否则会与室外连通
5. **消防梯**：只用 `func_ladder` 实体 + 模型，**不要铺透明 brush**；且只放室外立面，不放进室内

## 数据文件
- `reports/elevator-solids.json`（各图 func_elevator 的 solids 尺寸/材质）
- `reports/decompiled/`、`reports/diescraper/vmf/`
