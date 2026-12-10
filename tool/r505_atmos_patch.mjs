// R505 · 氛围补丁器（只动实体，不动几何）
// 目的：给现役地图补 env_fog_controller 等"大气"实体。为什么单独写一个工具：
//   1) 这些实体和 gen_*.mjs 的生成逻辑无关，直接改 VMF 比回头改生成器风险小；
//   2) 只加实体、不加 brush，几何 lump 不变，NAV 可以直接复用（R504 已实测实体改动只差 bspSize 一个字节）；
//   3) 幂等：已有 env_fog_controller 时改写键值，不重复插入。
//
// 用法：
//   node tool/r505_atmos_patch.mjs --vmf <VMF路径>[,<VMF路径>...] --preset maze_night [--dry]
// 退出码：0 = 全部处理成功；1 = 参数/文件错误

import { readFileSync, writeFileSync, copyFileSync, existsSync, mkdirSync } from 'node:fs';
import path from 'node:path';

// ---------- 预设表 ----------
// 夜迷宫：冷蓝雾，宁可薄一点也不能把远景糊死（这几张图边长约 1.2 万单位）
const PRESETS = {
    maze_night: {
        fogcolor: '60 75 105',
        fogcolor2: '48 58 84',
        fogdir: '1 0 0',
        fogstart: '300',
        fogend: '9000',
        fogmaxdensity: '0.75',
        farz: '12000'
    }
};

const argv = process.argv.slice(2);
let vmfs = [];
let presetName = '';
let dry = false;
for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--vmf') vmfs = argv[++i].split(',').map(s => s.trim()).filter(Boolean);
    else if (a === '--preset') presetName = argv[++i];
    else if (a === '--dry') dry = true;
    else { console.error(`未知参数：${a}`); process.exit(1); }
}
if (vmfs.length === 0 || !presetName) { console.error('用法：--vmf <路径> --preset <名字>'); process.exit(1); }
const preset = PRESETS[presetName];
if (!preset) { console.error(`没有这个预设：${presetName}`); process.exit(1); }

const BAK = 'D:\\L4D2_Work\\_bak_r505';
if (!existsSync(BAK)) mkdirSync(BAK, { recursive: true });

// 生成一个实体块文本。origin 放 0 0 0 即可，env_fog_controller 是全局实体，不看位置。
function buildEntity(id, keys) {
    const lines = ['entity', '{', `\t"id" "${id}"`, '\t"classname" "env_fog_controller"'];
    for (const [k, v] of Object.entries(keys)) lines.push(`\t"${k}" "${v}"`);
    lines.push('\t"angles" "0 0 0"', '\t"origin" "0 0 0"');
    lines.push('\teditor', '\t{', '\t\t"color" "255 255 255"', '\t\t"visgroupshown" "1"',
        '\t\t"visgroupautoshown" "1"', '\t\t"logicalpos" "[0 1320]"', '\t}', '}');
    return lines.join('\r\n');
}

for (const vmf of vmfs) {
    if (!existsSync(vmf)) { console.error(`文件不存在：${vmf}`); process.exit(1); }
    let text = readFileSync(vmf, 'utf8');

    // 1) 定位已有 env_fog_controller 块（VMF 块用 \t} 收尾，不能靠简单正则匹配大括号）
    const entBlocks = [...text.matchAll(/entity\r?\n\{[\s\S]*?\r?\n\}/g)];
    const fogBlock = entBlocks.find(b => /"classname"\s+"env_fog_controller"/.test(b[0]));

    if (fogBlock) {
        // 已有就只改键值：逐键替换，缺的补在后面（保持该块原有顺序，便于 diff）
        let blk = fogBlock[0];
        let changed = [];
        for (const [k, v] of Object.entries(preset)) {
            const re = new RegExp(`\\t"${k}"\\s+"[^"]*"`);
            if (re.test(blk)) { blk = blk.replace(re, `\t"${k}" "${v}"`); }
            else { blk = blk.replace(/\r?\n\}/, `\r\n\t"${k}" "${v}"\r\n}`); }
            changed.push(k);
        }
        text = text.replace(fogBlock[0], blk);
        console.log(`PATCHED_EXISTING ${path.basename(vmf)} keys=${changed.join('|')}`);
    } else {
        // 2) 没有就插入：id 取全图最大 id + 1，避免撞号
        const ids = [...text.matchAll(/"id"\s+"(\d+)"/g)].map(m => parseInt(m[1], 10));
        const nextId = (ids.length ? Math.max(...ids) : 0) + 1;
        const block = buildEntity(nextId, preset);
        // 放在文件末尾：VMF 是扁平的实体序列，world 在前、其余在后，追加不破坏结构
        const sep = text.endsWith('\n') || text.endsWith('\r') ? '' : '\r\n';
        text = text + sep + block + '\r\n';
        console.log(`INSERTED ${path.basename(vmf)} id=${nextId} preset=${presetName}`);
    }

    if (!dry) {
        copyFileSync(vmf, path.join(BAK, path.basename(vmf)));
        writeFileSync(vmf, text, 'utf8');
    }
}
console.log(dry ? 'DRY_RUN（未写盘）' : 'DONE');
