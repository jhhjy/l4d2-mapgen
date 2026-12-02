import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/lib/vscript.mjs";
let s = readFileSync(p, "utf8");
if (!s.includes("WeatherInit")) {
  s = s.replace("\tRandomizeHorde();", "\tRandomizeHorde();\n\tWeatherInit();");
  const weather = `
// ---- d) 天气状态机：无雨→小雨→中雨→大雨（长）→中雨→小雨→无雨 + 闪电
WEATHER_DUR <- [20.0, 15.0, 20.0, 60.0, 15.0, 10.0, 30.0];
WEATHER_DEN <- [0, 60, 140, 260, 140, 60, 0];
weather_idx <- 0;
weather_next <- 0.0;
lightning_next <- 0.0;

function WeatherApply(density)
{
	local e = null;
	while ((e = Entities.FindByClassname(e, "func_precipitation")) != null)
	{
		EntFireByHandle(e, "SetDensity", "" + density, 0, null, null);
	}
}

function WeatherInit()
{
	weather_idx = 0;
	weather_next = Time() + WEATHER_DUR[0];
	lightning_next = Time() + RandomFloat(4, 9);
	WeatherApply(0);
	printl("[weather] state machine started");
	AddThinkToEnt(self, "WeatherThink");
}

function WeatherThink()
{
	local now = Time();
	if (now >= weather_next)
	{
		weather_idx = (weather_idx + 1) % WEATHER_DUR.len();
		WeatherApply(WEATHER_DEN[weather_idx]);
		weather_next = now + WEATHER_DUR[weather_idx];
		if (weather_idx == 3) printl("[weather] heavy rain + lightning");
	}
	// 只有大雨阶段闪电
	if (weather_idx == 3 && now >= lightning_next)
	{
		lightning_next = now + RandomFloat(4, 12);
		EntFire("storm_flash", "TurnOn", "", 0, null, null);
		EntFire("storm_flash", "TurnOff", "", 0.10, null, null);
		EntFire("storm_thunder", "PlaySound", "", 0.15, null, null);
	}
	return 0.25;
}
`;
  s = s.replace("\n`;\n}", "\n" + weather + "`;\n}");
  writeFileSync(p, s, "utf8");
  console.log("weather vscript added");
} else console.log("exists");
