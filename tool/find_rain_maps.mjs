import { readdirSync } from "node:fs";
import { join } from "node:path";
import { listVpk, extractFile } from "./lib/vpk.mjs";

const wd = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/workshop";
for (const f of readdirSync(wd)) {
  if (!/\.vpk$/i.test(f)) continue;
  const p = join(wd, f);
  let files;
  try { files = listVpk(p).files; } catch { continue; }
  const bsp = files.find((x) => /^maps\/.*\.bsp$/i.test(x));
  if (!bsp) continue;
  let data;
  try { data = extractFile(p, bsp).data; } catch { continue; }
  if (data.length < 20 || data.readUInt32LE(0) !== 0x50534256) continue; // VBSP
  const l = 12;
  const ofs = data.readUInt32LE(l), len = data.readUInt32LE(l + 4);
  const text = data.subarray(ofs, ofs + len).toString("latin1");
  if (!/rain|storm|precip|weather|lightning/i.test(text)) continue;
  const hits = [...text.matchAll(/"[^"]*"(?: "[^"]*")?/g)];
  const ents = text.split("}\n{").filter((b) => /rain|storm|precip|weather|lightning/i.test(b));
  console.log("=== ", f, bsp, "entities", len);
  for (const b of ents.slice(0, 4)) console.log(b.slice(0, 500).replace(/\s+/g, " "), "\n---");
}

