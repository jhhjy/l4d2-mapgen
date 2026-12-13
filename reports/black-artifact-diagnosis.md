# 出生点黑色尖刺几何体诊断记录

- 现象：xian_8548 出生安全屋内，砖墙/混凝土地面正常，但空中悬着黑色尖刺多边形（`xian_85480009.jpg`）
- 已排除：
  1. 不是 `prop_static`：`+r_drawstaticprops 0` 后仍存在
  2. 不是 brush entity：`+r_drawbrushmodels 0` 后仍存在
  3. 不是 tree card prop：已过滤 `tree_*_card` 模型，仍存在
  4. 不是地形楔形三角：terrain.mjs 改成平顶盒子后仍存在
  5. 不是出生点附近 props：300/1200u 内 props 已清理，仍存在
  6. 不是 terrain 位移面：默认 wedges 模式，且改盒子后仍存在
- 当前怀疑：
  - world brush（非实体）
  - 或 skybox/特殊材质 brush
  - 或视图模型/贴花等非世界几何
- 下一步：
  1. 按 solid id 对出生点附近 world brush 做二分隐藏
  2. 用 `mat_wireframe 1` / `r_drawentities` 组合缩小范围
  3. 若定位到具体 brush，按材质/坐标修正生成器
- 当前包：`addons/xian_8548.vpk`，10,454,212 字节
