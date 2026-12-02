const fs = require("fs");
let n = 0;

// 1) 门洞高 152 → 176（规格要求 128×176）
let p = "tool/lib/level-spec.mjs";
let s = fs.readFileSync(p, "utf8");
s = s.replace("doorHeight: 152,          // 门洞高（官图 152）", "doorHeight: 176,          // 门洞高（规格 128×176）");
fs.writeFileSync(p, s);

// 2) 合成楼门高同步
p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a.slice(0, 50)); };
rep('const t = 24, doorW = 128, doorH = 152;', 'const t = 24, doorW = 128, doorH = 176;');

// 3) 补给实体：武器 5 / 弹药 3 / 药瓶 2 + 两处 trigger_once
if (!t.includes("规格实体")) {
  const anchor = "    // 物资密度对齐官图";
  const block = `    // —— 规格实体：weapon×5 / ammo×3 / pill×2 / trigger_once×2 ——
    {
      const pick = (arr, k) => arr[Math.floor(k * arr.length) % arr.length] || arr[0];
      const spots = [];
      for (let i = 1; i < rp.length; i++) {
        const [ax, ay] = rp[i - 1], [bx2, by2] = rp[i];
        spots.push([ax + (bx2 - ax) * 0.35, ay + (by2 - ay) * 0.35]);
        spots.push([ax + (bx2 - ax) * 0.7, ay + (by2 - ay) * 0.7]);
      }
      if (!spots.length) spots.push([cx, cy]);
      const put = (cls, pt, ang) => {
        if (!inRegion(pt)) return;
        doc.entity(cls, { origin: \`\${r2(pt[0])} \${r2(pt[1])} \${r2(H(pt[0], pt[1]) + 16)}\`, angles: \`0 \${ang} 0\` });
      };
      for (let i = 0; i < 5; i++) put("weapon_rifle_spawn", pick(spots, i * 0.37 + 0.1), rng() * 360);
      for (let i = 0; i < 3; i++) put("weapon_ammo_spawn", pick(spots, i * 0.51 + 0.3), rng() * 360);
      for (let i = 0; i < 2; i++) put("weapon_pain_pills_spawn", pick(spots, i * 0.63 + 0.2), rng() * 360);
      // 街道中段 + 首栋楼门厅各一个恐慌事件挂载点
      if (spots.length > 1) put("trigger_once", spots[Math.floor(spots.length / 2)], 0);
      put("trigger_once", startRoomCenter || start, 0);
      stats.specEntities = 12;
    }

${anchor}`;
  t = t.replace(anchor, block);
  n++;
}

fs.writeFileSync(p, t);
console.log("patched:", n);
