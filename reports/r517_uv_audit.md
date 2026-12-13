# r517 UV 病态面审计与修复（2026-12-13 18:50，主代理自做）

## 一 · 结论
测试场「整场平光 / 整面纯红 / 竖条纹」的**直接病根是 UV 轴病态**，不是材质缺失、也不是"没跑 vrad"（vrad 一直在跑，只是在给这些面报错）。
- 测试场 `r517_legH_light.vmf`：216 个世界面里 **144 面（66.7%）** 的 `uaxis`/`vaxis` 与所在面的法线**不垂直**（dot > 0.01）。
- 同一口径量首图 `r517_rp5_first_takeover_c32.vmf`：9,866 面里只有 **108 面（1.1%）** 病态 → 首图那条生成路径本来是按面算 UV 的，测试场这批刷跑偏了。
- vrad 日志 `warning - face vectors parallel to face normal. bad lighting will be produced` 条数：**734**（四轮实拍都带着它）。

## 二 · 为什么病态面 = 出图难看
当 `uaxis` 或 `vaxis` 有分量落在面法线方向上时：
1. 该面的 lightmap 轴退化，vrad 无法建光照 → 这些面**没有烘焙明暗**，恒为满亮；
2. UV 在该方向上被压成一条线 → 贴图出现**整面纯色 / 竖条纹**（砖缝被拉平）；
3. 全屋只有"满亮"和"暗"两种面 → 观感就是"一片平光、没有层次"。

这解释了第 1–4 轮全部现象（`0005.jpg` 整屏竖纹、四根钢梁零投影、侧墙整面纯红）。红墙是 `concrete/cinderwall02`（红砖）在满亮状态下的样子，**不是材质丢图**。

## 三 · 修法与验收数
工具 `tool\r521_uv_fix.py`（全中文注释）。逐面重算 UV 轴：
- 近水平面（|n.z| > 0.999）：`u=(1,0,0)`、`v=(0,1,0)`；
- 其余面：`u = normalize(cross(UP, n))`、`v = cross(n, u)`，两轴严格落在面内；
- UV 缩放沿用原值，不改变贴图密度。

| 对象 | 面数 | 改前病态 | 改后回读 | vrad UV 告警 |
|---|---|---|---|---|
| r521_lightA（弱光档+厚雾） | 216 | 144 | **0** | 734 → **13** |
| r521_lightB（强光档+通透） | 216 | 144 | **0** | 734 → **13** |

编译链：vbsp rc=0 / vvis -fast rc=0 / vrad rc=0（两图皆然）；产物 624,232 B 与 636,052 B，已装入 `left4dead2\maps`。

## 四 · 与「光档 A/B」判据的关系（重要）
原测试场用继电器在运行期改雾/tonemap，四轮零档差。**根因不是一个，是两个叠加**：
1. `r517_legH_light.vmf` 里有 `fogA` 与 `fogB` **两个** `env_fog_controller`，同一时刻只有一个当家，fire 哪一个都不确定生效；
2. `SetTonemapScale` 的 15% 量级会被 L4D2 自动曝光吃掉（targetname 已核对无误：两张图都是 `tonemap_global`）。

因此改为 **一张图一个档、光与雾写进 keyvalue、建图即生效、运行期零输入**（`tool\r521_lightab_build.py`）：
- A：`_light 86 101 148 85` / `_ambient 45 52 66 48` / fogstart 32 / fogend 512 / maxdensity 1.0；
- B：`_light 220 230 255 200` / `_ambient 81 94 134 148` / fogstart 1181 / fogend 3937 / maxdensity 0；
- 两图三机位 `fov=75` 完全一致，仅换光档 → 满足判据「同机位、只换光档」。
- 标记：`A_PING/A_SHOT_H/A_SHOT_UP/A_SHOT_DOOR/A_DONE`、`B_*`；每图正好 3 张 jpeg。

## 五 · 待办
1. 首图 `c32.vmf` 剩下 108 个病态面同样要跑一遍 `r521_uv_fix.py`（改在生成器/构建脚本里，不要手改产物），并把 `vrad` 告警条数当验收项（目标 0）。
2. 残留 13 条告警需定位是静态模型还是天窗框，单独清账。
3. 生成器侧：15 图的刷创建路径要统一走"按面算 UV"，否则每张图都会复发。

## 六 · 复算命令
```
py -3 tool\r521_uv_fix.py            # 改 A/B 两图并回读复核
py -3 tool\r521_lightab_build.py     # 从测试场重建 A/B 两图（会覆盖 UV 修复，注意顺序：先 build 再 uv_fix）
```
> 顺序提醒：`r521_lightab_build.py` 从 `r517_legH_light.vmf` 重新生成 A/B，会丢掉 UV 修复；正确顺序是 build → uv_fix → vbsp → vvis -fast → vrad。
