import { readFileSync } from "node:fs";
const t = readFileSync("tool/_yt_pl.html", "utf8");
const titles = [...t.matchAll(/"title":\{"runs":\[\{"text":"(.*?)"\}\]/g)].map(m => m[1]);
const ids = [...t.matchAll(/"videoId":"([A-Za-z0-9_-]{11})"/g)].map(m => m[1]);
console.log("TITLES:");
console.log([...new Set(titles)].slice(0, 40).join("\n"));
console.log("IDS:", [...new Set(ids)].slice(0, 35).join(","));
