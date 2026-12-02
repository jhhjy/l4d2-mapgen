// 临时脚手架：列出包含目标行的所有节点类型，用于判断是否被模板字符串/注释吞掉。
import fs from 'fs';
import * as acorn from 'acorn';
const path = process.argv[2];
const target = Number(process.argv[3] || 6649);
const src = fs.readFileSync(path, 'utf8');
const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module', locations: true });
const hits = [];
function walk(node) {
  if (!node || typeof node.type !== 'string') return;
  if (node.loc.start.line <= target && node.loc.end.line >= target) hits.push(node);
  for (const key of Object.keys(node)) {
    if (key === 'loc' || key === 'start' || key === 'end') continue;
    const val = node[key];
    if (Array.isArray(val)) for (const c of val) if (c && typeof c.type === 'string') walk(c);
    else if (val && typeof val.type === 'string') walk(val);
  }
}
walk(ast);
for (const n of hits) console.log(`${n.loc.start.line}-${n.loc.end.line} ${n.type} ${n.id?.name || ''}`);
