import fs from "fs";
import path from "path";

const root = "C:/Users/<user>/Documents/agent-workspace/default-workspace";
const src = path.join(root, "maps/_maze_stage/maze_alone_install.vpk");
const game = process.env.L4D2_GAME || "D:/SteamLibrary/steamapps/common/Left 4 Dead 2";
const addons = path.join(game, "left4dead2/addons");
const dest = path.join(addons, "maze_alone.vpk");
const alt = path.join(addons, "zzz_maze_alone.vpk");

if (!fs.existsSync(src)) {
  console.error("missing staged vpk: " + src);
  process.exit(2);
}

try {
  fs.copyFileSync(src, dest);
  try { fs.unlinkSync(alt); } catch {}
  console.log("installed " + dest + " (" + fs.statSync(dest).size + " bytes)");
  process.exit(0);
} catch (e) {
  console.log("normal install failed: " + e.message);
  try {
    fs.copyFileSync(src, alt);
    try { fs.unlinkSync(dest); } catch {}
    console.log("installed fallback " + alt + " (" + fs.statSync(alt).size + " bytes)");
    process.exit(0);
  } catch (e2) {
    console.error("fallback install failed: " + e2.message);
    process.exit(3);
  }
}



