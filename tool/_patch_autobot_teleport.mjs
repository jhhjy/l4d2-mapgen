import { readFileSync, writeFileSync } from "node:fs";
const p = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/sourcemod/scripting/autobot.sp";
let s = readFileSync(p, "utf8");
s = s.replace(
  'SetEntPropVector(c,Prop_Data,"m_vecVelocity",vel);',
  'float np[3]; np[0]=p[0]+dir[0]*48.0; np[1]=p[1]+dir[1]*48.0; np[2]=target[2]; TeleportEntity(c,np,NULL_VECTOR,NULL_VECTOR);'
);
writeFileSync(p, s, "utf8");
console.log("teleport patched");
