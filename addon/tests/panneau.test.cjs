// Test hors Apps Script : charge Code.js avec des stubs des services Google, puis vérifie le volet.
// Lancer : node --test addon/tests/
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function charger(props, docProps, locale) {
  const code = fs.readFileSync(path.join(__dirname, '..', 'Code.js'), 'utf8');
  const sandbox = {
    PropertiesService: {
      getScriptProperties: () => ({ getProperty: k => props[k] || null }),
      getDocumentProperties: () => ({ getProperty: k => docProps[k] || null })
    },
    ScriptApp: { getIdentityToken: () => 'jeton-test' },
    Session: { getActiveUserLocale: () => locale || 'fr' },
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
  assert.match(r.url, /^https:\/\/script\.google\.com\/macros\/s\/AKfycb[^?]+\/exec\?orgId=greendemo&embed=1$/);
});

test('un espace réel : liste GET orgs?module=green, puis billet POST {orgId, module}', () => {
  const s = charger({ DEMO_ORG_ID: 'greendemo' }, { orgId: 'mon-espace' });
  const appels = [];
  s.callApi_ = (m, p, b) => {
    appels.push([m, p, b === null ? null : JSON.stringify(b)]);
    if (m === 'get') return { status: 200, data: { orgs: [{ orgId: 'autre' }, { orgId: 'mon-espace' }] } };
    return { status: 200, data: { ticket: 'billet-test' } };
  };
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.strictEqual(r.success, true);
  assert.match(r.url, /exec\?orgId=mon-espace&embed=1&ticket=billet-test$/);
  assert.deepStrictEqual(appels[0], ['get', '/api/sheet/orgs?module=green', null]);
  assert.deepStrictEqual(appels[1], ['post', '/api/sheet/embed-ticket', '{"orgId":"mon-espace","module":"green"}']);
});

test('un seul espace dans la liste : pris sans choix', () => {
  const s = charger({}, {});
  s.callApi_ = (m) => m === 'get'
    ? { status: 200, data: { orgs: [{ orgId: 'seul' }] } }
    : { status: 200, data: { ticket: 't' } };
  assert.match(vm.runInContext('communicatorUrlFor()', s).url, /orgId=seul&/);
});

test('refus d’identité : message de reconnexion ; autre erreur : service indisponible', () => {
  const s = charger({}, { orgId: 'mon-espace' });
  s.callApi_ = () => ({ status: 401, data: {} });
  assert.match(vm.runInContext('communicatorUrlFor()', s).message, /Connexion requise/);
  s.callApi_ = () => ({ status: 500, data: {} });
  assert.match(vm.runInContext('communicatorUrlFor()', s).message, /ne répond pas/);
});

test('sans espace ni démo, le volet l’indique', () => {
  const s = charger({}, {});
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.strictEqual(r.success, false);
});

test('compte en anglais : lang=en dans le Communicator, démo EN si elle existe', () => {
  const s = charger({ DEMO_ORG_ID: 'greendemo', DEMO_ORG_ID_EN: 'greendemo_en' }, {}, 'en');
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.match(r.url, /orgId=greendemo_en&embed=1&lang=en$/);
  const fr = charger({ DEMO_ORG_ID: 'greendemo', DEMO_ORG_ID_EN: 'greendemo_en' }, {}, 'fr');
  assert.match(vm.runInContext('communicatorUrlFor()', fr).url, /orgId=greendemo&embed=1$/);
});

test('compte en anglais sans démo EN : démo FR, Communicator en anglais', () => {
  const s = charger({ DEMO_ORG_ID: 'greendemo' }, {}, 'en');
  assert.match(vm.runInContext('communicatorUrlFor()', s).url, /orgId=greendemo&embed=1&lang=en$/);
});

test('erreurs en anglais pour un compte anglais', () => {
  const s = charger({}, { orgId: 'mon-espace' }, 'en');
  s.callApi_ = () => ({ status: 401, data: {} });
  assert.match(vm.runInContext('communicatorUrlFor()', s).message, /Sign-in required/);
});
