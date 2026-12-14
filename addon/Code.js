// ================================================================
// Green — add-on Google Sheets.
//
// Rôle :
//   1. ajouter le menu « Green » dans le classeur ;
//   2. ouvrir un volet plein qui affiche le Communicator unique de l'espace (même adresse
//      que le Navigator), avec un billet à usage unique obtenu côté serveur pour un espace
//      réel (jamais le jeton de session dans une URL).
// Aucune logique de calcul ici : le calcul carbone reste dans le module Python.
//
// Le volet n'affiche pas l'iframe Green : le Communicator occupe toute la place à droite,
// le classeur tient à gauche la place du Navigator (règle 0_PRECOGN §5.1).
//
// Route serveur (D1) et règle d'appartenance (D2) : à confirmer. Tant qu'elles ne le sont pas,
// le billet n'est demandé que pour un espace réel ; la démo publique (D3) n'en demande pas.
// ================================================================

const API_URL = 'https://api.precogn.org';
const TICKET_PATH = '/api/sheet/embed-ticket'; // À CONFIRMER (D1)
// Adresse publique du Communicator unique (la même que le Navigator) : pas un secret, écrite ici.
const COMMUNICATOR_URL = 'https://script.google.com/macros/s/AKfycbwCCLsBtsZ0kreKs9VKhVwD2E7in2w2Ov0NyCD-So7dJ9jVTgxdjUpLU6AHtwSGyFXUaQ/exec';
const LANG = 'fr';
// Identifiant de la démo publique (lecture seule, données fictives, sans billet) : lu dans les propriétés du script, jamais en dur.
const DEMO_ORG_ID = PropertiesService.getScriptProperties().getProperty('DEMO_ORG_ID') || '';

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

// ── Appelé par la page du volet (google.script.run) ───────────────

// Espace de la feuille : celui du classeur, sinon la démo publique.
function orgIdCourant_() {
  return PropertiesService.getDocumentProperties().getProperty('orgId') || DEMO_ORG_ID;
}

// Adresse du Communicator de l'espace. Billet neuf à chaque ouverture (60 s, usage unique),
// sauf pour la démo publique. Retourne { success, url } ou { success: false, message }.
// Jamais le jeton de session dans l'URL.
function communicatorUrlFor() {
  try {
    const orgId = orgIdCourant_();
    if (!orgId) return { success: false, message: 'Organisation Green non renseignée pour cette feuille.' };
    let url = COMMUNICATOR_URL + '?orgId=' + encodeURIComponent(orgId) + '&embed=1&compact=1&lang=' + LANG;
    if (!(DEMO_ORG_ID && orgId === DEMO_ORG_ID)) {
      url += '&ticket=' + encodeURIComponent(getTicket_(orgId));
    }
    return { success: true, url: url };
  } catch (err) {
    return { success: false, message: 'Impossible d’ouvrir le Communicator.' };
  }
}

// Billet à usage unique, demandé au serveur avec le jeton d'identité Google.
function getTicket_(orgId) {
  const token = ScriptApp.getIdentityToken();
  const resp = UrlFetchApp.fetch(API_URL + TICKET_PATH, {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + token },
    payload: JSON.stringify({ orgId: orgId }),
    muteHttpExceptions: true
  });
  if (resp.getResponseCode() !== 200) throw new Error('ticket');
  const data = JSON.parse(resp.getContentText());
  if (!data.ticket) throw new Error('ticket');
  return data.ticket;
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
