# R290 轮报告：修正生成器里 5 处错路径，vbsp 不再报模型加载失败

日期：2026-12-02 17:00–17:25（Asia/Shanghai）｜执行环境：`client:<redacted>`

## 0. 先更正上一轮的一个错误结论

R289 我写的是「`models/props_de_prodigy/*` 在 L4D2 里根本不存在，是 Portal 2 素材」。
**这个判断是错的。** 模型确实存在，只是路径少了一级 `props/`：

- 错：`models/props_de_prodigy/concretebags.mdl`
- 对：`models/props/de_prodigy/concretebags.mdl`

本轮把 `left4dead2\pak01_dir.vpk` 的目录树完整解析了一遍（22,273 条目、3,333 个 .mdl，
指针刚好走到 `12 + tree_size` 处），逐个核对得到实证。上一轮的结论错在：只用了
`Test-Path` 看磁盘散文件——L4D2 模型全打包在 VPK 里，磁盘上永远没有散落 .mdl，
`Test-Path=False` 并不能证明模型不存在。

另外，这个问题 R68 其实已经查清过（`tool\clean_r68_invalid_props.py` 的注释写着
"路径少了下划线，实际 VPK 路径是 models/props/de_prodigy/"），但当时的处置是把
这些道具从 8 张 VMF 里删掉，没有回头修生成器，所以生成器每轮还在继续产出错路径。

## 1. 本轮改动（唯一一处，只动 1 个文件）

`tool\coord2map.mjs`：把 5 处 `models/props_de_prodigy/` 改成 `models/props/de_prodigy/`
（L7477 注释 1 处、L7525/7526/7527 水泥袋三个变体、L7661 木托盘）。

- 改前 554,456 B / SHA256 `00578C78…4DEC9`，改后 554,456 B / SHA256 `E97B324C…26B`。
  两者长度相同是因为 `props_de_prodigy/` 与 `props/de_prodigy/` 都是 17 个字符。
- 纯字节级替换：只搬运匹配到的 ASCII 片段，其余字节原样不动。
  换行统计改前改后均为 CRLF 9,373、纯 LF 0，未混入任何换行变化。
- `node --check` 退出码 0。
- 改前备份：`D:\L4D2_Work\R290_backup\coord2map.mjs`（554,456 B）。

## 2. 验证

用 Windows PowerShell 5.1（桌面启动器同款解释器）跑 island 三关编译：

```
powershell.exe -NoProfile -File tool\build_type_campaign.ps1
  -Type island -Name r290_mdlpath -OutDir D:\L4D2_Work\R290_e2e -Radius 0 -Compile
```

退出码 0，耗时 130 秒，三关全出：

- `r290_mdlpath_c1` VMF 11,790,747 B / BSP 11,086,996 B / OK
- `r290_mdlpath_c2` VMF 12,027,199 B / BSP 11,598,364 B / OK
- `r290_mdlpath_c3` VMF 12,158,176 B / BSP 11,641,400 B / OK

关键指标（`D:\L4D2_Work\R290_build.log`，31,346 B）：

- `Error loading studio model`：**0 命中**（R289 是三关各 4 条，共 12 条）
- `LEAK` / `leak`：0 命中
- 三张 vbsp 日志（`r290_mdlpath_c*.log`）扫 `Error|Warning|LEAK|Material not found|no static version`：各 0 行
- 仍存在 `ERROR` 6 行、`Traceback` 3 段——全部来自 `clean_white_canopy.py` 的
  `ValueError: triangle_tags … length of 16, not 18`（R289 已记录的独立缺陷，本轮未动）

VMF 内的路径实证：三关 `models/props/de_prodigy/concretebags*` 分别为 8 / 10 / 10 处，
`props_de_prodigy` 错路径 **0** 处。

## 3. 同轮查清、但本轮没修的东西

把 `coord2map.mjs` 里出现的 **171 个不同模型路径**全部过了一遍 VPK，修完还剩 6 个不存在：

1. `models/props_junk/wood_crate001a.mdl` —— 真实存在的是 `props_junk/wood_crate002a.mdl`
   （001a 只剩碎块 chunk01~09）。这个用在 8 处以上（地铁站厅、小巷掩体、零售店面），
   属于跨类型共性问题。
2. `models/props_urban/street_lamp01.mdl` —— 应为 `models/props_downtown/street_lamp01.mdl`。
3. `models/props_urban/bollards_512.mdl` —— 应为 `models/props_street/bollards_512.mdl`。
4. `models/props_urban/mall_pot_large01.mdl` —— 应为 `models/props_foliage/mall_pot_large01.mdl`。
5. `models/props_plants/plantairport01_dead.mdl` —— VPK 里搜不到同族模型，需要另选替代。
6. `models/props_foliage/wheat_field_s01.mdl` —— VPK 里没有任何 wheat 模型，疑似自定义素材。

前 4 个都有确定的正确路径，下轮可以一次改完；后 2 个要另选替代或确认是否来自附加包。

## 4. 一个尚未解释清的观察（不夸大）

本轮三关 VMF 里 `wood_pallet_01` 出现 **0 次**，而 R289 是 6/6/6。
为排除「是我的改动弄丢了托盘」，做了一次同种子对照：用同一套参数、`--seed 20261202`
各跑一张 30 m 小图，改后版本 VMF 里托盘 10 处、托盘碎片 4 处、塑料箱 9 处、轮胎堆 4 处
（`D:\L4D2_Work\R290_ab\ab_new\ab_new.vmf`）。**说明路径改动本身不会抑制托盘生成**，
三关里的 0 次更可能与当轮随机或裁剪有关，原因未查明，列入下轮只读审计，不当作已解决。

（改前版本那次对照跑失败、VMF 为 0 字节，所以只拿到了改后的正样本，对照并不完整。）

## 5. 资源与清理

- 构建前后可用内存：6.07 GB → 5.44 GB（总 15.64 GB）
- 磁盘可用：C 126.7 GB / D 181.1 GB
- 残留进程：`left4dead2` / `vbsp` / `vvis` / `vrad` / `python` 全 0
- 清理 `.prt` 3 个共 2,871,821 B；清理临时探针脚本 4 个
- 回收站 304 项，**只记录未代清**（按用户此前说明"我会清理"）

## 6. 下一步

R291 首选：把剩下 4 个有确定正确路径的模型一次改完
（`wood_crate001a→wood_crate002a`、`street_lamp01→props_downtown`、
`bollards_512→props_street`、`mall_pot_large01→props_foliage`），
选一个会用到它们的类型（metro 或 highrise）单类型编译，确认 vbsp 模型错误继续为 0。

次选：查清托盘在三关里 0 次的真实原因（只读，同种子复跑对照）。
排队：`clean_white_canopy.py` 位移面容错；wheat/maze 两类跑通编译；`vrad` 去 `-fast`。
