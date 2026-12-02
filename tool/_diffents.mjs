import fs from 'node:fs'

function entities(file) {
  const s = fs.readFileSync(file, 'utf8')
  const out = []
  const re = /"classname" "(prop_static|prop_physics|light)"[\s\S]{0,400}?"origin" "([^"]+)"/g
  let m
  while ((m = re.exec(s))) out.push(`${m[1]} ${m[2]}`)
  return out
}

const a = entities('maps/noGiant.vmf')
const b = entities('maps/new-test.vmf')
const sa = new Set(a)
const onlyB = b.filter((x) => !sa.has(x))
console.log('noGiant entities', a.length, 'new', b.length, 'new-only', onlyB.length)
console.log(onlyB.slice(0, 30).join('\n'))
