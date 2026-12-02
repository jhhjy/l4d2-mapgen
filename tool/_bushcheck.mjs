import fs from 'node:fs'

const text = fs.readFileSync('maps/accept.vmf', 'utf8')
const ents = []
const re = /"classname" "prop_static"([\s\S]*?)\}/g
let m
while ((m = re.exec(text))) {
  const body = m[1]
  const model = (body.match(/"model" "([^"]+)"/) || [])[1] || ''
  const origin = (body.match(/"origin" "([^"]+)"/) || [])[1] || ''
  const [x, y] = origin.split(/\s+/).map(Number)
  if (!Number.isFinite(x) || !Number.isFinite(y)) continue
  ents.push({ model, x, y })
}
const isBush = (mdl) => /mall_bush|urban_bush|mall_grass_bush/i.test(mdl)
const isTree = (mdl) => /tree|cypress|fern/i.test(mdl) && !isBush(mdl)
const trees = ents.filter((e) => isTree(e.model))
const bushes = ents.filter((e) => isBush(e.model))
console.log('trees', trees.length, 'bushes', bushes.length)

// 网格加速：bush 最近邻
const cell = 512
const grid = new Map()
for (const b of bushes) {
  const k = `${Math.floor(b.x / cell)},${Math.floor(b.y / cell)}`
  if (!grid.has(k)) grid.set(k, [])
  grid.get(k).push(b)
}
const near = (x, y, r) => {
  const cx = Math.floor(x / cell), cy = Math.floor(y / cell)
  for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
    for (const b of grid.get(`${cx + i},${cy + j}`) || []) {
      if (Math.hypot(b.x - x, b.y - y) <= r) return true
    }
  }
  return false
}
const r4m = 4 * 39.37
let withBush = 0
for (const t of trees) if (near(t.x, t.y, r4m)) withBush++
console.log(`树旁 4 m 内有灌木: ${withBush}/${trees.length} = ${trees.length ? ((withBush / trees.length) * 100).toFixed(1) : 0}%`)
