# Mountain Ascent v80o 视觉升级记录

日期：2026-11-26

目标：把远景从整片空蓝改成夜间三层山脊，同时不碰导航和走图路线。

## 改动

- 天空盒远山改为 4096 宽整圈山脊，按 ft→lf→bk→rt 顺序裁成四个面，解决面与面之间的竖切。
- 三层山：后层冷灰蓝、中层过渡、前层近黑；每层从山脊向下做竖直渐变，不再是纯色剪纸。
- 峰形加入非对称 skew 和高频起伏，去掉圆馒头感和脊线霓虹描边。
- 月亮下移到 v=0.36，避免被山体整块吃掉。
- 天空盒 VMT 从 `sky` 改为 `UnlitGeneric`，只走 `$basetexture`；`console.log` 不再出现 `$hdrbasetexture ... not a texture value`。

## 验收

- 12 机位实拍：`reports/probe_views/_small/v80o_*.jpg`
- 36 段走图：`pass=true`，`legs_done=36`，`blocked=1`，`failed_leg=-1`，`summit_gate=true`，`gas_added=3`，`gate_open=true`，`exit_touched=true`，`changelevel=true`。
- VPK-only 启动（临时移走裸 BSP/NAV）通过，地图与天空盒都能加载。
- `console.log` 仅剩既有的 `missing stringtable dictionary` 警告，无 `ERROR`、`Model not found` 或材质错误。

## 体积

- BSP：15,362,032 B
- NAV：2,003,417 B
- VPK：43,332,697 B
- SHA256：A819618678E205905D4E09EEE3BCF8A6F1EBE54A9BAD2F5B73D365514C783588
- 对比 v76 VPK 44,831,306 B，小 1,498,609 B；BSP 对比 v76 16,856,340 B，小 1,494,308 B。差异原因仍未查明，先如实记录，不当作已解决。

## 已知

- `left4dead2\maps\maze_ascent.bsp` 仍是 v76 裸 BSP，会遮蔽 VPK 内 BSP；本次只换天空盒，不影响画面与导航。
- 未跑 VPK-only 36 段，只做了 VPK-only 12 机位启动验证。
- 安全屋西/北/东三面外部机位仍会被山体或室内遮挡，不能做全角度验收。
