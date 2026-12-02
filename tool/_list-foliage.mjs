import { listVpk } from './lib/vpk.mjs';
const vpk = listVpk('D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk');
const names = vpk.files.filter(f => /props_foliage\/.*\.mdl$/i.test(f)).map(f => f.replace(/^models\//,''));
console.log(names.join('\n'));

