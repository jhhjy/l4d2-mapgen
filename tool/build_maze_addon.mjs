import fs from "node:fs";
import path from "node:path";

const st = "maps/_maze_stage";
fs.rmSync(st, { recursive: true, force: true });
fs.mkdirSync(path.join(st, "maps"), { recursive: true });
fs.mkdirSync(path.join(st, "missions"), { recursive: true });
fs.copyFileSync("maps/maze_alone.bsp", path.join(st, "maps", "maze_alone.bsp"));
if (fs.existsSync("maps/maze_alone.nav")) fs.copyFileSync("maps/maze_alone.nav", path.join(st, "maps", "maze_alone.nav"));

const addon = `"AddonInfo"
{
	"addonSteamAppID" "550"
	"addontitle" "Maze Alone"
	"addonversion" "1"
	"addonauthor" "coord2map"
	"addondescription" "Standalone maze map."
	"addonContent_Campaign" "1"
}
`;
const mission = `"mission"
{
	"Name"		"MazeAlone"
	"Version"	"1"
	"Author"	"coord2map"
	"DisplayTitle"	"Maze Alone"
	"Description"	"Find the exit."
	"modes"
	{
		"coop"
		{
			"1" { "Map" "maze_alone" "DisplayName" "1: Maze" }
		}
	}
}
`;
fs.writeFileSync(path.join(st, "addoninfo.txt"), addon, "utf8");
fs.writeFileSync(path.join(st, "missions", "maze_alone.txt"), mission, "utf8");
console.log("staged");

