import { readFileSync, writeFileSync } from "node:fs";
const p = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/sourcemod/scripting/autobot.sp";
let s = readFileSync(p, "utf8");
if (!s.includes("Handle g_tick")) {
  s = s.replace("int g_wait=0;", "int g_wait=0; Handle g_tick=null;");
  s = s.replace('public void OnMapStart() {', 'public void OnMapStart() {\n  if (g_tick != null) { KillTimer(g_tick); g_tick = null; }');
  s = s.replace('CreateTimer(0.5, Tick, _, TIMER_REPEAT);', 'g_tick = CreateTimer(0.5, Tick, _, TIMER_REPEAT);');
  s = s.replace('return Plugin_Stop;\n}\npublic Action Tick', 'return Plugin_Stop;\n}\npublic void OnMapEnd() { if (g_tick != null) { KillTimer(g_tick); g_tick = null; } }\npublic Action Tick');
}
writeFileSync(p, s, "utf8");
console.log("timer patched");
