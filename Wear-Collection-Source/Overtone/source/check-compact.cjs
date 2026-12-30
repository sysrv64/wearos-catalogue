// SPDX-License-Identifier: GPL-3.0-or-later
const fs = require('node:fs');
const assert = require('node:assert/strict');
const [oldBanks, newBanks] = JSON.parse(fs.readFileSync(process.argv[2]));
const programs = new Map();
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const rad = x => x * Math.PI / 180;
function evaluate(expr, battery, second) {
  if (!programs.has(expr)) {
    const js = expr.replaceAll('[BATTERY_PERCENT]', 'battery').replaceAll('[SECOND_MILLISECOND]', 'second').replaceAll('[SECOND]', 'floor(second)');
    // Only audited offline model grammar; no arbitrary source execution.
    if (/[^a-zA-Z0-9_\.\+\-\*\/\(\)\s<>=&|?:!,]/.test(js) ||
        /[a-zA-Z_]+/g[Symbol.match](js)?.some(x => !['battery','second','floor','clamp','sin','rad'].includes(x)))
      throw Error('Unrecognized pose expression '+expr);
    programs.set(expr, new Function('battery','second','clamp','floor','sin','rad', `return (${js});`));
  }
  return programs.get(expr)(battery, second, clamp, Math.floor, Math.sin, rad);
}
function flatten(node, battery, sec, commands, pose) {
  const byTag = tag => node.children.filter(c => c.tag === tag);
  if(node.tag === 'Condition') {
    const expressions = Object.fromEntries(byTag('Expressions')[0].children.map(e=>[e.a.name,e.text]));
    const branch = byTag('Compare').find(c=>evaluate(expressions[c.a.expression],battery,sec));
    if(branch) flatten(branch,battery,sec,commands,pose);
    return;
  }
  if(node.tag === 'Group' && node.a.name.startsWith('Pose raster ')) {
    const attrs = {...node.a}; delete attrs.name;
    for(const t of byTag('Transform')) attrs[t.a.target] = evaluate(t.a.value,battery,sec);
    pose=attrs;
  }
  if(node.tag === 'PartImage') {
    const attrs={...node.a};
    for(const t of byTag('Transform')) attrs[t.a.target]=evaluate(t.a.value,battery,sec);
    attrs.alpha ??= 255;
    if(Number(attrs.alpha) > 0)
      commands.push([pose, attrs, byTag('Image')[0].a.resource, byTag('ImageFilters')]);
    return;
  }
  for(const child of node.children) flatten(child,battery,sec,commands,pose);
}
let count=0;
const batteries=[...Array.from({length:101},(_,i)=>i), ...Array.from({length:100},(_,i)=>i+0.37)];
const seconds=[...Array.from({length:60},(_,i)=>i),...Array.from({length:60},(_,i)=>i+0.37),59.999,0.001];
for(let i=0;i<oldBanks.length;i++) {
  for(const battery of batteries) for(const sec of seconds) {
    const a=[], b=[];
    flatten(oldBanks[i],battery,sec,a);
    flatten(newBanks[i],battery,sec,b);
    assert.deepEqual(b,a,`palette=${i} battery=${battery} second=${sec}`);
    count++;
  }
}
console.log(JSON.stringify({states:count,commands_exact:true,source_over_order_exact:true}));
