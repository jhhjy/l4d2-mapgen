import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
const t = readFileSync("reports/c1m1_hotel.vmf", "utf8");
const lines = t.split(/\r?\n/);
let d = 0, s = -1;
for (let i = 0; i < lines.length; i++) {
  for (const ch of lines[i]) {
    if (ch === "{") { if (d === 0) s = i; d++; }
    else if (ch === "}") {
      d--;
      if (d === 0 && s >= 0) {
        const block = lines.slice(s, i + 1);
        if (block.join("\n").includes('"classname" "func_elevator"')) {
          mkdirSync("tool/prefabs", { recursive: true });
          writeFileSync("tool/prefabs/elevator_c1m1.txt", block.join("\n") + "\n", "utf8");
          console.log("prefab lines", block.length);
        }
        s = -1;
      }
    }
  }
}
