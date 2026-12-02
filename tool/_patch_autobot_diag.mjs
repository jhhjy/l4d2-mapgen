import { readFileSync, writeFileSync } from "node:fs";
const p = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/sourcemod/scripting/autobot.sp";
let s = readFileSync(p, "utf8");
if (!s.includes("DIAG sv_pausable")) {
  s = s.replace(
    'public Action Timer_Start(Handle t) {',
    'public Action Timer_Start(Handle t) {\n  ConVar pc = FindConVar("sv_pausable");\n  if (pc != null) LogMessage("DIAG sv_pausable=%d", GetConVarInt(pc));\n  ConVar ht = FindConVar("host_timescale");\n  if (ht != null) LogMessage("DIAG host_timescale=%.2f", GetConVarFloat(ht));\n  ServerCommand("status");'
  );
}
writeFileSync(p, s, "utf8");
console.log("patched diag");
