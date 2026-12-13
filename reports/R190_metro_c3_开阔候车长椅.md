# R190 metro_c3 开阔候车长椅

## 结论

R190 把 `metro_c3` 的长椅从“贴西墙不可见”改成“出生点左前方开阔地面可见”。默认实拍里已经能看到蓝色木背长椅；载入 `BAD=[]`，15 图巡检 **75/75、all_pass=true**。

这不是 R185 的西墙长椅，而是候车区地面长椅：位置 `(-850,-2060,-747)`，避开玩家出生点、`survivor_start_1`、武器点和行李箱。座面与椅脚被 Rochelle 身体遮住一部分，但静态包围盒底 `z=-766.9`、地面 `-767`，只高 0.1，不是悬空。

## 关键修正

之前失败的根因不是模型，也不只是角度，而是 **新增实体点位落在出生点 PVS/leaf 之外**：

- `(-930,-2019)`：`bench_indoor001a`、`bench001`、甚至已知 `trashcan01` 都不渲染。
- `(-840,-1980)`：同一 `trashcan01` 换到近处后立刻出现，证明 ENT 注入链路正常。
- `(-850,-2060)`：`bench_indoor001a` 出现，说明这是“近处可用 leaf”的位置。

另外，新实体采用 R174 行李箱同款最小字段集：`prop_dynamic_override`、`solid 6`、不带 `modelscale` / `fadedist`。`solid 0` 与额外缩放键的版本没有拿到画面。

## 最终实体

```text
classname      prop_dynamic_override
targetname     r190_metro_c3_open_bench
model          models/props_trainstation/bench_indoor001a.mdl
origin         -850.00 -2060.00 -747.00
angles         0 0 0
solid          6
spawnflags     0
rendermode     0
```

世界包围盒按原始 hull 34.4×88.9×38.4：

- x：`-867.2 ~ -832.8`
- y：`-2104.4 ~ -2015.6`
- z：`-766.9 ~ -728.5`

间距：

- 玩家出生点 `(-794.4,-2019.4)`：椅东边 `-832.8`，水平净距约 38.8。
- `survivor_start_1 (-884.4,-2079.4)`：椅西边 `-867.2`，净距约 16.8。
- 行李箱 `(-860,-1998)`：椅北边 `-2015.6`，净距约 17.6。
- 武器点 `(-874.4,-2019.4)`：在椅西侧外，净距约 6.8。

## 文件与证据

- 源 BSP：36,281,014 B，SHA256 `453C2C56F99ED23F4F7368A7BA1050CDF67763B3EEDE90CD2807D285E2A8095A`
- 源 VMF：7,493,137 B，SHA256 `B78FF8B64B71D09EF4D78CE07AC867199E5574AAED30C2F489D298239CD5CD21`
- 游戏副本：同 BSP 哈希。
- 载入：`reports/r180_smoke_metro_c3.log` 6,968 B、`Map: metro_c3`、`BAD=[]`。
- 实拍：`reports/r180_smoke_metro_c3.png`；局部 `reports/r190_bench_crop.png`。
- 巡检：`reports/R190_allmaps_audit.json` / `.md`，75/75。

## 说明

- 本轮测试时临时移走 `bin\libcef.dll` 规避启动崩溃，测试后已还原；不是地图改动。
- 西墙 `x=-978` 一带仍在出生点 PVS/leaf 外，继续贴墙盲试没有意义；若以后要墙上长椅，需要改 brush/portal 或 `prop_static` 重编译，不是继续追加 ENT。
- `R185` 的西墙长椅实体已被替换，`metro_c3` 不再保留那个不可见版本。

## 下一步

1. 让长椅更完整地露出座面：优先把视角向左下偏一点，或把长椅沿 y 轴再向南挪 10~15 单位，确认不进入不可见 leaf。
2. 若用户要求“必须贴墙”，转 `prop_static` 编译，不再用 `prop_dynamic` 追 ENT。
3. 主线 `maze_route_shape` 的楼梯/台面近景仍待验收；`metro_c3` 本轮只动长椅。
