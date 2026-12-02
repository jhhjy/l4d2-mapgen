import { execFileSync } from 'node:child_process'
import fs from 'node:fs'

const cases = [
  { tag: 'multi', cache: 'tool/.cache/osm-faef9495d48d4ea8.json', center: '26.87260,100.23000', radius: '180', seeds: [7, 8, 9] },
  { tag: 'giant', cache: 'tool/.cache/osm-2bd6543910ef628b.json', center: '22.81993,108.36398', radius: '220', seeds: [11, 12, 13] },
]

for (const c of cases) {
  for (const seed of c.seeds) {
    const out = `maps\\recheck-${c.tag}-${seed}.vmf`
    const genLog = `maps/recheck-${c.tag}-${seed}.gen.txt`
    const fd = fs.openSync(genLog, 'w')
    execFileSync(process.execPath, ['tool/coord2map.mjs', '--offline', c.cache, '--center', c.center, '--radius', c.radius, '--seed', String(seed), '--out', out], { stdio: ['ignore', fd, fd] })
    fs.closeSync(fd)
    const gen = fs.readFileSync(genLog, 'utf8')
    const log = `maps/recheck-${c.tag}-${seed}.log`
    if (fs.existsSync(log)) fs.rmSync(log)
    execFileSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'tool/compile-fast.ps1', '-Map', out, '-NoLight'], { stdio: 'ignore' })
    const text = fs.existsSync(log) ? fs.readFileSync(log, 'utf8') : ''
    const dyn = (text.match(/must be used on a dynamic entity/g) || []).length + (text.match(/with prop_static, it must be compiled/g) || []).length
    const outside = (text.match(/outside the map/g) || []).length
    const giant = (gen.match(/巨型楼\s*:(.*)/) || [, ''])[1].trim()
    const rooms = (gen.match(/室内\s*:(.*)/) || [, ''])[1].trim()
    console.log(`${c.tag} seed=${seed} dynamicErr=${dyn} leaked=${/leaked/.test(text)} outside=${outside} | ${giant} | ${rooms}`)
  }
}
