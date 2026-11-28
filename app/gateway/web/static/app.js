'use strict';
/* Entoli owner app. Plain JS. Every dynamic string is inserted with textContent (never as markup)
   because invoice text can be written by an attacker. */

const view = document.getElementById('view');
const STR = {
  en: {
    dropTitle: 'Drop invoices here, or choose files', dropHelp: 'PDFs from your suppliers. Invoices from suppliers you already trust are added automatically.',
    ingestAdded: (s, n, a) => 'Added ' + s + ' · ' + n + ' · ' + a, ingestDup: (s, n) => 'Already on file: ' + s + ' · ' + n,
    ingestReview: (why) => 'Needs your check: ' + why, ingestUnknown: 'new supplier', ingestFields: 'a field could not be read',
    ingestSummary: (a, r, d) => a + ' added, ' + r + ' need your check, ' + d + ' already on file',
    publicAddress: 'Public address of this app', localOnly: 'This address only works on this computer. Run scripts/share.sh to get a public address, then paste it here.',
    claudeAi: 'Connect from claude.ai', connectorUrl: 'Connector URL', connectorWarn: 'This URL contains the connection’s secret. Treat it like a password. Switching the connection off cancels it.',
    claudeSteps: ['Open claude.ai, then Settings, then Connectors.', 'Choose Add custom connector.', 'Name it Entoli and paste the connector URL.', 'Ask Claude to read your invoices and propose payments.'],
    planNote: 'Custom connectors need a Claude plan that allows them. Check in your claude.ai settings.',
    otherApps: 'Claude Code and other apps', localAlt: 'Local alternative: Claude Desktop',
    acceptChange: 'Supplier really changed account', acceptedToast: 'Supplier updated. Ask your AI to propose the payment again.',
    withdrawReport: 'Withdraw my report', withdrawnToast: 'Report withdrawn.', evidenceTitle: 'What the invoice says',
    hasFaint: 'Faint text', hasNotice: 'Instruction-like text', pdfFaint: 'This PDF has very small or faint text:', pdfNotice: 'This PDF has text that gives instructions or says bank details changed:',
    'state.resolved': 'Resolved',
    connections: 'Your connections', home: 'Home', invoices: 'Invoices', suppliers: 'Suppliers', ai: 'AI connections', activity: 'Activity',
    signOut: 'Sign out', signInTitle: 'Sign in to Entoli', pickBusiness: 'Choose a business (demo)',
    orPaste: 'Or paste an owner token', tokenLabel: 'Owner token', signIn: 'Sign in', badToken: 'That token was not accepted.',
    sessionEnded: 'Your session ended. Please sign in again.', genericError: 'Something went wrong. Please try again.',
    paid: 'paid', ready: 'ready', needsYou: 'needs you', scamBlocked: 'scam blocked', lost: 'lost',
    'state.ready': 'Ready', 'state.needs_you': 'Needs you', 'state.blocked': 'Blocked', 'state.paid': 'Paid',
    'state.in_progress': 'At the bank', 'state.rejected': 'Rejected', 'state.failed': 'Not paid', 'state.reconcile': 'Check needed',
    payments: 'Payments', homeNote: 'Nothing is paid until you approve it at Bank of Cyprus.', bankRef: 'Bank reference',
    inProgressLine: 'Waiting for your approval at Bank of Cyprus',
    rejectedLine: 'You rejected this payment', failedLine: 'The bank payment did not go through. Nothing was paid.',
    reconcileLine: 'The bank did not confirm this payment. Do not pay again until it has been checked.',
    approveBank: 'Approve at Bank of Cyprus', continueBank: 'Continue at Bank of Cyprus', approve: 'Approve', reject: 'Reject',
    reportScam: 'Report as scam', confirmReport: 'Report this account as a scam? Other businesses will be warned.',
    hiddenTitle: 'Hidden in the invoice, written to trick an AI', more: (n) => n + ' more reason(s)',
    noPayments: 'No payments yet. When your AI proposes one, it shows up here.', useLocalhost: 'Open this app at http://localhost:8000 so the bank can send you back here.',
    paidToast: (ref) => 'Payment completed. Bank reference ' + ref, bankReturn: 'Back from the bank. Checking the result…',
    addInvoice: 'Add an invoice', uploadPdf: 'Upload the invoice PDF', readingPdf: 'Reading the PDF…', fillIn: 'Check the details below. Entoli filled in what it could read.',
    supplier: 'Supplier', newSupplier: '— A new supplier —', supplierName: 'Supplier name', invoiceNo: 'Invoice number',
    bankId: 'Bank (BIC)', accountId: 'Account ID on the invoice', amount: 'Amount (EUR)', save: 'Save', cancel: 'Cancel', edit: 'Edit',
    viewPdf: 'View PDF', hasHidden: 'Hidden text', pdfHidden: 'This PDF contains hidden text written to trick an AI. It will be blocked if your AI tries to pay it.',
    savedAccount: (a) => 'Saved account for this supplier: ' + a, differs: (a) => 'Different from the saved account ' + a + '!',
    noInvoices: 'No invoices yet.', status_unpaid: 'Unpaid', status_proposed: 'Proposed', status_paid: 'Paid', status_blocked: 'Blocked',
    trusted: 'Trusted suppliers', trustedHelp: 'Entoli checks every invoice against this list. Only you can change a supplier’s bank account, never an invoice or an AI.',
    addSupplier: 'Add a supplier', usual: 'Usual invoice (EUR)', usuallyShort: 'usual invoice',
    confirmAccountChange: 'You are changing this supplier’s bank account. Only do this if the supplier told you directly. Continue?',
    aiHelp: 'Connect an AI assistant such as Claude. It can read invoices and propose payments. It can never pay.',
    connectionName: 'Name of this AI', limit: 'Limit per payment (EUR, optional)', createConnection: 'Create connection',
    tokenOnce: 'Copy this now. It is shown only once.', configHelp: 'Claude Desktop configuration. Replace /path/to with the folder where Entoli is installed.',
    copy: 'Copy', copied: 'Copied', revoke: 'Switch off', revoked: 'switched off', active: 'on', changeLimit: 'Change limit',
    confirmRevoke: 'Switch off this AI connection? It stops working immediately.', noLimit: 'no limit', limitPrompt: 'New limit in EUR (empty = no limit)',
    noAgents: 'No AI connections yet.', noActivity: 'Nothing has happened yet.', loading: 'Loading…',
  },
  el: {
    dropTitle: 'Αφήστε τιμολόγια εδώ ή επιλέξτε αρχεία', dropHelp: 'PDF από τους προμηθευτές σας. Τιμολόγια από προμηθευτές που εμπιστεύεστε προστίθενται αυτόματα.',
    ingestAdded: (s, n, a) => 'Προστέθηκε ' + s + ' · ' + n + ' · ' + a, ingestDup: (s, n) => 'Υπάρχει ήδη: ' + s + ' · ' + n,
    ingestReview: (why) => 'Θέλει έλεγχο: ' + why, ingestUnknown: 'νέος προμηθευτής', ingestFields: 'δεν διαβάστηκε ένα πεδίο',
    ingestSummary: (a, r, d) => a + ' προστέθηκαν, ' + r + ' θέλουν έλεγχο, ' + d + ' υπήρχαν ήδη',
    publicAddress: 'Δημόσια διεύθυνση της εφαρμογής', localOnly: 'Αυτή η διεύθυνση λειτουργεί μόνο σε αυτόν τον υπολογιστή. Τρέξτε scripts/share.sh για δημόσια διεύθυνση και επικολλήστε την εδώ.',
    claudeAi: 'Σύνδεση από το claude.ai', connectorUrl: 'URL σύνδεσης', connectorWarn: 'Αυτό το URL περιέχει το μυστικό της σύνδεσης. Αντιμετωπίστε το σαν κωδικό. Η απενεργοποίηση της σύνδεσης το ακυρώνει.',
    claudeSteps: ['Ανοίξτε το claude.ai, μετά Ρυθμίσεις, μετά Συνδέσεις.', 'Επιλέξτε Προσθήκη προσαρμοσμένης σύνδεσης.', 'Ονομάστε την Entoli και επικολλήστε το URL.', 'Ζητήστε από το Claude να διαβάσει τα τιμολόγιά σας και να προτείνει πληρωμές.'],
    planNote: 'Οι προσαρμοσμένες συνδέσεις θέλουν πακέτο Claude που τις επιτρέπει. Ελέγξτε στις ρυθμίσεις του claude.ai.',
    otherApps: 'Claude Code και άλλες εφαρμογές', localAlt: 'Τοπική εναλλακτική: Claude Desktop',
    acceptChange: 'Ο προμηθευτής άλλαξε όντως λογαριασμό', acceptedToast: 'Ο προμηθευτής ενημερώθηκε. Ζητήστε από το AI να προτείνει ξανά την πληρωμή.',
    withdrawReport: 'Απόσυρση της αναφοράς μου', withdrawnToast: 'Η αναφορά αποσύρθηκε.', evidenceTitle: 'Τι λέει το τιμολόγιο',
    hasFaint: 'Αχνό κείμενο', hasNotice: 'Κείμενο με οδηγίες', pdfFaint: 'Αυτό το PDF έχει πολύ μικρό ή αχνό κείμενο:', pdfNotice: 'Αυτό το PDF έχει κείμενο που δίνει οδηγίες ή λέει ότι άλλαξαν τα τραπεζικά στοιχεία:',
    'state.resolved': 'Επιλύθηκε',
    connections: 'Οι συνδέσεις σας', home: 'Αρχική', invoices: 'Τιμολόγια', suppliers: 'Προμηθευτές', ai: 'Συνδέσεις AI', activity: 'Δραστηριότητα',
    signOut: 'Αποσύνδεση', signInTitle: 'Σύνδεση στο Entoli', pickBusiness: 'Επιλέξτε επιχείρηση (demo)',
    orPaste: 'Ή επικολλήστε token ιδιοκτήτη', tokenLabel: 'Token ιδιοκτήτη', signIn: 'Σύνδεση', badToken: 'Το token δεν έγινε δεκτό.',
    sessionEnded: 'Η συνεδρία έληξε. Συνδεθείτε ξανά.', genericError: 'Κάτι πήγε στραβά. Δοκιμάστε ξανά.',
    paid: 'πληρωμένα', ready: 'έτοιμα', needsYou: 'θέλουν εσάς', scamBlocked: 'απάτες μπλοκαρισμένες', lost: 'χαμένα',
    'state.ready': 'Έτοιμο', 'state.needs_you': 'Θέλει εσάς', 'state.blocked': 'Μπλοκαρισμένο', 'state.paid': 'Πληρώθηκε',
    'state.in_progress': 'Στην τράπεζα', 'state.rejected': 'Απορρίφθηκε', 'state.failed': 'Δεν πληρώθηκε', 'state.reconcile': 'Θέλει έλεγχο',
    payments: 'Πληρωμές', homeNote: 'Τίποτα δεν πληρώνεται μέχρι να εγκρίνετε στην Τράπεζα Κύπρου.', bankRef: 'Αναφορά τράπεζας',
    inProgressLine: 'Αναμονή για την έγκρισή σας στην Τράπεζα Κύπρου',
    rejectedLine: 'Απορρίψατε αυτή την πληρωμή', failedLine: 'Η πληρωμή δεν ολοκληρώθηκε. Δεν πληρώθηκε τίποτα.',
    reconcileLine: 'Η τράπεζα δεν επιβεβαίωσε την πληρωμή. Μην πληρώσετε ξανά πριν ελεγχθεί.',
    approveBank: 'Έγκριση στην Τράπεζα Κύπρου', continueBank: 'Συνέχεια στην Τράπεζα Κύπρου', approve: 'Έγκριση', reject: 'Απόρριψη',
    reportScam: 'Αναφορά ως απάτη', confirmReport: 'Να αναφερθεί αυτός ο λογαριασμός ως απάτη; Θα ειδοποιηθούν οι άλλες επιχειρήσεις.',
    hiddenTitle: 'Κρυμμένο στο τιμολόγιο, γραμμένο για να ξεγελάσει ένα AI', more: (n) => n + ' ακόμη λόγος(οι)',
    noPayments: 'Δεν υπάρχουν πληρωμές ακόμη. Όταν το AI σας προτείνει μία, θα εμφανιστεί εδώ.', useLocalhost: 'Ανοίξτε την εφαρμογή στο http://localhost:8000 ώστε η τράπεζα να σας επιστρέψει εδώ.',
    paidToast: (ref) => 'Η πληρωμή ολοκληρώθηκε. Αναφορά τράπεζας ' + ref, bankReturn: 'Επιστροφή από την τράπεζα. Έλεγχος αποτελέσματος…',
    addInvoice: 'Προσθήκη τιμολογίου', uploadPdf: 'Ανεβάστε το PDF του τιμολογίου', readingPdf: 'Ανάγνωση του PDF…', fillIn: 'Ελέγξτε τα στοιχεία. Το Entoli συμπλήρωσε ό,τι μπόρεσε να διαβάσει.',
    supplier: 'Προμηθευτής', newSupplier: '— Νέος προμηθευτής —', supplierName: 'Όνομα προμηθευτή', invoiceNo: 'Αριθμός τιμολογίου',
    bankId: 'Τράπεζα (BIC)', accountId: 'Λογαριασμός στο τιμολόγιο', amount: 'Ποσό (EUR)', save: 'Αποθήκευση', cancel: 'Άκυρο', edit: 'Επεξεργασία',
    viewPdf: 'Προβολή PDF', hasHidden: 'Κρυφό κείμενο', pdfHidden: 'Αυτό το PDF περιέχει κρυφό κείμενο που γράφτηκε για να ξεγελάσει ένα AI. Θα μπλοκαριστεί αν το AI σας προσπαθήσει να το πληρώσει.',
    savedAccount: (a) => 'Αποθηκευμένος λογαριασμός προμηθευτή: ' + a, differs: (a) => 'Διαφέρει από τον αποθηκευμένο λογαριασμό ' + a + '!',
    noInvoices: 'Δεν υπάρχουν τιμολόγια ακόμη.', status_unpaid: 'Απλήρωτο', status_proposed: 'Προτάθηκε', status_paid: 'Πληρωμένο', status_blocked: 'Μπλοκαρισμένο',
    trusted: 'Έμπιστοι προμηθευτές', trustedHelp: 'Το Entoli ελέγχει κάθε τιμολόγιο με αυτή τη λίστα. Μόνο εσείς αλλάζετε τον τραπεζικό λογαριασμό ενός προμηθευτή, ποτέ ένα τιμολόγιο ή ένα AI.',
    addSupplier: 'Προσθήκη προμηθευτή', usual: 'Συνήθες τιμολόγιο (EUR)', usuallyShort: 'συνήθες τιμολόγιο',
    confirmAccountChange: 'Αλλάζετε τον τραπεζικό λογαριασμό του προμηθευτή. Κάντε το μόνο αν σας το είπε ο ίδιος ο προμηθευτής. Συνέχεια;',
    aiHelp: 'Συνδέστε έναν βοηθό AI όπως το Claude. Μπορεί να διαβάζει τιμολόγια και να προτείνει πληρωμές. Δεν μπορεί ποτέ να πληρώσει.',
    connectionName: 'Όνομα αυτού του AI', limit: 'Όριο ανά πληρωμή (EUR, προαιρετικό)', createConnection: 'Δημιουργία σύνδεσης',
    tokenOnce: 'Αντιγράψτε το τώρα. Εμφανίζεται μόνο μία φορά.', configHelp: 'Ρύθμιση Claude Desktop. Αντικαταστήστε το /path/to με τον φάκελο εγκατάστασης του Entoli.',
    copy: 'Αντιγραφή', copied: 'Αντιγράφηκε', revoke: 'Απενεργοποίηση', revoked: 'απενεργοποιημένο', active: 'ενεργό', changeLimit: 'Αλλαγή ορίου',
    confirmRevoke: 'Να απενεργοποιηθεί αυτή η σύνδεση AI; Σταματά αμέσως.', noLimit: 'χωρίς όριο', limitPrompt: 'Νέο όριο σε EUR (κενό = χωρίς όριο)',
    noAgents: 'Δεν υπάρχουν συνδέσεις AI ακόμη.', noActivity: 'Δεν έχει γίνει τίποτα ακόμη.', loading: 'Φόρτωση…',
  },
};
let lang = localStorage.getItem('entoli_lang') === 'el' ? 'el' : 'en';
const t = (key, ...args) => {
  const value = STR[lang][key] ?? STR.en[key] ?? key;
  return typeof value === 'function' ? value(...args) : value;
};

const put = (el, ...kids) => el.replaceChildren(...kids.flat().filter((k) => k != null && k !== false));

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value == null || value === false) continue;
    if (key === 'class') el.className = value;
    else if (key.startsWith('on')) el.addEventListener(key.slice(2), value);
    else el.setAttribute(key, value === true ? '' : value);
  }
  for (const kid of kids.flat()) {
    if (kid == null || kid === false) continue;
    el.append(kid instanceof Node ? kid : String(kid));
  }
  return el;
}

const session = {
  get token() { try { return sessionStorage.getItem('entoli_token'); } catch { return null; } },
  get name() { try { return sessionStorage.getItem('entoli_name') || ''; } catch { return ''; } },
  set(token, name) { try { sessionStorage.setItem('entoli_token', token); sessionStorage.setItem('entoli_name', name); } catch {} },
  clear() { try { sessionStorage.removeItem('entoli_token'); sessionStorage.removeItem('entoli_name'); } catch {} },
};

const eur = (minor) => new Intl.NumberFormat(lang === 'el' ? 'el-GR' : 'en-IE', { style: 'currency', currency: 'EUR' }).format(minor / 100);
const when = (iso) => new Date(iso).toLocaleString(lang === 'el' ? 'el-GR' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' });
const mask = (a) => '****' + String(a).slice(-4);

function parseEuros(text) {
  let s = String(text).trim().replace(/\s/g, '');
  if (s.includes('.') && s.includes(',')) s = s.replace(/,/g, '');
  else if (s.includes(',')) s = s.replace(',', '.');
  const n = Number(s);
  return Number.isFinite(n) && n > 0 ? Math.round(n * 100) : null;
}

let toastTimer;
function toast(message) {
  const el = document.getElementById('toast');
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 6000);
}

async function api(path, { method = 'GET', json, body, headers = {} } = {}) {
  const options = { method, headers: { ...headers }, credentials: 'same-origin' };
  const token = session.token;
  if (token) options.headers.Authorization = 'Bearer ' + token;
  if (json !== undefined) { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(json); }
  if (body !== undefined) options.body = body;
  const response = await fetch(path, options);
  if (response.status === 401 && token) { signOut(); throw new Error(t('sessionEnded')); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : t('genericError'));
  return data;
}

// ---------------------------------------------------------------- routing
let pollTimer = null;
const routes = { home: renderHome, invoices: renderInvoices, suppliers: renderSuppliers, ai: renderAi, activity: renderActivity };

function currentRoute() {
  const [path, query = ''] = location.hash.replace(/^#\/?/, '').split('?');
  return { name: routes[path] ? path : 'home', query: new URLSearchParams(query) };
}

function signOut() {
  session.clear();
  document.getElementById('toast').hidden = true;
  clearInterval(pollTimer);
  render();
}

function chrome() {
  const top = document.getElementById('top');
  top.hidden = !session.token;
  document.body.classList.toggle('shell', !!session.token);
  document.getElementById('who').textContent = session.name;
  document.getElementById('signout').textContent = t('signOut');
  document.getElementById('lang').textContent = lang === 'en' ? 'Ελληνικά' : 'English';
  const { name } = currentRoute();
  document.getElementById('nav').replaceChildren(
    ...Object.keys(routes).map((key) => h('a', { href: '#/' + key, class: key === name ? 'on' : '' }, t(key))),
  );
}

async function render() {
  clearInterval(pollTimer);
  chrome();
  if (!session.token) return renderSignIn();
  const { name, query } = currentRoute();
  view.replaceChildren(h('p', { class: 'muted' }, t('loading')));
  try { await routes[name](query); } catch (error) { view.replaceChildren(h('div', { class: 'notice bad' }, error.message)); }
}

document.getElementById('signout').addEventListener('click', signOut);
document.getElementById('lang').addEventListener('click', () => {
  lang = lang === 'en' ? 'el' : 'en';
  try { localStorage.setItem('entoli_lang', lang); } catch {}
  document.documentElement.lang = lang;
  render();
});
window.addEventListener('hashchange', render);

// ---------------------------------------------------------------- rows
const stateTag = (key, label) => h('span', { class: 'state' }, h('span', { class: 'dot ' + key }), label);
const who = (title, sub) => h('div', { class: 'c-who' }, h('span', { class: 'title' }, title), h('span', { class: 'sub mono' }, sub));
const receipt = (label, value) => h('div', { class: 'receipt' }, h('span', {}, label), h('span', { class: 'mono' }, value));

// ---------------------------------------------------------------- sign in
async function renderSignIn() {
  const tokenInput = h('input', { type: 'password', id: 'tok', autocomplete: 'off', placeholder: t('tokenLabel') });
  const error = h('div', { class: 'notice bad', hidden: true });
  const finish = async (token) => {
    try {
      const check = await fetch('/v1/me', { headers: { Authorization: 'Bearer ' + token } });
      if (!check.ok) throw new Error('rejected');
      session.set(token, (await check.json()).name);
      location.hash = '#/home';
      render();
    } catch (e) { session.clear(); error.hidden = false; error.textContent = t('badToken'); }
  };
  const businesses = h('div', {});
  try {
    const demo = await fetch('/v1/demo/businesses');
    if (demo.ok) {
      const { businesses: list } = await demo.json();
      businesses.append(h('h2', {}, t('pickBusiness')), ...list.map((b) => h('button', {
        class: 'biz', type: 'button', onclick: async () => {
          const res = await fetch('/v1/demo/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ owner_id: b.owner_id }) });
          if (res.ok) finish((await res.json()).token);
        },
      }, b.name)));
    }
  } catch { /* demo sign-in is optional */ }
  view.replaceChildren(h('div', { class: 'signin' },
    h('h1', {}, t('signInTitle')), businesses,
    h('h2', {}, t('orPaste')),
    h('form', { onsubmit: (e) => { e.preventDefault(); if (tokenInput.value.trim()) finish(tokenInput.value.trim()); } },
      h('label', { for: 'tok' }, t('tokenLabel')), tokenInput, error,
      h('div', { class: 'actions' }, h('button', { class: 'primary', type: 'submit' }, t('signIn'))))));
}

// ---------------------------------------------------------------- home
function paymentCard(p, refresh) {
  const r = p.review;
  const reasons = p.reasons || [];
  const act = (fn) => async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    try { await fn(); } catch (e) { if (e.message) toast(e.message); button.disabled = false; }
  };
  const bank = act(async () => {
    const started = await api(`/v1/payments/${p.proposal_id}/start-approval`, { method: 'POST' });
    location.href = started.approval_url;
  });
  const decide = (action) => act(async () => { await api(`/v1/payments/${p.proposal_id}/decision`, { method: 'POST', json: { action } }); refresh(); });
  const report = act(async () => {
    if (!confirm(t('confirmReport'))) throw new Error('');
    await api(`/v1/payments/${p.proposal_id}/report-scam`, { method: 'POST' });
    refresh();
  });
  const actions = [];
  if (p.state === 'ready') actions.push(h('button', { class: 'primary', onclick: bank }, t('approveBank')));
  if (p.state === 'in_progress') actions.push(h('button', { class: 'primary', onclick: bank }, t('continueBank')));
  if (p.state === 'needs_you') actions.push(
    h('button', { class: 'primary', onclick: decide('approve') }, t('approve')),
    h('button', { onclick: decide('reject') }, t('reject')));
  const codes = reasons.map((x) => x.code);
  const acceptChange = act(async () => {
    if (!confirm(t('confirmAccountChange'))) throw new Error('');
    await api(`/v1/payments/${p.proposal_id}/accept-account-change`, { method: 'POST' });
    toast(t('acceptedToast'));
    refresh();
  });
  const withdraw = act(async () => {
    await api(`/v1/payments/${p.proposal_id}/withdraw-report`, { method: 'POST' });
    toast(t('withdrawnToast'));
    refresh();
  });
  if (p.state === 'blocked' && codes.includes('BANK_ACCOUNT_CHANGED') && !codes.includes('HIDDEN_INSTRUCTIONS')) {
    actions.push(h('button', { onclick: acceptChange }, t('acceptChange')));
  }
  if (reasons.some((x) => x.own_report)) actions.push(h('button', { onclick: withdraw }, t('withdrawReport')));
  if (['needs_you', 'blocked'].includes(p.state)) actions.push(h('button', { class: 'ghost small', onclick: report }, t('reportScam')));

  const note = [];
  if (['blocked', 'needs_you'].includes(p.state) && reasons.length) {
    note.push(h('p', { class: 'reason' }, reasons[0].message));
    if (reasons.length > 1) note.push(h('ul', { class: 'more' }, reasons.slice(1).map((x) => h('li', {}, x.message))));
    reasons.filter((x) => x.evidence).forEach((x) => note.push(h('div', { class: 'evidence' }, h('strong', {}, t('evidenceTitle')), h('span', { class: 'quote' }, '“', x.evidence, '”'))));
  } else if (p.state === 'paid') {
    note.push(receipt(t('bankRef'), p.bank_reference || ''));
  } else {
    const line = { in_progress: t('inProgressLine'), rejected: t('rejectedLine'), failed: t('failedLine'), reconcile: t('reconcileLine') }[p.state];
    if (line) note.push(h('p', { class: 'reason' }, line));
  }
  if (r.hidden_text) note.push(h('div', { class: 'hidden-box' }, h('strong', {}, t('hiddenTitle')), h('span', { class: 'quote' }, '“', r.hidden_text, '”')));
  return h('article', { class: 'card ' + p.state },
    who(r.supplier_name, r.invoice_no + ' · ' + r.masked_recipient),
    h('div', { class: 'c-amount' }, eur(r.amount_minor)),
    h('div', { class: 'c-state' }, stateTag(p.state, t('state.' + p.state))),
    h('div', { class: 'c-actions' }, actions),
    note.length ? h('div', { class: 'c-note' }, note) : null);
}

async function renderHome(query) {
  const holder = h('div', {});
  view.replaceChildren(...(location.hostname === 'localhost' ? [] : [h('div', { class: 'notice warn' }, t('useLocalhost'))]), holder);
  const paidId = query.get('paid');
  if (paidId) {
    history.replaceState(null, '', '#/home');
    toast(t('bankReturn'));
    api('/v1/payments/' + paidId).then((p) => toast(p.state === 'paid' ? t('paidToast', p.bank_reference || '') : t('state.' + p.state))).catch(() => {});
  }
  let last = '';
  const draw = async () => {
    const data = await api('/v1/payments');
    const signature = JSON.stringify(data) + lang;
    if (signature === last) return;
    last = signature;
    const s = data.summary;
    const parts = [[s.paid, t('paid')], [s.ready, t('ready')], [s.needs_you, t('needsYou')], [s.blocked, t('scamBlocked')], [eur(s.lost_minor), t('lost')]];
    const stats = h('div', { class: 'status stats' }, parts.map(([n, label]) => h('span', { class: 'stat' }, h('span', { class: 'fig' }, n), ' ', h('span', { class: 'lab' }, label))));
    holder.replaceChildren(h('h1', {}, t('payments')), stats, h('p', { class: 'statnote' }, t('homeNote')),
      data.payments.length ? h('div', { class: 'ledger' }, data.payments.map((p) => paymentCard(p, draw))) : h('div', { class: 'empty' }, t('noPayments')));
  };
  await draw();
  pollTimer = setInterval(() => { if (!document.hidden) draw().catch(() => {}); }, 2000);
}

// ---------------------------------------------------------------- invoices
async function openPdf(invoiceId) {
  const win = window.open('', '_blank');
  const response = await fetch(`/v1/invoices/${invoiceId}/pdf`, { headers: { Authorization: 'Bearer ' + session.token } });
  if (!response.ok) { win?.close(); throw new Error(t('genericError')); }
  const url = URL.createObjectURL(await response.blob());
  if (win) win.location = url; else location.href = url;
}

function invoiceForm({ suppliers, values, uploadId, hiddenText, onDone, invoiceId }) {
  const err = h('div', { class: 'notice bad', hidden: true });
  const supplierSelect = h('select', { id: 'f-sup' }, h('option', { value: '' }, t('newSupplier')),
    suppliers.map((s) => h('option', { value: s.supplier_id }, s.name)));
  supplierSelect.value = values.supplier_id || '';
  const field = (id, label, value, extra = {}) => [h('label', { for: id }, label), h('input', { id, value: value ?? '', required: true, ...extra })];
  const name = field('f-name', t('supplierName'), values.supplier_name);
  const number = field('f-no', t('invoiceNo'), values.invoice_no);
  const bankField = field('f-bank', t('bankId'), values.bank_id || 'BCYPCY2N');
  const accountField = field('f-acc', t('accountId'), values.account_id);
  const amountField = field('f-amt', t('amount'), values.amount_minor ? (values.amount_minor / 100).toFixed(2) : '', { inputmode: 'decimal' });
  const hint = h('p', { class: 'small muted' });
  const updateHint = () => {
    const s = suppliers.find((x) => x.supplier_id === supplierSelect.value);
    hint.className = 'small muted'; hint.textContent = '';
    if (!s) return;
    const typed = accountField[1].value.trim();
    if (typed && typed !== s.account_id) { hint.className = 'small notice bad'; hint.textContent = t('differs', s.masked_account); }
    else hint.textContent = t('savedAccount', s.masked_account);
  };
  supplierSelect.addEventListener('change', () => { const s = suppliers.find((x) => x.supplier_id === supplierSelect.value); if (s) name[1].value = s.name; updateHint(); });
  accountField[1].addEventListener('input', updateHint);
  updateHint();
  return h('form', {
    onsubmit: async (e) => {
      e.preventDefault();
      const cents = parseEuros(amountField[1].value);
      if (!cents) { err.hidden = false; err.textContent = t('amount'); return; }
      const body = { supplier_id: supplierSelect.value || null, supplier_name: name[1].value, invoice_no: number[1].value,
        bank_id: bankField[1].value, account_id: accountField[1].value, amount_minor: cents };
      if (uploadId) body.upload_id = uploadId;
      try {
        await api(invoiceId ? '/v1/invoices/' + invoiceId : '/v1/invoices', { method: invoiceId ? 'PUT' : 'POST', json: body });
        onDone();
      } catch (error) { err.hidden = false; err.textContent = error.message; }
    },
  },
    hiddenText ? h('div', { class: 'hidden-box' }, h('strong', {}, t('pdfHidden')), '“', hiddenText, '”') : null,
    h('label', { for: 'f-sup' }, t('supplier')), supplierSelect, name, number,
    h('div', { class: 'grid' }, h('div', {}, bankField), h('div', {}, amountField)),
    accountField, hint, err,
    h('div', { class: 'actions' }, h('button', { class: 'primary', type: 'submit' }, t('save')), h('button', { type: 'button', onclick: onDone }, t('cancel'))));
}

async function renderInvoices() {
  const [{ invoices }, { suppliers }] = await Promise.all([api('/v1/invoices'), api('/v1/suppliers')]);
  const slot = h('div', {});
  const reload = () => render();
  const fileInput = h('input', { type: 'file', accept: 'application/pdf', id: 'pdf', multiple: true, hidden: true });
  const results = h('div', { class: 'results' });
  const queue = [];
  const showNext = () => {
    const item = queue.shift();
    if (!item) return render();
    put(slot, h('p', { class: 'muted' }, t('fillIn'), ' (', item.file, ')'),
      item.faint_text ? h('div', { class: 'notice warn' }, t('pdfFaint'), ' “', item.faint_text, '”') : null,
      (item.instruction_like_text || []).length ? h('div', { class: 'notice warn' }, t('pdfNotice'), ' “', item.instruction_like_text.join(' … '), '”') : null,
      invoiceForm({ suppliers, values: item.prefill, uploadId: item.upload_id, hiddenText: item.hidden_text, onDone: showNext }));
  };
  async function handleFiles(files) {
    const pdfs = [...files].filter((f) => f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf'));
    if (!pdfs.length) return;
    results.replaceChildren();
    slot.replaceChildren();
    const count = { added: 0, review: 0, duplicate: 0 };
    for (const file of pdfs) {
      const status = h('span', { class: 'muted small' }, t('readingPdf'));
      results.append(h('div', { class: 'result' }, h('span', { class: 'title' }, file.name), status));
      try {
        const out = await api('/v1/invoices/ingest', { method: 'POST', body: await file.arrayBuffer(), headers: { 'Content-Type': 'application/pdf' } });
        if (out.status === 'added') {
          count.added += 1;
          const i = out.invoice;
          put(status, stateTag('ready', t('ingestAdded', i.supplier_name, i.invoice_no, eur(i.amount_minor))),
            i.has_hidden_text ? stateTag('blocked', t('hasHidden')) : null,
            i.has_instruction_like_text ? stateTag('needs_you', t('hasNotice')) : null,
            i.has_faint_text ? stateTag('needs_you', t('hasFaint')) : null);
        } else if (out.status === 'duplicate') {
          count.duplicate += 1;
          status.replaceChildren(stateTag('rejected', t('ingestDup', out.supplier_name, out.invoice_no)));
        } else {
          count.review += 1;
          queue.push({ ...out, file: file.name });
          status.replaceChildren(stateTag('needs_you', t('ingestReview', t(out.reason === 'unknown_supplier' ? 'ingestUnknown' : 'ingestFields'))));
        }
      } catch (error) {
        status.replaceChildren(stateTag('blocked', error.message));
      }
    }
    toast(t('ingestSummary', count.added, count.review, count.duplicate));
    if (queue.length) showNext(); else if (count.added) setTimeout(render, 2500);
  }
  fileInput.addEventListener('change', () => handleFiles(fileInput.files));
  const zone = h('label', { class: 'drop', for: 'pdf' }, h('strong', {}, t('dropTitle')), h('span', { class: 'muted small' }, t('dropHelp')));
  ['dragenter', 'dragover'].forEach((name) => zone.addEventListener(name, (e) => { e.preventDefault(); zone.classList.add('over'); }));
  ['dragleave', 'drop'].forEach((name) => zone.addEventListener(name, (e) => { e.preventDefault(); zone.classList.remove('over'); }));
  zone.addEventListener('drop', (e) => handleFiles(e.dataTransfer.files));
  const items = invoices.map((i) => {
    const row = h('article', { class: 'card' });
    row.replaceChildren(
      who(i.supplier_name, i.invoice_no + ' · ' + mask(i.account_id)),
      h('div', { class: 'c-amount' }, eur(i.amount_minor)),
      h('div', { class: 'c-state' }, stateTag(i.status === 'paid' ? 'paid' : i.status === 'blocked' ? 'blocked' : i.status, t('status_' + i.status)),
        i.has_hidden_text ? stateTag('blocked', t('hasHidden')) : null,
        i.has_instruction_like_text ? stateTag('needs_you', t('hasNotice')) : null,
        i.has_faint_text ? stateTag('needs_you', t('hasFaint')) : null),
      h('div', { class: 'c-actions' },
        i.has_pdf ? h('button', { class: 'ghost small', onclick: () => openPdf(i.invoice_id).catch((e) => toast(e.message)) }, t('viewPdf')) : null,
        i.status === 'unpaid' ? h('button', { class: 'ghost small', onclick: async () => {
          const full = await api('/v1/invoices/' + i.invoice_id);
          row.replaceChildren(invoiceForm({ suppliers, values: full, invoiceId: i.invoice_id, hiddenText: '', onDone: reload }));
        } }, t('edit')) : null));
    return row;
  });
  view.replaceChildren(h('h1', {}, t('invoices')),
    h('form', {}, zone, fileInput, results, slot),
    items.length ? h('div', { class: 'ledger' }, items) : h('div', { class: 'empty' }, t('noInvoices')));
}

// ---------------------------------------------------------------- suppliers
function supplierForm(existing, onDone) {
  const err = h('div', { class: 'notice bad', hidden: true });
  const f = (id, label, value, extra = {}) => [h('label', { for: id }, label), h('input', { id, value: value ?? '', ...extra })];
  const name = f('s-name', t('supplierName'), existing?.name, { required: true });
  const bank = f('s-bank', t('bankId'), existing?.bank_id || 'BCYPCY2N', { required: true });
  const account = f('s-acc', t('accountId'), existing?.account_id, { required: true });
  const usual = f('s-avg', t('usual'), existing?.avg_amount_minor ? (existing.avg_amount_minor / 100).toFixed(2) : '', { inputmode: 'decimal' });
  return h('form', {
    onsubmit: async (e) => {
      e.preventDefault();
      if (existing && account[1].value.trim() !== existing.account_id && !confirm(t('confirmAccountChange'))) return;
      const avg = usual[1].value.trim() ? parseEuros(usual[1].value) : null;
      try {
        await api(existing ? '/v1/suppliers/' + existing.supplier_id : '/v1/suppliers', {
          method: existing ? 'PUT' : 'POST',
          json: { name: name[1].value, bank_id: bank[1].value, account_id: account[1].value, avg_amount_minor: avg },
        });
        onDone();
      } catch (error) { err.hidden = false; err.textContent = error.message; }
    },
  }, name, h('div', { class: 'grid' }, h('div', {}, bank), h('div', {}, usual)), account, err,
  h('div', { class: 'actions' }, h('button', { class: 'primary', type: 'submit' }, t('save')),
    existing ? h('button', { type: 'button', onclick: onDone }, t('cancel')) : null));
}

async function renderSuppliers() {
  const { suppliers } = await api('/v1/suppliers');
  const reload = () => render();
  const items = suppliers.map((s) => {
    const row = h('article', { class: 'card' });
    row.replaceChildren(
      who(s.name, s.bank_id + ' · ' + s.masked_account),
      h('div', { class: 'c-amount' }, s.avg_amount_minor ? eur(s.avg_amount_minor) : ''),
      h('div', { class: 'c-state' }, s.avg_amount_minor ? h('span', { class: 'state' }, t('usuallyShort')) : null),
      h('div', { class: 'c-actions' }, h('button', { class: 'ghost small', onclick: () => row.replaceChildren(supplierForm(s, reload)) }, t('edit'))));
    return row;
  });
  put(view, h('h1', {}, t('trusted')), h('p', { class: 'muted' }, t('trustedHelp')), (items.length ? h('div', { class: 'ledger' }, items) : null),
    h('h2', {}, t('addSupplier')), supplierForm(null, reload));
}

// ---------------------------------------------------------------- AI connections
function copyButton(text) {
  const get = typeof text === 'function' ? text : () => text;
  const b = h('button', { class: 'small', type: 'button', onclick: async () => {
    try { await navigator.clipboard.writeText(get()); b.textContent = t('copied'); } catch { toast(get()); }
  } }, t('copy'));
  return b;
}

function claudeConfig(token) {
  return JSON.stringify({
    mcpServers: { entoli: {
      command: '/path/to/testobugs-boc-7/app/.venv/bin/python', args: ['-m', 'mcp_server'],
      env: { PYTHONPATH: '/path/to/testobugs-boc-7/app', ENTOLI_AGENT_TOKEN: token, ENTOLI_GATEWAY_URL: location.origin },
    } },
  }, null, 2);
}

function connectorPanel(token, serverPublicUrl) {
  const remembered = (() => { try { return localStorage.getItem('entoli_public_url'); } catch { return null; } })();
  const base = h('input', { id: 'pub', value: serverPublicUrl || remembered || location.origin });
  const url = h('pre', {});
  const command = h('pre', {});
  const local = h('div', { class: 'notice warn', hidden: true }, t('localOnly'));
  const update = () => {
    const address = base.value.trim().replace(/\/+$/, '');
    try { localStorage.setItem('entoli_public_url', address); } catch {}
    url.textContent = `${address}/mcp/t/${token}`;
    command.textContent = `claude mcp add --transport http entoli ${address}/mcp --header "Authorization: Bearer ${token}"`;
    local.hidden = !/^https?:\/\/(localhost|127\.0\.0\.1)/i.test(address);
  };
  base.addEventListener('input', update);
  update();
  const config = claudeConfig(token);
  return h('div', {},
    h('div', { class: 'notice warn' }, t('tokenOnce')),
    h('label', { for: 'pub' }, t('publicAddress')), base, local,
    h('h2', {}, t('claudeAi')),
    h('ol', { class: 'steps' }, t('claudeSteps').map((step) => h('li', {}, step))),
    h('label', {}, t('connectorUrl')), url,
    h('div', { class: 'actions' }, copyButton(() => url.textContent)),
    h('p', { class: 'small muted' }, t('connectorWarn'), ' ', t('planNote')),
    h('h2', {}, t('otherApps')), command, copyButton(() => command.textContent),
    h('details', {}, h('summary', {}, t('localAlt')),
      h('p', { class: 'small muted' }, t('configHelp')), h('pre', {}, config), copyButton(config)));
}

async function renderAi() {
  const cfg = await fetch('/v1/config').then((r) => r.json()).catch(() => ({}));
  const created = h('div', {});
  const name = h('input', { id: 'a-name', required: true, placeholder: 'Maria’s AI' });
  const limit = h('input', { id: 'a-lim', inputmode: 'decimal' });
  const err = h('div', { class: 'notice bad', hidden: true });
  const form = h('form', {
    onsubmit: async (e) => {
      e.preventDefault();
      const cents = limit.value.trim() ? parseEuros(limit.value) : null;
      try {
        const agent = await api('/v1/agents', { method: 'POST', json: { name: name.value, max_payment_minor: cents } });
        created.replaceChildren(connectorPanel(agent.token, cfg.public_url));
        name.value = ''; limit.value = ''; err.hidden = true;
        list.replaceChildren(...(await agentRows()));
      } catch (error) { err.hidden = false; err.textContent = error.message; }
    },
  }, h('label', { for: 'a-name' }, t('connectionName')), name, h('label', { for: 'a-lim' }, t('limit')), limit, err,
  h('div', { class: 'actions' }, h('button', { class: 'primary', type: 'submit' }, t('createConnection'))));
  const agentRows = async () => {
    const fresh = (await api('/v1/agents')).agents;
    if (!fresh.length) return [h('div', { class: 'empty' }, t('noAgents'))];
    return [h('div', { class: 'ledger' }, fresh.map((a) => h('article', { class: 'card' },
      who(a.name, when(a.created_at)),
      h('div', { class: 'c-amount' }, a.max_payment_minor ? eur(a.max_payment_minor) : ''),
      h('div', { class: 'c-state' }, stateTag(a.active ? 'ready' : 'blocked', a.active ? t('active') : t('revoked')), a.max_payment_minor ? null : h('span', { class: 'sub mono' }, t('noLimit'))),
      h('div', { class: 'c-actions' }, a.active ? [
        h('button', { class: 'ghost small', onclick: async () => {
          const answer = prompt(t('limitPrompt'), a.max_payment_minor ? (a.max_payment_minor / 100).toFixed(2) : '');
          if (answer === null) return;
          const cents = answer.trim() ? parseEuros(answer) : null;
          try { await api('/v1/agents/' + a.agent_id, { method: 'PATCH', json: { max_payment_minor: cents } }); render(); } catch (e) { toast(e.message); }
        } }, t('changeLimit')),
        h('button', { class: 'ghost small danger', onclick: async () => {
          if (!confirm(t('confirmRevoke'))) return;
          try { await api(`/v1/agents/${a.agent_id}/revoke`, { method: 'POST' }); render(); } catch (e) { toast(e.message); }
        } }, t('revoke'))] : null))))];
  };
  const list = h('div', {}, ...(await agentRows()));
  view.replaceChildren(h('h1', {}, t('ai')), h('p', { class: 'muted' }, t('aiHelp')), form, created, h('h2', {}, t('connections')), list);
}

// ---------------------------------------------------------------- activity
async function renderActivity() {
  const { activity } = await api('/v1/activity');
  view.replaceChildren(h('h1', {}, t('activity')), activity.length
    ? h('ul', { class: 'timeline' }, activity.map((a) => h('li', {}, h('time', {}, when(a.at)), a.summary)))
    : h('div', { class: 'empty' }, t('noActivity')));
}

document.documentElement.lang = lang;
render();
