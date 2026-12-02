import fs from 'node:fs'

const file = 'publish/hammerplusplus-zh/hpp-worklist.json'
const raw = fs.readFileSync(file, 'utf8')
const next = raw.replace(/"source": "[^"]*"/, '"source": "hpp-orig/hammerplusplus_dll.dll"')
fs.writeFileSync(file, next, 'utf8')
console.log('len', raw.length, '->', next.length, '| changed:', raw !== next)
