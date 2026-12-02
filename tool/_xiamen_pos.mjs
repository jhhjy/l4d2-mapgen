import fs from 'node:fs'

const raw = JSON.parse(fs.readFileSync('tool/.cache/osm-e0614879fd1b39f2.json', 'utf8'))
const center = [24.481648, 118.09821]
const mPerDegLat = 110540
const mPerDegLon = 111320 * Math.cos((center[0] * Math.PI) / 180)

const ways = (raw.elements || []).filter((e) => e.tags && e.tags.building && e.geometry)
const centers = []
for (const w of ways) {
  const pts = w.geometry.map((g) => [
    (g.lon - center[1]) * mPerDegLon,
    (g.lat - center[0]) * mPerDegLat,
  ])
  const cx = pts.reduce((s, p) => s + p[0], 0) / pts.length
  const cy = pts.reduce((s, p) => s + p[1], 0) / pts.length
  centers.push([cx, cy])
  console.log(`building ${w.id} ${w.tags.name || ''} center=(${cx.toFixed(0)},${cy.toFixed(0)})m dist=${Math.hypot(cx, cy).toFixed(0)}m`)
}
const mx = centers.reduce((s, p) => s + p[0], 0) / centers.length
const my = centers.reduce((s, p) => s + p[1], 0) / centers.length
console.log(`buildings centroid offset: (${mx.toFixed(0)}, ${my.toFixed(0)})m`)
console.log(`=> suggested center: ${(center[0] + my / mPerDegLat).toFixed(6)}, ${(center[1] + mx / mPerDegLon).toFixed(6)}`)
