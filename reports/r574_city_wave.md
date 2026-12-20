# R574 city 精修验收报告（学习批落地：玻璃去斜纹 / 5.7m 宽幅门厅 / CBD 天际线梯级）

> 本地 commit，不 push GitHub。学习依据与来源见 `reports/r574_city_learning_batch.md`。
> 本轮同时纳入 R573（未提交）改动：`_lvCity = 7 + hash%6`（synthHouse 7~12 层，22~38m）、城市线禁用每 8 层腰线（避免 `MAX_MAP_BRUSHES`）。

## 1. 本轮改动

1. **真透明幕墙去“贴图斜纹”**（`tool/make_r571_glass.py`）
   - 删除 R571 写入 `curtain_glass` 的两条斜向反光带（576u 平铺后形成整面幕墙重复“//”白斜纹，是“外体像贴图”的直接来源）。
   - 改为低频竖向天空渐变 + 大尺度云影噪声 + 细噪声；冷蓝灰色相不变，alpha 由 0.34~0.60 收敛到 0.34~0.52（实测 alpha mean=111.3/255≈0.44，min=98，max=120）。
   - 重新生成并部署 `materials/coord2map/curtain_glass.vtf/.vmt` 到游戏目录（VTF 由 gitignore 忽略，VMT 与生成脚本入库）。
2. **主入口宽幅门厅 224u × 144u**（`tool/lib/city_tower.mjs`）
   - 主塔南入口净宽由 56u（1.4m）放宽到 **224u（约 5.7m）**，净高维持 R572 的 144u（3.66m）；内部门洞仍 56u，门禁 `doorClearWidth=56` 不变。
   - 新增深灰铝门套柱 ×2 + 门楣梁 ×1（func_detail，突出墙面 6u，不侵入通行净空），配合既有 5.1m 玻璃雨棚（z 200–216）与钢柱。
3. **CBD 天际线梯级**（`tool/coord2map.mjs`）
   - 远景玻璃 massing 高度由 `5 + floor(rng()*10)`（5~14 层）改为 `6 + floor(rng()*13)`（**6~18 层，约 24~73m**），仍只消费 1 次 rng，随机流不变。
   - 与 synthHouse 7~12 层（22~38m）、主塔（塔身 8 层 + 塔冠至 2220u≈61m，含裙房）形成三个高度梯级；坡顶保持不变（`visual_probe` ridge=2 / slope=2 / mat=3）。
4. 未改动项：`gate.ps1`、NAV 阈值（严口径连通块 ≤8 恒 FAIL 不改）、门净宽 56u、屋顶坡顶形态。

## 2. 三图全链验收（生成 → 编译 → NAV harness → BSP 尺寸补丁 → 实拍 → gate → probe）

| 项 | city_c1 | city_c2 | city_c3 |
| --- | --- | --- | --- |
| seed | 2001 | 2002 | 3004 |
| VMF 实体/面数 | solids 8026 级、faces 47884 级 | 同生成器 | solids 8026 / faces 47884 |
| vbsp | 7.2s（自动重试至第 3 次成功） | 7.5s（同上） | 7.1s（同上） |
| vvis | 30.8s（12441 portals 级） | 21.6s | 28.2s |
| vrad（-both） | 244.0s | 214.4s | 244.5s |
| final BSP | 46,042,488 B | 42,813,288 B | 45,428,084 B |
| NAV harness | NAVHARNESS_OK=True | NAVHARNESS_OK=True | NAVHARNESS_OK=True |
| patched NAV | 16,239,032 B | 15,562,287 B | 15,757,011 B |
| NAV areas | 8483 | 8283 | 8384 |
| NAV 连通块 | 73（严口径 FAIL，不变） | 73 | 76 |
| **主连通率** | **97.34%**（≥95% ✓） | **97.25%**（≥95% ✓） | **97.21%**（≥95% ✓） |
| outside_main | 226 | 228 | 234 |
| gate 质量分 | **85**（nav25/mat20/expo15/door15/vrad10/roof0） | **85** | **85** |
| gate 结果 | **21 PASS / 0 NOT_MET / 1 UNKNOWN**（roof.flat_ratio，qprobe 缺失） | **21 PASS / 0 NOT_MET / 1 UNKNOWN** | **21 PASS / 0 NOT_MET / 1 UNKNOWN** |
| visual_probe | family=6, ridge=2 slope=2 mat=3 | 同左 | 同左 |
| city_probe | 14 PASS / 1 FAIL(P10 gate=85) / 1 UNKNOWN(P11 电梯) | 同左 | 同左 |
| 实拍 | 5 立面 + 3 地面 + 4 预览 = 12/12 ok | 12/12 ok | 12/12 ok |
| 部署 MD5（sgmb BSP/NAV） | MATCH / MATCH | MATCH / MATCH | MATCH / MATCH |

> 说明：三图 vbsp 均出现 2 次 `0xC0000005` 后第 3 次成功（本机构建已知瞬态，重试后 BSP 校验/编译均正常）；三图 vrad 都触发 HDR 非空回退 `-both`，`vrad_city_c*.log.both` 为有效日志。
> gate 中最差过曝：c3 0.86%（≤25% ✓），暗片 0/12；c1/c2 均 0 暗片且最差过曝 <1%。

## 3. 目视复核（主动读图）

- `D:\L4D2_Work\_r574_c3\preview\p1_entry.jpg`：宽幅门厅 + 深灰铝门套 + 5.1m 玻璃雨棚，门洞比例从“侧门”变为“写字楼大堂主入口”；透过玻璃可见暖色大堂内景。
- `D:\L4D2_Work\_r574_c3\preview\p1_hero.jpg` / `p1_south.jpg`：主塔幕墙上的重复斜白条已消失，玻璃通透可看到楼板、灯带和室内办公家具；远处玻璃塔与坡顶裙房形成高度梯级。
- `D:\L4D2_Work\_r574_c3\preview\p1_east.jpg`：主塔、周边玻璃塔、广场、水池、车、树层次完整；远景 massing 高度差更大。
- `D:\L4D2_Work\_r574_c1\preview\contact_preview_r574.jpg`、`D:\L4D2_Work\_r574_c2\preview\contact_preview_r574.jpg`：两图入口/天际线/广场表现一致，无黑帧、无过暗。
- `D:\L4D2_Work\_r574_c3\preview\contact_facade_r574.jpg`、`contact_ground_r574.jpg`：5 立面（西南仰拍/正南/8F 西窗/玻璃廊桥内/东侧俯瞰）与 3 地面站全部有效；廊桥内部不再是黑帧。

## 4. 证据路径

- c1：`D:\L4D2_Work\_r574_c1\{gate_r574.json,gate_r574.results.json,nav_gate.json,nav_stats.json,city_probe_r574.json,city_probe_r574.md,visual_probe.json}`；实拍 `shots\{facade5k,groundk,preview1}`；预览 `preview\{p1_*.jpg,contact_*_r574.jpg}`。
- c2：`D:\L4D2_Work\_r574_c2\...`（同名文件）。
- c3：`D:\L4D2_Work\_r574_c3\...`（同名文件）。
- 生成/编译：各 `_r574_c*\gen\city_c*.gen.stats.json`、`gen\stage_logs\`。
- 学习批：`reports\r574_city_learning_batch.md`。

## 5. 未完成 / 已知缺口（不夸大）

1. `roof.flat_ratio` 因 qprobe 目录缺失仍为 UNKNOWN，gate 固定 85 分（非本轮回归）。
2. `P11 电梯实拍序列` 未拍（`--elev-probe off`）。
3. 216 机位全量实拍 plan 仍未按塔心重算排期；本轮每图 12 站（5+3+4）为当前回归样本口径。
4. R572/R573/R574 均仅本地提交，未 push GitHub。
5. 下一轮候选（尚未动代码）：沿街统一雨棚节奏、街树列植（需评估 NAV/collision 与图片预算）、塔楼平面收分/退台、屋顶设备遮挡。