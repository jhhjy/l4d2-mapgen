import { existsSync, mkdirSync, copyFileSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

/** 雨 + 雷电 + VScript 阶段天气（VScript 已验证能改 renderamt） */
export function addStorm3d(doc, { x0, y0, x1, y1, topZ, gameDir, mapDir }) {
  const instSrc = join(gameDir, "sdk_content", "mapsrc", "instance");
  const instDst = join(mapDir, "instance");
  if (existsSync(instSrc)) {
    mkdirSync(instDst, { recursive: true });
    for (const f of ["c4m4_storm_logic.vmf", "c4m4_environment_ents.vmf", "c4_storm_logic.vmf", "fx_lightning_strike.vmf"]) {
      const s = join(instSrc, f);
      if (existsSync(s)) copyFileSync(s, join(instDst, f));
    }
    try {
      const envPath = join(instDst, "c4m4_environment_ents.vmf");
      if (existsSync(envPath)) {
        const txt = readFileSync(envPath, "utf8");
        const parts = txt.split(/(?=entity\r?\n\{)/);
        writeFileSync(envPath, parts.filter((p) => !/"classname"\s+"light_environment"/.test(p)).join(""), "utf8");
      }
    } catch {}
  }
  doc.entity("func_instance", { file: "instance/c4m4_storm_logic.vmf", origin: "0 0 0", angles: "0 0 0", fixup_style: "0" });
  doc.entity("func_instance", { file: "instance/c4m4_environment_ents.vmf", origin: "0 0 0", angles: "0 0 0", fixup_style: "0" });

  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const rainTop = Math.max(2048, topZ);

  // 单个雨体积，VScript 改 renderamt 做阶段
  doc.brushEntity("func_precipitation", { targetname: "rain", preciptype: "6", rendercolor: "47 47 47", renderamt: "0", minSpeed: "25", maxSpeed: "35" }, [x0, y0, 48, x1, y1, rainTop], "TOOLS/TOOLSTRIGGER");

  // 雷电
  doc.entity("light", { targetname: "storm_flash_far", origin: `${cx + 7000} ${cy + 4000} ${topZ - 128}`, _light: "255 255 255 5000", _distance: "30000", spawnflags: "1" });
  doc.entity("light", { targetname: "storm_flash_mid", origin: `${cx + 3000} ${cy + 1500} ${topZ - 256}`, _light: "255 255 255 5500", _distance: "24000", spawnflags: "1" });
  doc.entity("light", { targetname: "storm_flash_near", origin: `${cx} ${cy} ${topZ - 384}`, _light: "255 255 255 6000", _distance: "20000", spawnflags: "1" });
  doc.entity("ambient_generic", { targetname: "storm_thunder_far", message: "ambient/ambience/rainscapes/thunder_distant01.wav", health: "10", radius: "14000", spawnflags: "1" });
  doc.entity("ambient_generic", { targetname: "storm_thunder_mid", message: "ambient/weather/thunderstorm/thunder_1.wav", health: "10", radius: "12000", spawnflags: "1" });
  doc.entity("ambient_generic", { targetname: "storm_thunder_near", message: "ambient/ambience/rainscapes/thunder_close01.wav", health: "10", radius: "10000", spawnflags: "1" });
  doc.entity("logic_timer", { targetname: "storm_timer", RefireTime: "7", StartDisabled: "1" }, [
    ["OnTimer", "storm_flash_far", "TurnOn", "", "0", "-1"],
    ["OnTimer", "storm_flash_far", "TurnOff", "", "0.12", "-1"],
    ["OnTimer", "storm_thunder_far", "PlaySound", "", "0.20", "-1"],
    ["OnTimer", "storm_flash_mid", "TurnOn", "", "0.30", "-1"],
    ["OnTimer", "storm_flash_mid", "TurnOff", "", "0.45", "-1"],
    ["OnTimer", "storm_thunder_mid", "PlaySound", "", "1.50", "-1"],
    ["OnTimer", "storm_flash_near", "TurnOn", "", "0.65", "-1"],
    ["OnTimer", "storm_flash_near", "TurnOff", "", "0.85", "-1"],
    ["OnTimer", "storm_thunder_near", "PlaySound", "", "3.00", "-1"],
  ]);

  // VScript 天气阶段控制
  doc.entity("logic_script", { targetname: "weather_script", vscripts: "coord2map_weather" });
}

