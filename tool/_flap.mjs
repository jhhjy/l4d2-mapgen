import { execFileSync } from 'node:child_process'
import fs from 'node:fs'

const cache = 'tool/.cache/osm-faef9495d48d4ea8.json'
const center = '26.87260,100.23000'
fs.copyFileSync('tool/coord2map.mjs.bak-20261022-1539', 'tool/coord2map.base.mjs')
const runs = [
  { file: 'tool/coord2map.base.mjs', tag: 'base' },
  { file: 'tool/coord2map.mjs', tag: 'new' },
]

for (const run of runs) {
  for (const seed of [7, 8, 9]) {
    const out = `maps\\flap-${run.tag}-${seed}.vmf`
    execFileSync(process.execPath, [run.file, '--offline', cache, '--center', center, '--radius', '180', '--seed', String(seed), '--out', out], { stdio: 'ignore' })
    const log = `maps/flap-${run.tag}-${seed}.log`
    if (fs.existsSync(log)) fs.rmSync(log)
    execFileSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'tool/compile-fast.ps1', '-Map', out, '-NoLight'], { stdio: 'ignore' })
    const text = fs.existsSync(log) ? fs.readFileSync(log, 'utf8') : ''
    const leaked = /leaked/.test(text)
    const dyn = (text.match(/must be used on a dynamic entity/g) || []).length
    console.log(`${run.tag} seed=${seed} leaked=${leaked} dynamicErrors=${dyn}`)
  }
}
