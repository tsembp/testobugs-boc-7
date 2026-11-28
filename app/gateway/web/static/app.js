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
    acceptChange: 'Supplier really changed account', acceptedToast: 'Supplier updated. Ask your AI to propose the payment again.',
    withdrawReport: 'Withdraw my report', withdrawnToast: 'Report withdrawn.', evidenceTitle: 'What the invoice says',
    hasFaint: 'Faint text', hasNotice: 'Instruction-like text', pdfFaint: 'This PDF has very small or faint text:',
    pdfNotice: 'This PDF has text that gives instructions or says bank details changed:', 'state.resolved': 'Resolved',
    faintNote: 'Some text is very small or faint. Read it before paying.', activeNote: 'The PDF carries attachments or scripts.',
    publicAddress: 'Public address of this app', localOnly: 'This address only works on this computer. Run scripts/share.sh to get a public address, then paste it here.',
    claudeAi: 'Connect from claude.ai', connectorUrl: 'Connector URL', connectorWarn: 'This URL contains the connection’s secret. Treat it like a password. Switching the connection off cancels it.',
    claudeSteps: ['Open claude.ai, then Settings, then Connectors.', 'Choose Add custom connector.', 'Name it Entoli and paste the connector URL.', 'Ask Claude to read your invoices and propose payments.'],
    planNote: 'Custom connectors need a Claude plan that allows them. Check in your claude.ai settings.',
    otherApps: 'Claude Code and other apps', localAlt: 'Local alternative: Claude Desktop',
    connections: 'Your connections', home: 'Home', invoices: 'Invoices', suppliers: 'Suppliers', ai: 'AI connections', activity: 'Activity',
    signOut: 'Sign out', signInTitle: 'Sign in to Entoli', pickBusiness: 'Choose a business (demo)',
    orPaste: 'Or paste an owner token', tokenLabel: 'Owner token', signIn: 'Sign in', badToken: 'That token was not accepted.',
    sessionEnded: 'Your session ended. Please sign in again.', genericError: 'Something went wrong. Please try again.',
    paid: 'paid', ready: 'ready', needsYou: 'needs you', scamBlocked: 'scam blocked', lost: 'lost',
    'state.ready': 'Ready', 'state.needs_you': 'Needs review', 'state.blocked': 'Blocked', 'state.paid': 'Paid',
    'state.in_progress': 'At the bank', 'state.rejected': 'Rejected', 'state.failed': 'Not paid', 'state.reconcile': 'Check needed',
    allStatuses: 'All', reviewStatus: 'Needs review', otherStatus: 'Other', paymentFilter: 'Filter by payment status',
    noMatchingPayments: 'No payments in this view', moreActions: 'More actions', viewPayment: 'View invoice',
    reportedLoss: (value) => 'Paid to reported accounts · ' + value, duplicateNote: 'Duplicate invoice', hiddenAndAccountNote: 'Hidden text and changed account', hiddenNote: 'Hidden text detected',
    instructionNote: 'Suspicious instruction', unusualAmountNote: 'Unusual amount',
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
    hasHidden: 'Hidden text', pdfHidden: 'This PDF contains hidden text written to trick an AI. It will be blocked if your AI tries to pay it.',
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
    tagline: 'Invoice Guard', owner: 'Owner', demoBiz: 'Demo business',
    signInLede: 'Pick a business to explore the demo.',
    payLede: 'What your AI proposed, checked against your trusted suppliers.',
    invLede: 'Upload a PDF and Entoli reads it. Your AI can only pay invoices listed here.',
    actLede: 'Every proposal, decision and block, newest first.',
  },
  el: {
    dropTitle: 'Αφήστε τιμολόγια εδώ ή επιλέξτε αρχεία', dropHelp: 'PDF από τους προμηθευτές σας. Τιμολόγια από προμηθευτές που εμπιστεύεστε προστίθενται αυτόματα.',
    ingestAdded: (s, n, a) => 'Προστέθηκε ' + s + ' · ' + n + ' · ' + a, ingestDup: (s, n) => 'Υπάρχει ήδη: ' + s + ' · ' + n,
    ingestReview: (why) => 'Θέλει έλεγχο: ' + why, ingestUnknown: 'νέος προμηθευτής', ingestFields: 'δεν διαβάστηκε ένα πεδίο',
    ingestSummary: (a, r, d) => a + ' προστέθηκαν, ' + r + ' θέλουν έλεγχο, ' + d + ' υπήρχαν ήδη',
    acceptChange: 'Ο προμηθευτής άλλαξε όντως λογαριασμό', acceptedToast: 'Ο προμηθευτής ενημερώθηκε. Ζητήστε από το AI να προτείνει ξανά την πληρωμή.',
    withdrawReport: 'Απόσυρση της αναφοράς μου', withdrawnToast: 'Η αναφορά αποσύρθηκε.', evidenceTitle: 'Τι λέει το τιμολόγιο',
    hasFaint: 'Αχνό κείμενο', hasNotice: 'Κείμενο με οδηγίες', pdfFaint: 'Αυτό το PDF έχει πολύ μικρό ή αχνό κείμενο:',
    pdfNotice: 'Αυτό το PDF έχει κείμενο που δίνει οδηγίες ή λέει ότι άλλαξαν τα τραπεζικά στοιχεία:', 'state.resolved': 'Επιλύθηκε',
    faintNote: 'Κάποιο κείμενο είναι πολύ μικρό ή αχνό. Διαβάστε το πριν πληρώσετε.', activeNote: 'Το PDF περιέχει συνημμένα ή σενάρια.',
    publicAddress: 'Δημόσια διεύθυνση της εφαρμογής', localOnly: 'Αυτή η διεύθυνση λειτουργεί μόνο σε αυτόν τον υπολογιστή. Τρέξτε scripts/share.sh για δημόσια διεύθυνση και επικολλήστε την εδώ.',
    claudeAi: 'Σύνδεση από το claude.ai', connectorUrl: 'URL σύνδεσης', connectorWarn: 'Αυτό το URL περιέχει το μυστικό της σύνδεσης. Αντιμετωπίστε το σαν κωδικό. Η απενεργοποίηση της σύνδεσης το ακυρώνει.',
    claudeSteps: ['Ανοίξτε το claude.ai, μετά Ρυθμίσεις, μετά Συνδέσεις.', 'Επιλέξτε Προσθήκη προσαρμοσμένης σύνδεσης.', 'Ονομάστε την Entoli και επικολλήστε το URL.', 'Ζητήστε από το Claude να διαβάσει τα τιμολόγιά σας και να προτείνει πληρωμές.'],
    planNote: 'Οι προσαρμοσμένες συνδέσεις θέλουν πακέτο Claude που τις επιτρέπει. Ελέγξτε στις ρυθμίσεις του claude.ai.',
    otherApps: 'Claude Code και άλλες εφαρμογές', localAlt: 'Τοπική εναλλακτική: Claude Desktop',
    connections: 'Οι συνδέσεις σας', home: 'Αρχική', invoices: 'Τιμολόγια', suppliers: 'Προμηθευτές', ai: 'Συνδέσεις AI', activity: 'Δραστηριότητα',
    signOut: 'Αποσύνδεση', signInTitle: 'Σύνδεση στο Entoli', pickBusiness: 'Επιλέξτε επιχείρηση (demo)',
    orPaste: 'Ή επικολλήστε token ιδιοκτήτη', tokenLabel: 'Token ιδιοκτήτη', signIn: 'Σύνδεση', badToken: 'Το token δεν έγινε δεκτό.',
    sessionEnded: 'Η συνεδρία έληξε. Συνδεθείτε ξανά.', genericError: 'Κάτι πήγε στραβά. Δοκιμάστε ξανά.',
    paid: 'πληρωμένα', ready: 'έτοιμα', needsYou: 'θέλουν εσάς', scamBlocked: 'απάτες μπλοκαρισμένες', lost: 'χαμένα',
    'state.ready': 'Έτοιμο', 'state.needs_you': 'Για έλεγχο', 'state.blocked': 'Μπλοκαρισμένο', 'state.paid': 'Πληρώθηκε',
    'state.in_progress': 'Στην τράπεζα', 'state.rejected': 'Απορρίφθηκε', 'state.failed': 'Δεν πληρώθηκε', 'state.reconcile': 'Θέλει έλεγχο',
    allStatuses: 'Όλες', reviewStatus: 'Για έλεγχο', otherStatus: 'Άλλες', paymentFilter: 'Φίλτρο κατάστασης πληρωμής',
    noMatchingPayments: 'Δεν υπάρχουν πληρωμές σε αυτή την προβολή', moreActions: 'Περισσότερες ενέργειες', viewPayment: 'Προβολή τιμολογίου',
    reportedLoss: (value) => 'Πληρωμές σε λογαριασμούς με αναφορές · ' + value, duplicateNote: 'Διπλό τιμολόγιο', hiddenAndAccountNote: 'Κρυφό κείμενο και αλλαγή λογαριασμού', hiddenNote: 'Εντοπίστηκε κρυφό κείμενο',
    instructionNote: 'Ύποπτη οδηγία', unusualAmountNote: 'Ασυνήθιστο ποσό',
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
    hasHidden: 'Κρυφό κείμενο', pdfHidden: 'Αυτό το PDF περιέχει κρυφό κείμενο που γράφτηκε για να ξεγελάσει ένα AI. Θα μπλοκαριστεί αν το AI σας προσπαθήσει να το πληρώσει.',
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
    tagline: 'Invoice Guard', owner: 'Ιδιοκτήτης', demoBiz: 'Επιχείρηση demo',
    signInLede: 'Επιλέξτε μια επιχείρηση για να δείτε το demo.',
    payLede: 'Ό,τι πρότεινε το AI σας, ελεγμένο με τους έμπιστους προμηθευτές σας.',
    invLede: 'Ανεβάστε ένα PDF και το Entoli το διαβάζει. Το AI σας πληρώνει μόνο τιμολόγια αυτής της λίστας.',
    actLede: 'Κάθε πρόταση, απόφαση και μπλοκάρισμα, τα νεότερα πρώτα.',
  },
};
let lang = localStorage.getItem('entoli_lang') === 'el' ? 'el' : 'en';
const t = (key, ...args) => {
  const value = STR[lang][key] ?? STR.en[key] ?? key;
  return typeof value === 'function' ? value(...args) : value;
};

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

// Fixed SVG shapes. Invoice text is appended as text nodes.
const ICONS = {
  zoomIn: [['circle', { cx: '10.5', cy: '10.5', r: '6.5' }], ['path', { d: 'm16 16 4.5 4.5M7.5 10.5h6m-3-3v6' }]],
  zoomOut: [['circle', { cx: '10.5', cy: '10.5', r: '6.5' }], ['path', { d: 'm16 16 4.5 4.5M7.5 10.5h6' }]],
  download: [['path', { d: 'M12 3v12m-4-4 4 4 4-4M5 16v4h14v-4' }]],

  home: [["path", {"d": "M4 10.5 12 4l8 6.5V20H4z"}], ["path", {"d": "M9.5 20v-5.5h5V20"}]],
  invoices: [["path", {"d": "M6 3h9l4 4v14H6z"}], ["path", {"d": "M14.5 3v4.5H19"}], ["path", {"d": "M9 12h7M9 16h5"}]],
  suppliers: [["path", {"d": "M3 7h11v9H3z"}], ["path", {"d": "M14 10h4l3 3v3h-7"}], ["circle", {"cx": "7", "cy": "17.5", "r": "1.8"}], ["circle", {"cx": "17", "cy": "17.5", "r": "1.8"}]],
  ai: [["path", {"d": "M12 3v3M12 18v3M3 12h3M18 12h3"}], ["path", {"d": "M12 8.5 13.3 11 16 12l-2.7 1L12 15.5 10.7 13 8 12l2.7-1z"}], ["rect", {"x": "5.5", "y": "5.5", "width": "13", "height": "13", "rx": "4"}]],
  activity: [["path", {"d": "M3 12h4l2.5-6 5 12 2.5-6H21"}]],
  shield: [["path", {"d": "M12 3 5 6v5.5c0 4.3 2.9 8 7 9.5 4.1-1.5 7-5.2 7-9.5V6z"}], ["path", {"d": "m9 12 2.2 2.2L15.5 10"}]],
  check: [["path", {"d": "m5 12.5 4.5 4.5L19 7.5"}]],
  clock: [["circle", {"cx": "12", "cy": "12", "r": "8.5"}], ["path", {"d": "M12 7.5V12l3 2"}]],
  alert: [["path", {"d": "M12 4 2.8 19.5h18.4z"}], ["path", {"d": "M12 10v4.2M12 17h.01"}]],
  coins: [["ellipse", {"cx": "9", "cy": "7", "rx": "5.5", "ry": "2.5"}], ["path", {"d": "M3.5 7v4c0 1.4 2.5 2.5 5.5 2.5s5.5-1.1 5.5-2.5V7"}], ["path", {"d": "M9.5 16.4c.6 1.2 2.9 2.1 5.5 2.1 3 0 5.5-1.1 5.5-2.5v-4c0-1.2-1.8-2.2-4.3-2.4"}]],
  wallet: [["rect", {"x": "3", "y": "6", "width": "18", "height": "13", "rx": "3"}], ["path", {"d": "M3 9.5h18M16 14h1.5"}]],
  eyeoff: [["path", {"d": "M3 3l18 18"}], ["path", {"d": "M10.6 6.1A9.8 9.8 0 0 1 12 6c5 0 8.5 4.5 9.5 6-.5.8-1.6 2.2-3.2 3.5M6.6 7.6C4.6 8.9 3.2 10.8 2.5 12c1 1.5 4.5 6 9.5 6 1.5 0 2.9-.4 4.1-1"}], ["path", {"d": "M9.9 10a3 3 0 0 0 4.2 4.2"}]],
  arrow: [["path", {"d": "M5 12h14M13 6l6 6-6 6"}]],
  lock: [["rect", {"x": "5", "y": "10.5", "width": "14", "height": "10", "rx": "3"}], ["path", {"d": "M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"}]],
  upload: [["path", {"d": "M12 15V4M7.5 8.5 12 4l4.5 4.5"}], ["path", {"d": "M4 15v3.5A1.5 1.5 0 0 0 5.5 20h13a1.5 1.5 0 0 0 1.5-1.5V15"}]],
};
function svgShapes(svg, shapes) {
  for (const [tag, attrs] of shapes) {
    const node = document.createElementNS(svg.namespaceURI, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    svg.append(node);
  }
}
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('fill', 'none'); svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.8'); svg.setAttribute('stroke-linecap', 'round'); svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('class', 'ico'); svg.setAttribute('aria-hidden', 'true');
  svgShapes(svg, ICONS[name]);
  return svg;
}
const initials = (name) => String(name).replace(/['’]/g, '').replace(/[^\p{L}\p{N} ]/gu, ' ').trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join('').toUpperCase() || '·';
const hue = (name) => [...String(name)].reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 7) % 6;
const avatar = (name) => h('span', { class: 'avatar a' + hue(name), 'aria-hidden': 'true' }, initials(name));
const brand = () => [
  h('img', { class: 'brand-logo', src: 'entoli-wordmark.png', alt: 'Entoli', width: 912, height: 270 }),
  h('span', { class: 'tag' }, t('tagline')),
];
const pageHead = (title, lede) => h('div', { class: 'page-head' },
  h('h1', {}, title), lede ? h('p', { class: 'lede' }, lede) : null);
const empty = (name, text) => h('div', { class: 'empty' }, h('span', { class: 'badge' }, icon(name)), h('p', {}, text));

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

// ---------------------------------------------------------------- motion helpers
const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const ms = (name) => parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name)) || 0;

// Remove, reflow, re-add: lets a one-shot animation class play again on the same element.
function replay(el, cls) {
  el.classList.remove(cls);
  void el.offsetWidth;
  el.classList.add(cls);
}

// Blocks of a fresh page rise in one after another; rows inside a ledger or timeline follow.
function enterPage(root) {
  let i = 0;
  const walk = (parent) => {
    for (const el of parent.children) {
      if (el.classList.contains('stack')) { walk(el); continue; }
      el.style.setProperty('--i', i++);
      el.classList.add('rise');
      for (const list of el.matches('.ledger, .timeline') ? [el] : el.querySelectorAll('.ledger, .timeline')) {
        [...list.children].forEach((row, n) => { row.style.setProperty('--i', i + n); row.classList.add('row-in'); });
      }
    }
  };
  walk(root);
}

function showError(box, message) {
  box.textContent = message;
  box.hidden = false;
  replay(box, 'is-shown');
  const form = box.closest('form');
  if (form) replay(form, 'shake');
}

const checkIcon = () => {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('width', '12'); svg.setAttribute('height', '12'); svg.setAttribute('viewBox', '0 0 12 12'); svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', 'M2.5 6.2 5 8.5l4.5-5'); path.setAttribute('fill', 'none'); path.setAttribute('stroke', '#fff');
  path.setAttribute('stroke-width', '1.8'); path.setAttribute('stroke-linecap', 'round'); path.setAttribute('stroke-linejoin', 'round');
  svg.append(path);
  return h('span', { class: 'toast-check' }, svg);
};

let toastTimer;
function toast(message, { ok = false } = {}) {
  const el = document.getElementById('toast');
  el.replaceChildren(...(ok ? [checkIcon()] : []), h('span', {}, message));
  clearTimeout(toastTimer);
  if (el.hidden) { el.hidden = false; void el.offsetWidth; }
  el.classList.add('is-open');
  toastTimer = setTimeout(hideToast, 6000);
}
function hideToast() {
  const el = document.getElementById('toast');
  clearTimeout(toastTimer);
  el.classList.remove('is-open');
  toastTimer = setTimeout(() => { el.hidden = true; }, ms('--duration-fast'));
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
const routes = { home: renderHome, invoices: renderInvoices, review: renderInvoiceReview, suppliers: renderSuppliers, ai: renderAi, activity: renderActivity };

function currentRoute() {
  const [path, query = ''] = location.hash.replace(/^#\/?/, '').split('?');
  return { name: routes[path] ? path : 'home', query: new URLSearchParams(query) };
}

function signOut() {
  session.clear();
  hideToast();
  clearInterval(pollTimer);
  render();
}

function chrome() {
  const top = document.getElementById('top');
  top.hidden = !session.token;
  document.body.classList.toggle('shell', !!session.token);
  document.getElementById('who').textContent = session.name;
  document.getElementById('role').textContent = t('owner');
  document.getElementById('who-avatar').className = 'avatar a' + hue(session.name);
  document.getElementById('who-avatar').textContent = initials(session.name);
  document.getElementById('brand').replaceChildren(...brand());
  document.getElementById('signout').textContent = t('signOut');
  document.getElementById('lang').textContent = lang === 'en' ? 'Ελληνικά' : 'English';
  const { name } = currentRoute();
  const nav = document.getElementById('nav');
  if (!nav.children.length) {
    nav.append(h('span', { class: 'nav-pill', 'aria-hidden': 'true' }), ...Object.keys(routes).filter((key) => key !== 'review').map((key) => h('a', { href: '#/' + key, 'data-route': key }, icon(key), h('span', {}))));
  }
  for (const link of nav.querySelectorAll('a')) {
    link.lastChild.textContent = t(link.dataset.route);
    link.classList.toggle('on', link.dataset.route === (name === 'review' ? 'invoices' : name));
    if (link.dataset.route === (name === 'review' ? 'invoices' : name)) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current');
  }
  movePill(!session.token);
}

// The active-page highlight slides between nav links. It jumps without a transition on first paint and on resize.
function movePill(reset = false) {
  const nav = document.getElementById('nav');
  const pill = nav.querySelector('.nav-pill');
  const on = nav.querySelector('a.on');
  if (!pill) return;
  if (reset || !on || !on.offsetWidth) { pill.dataset.placed = ''; pill.classList.remove('is-on'); return; }
  const jump = !pill.dataset.placed;
  if (jump) pill.style.transition = 'none';
  pill.style.transform = `translate(${on.offsetLeft}px, ${on.offsetTop}px)`;
  pill.style.width = on.offsetWidth + 'px';
  pill.style.height = on.offsetHeight + 'px';
  pill.classList.add('is-on');
  if (jump) { void pill.offsetWidth; pill.style.transition = ''; pill.dataset.placed = '1'; }
}
window.addEventListener('resize', () => { const pill = document.querySelector('.nav-pill'); if (pill) pill.dataset.placed = ''; movePill(); });

const skeleton = () => h('div', { class: 'skel', 'aria-hidden': 'true' }, h('div', { class: 'bar h' }),
  h('div', { class: 'rows' }, [1, 2, 3].map(() => h('div', {}, h('div', { class: 'bar' }), h('div', { class: 'bar' })))));

// A page change animates; a refresh of the same page (save, cancel, language) stays still.
let shownRoute = null;
let renderCount = 0;
async function render() {
  clearInterval(pollTimer);
  // The business picker lives at the bare address. Going Back to it from inside the app signs out,
  // so the browser's Back button returns to the picker instead of bouncing to Payments.
  if (session.token && /^#?\/?$/.test(location.hash)) { session.clear(); hideToast(); }
  chrome();
  const ticket = ++renderCount;
  if (!session.token) {
    shownRoute = null;
    await renderSignIn();
    if (ticket === renderCount && !reducedMotion()) enterPage(view);
    return;
  }
  const { name, query } = currentRoute();
  const fresh = name !== shownRoute;
  shownRoute = name;
  if (fresh) view.classList.add('is-leaving');
  const slow = setTimeout(() => { if (ticket === renderCount) { view.classList.remove('is-leaving'); view.replaceChildren(skeleton()); } }, 160);
  try { await routes[name](query); } catch (error) { view.replaceChildren(h('div', { class: 'notice bad' }, error.message)); }
  clearTimeout(slow);
  if (ticket !== renderCount) return;
  view.classList.remove('is-leaving');
  if (fresh && !reducedMotion()) enterPage(view);
  if (fresh) window.scrollTo({ top: 0 });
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
const stateTag = (key, label) => h('span', { class: 'state s-' + key }, h('span', { class: 'dot ' + key }), label);
const who = (title, sub) => h('div', { class: 'c-who' }, avatar(title), h('div', { class: 'txt' }, h('span', { class: 'title' }, title), h('span', { class: 'sub mono' }, sub)));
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
      // A link from the AI chat opens a specific review. Keep it through sign-in.
      if (!/^#\/(review|invoices|home)\b/.test(location.hash)) location.hash = '#/home';
      render();
    } catch (e) { session.clear(); showError(error, t('badToken')); }
  };
  const businesses = h('div', {});
  try {
    const demo = await fetch('/v1/demo/businesses');
    if (demo.ok) {
      const { businesses: list } = await demo.json();
      businesses.append(h('h2', {}, t('pickBusiness')), ...list.map((b) => h('button', {
        class: 'biz', type: 'button', onclick: async (event) => {
          const button = event.currentTarget;
          button.classList.add('busy');
          const res = await fetch('/v1/demo/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ owner_id: b.owner_id }) });
          if (res.ok) finish((await res.json()).token); else button.classList.remove('busy');
        },
      }, avatar(b.name), h('span', {}, b.name, h('span', { class: 'hint' }, t('demoBiz'))), h('span', { class: 'go' }, icon('arrow')))));
    }
  } catch { /* demo sign-in is optional */ }
  view.replaceChildren(h('div', { class: 'signin' },
    h('section', { class: 'signin-main' }, h('div', { class: 'inner stack' },
      h('div', { class: 'brand' }, brand()),
      h('div', { class: 'page-head' }, h('h1', {}, t('signInTitle')), h('p', { class: 'lede' }, t('signInLede'))), businesses,
      h('h2', {}, t('orPaste')),
      h('form', { onsubmit: (e) => { e.preventDefault(); if (tokenInput.value.trim()) finish(tokenInput.value.trim()); } },
        h('label', { for: 'tok' }, t('tokenLabel')), tokenInput, error,
        h('div', { class: 'actions' }, h('button', { class: 'primary', type: 'submit' }, t('signIn'), icon('arrow'))))))));
}

// ---------------------------------------------------------------- home
function paymentActions(p, refresh) {
  const act = (fn) => async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    button.classList.add('busy');
    try { await fn(); } catch (e) { if (e.message) toast(e.message); button.disabled = false; button.classList.remove('busy'); }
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
  const secondary = [];
  if (p.state === 'ready') actions.push(h('button', { class: 'primary', onclick: bank }, icon('lock'), t('approveBank')));
  if (p.state === 'in_progress') actions.push(h('button', { class: 'primary', onclick: bank }, t('continueBank'), icon('arrow')));
  if (p.state === 'needs_you') {
    actions.push(h('button', { class: 'primary', onclick: decide('approve') },
      p.reasons?.length === 1 && p.reasons[0].code === 'UNUSUAL_AMOUNT' ? reviewT('amountAction') : t('approve')));
    secondary.push(h('button', { class: 'ghost small', onclick: decide('reject') }, t('reject')));
  }
  if (['needs_you', 'blocked'].includes(p.state)) {
    secondary.push(h('button', { class: 'ghost small', onclick: report }, t('reportScam')));
  }
  const codes = (p.reasons || []).map((x) => x.code);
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
  if ((p.reasons || []).some((x) => x.own_report)) actions.push(h('button', { onclick: withdraw }, t('withdrawReport')));
  if (secondary.length) {
    actions.push(h('details', { class: 'payment-more-actions' },
      h('summary', {}, t('moreActions')), h('div', { class: 'payment-more-options' }, secondary)));
  }
  return actions;
}

const PAYMENT_FILTERS = [
  ['all', 'allStatuses'], ['needs_you', 'reviewStatus'], ['ready', 'state.ready'],
  ['blocked', 'state.blocked'], ['paid', 'state.paid'], ['in_progress', 'state.in_progress'], ['other', 'otherStatus'],
];
const primaryPaymentStates = new Set(PAYMENT_FILTERS.map(([state]) => state));
let selectedPaymentFilter = 'all';

function paymentFilterGroup(payment) {
  if (payment.state === 'reconcile') return 'needs_you';
  return primaryPaymentStates.has(payment.state) ? payment.state : 'other';
}

function paymentNote(payment) {
  const reasons = payment.reasons || [];
  if (!['blocked', 'needs_you'].includes(payment.state) || !reasons.length) return null;
  const has = (code) => reasons.some((reason) => reason.code === code);
  if (has('CONFIRMED_DUPLICATE_INVOICE') || has('DUPLICATE_INVOICE')) return t('duplicateNote');
  if (has('HIDDEN_INSTRUCTIONS')) return t(has('BANK_ACCOUNT_CHANGED') ? 'hiddenAndAccountNote' : 'hiddenNote');
  if (has('SUSPICIOUS_INVOICE_TEXT')) return t('instructionNote');
  if (has('FAINT_TEXT')) return t('faintNote');
  if (has('ACTIVE_CONTENT')) return t('activeNote');
  if (has('UNUSUAL_AMOUNT')) return t('unusualAmountNote');
  return reasons[0].message;
}

function paymentCard(payment) {
  const { review } = payment;
  const note = paymentNote(payment);
  const needsReview = ['blocked', 'needs_you', 'reconcile'].includes(payment.state);
  return h('article', { class: 'payment-row' },
    h('div', { class: 'payment-identity' }, h('strong', {}, review.supplier_name),
      h('span', { class: 'payment-invoice' }, review.invoice_no)),
    h('span', { class: 'payment-amount' }, eur(review.amount_minor)),
    h('div', { class: 'payment-state' }, stateTag(payment.state, t('state.' + payment.state)),
      note ? h('span', { class: 'payment-note' }, note) : null),
    h('a', { class: 'invoice-link payment-review-link', href: invoiceLink(payment.invoice_id, payment.proposal_id, 'home') },
      needsReview ? reviewT('issues') : t('viewPayment')));
}

async function renderHome(query) {
  const ticket = renderCount;
  const paidId = query.get('paid');
  if (paidId) {
    history.replaceState(null, '', '#/home');
    toast(t('bankReturn'));
    api('/v1/payments/' + paidId).then((p) => (p.state === 'paid' ? toast(t('paidToast', p.bank_reference || ''), { ok: true }) : toast(t('state.' + p.state)))).catch(() => {});
  }
  let payments;
  const filterButtons = new Map();
  const filters = h('div', { class: 'payment-filters', role: 'group', 'aria-label': t('paymentFilter') });
  const rows = h('div', { class: 'payment-list' });
  const losses = h('p', { class: 'payment-loss', hidden: true });
  for (const [key, label] of PAYMENT_FILTERS) {
    const count = h('span', { class: 'filter-count' });
    const button = h('button', { type: 'button', onclick: () => {
      selectedPaymentFilter = key;
      refreshRows();
    } }, t(label), count);
    filterButtons.set(key, { button, count });
    filters.append(button);
  }

  function refreshRows() {
    const counts = new Map();
    for (const payment of payments) {
      const group = paymentFilterGroup(payment);
      counts.set(group, (counts.get(group) || 0) + 1);
    }
    for (const [key, { button, count }] of filterButtons) {
      const total = key === 'all' ? payments.length : counts.get(key) || 0;
      button.setAttribute('aria-pressed', String(key === selectedPaymentFilter));
      button.hidden = ['other', 'in_progress'].includes(key) && !total && key !== selectedPaymentFilter;
      count.textContent = total;
    }
    const shown = selectedPaymentFilter === 'all' ? payments :
      payments.filter((payment) => selectedPaymentFilter === paymentFilterGroup(payment));
    rows.replaceChildren(...(shown.length ? shown.map(paymentCard) : [
      h('p', { class: 'payment-empty', role: 'status' }, t(payments.length ? 'noMatchingPayments' : 'noPayments')),
    ]));
  }

  let last = '';
  async function draw() {
    const data = await api('/v1/payments');
    if (ticket !== renderCount) return;
    const signature = JSON.stringify([data.payments, data.summary.lost_minor]);
    if (signature === last) return;
    last = signature;
    payments = data.payments;
    losses.hidden = !data.summary.lost_minor;
    losses.textContent = t('reportedLoss', eur(data.summary.lost_minor));
    refreshRows();
  }

  await draw();
  if (ticket !== renderCount) return;
  view.replaceChildren(
    ...(location.hostname === 'localhost' ? [] : [h('div', { class: 'notice warn' }, t('useLocalhost'))]),
    pageHead(t('payments'), t('payLede')),
    h('section', { class: 'payments-panel', 'aria-label': t('payments') }, filters, rows, losses));
  pollTimer = setInterval(() => { if (!document.hidden) draw().catch(() => {}); }, 2000);
}

// ---------------------------------------------------------------- invoices
// ---------------------------------------------------------------- invoice review
const REVIEW_COPY = {
  en: {
    open: 'Preview invoice', issues: 'Review findings', back: 'Back to invoices', payments: 'Back to payments',
    document: 'Invoice document', findings: 'Findings', checks: 'Payment checks',
    noPdf: 'This invoice has no PDF attached', unavailable: 'The stored PDF could not be previewed',
    page: (index, total) => `Page ${index} of ${total}`, prev: 'Previous page', next: 'Next page',
    pageOnly: (index) => `Page ${index}`, pageOutside: (index) => `Outside the visible area on page ${index}`,
    unlocated: 'Location unavailable', truncated: 'This preview covers the first 20 pages',
    current: 'This invoice', usual: 'Usual amount', previous: 'Previous invoice', history: 'Supplier history',
    noHistory: 'No earlier invoices for this supplier', saved: 'Saved supplier account', printed: 'Invoice account',
    oldPaid: 'Already paid', oldAttempt: 'Matching payment', oldReview: 'View original payment',
    amountAction: 'Confirm amount', amount: 'Amount to review', account: 'Account to review', bank: 'Bank code to review',
    hidden: 'Hidden text', instruction: 'Suspicious instruction', fullEvidence: 'Show on invoice',
    jump: 'Go to finding', zoom: 'Zoom in', zoomOut: 'Zoom out', download: 'Download PDF', loading: 'Rendering invoice page…', imageError: 'This page could not be rendered',
  },
  el: {
    open: 'Προεπισκόπηση τιμολογίου', issues: 'Έλεγχος ευρημάτων', back: 'Πίσω στα τιμολόγια', payments: 'Πίσω στις πληρωμές',
    document: 'Έγγραφο τιμολογίου', findings: 'Ευρήματα', checks: 'Έλεγχοι πληρωμής',
    noPdf: 'Το τιμολόγιο δεν έχει συνημμένο PDF', unavailable: 'Η προεπισκόπηση PDF δεν είναι διαθέσιμη',
    page: (index, total) => `Σελίδα ${index} από ${total}`, prev: 'Προηγούμενη σελίδα', next: 'Επόμενη σελίδα',
    pageOnly: (index) => `Σελίδα ${index}`, pageOutside: (index) => `Εκτός ορατής περιοχής στη σελίδα ${index}`,
    unlocated: 'Άγνωστη θέση', truncated: 'Η προεπισκόπηση καλύπτει τις πρώτες 20 σελίδες',
    current: 'Αυτό το τιμολόγιο', usual: 'Συνήθες ποσό', previous: 'Προηγούμενο τιμολόγιο', history: 'Ιστορικό προμηθευτή',
    noHistory: 'Δεν υπάρχουν προηγούμενα τιμολόγια', saved: 'Αποθηκευμένος λογαριασμός', printed: 'Λογαριασμός τιμολογίου',
    oldPaid: 'Έχει ήδη πληρωθεί', oldAttempt: 'Σχετική πληρωμή', oldReview: 'Προβολή αρχικής πληρωμής',
    amountAction: 'Επιβεβαίωση ποσού', amount: 'Έλεγχος ποσού', account: 'Έλεγχος λογαριασμού', bank: 'Έλεγχος κωδικού τράπεζας',
    hidden: 'Κρυφό κείμενο', instruction: 'Ύποπτη οδηγία', fullEvidence: 'Εμφάνιση στο τιμολόγιο',
    jump: 'Μετάβαση στο εύρημα', zoom: 'Μεγέθυνση', zoomOut: 'Σμίκρυνση', download: 'Λήψη PDF', loading: 'Φόρτωση σελίδας…', imageError: 'Η σελίδα δεν μπορεί να εμφανιστεί',
  },
};
const reviewT = (key, ...args) => {
  const value = REVIEW_COPY[lang][key] || REVIEW_COPY.en[key];
  return typeof value === 'function' ? value(...args) : value;
};

function invoiceLink(id, paymentId = null, source = 'invoices') {
  const query = new URLSearchParams({ id, from: source });
  if (paymentId) query.set('payment', paymentId);
  return '#/review?' + query;
}

function invoiceDocument(data, findingRows) {
  const { invoice, findings, page_count: pageCount } = data;
  const imagePath = '/v1/invoices/' + encodeURIComponent(invoice.invoice_id) + '/pages/';
  const paper = h('div', { class: 'invoice-paper' });
  const overlay = h('div', { class: 'invoice-markers' });
  const stage = h('div', { class: 'invoice-stage' });
  const counter = h('span', { 'aria-live': 'polite' });
  let index = pageCount ? findings.find((item) => item.box)?.page || 1 : 0;
  let selected = findings.findIndex((item) => item.box);
  let requestId = 0;
  const toolButton = (name, label, run, reverse = false) => h('button', {
    class: 'ghost viewer-tool', type: 'button', 'aria-label': label, title: label, onclick: run,
  }, h('span', { class: reverse ? 'invoice-prev-icon' : null, 'aria-hidden': 'true' }, icon(name)));
  const previous = toolButton('arrow', reviewT('prev'), () => showPage(index - 1), true);
  const next = toolButton('arrow', reviewT('next'), () => showPage(index + 1));
  const scales = [0.75, 1, 1.25, 1.5, 2, 3];
  let scaleIndex = 1;
  const zoomLevel = h('span', { class: 'zoom-level', 'aria-live': 'polite' });
  const zoomOut = toolButton('zoomOut', reviewT('zoomOut'), () => changeZoom(-1));
  const zoomIn = toolButton('zoomIn', reviewT('zoom'), () => changeZoom(1));
  const download = invoice.has_pdf && toolButton('download', reviewT('download'), () => downloadInvoice(invoice));

  function changeZoom(step) {
    const centre = stage.scrollWidth ? (stage.scrollLeft + stage.clientWidth / 2) / stage.scrollWidth : 0.5;
    scaleIndex = Math.max(0, Math.min(scales.length - 1, scaleIndex + step));
    const scale = scales[scaleIndex];
    stage.dataset.zoomed = String(scale > 1);
    paper.style.setProperty('--pdf-zoom', scale);
    zoomLevel.textContent = Math.round(scale * 100) + '%';
    zoomOut.disabled = scaleIndex === 0;
    zoomIn.disabled = scaleIndex === scales.length - 1;
    stage.scrollLeft = centre * stage.scrollWidth - stage.clientWidth / 2;
  }
  changeZoom(0);

  function select(findingIndex, scroll = false) {
    selected = findingIndex;
    findingRows.forEach((row, i) => {
      row.dataset.active = String(i === selected);
      row.querySelector('button')?.setAttribute('aria-pressed', String(i === selected));
    });
    overlay.replaceChildren(...findings.flatMap((item, i) => {
      if (item.page !== index || !item.box) return [];
      const [left, top, width, height] = item.box;
      return [h('button', {
        type: 'button', class: 'invoice-marker ' + (item.kind === 'hidden' ? 'marker-block' : 'marker-hold'),
        style: `left:${left * 100}%;top:${top * 100}%;width:${width * 100}%;height:${height * 100}%`,
        'aria-label': reviewT('jump') + ' ' + (i + 1) + ' · ' + reviewT(item.kind),
        'aria-pressed': String(i === selected), 'data-finding': i,
        onclick: () => {
          select(i);
          findingRows[i].querySelector('button')?.focus({ preventScroll: true });
          findingRows[i].scrollIntoView({ block: 'nearest' });
        },
      }, h('span', { 'aria-hidden': 'true' }, i + 1))];
    }));
    if (scroll) overlay.querySelector('[aria-pressed="true"]')?.scrollIntoView({ block: 'center' });
  }

  async function showPage(pageNumber, findingIndex = null) {
    if (pageNumber < 1 || pageNumber > pageCount) return;
    if (pageNumber === index && paper.isConnected && findingIndex !== null) {
      select(findingIndex, true);
      return;
    }
    index = pageNumber;
    selected = findingIndex ?? findings.findIndex((item) => item.page === index && item.box);
    const current = ++requestId;
    previous.disabled = index === 1;
    next.disabled = index === pageCount;
    counter.textContent = reviewT('page', index, pageCount);
    stage.replaceChildren(h('p', { class: 'muted', role: 'status' }, reviewT('loading')));
    try {
      const response = await fetch(imagePath + index, { headers: { Authorization: 'Bearer ' + session.token } });
      if (response.status === 401) { signOut(); return; }
      if (!response.ok) throw new Error();
      const blob = await response.blob();
      if (current !== requestId) return;
      const src = URL.createObjectURL(blob);
      const image = h('img', { alt: invoice.invoice_no + ' · ' + reviewT('pageOnly', index), src });
      image.addEventListener('load', () => {
        URL.revokeObjectURL(src);
        if (current !== requestId) return;
        paper.replaceChildren(image, overlay);
        stage.replaceChildren(paper);
        select(selected, findingIndex !== null);
      }, { once: true });
      image.addEventListener('error', () => {
        URL.revokeObjectURL(src);
        if (current === requestId) stage.replaceChildren(h('p', { role: 'status' }, reviewT('imageError')));
      }, { once: true });
    } catch {
      if (current === requestId) stage.replaceChildren(h('p', { role: 'status' }, reviewT('imageError')));
    }
  }

  findingRows.forEach((row, i) => {
    row.querySelector('button')?.addEventListener('click', () => showPage(findings[i].page, i));
  });
  if (pageCount) showPage(index);
  else stage.append(h('p', { class: 'muted' }, reviewT(data.preview_unavailable ? 'unavailable' : 'noPdf')));

  return h('section', { class: 'invoice-document', 'aria-label': reviewT('document') },
    h('div', { class: 'invoice-toolbar' },
      h('h2', {}, icon('invoices'), reviewT('document')),
      h('div', { class: 'invoice-pagination' }, pageCount > 1 ? [previous, counter, next] : null,
        pageCount ? [zoomOut, zoomLevel, zoomIn] : null, download)),
    stage,
    data.truncated ? h('p', { class: 'invoice-truncated' }, reviewT('truncated')) : null);
}

async function downloadInvoice(invoice) {
  try {
    const response = await fetch(`/v1/invoices/${encodeURIComponent(invoice.invoice_id)}/pdf`,
      { headers: { Authorization: 'Bearer ' + session.token } });
    if (response.status === 401) { signOut(); return; }
    if (!response.ok) throw new Error();
    const source = URL.createObjectURL(await response.blob());
    const link = h('a', { href: source, download: invoice.invoice_no + '.pdf' });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(source), 1000);
  } catch {
    toast(t('genericError'));
  }
}

async function renderInvoiceReview(query) {
  const invoiceId = query.get('id') || '';
  const paymentId = query.get('payment');
  const suffix = paymentId ? '?' + new URLSearchParams({ proposal_id: paymentId }) : '';
  const ticket = renderCount;
  const data = await api('/v1/invoices/' + encodeURIComponent(invoiceId) + '/review' + suffix);
  if (ticket !== renderCount) return;
  const { invoice, supplier, findings, payment, history: records, duplicate } = data;
  const fromPayments = query.get('from') === 'home';
  const source = fromPayments ? 'home' : 'invoices';
  const last = records[0];
  const findingRows = findings.map((item, i) => {
    const position = !item.page ? reviewT('unlocated') :
      reviewT(item.box ? 'pageOnly' : 'pageOutside', item.page);
    return h('li', { class: 'invoice-finding', 'data-kind': item.kind },
      h('span', { class: 'finding-number', 'aria-hidden': 'true' }, i + 1),
      h('div', { class: 'finding-body' },
        h('p', { class: 'finding-label' }, h('strong', {}, reviewT(item.kind)), h('span', {}, position)),
        h('p', { class: 'finding-excerpt', dir: 'auto' }, item.text),
        item.box ? h('button', { class: 'ghost small', type: 'button', 'aria-pressed': 'false' },
          reviewT('fullEvidence'), icon('arrow')) : null));
  });

  const checks = payment?.reasons || [];
  const comparison = h('dl', { class: 'invoice-comparison' },
    h('div', { class: 'this-invoice' }, h('dt', {}, reviewT('current')), h('dd', {}, eur(invoice.amount_minor))),
    supplier?.avg_amount_minor != null ?
      h('div', {}, h('dt', {}, reviewT('usual')), h('dd', {}, eur(supplier.avg_amount_minor))) : null,
    last ? h('div', {}, h('dt', {}, reviewT('previous')), h('dd', {}, eur(last.amount_minor))) : null);

  const showsDuplicate = duplicate && checks.some(({ code }) =>
    code === 'CONFIRMED_DUPLICATE_INVOICE' || code === 'DUPLICATE_INVOICE');
  const original = showsDuplicate ? h('section', { class: 'invoice-evidence original-payment' },
    h('h2', {}, reviewT(duplicate.payment_status === 'COMPLETED' ? 'oldPaid' : 'oldAttempt')),
    h('p', {}, duplicate.invoice_no, ' · ', eur(duplicate.amount_minor)),
    duplicate.bank_reference ? receipt(t('bankRef'), duplicate.bank_reference) : null,
    h('a', { class: 'invoice-link', href: invoiceLink(duplicate.invoice_id, duplicate.proposal_id, source) },
      reviewT('oldReview'), icon('arrow'))) : null;

  const reviewActions = payment ? paymentActions(payment, render) : [];
  const paymentDetail = {
    in_progress: t('inProgressLine'), rejected: t('rejectedLine'),
    failed: t('failedLine'), reconcile: t('reconcileLine'),
  }[payment?.state];
  view.replaceChildren(
    h('div', { class: 'invoice-heading' },
      h('a', { class: 'invoice-back', href: '#/' + source }, '← ', reviewT(fromPayments ? 'payments' : 'back')),
      h('div', { class: 'invoice-heading-row' },
        pageHead(invoice.supplier_name, invoice.invoice_no),
        h('div', { class: 'invoice-heading-actions' },
          payment ? stateTag(payment.state, t('state.' + payment.state)) :
            stateTag(invoice.status, t('status_' + invoice.status))))),
    h('div', { class: 'invoice-review-layout' },
      invoiceDocument(data, findingRows),
      h('aside', { class: 'invoice-review-side' },
        findingRows.length || checks.length ? h('section', { class: 'invoice-evidence', 'aria-labelledby': 'invoice-findings-title' },
          h('h2', { id: 'invoice-findings-title' }, reviewT('findings')),
          findingRows.length ? h('ol', { class: 'invoice-findings' }, findingRows) : null,
          checks.length ? h('div', { class: 'invoice-checks' },
            h('h3', {}, reviewT('checks')), h('ul', {}, checks.map(({ message, evidence }) => h('li', {}, message,
              evidence ? h('span', { class: 'evidence-quote' }, h('strong', {}, t('evidenceTitle')), h('span', { class: 'quote' }, evidence)) : null)))) : null) : null,
        paymentDetail ? h('p', { class: 'invoice-status-note' }, paymentDetail) : null,
        reviewActions.length ? h('div', { class: 'actions invoice-review-actions' }, reviewActions) : null,
        original,
        h('section', { class: 'invoice-evidence' },
          h('h2', {}, reviewT('history')), comparison,
          h('dl', { class: 'invoice-accounts' },
            h('div', {}, h('dt', {}, reviewT('printed')), h('dd', {}, invoice.masked_account)),
            supplier ? h('div', {}, h('dt', {}, reviewT('saved')), h('dd', {}, supplier.masked_account)) : null),
          records.length ? h('ul', { class: 'invoice-prior' }, records.map((record) =>
            h('li', {}, h('a', { href: invoiceLink(record.invoice_id, null, source) },
              h('span', {}, record.invoice_no, h('small', {}, when(record.created_at))),
              h('strong', {}, eur(record.amount_minor)), icon('arrow'))))) :
            h('p', { class: 'muted small' }, reviewT('noHistory')),
          payment?.bank_reference ? receipt(t('bankRef'), payment.bank_reference) : null))));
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
      if (!cents) { showError(err, t('amount')); return; }
      const body = { supplier_id: supplierSelect.value || null, supplier_name: name[1].value, invoice_no: number[1].value,
        bank_id: bankField[1].value, account_id: accountField[1].value, amount_minor: cents };
      if (uploadId) body.upload_id = uploadId;
      try {
        await api(invoiceId ? '/v1/invoices/' + invoiceId : '/v1/invoices', { method: invoiceId ? 'PUT' : 'POST', json: body });
        onDone();
      } catch (error) { showError(err, error.message); }
    },
  },
    hiddenText ? h('div', { class: 'hidden-box' }, icon('eyeoff'), h('strong', {}, t('pdfHidden')), h('span', { class: 'quote' }, hiddenText)) : null,
    h('label', { for: 'f-sup' }, t('supplier')), supplierSelect, name, number,
    h('div', { class: 'grid' }, h('div', {}, bankField), h('div', {}, amountField)),
    accountField, hint, err,
    h('div', { class: 'actions' }, h('button', { class: 'primary', type: 'submit' }, t('save')), h('button', { type: 'button', onclick: onDone }, t('cancel'))));
}

async function renderInvoices() {
  const [{ invoices }, { suppliers }] = await Promise.all([api('/v1/invoices'), api('/v1/suppliers')]);
  const slot = h('div', {});
  const reload = () => render();
  const put = (el, ...kids) => el.replaceChildren(...kids.flat().filter((k) => k != null && k !== false));
  const fileInput = h('input', { type: 'file', accept: 'application/pdf', id: 'pdf', multiple: true, hidden: true });
  const results = h('div', { class: 'results' });
  const queue = [];
  const showNext = () => {
    const item = queue.shift();
    if (!item) return render();
    put(slot, h('div', { class: 'swap-in' }, h('p', { class: 'muted' }, t('fillIn'), ' (', item.file, ')'),
      item.faint_text ? h('div', { class: 'notice warn' }, t('pdfFaint'), ' ', item.faint_text) : null,
      (item.instruction_like_text || []).length ? h('div', { class: 'notice warn' }, t('pdfNotice'), ' ', item.instruction_like_text.join(' … ')) : null,
      invoiceForm({ suppliers, values: item.prefill, uploadId: item.upload_id, hiddenText: item.hidden_text, onDone: showNext })));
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
          put(status, stateTag('rejected', t('ingestDup', out.supplier_name, out.invoice_no)));
        } else {
          count.review += 1;
          queue.push({ ...out, file: file.name });
          put(status, stateTag('needs_you', t('ingestReview', t(out.reason === 'unknown_supplier' ? 'ingestUnknown' : 'ingestFields'))));
        }
      } catch (error) {
        put(status, stateTag('blocked', error.message));
      }
    }
    toast(t('ingestSummary', count.added, count.review, count.duplicate), { ok: true });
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
        h('a', { class: 'invoice-link', href: invoiceLink(i.invoice_id) }, reviewT('open')),
        i.status === 'unpaid' ? h('button', { class: 'ghost small', onclick: async () => {
          const full = await api('/v1/invoices/' + i.invoice_id);
          row.replaceChildren(h('div', { class: 'swap-in', style: 'grid-column: 1 / -1' }, invoiceForm({ suppliers, values: full, invoiceId: i.invoice_id, hiddenText: '', onDone: reload })));
        } }, t('edit')) : null));
    return row;
  });
  view.replaceChildren(pageHead(t('invoices'), t('invLede')),
    h('form', {}, zone, fileInput, results, slot),
    items.length ? h('div', { class: 'ledger' }, items) : empty('invoices', t('noInvoices')));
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
      } catch (error) { showError(err, error.message); }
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
      h('div', { class: 'c-state' }, s.avg_amount_minor ? h('span', { class: 'state s-plain' }, t('usuallyShort')) : null),
      h('div', { class: 'c-actions' }, h('button', { class: 'ghost small', onclick: () => row.replaceChildren(h('div', { class: 'swap-in', style: 'grid-column: 1 / -1' }, supplierForm(s, reload))) }, t('edit'))));
    return row;
  });
  const supplierList = items.length ? h('div', { class: 'ledger' }, items) : null;
  view.replaceChildren(pageHead(t('trusted'), t('trustedHelp')), h('div', {}, supplierList),
    h('h2', {}, t('addSupplier')), supplierForm(null, reload));
}

// ---------------------------------------------------------------- AI connections
function copyButton(text) {
  const get = typeof text === 'function' ? text : () => text;
  const b = h('button', { class: 'small', type: 'button', onclick: async () => {
    try { await navigator.clipboard.writeText(get()); b.textContent = t('copied'); replay(b, 'swap-in'); } catch { toast(get()); }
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
        created.replaceChildren(h('div', { class: 'swap-in' }, connectorPanel(agent.token, cfg.public_url)));
        name.value = ''; limit.value = ''; err.hidden = true;
        list.replaceChildren(...(await agentRows()));
      } catch (error) { showError(err, error.message); }
    },
  }, h('label', { for: 'a-name' }, t('connectionName')), name, h('label', { for: 'a-lim' }, t('limit')), limit, err,
  h('div', { class: 'actions' }, h('button', { class: 'primary', type: 'submit' }, t('createConnection'))));
  const agentRows = async () => {
    const fresh = (await api('/v1/agents')).agents;
    if (!fresh.length) return [empty('ai', t('noAgents'))];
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
  view.replaceChildren(pageHead(t('ai'), t('aiHelp')), form, created, h('h2', {}, t('connections')), list);
}

// ---------------------------------------------------------------- activity
async function renderActivity() {
  const { activity } = await api('/v1/activity');
  view.replaceChildren(pageHead(t('activity'), t('actLede')), activity.length
    ? h('ul', { class: 'timeline' }, activity.map((a) => h('li', {}, h('time', {}, when(a.at)), a.summary)))
    : empty('activity', t('noActivity')));
}

document.documentElement.lang = lang;
render();
