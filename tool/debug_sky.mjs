import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
if (!s.includes("[skyfinal]")) {
  s = s.replace("  const doc = new VmfDoc({ skyname: _sky });", '  console.log("[skyfinal] " + _sky);\n  const doc = new VmfDoc({ skyname: _sky });');
  writeFileSync(p, s, "utf8");
  console.log("debug log added");
}
