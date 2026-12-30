// Dependency-free checks for the demonstration script and fixture integrity.
// This exercises the actual script using minimal DOM stubs, not a real browser.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const data = JSON.parse(fs.readFileSync(path.join(__dirname, 'points.json'), 'utf8'));
const embedded = JSON.parse(script.match(/const samples = (\[[\s\S]*?\]);/)[1]);
assert.deepEqual(embedded, data);
const csv = fs.readFileSync(path.join(__dirname, 'synthetic_points.csv'), 'utf8').trim().split(/\r?\n/);
const header = csv.shift().split(',');
const parsed = csv.map(line => Object.fromEntries(line.split(',').map((s, i) =>
  [header[i], i < 2 ? s : Number(s)])));
assert.deepEqual(parsed, data);

const node = tag => ({
  tag, value: '', children: [], textContent: '', handlers: {},
  setAttribute() {}, append(child) { this.children.push(child); },
  replaceChildren() { this.children = []; },
  addEventListener(event, handler) { this.handlers[event] = handler; },
});
const elements = new Map();
const el = id => {
  if (!elements.has(id)) elements.set(id, node(id));
  return elements.get(id);
};
el('scenario').value = 'baseline';
el('magnification').value = '8';
vm.runInNewContext(script, {
  document: {getElementById: el, createElement: node, createElementNS: (_, tag) => node(tag)}
});
const expectations = {
  baseline: ['0.34', '0.34', '0.41'],
  systematic: ['2.91', '2.87', '3.28'],
  outlier: ['2.37', '0.34', '8.14'],
};
for (const [scenario, expected] of Object.entries(expectations)) {
  el('scenario').value = scenario;
  el('scenario').handlers.change();
  for (const scale of ['1', '8', '10']) {
    el('magnification').value = scale;
    el('magnification').handlers.input();
    assert.deepEqual(['rms', 'median', 'max'].map(id => el(id).textContent), expected);
    assert.equal(el('plot').children.filter(n => n.tag === 'circle').length, 12);
    assert.equal(el('rows').children.length, 5);
    assert.equal(el('scaleText').textContent, scale + '×');
  }
  console.log('PASS', scenario, expected.join(', '));
}
console.log('PASS fixture consistency, scenario changes, magnification invariance, marker and row counts');
