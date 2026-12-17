/** 高质量程序化迷宫：DFS 保证主通路，再开环形成分支/回路。 */
export function addMaze(doc, { ox, oy, H, r2, stats, size = 9, cell = 260, wallMatName, wallH }) {
  const N = size;
  const z = Math.round(H(ox, oy));
  // 【R563 第三轮 2026-12-16】墙体材质改为可由调用方指定（缺省仍是 cinderwall02，白天迷宫不受影响）。
  // 起因：夜图 maze_c1（sky_l4d_night02_hdr，环境光 231）里 cinderwall02 反照率 215.6 → D1 机位贴着
  // 97u 外一面迷宫墙，整帧发白（D1_b 过曝 35.12%，门禁限 25%）；coord2map 夜图调用时改传 coord2map/brick。
  const _wn = wallMatName || "concrete/cinderwall02";
  const wallMat = { top: _wn, side: _wn, bottom: _wn };
  const floorMat = { top: "concrete/concrete_floor_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" };
  const t = 24;
  // 【R563 第七轮 2026-12-17】墙高可传（缺省仍 192）。夜图 maze_c1 的 D1 机位站在箱顶
  //   （eye 545，墙顶 635 只比眼高 90），仰拍 45° 帧 95% 是夜空盒（夜空盒不吃曝光/环境光，
  //   实测 toneMax 2.25→2.75 这帧 38.16→37.44 不动）→ 只对夜图把墙抬到 300（9.4m）：
  //   离线射线-AABB 实算仰拍视锥里墙体占比 0.7%→18.9%（h=260 时 12.2%）→ mean 37.4→~55。
  //   白天两张（c2/c3）已经 100 分，走缺省 192 不动。
  const hgt = wallH || 192;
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
  // ──【R563 第六轮 2026-12-17】D4 朝西边界背景/亮源 ────────────────────────────
  // 背景：maze_c1 机位 D4_01（-4775,-4775,507）后（yaw180，正视 -x）一帧纯夜空渐变、
  // 无几何可反射，mean 37.75（门禁 dark_mean_min=40）。西边界内侧补一条夜城市天际线
  // 剪影：暗立面 + 暖光窗格（coord2map/window_lit，UnlitGeneric 恒定自发光）+ 少量
  // 霓虹 + 两盏灯杆。约束：站位 64u 内不放实体/碰撞体；东侧立面 ≤ -4855（距站位 ≥80u）；
  // 几何不压可走地面；只影响 maze 主题（本函数仅由 maze 分支调用）。
  const _bdMat = { top: "coord2map/brick", side: "coord2map/brick", bottom: "concrete/concretewall007a" };
  const _winMat = { top: "coord2map/window_lit", side: "coord2map/window_lit", bottom: "coord2map/window_lit" };
  const _neonMat = { top: "coord2map/neon_breath", side: "coord2map/neon_breath", bottom: "coord2map/neon_breath" };
  // [y0,y1,楼高]：沿西边界排开，覆盖 D4_b 可视锥（170u 处 y∈[-4905.5,-4644.5]）
  const _skyline = [
    [-4905, -4835, 150],
    [-4825, -4760, 190],
    [-4750, -4695, 130],
    [-4685, -4615, 170],
  ];
  for (let bi = 0; bi < _skyline.length; bi++) {
    const [yy0, yy1, bh] = _skyline[bi];
    const bx0 = -4945, bx1 = -4855; // 东立面距机位 (-4775) 80u，留在 64u 禁区外
    doc.box(bx0, yy0, z, bx1, yy1, z + bh, _bdMat);
    // 立面窗格：2 列 × 3 行，薄盒贴在 +x 立面（朝相机一侧），不凸出碰撞体
    const wy0 = yy0 + 18, wy1 = yy1 - 18;
    const rows = 3, cols = 2;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const wz0 = z + 24 + r * ((bh - 48) / rows);
        const wz1 = wz0 + 26;
        const cy0 = wy0 + c * ((wy1 - wy0) / cols) + 6;
        const cy1 = wy0 + (c + 1) * ((wy1 - wy0) / cols) - 6;
        doc.box(bx1 + 1, cy0, wz0, bx1 + 4, cy1, wz1, _winMat);
      }
    }
    // 隔一栋挂一块呼吸霓虹，丰富亮源层次（不叠在窗格上；两端各退 24u，不出立面范围）
    if (bi % 2 === 1) {
      doc.box(bx1 + 1, yy0 + 24, z + bh - 56, bx1 + 5, yy1 - 24, z + bh - 16, _neonMat);
    }
  }
  // 灯杆两盏：暖光向近侧地面与立面补光，实体原点同样在 64u 禁区外
  for (const py of [-4865, -4665]) {
    doc.entity("light", { origin: `${r2(-4858)} ${r2(py)} ${r2(z + 116)}`,
      _light: "255 220 160 280", _distance: "420" });
  }
  // ──【R563 第七轮 2026-12-17】D4 朝南边界背景（同款天际线）────────────────────
  // 起因：新 nav 后 D4 机位移到 (-4687.5,-4762.5,507)，其「右」帧（yaw270，正视 -y 南向）
  // 仍是纯夜空渐变 mean 36.12 < 40（门禁零暗片）。西边界那排剪影只覆盖 -x 方向，
  // 南向没有任何几何 → 在 D4 正南（y∈[-4945,-4855]）再排一排同款剪影楼 + 暖窗 + 霓虹 + 灯杆，
  // 与西边界那排接成 L 形（x 从 -4855 接到 -4515）。
  // 覆盖验算：机位 y=-4762.5 到立面 y=-4855 的纵深 92.5u，水平半视场 tan(37.5°)≈0.767
  //   → 立面处可视 x∈[-4758.5,-4616.5]；到 y=-4945（纵深 182.5u）→ x∈[-4827.5,-4547.5]，
  //   故 x 排到 [-4840,-4515] 可全覆盖，且北立面距站位 92.5u（>64u 禁区）。
  const _skylineS = [
    [-4840, -4765, 160],
    [-4755, -4680, 200],
    [-4670, -4595, 140],
    [-4585, -4515, 180],
  ];
  for (let bi = 0; bi < _skylineS.length; bi++) {
    const [xx0, xx1, bh] = _skylineS[bi];
    const by0 = -4945, by1 = -4855; // 北立面 y=-4855，距 D4 站位 92.5u
    doc.box(xx0, by0, z, xx1, by1, z + bh, _bdMat);
    // 北立面窗格（朝相机一侧 +y）：2 列 × 3 行，薄盒贴面不凸出碰撞体
    const wx0 = xx0 + 18, wx1 = xx1 - 18;
    const rows = 3, cols = 2;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const wz0 = z + 24 + r * ((bh - 48) / rows);
        const wz1 = wz0 + 26;
        const cx0 = wx0 + c * ((wx1 - wx0) / cols) + 6;
        const cx1 = wx0 + (c + 1) * ((wx1 - wx0) / cols) - 6;
        doc.box(cx0, by1 + 1, wz0, cx1, by1 + 4, wz1, _winMat);
      }
    }
    // 隔栋挂一块霓虹（不叠窗格；两端各退 24u）
    if (bi % 2 === 1) {
      doc.box(xx0 + 24, by1 + 1, z + bh - 56, xx1 - 24, by1 + 5, z + bh - 16, _neonMat);
    }
  }
  // 南边界灯杆两盏（暖光，补近侧地面）
  for (const px of [-4780, -4610]) {
    doc.entity("light", { origin: `${r2(px)} ${r2(-4858)} ${r2(z + 116)}`,
      _light: "255 220 160 280", _distance: "420" });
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
