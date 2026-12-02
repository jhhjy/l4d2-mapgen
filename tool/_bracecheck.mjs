import { readFileSync } from "node:fs";
const s = readFileSync("tool/coord2map.mjs", "utf8");
let depth = 0, line = 1, i = 0;
let state = "code";
const depths = [];
while (i < s.length) {
  const c = s[i], n = s[i + 1];
  if (c === "\n") { depths.push([line, depth]); line++; i++; continue; }
  if (state === "code") {
    if (c === "/" && n === "/") { state = "line"; i += 2; continue; }
    if (c === "/" && n === "*") { state = "block"; i += 2; continue; }
    if (c === '"') { state = "dq"; i++; continue; }
    if (c === "'") { state = "sq"; i++; continue; }
    if (c === "`") { state = "tpl"; i++; continue; }
    if (c === "{") depth++;
    else if (c === "}") depth--;
  } else if (state === "line") {
    if (c === "\n") state = "code";
  } else if (state === "block") {
    if (c === "*" && n === "/") { state = "code"; i += 2; continue; }
  } else if (state === "dq") {
    if (c === "\\") { i += 2; continue; }
    if (c === '"') state = "code";
  } else if (state === "sq") {
    if (c === "\\") { i += 2; continue; }
    if (c === "'") state = "code";
  } else if (state === "tpl") {
    if (c === "\\") { i += 2; continue; }
    if (c === "`") state = "code";
  }
  i++;
}
console.log("final depth", depth, "state", state, "lines", line);
for (const [ln, d] of depths.slice(-12)) console.log(ln, d);
