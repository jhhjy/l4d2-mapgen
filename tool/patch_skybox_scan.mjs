import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
if (!s.includes("listSkyboxes")) {
  s = s.replace('import { decideWeather, nightLights } from "./lib/weather.mjs";',
    'import { decideWeather, nightLights } from "./lib/weather.mjs";\nimport { listSkyboxes } from "./lib/skyboxes.mjs";');
  s = s.replace('skyname: (() => { const _s = str(args.skyname, "sky_l4d_c1_1_hdr"); return /_hdr$/i.test(_s) ? _s : _s + "_hdr"; })(),', 'skyname: str(args.skyname, "auto"),');
}
if (!s.includes("自动选择天空盒")) {
  s = s.replace('  const doc = new VmfDoc({ skyname: opt.skyname });',
`  let _sky = opt.skyname;
  if (!_sky || _sky === "auto") {
    try {
      const _skyList = listSkyboxes(join(opt.game, "left4dead2"), join(opt.game, "left4dead2", "addons", "workshop"));
      if (_skyList.length) {
        _sky = _skyList[Math.floor(rng() * _skyList.length)];
        log(\`天空盒：自动选择 \${_sky}（共 \${_skyList.length} 个可用）\`);
      } else {
        _sky = "sky_l4d_c1_1_hdr";
      }
    } catch { _sky = "sky_l4d_c1_1_hdr"; }
  }
  if (!/_hdr$/i.test(_sky)) _sky += "_hdr";
  const doc = new VmfDoc({ skyname: _sky });`);
}
writeFileSync(p, s, "utf8");
console.log("skybox scanning patched");
