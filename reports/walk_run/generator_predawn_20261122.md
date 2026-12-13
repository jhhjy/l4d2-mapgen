# 生成器优化记录：清晨预设、时段天空、视觉闸门与长椅回灌

- 日期：2026-11-22 06:20
- 范围：`tool/coord2map.mjs`、`tool/lib/weather.mjs`、`tool/lib/skybox_catalog.mjs`、`tool/build_campaign.ps1`、`tool/mapgen-gui.ps1`、`tool/weather-predawn-test.mjs`、`README-现实坐标建图.md`
- 未重编译七图 BSP，现有 `maps/campaign/*.bsp` 未被覆盖。

## 已改内容

1. **天气库新增 `predawn`（清晨）**
   - 固定天空：`sky_l4d_predawn02_hdr`
   - 默认雾：`450 ~ 3800 / 密度 0.95 / 色 124 118 114`
   - `predawn` 权重为 `0`，不参与自动抽签；只有 GUI 选「清晨」或命令行 `--preset predawn` / `--time-of-day predawn` 才启用，避免旧图自动分布被改变。

2. **新增雾参数覆盖**
   - `--fog-start`、`--fog-end`、`--fog-color "R G B"`、`--fog-max-density`
   - 生成器写 `env_fog_controller` 时不再硬编码 `fogmaxdensity=1`，改为读预设/覆盖值。

3. **GUI 新增「清晨」选项**
   - `tool/mapgen-gui.ps1` 时段下拉：自动 / 白天 / 黄昏 / 夜晚 / 清晨
   - 中文「清晨」→ `--time-of-day predawn`；天空自动锁 predawn02。

4. **战役批量生成对齐已验收视觉**
   - 城市 c1/c2/c3 默认参数从旧的 `dusk + sky_l4d_night02_hdr` 改为：
     `predawn + clear + sky_l4d_predawn02_hdr + 450/3800/0.95/124 118 114`
   - 地铁 c1/c2/c3 锁 `predawn02` 天空 + 晴天，但不套城市深雾，保留地下通透感。
   - 城市关 VMF 写盘后增加视觉闸门：核对天空名、雾起点/终点/密度/颜色；缺项则状态 `LOOK_MISMATCH`，不再继续 vbsp。

5. **生成器摘要修正**
   - 原来固定打印「雾色随黄昏预设」，改为按实际时段打印（如「雾色随清晨预设」）。

6. **长椅回灌（`--extra-benches N`）**
   - 在城市路线广场生成 N 张 `prop_dynamic` 长椅：`models/props_urban/bench001.mdl`、`modelscale 1.0`、`solid 0`、`skin 0`、`fadedist 2000`。
   - 放在道具兜底清理之后生成，避免被 `insideSolid` 当“埋进实体”删掉；默认 0，不改变旧图。
   - 战役城市三关显式传 2 / 2 / 3 张；地铁保持自己的候车长椅逻辑。

7. **自动天空按时段匹配**
   - 新增 `SKY_BY_TIME` / `preferredSkyNames()`：白天 `c1_1/c1_2`、黄昏 `c2m1/c4m1/c4m4` 暗色候选、夜晚 `night02`、清晨 `predawn02`。
   - 手动锁时段、或 `--time-of-day auto` 抽到具体时段后，都会从对应天空池抽；显式 `--skyname` / `--sky-category` 仍然优先。
   - 修复“GUI 选夜晚却随机抽到白天天空”，也修复“自动天气抽到夜晚、天空却还是随机白天”的错位。

8. **战役探针输出目录**
   - `tool/build_campaign.ps1` 新增 `-OutDir` 参数；相对路径按工程根解析，默认仍是 `maps\campaign`。
   - 这样可以整跑 110m 城市三关到临时目录，既验证真实尺寸，又不碰七图手工定稿。

9. **地铁末站长椅**
   - 新增 `--metro-bench-model` / `--metro-bench-count` / `--metro-bench-sides` / `--metro-bench-scale` / `--metro-bench-spacing` / `--metro-bench-angles` / `--metro-bench-last-only`。
   - 默认仍是每站两侧各 3 张 `bench001`；地铁 c2/c3 战役切到末站单侧（y 负向）3 张 `bench_indoor001a`，1.5 缩放、450 排距、`0 180 0` 朝向。
   - 修复两个会吞椅子的位置问题：长椅原点从月台面 `zF+_PH` 抬到 `+30`，避免被 `insideSolid` 当“埋进月台”；排距按站厅半宽 `HW` 自动夹紧，避免第 3 张顶到墙外。
   - 长椅统计改为清理后实体数，避免“日志 3 张、VMF 只剩 2 张”。

## 验证

- `node --check tool/lib/weather.mjs` / `tool/coord2map.mjs`：PASS
- PowerShell AST 解析 `tool/build_campaign.ps1` / `tool/mapgen-gui.ps1`：PASS
- `node tool/weather-predawn-test.mjs`：PASS
- 60m 探针 `maps/_generator_probe/predawn_probe.vmf`：
  - exit=0，VMF 1,397,425 B
  - `"skyname" "sky_l4d_predawn02_hdr"`
  - `"fogcolor" "124 118 114"`
  - `"fogstart" "450"`
  - `"fogend" "3800"`
  - `"fogmaxdensity" "0.95"`
- 50m 探针 `maps/_generator_probe2/predawn_auto.vmf`：只给 `--preset predawn --weather clear`，输出同样是上述五个值、exit=0。
- 60m 长椅探针 `maps/_generator_probe3/predawn_bench_probe.vmf`：
  - `--extra-benches 2`，日志 `长椅回灌：2 张`，VMF 同时存在 `gen_bench_1` / `gen_bench_2` 两个 `prop_dynamic`。
  - `vbsp.exe` exit=0，BSP 1,414,132 B 且时间戳更新；没有 `Mod_LoadMarksurfaces` / bad surface 报错。
  - 编译日志里的 `models/props_de_prodigy/...` 缺模型告警是原有素材池问题，与长椅回灌无关。
- 60m 三张长椅探针 `maps/_generator_probe3/predawn_bench3_probe.vmf`：`--extra-benches 3`，日志 `长椅回灌：3 张`，VMF 出现 `gen_bench_1/2/3` 三个实体，exit=0。
- 40m 时段天空探针 `maps/_generator_skyprobe/`：
  - `sky_day_probe.vmf`：`--time-of-day day` → `"skyname" "sky_l4d_c1_2_hdr"`，日志“时段 day，候选 2”
  - `sky_dusk_probe.vmf`：`--time-of-day dusk` → `"skyname" "sky_l4d_c4m1_hdr"`，日志“时段 dusk，候选 3”
  - `sky_night_probe.vmf`：`--time-of-day night` → `"skyname" "sky_l4d_night02_hdr"`，日志“时段 night，候选 1”
  - 三个都 exit=0
- 40m 自动时段探针 `maps/_generator_skyprobe/sky_auto_probe.vmf`：`--time-of-day auto --weather auto --seed 12345` → 天气日志“小雨（rain） · 时段：白天（day）”，VMF `"skyname" "sky_l4d_c1_1_hdr"`，天空和抽到的时段一致，exit=0。
- 110m 城市三关临时探针 `maps/_campaign_probe/`：
  - `pwsh -File tool/build_campaign.ps1 -Campaign skyscraper -OutDir 'maps\_campaign_probe' -NoCompile` 三关全部 `VMF_ONLY`
  - c1：VMF 4,316,108 B，918 实体，预估唯一顶点 ≈34,133，`gen_bench=2`
  - c2：VMF 4,596,654 B，890 实体，预估唯一顶点 ≈36,446，`gen_bench=2`
  - c3：VMF 4,762,950 B，892 实体，预估唯一顶点 ≈37,843，`gen_bench=3`
  - 三关视觉闸门均输出“predawn02 + 450/3800/0.95 + 124 118 114”
  - 再次运行同一命令时，三关均 `REFUSED_EXISTING`，没有覆盖临时 VMF
- 110m c3 探针 `maps/_campaign_probe/skyscraper_c3.bsp`：`vbsp.exe` exit=0，BSP 5,173,512 B 且时间戳更新；没有 `Mod_LoadMarksurfaces` / bad surface；只剩原有 `props_de_prodigy` 木头托盘缺模型告警。
- 110m c1/c2 探针同样补跑 `vbsp.exe`：c1 exit=0 / BSP 4,328,112 B，c2 exit=0 / BSP 4,983,920 B；没有 `Too many` / leak / bad surface。
- 110m 地铁 c2 长椅探针 `maps/_generator_metroprobe110/metro_bench110_probe.vmf`：
  - 使用 `--metro-bench-last-only` + `bench_indoor001a`，VMF 恰好 3 张，`modelscale=1.5`，`angles 0 180 0`
  - 原点 `-3134.99/-2684.99/-2234.99, -183.91, -642`，三张都在月台面以上
  - `vbsp.exe` exit=0，BSP `5,925,512 B` 且时间戳更新；没有 bad surface / `Mod_LoadMarksurfaces`
- 110m 地铁战役临时探针 `maps/_campaign_probe_metro/`：
  - c2 VMF 5,279,111 B，`bench_indoor001a=3`；c3 VMF 6,862,438 B，`bench_indoor001a=3`
  - c2 `vbsp` exit=0 / BSP 5,910,696 B；c3 `vbsp` exit=0 / BSP 5,594,756 B
  - c3 预估唯一顶点 ≈55,714，超过 5 万预警但 vbsp 仍通过；日志还有“路线不连通”既有问题，未在本次长椅改动里处理
- `pwsh -File tool/build_campaign.ps1 -Campaign skyscraper -NoCompile`：正确触发防覆盖，三关均 `REFUSED_EXISTING`，未覆盖任何现有 VMF。

## 边界 / 后续

- 没有用 `-Force` 重生成七图，避免覆盖手工定稿的长椅/贴花改动。
- 手工长椅的精确位置仍不会自动复刻；生成器只保证“每关有 2/2/3 张可用的路线广场长椅”。
- 110m 三关只是临时探针，不是七图最终 VMF，也没有替换 `maps/campaign`。
- 地铁 c2/c3 已能复刻“末站 3 张室内椅”，但 c3 现有“路线不连通 + 55k 顶点预警”仍在；这是地铁几何问题，不是长椅造成的，重生成前要先修。
- 本次对 60m 长椅探针、110m 城市 c1/c2/c3 探针和 110m 地铁 c2/c3 探针都做了 vbsp；未做七图完整 vrad 与走图复测。
