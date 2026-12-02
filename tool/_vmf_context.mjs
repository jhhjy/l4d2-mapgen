import { readFileSync } from "node:fs";
const t = readFileSync("reports/c1m1_hotel.vmf", "utf8");
const i = t.indexOf('"classname" "func_elevator"');
console.log(t.slice(Math.max(0, i - 1500), i + 800));
