// 临时脚手架：粗扫 coord2map.mjs 的括号栈，定位农场段被哪一层 if 包住。
// 只处理 // 行注释、块注释、单双引号/反引号字符串；模板里的 ${} 不拆开，够用。
import fs from 'fs';

const path = process.argv[2];
const targetLine = Number(process.argv[3] || 0);
const src = fs.readFileSync(path, 'utf8');
let line = 1, i = 0;
let state = 'code'; // code | line | block | single | double | tick
const stack = [];
let pendingLine = 1;
while (i < src.length) {
  const ch = src[i], next = src[i + 1];
  if (ch === '\n') {
    if (line === targetLine) console.log(`line ${targetLine} stack (${stack.length}):`, stack.slice(-12).join(' -> '));
    line++; i++; continue;
  }
  if (state === 'code') {
    if (ch === '/' && next === '/') { state = 'line'; i += 2; continue; }
    if (ch === '/' && next === '*') { state = 'block'; i += 2; continue; }
    if (ch === "'") { state = 'single'; i++; continue; }
    if (ch === '"') { state = 'double'; i++; continue; }
    if (ch === '`') { state = 'tick'; i++; continue; }
    if (ch === '{') { stack.push(line); i++; continue; }
    if (ch === '}') { stack.pop(); i++; continue; }
    i++; continue;
  }
  if (state === 'line') { if (ch === '\n') state = 'code'; i++; continue; }
  if (state === 'block') { if (ch === '*' && next === '/') { state = 'code'; i += 2; continue; } i++; continue; }
  if (state === 'single') { if (ch === '\\') { i += 2; continue; } if (ch === "'") state = 'code'; i++; continue; }
  if (state === 'double') { if (ch === '\\') { i += 2; continue; } if (ch === '"') state = 'code'; i++; continue; }
  if (state === 'tick') { if (ch === '\\') { i += 2; continue; } if (ch === '`') state = 'code'; i++; continue; }
  i++;
  if (line === targetLine + 1 && stack.length) {
    console.log(`line ${targetLine} stack (${stack.length}):`, stack.slice(-12).join(' -> '));
  }
}
console.log(`final stack ${stack.length}:`, stack.slice(-12).join(' -> '));
