import fs from "node:fs";
import path from "node:path";
import { listVpk, extractFile } from "./lib/vpk.mjs";

const base = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons";
let src = path.join(base, "chengdu_final.vpk");
if (!fs.existsSync(src)) src = path.join(base, "chengdu_campaign.vpk");
if (!fs.existsSync(src)) src = path.join(base, "_old_builds", "chengdu_final.vpk");
const stage = "maps/_campaign_stage";
fs.rmSync(stage, { recursive: true, force: true });
for (const f of listVpk(src).files) {
  const r = extractFile(src, f);
  const out = path.join(stage, f);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, r.data);
}
fs.rmSync(path.join(stage, "maps"), { recursive: true, force: true });
fs.mkdirSync(path.join(stage, "maps"), { recursive: true });
for (const n of ["chengdu_p1", "chengdu_p2", "chengdu_p3"]) {
  fs.copyFileSync(`maps/${n}.bsp`, path.join(stage, "maps", `${n}.bsp`));
}
fs.rmSync(path.join(stage, "missions"), { recursive: true, force: true });
fs.mkdirSync(path.join(stage, "missions"), { recursive: true });
const mission = `"mission"
{
	"Name"		"ChengduCampaign"
	"Version"	"1"
	"Author"	"coord2map"
	"DisplayTitle"	"Chengdu: Three Districts"
	"Description"	"Three connected city districts."
	"Image"		"maps/chengdu_final"
	"modes"
	{
		"coop"
		{
			"1" { "Map" "chengdu_p1" "DisplayName" "1: Old Town" "Image" "maps/chengdu_final" }
			"2" { "Map" "chengdu_p2" "DisplayName" "2: Downtown" "Image" "maps/chengdu_final" }
			"3" { "Map" "chengdu_p3" "DisplayName" "3: East District" "Image" "maps/chengdu_final" }
		}
	}
}
`;
fs.writeFileSync(path.join(stage, "missions", "chengdu_campaign.txt"), mission, "utf8");
const addon = `"AddonInfo"
{
	"addonSteamAppID" "550"
	"addontitle" "Chengdu: Three Districts"
	"addonversion" "1"
	"addonauthor" "coord2map"
	"addondescription" "Three connected city districts."
	"addonContent_Campaign" "1"
	"addonconfig" "1"
}
`;
fs.writeFileSync(path.join(stage, "addoninfo.txt"), addon, "utf8");
console.log("staged", stage);
