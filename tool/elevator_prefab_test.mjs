import { readFileSync, writeFileSync } from "node:fs";
let e = readFileSync("tool/prefabs/elevator_diescraper_cabin.txt", "utf8");
const ox = 10668, oy = 7580, oz = 328;
e = e.replace(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g, (m, a, b, c) => `(${(+a - ox).toFixed(2)} ${(+b - oy).toFixed(2)} ${(+c - oz).toFixed(2)})`);
e = e.replace(/"origin"\s+"[^"]*"/, '"origin" "0 0 16"');
e = e.replace(/"top"\s+"[^"]*"/, '"top" "0 0 160"');
e = e.replace(/"bottom"\s+"[^"]*"/, '"bottom" "0 0 16"');
e = e.replace(/apartment_elevator/g, "test_elevator");
const world = `versioninfo
{
	"editorversion" "400"
	"editorbuild" "8860"
	"mapversion" "1"
	"formatversion" "100"
	"prefab" "0"
}
visgroups
{
}
viewsettings
{
	"bSnapToGrid" "1"
	"bShowGrid" "1"
	"bShowLogicalGrid" "0"
	"nGridSpacing" "64"
	"bShow3DGrid" "0"
}
world
{
	"id" "1"
	"classname" "worldspawn"
	"skyname" "sky_l4d_c1_1_hdr"
	solid
	{
		"id" "900"
		side
		{
			"id" "901"
			"plane" "(-512 -512 0) (512 -512 0) (512 512 0)"
			"material" "concrete/concrete_floor_01"
			"uaxis" "[1 0 0 0] 0.25"
			"vaxis" "[0 1 0 0] 0.25"
			"rotation" "0"
			"lightmapscale" "16"
			"smoothing_groups" "0"
		}
		side
		{
			"id" "902"
			"plane" "(-512 -512 -16) (512 -512 -16) (512 -512 0)"
			"material" "concrete/cinderwall02"
			"uaxis" "[1 0 0 0] 0.25"
			"vaxis" "[0 0 1 0] 0.25"
			"rotation" "0"
			"lightmapscale" "16"
			"smoothing_groups" "0"
		}
		side
		{
			"id" "903"
			"plane" "(-512 512 -16) (512 512 -16) (512 512 0)"
			"material" "concrete/cinderwall02"
			"uaxis" "[1 0 0 0] 0.25"
			"vaxis" "[0 0 1 0] 0.25"
			"rotation" "0"
			"lightmapscale" "16"
			"smoothing_groups" "0"
		}
	}
}
`;
const extra = `entity
{
	"id" "910"
	"classname" "info_player_start"
	"origin" "0 -300 48"
	"angles" "0 0 0"
}
entity
{
	"id" "911"
	"classname" "light"
	"origin" "0 0 240"
	"_light" "255 240 210 220"
	"_distance" "640"
	"_quadratic" "1"
}
entity
{
	"id" "912"
	"classname" "info_director"
	"targetname" "director"
	"origin" "0 0 64"
}
`;
writeFileSync("maps/elevator_prefab_test.vmf", world + e + "\n" + extra, "utf8");
console.log("bytes", (world + e + extra).length);
