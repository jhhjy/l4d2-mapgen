// 临时脚手架：用 acorn 找出 6649 行所在的语句祖先链，定位被哪层 if/for 包住。
import fs from 'fs';
import * as acorn from 'acorn';

const path = process.argv[2];
const target = Number(process.argv[3] || 6649);
const src = fs.readFileSync(path, 'utf8');
const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module', locations: true });
const parents = new Map();
function walk(node, parent) {
  if (!node || typeof node.type !== 'string') return;
  parents.set(node, parent);
  for (const key of Object.keys(node)) {
    if (key === 'loc' || key === 'start' || key === 'end') continue;
    const val = node[key];
    if (Array.isArray(val)) for (const c of val) if (c && typeof c.type === 'string') walk(c, node);
    else if (val && typeof val.type === 'string') walk(val, node);
  }
}
walk(ast, null);
let found = null;
for (const node of parents.keys()) {
  if (node.loc.start.line <= target && node.loc.end.line >= target) {
    if (!found || (node.loc.end.line - node.loc.start.line) < (found.loc.end.line - found.loc.start.line)) found = node;
  }
}
const chain = [];
let n = found;
while (n) { chain.push(n); n = parents.get(n); }
console.log('smallest node:', found?.type, found?.loc.start.line, '-', found?.loc.end.line);
for (const node of chain.slice(-18).reverse()) {
  let desc = node.type;
  if (node.type === 'IfStatement') desc += ` test=${src.slice(node.test.start, node.test.end).replace(/\n/g, ' ').slice(0, 120)}`;
  if (node.type === 'ForStatement') desc += ` init=${src.slice(node.init?.start ?? node.start, node.init?.end ?? node.start).slice(0, 80)}`;
  if (node.type === 'FunctionDeclaration' || node.type === 'FunctionExpression' || node.type === 'ArrowFunctionExpression') desc += ` ${node.id?.name || '(anon)'}`;
  console.log(`${node.loc.start.line}-${node.loc.end.line} ${desc}`);
}
