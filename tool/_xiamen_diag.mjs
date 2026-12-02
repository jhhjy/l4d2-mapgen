import fs from 'node:fs'

const scene = JSON.parse(fs.readFileSync('maps/xiamen_5326.json', 'utf8'))
const region = scene.region || []
const route = scene.route || []
const buildings = scene.buildings || []

const inRegion = ([x, y]) => region.some(([a, b, c, d]) => x >= a && x <= c && y >= b && y <= d)
const centroid = (poly) => poly.reduce((s, p) => [s[0] + p[0] / poly.length, s[1] + p[1] / poly.length], [0, 0])
const distToRoute = ([x, y]) => {
  let best = Infinity
  for (let i = 0; i < route.length; i++) {
    const a = route[i]
    const b = route[(i + 1) % route.length]
    const dx = b[0] - a[0]
    const dy = b[1] - a[1]
    const L2 = dx * dx + dy * dy || 1
    let t = ((x - a[0]) * dx + (y - a[1]) * dy) / L2
    t = Math.max(0, Math.min(1, t))
    const px = a[0] + dx * t
    const py = a[1] + dy * t
    best = Math.min(best, Math.hypot(x - px, y - py))
  }
  return best
}

console.log('region rects:', region.length, '| route pts:', route.length, '| buildings:', buildings.length)
console.log('region bounds:', JSON.stringify([
  Math.min(...region.map((r) => r[0])),
  Math.min(...region.map((r) => r[1])),
  Math.max(...region.map((r) => r[2])),
  Math.max(...region.map((r) => r[3])),
]))
let inside = 0
for (const b of buildings) {
  const c = centroid(b.poly)
  const ok = inRegion(c)
  if (ok) inside++
  console.log(
    (ok ? 'IN ' : 'OUT') + ' dist=' + (distToRoute(c) / 39.37).toFixed(0) + 'm  centroid=' +
    c.map((v) => v.toFixed(0)).join(',') + '  size=' + b.poly.length + 'pts',
  )
}
console.log(`inside region: ${inside}/${buildings.length}`)
