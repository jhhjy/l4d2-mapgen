import { listVpk } from './lib/vpk.mjs';
const vpk = listVpk('D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk');
const names = vpk.files.filter(f => /\.vmt$/i.test(f) && /snow|ice|frost/i.test(f)).map(f => f.replace(/^materials\//,''));
console.log(names.slice(0,25).join('\n'));
console.log('total', names.length);
