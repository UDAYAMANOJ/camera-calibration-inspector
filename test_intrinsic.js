'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/intrinsic-stitching.html','utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const model=script.slice(script.indexOf('function physics()'),script.indexOf('const P=physics()'));
const P=vm.runInNewContext(model+'\nphysics()');
const base={f:0,cx:0,cy:0,k:0,h:0,both:false};
const close=(a,b,eps=1e-8)=>assert.ok(Math.abs(a-b)<eps, a+' != '+b);
let r=P.run(base);assert.equal(r.total,25);assert.equal(r.n,25);close(r.overlap,0);close(r.aRms,0);close(r.bRms,0);
for(const z of P.fixtures){const a=P.unproject(z.u,P.A,P.K),b=P.unproject(z.v,P.B,P.K);close(Math.hypot(a[0]-z.p[0],a[1]-z.p[1]),0);close(Math.hypot(b[0]-z.p[0],b[1]-z.p[1]),0);}
for(const change of [{f:8},{cx:20},{cy:15},{k:.06},{h:-10}]){r=P.run({...base,...change});assert.ok(r.overlap>1);close(r.bRms,0);close(r.aRms,r.overlap);}
r=P.run({...base,h:-10});for(const z of r.pts){const actual=Math.hypot(z.p[0]-P.A.C[0],z.p[1]-P.A.C[1]),est=Math.hypot(z.a[0]-P.A.C[0],z.a[1]-P.A.C[1]);close(est/actual,(P.A.C[2]-.1)/P.A.C[2]);}
r=P.run({...base,f:8,both:true});assert.ok(r.aRms>0&&r.bRms>0&&r.overlap>0);
assert.equal(P.unproject([-1e6,-1e6],P.A,P.K),null);assert.equal(P.unproject(P.fixtures[0].u,P.A,P.K,-1),null);
const initial=JSON.stringify(P.fixtures);for(let f of [-10,0,10])for(let cx of [-20,20])for(let cy of [-20,20])for(let k of [-.08,.08]){r=P.run({...base,f,cx,cy,k});assert.ok(r.n<=25&&r.n>=0);for(const n of [r.aRms,r.bRms,r.overlap,r.max])assert.ok(n===null||Number.isFinite(n));}assert.equal(JSON.stringify(P.fixtures),initial);
const els={};function el(id){return els[id]??(els[id]={value:'0',checked:false,textContent:'',innerHTML:'',events:{},addEventListener(k,f){this.events[k]=f;}})}const document={getElementById(){return {querySelector(q){return el(q.slice(1))}}}};
vm.runInNewContext(script,{document});assert.equal(el('overlap').textContent,'0.0 cm');for(const p of ['f','cx','cy','k','h','both']){el('preset').value=p;el('preset').events.change();assert.notEqual(el('overlap').textContent,'0.0 cm');assert.ok(el('ground').innerHTML.includes('circle'));}el('reset').events.click();assert.equal(el('overlap').textContent,'0.0 cm');el('cy').value=20;el('cy').events.input();assert.equal(el('preset').value,'custom');assert.notEqual(el('overlap').textContent,'0.0 cm');assert.ok(el('valid').textContent.includes('25'));
console.log('PASS: 25 ray round trips, 6 preset effects, height scaling, invalid rays, 24 corner cases, fixed fixture and UI controls.');

