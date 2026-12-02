import fs from 'node:fs'
import path from 'node:path'

const src = fs.readFileSync('tool/coord2map.mjs', 'utf8')
const list = (src.match(/const PHYSICS_ONLY_MODELS = \[([\s\S]*?)\];/) || [, ''])[1]
  .split('\n')
  .map((l) => (l.match(/"([^"]+)"/) || [])[1])
  .filter(Boolean)
console.log('当前名单条数:', list.length)

const models = new Map()
const logs = fs.readdirSync('maps').filter((f) => f.endsWith('.log'))
for (const f of logs) {
  const text = fs.readFileSync(path.join('maps', f), 'utf8')
  const add = (name) => {
    const key = name.replace(/^models\//, '').replace(/\.mdl$/, '')
    if (!models.has(key)) models.set(key, new Set())
    models.get(key).add(f)
  }
  for (const m of text.matchAll(/Error! prop_static using model "([^"]+)"/g)) add(m[1])
  for (const m of text.matchAll(/Error! To use model "([^"]+)"/g)) add(m[1])
}

const uncovered = []
for (const [name] of models) {
  if (!list.find((k) => name.includes(k))) uncovered.push(name)
}
console.log('日志里出现过两种报错的模型:', models.size)
console.log('未被名单覆盖:', uncovered.length)
for (const u of uncovered) console.log('  -', u)

for (const probe of [
  'garbage_sodacan01a_crushed_fullsheet',
  'garbage_drinks_container',
  'garbage_drinks_container_crushed',
  'tree_trunk',
  'wood_crate001a_chunk03',
]) {
  const hit = list.find((k) => probe.includes(k))
  console.log(`probe ${probe} -> ${hit || 'MISS'}`)
}
