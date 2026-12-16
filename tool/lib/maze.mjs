/** 高质量程序化迷宫：DFS 保证主通路，再开环形成分支/回路。 */
export function addMaze(doc, { ox, oy, H, r2, stats, size = 9, cell = 260, wallMatName }) {
  const N = size;
  const z = Math.round(H(ox, oy));
  // 【R563 第三轮 2026-12-16】墙体材质改为可由调用方指定（缺省仍是 cinderwall02，白天迷宫不受影响）。
  // 起因：夜图 maze_c1（sky_l4d_night02_hdr，环境光 231）里 cinderwall02 反照率 215.6 → D1 机位贴着
  // 97u 外一面迷宫墙，整帧发白（D1_b 过曝 35.12%，门禁限 25%）；coord2map 夜图调用时改传 coord2map/brick。
  const _wn = wallMatName || "concrete/cinderwall02";
  const wallMat = { top: _wn, side: _wn, bottom: _wn };
  const floorMat = { top: "concrete/concrete_floor_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" };
  const t = 24, hgt = 192;
  const seen = new Set();
  const open = new Set();
  const key = (a, b) => (a < b ? `${a}|${b}` : `${b}|${a}`);
  const idx = (i, j) => j * N + i;
  const stack = [[0, 0]];
  seen.add(idx(0, 0));
  while (stack.length) {
    const [i, j] = stack[stack.length - 1];
    const nb = [];
    if (i > 0 && !seen.has(idx(i - 1, j))) nb.push([i - 1, j]);
    if (i < N - 1 && !seen.has(idx(i + 1, j))) nb.push([i + 1, j]);
    if (j > 0 && !seen.has(idx(i, j - 1))) nb.push([i, j - 1]);
    if (j < N - 1 && !seen.has(idx(i, j + 1))) nb.push([i, j + 1]);
    if (!nb.length) { stack.pop(); continue; }
    const [ni, nj] = nb[Math.floor(Math.random() * nb.length)];
    open.add(key(idx(i, j), idx(ni, nj)));
    seen.add(idx(ni, nj));
    stack.push([ni, nj]);
  }
  // 额外开口：制造环路、侧路、死路层次
  for (let j = 0; j < N; j++) {
    for (let i = 0; i < N; i++) {
      if (i < N - 1 && !open.has(key(idx(i, j), idx(i + 1, j))) && Math.random() < 0.22) open.add(key(idx(i, j), idx(i + 1, j)));
      if (j < N - 1 && !open.has(key(idx(i, j), idx(i, j + 1))) && Math.random() < 0.22) open.add(key(idx(i, j), idx(i, j + 1)));
    }
  }
  const x0 = Math.round(ox), y0 = Math.round(oy);
  const W = N * cell;
  // 地面与外墙
  doc.box(x0 - 64, y0 - 64, z - 8, x0 + W + 64, y0 + W + 64, z + 1, floorMat);
  doc.box(x0, y0, z, x0 + W, y0 + t, z + hgt, wallMat);
  doc.box(x0, y0 + W - t, z, x0 + W, y0 + W, z + hgt, wallMat);
  const gate = Math.round(cell * 0.5);
  const gx = x0 + Math.floor(N / 2) * cell + Math.round((cell - gate) / 2);
  doc.box(x0, y0, z, gx, y0 + t, z + hgt, wallMat);
  doc.box(gx + gate, y0, z, x0 + W, y0 + t, z + hgt, wallMat);
  doc.box(x0, y0 + W - t, z, gx, y0 + W, z + hgt, wallMat);
  doc.box(gx + gate, y0 + W - t, z, x0 + W, y0 + W, z + hgt, wallMat);
  // 内部墙
  for (let j = 0; j < N; j++) {
    for (let i = 0; i < N; i++) {
      const cx = x0 + i * cell, cy = y0 + j * cell;
      if (i < N - 1 && !open.has(key(idx(i, j), idx(i + 1, j)))) {
        doc.box(cx + cell - t / 2, cy, z, cx + cell + t / 2, cy + cell, z + hgt, wallMat);
      }
      if (j < N - 1 && !open.has(key(idx(i, j), idx(i, j + 1)))) {
        doc.box(cx, cy + cell - t / 2, z, cx + cell, cy + cell + t / 2, z + hgt, wallMat);
      }
    }
  }
  // 入口/出口标识与照明
  const signMat = { top: "coord2map/exit_sign", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
  doc.box(gx - 8, y0 - 64, z + hgt - 96, gx + gate + 8, y0 - 52, z + hgt - 32, signMat);
  doc.box(gx - 8, y0 + W + 52, z + hgt - 96, gx + gate + 8, y0 + W + 64, z + hgt - 32, signMat);
  for (const [lx, ly] of [[x0 + 120, y0 + 120], [x0 + W - 120, y0 + W - 120], [x0 + W / 2, y0 + W / 2], [gx + gate / 2, y0 + 80], [gx + gate / 2, y0 + W - 80]]) {
    doc.entity("light", { origin: `${r2(lx)} ${r2(ly)} ${r2(z + hgt - 40)}`, _light: "235 245 255 260", _distance: "720" });
  }
  // 迷宫里放掩体/补给/尸潮点
  const loot = [[x0 + cell * 2, y0 + cell * 2], [x0 + W - cell * 2, y0 + W - cell * 2], [x0 + W / 2, y0 + W / 2]];
  for (const [lx, ly] of loot) {
    doc.entity("prop_physics", { model: "models/props_junk/wood_crate001a.mdl", origin: `${r2(lx)} ${r2(ly)} ${r2(z + 4)}`, angles: "0 0 0" });
  }
  doc.entity("weapon_item_spawn", { origin: `${r2(x0 + W / 2)} ${r2(y0 + W / 2)} ${r2(z + 4)}`, item1: "1", item2: "1", item3: "1", item4: "1", item5: "1", item6: "1", item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0", item13: "1", item14: "1", item15: "1" });
  doc.entity("weapon_first_aid_kit_spawn", { origin: `${r2(gx + gate / 2)} ${r2(y0 + W - 160)} ${r2(z + 8)}`, angles: "0 0 0" });
  for (const [sx, sy] of [[x0 + W * 0.3, y0 + W * 0.3], [x0 + W * 0.7, y0 + W * 0.7]]) {
    doc.entity("info_zombie_spawn", { origin: `${r2(sx)} ${r2(sy)} ${r2(z + 4)}`, angles: "0 0 0" });
  }
  stats.maze = { x: x0, y: y0, size: N, cell };
  doc.entity("info_target", { targetname: "maze_entrance", origin: `${r2(gx + gate / 2)} ${r2(y0)} ${r2(z + 32)}` });
  doc.entity("info_target", { targetname: "maze_exit", origin: `${r2(gx + gate / 2)} ${r2(y0 + W)} ${r2(z + 32)}` });
}
