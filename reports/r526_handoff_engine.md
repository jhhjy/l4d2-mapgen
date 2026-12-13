# r526 引擎侧交接件（编译 / nav / 实拍三件套）

时间：2026-12-14 03:25–03:55　环境：本机 Windows，零键控，单实例串行，未在成品图上继续做几何手术

## 结论一：nav 主连通（87.30%）只能从"生成端"或"删区"解决

`func_nav_blocker` 实测无效：24 个实体全编译进图后，区数 3174 / 边 12192 / 分量 25 / 主连通 87.30% 与 chain4/5/6 逐项同值。`tools/toolsplayerclip` 刷同样无效：盖住最大孤儿簇 222 区后，z 层 802 层与基线 100% 相同、四个数字一格未动——nav_generate 只认世界可走面，不认这两类"运行时阻挡"。
可行只剩两条：① 生成端让屋顶面本身不可行走（重构线定参数）；② 删区（离线裁剪已能产出可解析的 2771 区 / 1 分量 / 100.00% 文件，但引擎侧载入回显未取得，未验证）。证据：`_build\r523_chain7.nav`、`r526_pilot.nav`、`r526_prune.nav`、`r526_load.nav`。

## 结论二：CAM_08 的 28.1% 是局部问题，不是全局光

链4 基准 43.0% → 全局 `_light`×0.45 后 28.1%（CAM_01 24.3→10.5、CAM_07 25.9→20.3）。CAM_08 目标面是 `concrete/blend_sidewalk_01` 大面正对直射光，600u 内 10 盏 light（最近 4 盏 id 8420/8422/8418/8419，`_light` 第 4 分量 81–144）。再全局压会把暗场（CAM_03 27.1、CAM_13 25.2）压死，因此只对这 7 盏（<350u）另压 0.55 的做法已写进 `legM_shot2\tool\r527_cam08_lampdim.py`，产物 `_build\r527_prod.vmf` 3,333,514 B / 03:52:33，**vrad 在中断点未跑完（`r527_prod_c_20261214-035233_vrad.log` 542 B），未实拍，CAM_08 新值暂无**。

## 我保留的三项能力（等重构线发单）

1. **编译链**：`legL_mat2\tool\r523_compile_chain.ps1 -Vmf -OutDir` → 回 vbsp/vrad 退出码、leak/error 命中数、日志路径、BSP 字节数。
2. **nav**：`legG_nav\tool\r523_chain4_navrun.ps1 -MapName`（图内 nav_generate + 落盘核对）、`r525_nav_connect.py`（区数/边数/分量/主连通率四个数字）、`r526_nav_prune.py`（离线校验与重写）。
3. **实拍**：`legM_shot2\tool\r523_shot2_run.ps1 -SrcVmf -MapName -NavSrc -ShotsDir`（`point_viewcontrol_multiplayer` + 全屏 CopyFromScreen）→ 回机位清单 PNG 与 `r524_shot_luma.py` 的 ≥250 占比。

## 证据件（不再扩展）

- S1：`_build\r526_pilot.vmf` 3,705,254 B / 03:43 / 222 块 playerclip 刷；`r526_pilot.nav` 2,392,814 B / 03:45:37 = 3174 / 12192 / 25 / 87.30%（与基线相同）。
- S2：`_build\r526_prune.nav` 2,077,444 B / 03:47:42 = 2771 区 / 10838 边 / 1 分量 / 100.00%；`maps\r526_load.nav` 2,077,444 B / 03:50:16（bspSize 9,482,616 对齐）；`maps\r526_load.bsp` 9,482,616 B / 03:50:09（navhook 已禁用，无生成、无 NAV ERRORS，但引擎侧 nav_analyze 回显缺失）。
