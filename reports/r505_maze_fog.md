# R505 · maze 三关夜雾落地（含 LEAFS 判据修正）

时间：2026-12-10 22:35–23:00
目标：V-03「maze 三关没有雾」——夜景图最缺的就是空气感，先补雾，不动任何 brush。

## 一、先更正上一轮的两处误判
1. `light_environment` 的 `_light`/`_ambient` **不是缺失**。上一轮用 `[^}]*?` 抓实体块，被 `editor { ... }` 的嵌套大括号截断，导致键读空。实际值：
   - c1：`_light` 150 165 200 260 / `_ambient` 70 80 105 140 / pitch -18
   - c2：`_light` 120 140 160 180 / pitch -40
   - c3：`_light` 140 160 185 160 / pitch -30
2. `prop_static` 计数没问题：c1 98 个，c2/c3 **确实是 0**（c2 126 个 prop_dynamic、c3 98 个），V-05 结论保留。

## 二、雾参数（预设 maze_night）
| 键 | 值 | 理由 |
|---|---|---|
| fogcolor | 60 75 105 | 冷蓝灰，夜景不偏紫 |
| fogcolor2 | 48 58 84 | 远端更暗，形成层次 |
| fogstart / fogend | 300 / 9000 | 图边长约 1.2 万单位，9000 才不至于把远景糊死 |
| fogmaxdensity | 0.75 | 封顶而不是全遮 |
| farz | 12000 | 与 fogend 留 3000 缓冲 |

工具：`tool/r505_atmos_patch.mjs`
- 幂等：已有 `env_fog_controller` 就改写键值，不重复插入；
- 新实体 id 取全图 max+1（c1 6373 / c2 8425 / c3 12289），不会撞号；
- 原 VMF 备份到 `D:\L4D2_Work\_bak_r505\`。

## 三、关键发现：LEAFS 不是纯几何（判据修正）
上一轮复用判定器把 lump 10 LEAFS 当几何白名单成员。这次加雾后 A/B 复判直接报 `NEED_NAVGEN`，只差 LEAFS 一项。做了两步实验：

1. **只跑 vbsp**（同一 VMF 加/不加雾两版）→ LEAFS 147,360 B **逐字节相同**（0 处差异）。
2. **跑完 vvis -fast + vrad -fast -both** → 长度不变，但有 **4,605 字节不同，全部落在每个 32 B leaf 的偏移 7 上**。

结论：L4D2 v21 的 LEAFS 里混了光照/可见性侧的数据，它不是纯几何。真正的几何改动会掀动 NODES/FACES/BRUSHES/EDGES，覆盖得到，不会漏判。
已在 `tool/r499_nav_reuse_decide.mjs` 把 lump 10 移出白名单并写明实验依据；改后 A/B 复判恢复 `VERDICT=REUSE_NAV`。

## 四、maze c1 端到端结果
1. 编译：28.2 s，BSP 14,787,916 B。
2. A/B 判据（同 VMF 加雾前后）：`REUSE_NAV`（几何与 NAV 相关实体都没变）。
3. 但仓库里那份 12-06 的旧 BSP 是**另一条编译流水线**产物（FACES 18,566 字节不同），跨流水线不能直接复用，所以照常跑引擎。
4. navgen：两遍 213.5 s（`BSP 被 nav_generate 改写 1,491,788 B` 触发自动重跑对齐）。
5. 成品 NAV **298,078 B**，与加雾前那份 298,078 B 长度完全相同，逐字节只差 **195 B**（首个偏移 12，即 bspSize；其余是 nav_generate 自身的不可复现噪声）。
   → 实测再次印证：**加雾这种实体改动不改变 NAV 的拓扑与尺寸**。

## 五、maze c2 / c3
- c2：编译后 BSP 15,542,768 B；navgen 两遍；NAV **245,247 B**，SHA `7F52DC7C…`。
- c3：编译后 BSP 21,207,744 B；navgen 结果见下一节。
- 三关都已 `-PublishBaseline`，基线落在 `D:\L4D2_Work\baseline\`，后续同图改实体可直接复用。

## 六、实拍验证（23:00 后追加）
四次尝试，结论是「实体确实进包，但 maze 本身拍不出雾」：

1. `capture-game.ps1 -Once`：出生点默认视角朝下，画面是地板与地上枪械（852×480、bright=128.34），与雾无关。
2. `r475_spawn_views.ps1` 三视角：三张全近黑，像素均值 R=6.4 G=6.5 B=6.7——**RGB 中性**，若真是雾（60 75 105）应明显偏蓝（B≈1.75R），所以那是「视野被近距离几何挡住」而非雾。且 `cl_showpos` 三张都是 `ang 90`，说明 F10/F11 的转朝向没生效，只有 F9 落地。
3. 新写 `tool\r505_fog_probe.ps1`（noclip + setpos 高空对比法，F9 高空开雾 / F10 中空 / F11 高空关雾）：`cl_showpos` 读到 `pos 1920 -200 6062`、`ang -89 90`，**证明键控进图定位可行**（`sv_cheats 1` 没被拒，cheat 拒绝计数 0）。但高空俯视仍是纯黑——地图上方没有几何，雾是逐像素按到表面距离算的，没有表面就没有雾色，这个机位测不出雾。
4. 反向确认雾确实编译进 BSP：解析三关成品 BSP 实体块，`env_fog_controller` **各 1 个**、`fogcolor`/`fogcolor2` 键齐（c1 `60 75 105` / `48 58 84`）；vbsp 日志第 1077 行 `max farz in all env_fog_controller entities: 12000.000000` 是同一证据链的引擎侧回读。
   ⚠️ 过程中我自己踩了个读偏移坑：lump0 的 fileofs/filelen 在 **12/16**，按 8/12 读会拿到 0，于是第一次误判「BSP 里没有雾实体」。已在上面用 12/16 复读纠正。

结论：**V-03 的实体落地成立，视觉验收在 maze 上不可能成立**。maze 是封闭走廊，出生点水平视线在 fogstart(300) 之内就被墙截断，雾的最大贡献只剩"远处转角一点点蓝灰"。要看雾得去有长视线的户外图（island / skyisle），或在 maze 里手动找一个 >3000 单位的通廊。

### 6.5 方法学结论：setpos 瞬移拍出来的全黑不可信
- 为拿到长视线，新写了 `tool/r505_nav_cams.py`（NAV 最远点采样 + 顺走廊朝向，能连出 6–14 个 825 单位大格，即 5000–11500 单位直线）+ `tool/r505_nav_cams.ps1`（F5..F10 一键位一键，逐张抓图）。
- 六个机位、四种组合（noclip 开/关、俯视/平视）全部是近黑中性帧（R≈G≈B≈5.5–6.2）。
- 但**同一个出生点、俯视地板**用自然出生（`capture-game.ps1 -Once`）拍出来是 bright=128 的亮地板（22:54 那张）。差别只有一条：那张是"站着不动"，这六张全是 `setpos` 瞬移过去的。
- 判定：**远距离 setpos 之后渲染取到的 leaf/PVS 是空洞**（HUD 与准星照常绘制、`cl_showpos` 坐标正确、`sv_cheats` 未被拒），于是 3D 世界全黑。所以这六张不能当作"图黑"的证据，只能当作"机位法失败"的证据。
- 后续实拍只有两条路可用：① 自然出生点（可靠但只有一个机位）；② 地图里预埋 `point_viewcontrol` + `ent_fire` 切机位（要改 VMF，属于下一轮工作）。**在此之前不要再用 setpos 硬跳当验收机位。**

## 七、待办
1. 户外图验收雾：把同一套 `maze_night` 参数挪到 island / skyisle 的观景机位（`r478_sea_shots.ps1` 那套海面机位）拍一组，那里视线过 fogstart 才有得看。
2. V-02：给缺 env_sun 的 10 关补月光/夕阳，注意显式关掉 sun sprite（历史 navgen 超时坑）。
3. V-05：把 maze c2/c3 不动的 prop_dynamic 改回 prop_static。
4. 高空探针脚本可复用：`tool\r505_fog_probe.ps1 -Map <名> -OutDir <目录> -Tag <前缀>`，机位/朝向写在 cfg 的 F9/F10/F11 里，改坐标即可。
