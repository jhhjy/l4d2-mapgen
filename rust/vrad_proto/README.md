# vrad_proto —— Rust 版 vrad 直射光/遮挡吞吐原型

这是 R507 的第 4 项（Rust vrad 原型）的第一个可运行版本，**不写 BSP、不产出可用光照**，
只用来回答一个问题：vrad 里“每个 lightmap 采样点打一条太阳射线做遮挡”这件事，
Rust 多线程到底能跑多快，值不值得为它重写整个 vrad。

## 已实现

- 自己解析 L4D2 BSP v21：lump 表从偏移 12 起、每项 16 字节（和 `tool/bsp_geometry_hash.mjs` 同口径）。
- 从 VERTEXES / EDGES / SURFEDGES / FACES / TEXINFO 还原世界面三角形，剔除 `SURF_SKY` 面。
- 中位数切分 BVH + Möller–Trumbore any-hit 射线测试。
- lightmap 采样点数直接读 dface 的 `lightmap_size`（偏移 36/40），和 srctools 统计逐张对得上。
- 20 线程并行打射线，输出 rays/s。

## 实测（i9-13900H，20 逻辑核）

| BSP | 三角形 | lightmap 采样点 | 射线耗时 | 吞吐 |
| --- | --- | --- | --- | --- |
| all15_maze_c2（15.5 MB） | 23,997 | 489,107 | 0.009 s（限量 20 万） | 23.2 M rays/s |
| all15_highrise_c2（30.5 MB） | 39,856 | 988,981 | 0.046 s（全量） | 21.7 M rays/s |

采样点数和 srctools 完全一致：maze c2 489,107、highrise c2 988,981。

## 结论

vrad 在 highrise c2 上整图耗时约 124 秒（日志时间戳口径），而 Rust 把“全量采样点各打一条太阳射线”
只要 0.046 秒。差距不在 C++ 的射线代码，而在 vrad 的算法流程：日志里 `Building PAS` 就花了 62 秒，
之后 LDR/HDR 各跑 10 次反弹。只换语言、不改算法，拿不到 5 倍；要快必须减少反弹/复用可见性/上 GPU。

## 构建与运行

本机 crates.io 走代理拉不到依赖，所以本原型 **只用 std**。用 GNU 目标编译：

```powershell
$env:CARGO_TARGET_DIR='D:\L4D2_Work\rust_target'
$env:PATH='C:\Users\<user>\Desktop\x86_64-14.2.0-release-win32-seh-ucrt-rt_v12-rev1\mingw64\bin;'+$env:PATH
cargo +stable-x86_64-pc-windows-gnu build --release
& 'D:\L4D2_Work\rust_target\release\vrad_proto.exe' 'D:\L4D2_Work\_r506\compile_highrise\all15_highrise_c2.bsp'
```

参数：`--samples N` 限制采样点数，`--threads N` 限制线程数。
