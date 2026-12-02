/** 末世城市道路绿化：小绿化池 + 行道树/灌木，不再铺大片亮绿地面 */
export function addStreetGreenery(doc, { roads, H, r2, stats, inBuilding, onRoad, inRegion, rng }) {
  if (!roads || !roads.length) return;
  let strips = 0, trees = 0;
  const planter = { top: "nature/blend_grass_black_01", side: "nature/blend_grass_black_01", bottom: "TOOLS/TOOLSNODRAW" };
  // 第40轮：去掉 urban_trees_dryleaves01（枯叶树），换成 9 种活树/灌木；
  // 绿化池只有 88u 宽，巨型树会顶到路牌，统一用 medium/small 和低矮灌木。
  const treePool = [
    "models/props_foliage/urban_streettree01_medium.mdl",
    "models/props_foliage/urban_streettree01_small.mdl",
    "models/props_foliage/urban_tree01_medium.mdl",
    "models/props_foliage/tree_city01.mdl",
    "models/props_foliage/urban_trees_small01.mdl",
    "models/props_foliage/mall_tree_medium01.mdl",
    "models/props_foliage/urban_bush_angled_256.mdl",
    "models/props_foliage/urban_hedge_256_128_high.mdl",
    "models/props_foliage/urban_bigplant01.mdl",
  ];
  for (const [a, b] of roads) {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (len < 300) continue;
    const ux = dx / len, uy = dy / len, nx = -uy, ny = ux;
    for (let d = 260; d < len - 200; d += 900) {
      for (const side of [-1, 1]) {
        const px = a[0] + ux * d + nx * 300 * side;
        const py = a[1] + uy * d + ny * 300 * side;
        if (inBuilding && inBuilding(px, py, 72)) continue;
        if (onRoad && onRoad(px, py, 64)) continue;
        if (inRegion && !inRegion([px, py])) continue;
        const gz = H(px, py);
        // 小绿化池，不做大面积亮绿平面
        doc.box(px - 44, py - 44, gz, px + 44, py + 44, gz + 2, planter);
        strips++;
        // 按 trees 序号轮转，保证一条路上能见到多种树，而不是反复同一棵。
        const mdl = treePool[trees % treePool.length];
        doc.entity("prop_physics", { targetname: "street_greenery", model: mdl, origin: `${r2(px)} ${r2(py)} ${r2(gz + 8)}`, angles: `0 ${Math.round((rng ? rng() : Math.random()) * 360)} 0`, uniformscale: "0.62", skin: "0" });
        trees++;
      }
    }
  }
  stats.greenStrips = strips;
  stats.streetTrees = trees;
}
















