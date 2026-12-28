const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const web = name => readFileSync(path.join(__dirname, '../web', name), 'utf8');

function element(tag) {
  return {
    tag, children: [], attributes: {},
    append(...children) { this.children.push(...children); },
    replaceChildren(...children) { this.children = children; },
    setAttribute(key, value) { this.attributes[key] = value; },
    addEventListener(key, fn) { this[key] = fn; }
  };
}

test('project rows use the saved photo, readable status and original continuation action', () => {
  const code = web('app.js').match(/  function projectRow\(project\) \{[\s\S]*?\n  async function loadLocalProjects/)[0]
    .replace(/\n  async function loadLocalProjects$/, '');
  const opened = [];
  const build = vm.runInNewContext(code + '\nprojectRow;', {
    document: { createElement: element }, URL, api: 'http://127.0.0.1:8001',
    GARMENT_LABELS: { jeans: 'Jeans' }, openSavedProject: project => opened.push(project)
  });
  const project = { id: 'saved', garment_type: 'jeans', size_label: 'M', image_url: 'originals/saved.jpg', status: 'preprocessed' };
  const row = build(project);
  assert.equal(row.children[0].children[0].src, 'http://127.0.0.1:8001/local/files/originals/saved.jpg');
  assert.equal(row.children[1].children[1].textContent, 'In progress');
  assert.equal(row.children[2].textContent, 'Continue');
  row.children[2].click();
  assert.equal(opened[0], project);
  assert.equal(build({ ...project, status: 'upcycled' }).children[2].textContent, 'View');
});

test('Green Meter reuses the contribution summary and displays noneditable history', async () => {
  const code = web('impact.js').match(/  let greenRequest = 0;[\s\S]*?\n  document.addEventListener\('eco:green-open'/)[0]
    .replace(/\n  document.addEventListener\('eco:green-open'$/, '');
  const nodes = new Map();
  const byId = id => {
    if (!nodes.has(id)) nodes.set(id, element('div'));
    return nodes.get(id);
  };
  const summary = {
    total_kg: 2.4, completed_upcycles: 1, estimated_events: 1,
    events: [{ product_name: 'Tote', weight_kg: 2.4, weight_basis: 'seeded_estimate', created_at: '2026-01-02' }]
  };
  const refresh = vm.runInNewContext('let summary;\n' + code + '\nrefreshGreen;', {
    byId, number: String, document: { createElement: element },
    request: async url => { assert.equal(url, '/local/green-meter'); return summary; }
  });
  await refresh();
  assert.equal(byId('dashboard-waste').textContent, '2.4 kg');
  assert.equal(byId('green-estimated').textContent, '1');
  const [row] = byId('green-history').children;
  assert.equal(row.children[0].children[0].textContent, 'Tote');
  assert.equal(row.children[1].children[1].textContent, 'Estimated');
  assert.deepEqual(row.children.map(node => node.tag), ['div', 'div']);
});
