# R224：北端加梯否决 + 南梯外侧扶手

## 结论

北端 `y2048` 不具备接 12 级下地楼梯的条件：`2140 2250 40` 朝南实拍被一道近距离实体墙/女儿墙完全挡住，`z400` 俯视只见黑天空，北侧不是净空院子。强行接梯会撞墙，且可能破坏外围封闭，因此**不改北端**，R222 走道仍是南端单入口的悬挑检修段。

本轮改为一个低风险、可复核的现实性补强：给南端 12 级钢梯补**外侧连续扶手**，与走道通透栏杆同高衔接，避免楼梯只有踏步、没有扶手的“纸片化”观感。

## 几何

- 新增 24 个 brush：12 根立柱 + 12 段水平扶手。
- 扶手平面 `x2172..2178`，在走道栏杆 `x2168..2172` 外侧 4 单位，不占踏步通行面。
- 每级立柱中心在该级北缘，厚 8；扶手覆盖整级踏面，深 22。
- 顶步（`z180`）扶手顶 `z252`，与走道栏杆顶齐平；每下一级降 15，底步扶手顶 `z87`。
- 材质沿用 `metal/metalwall003a`，不引入新材料。
- 脚本：`tool/r224_stair_rail.py`（含中文注释）。VMF 现有 solid 块统计 1012。

## 编译

- `vbsp` 0，`vvis -fast` 0，`vrad -hdr -final -StaticPropLighting -StaticPropPolys` 0。
- 最终 BSP `9,781,164 B`，SHA256 `5BB8D973C32E5A6A2E4B9E400B88636B8FB5B3A4510C9E34B475DC6038CBDF33`。
- 光照 lump：HDR faces 7118，HDR lightdata 5,148,024，LDR lightdata 0，世界光 118。即 **HDR-only**。
- NAV 复用 R222 `272,275 B`，仅把头部 `bsp_size` 同步为 `9,781,164`；新 SHA256 `4FD9A3105248B9562287BC97B944DE4824B9DE283C5CBE053E2D7D5C536E15D2`。

## 踩坑与修正

1. 先按 R222 记忆跑 `vrad -ldr -final`，得到 `9,381,820 B`，进图整片过曝、天空发黑；`BuildFacelights` 后 LDR 数据存在但观感与早期“LDR 无 final”失败一致。
2. 在坏 LDR 包上再补 `-hdr`，得到 `16,043,588 B`，仍过曝：游戏继续读坏掉的 LDR，补 HDR 不能救。
3. 从 `vbsp` 重新开始，只跑 `vrad -hdr -final`，得到 `9,781,164 B`，进图恢复正常；`r224_final_check.png` 可见楼梯外侧立柱与连续扶手。
4. 结论：本机这条链路要用 **HDR-only final**，不要先出 LDR 再补 HDR。此前 R222 的 `15,900,204 B` 记录与当前结果不一致，需以本轮哈希和实拍为准。

## 证据

- `reports/r224_north_ground.png`：北端 `2140 2250 40` 朝南，实体墙近距离挡死。
- `reports/r224_north_top.png`：北端 `2140 2300 400` 俯视，黑天空，无可用上层空间。
- `reports/r224_final_check.png`：HDR-only 正常画面，12 级楼梯外侧可见新增立柱与扶手。
- `reports/r224_stair_rail_hdr.png`：在坏 LDR 上补 HDR 的过曝证据，已否决。
- 日志：`reports/r224_vbsp2.log`、`r224_vvis2.log`、`r224_vrad_hdr2.log`。

## 未做

- 未改北端几何，未做北向下地楼梯。
- 未重跑 `nav_generate`；NAV 只同步头部尺寸，走道/楼梯可通行面未变。
- 未重打 VPK；VPK 仍按 R223 结论冻结，本轮 loose 安装。
- 未跑 40 秒 BOT 回归；本轮只做静态进图与几何实拍。
