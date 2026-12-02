import { readFileSync } from "node:fs";
const t = readFileSync("tool/_yt_v1.html", "utf8");
const m = t.match(/"captionTracks":(\[.*?\])\s*,\s*"audioTracks"/s) || t.match(/"captionTracks":(\[.*?\])/s);
if (!m) { console.log("no captionTracks"); process.exit(0); }
try {
  const tracks = JSON.parse(m[1]);
  for (const tr of tracks) console.log(tr.languageCode, tr.name?.simpleText || tr.name?.runs?.[0]?.text, tr.baseUrl);
} catch (e) { console.log("parse err", e.message); console.log(m[1].slice(0, 800)); }
