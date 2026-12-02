const fs = require("fs");
const p = "tool/lib/vmf.mjs";
let t = fs.readFileSync(p, "utf8");
t = t.split("this.solids.push(text);").join("this._push(text);");
// 在 id() 方法后插入 _push / beginDetail / endDetail
const anchor = "  id() { return String(this.nextId++); }";
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }
const add = anchor + `

  /** 内部：把刷子放进 world 或当前的细节层（func_detail） */
  _push(text) { (this.detailSolids || this.solids).push(text); }

  /** 开始收集"细节层"刷子（装饰、隔墙、掩体），结束时打包成一个 func_detail 实体，显著减少 BSP 面数 */
  beginDetail() { this.detailSolids = []; }

  endDetail() {
    if (!this.detailSolids || this.detailSolids.length === 0) { this.detailSolids = null; return 0; }
    const n = this.detailSolids.length;
    const out = ["entity", "{", \`\\t"id" "\${this.id()}"\`, '\\t"classname" "func_detail"'];
    out.push(this.detailSolids.join("\\n"));
    out.push("}");
    this.entities.push(out.join("\\n"));
    this.detailSolids = null;
    return n;
  }`;
t = t.replace(anchor, add);
fs.writeFileSync(p, t);
console.log("ok");
