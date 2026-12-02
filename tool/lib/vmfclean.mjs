/** 删除 VMF 中退化为零厚度的 solid（vbsp 会报 FloatPlane: bad normal） */
export function removeDegenerateSolids(text) {
  let out = "";
  let i = 0;
  while (i < text.length) {
    const m = /(^|\n)([ \t]*)solid\s*\{/g;
    m.lastIndex = i;
    const hit = m.exec(text);
    if (!hit) { out += text.slice(i); break; }
    const start = hit.index + hit[1].length;
    out += text.slice(i, start);
    let j = m.lastIndex, depth = 1;
    while (j < text.length && depth > 0) {
      if (text[j] === "{") depth++;
      else if (text[j] === "}") depth--;
      j++;
    }
    const block = text.slice(start, j);
    const planes = [...block.matchAll(/"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"/g)];
    let degenerate = false;
    if (planes.length) {
      const xs = planes.map((p) => Number(p[1]));
      const ys = planes.map((p) => Number(p[2]));
      const zs = planes.map((p) => Number(p[3]));
      if (Math.max(...xs) - Math.min(...xs) < 0.01) degenerate = true;
      if (Math.max(...ys) - Math.min(...ys) < 0.01) degenerate = true;
      if (Math.max(...zs) - Math.min(...zs) < 0.01) degenerate = true;
    }
    if (!degenerate) out += block;
    i = j;
  }
  return out;
}

/** 删除落在 z<50 的假地铁道具（它们会漏出地图，导致 leaked） */
/** 删除异常巨型墙体 solid（会撑爆 worldspawn 包围盒，导致 Map coordinate extents 错误） */
export function removeHugeSlabs(text) {
  let out = "";
  let i = 0;
  while (i < text.length) {
    const m = /(^|\n)([ \t]*)solid\s*\{/g;
    m.lastIndex = i;
    const hit = m.exec(text);
    if (!hit) { out += text.slice(i); break; }
    const start = hit.index + hit[1].length;
    out += text.slice(i, start);
    let j = m.lastIndex, depth = 1;
    while (j < text.length && depth > 0) {
      if (text[j] === "{") depth++;
      else if (text[j] === "}") depth--;
      j++;
    }
    const block = text.slice(start, j);
    const planes = [...block.matchAll(/"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"/g)];
    let huge = false;
    if (planes.length && /concrete\/cinderwall02|concrete\/concretewall007a/.test(block)) {
      const xs = planes.flatMap((p) => [Number(p[1]), Number(p[4]), Number(p[7])]);
      const ys = planes.flatMap((p) => [Number(p[2]), Number(p[5]), Number(p[8])]);
      const zs = planes.flatMap((p) => [Number(p[3]), Number(p[6]), Number(p[9])]);
      const sx = Math.max(...xs) - Math.min(...xs);
      const sy = Math.max(...ys) - Math.min(...ys);
      const sz = Math.max(...zs) - Math.min(...zs);
      if (Math.max(sx, sy) > 3000 && sz > 1000) huge = true;
    }
    if (!huge) out += block;
    i = j;
  }
  return out;
}

/** 把 areaportal 的 portalnumber 重排成 1..N，避免 portalnum > numareaportals */
export function renumberAreaportals(text) {
  let n = 0;
  return text.replace(/("portalnumber"\s+")[^"]*(")/g, (_m, a, b) => a + "1" + b);
}

/** 删除所有 func_areaportal 实体及其 brush，规避 portalnum > numareaportals */
export function removeAreaportals(text) {
  const ids = new Set();
  const keep = [];
  let i = 0;
  const re = /(^|\n)([ \t]*)entity\s*\{/g;
  while (i < text.length) {
    re.lastIndex = i;
    const hit = re.exec(text);
    if (!hit) { keep.push(text.slice(i)); break; }
    const start = hit.index + hit[1].length;
    keep.push(text.slice(i, start));
    let j = re.lastIndex, depth = 1;
    while (j < text.length && depth > 0) {
      if (text[j] === "{") depth++;
      else if (text[j] === "}") depth--;
      j++;
    }
    const block = text.slice(start, j);
    if (/"classname"\s+"func_areaportal"/.test(block)) {
      const m = block.match(/"model"\s+"\*(\d+)"/);
      if (m) ids.add(m[1]);
    } else {
      keep.push(block);
    }
    i = j;
  }
  text = keep.join("");
  if (!ids.size) return text;
  const out = [];
  i = 0;
  const sre = /(^|\n)([ \t]*)solid\s*\{/g;
  while (i < text.length) {
    sre.lastIndex = i;
    const hit = sre.exec(text);
    if (!hit) { out.push(text.slice(i)); break; }
    const start = hit.index + hit[1].length;
    out.push(text.slice(i, start));
    let j = sre.lastIndex, depth = 1;
    while (j < text.length && depth > 0) {
      if (text[j] === "{") depth++;
      else if (text[j] === "}") depth--;
      j++;
    }
    const block = text.slice(start, j);
    const m = block.match(/"id"\s+"(\d+)"/);
    if (!m || !ids.has(m[1])) out.push(block);
    i = j;
  }
  return out.join("");
}

export function removeLeakedSubwayProps(text, opts = {}) {
  // 【R316 修 LEAK】subway_upgrade.mjs 会在地铁站（zf <= -100）里额外撒 point light：
  //   售票区 "255 240 210"、商店 "255 240 210"、隧道口 "255 120 90"。
  // 这些光源的 origin 在 z = -240 ~ -816，而同一模块撒的实体道具早已被下面的规则删掉，
  // 结果「站厅道具没了、灯还留在空心地下空间里」——vbsp 从这个孤立点往任何方向都能追到虚空，
  // 直接判 **** leaked ****（实测 city 样板报 Entity light (2034 -388 -816) leaked!），
  // 一旦泄漏 vbsp 就不写 .prt → vvis 整段跳过 → 全图 lightofs 全 0，游戏里等于没有 lightmap。
  // 这正是 R306 审计「7 张成品 BSP lightofs 全为 0」的那条根因。
  // 处理方式与既有的地下道具清扫保持一致：把落在 z<0 的地下光源/目标点一并删掉。
  // 地铁（--metro）图的地下空间是主玩法，不加这一刀，所以由调用方传 dropUndergroundLights。
  const dropLights = opts.dropUndergroundLights !== false;
  return text.replace(/entity\s*\{[^{}]*\}/g, (block) => {
    // 地下光源 / 地下 info_target（subway_vent_*）：z < 0 一律删除
    if (dropLights && /"classname"\s+"(light|light_spot|info_target)"/.test(block)) {
      const mo = block.match(/"origin"\s+"[-\d.]+ [-\d.]+ ([-\d.]+)"/);
      if (mo && Number(mo[1]) < 0) return "";
      return block;
    }
    if (!/"classname"\s+"prop_dynamic"/.test(block)) return block;
    if (!/park_meter|trainstation_bench001|vending_machine/.test(block)) return block;
    const m = block.match(/"origin"\s+"[-\d.]+ [-\d.]+ ([-\d.]+)"/);
    if (m && Number(m[1]) < 50) return "";
    return block;
  });
}


