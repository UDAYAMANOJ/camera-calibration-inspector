const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(__dirname+'/ground-plane.html','utf8');
const model=html.match(/<script id="model">([\s\S]*?)<\/script>/)[1];
const ctx=vm.createContext({Math});vm.runInContext(model+';globalThis.api={G,presets,ground,stats,pts,ref,rotate}',ctx);
const {G,presets,ground,stats,pts,ref}=ctx.api;
const close=(a,b,e=1e-8)=>assert.ok(Math.abs(a-b)<e,`${a} vs ${b}`);
for(const pt of pts){const q=ground(pt,G);close(q[0],pt[0]);close(q[1],pt[1]);}
close(stats(G).rms,0);
for(const x of [1,2,4]){close(ground([x,0],presets.height)[0],x*.9);let theta=Math.atan(1/x)-Math.PI/180;close(ground([x,0],presets.pitch)[0],1/Math.tan(theta))}
for(const name of ['ph','all']){close(stats(presets[name]).anchor,0);assert.ok(stats(presets[name]).rms>.01)}
assert.ok(stats(presets.ry).anchor<stats(presets.roll).anchor);assert.ok(stats(presets.ry).rms>stats(presets.ry).anchor);
for(const [k,p] of Object.entries(presets)){const s=stats(p);assert.equal(s.n,15);console.log(k, 'anchor cm', (s.anchor*100).toFixed(3),'RMS cm',(s.rms*100).toFixed(3),'max cm',(s.max*100).toFixed(3));}
assert.equal(ground([5,0],{...G,pitch:30}),null);
console.log('PASS nominal, analytical pitch/height, combined compensation, all valid presets, invalid ray');
// Exercise the UI logic with a minimal DOM; the hosted browser is tested separately.
const ids=['preset','roll','pitch','yaw','height','target','rollVal','pitchVal','yawVal','heightVal','anchor','rms','max','guide','status','bev','side','rayNote','rows','play','reset'];
class Element {constructor(id=''){this.id=id;this.children=[];this.value=id==='preset'?'nominal':id==='target'?'2':'';this.textContent='';this.listeners={};}setAttribute(){}append(n){this.children.push(n)}replaceChildren(){this.children=[]}addEventListener(e,fn){this.listeners[e]=fn}fire(e){this.listeners[e]();}}
const elements=Object.fromEntries(ids.map(id=>[id,new Element(id)]));
let queued=null;const c=vm.createContext({Math,document:{getElementById:id=>elements[id],createElementNS:()=>new Element(),createElement:()=>new Element()},performance:{now:()=>0},requestAnimationFrame:f=>(queued=f,1),cancelAnimationFrame:()=>{queued=null},matchMedia:()=>({matches:false})});
const scripts=[...html.matchAll(/<script(?: id="model")?>([\s\S]*?)<\/script>/g)].map(m=>m[1]);vm.runInContext(scripts.join('\n'),c);
assert.equal(elements.rms.textContent,'0.0 cm');for(const k of ['roll','pitch','yaw','height','ph','ry','all']){elements.preset.value=k;elements.preset.fire('change');assert.equal(elements.rows.children.length,5);assert.ok(elements.bev.children.length>50);assert.ok(elements.side.children.length>5)}
assert.equal(elements.anchor.textContent,'0.0 cm');assert.equal(elements.rms.textContent,'36.6 cm');
elements.target.value='4';elements.target.fire('change');assert.match(elements.rayNote.textContent,/Δx/);
elements.play.fire('click');assert.match(elements.play.textContent,/Pause/);queued(900);assert.notEqual(elements.rms.textContent,'36.6 cm');queued(1800);assert.equal(elements.rms.textContent,'36.6 cm');assert.match(elements.play.textContent,/Animate/);
elements.reset.fire('click');assert.equal(elements.rms.textContent,'0.0 cm');
elements.pitch.value='.01';elements.pitch.fire('input');assert.equal(elements.preset.value,'custom');
console.log('PASS UI preset, diagram, table, target, animation, reset and slider event checks');
