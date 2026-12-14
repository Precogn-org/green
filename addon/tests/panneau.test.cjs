// Test hors Apps Script : charge Code.js avec des stubs des services Google, puis vérifie le volet.
// Lancer : node --test addon/tests/
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function charger(props, docProps) {
  const code = fs.readFileSync(path.join(__dirname, '..', 'Code.js'), 'utf8');
  const sandbox = {
    PropertiesService: {
      getScriptProperties: () => ({ getProperty: k => props[k] || null }),
      getDocumentProperties: () => ({ getProperty: k => docProps[k] || null })
    },
    ScriptApp: { getIdentityToken: () => 'jeton-test' },
    UrlFetchApp: { fetch: () => { throw new Error('pas de réseau en test'); } },
    encodeURIComponent, JSON, Error, String
  };
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox);
  return sandbox;
}

test('le volet ne contient qu’un cadre Communicator, sans iframe Green', () => {
  const s = charger({ DEMO_ORG_ID: 'greendemo' }, {});
  const html = vm.runInContext('panneauHtml_()', s);
  const iframes = html.match(/<iframe[^>]*>/g) || [];
  assert.strictEqual(iframes.length, 1);
  assert.match(iframes[0], /id="communicator"/);
  assert.doesNotMatch(html, /green-embed/);
  assert.doesNotMatch(html, /structory\.ai/);
  assert.doesNotMatch(html, /`|\$\{/);
});

test('la démo publique charge le Communicator sans billet', () => {
  const s = charger({ DEMO_ORG_ID: 'greendemo' }, {});
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.strictEqual(r.success, true);
  assert.match(r.url, /^https:\/\/script\.google\.com\/macros\/s\/AKfycb[^?]+\/exec\?orgId=greendemo&embed=1&compact=1&lang=fr$/);
});

test('un espace réel demande un billet', () => {
  const s = charger({ DEMO_ORG_ID: 'greendemo' }, { orgId: 'mon-espace' });
  s.getTicket_ = () => 'billet-test';
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.strictEqual(r.success, true);
  assert.match(r.url, /orgId=mon-espace&embed=1&compact=1&lang=fr&ticket=billet-test$/);
});

test('sans espace ni démo, le volet l’indique', () => {
  const s = charger({}, {});
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.strictEqual(r.success, false);
});
