import { execFileSync } from 'node:child_process'
import fs from 'node:fs'

const cache = 'tool/.cache/osm-2bd6543910ef628b.json'
const center = '22.81993,108.36398'

for (const seed of [11, 12, 13]) {
  const out = `maps\\giant-${seed}.vmf`
  const genLog = `maps/giant-${seed}.gen.txt`
  const fd = fs.openSync(genLog, 'w')
  execFileSync(process.execPath, ['tool/coord2map.mjs', '--offline', cache, '--center', center, '--radius', '220', '--seed', String(seed), '--out', out], { stdio: ['ignore', fd, fd] })
  fs.closeSync(fd)
  const gen = fs.readFileSync(genLog, 'utf8')
  const giant = (gen.match(/巨型楼\s*:.*/g) || []).join('')
  const interior = (gen.match(/室内\s*:.*/g) || []).join('')

  const log = `maps/giant-${seed}.log`
  if (fs.existsSync(log)) fs.rmSync(log)
  execFileSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'tool/compile-fast.ps1', '-Map', out, '-NoLight'], { stdio: 'ignore' })
  const text = fs.existsSync(log) ? fs.readFileSync(log, 'utf8') : ''
  const vmf = fs.readFileSync(`maps/giant-${seed}.vmf`, 'utf8')
  console.log(`seed=${seed} leaked=${/leaked/.test(text)} dynamicErr=${(text.match(/must be used on a dynamic entity/g) || []).length} func_detail=${(vmf.match(/func_detail/g) || []).length} prop_physics=${(vmf.match(/"prop_physics"/g) || []).length}`)
  console.log('  ' + giant.trim())
  console.log('  ' + interior.trim())
}
