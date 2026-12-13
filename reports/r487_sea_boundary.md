# R487 海天线与接触泡沫（G-01 第二子项，探针轮）

- 轮次编号：R487 | 执行环境：本机 <HOST>（Windows / PowerShell）| 起止：2026-12-10 13:19–15:20（Get-Date 实取）
- 门禁：工程根 True / 游戏根 True / plan mtime 2026-12-10 14:14:33 距今 4.9 分钟（H1③ 首次字面达标）/ A0 无锁 → CLAIM_OK round=487
- 结局：**只定版一条材质改动（`$flow_bumpstrength` 5.0→2.5），海天线硬切未解；透明雾带路线在本机管线全线失败，原因未收敛。**

## 一、定版改动（唯一一条，已装回游戏侧与仓库镜像）

| 项 | 旧值 | 新值 | 依据 |
|---|---|---|---|
| `$flow_bumpstrength` | 5.0（R480 自己写死的"海面要更硬"） | **2.5** | 官方默认 1.0；实测 5.0 即「鱼鳞/蕾丝」元凶，2.5 蕾丝基本消失且保留细横纹涌浪 |

- 游戏侧 `left4dead2\materials\coord2map\ocean_deep.vmt` 2,097 B / SHA256 `7A6559B1AEDD0C41`，已同哈希镜像到 `tool\generated\materials\coord2map\ocean_deep.vmt`。
- 其余键全部回 R480/R486 定版口径：`$reflectamount 0.50`、`$reflecttint {128 158 172}`、`$refracttint {42 66 78}`、`$normalmap coord2map/ocean_swell2_normal`。复原源为 `D:\L4D2_Work\R486_backup\ocean_deep_game.vmt`（2,153 B / `7B39A2816A066DCB`）。
- 修改方式：`tool\r486_vmt_patch.py --vmt <路径> --set '...' --apply`，每次自动留 `.bak.<时间戳>`（本轮 4 个：151436 / 151700 / 151811 及其前序）。

## 二、定版前后读数（`tool\r475_aesthetic_ruler.py`，同机位三张）

| 机位 | 版本 | 亮度 | RMS | 饱和 | 冷暖比 | 过裁 | 暗部 | 边缘密度 |
|---|---|---|---|---|---|---|---|---|
| S1 船侧 | R486 基线 | 109.4 | 33.4 | 0.260 | 0.937 | 0.02% | 1.83% | 0.0292 |
| S1 船侧 | **R487 定版** | 109.5 | 33.4 | 0.260 | 0.937 | 0.02% | 1.82% | 0.0266 |
| S2 开阔海 | R486 基线 | 114.1 | 40.6 | 0.263 | 0.935 | 0.02% | 0.25% | 0.0197 |
| S2 开阔海 | **R487 定版** | 114.1 | 40.3 | 0.261 | 0.935 | 0.02% | 0.26% | 0.0164 |
| S3 空中 | R486 基线 | 101.7 | 38.2 | 0.317 | 0.940 | 0.43% | 5.43% | 0.0256 |
| S3 空中 | **R487 定版** | 101.6 | 38.6 | 0.317 | 0.942 | 0.44% | 5.50% | 0.0239 |

- 来源：基线 `D:\L4D2_Work\reports\r486_base.md`；定版 `D:\L4D2_Work\reports\r487_final.md`（json 同名）。截图 `D:\L4D2_Work\shots\r487_final\frames\{S1_waterline,S2_open_sea,S3_aerial}.png`。
- 读数解读：亮度/RMS/饱和/冷暖比四项在统计噪声内不变；**边缘密度下降 17%**。这不是退步，是因为「边缘密度」原本被蕾丝噪声喂饱（见第五节）。

## 三、机制清单：`$flow_bumpstrength` 四档（本轮唯一确证有效的键）

| 档位 | S2 边缘密度 | 观感 |
|---|---|---|
| 1.0（官方默认） | 0.0106 | 干净平水面，太素 |
| **2.5（定版）** | 0.0164 | 细横纹涌浪，蕾丝基本消失 —— 本轮最佳 |
| 3.5 | 蕾丝/织纹明显回归 | 不可用 |
| 5.0（R480 旧值） | 0.0197 | 整片「鱼鳞/蕾丝编织袋」= 用户「海面太糟糕」的第一元凶 |

结论：R480 为"让海面更硬"把 bumpstrength 抬到 5.0，是这轮糟糕观感的直接来源；该键真实生效、量纲宽（1.0–5.0 跨度观感差异极大），是全套 Water 键里第一个被确证"能改画质"的键。

## 四、失败清单（含机制结论，避免下轮重复投入）

1. **组合键 T1（`$normalmap ocean_swell2_normal` + `$reflect2dskybox 1` + `$reflectamount 0.70` + `$reflecttint {150 170 185}`）**：S2 = 115.0 / 40.4 / 0.259 / 0.936 / 边缘 0.0191，与基线同值 → 「2D 天空反射 + 缓坡法线」不抬升边缘密度；R486 那次 `$reflect2dskybox 1` 的 +29% 只是高频法线被打碎的副产物。
2. **反射量 1.00 叠加定版**：S2 113.7 / 40.6 / 0.264 / 0.934 / 边缘 0.0162（对比 bump5.0 下 reflect1.0 的 0.0329）→ 反射带来的边缘增益同样来自蕾丝，不是反射本身。
3. **雾做空气透视**：R486 已两次实测「`$fogenable` 一开整片海一律被雾色覆盖、切 324 块也无梯度」。本轮不重复，直接沿用结论：**水雾没有按距离/像素的梯度，雾只能整体染色。**
4. **透明雾带（本轮最大投入，全线失败）**：
   - 自造 BGRA8888 贴图（alpha 全 0）→ 雾带满屏可见，alpha 被当 255；
   - 去 sRGB / 去 mip → 仍可见；加 `$alphatest 1` → 切不掉；
   - 自造 DXT5（alpha 全 0）→ 仍可见，且颜色块解码出绿/蓝杂色（手写 BC3 颜色块编码不可信，该路径判定不可用）；
   - 官方 `tools/fogvolume.vmt`（`LightmappedGeneric + $translucent 1`）→ **本机 VPK 里 `tools/fogvolume` 的 VTF 不存在**，渲染成粉紫棋盘；
   - 换存在的官方贴图 `sprites/light_glow02` + `UnlitGeneric` → 不透明黑块；换 `LightmappedGeneric + $translucent 1`（标准雾体积配方）→ 仍不透明黑块（S2 y=450/470/485/495 逐点采样 (0,0,0)~(28,27,24)）；
   - 载体：`func_detail` 与 `func_brush` 两种都试（后者重编 `all15_cruise_r487fb_c1`）→ 同样不透明。
   - 结论只能到：**本机这套管线里 `$translucent` 在这类大面片上没生效，原因未收敛**（怀疑大面片 translucent pass 或该 shader+几何组合的限制）。
5. **海面外扩 ±4000（几何）**：`SEA_HALF` 3600→4000，与天空盒墙内表面齐平，编译 `all15_cruise_r487e_c1`（VMF 418,509 B / BSP 4,287,312 B，vbsp 1,738 faces / 237 brushes / 0 leak）。实拍证实**原先看到的"海天线"里有一段是水的几何边缘剪影**，后面还漏 400 单位天空盒墙底；外扩后水面接到墙脚、边缘推到 2500 单位。但改 BSP 长度会破坏旧 NAV 的 offset12（三关需重编 + 重跑 NAV），视觉增益有限 → **未定版**，仅留证据。

## 五、判据问题：`边缘密度 ≥0.03` 实际在奖赏伪纹理

- 数据链：bump 5.0 + 反射 1.0 = 0.0329（唯一一次"达标"）；同一反射量在 bump 2.5 下 = 0.0162。也就是说达标值全部由蕾丝噪声贡献。
- 一个干净的海在掠射角本来就低频、大块 → 边缘密度天然低。**继续用「边缘密度↑」当 G-01 判据，就会把系统推向"加密噪声"**，这正是 R480 走到 5.0 的成因。
- 建议改判据（待用户拍板）：① 近场带（画面下 1/3）多尺度局部对比度；② 低频结构指标（大尺度明暗块方差），而不是像素级边缘；③ 加一条负向判据「无周期性重复纹理（自相关峰值）」——这才是"蕾丝"的可测定义。

## 六、工具链改动（本轮新增，均已写入并 `node --check` 过）

- `tool\lib\vpk.mjs`：修分卷路径 bug —— 分卷名应为 `pak01_011.vpk` 而非 `pak01_dir_011.vpk`（原 `replace(/\.vpk$/,"")` 未剥 `_dir`，读跨分卷条目必失败）。修好后可读 pak01 内 4,645 个 vmt / 3,932 个 vtf 的 VMT 正文。
- `tool\lib\vtf.mjs`：新增 `buildVtfRGBA`（`IMAGE_FORMAT_BGRA8888=12`）、`validateVtfRGBA`、`buildVtfDXT5`（`IMAGE_FORMAT_DXT5=15`，仅 1 层无 mip）、`encodeBC3Block`、`validateVtfDXT5`。
- `tool\lib\vmf.mjs`：`brushEntityMulti(...)` 增加第 6 个可选参数 `uvScale`（原只有 `prism`/`box` 支持 uv），默认 null 不改变旧调用。
- `tool\r487_sea_haze.mjs`：DXT5 竖向渐变 64×256 + VMT 生成器（产物本轮已删）。
- 官方材质事实（供下轮直接取用）：`tools/fogvolume.vmt` = `LightmappedGeneric + $translucent 1`（贴图缺）；`sprites/steam1.vmt` 是 Sprite；`particle/vistasmokev1/vistasmokev1_nofog.vmt` 是 SpriteCard；`engine/volumetricfog.vmt` = `VolumetricFog`；`sprites/light_glow01/02/02_360/03.vtf` 存在。

## 七、清理与回滚点

- 已删试验 BSP：`all15_cruise_r487e_c1` / `r487h_c1` / `r487fb_c1`（含 .bsp/.nav/.prt），`maps` 内 `*r487*` 计数 0。
- 已删探针材质：`materials\coord2map\sea_haze.{vmt,vtf}` 及其仓库镜像。
- 探针脚本归档：`D:\L4D2_Work\R487_gen\probes_tmp_*.mjs`（5 个）。
- 生成件保留：`D:\L4D2_Work\R487_gen\`（VMF/BSP/PRT/LOG）。
- 回滚点：`D:\L4D2_Work\R486_backup\ocean_deep_game.vmt`；删改回 `$flow_bumpstrength 5.0` 即回 R480c 观感。

## 八、下一步候选（G-01 剩余子项，按性价比排序）

1. **把 alpha 管线做实（1 轮上限）**：先用 `tool\lib\vpk.mjs` 抽出官方确实带 alpha 渐变的 VTF（如 `sprites/light_glow02`）读其 alpha 分布，验证「读→写→回读」是否闭环；若闭环而引擎仍当不透明，则判定该 shader 路径不可用并永久关闭此分支。
2. **改判据（0 成本，需用户点头）**：把 G-01 判据③换成「低频结构 + 无周期纹理」双指标，避免系统继续往噪声方向优化。
3. **天空侧收口（成本低）**：海天线硬切的另一半原因是**天空盒下沿本身就是米黄亮带**（S2 横向 x=60 (95,100,89) → x=1260 (218,185,148)，跨度约 120 级）。可试「天空盒下沿压暗 + 雾色贴近水面」的组合，接受"软边"而非"渐变带"。
4. **接触泡沫（视觉收益最大但成本最高）**：船舷水线做 8–16 单位条带 + 自制泡沫贴图，路线与雾带同源，需先解决 alpha 或改用不透明周期贴图 + 顶点色。

## 九、不确定项与信心

- 已确证（高信心）：`$flow_bumpstrength` 是蕾丝元凶、2.5 为当前最佳档、雾无水距梯度、水边缘剪影是海天线的一部分、本机 `$translucent` 在这批面片上不生效。
- 未确证（低信心）：`$translucent` 失败的确切引擎原因；`sprites/light_glow02` 的 alpha 究竟是 255 还是渐变（本轮测试无法区分，因为其 RGB 本身就是黑的）；DXT5 写入是否只有颜色块不对、alpha 块其实正确。
</content>
