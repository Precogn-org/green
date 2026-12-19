// Test hors Apps Script : charge Code.js avec des stubs des services Google, puis vérifie le volet.
// Lancer : node --test addon/tests/panneau.test.cjs
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const REGISTRE = { success: true, orgs: [
  { module: 'green', orgId: 'greendemo', statut: 'officielle', langue: 'fr', monnaie: 'EUR',
    variantes: [{ langue: 'fr', orgId: 'greendemo', statut: 'officielle' }] },
  { module: 'compta', orgId: 'comptademo', statut: 'officielle', variantes: [] }
] };

function charger(docProps, locale) {
  const code = fs.readFileSync(path.join(__dirname, '..', 'Code.js'), 'utf8');
  const sandbox = {
    PropertiesService: {
      getScriptProperties: () => ({ getProperty: () => null }),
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
  const s = charger({}, 'fr');
  const html = vm.runInContext('panneauHtml_()', s);
  const iframes = html.match(/<iframe[^>]*>/g) || [];
  assert.strictEqual(iframes.length, 1);
  assert.match(iframes[0], /id="communicator"/);
  assert.doesNotMatch(html, /green-embed/);
  assert.doesNotMatch(html, /structory\.ai/);
  assert.doesNotMatch(html, /`|\$\{/);
});

test('démo publique : variante du registre, sans billet, FR sans lang', () => {
  const s = charger({}, 'fr');
  s.callApi_ = (m, p) => (p === '/api/demo/orgs' ? { status: 200, data: REGISTRE } : assert.fail('pas de billet pour la démo'));
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.strictEqual(r.success, true);
  assert.match(r.url, /^https:\/\/script\.google\.com\/macros\/s\/AKfycb[^?]+\/exec\?orgId=greendemo&embed=1$/);
});

test('démo en anglais : variante EN du registre, lang=en', () => {
  const reg = { success: true, orgs: [{ module: 'green', orgId: 'greendemo', statut: 'officielle', langue: 'fr',
    variantes: [{ langue: 'fr', orgId: 'greendemo', statut: 'officielle' }, { langue: 'en', orgId: 'greendemo_en', statut: 'officielle' }] }] };
  const s = charger({}, 'en');
  s.callApi_ = () => ({ status: 200, data: reg });
  assert.match(vm.runInContext('communicatorUrlFor()', s).url, /orgId=greendemo_en&embed=1&lang=en$/);
});

test('démo en anglais sans variante EN : la démo officielle, lang=en', () => {
  const s = charger({}, 'en');
  s.callApi_ = () => ({ status: 200, data: REGISTRE });
  assert.match(vm.runInContext('communicatorUrlFor()', s).url, /orgId=greendemo&embed=1&lang=en$/);
});

test('registre indisponible : pas de démo, message', () => {
  const s = charger({}, 'fr');
  s.callApi_ = () => ({ status: 500, data: {} });
  const r = vm.runInContext('communicatorUrlFor()', s);
  assert.strictEqual(r.success, false);
});

test('un espace réel : liste GET orgs?module=green, puis billet POST {orgId, module}', () => {
  const s = charger({ orgId: 'mon-espace' }, 'fr');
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
  const s = charger({}, 'fr');
  s.callApi_ = (m) => m === 'get'
    ? { status: 200, data: { orgs: [{ orgId: 'seul' }] } }
    : { status: 200, data: { ticket: 't' } };
  assert.match(vm.runInContext('communicatorUrlFor()', s).url, /orgId=seul&/);
});

test('refus d’identité : message de reconnexion ; autre erreur : service indisponible', () => {
  const s = charger({ orgId: 'mon-espace' }, 'fr');
  s.callApi_ = () => ({ status: 401, data: {} });
  assert.match(vm.runInContext('communicatorUrlFor()', s).message, /Connexion requise/);
  s.callApi_ = () => ({ status: 500, data: {} });
  assert.match(vm.runInContext('communicatorUrlFor()', s).message, /ne répond pas/);
});

test('erreurs en anglais pour un compte anglais', () => {
  const s = charger({ orgId: 'mon-espace' }, 'en');
  s.callApi_ = () => ({ status: 401, data: {} });
  assert.match(vm.runInContext('communicatorUrlFor()', s).message, /Sign-in required/);
});

test('buildCommunicatorUrl : lang=en seulement pour l’anglais', () => {
  const s = charger({}, 'fr');
  assert.strictEqual(vm.runInContext("buildCommunicatorUrl('https://x/exec', 'o', 't', 'fr')", s), 'https://x/exec?orgId=o&embed=1&ticket=t');
  assert.strictEqual(vm.runInContext("buildCommunicatorUrl('https://x/exec', 'o', 't', 'en')", s), 'https://x/exec?orgId=o&embed=1&ticket=t&lang=en');
});
