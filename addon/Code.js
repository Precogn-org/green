// ================================================================
// Green — add-on Google Sheets.
//
// Rôle :
//   1. ajouter le menu « Green » dans le classeur ;
//   2. ouvrir un volet plein qui affiche le Communicator unique de l'espace (même adresse
//      que le Navigator), avec un billet à usage unique (60 s) obtenu côté serveur avec le
//      jeton d'identité Google pour un espace réel (jamais le jeton de session dans une URL).
// Aucune logique de calcul ici : le calcul carbone reste dans le module Python.
//
// Le volet n'affiche pas l'iframe Green : le Communicator occupe toute la place à droite,
// le classeur tient à gauche la place du Navigator (règle 0_PRECOGN §5.1).
// Route et champs identiques à compta-copro-addon (POST /api/sheet/embed-ticket, {orgId}).
// Démo publique (DEMO_ORG_ID) : Communicator sans billet.
// ================================================================

const API_BASE = 'https://api.precogn.org';
const TICKET_PATH = '/api/sheet/embed-ticket';
// Module envoyé avec chaque demande de billet et de liste d'espaces (mesure de traction, comme JdB).
const MODULE = 'green';
// Adresse publique du Communicator unique (la même que le Navigator) : pas un secret, écrite ici.
const COMMUNICATOR_URL = 'https://script.google.com/macros/s/AKfycbwCCLsBtsZ0kreKs9VKhVwD2E7in2w2Ov0NyCD-So7dJ9jVTgxdjUpLU6AHtwSGyFXUaQ/exec';
// Identifiant de la démo publique (lecture seule, données fictives, sans billet) : lu dans les propriétés du script, jamais en dur.
const DEMO_ORG_ID = PropertiesService.getScriptProperties().getProperty('DEMO_ORG_ID') || '';
// Démo anglaise (greendemo_en) : pas encore créée ; tant que la propriété est vide, la démo FR sert.
const DEMO_ORG_ID_EN = PropertiesService.getScriptProperties().getProperty('DEMO_ORG_ID_EN') || '';
// Textes du volet : la langue suit celle du compte Google (comme JdB).
const TEXTES = {
  fr: {
    auth: 'Connexion requise ou expirée. Reconnectez-vous depuis l\'accueil.',
    indispo: 'Le service ne répond pas pour le moment. Réessayez dans un instant ; si cela continue, fermez puis rouvrez le panneau (Extensions > Green).',
    aucunEspace: 'Aucun espace Green à afficher : choisissez-en un.',
    sansEspace: 'Organisation Green non renseignée pour cette feuille.',
    echec: 'Impossible d’ouvrir le Communicator.'
  },
  en: {
    auth: 'Sign-in required or expired. Sign in again from the home page.',
    indispo: 'The service is not responding right now. Try again in a moment; if it continues, close and reopen the panel (Extensions > Green).',
    aucunEspace: 'No Green space to show: choose one.',
    sansEspace: 'Green organisation not set for this sheet.',
    echec: 'Could not open the Communicator.'
  }
};
function langue_() {
  return Session.getActiveUserLocale() === 'en' ? 'en' : 'fr';
}

// Appelé à l'ouverture du classeur : crée le menu de l'add-on.
function onOpen(e) {
  SpreadsheetApp.getUi().createAddonMenu()
    .addItem('Ouvrir Green', 'ouvrirPanneau')
    .addToUi();
}

// Sans onInstall, le menu n'apparaît pas à la première installation.
function onInstall(e) {
  onOpen(e);
}

function ouvrirPanneau() {
  const html = HtmlService.createHtmlOutput(panneauHtml_()).setTitle('Green');
  SpreadsheetApp.getUi().showSidebar(html);
}

// Carte de la page d'accueil de l'add-on (panneau latéral Workspace).
function onHomepage(e) {
  const section = CardService.newCardSection()
    .addWidget(CardService.newTextParagraph()
      .setText('Ouvrez le volet Green depuis le menu Extensions.'));
  return CardService.newCardBuilder()
    .setHeader(CardService.newCardHeader().setTitle('Green'))
    .addSection(section)
    .build();
}

/* ---------- API (jeton d'identité Google) ---------- */
function callApi_(method, path, body) {
  const params = {
    method: method,
    muteHttpExceptions: true,
    headers: { Authorization: 'Bearer ' + ScriptApp.getIdentityToken() }
  };
  if (body) {
    params.contentType = 'application/json';
    params.payload = JSON.stringify(body);
  }
  const resp = UrlFetchApp.fetch(API_BASE + path, params);
  let data = {};
  try { data = JSON.parse(resp.getContentText()); } catch (err) { /* corps non JSON */ }
  return { status: resp.getResponseCode(), data: data };
}

// URL du Communicator : fonction pure (testée hors Apps Script). Même forme que jdb-addon.
function buildCommunicatorUrl(base, orgId, ticket, lang) {
  return base + '?orgId=' + encodeURIComponent(orgId) + '&embed=1&ticket=' + encodeURIComponent(ticket) + (lang === 'en' ? '&lang=en' : '');
}

/* ---------- fonctions appelées par la page (google.script.run) ---------- */

// Espace choisi pour cette feuille : celui qui est mémorisé dans le classeur, s'il fait partie
// de la liste de l'utilisateur ; sinon le seul espace de la liste. Sinon, rien (à choisir).
function orgIdCourant_(orgs) {
  const memorise = PropertiesService.getDocumentProperties().getProperty('orgId');
  if (memorise && orgs.indexOf(memorise) !== -1) return memorise;
  return orgs.length === 1 ? orgs[0] : '';
}

// Adresse du Communicator de l'espace : billet neuf à chaque ouverture (60 s, usage unique).
// Espaces : GET /api/sheet/orgs?module=green. Démo publique (DEMO_ORG_ID) : sans billet.
// Retourne { success, url } ou { success: false, message }. Jamais le jeton de session dans l'URL.
function communicatorUrlFor() {
  const T = TEXTES[langue_()];
  const lang = langue_();
  try {
    if (!PropertiesService.getDocumentProperties().getProperty('orgId')) {
      const demo = (lang === 'en' && DEMO_ORG_ID_EN) ? DEMO_ORG_ID_EN : DEMO_ORG_ID;
      if (demo) return { success: true, url: COMMUNICATOR_URL + '?orgId=' + encodeURIComponent(demo) + '&embed=1' + (lang === 'en' ? '&lang=en' : '') };
    }
    const liste = callApi_('get', '/api/sheet/orgs?module=' + encodeURIComponent(MODULE), null);
    if (liste.status !== 200 || !liste.data) {
      const refus = liste.status === 401 || liste.status === 403;
      return { success: false, message: refus ? T.auth : T.indispo };
    }
    const orgs = (liste.data.orgs || []).map(function (o) { return typeof o === 'string' ? o : o.orgId; }).filter(Boolean);
    const orgId = orgIdCourant_(orgs);
    if (!orgId) return { success: false, message: T.aucunEspace };
    const r = callApi_('post', TICKET_PATH, { orgId: orgId, module: MODULE });
    if (r.status !== 200 || !r.data || !r.data.ticket) {
      // Refus d'identité (401/403) : se reconnecter. Toute autre réponse : service indisponible.
      const refus2 = r.status === 401 || r.status === 403;
      return { success: false, message: refus2 ? T.auth : T.indispo };
    }
    return { success: true, url: buildCommunicatorUrl(COMMUNICATOR_URL, orgId, r.data.ticket, lang) };
  } catch (err) {
    return { success: false, message: T.echec };
  }
}

// ── Page du volet ─────────────────────────────────────────────────

// Un seul cadre plein volet : le Communicator, chargé dès l'ouverture.
function panneauHtml_() {
  const css = 'html,body{height:100%;margin:0;font:13px Arial,sans-serif;background:#1c1917;color:#f5f5f4}' +
    '#msg{padding:12px;color:#fbbf24;white-space:pre-wrap}#msg:empty{display:none}' +
    'iframe{border:0;width:100%;height:100%;background:#1c1917}';
  const js = 'function dire(m){document.getElementById("msg").textContent=m||"";}' +
    'google.script.run.withSuccessHandler(function(r){' +
    ' if(!r||!r.success){dire(r&&r.message?r.message:"Erreur");return;}' +
    ' document.getElementById("communicator").src=r.url;})' +
    '.withFailureHandler(function(x){dire(String(x));}).communicatorUrlFor();';
  return '<!DOCTYPE html><html><head><base target="_top"><style>' + css + '</style></head><body>' +
    '<p id="msg"></p><iframe id="communicator" title="Communicator"></iframe>' +
    '<script>' + js + '</script></body></html>';
}
