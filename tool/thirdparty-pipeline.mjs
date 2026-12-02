import { readFileSync, writeFileSync, mkdirSync, readdirSync } from "node:fs";
import { join, basename } from "node:path";
import { execFileSync } from "node:child_process";
import { listVpk, extractFile } from "./lib/vpk.mjs";
const vpk = process.argv[2], name = process.argv[3];
if (!vpk || !name) throw new Error("usage: node thirdparty-pipeline.mjs <vpk> <name>");
const base = `reports/thirdparty/${name}`;
const bspDir = join(base, "bsp"), vmfDir = join(base, "vmf");
mkdirSync(bspDir, { recursive: true }); mkdirSync(vmfDir, { recursive: true });
const java = "tool/_bspsrc-win/bin/java.exe", jar = "tool/_bspsrc/bspsrc.jar";
for (const f of listVpk(vpk).files.filter((x) => /^maps\/.*\.bsp$/i.test(x))) {
  const bn = basename(f), bspPath = join(bspDir, bn);
  const r = extractFile(vpk, f);
  writeFileSync(bspPath, r.data);
  const vmfPath = join(vmfDir, bn.replace(/\.bsp$/i, ".vmf"));
  try {
    execFileSync(java, ["-jar", jar, "-o", vmfPath, bspPath], { stdio: "ignore" });
    console.log("OK", bn, r.data.length);
  } catch (e) { console.log("FAIL", bn, e.message); }
}
