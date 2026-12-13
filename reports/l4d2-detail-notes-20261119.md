# L4D2 细节机制补课（2026-11-19 批次）

来源：Valve Developer Wiki 教程清单 + World of Level Design 文字教程（Adding Props / Adding Lights / Highlight Glow / Panic Event / Breakable Walls / 13 Design Tips）。
目的：补齐上一份 `l4d2-map-making-principles.md` 没覆盖的**道具分层、光照类型、光晕、panic、可破物**五块。

---

## 1. prop 三分类，以及怎么判断一个模型该用哪个

这是之前 vbsp 报错的真正根因，不是路径问题，是**用错了实体类型**。

| 类型 | 用途 | 是否编译进 BSP |
|---|---|---|
| `prop_static` | 永远不会动的场景装饰 | 是，压进静态道具块 |
| `prop_dynamic` | 有动画、按钮、可移动的灯 | 否，运行时实体 |
| `prop_physics` | 有物理，玩家能推、能打翻、能砸 | 否，运行时实体 |

**判断方法（关键）**：
在模型浏览器里点 **Info** 标签，会看到三个勾选框 `physics` / `static` / `dynamic`：

- 只有 `static` 勾选 → 只能 `prop_static`，写成 physics 会报 `must be used on a dynamic entity`
- 只有 `physics` 勾选 → 只能 `prop_physics`，写成 static 会报 `must be compiled with $staticprop!`
- 两个都勾 → 两种都能用

这解释了之前 `ceda_trailer_entrance_door.mdl`（只带 static 却当 physics 用）和
`wood_pallet_debris_*.mdl`（只带 physics 却当 static 用）的报错。**修法是从池子里剔除**，
不是找替代路径。

## 2. 五种光源的分工

| 实体 | 作用 | 我方现状 |
|---|---|---|
| `light` | 基础点光源，全向 | 58 盏，是三方图的 2.4 倍 |
| `light_spot` | 锥形定向光，做手电、射灯、路灯光斑 | **0 盏** |
| `light_dynamic` | 可移动可改色的光 | 0 |
| `light_directional` | 动态版 light_environment | 有 |
| `light_environment` | 太阳/月亮，**必须有 skybox 才生效** | 有 |

**做法**：不要加灯，把现有 `light` 里约三成换成 `light_spot`，用 `pitch` 控制照射角度，
做出明暗层次。Hammer 里可以用 `3D Lighting Preview` 直接看效果，不用反复编译。

**亮度参数**：`Brightness` 主值、`BrightnessHDR` HDR 亮度、`BrightnessScaleHDR` 缩放，
衰减用 `Constant`/`Linear`/`Quadratic` 三项控制（Quadratic=1 是常用的自然衰减）。

## 3. 重要道具的光晕：不是 env_sprite，是 Glow Entity

**这是我上一版说错的地方**。光晕的正确做法：

1. 道具用 **`prop_dynamic`**（明确不能用 prop_static）
2. 给这个 prop_dynamic 起个名字，比如 `glow_medkit`
3. 外面套一个 **`func_button`**
4. 在 func_button 的属性里填 **`Glow Entity`** = 那个 prop_dynamic 的名字

这样靠近时道具会自己发光，不需要额外摆 sprite。

## 4. Panic 事件的正确四步

比我们之前用的 `trigger_once + SpawnZombie` 简洁得多：

1. 放 `info_director`，**Name 必须填 `director`**
2. 放 `ambient_generic`，Name 填 `dooralarm1`，音效选警报类
3. 在触发物（门/按钮）的 Outputs 里配两条：
   - `OnOpen` → `dooralarm1` → `PlaySound`
   - `OnOpen` → `director` → `PanicEvent`
4. 放 `logic_timer`，`OnTimer` → `dooralarm1` → `StopSound`，Delay 填 10

**只需要 director 的 PanicEvent 一条**，不需要再手动 SpawnZombie——尸潮由导演系统接管。
我方 `city_manual_panic` 现在多挂了 4 个 `SpawnZombie`，属于叠加触发，可以简化。

## 5. 可破墙三件套

1. **`prop_static`**：破洞后的墙模型，先**藏在实体 brush 里面**
2. **brush → `func_breakable`**（Ctrl+T 转换），属性里设：
   - `material`：材质类型（影响破碎音效和碎块）
   - `breakable by`：`infected` / `tank` / `everyone`
3. **`infodecal`** 贴破洞贴图：
   - Name 填 `breakwall_decal`，Texture 填 `overlay/brakewall`
   - 另一面复制一份，Texture 改 `overlay/brokenwall_mirror`

**Outputs**：`func_breakable` 的 `OnBreak` → `breakwall_decal` → `Activate`

**测试方法**：游戏内准星对准墙，控制台敲 `ent_fire !picker break`

**必须重建 nav**：破了墙等于改了连通性，nav 不重建丧尸不会走新路。

## 6. 十三条 L4D2 设计经验（The Sacrifice）

1. **出生点朝向**：玩家出生必须面向该走的方向
2. **环境叙事**：环境要有存在理由，让玩家自己拼出之前发生了什么
3. **prop_fuel_barrel**：Valve 专为 L4D2 加的分阶段爆炸油桶
4. **给选择**：楼里走还是走巷子，制造自由感
5. **Narrow Flow**：刻意做窄巷、窄走廊，打断节奏、拉紧张度
6. **侧室**：沿途放小房间，给补给、断节奏、刷尸潮
7. **允许探索**：不要设计成 A→B 直线
8. **Forced Walking**：`trigger_player_movement` 可强制玩家步行
   —— **本机实测不可用**：base.fgd 与 left4dead2.fgd 里都搜不到该实体，L4D2 未收录
9. **水**：既做视觉也做减速（这是 L4D2 里唯一可用的减速手段，替代 Forced Walking）
10. **困住玩家**：panic 和 finale 用它，用落差法
11. **用光引路**：光斑、暖光、安全屋 overlay 都是导航
12. **细节只做重点位置**：不要全图平均用力
13. **牺牲设计**：按"有一人必须牺牲"来设计终局

## 6.5 旋转门（prop_door_rotating）完整参数

之前笔记只说了"门用 func_movelinear"，没写旋转门。三方图 73% 都有旋转门（图均 9.6 个），
我方是 0，这块得补上。

**做法**：
1. 先建门框，门洞尺寸按 128 网格对齐，顶部留 128 高度
2. Entity 工具放置 `prop_door_rotating`
3. 双击打开属性，`World Model` 填门模型，例如 `models/props_doors/doorclassman01.mdl`

**关键属性值**（照这个填）：

| 属性 | 值 | 说明 |
|---|---|---|
| Body | 0 | 门的碰撞体编号 |
| Hinge Axis | `594 84 116, 594 84 116` | 合页轴，两点定义一条轴 |
| Rotation Distance (deg) | 90 | 开门角度 |
| Speed | 200 | 转动速度 |
| Spawn Position | Closed | 初始状态 |
| Hardware Type | Lever | 把手类型（决定外观） |
| Fully Open Sound | `Doors.FullOpen1` | 开到底音效 |
| Fully Closed Sound | `Doors.FullClose1` | 关到底音效 |
| Angles | 180 | 门朝向 |

**要点**：`Hinge Axis` 两点必须重合在合页位置，写错门会绕着奇怪的点转。
换完门必须重建 nav，否则丧尸不会开门过来。

## 6.6 可破玻璃

1. 在窗框位置建一个 **`nodraw` 材质**的 brush，厚度 **2 单位**
2. 只给**朝玩家那一面**贴 `urban/glass03` 材质
3. 玻璃前面放 **`env_cubemap`**，否则玻璃没有反射，看着像塑料

**要点**：厚度 2 单位是为了让玻璃看起来薄，同时保留碰撞；只贴单面是为了另一面保持 nodraw 不穿帮。

## 7. 转成 coord2map 的可执行规则

```
1. 道具分层：静态装饰用 prop_static；有动画/按钮的用 prop_dynamic；
              可推可砸的一律 prop_physics。落池前用模型的 Info 标签核过类型。
2. 每关 prop_physics 目标：小图（<4000 面）≥20，中图（4000~9000 面）≥26。
3. 光晕：重要补给（医疗包、弹药）用 prop_dynamic + func_button Glow Entity，
        不要用 env_sprite 冒充。
4. 光源：light_spot 占光源总数三成以上，用 pitch 打出方向；light 数量往下压。
5. panic：统一走 info_director(Name=director) 的 PanicEvent，
         不要同时挂 SpawnZombie 叠加。
6. 可破墙：prop_static 破洞模型藏进 func_breakable brush + 双侧 infodecal，
          改完必须重建 nav。
7. 节奏：每 2~3 个开阔段插一段 Narrow Flow 窄通道；侧室至少每关 2 个。
8. 出生点：朝向与路线一致；每关信息量大的位置才做细节。
```

---

## 待验证

已在本机 FGD 里核对过的：

| 实体 | 位置 | 结论 |
|---|---|---|
| `prop_fuel_barrel` | left4dead2.fgd 第 1387 行 | 存在，可直接用 |
| `prop_dynamic` / `info_director` / `func_button` | left4dead2.fgd | 存在 |
| `light_spot` | base.fgd 第 3220 行 | 存在 |
| `func_breakable` | base.fgd 第 5945 行 | 存在 |
| `ambient_generic` / `infodecal` / `env_sprite` / `logic_timer` / `point_template` | base.fgd | 全部存在 |
| `trigger_player_movement` | 两个 fgd 都没有 | **L4D2 不支持，Forced Walking 走不通** |

仍需实机验证：

- Hammer 3D Lighting Preview 在本机 SDK 是否正常出图（需开一次 Hammer 看）
