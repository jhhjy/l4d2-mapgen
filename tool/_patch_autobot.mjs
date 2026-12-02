import { readFileSync, writeFileSync } from "node:fs";
const p = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/sourcemod/scripting/autobot.sp";
let s = readFileSync(p, "utf8");
s = s.replace(
  'LogMessage("autobot found player %d", c);',
  'LogMessage("autobot found player %d", c);\n  ServerCommand("unpause");\n  for (int i=1;i<=MaxClients;i++) if (IsClientInGame(i)) ClientCommand(i, "unpause");\n  LogMessage("autobot unpause sent");'
);
writeFileSync(p, s, "utf8");
console.log("patched");
