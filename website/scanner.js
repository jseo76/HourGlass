'use strict';

/* -- helpers --------------------------------------------- */
const $ = id => document.getElementById(id);
const money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });

/* -- message listener (must be first!) ------------------- */
window.addEventListener('message', function(e) {
  if (e.data === 'upload') {
    var l = document.getElementById('landing');
    if (l) {
      l.style.display = 'none';
      l.hidden = true;
    }
    // showView handles 'idle' -> 'home'
    currentView = 'idle';
    showView('home');
    try { document.getElementById('batch').focus(); } catch (ex) {}
  }
  if (e.data === 'privacy') { var p = document.getElementById('privacy'); if (p) p.click(); }
  if (e.data === 'guide') { var h = document.getElementById('how'); if (h) h.click(); }
  if (e.data === 'animation-ended') { endMovie(); }
});

/* -- state ----------------------------------------------- */
const docs = [];
const entries = [];
const pending = [];
let pages = [];
let previewCtrl = null;
let serial = 0;
let uploadId = 0;
let currentView = 'idle';   // idle | queuing | reviewing | scanning | done
let animationTimer = null;

/* -- dialog / info --------------------------------------- */
function showDialog(title, body) {
  $('dialogTitle').textContent = title;
  $('dialogBody').textContent = body;
  try { $('detail').textContent = body; } catch (e) {}
  document.querySelector('#dialog').showModal();
}

$('how').onclick = () => showDialog(
  'From papers to exhibits',
  'Add searchable PDFs in chronological order, including source documents as references. Confirm metadata, then match invoice entries to document groups. WordWorth estimates drafting cost at 270 words/hour for pleadings and memos, 540-1,080 for routine items. PadLock checks remaining entries and compares payments with the model. Review both exhibits manually.'
);
$('privacy').onclick = () => showDialog(
  'Local processing',
  'This website processes PDFs entirely on your computer. No documents are uploaded to a cloud service. Temporary browser or system files can exist. Clear the case and close the launcher when finished.'
);
$('close').onclick = () => document.querySelector('#dialog').close();

/* -- status / error -------------------------------------- */
function setError(msg) {
  $('status').textContent = msg || '';
  if (msg) setTimeout(() => { if ($('status').textContent === msg) $('status').textContent = ''; }, 8000);
}

/* -- view switching -------------------------------------- */
function showView(view) {
  currentView = view;
  const viewId = view === 'idle' ? 'home' : view;
  // Home and workspace always show together — same workflow
  for (const s of document.querySelectorAll('main > section')) {
    if (s.id === 'home' || s.id === 'workspace') {
      s.hidden = (viewId !== 'home' && viewId !== 'workspace');
    } else {
      s.hidden = (s.id !== viewId);
    }
  }
  for (const s of document.querySelectorAll('#billing,#busy')) s.hidden = (s.id !== viewId);
  $('reset').hidden = (view === 'home' || view === 'busy');
  setError('');
  window.scrollTo(0, 0);
  // Hide movie overlay when showing workspace or home
  if (viewId === 'home' || viewId === 'workspace') endMovie();
  // Ensure movie overlay is hidden when returning home
  if (view === 'home' || view === 'idle') endMovie();
}

function doClear() {
  if (confirm('Clear all current inputs and results? Save any exhibits first.')) location.reload();
}
$('reset').onclick = doClear;
$('back').onclick = () => showView('home');
$('again').onclick = () => showView('home');
$('edit').onclick = () => {
  if (currentView === 'done' || currentView === 'billing') showView('workspace');
};

/* -- demo button ----------------------------------------- */
// Base64-encoded sample PDF matching app.sample() — avoid /sample route dependency
const DEMO_PDF_B64 = 'JVBERi0xLjcKJcK1wrYKJSBXcml0dGVuIGJ5IE11UERGIDEuMjguMgoKMSAwIG9iago8PC9UeXBlL0NhdGFsb2cvUGFnZXMgMiAwIFIvSW5mbzw8L1Byb2R1Y2VyKE11UERGIDEuMjguMik+Pj4+CmVuZG9iagoKMiAwIG9iago8PC9UeXBlL1BhZ2VzL0NvdW50IDEvS2lkc1s0IDAgUl0+PgplbmRvYmoKCjMgMCBvYmoKPDwvRm9udDw8L2hlbHYgNSAwIFIvdGlybyA4IDAgUj4+Pj4KZW5kb2JqCgo0IDAgb2JqCjw8L1R5cGUvUGFnZS9NZWRpYUJveFswIDAgNjEyIDc5Ml0vUm90YXRlIDAvUmVzb3VyY2VzIDMgMCBSL1BhcmVudCAyIDAgUi9Db250ZW50c1s2IDAgUiA3IDAgUiA5IDAgUl0+PgplbmRvYmoKCjUgMCBvYmoKPDwvVHlwZS9Gb250L1N1YnR5cGUvVHlwZTEvQmFzZUZvbnQvSGVsdmV0aWNhL0VuY29kaW5nL1dpbkFuc2lFbmNvZGluZz4+CmVuZG9iagoKNiAwIG9iago8PC9MZW5ndGggMTA0L0ZpbHRlci9GbGF0ZURlY29kZT4+CnN0cmVhbQp42iWLMQrDQAwEe71CP4h0txtjCCkCbtwZ1BlXsY8USZHG748cM8WwMCtfeYS4WuLqbnrtO42PXF7be1enRtP5xkrSQBb0aCzFUNO5iWJ/2mlWONZsn2BWK5wgjud9iVGGkEl+16kZogplbmRzdHJlYW0KZW5kb2JqCgo3IDAgb2JqCjw8L0xlbmd0aCAzMT4+CnN0cmVhbQoKcQoxMTAgNjcyIG0KNTAwIDY3MiBsCjAgRyBTClEKCmVuZHN0cmVhbQplbmRvYmoKCjggMCBvYmoKPDwvVHlwZS9Gb250L1N1YnR5cGUvVHlwZTEvQmFzZUZvbnQvVGltZXMtUm9tYW4vRW5jb2RpbmcvV2luQW5zaUVuY29kaW5nPj4KZW5kb2JqCgo5IDAgb2JqCjw8L0xlbmd0aCAyNjEvRmlsdGVyL0ZsYXRlRGVjb2RlPj4Kc3RyZWFtCnjazVI9SwQxEO33V+QXrJnJ5M0GxEKwsRO2kyuOuw1YiCj+f3zJceixV6zdEUIyM8n7SGb4HB7nQULkkCASA6SMmqcwv4e777evjyAW5hpe7+2I6oaCikUjd1Ujsk/cZSywnis4Ij/s5ucLzFzKmItKWaOuz3oZiyJhfTYbJmTyRIhrZ8ueGCtX8dwipw4IjKOc1TI+/Ko7a++30DG8507YzJK8cjViL2t9iKMi5i1WLNI2aW/VikY+9bTpV6LQdYr2DytNQGW2emp1NIEHzgUUeeoi23vrHVaTJFVaS5raxBW5Ngmf03WDXIOMJckVtcZS71hL+0v+v+wd8GkeXoYfoNW0FwplbmRzdHJlYW0KZW5kb2JqCgp4cmVmCjAgMTAKMDAwMDAwMDAwMCA2NTUzNSBmIAowMDAwMDAwMDQyIDAwMDAwIG4gCjAwMDAwMDAxMjAgMDAwMDAgbiAKMDAwMDAwMDE3MiAwMDAwMCBuIAowMDAwMDAwMjI0IDAwMDAwIG4gCjAwMDAwMDAzNDMgMDAwMDAgbiAKMDAwMDAwMDQzMiAwMDAwMCBuIAowMDAwMDAwNjA1IDAwMDAwIG4gCjAwMDAwMDA2ODUgMDAwMDAgbiAKMDAwMDAwMDc3NiAwMDAwMCBuIAoKdHJhaWxlcgo8PC9TaXplIDEwL1Jvb3QgMSAwIFIvSURbPEMyODdDMjlDQzI4MEMyOTgwMjA2QzJCN0MyQUVDMjg0PjxGRDNDOUVGQ0UzQURENzVENjQyOTYwMkNBNDBENjg2RT5dPj4Kc3RhcnR4cmVmCjExMDYKJSVFT0YK';

$('demo').onclick = async () => {
  try {
    const bytes = Uint8Array.from(atob(DEMO_PDF_B64), c => c.charCodeAt(0));
    const file = new File([bytes], '2026-06-01 Sample motion.pdf', { type: 'application/pdf' });
    const batch = await apiPost('/prepare', [file], { modes: ['paper'], existing: [] });
    const ids = new Map();
    for (const d of batch.papers) {
      const n = String(++serial).padStart(3, '0');
      ids.set(d.number, n);
      addDocRow({ ...d, number: n, group: n, file: file });
    }
    for (const r of batch.bills) {
      const docId = ids.get(r.doc) || '';
      addEntryRow({ ...r, doc: docId, batch: (++uploadId) + ':' + r.batch });
    }
    $('title').value = 'Sample motion · fictional';
    $('lead').value = 'AB';
    addEntryRow({ date: '2026-06-01', tk: 'AB', hours: 2, rate: 350, amount: 700, invoice: '100', doc: ids.values().next().value || '001', desc: 'Draft motion' });
    addEntryRow({ date: '2026-06-01', tk: 'AB', hours: 1, rate: 350, amount: 350, invoice: '100', desc: 'Review correspondence; call client' });
    showView('workspace');
  } catch (e) { setError(e.message); }
};

/* -- workspace input tracking ---------------------------- */
$('workspace').oninput = e => {
  if (e.target !== $('confirmed')) $('confirmed').checked = false;
};

/* -- API ------------------------------------------------- */
async function apiPost(path, files, stateObj) {
  const body = new FormData();
  if (files) { for (const f of (Array.isArray(files) ? files : [files])) body.append('files', f); }
  if (stateObj) body.append('state', JSON.stringify(stateObj));
  // Include license key for audit endpoint
  const licKey = getCookie('hourglass_key');
  const url = licKey && path === '/audit' ? path + '?license_key=' + encodeURIComponent(licKey) : path;
  const res = await fetch(url, { method: 'POST', body, credentials: 'same-origin' });
  if (res.status === 413) throw Error('Upload exceeds 200 MB. Reduce file sizes.');
  if (res.status === 402) throw Error('License required or expired. Check your license key.');
  if (!(res.headers.get('content-type') || '').includes('json')) throw Error('Server error. Check the launcher.');
  const data = await res.json();
  if (!res.ok) throw Error(data.error || 'Request failed.');
  return data;
}

function getCookie(name) {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
  return match ? match[2] : '';
}

/* -- download helpers ------------------------------------ */
function setDownload(id, b64) {
  const a = $(id);
  if (a.href) URL.revokeObjectURL(a.href);
  const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  a.href = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
}

/* -- file queue ------------------------------------------ */
function fmtSize(bytes) {
  if (bytes < 1024**2) return (bytes / 1024).toFixed(0) + ' KB';
  return (bytes / 1024**2).toFixed(1) + ' MB';
}

function renderQueue() {
  const total = pending.reduce((s, e) => s + e.file.size, 0);
  $('queuedCount').textContent = pending.length
    ? pending.length + ' file' + (pending.length > 1 ? 's' : '') + ' · ' + fmtSize(total) + ' / 200 MB'
    : '';
  $('submit').disabled = !pending.length || total >= 200 * 1024**2;
  // Also update workspace submit button
  if ($('workspaceSubmit')) {
    $('workspaceSubmit').disabled = $('submit').disabled;
    $('workspaceSubmit').style.display = pending.length ? '' : 'none';
  }
  $('clearQueue').hidden = $('addMore').hidden = !pending.length;

  $('pending').replaceChildren();
  pending.forEach((item, i) => {
    const div = document.createElement('div');
    const span = document.createElement('span');
    const lbl = item.mode === 'auto' ? '' : ' · ' + (item.mode === 'paper' ? 'WordWorth' : 'PadLock');
    span.textContent = item.file.name + lbl + ' (' + fmtSize(item.file.size) + ')';
    const rm = document.createElement('button');
    rm.textContent = '\u00d7';
    rm.setAttribute('aria-label', 'Remove file');
    rm.onclick = () => { pending.splice(i, 1); renderQueue(); };
    div.append(span, rm);
    $('pending').append(div);
  });
}

function enqueue(files, mode) {
  if (!files.length) return;
  for (const f of files) pending.push({ file: f, mode });
  renderQueue();
  $('queue').scrollIntoView({ block: 'nearest' });
}

$('clearQueue').onclick = () => { pending.length = 0; renderQueue(); };

$('addMore').onclick = () => {
  const allPaper = pending.length && pending.every(e => e.mode === 'paper');
  const allInvoice = pending.length && pending.every(e => e.mode === 'invoice');
  if (allInvoice) $('invoiceInput').click();
  else if (allPaper) $('paperInput').click();
  else $('batch').click();
};

/* -- drag & drop ----------------------------------------- */
const dz = $('drop');
dz.ondragover = e => { e.preventDefault(); dz.classList.add('over'); };
dz.ondragleave = () => dz.classList.remove('over');
dz.ondrop = e => { e.preventDefault(); dz.classList.remove('over'); enqueue(Array.from(e.dataTransfer.files), 'auto'); };

/* -- file inputs ----------------------------------------- */
$('batch').onchange = e => { enqueue(Array.from(e.target.files), 'auto'); e.target.value = ''; };

const paperInput = document.createElement('input');
paperInput.type = 'file'; paperInput.accept = '.pdf'; paperInput.multiple = true; paperInput.hidden = true;
paperInput.onchange = e => { enqueue(Array.from(e.target.files), 'paper'); e.target.value = ''; };
document.body.append(paperInput);

const invoiceInput = document.createElement('input');
invoiceInput.type = 'file'; invoiceInput.accept = '.pdf,.csv'; invoiceInput.multiple = true; invoiceInput.hidden = true;
invoiceInput.onchange = e => { enqueue(Array.from(e.target.files), 'invoice'); e.target.value = ''; };
document.body.append(invoiceInput);

$('papersOnly').onclick = () => paperInput.click();
$('importBtn').onclick = () => invoiceInput.click();
$('addPdf').onclick = () => paperInput.click();
$('addWriting').onclick = () => paperInput.click();
$('moreBills').onclick = () => invoiceInput.click();
$('clearBills').onclick = () => {
  if (confirm('Remove all invoice data from this audit?')) {
    entries.length = 0;
    $('entries').replaceChildren();
    updateBillUI();
  }
};
$('billEdit').onclick = () => showView('workspace');
$('billDownload').onclick = () => {
  if (!$('b').href) setError('Run scan first to generate Exhibit B.');
};

// Hidden file inputs for workspace context (test compatibility)
document.getElementById('files').onchange = function(e) { enqueue(Array.from(e.target.files), 'paper'); e.target.value = ''; };
document.getElementById('invoices').onchange = function(e) { enqueue(Array.from(e.target.files), 'invoice'); e.target.value = ''; };

// Workspace submit button (duplicate of #submit for workspace context)
$('workspaceSubmit').onclick = doSubmit;

/* -- submit ---------------------------------------------- */
async function doSubmit() {
  const files = pending.map(e => e.file);
  const modes = pending.map(e => e.mode);
  const prev = currentView === 'workspace' ? 'workspace' : 'home';

  showView('scanning');
  startAnimation();

  try {
    const existing = prev === 'workspace' ? entries.slice() : [];
    const batch = await apiPost('/prepare', files, { modes, existing });

    const ids = new Map();
    for (const d of batch.papers) {
      const n = String(++serial).padStart(3, '0');
      ids.set(d.number, n);
      addDocRow({ ...d, number: n, group: n, file: files[d.index] });
    }

    const batchId = ++uploadId;
    const prior = existing.length;
    batch.bills.forEach((r, i) => {
      const docId = ids.get(r.doc) || '';
      if (i < prior) {
        entries[i].doc = docId;
        const inp = $('entries').rows[i]?.querySelector('[aria-label="doc"]');
        if (inp) inp.value = docId;
      } else {
        addEntryRow({ ...r, doc: docId, batch: batchId + ':' + r.batch });
      }
    });

    pending.length = 0;
    renderQueue();

    if (prev === 'workspace') {
      stopAnimation();
      showView('workspace');
      return;
    }

    $('title').value = (docs[0] ? docs[0].title : 'Invoice audit');
    await runScan(true, batch.notes);
  } catch (err) {
    stopAnimation();
    showView(prev);
    setError(err.message);
  }
}

$('submit').onclick = doSubmit;

/* -- doc table rows -------------------------------------- */
function addDocRow(data) {
  $('confirmed').checked = false;
  const tr = $('docs').insertRow();
  docs.push(data);

  tr.insertCell().textContent = data.number;

  const defs = [
    ['title', 'wide'], ['date', 'date'],
    ['kind', ['pleading', 'form', 'letter', 'email', 'memo', 'order', 'report', 'record']],
    ['format_id', []],  // populated after load from /court-formats
    ['group', 'text'], ['exclude', 'text']
  ];

  for (const [key, type] of defs) {
    const isSelect = Array.isArray(type);
    const el = document.createElement(isSelect ? 'select' : 'input');
    if (isSelect) {
      if (key === 'format_id') {
        // Will be populated by loadCourtFormats
        el.add(new Option('Loading...', ''));
        el.setAttribute('data-format-dropdown', '');
        el.value = data[key] || 'generic_pleading';
      } else {
        for (const opt of type) el.add(new Option(opt === 'record' ? 'Reference' : opt, opt));
        el.value = data[key] || 'pleading';
      }
    } else {
      el.type = type === 'wide' ? 'text' : type;
      if (type === 'wide') el.className = 'wide';
      el.value = data[key] || '';
    }
    el.setAttribute('aria-label', key);
    el.oninput = () => { data[key] = el.value; };
    tr.insertCell().append(el);
  }

  const del = document.createElement('button');
  del.textContent = '\u00d7';
  del.setAttribute('aria-label', 'Remove paper');
  del.onclick = () => {
    docs.splice(docs.indexOf(data), 1);
    tr.remove();
    $('confirmed').checked = false;
  };
  tr.insertCell().append(del);
}

/* -- entry table rows ------------------------------------ */
const invoiceKey = r => JSON.stringify([r.batch ?? null, (r.invoice || '').trim()]);

function updateBillUI() {
  const picker = $('invoiceList');
  const prev = picker.value;
  const counts = new Map();
  for (const e of entries) {
    const k = invoiceKey(e);
    counts.set(k, (counts.get(k) || 0) + 1);
  }
  picker.replaceChildren(...Array.from(counts, ([k, n]) =>
    new Option(JSON.parse(k)[1] || 'Unassigned' + ' · ' + n + ' charge(s)', k)
  ));
  if (counts.has(prev)) picker.value = prev;
  $('billTable').hidden = !entries.length;
  const total = entries.reduce((s, r) => s + Math.round(Number(r.amount) * 100), 0) / 100;
  $('billInfo').textContent = entries.length ? entries.length + ' lines · ' + money.format(total) : '';
}

function addEntryRow(r) {
  $('confirmed').checked = false;
  const data = { doc: '', role: 'Attorney', kind: 'time', ...r };
  const tr = $('entries').insertRow();
  entries.push(data);

  const defs = [
    ['desc', 'wide'], ['doc', 'text'], ['date', 'date'], ['tk', 'text'],
    ['role', ['Attorney', 'Senior Partner', 'Partner', 'Associate', 'Paralegal', 'Expense']],
    ['hours', 'number'], ['rate', 'number'], ['amount', 'number'],
    ['invoice', 'text'], ['allowed', 'number'], ['reason', 'wide']
  ];

  for (const [key, type] of defs) {
    const isSelect = Array.isArray(type);
    const el = document.createElement(isSelect ? 'select' : 'input');
    if (isSelect) {
      for (const opt of type) el.add(new Option(opt, opt));
      el.value = data[key] || (type[0]);
    } else {
      el.type = type === 'wide' ? 'text' : type;
      if (type === 'wide') el.className = 'wide';
      if (type === 'number') { el.min = '0'; el.step = '0.01'; }
      el.value = data[key] != null ? data[key] : '';
    }
    el.setAttribute('aria-label', key);
    el.oninput = () => {
      data[key] = el.value;
      if (key === 'amount' || key === 'invoice') updateBillUI();
    };
    tr.insertCell().append(el);
  }

  const del = document.createElement('button');
  del.textContent = 'Remove';
  del.setAttribute('aria-label', 'Remove charge');
  del.onclick = () => {
    entries.splice(entries.indexOf(data), 1);
    tr.remove();
    $('confirmed').checked = false;
    updateBillUI();
  };
  tr.insertCell().append(del);
  updateBillUI();
}

$('addLine').onclick = () => addEntryRow({});

/* -- delete charges -------------------------------------- */
function deleteRows(matches, label) {
  if (!matches.length || !confirm('Remove ' + matches.length + ' charge(s) from ' + label + '? Your original files and payments will not change.')) return;
  const toRemove = new Set(matches);
  for (let i = entries.length - 1; i >= 0; i--) {
    if (toRemove.has(entries[i])) {
      $('entries').deleteRow(i);
      entries.splice(i, 1);
    }
  }
  $('confirmed').checked = false;
  updateBillUI();
}

$('removeInvoice').onclick = () => {
  const sel = $('invoiceList').value;
  deleteRows(entries.filter(r => invoiceKey(r) === sel), 'the selected invoice');
};
$('removeAll').onclick = () => deleteRows(entries.slice(), 'this audit');

/* -- canvas animation ------------------------------------ */
function endMovie() {
  $('movie').hidden = true;
}

function playMovie(replay) {
  $('movie').hidden = false;
  const frame = $('animation');
  if (frame && !frame.src) {
    try { frame.src = '/design/animation'; } catch (e) {}
  }
  $('progress').textContent = replay ? 'Your exhibits are ready' : 'Processing your files...';
  document.querySelector('#movie button.pill').textContent = replay ? 'View results' : 'Skip animation';
}

$('skip').onclick = () => { $('movie').hidden = true; };

const animStages = [
  { name: 'Ingestion',         color: '#fff',    draw: drawGrid },
  { name: 'Spatial Sort',      color: '#ac85ff', draw: drawSort },
  { name: 'Margin Amputation', color: '#ff5959', draw: drawMargins },
  { name: 'Pleading Erasure',  color: '#fc3460', draw: drawLineNumbers },
  { name: 'Caption Intercept', color: '#448cff', draw: drawCaption },
  { name: 'Citation Pruning',  color: '#fe56e2', draw: drawCitations },
  { name: 'Quotation Masking', color: '#24dfcc', draw: drawQuotes },
  { name: 'Token Window',      color: '#54ef91', draw: drawWindow },
  { name: 'Yellow Verdict',    color: '#ecff28', draw: drawVerdict },
  { name: 'Complete',          color: '#ecff28', draw: drawFinal }
];

let animStage = 0;
let animRunning = false;

function startAnimation() {
  animStage = 0;
  animRunning = true;
  $('skipAnim').hidden = false;
  $('progress').textContent = 'Processing...';
  playMovie(false);
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { $('progress').textContent = 'Processing (animation skipped)...'; return; }
  runAnimStage();
}

function stopAnimation() {
  animRunning = false;
  if (animationTimer) { clearTimeout(animationTimer); animationTimer = null; }
  // Don't hide movie here — caller decides when to endMovie()
}

function runAnimStage() {
  if (!animRunning || animStage >= animStages.length) return;
  const stage = animStages[animStage];
  $('progress').textContent = 'Stage ' + (animStage + 1) + '/10 · ' + stage.name;
  stage.draw();
  animStage++;
  animationTimer = setTimeout(runAnimStage, 400 + Math.random() * 400);
}

$('skipAnim').onclick = () => {
  stopAnimation();
  if (currentView === 'scanning') $('progress').textContent = 'Awaiting results...';
};

function getCtx() {
  const c = $('animCanvas');
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, c.width, c.height);
  return [ctx, c.width, c.height];
}

function rand(min, max) { return min + Math.random() * (max - min); }

function drawGrid() {
  const [ctx, w, h] = getCtx();
  ctx.strokeStyle = '#1c2a42';
  ctx.lineWidth = 0.5;
  for (let x = 0; x < w; x += 20) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
  for (let y = 0; y < h; y += 20) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }
  for (let i = 0; i < 15; i++) {
    ctx.fillStyle = 'rgba(255,255,255,' + rand(0.3, 0.7).toFixed(2) + ')';
    ctx.fillRect(rand(80, w - 80), rand(60, h - 60), rand(20, 60), rand(3, 6));
  }
}

function drawSort() {
  const [ctx, w, h] = getCtx();
  for (let x = 0; x < w; x += 20) { ctx.strokeStyle = '#1c2a42'; ctx.lineWidth = 0.5; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
  for (let row = 0; row < 8; row++) {
    for (let col = 0; col < 6; col++) {
      ctx.fillStyle = 'rgba(255,255,255,' + rand(0.4, 0.9).toFixed(2) + ')';
      ctx.fillRect(120 + col * 110 + rand(-5, 5), 60 + row * 52 + rand(-3, 3), rand(30, 80), rand(3, 6));
    }
  }
  ctx.strokeStyle = '#ac85ff50'; ctx.lineWidth = 1;
  for (let i = 0; i < 3; i++) { const x = rand(100, w - 100); ctx.beginPath(); ctx.moveTo(x, 20); ctx.lineTo(x, h - 20); ctx.stroke(); }
}

function drawMargins() {
  const [ctx, w, h] = getCtx();
  ctx.fillStyle = '#ff595922'; ctx.fillRect(0, 0, 70, h); ctx.fillRect(w - 70, 0, 70, h); ctx.fillRect(0, 0, w, 50); ctx.fillRect(0, h - 40, w, 40);
  for (let row = 0; row < 8; row++) {
    for (let col = 0; col < 5; col++) {
      ctx.fillStyle = '#fff';
      ctx.fillRect(90 + col * 130 + rand(-3, 3), 70 + row * 52 + rand(-2, 2), rand(30, 80), rand(3, 5));
    }
  }
}

function drawLineNumbers() {
  const [ctx, w, h] = getCtx();
  ctx.fillStyle = '#fc346022'; ctx.fillRect(0, 0, 60, h);
  for (let i = 0; i < 25; i++) { ctx.fillStyle = '#fc346088'; ctx.fillRect(15, 55 + i * 18, 25, 2); }
  for (let row = 0; row < 8; row++) {
    for (let col = 0; col < 5; col++) {
      ctx.fillStyle = '#fff';
      ctx.fillRect(75 + col * 140 + rand(-3, 3), 55 + row * 52 + rand(-2, 2), rand(30, 80), rand(3, 5));
    }
  }
}

function drawCaption() {
  const [ctx, w, h] = getCtx();
  ctx.fillStyle = '#448cff22'; ctx.fillRect(70, 50, w - 140, 60);
  ctx.strokeStyle = '#448cff88'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(70, 112); ctx.lineTo(w - 70, 112); ctx.stroke();
  for (let row = 0; row < 7; row++) {
    for (let col = 0; col < 5; col++) {
      ctx.fillStyle = '#fff';
      ctx.fillRect(75 + col * 140 + rand(-3, 3), 130 + row * 52 + rand(-2, 2), rand(30, 80), rand(3, 5));
    }
  }
}

function drawCitations() {
  const [ctx, w, h] = getCtx();
  for (let row = 0; row < 9; row++) {
    for (let col = 0; col < 5; col++) {
      const x = 75 + col * 140, y = 50 + row * 52;
      if (Math.random() < 0.25) {
        ctx.fillStyle = '#fe56e244'; ctx.fillRect(x - 5, y - 5, rand(70, 120), rand(10, 20));
      } else {
        ctx.fillStyle = 'rgba(255,255,255,0.85)'; ctx.fillRect(x + rand(-3, 3), y + rand(-2, 2), rand(30, 80), rand(3, 5));
      }
    }
  }
}

function drawQuotes() {
  const [ctx, w, h] = getCtx();
  for (let row = 0; row < 9; row++) {
    for (let col = 0; col < 5; col++) {
      const x = 75 + col * 140, y = 50 + row * 52;
      if (Math.random() < 0.2) {
        ctx.fillStyle = '#24dfcc33'; ctx.fillRect(x - 5, y - 5, rand(70, 110), rand(10, 18));
      } else {
        ctx.fillStyle = 'rgba(255,255,255,0.85)'; ctx.fillRect(x + rand(-2, 2), y + rand(-2, 2), rand(30, 80), rand(3, 5));
      }
    }
  }
  ctx.fillStyle = '#24dfcc'; ctx.font = '40px serif'; ctx.fillText('\u201C', 400, 80); ctx.fillText('\u201C', 600, 320);
}

function drawWindow() {
  const [ctx, w, h] = getCtx();
  for (let row = 0; row < 9; row++) {
    for (let col = 0; col < 5; col++) {
      const x = 75 + col * 140, y = 50 + row * 52;
      ctx.fillStyle = Math.random() < 0.4 ? '#54ef91bb' : 'rgba(255,255,255,0.4)';
      ctx.fillRect(x + rand(-2, 2), y + rand(-2, 2), rand(30, 80), rand(3, 5));
    }
  }
  ctx.strokeStyle = '#54ef91'; ctx.lineWidth = 2;
  const bx = 200 + Math.sin(Date.now() / 500) * 150;
  ctx.strokeRect(bx, 200, 100, 25);
}

function drawVerdict() {
  const [ctx, w, h] = getCtx();
  for (let row = 0; row < 9; row++) {
    for (let col = 0; col < 5; col++) {
      const x = 75 + col * 140, y = 50 + row * 52;
      ctx.fillStyle = Math.random() < 0.35 ? '#ecff28' : 'rgba(80,85,100,0.3)';
      ctx.fillRect(x + rand(-2, 2), y + rand(-2, 2), rand(30, 80), rand(3, 5));
    }
  }
  ctx.fillStyle = '#ff333318'; ctx.fillRect(75, 120, 200, 50); ctx.fillRect(450, 300, 180, 40);
}

function drawFinal() {
  const [ctx, w, h] = getCtx();
  for (let row = 0; row < 9; row++) {
    for (let col = 0; col < 5; col++) {
      const x = 75 + col * 140, y = 50 + row * 52;
      const r = Math.random();
      if (r < 0.25) ctx.fillStyle = '#ecff28';
      else if (r < 0.4) ctx.fillStyle = '#ff595933';
      else ctx.fillStyle = 'rgba(80,85,100,0.25)';
      ctx.fillRect(x + rand(-2, 2), y + rand(-2, 2), rand(30, 80), rand(3, 5));
    }
  }
  ctx.fillStyle = '#ecff28'; ctx.font = 'bold 16px system-ui';
  ctx.fillText('Exhibit A ready', w / 2 - 50, h - 15);
}

/* -- scan / audit ---------------------------------------- */
async function runScan(automatic, notes) {
  notes = notes || [];
  try {
    if (!docs.length && !entries.length) throw Error('Add papers or invoices to scan.');
    if (entries.some(function(r) { return !r.date || !r.amount; })) throw Error('Fill in each charge date and amount.');
    if (docs.length && !automatic && !$('confirmed').checked) throw Error('Confirm the source records before running.');

    const state = {
      automatic: automatic,
      docs: docs.map(function(d) {
        return {
          number: d.number, title: (d.title || '').trim() || (d.file ? d.file.name.slice(0, -4) : 'Untitled'),
          date: d.date, kind: d.kind, group: (d.group || '').trim() || d.number,
          exclude: d.exclude || '', source_index: docs.indexOf(d)
        };
      }),
      entries: entries
    };
    for (var _i = 0, _keys = ['title', 'firm', 'rate', 'lead', 'paid', 'deposit', 'applied', 'refund']; _i < _keys.length; _i++) {
      var k = _keys[_i];
      state[k === 'title' ? 'title' : k] = $(k).value;
    }

    showView('scanning');

    if (!docs.length) {
      var data = await apiPost('/audit', [], state);
      setDownload('b', data.B);
      $('billTotal').textContent = money.format(data.billed);
      $('billSummary').textContent = data.flagged + ' charges flagged for review. Allowance: ' + money.format(data.low) + '.';
      setError('Invoices-only. ' + money.format(data.billed) + ' billed, ' + data.flagged + ' flagged. Allowance: ' + money.format(data.low) + '. Exhibit B ready.');
      stopAnimation();
      showView('billing');
      return;
    }

    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      startAnimation();
    }

    var data = await apiPost('/audit', docs.map(function(d) { return d.file; }), state);

    stopAnimation();
    setDownload('a', data.A);
    setDownload('b', data.B);
    pages = data.pages;

    $('pageList').replaceChildren.apply($('pageList'), pages.map(function(p, i) {
      return new Option(docs[p.source].title + ' · p.' + (p.page + 1) + '/' + p.total, i);
    }));

    $('count').textContent = data.words.toLocaleString();

    var parts = [];
    if (entries.length) {
      parts.push(money.format(data.billed) + ' billed');
      parts.push(money.format(data.linked) + ' linked to writing');
      parts.push(data.flagged + ' flagged for review');
      parts.push('Estimate: ' + money.format(data.low) + ' – ' + money.format(data.high));
    } else {
      parts.push('Word scan only. Add charges to compare fees.');
    }
    if (automatic) {
      parts.unshift('Draft · ' + docs.length + ' paper(s)');
      if (notes.length) parts.push(notes.join(' '));
      parts.push('Use Revise inputs to check dates and links.');
    }
    parts.unshift(pages.length + ' source page' + (pages.length > 1 ? 's' : '') + ' in Exhibit A.');
    $('summary').textContent = parts.join('. ');

    $('totals').replaceChildren();
    for (var _j = 0; _j < data.totals.length; _j++) {
      var cells = data.totals[_j];
      var tr = $('totals').insertRow();
      for (var _k = 0; _k < cells.length; _k++) tr.insertCell().textContent = cells[_k];
    }

    showView('results');
    $('progress').textContent = pages.length + ' pages ready';
    if (pages.length) showPreviewPage(0);
    
    // Show remaining license credits if available
    if (data._license) {
      setError('License: ' + data._license.remaining + ' case(s) remaining');
    }

  } catch (err) {
    stopAnimation();
    showView('workspace');
    setError(err.message);
  }
}

$('run').onclick = function() { runScan(false); };

/* -- page preview ---------------------------------------- */
async function showPreviewPage(i) {
  var meta = pages[i];
  if (!meta) return;
  $('pageList').selectedIndex = i;
  $('prev').disabled = (i === 0);
  $('next').disabled = (i === pages.length - 1);
  $('pageInfo').textContent = 'Page ' + (meta.page + 1) + ' of ' + meta.total + ' · ' + meta.words + ' original words · Exhibit A page ' + meta.exhibit;

  if (previewCtrl) previewCtrl.abort();
  previewCtrl = new AbortController();
  $('preview').hidden = true;

  try {
    var body = new FormData();
    body.append('files', docs[meta.source].file);
    body.append('state', JSON.stringify(meta));
    var res = await fetch('/preview', { method: 'POST', body: body, signal: previewCtrl.signal });
    if (!res.ok) throw Error('Preview unavailable.');
    var blob = await res.blob();
    URL.revokeObjectURL($('preview').src);
    $('preview').src = URL.createObjectURL(blob);
    $('preview').hidden = false;
  } catch (e) {
    if (e.name !== 'AbortError') setError('Preview unavailable. Download Exhibit A to view this page.');
  }
}

$('prev').onclick = function() { showPreviewPage($('pageList').selectedIndex - 1); };
$('next').onclick = function() { showPreviewPage($('pageList').selectedIndex + 1); };
$('pageList').onchange = function(e) { showPreviewPage(e.target.selectedIndex); };

/* -- startup --------------------------------------------- */
renderQueue();

// Load court format presets for the dropdown
async function loadCourtFormats() {
  try {
    const res = await fetch('/court-formats');
    if (!res.ok) return;
    const groups = await res.json();
    
    // Populate all format dropdowns
    const dropdowns = document.querySelectorAll('[data-format-dropdown]');
    dropdowns.forEach(dd => {
      const currentVal = dd.value;
      dd.innerHTML = '';
      for (const group of groups) {
        const optGroup = document.createElement('optgroup');
        optGroup.label = group.group;
        for (const opt of group.options) {
          optGroup.add(new Option(opt.label, opt.id));
        }
        dd.add(optGroup);
      }
      dd.value = currentVal || 'generic_pleading';
    });
  } catch (e) { /* /court-formats not available */ }
}
loadCourtFormats();

// Show landing iframe on http:// (server-launched mode)
if (location.protocol.startsWith('http')) {
  history.replaceState(null, '', '/');
  
  // Show landing iframe
  var landing = document.getElementById('landing');
  if (landing) landing.style.display = '';
  
  fetch('/ready', { method: 'POST' }).catch(function() {});
}

// Listen for messages from animation iframe
window.addEventListener('message', function(e) {
  if (e.data === 'animation-ended') endMovie();
});

// Keyboard: Escape clears queue
document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape' && currentView === 'home' && pending.length) {
    pending.length = 0;
    renderQueue();
  }
});
