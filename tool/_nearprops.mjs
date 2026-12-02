import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const sm = t.match(/"classname" "info_player_start"[\s\S]*?"origin" "([^"]+)"/);
console.log("spawn", sm?.[1]);
const out = [];
for (const m of t.matchAll(/entity\s*\{([\s\S]*?)\n\}/g)) {
  const b = m[1];
  if (!/prop_static|prop_dynamic/.test(b)) continue;
  const o = b.match(/"origin" "([^"]+)"/);
  const md = b.match(/"model" "([^"]+)"/);
  if (o && md) out.push({ o: o[1], m: md[1] });
}
console.log(out.slice(0, 20));
