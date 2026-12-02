// coord2map 随机天气：开局阶段随机、时长随机、每次雷击数量随机
phases <- [
    { name = "clear", den = 0,   min = 12, max = 30, storm = false },
    { name = "light", den = 30,  min = 15, max = 40, storm = false },
    { name = "mid",   den = 65,  min = 20, max = 45, storm = false },
    { name = "heavy", den = 100, min = 45, max = 90, storm = true  }
];

phaseIndex <- RandomInt(0, phases.len() - 1);
phaseEnd <- 0.0;
nextStrike <- 0.0;

function ApplyPhase() {
    local p = phases[phaseIndex % phases.len()];
    EntFire("rain", "AddOutput", "renderamt " + p.den, 0, null);
    EntFire("storm_timer", "Disable", "", 0, null);
    local dur = p.min + RandomInt(0, p.max - p.min);
    phaseEnd = Time() + dur;
    nextStrike = Time();
    printl("[coord2map weather] " + p.name + " renderamt=" + p.den + " dur=" + dur);
}

function Strike() {
    local n = RandomInt(1, 3); // 每次 1~3 组雷
    printl("[coord2map storm] strike n=" + n);
    for (local i = 0; i < n; i++) {
        local d = i * 0.9;
        EntFire("storm_flash_far", "TurnOn", "", d, null);
        EntFire("storm_flash_far", "TurnOff", "", d + 0.12, null);
        EntFire("storm_thunder_far", "PlaySound", "", d + 0.10, null);
        EntFire("storm_flash_mid", "TurnOn", "", d + 0.35, null);
        EntFire("storm_flash_mid", "TurnOff", "", d + 0.50, null);
        EntFire("storm_thunder_mid", "PlaySound", "", d + 0.45, null);
        EntFire("storm_flash_near", "TurnOn", "", d + 0.70, null);
        EntFire("storm_flash_near", "TurnOff", "", d + 0.90, null);
        EntFire("storm_thunder_near", "PlaySound", "", d + 0.82, null);
    }
}

function WeatherThink() {
    if (Time() >= phaseEnd) {
        phaseIndex++;
        ApplyPhase();
    }
    local p = phases[phaseIndex % phases.len()];
    if (p.storm && Time() >= nextStrike) {
        Strike();
        nextStrike = Time() + RandomFloat(5.0, 12.0);
    }
    return 0.5;
}

function OnPostSpawn() {
    ApplyPhase();
    AddThinkToEnt(self, "WeatherThink");
}

