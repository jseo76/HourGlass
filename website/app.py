"""Single-user loopback WordWorth and PadLock workspace."""
import base64
import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from html import escape
import io
import json
from pathlib import Path
import re
import secrets
import sys
import webbrowser
import threading
import subprocess
import os
from werkzeug.serving import WSGIRequestHandler

import pymupdf as pdf
from flask import Flask, abort, jsonify, request, send_file
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

HERE = Path(__file__).resolve().parent
sys.path.extend(str(HERE.parent / name) for name in ('wordworth', 'padlock'))
import engine
from wordworth import highlight, PACE, BRIEF_KINDS
from padlock import flags
from report import page_html
from license_manager import validate as validate_license, consume as consume_license

app = Flask(__name__, static_folder=None)
app.config.update(MAX_CONTENT_LENGTH=200 * 1024**2, MAX_FORM_MEMORY_SIZE=5000000)
KEY = secrets.token_urlsafe(32)
LETTERS = re.compile(r"[A-Za-z][A-Za-z'’]*")
CASH = r'\$([\d,]+\.\d\d)'
DAY = r'(\d{1,2}/\d{1,2}/\d{4})'
ROW = re.compile(r'^(Service|Expense)\s+(\S+)\s+' + DAY + r'\s*(.*?)\s+([\d.]+)\s+' + CASH + r'\s+' + CASH + '$', re.I)
SAMPLE_ROW = re.compile('^' + DAY + r'\s+(\w+)\s+(.+?)\s+([\d.]+)\s+' + CASH + r'\s+' + CASH + '$')


def amount(value):
    n = Decimal(str(value).replace(',', '').replace('$', ''))
    if not n.is_finite() or not 0 <= n <= 100000000:
        raise ValueError('Use nonnegative amounts up to 100 million.')
    return n.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)


def usd(n):
    return f'${n:,.2f}'


def ratio(b, w):
    return usd(b / w) if w else 'N/A'


def read_pdf(data):
    try:
        doc = pdf.open(stream=data, filetype='pdf')
        if doc.needs_pass or not doc.is_pdf or not len(doc):
            raise ValueError
        return doc
    except (RuntimeError, ValueError, pdf.FileDataError) as exc:
        raise ValueError('Use a readable, unlocked PDF.') from exc


def parse_bill(data, name):
    if name.lower().endswith('.csv'):
        rows = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        if not rows or not {'date', 'tk', 'desc', 'hours', 'rate', 'amount'} <= rows[0].keys():
            raise ValueError('CSV columns: date,tk,desc,hours,rate,amount (optional: invoice,role,kind).')
        for row in rows:
            row['invoice'] = (row.get('invoice') or '').strip() or name
            for field in ('amount', 'rate', 'hours'):
                row[field] = (row[field] or '').replace(',', '').replace('$', '').strip()
        return rows
    rows = []
    with read_pdf(data) as doc:
        billable = True
        for page in doc:
            last = None
            for line in page.get_text(sort=True).splitlines():
                s = line.strip()
                if re.match(r'non[- ]billable|detailed statement|payment history', s, re.I):
                    billable = False
                elif re.fullmatch(r'(?:INVOICE|Time entries|Billable entries)', s, re.I):
                    billable = True
                if not billable:
                    continue
                m = ROW.match(s)
                sample = SAMPLE_ROW.match(s)
                if m or sample:
                    if m:
                        kind, tk, dt, desc, hours, rate, total = m.groups()
                    else:
                        dt, tk, desc, hours, rate, total = sample.groups()
                        kind = 'Service'
                    last = dict(date=datetime.strptime(dt, '%m/%d/%Y').date().isoformat(), tk=tk,
                                desc=desc, hours=hours, rate=rate.replace(',', ''), amount=total.replace(',', ''),
                                kind='expense' if kind.lower() == 'expense' else 'time', invoice=name)
                    rows.append(last)
                elif last and s and line.startswith('         ') and '$' not in s and not s.startswith('Page '):
                    last['desc'] += ' ' + s
                else:
                    last = None
    return rows


def sample():
    with pdf.open() as doc:
        p = doc.new_page(width=612, height=792)
        p.insert_text((110, 95), 'SUPERIOR COURT   /   SAMPLE MATTER', fontsize=15)
        p.draw_line((110, 120), (500, 120))
        p.insert_textbox((110, 158, 490, 660), 'Motion to extend time\n\nThe parties request additional time to review the records.\n\nThe parties request additional time to review the records.\n\nThe parties propose filing on June 12, 2026.\n\nDated: June 1, 2026', fontsize=14, fontname='tiro')
        return doc.tobytes()


def table(headers, rows):
    return '<table><tr>' + ''.join(f'<th>{h}</th>' for h in headers.split('|')) + '</tr>' + ''.join(
        '<tr>' + ''.join(f'<td>{escape(str(cell))}</td>' for cell in row) + '</tr>' for row in rows) + '</table>'


def prepare(files, existing=None, modes=None):
    papers, bills, notes = [], list(existing or []), []
    for index, upload in enumerate(files):
        name, data = upload.filename, upload.read()
        if not name.lower().endswith(('.pdf', '.csv')):
            raise ValueError('Choose searchable PDFs or invoice CSVs.')
        csv_file = name.lower().endswith('.csv')
        text = ''
        if not csv_file:
            with read_pdf(data) as doc:
                text = '\n'.join(page.get_text(sort=True) for page in doc)
        invoice = csv_file or ROW.search(text.strip()) or re.search(
            r'(?im)^\s*(?:service|expense)\s+\S+\s+\d+/\d+/\d{4}|\b(?:quantity|hours)\s+rate\s+(?:total|amount)\b|^\s*invoice\s*(?:#|no\.|number|$)', text)
        mode = modes[index] if modes else ('paper' if existing is not None else 'auto')
        papers_only = mode == 'paper'
        if papers_only and csv_file:
            raise ValueError('WordWorth needs searchable PDFs. Use Upload invoices for CSVs.')
        if not papers_only and (mode == 'invoice' or invoice or re.search(r'(?i)\b(?:bill|invoice)s?(?=[\s_.#-]|\d)|(?:^|_)bill_\d+',name)):
            rows = parse_bill(data,name)
            if not rows:
                raise ValueError(f'Could not read charges in {name}. Try an itemized invoice CSV instead.')
            for row in rows:
                row['batch'] = index
            bills.extend(rows)
            continue
        title = Path(name).stem.strip() or f'Paper {len(papers)+1}'
        day = ''
        dated_lines = '\n'.join(re.findall(r'(?im)^.*?\b(?:filed|dated|sent|signed|date)\b[^\n]*', text))
        for source in (title, dated_lines, text):
            for match in re.finditer(r'\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4}|[A-Za-z]{3,9} \d{1,2},? \d{4})\b', source.replace('_',' ')):
                for fmt in ('%Y-%m-%d','%m-%d-%Y','%B %d %Y','%b %d %Y'):
                    try:
                        day = datetime.strptime(match.group().replace('/','-').replace(',',''),fmt).date().isoformat()
                        break
                    except ValueError:
                        continue
                if day:
                    break
            if day:
                break
        if not day:
            notes.append(f'{name}: date unknown.')
        kind = next((k for k in ('email','letter','memo','form','order','report') if re.search(r'\b'+k+r'\b',title.lower().replace('_',' '))), 'pleading')
        if re.search(r'(?im)^\s*from:',text) and re.search(r'(?im)^\s*to:',text):
            kind = 'email'
        number = f'{len(papers)+1:03}'
        papers.append(dict(index=index, title=title, date=day, kind=kind, number=number, group=number))
    def terms(s):
        return set(re.findall(r'[a-z]{4,}',s.lower())) - {'draft','prepare','review','with','from','this','that','file','final','revise'}
    linked = 0
    for row in bills:
        row['doc'] = ''
        if row.get('allowed') or row.get('reason') or row.get('kind')=='expense' or not re.search(r'\b(draft\w*|revis\w*|prepar\w*|writ\w*|finaliz\w*)\b',row['desc'],re.I):
            continue
        candidates = []
        for d in papers:
            if d['date'] and row['date'] and not 0 <= (date.fromisoformat(d['date'])-date.fromisoformat(row['date'])).days <= 14:
                continue
            score = len(terms(row['desc']) & terms(d['title']))
            if score >= 2:
                candidates.append((score,d['group']))
        candidates.sort(reverse=True)
        if candidates and (len(candidates)==1 or candidates[0][0]>candidates[1][0]):
            row['doc'] = candidates[0][1]
            linked += 1
    if bills:
        notes.append(f'{linked} of {len(bills)} charges tentatively linked to writing. Check invoice totals and group links. Payments and trust not supplied.')
    if any(not d['date'] for d in papers):
        notes.append('Undated papers follow dated ones in upload order. This can change reuse counts.')
    return dict(papers=papers, bills=bills, notes=notes)


def audit(state, files):
    import hashlib
    docs, entries = state['docs'], state['entries']
    if not (docs or entries) or len(docs) != len(files):
        raise ValueError('Choose papers or invoices to scan.')
    # Limit: max 50 PDFs per audit, 200MB total
    if len(files) > 50:
        raise ValueError('Maximum 50 documents per case. Split into batches.')
    if sum(len(f) for f in files) > 200 * 1024**2:
        raise ValueError('Total upload exceeds 200 MB. Reduce file sizes.')
    # Compute input hash for chain of custody
    file_hashes = {str(i): hashlib.sha256(f).hexdigest()[:16] for i, f in enumerate(files)}
    if not docs:
        entries.sort(key=lambda r: r['date'])
    groups = {}
    for i, d in enumerate(docs):
        d['id'] = d.get('number', f'{i+1:03}')
        d['source_index'] = i
        d['title'] = d.get('title', '').strip() or f"Paper {d['id']}"
        d['group'] = d.get('group', '').strip() or d['id']
        # Apply court format preset if specified
        if d.get('format_id'):
            d['format_id'] = d['format_id']
        if not d.get('date'):
            d['date'] = '9999-12-31'
        date.fromisoformat(d['date'])
        if d['kind'] != 'record':
            groups.setdefault(d['group'].strip() or d['id'], []).append(d)
        with read_pdf(files[i]) as src:
            d['excluded_pages'] = set()
            for part in filter(None, d.get('exclude', '').replace(' ', '').split(',')):
                first, _, last = part.partition('-')
                if not first.isdigit() or not (last or first).isdigit() or not 1 <= int(first) <= int(last or first) <= len(src):
                    raise ValueError(f'Invalid excluded page range on PDF {i+1}.')
                d['excluded_pages'].update(range(int(first), int(last or first)+1))
            if not any(p.get_text().strip() for p in src):
                raise ValueError(f'PDF {i+1} has no searchable text. Run OCR first.')
            if any(not p.get_text().strip() and p.get_images() for p in src):
                raise ValueError(f'PDF {i+1} contains image-only pages. Run OCR first.')
    if docs and not groups:
        raise ValueError('Include at least one non-reference document.')
    words = engine.run(docs, lambda d: files[d['source_index']], token_pattern=LETTERS)
    people, priced, lines = {}, [], {k: [] for k in groups}
    lead = state['lead'].strip()
    for i, r in enumerate(entries, 1):
        date.fromisoformat(r['date'])
        tk = r['tk'].strip()
        cost = amount(r['amount'])
        hours = amount(r['hours'] or 0)
        rate = amount(r['rate'] or 0)
        if not r['desc'].strip() or (r['kind'] == 'time' and (not tk or not hours or not rate)):
            raise ValueError(f'Check description, timekeeper, hours and rate on line {i}.')
        if r['kind'] == 'time':
            person = people.setdefault(tk, dict(role=r['role'], rate=float(rate), start=r['date']))
            if r['date'] < person['start']:
                person.update(start=r['date'], rate=float(rate))
        r.update(entry_id=str(i), firm='local', amount=float(cost), hours=float(hours), rate=float(rate))
        if r['doc']:
            if r['doc'] not in groups:
                raise ValueError(f'Line {i}: unknown group. Enter a document group or leave it blank for PadLock.')
            priced.append(str(i))
            lines[r['doc']].append(r)
    if not lead and people:
        lead = next(iter(people))
    if people and lead not in people:
        raise ValueError('Lead initials must match a timekeeper.')
    # Invoice exports often use all caps; preserve the original wording in both exhibits.
    normalized = [dict(r, desc=r['desc'].capitalize() if r['desc'].isupper() else r['desc']) for r in entries]
    review = flags('local', dict(lead=lead, people=people), normalized, {}, {'local': {'priced_entries': priced}})
    for r, original in zip(review, entries):
        r['desc'] = original['desc']
        if r.get('allowed', '') != '' or r.get('reason', '').strip():
            if r['doc'] or not r.get('reason', '').strip() or r.get('allowed', '') == '' or amount(r['allowed']) > amount(r['amount']):
                raise ValueError(f"Line {r['entry_id']}: overrides need a reason, no group and an allowance within the charge.")
            r.update(cat='Manual review', proof=r['reason'], allow=float(amount(r['allowed'])))
        if r['cat'] or r['kind'] != 'time':
            continue
        text = r['desc'].lower()
        if re.search(r'\b(withdrawal|withdraw|delinquency|billing|invoice|substitution of counsel)\b', text):
            r.update(cat='Possible firm administration', proof='Engagement terms and client benefit.')
        elif re.search(r'\b(calls?|phone|telephone)\b', text) and not re.search(r'\d+\s*(min|sec)', text):
            r.update(cat='Call duration to verify', proof='Call log and notes.')
        elif re.search(r'\b(e-?mails?|correspondence)\b', text) and (r['hours'] <= .1 or r['hours'] >= 1):
            r.update(cat='Correspondence time to verify', proof='Messages, timestamps and billing increment terms.')
        elif re.search(r'\b(travel|oral argument|hearing)\b', text):
            r.update(cat='Event time to verify', proof='Minute entry, attendance records and travel terms.')
        elif re.search(r'\b(review|read|receipt)\b', text):
            r.update(cat='Review time to verify', proof='Document, page count and purpose of review.')
        elif re.search(r'\b(draft|revise|prepare|drafting)\b', text):
            r.update(cat='Unlinked writing', proof='Check whether this line belongs to an Exhibit A group.')
    other = [r for r in review if r['cat'] != 'drafting']
    rate = amount(state['rate'])
    if not rate:
        raise ValueError('Set a positive comparison rate.')
    totals, months, covers = [], {}, {}
    low = high = writing = count = 0
    for key, items in groups.items():
        billed = sum(amount(r['amount']) for r in lines[key])
        n = sum(words[d['id']]['wrote'] for d in items)
        lo = hi = Decimal(0)
        for d in items:
            slow, fast = PACE['brief' if d['kind'] in BRIEF_KINDS else 'routine']
            w = words[d['id']]['wrote']
            lo += w * rate / fast
            hi += w * rate / slow
        count += n
        writing += billed
        if lines[key]:
            low += amount(lo)
            high += amount(hi)
            month = min(d['date'] for d in items)[:7]
            if month == '9999-12':
                month = 'Unknown'
            bucket = months.setdefault(month, [0, 0])
            bucket[0] += n
            bucket[1] += billed
        row = [key, ', '.join(d['id'] for d in items), n, usd(billed) if lines[key] else 'Unlinked', ratio(billed, n) if lines[key] else 'N/A', usd(amount(lo))+' – '+usd(amount(hi))]
        totals.append(row)
        covers[key] = table('Group|Documents|Original|Billed|Per word|Pace estimate', [row]) + table('Line|Invoice|Date|By|Hours|Description|Charge', [(r['entry_id'],r['invoice'],r['date'],r['tk'],r['hours'],r['desc'],usd(r['amount'])) for r in lines[key]])
    billed = writing + sum(amount(r['amount']) for r in other)
    allowed = sum(min(amount(r['amount']), amount(r['allow'])) for r in other)
    paid, deposit, applied, refund = (amount(state[k] or 0) for k in ('paid','deposit','applied','refund'))
    if applied + refund > deposit:
        raise ValueError('Trust applied plus refunded exceeds the deposit.')
    net = paid + deposit - refund
    flagged = [r for r in other if r['cat']]
    heading = '<div class="kick">HourGlass · '+escape(state['title'])+' · '+escape(state['firm'])+'</div>'
    heading += '<div class="warn"><b>ESTIMATE ONLY — NOT A FINDING OF WRONGDOING.</b> These word counts, cost estimates, and flagged charges are reproducible calculations based on documented rules in the HourGlass engine. They are not legal advice. Verify every figure against original records. The preparer and software provider are not liable for conclusions drawn from these estimates. No uploaded documents are retained after processing.</div>'
    # Add input file hashes for chain of custody
    if file_hashes:
        hash_list = ', '.join(f'{k}={v}' for k, v in sorted(file_hashes.items()))
        heading += f'<p class="note" style="font-size:7pt;color:#888">Input file hashes (SHA-256): {hash_list}</p>'
    if state.get('automatic'):
        heading += '<b>Automatic draft · verify dates, types and billing links. Payments and trust not entered.</b>'
    for d in docs:
        if d['date'] == '9999-12-31':
            d['date'] = 'Undated'
    a = heading + '<h1>Exhibit A · WordWorth</h1>' + f'<p>{count:,} original words · {usd(writing)} linked · pace estimate for linked groups {usd(low)} – {usd(high)}</p>'
    a += '<p>Letter runs only. Yellow marks text remaining after layout, quote, citation and eight-word reuse checks. Not proof of authorship. Same-day order follows upload order. References enter the comparison only.</p>'
    a += f'<p>Model: {usd(rate)}/hour · 270 words/hour for pleadings and memos; 540–1,080 otherwise. Groups counted once, in earliest document month. Unlinked items excluded from financial totals.</p>'
    a += table('Group|Documents|Original|Billed|Per word|Pace estimate', totals)
    a += table('Month|Original|Billed|Per word', [(m,n,usd(b),ratio(b,n)) for m,(n,b) in sorted(months.items())])
    a += table('ID|Date|Source|Type|Excluded pages', [(d['id'],d['date'],d['title'],d['kind'],d.get('exclude','')) for d in docs])
    b = heading + '<h1>Exhibit B · PadLock</h1>' + f'<p>{len(entries)} entries · {len(priced)} assigned to A · {len(flagged)} flagged for review. Estimates, not findings of wrongdoing. Check billing terms, original invoices and source records.</p>'
    invoices = {}
    for r in sorted(entries, key=lambda item: item['date']):
        key = (r.get('batch'), r['invoice'].strip())
        invoices.setdefault(key, []).append(r)
    b += table('Invoice|First service|Last service|Lines|Billed', [(name or 'Unassigned',rs[0]['date'],rs[-1]['date'],len(rs),usd(sum(amount(r['amount']) for r in rs))) for (_,name),rs in invoices.items()])
    b += table('Charges|USD', [('Total entered',usd(billed)),('Exhibit A charges',usd(writing)),('Remaining billed',usd(billed-writing)),('Remaining modeled allowance',usd(allowed))])
    if any(state.get(k) for k in ('paid','deposit','applied','refund')):
        b += table('Reconciliation|USD', [(label,usd(v)) for label,v in [('Direct payments',paid),('Trust deposits',deposit),('Applied from trust (not counted twice)',applied),('Refunds',refund),('Trust remaining',deposit-applied-refund),('Net funds provided',net),('Billed less payments and applied trust',billed-paid-applied)]])
        b += f'<p>Combined model: {usd(low+allowed)} – {usd(high+allowed)}. Net funds minus model (including remaining trust): {usd(net-high-allowed)} to {usd(net-low-allowed)}. Negative means shortfall.</p>'
    else:
        b += '<p>Payments and trust not supplied. Balance and overpayment not calculated.</p>'
    b += '<p>Rate checks use first observed rate per timekeeper. Unflagged entries retained at face value. Drafting entries appear only in A.</p>'
    b += table('Category|Lines|Billed|Modeled', [(cat,len(rs),usd(sum(amount(r['amount']) for r in rs)),usd(sum(min(amount(r['amount']),amount(r['allow'])) for r in rs))) for cat in sorted({r['cat'] for r in flagged}) for rs in [[r for r in flagged if r['cat']==cat]]])
    b += table('Line|Invoice / date / by|Task|Review flag / record to request|Billed|Modeled', [(r['entry_id'],f"{r['invoice']} · {r['date']} · {r['tk']}",r['desc'],(r['cat'] or '—')+' · '+r['proof'],usd(r['amount']),usd(min(r['amount'],r['allow']))) for r in other])
    with sync_playwright() as pw, pdf.open() as A:
        browser = pw.chromium.launch()
        pg = browser.new_page(java_script_enabled=False, offline=True)
        def render(body):
            pg.set_content(page_html('<style>td,th{overflow-wrap:anywhere}tr{break-inside:avoid}td:first-child{white-space:normal}.warn{border:1pt solid #b00020;background:#fff5f5;padding:6pt 8pt;font-size:8pt;color:#b00020;margin:8pt 0;border-radius:3pt}</style>'+body))
            return pg.pdf(prefer_css_page_size=True, print_background=True)
        def append(body):
            with read_pdf(render(body)) as part:
                A.insert_pdf(part)
        if not docs:
            return dict(B=base64.b64encode(render(b)).decode(), billed=float(billed), flagged=len(flagged),
                        flags=[r['cat'] for r in review], low=float(allowed))
        append(a)
        pages = []
        for d in sorted(docs,key=lambda x:(x['date'],x['id'])):
            if d['kind']=='record':
                continue
            w = words[d['id']]
            key = d['group'].strip() or d['id']
            append(heading + f"<h2>{d['id']} · {escape(d['title'])}</h2><p>{d['date']} · {w['wrote']} original words. Group totals below are shared, not additive.</p>" + covers[key] + table('Class|Words', sorted(w['counts'].items())) + table('Source page|Original words', [(int(k)+1,v) for k,v in w['per_page'].items()]))
            with read_pdf(files[d['source_index']]) as src:
                start = len(A)
                A.insert_pdf(src, links=False)
                for j in range(len(src)):
                    page = A[start+j]
                    highlight(page,w['rects'][str(j)])
                    pages.append(dict(source=d['source_index'], page=j, total=len(src), exhibit=start+j+1,
                                      words=w['per_page'][str(j)], rects=w['rects'][str(j)]))
        result = dict(words=count, billed=float(billed), linked=float(writing), flagged=len(flagged), low=float(low+allowed), high=float(high+allowed), totals=totals,
                      A=A.tobytes(garbage=3,deflate=True), B=render(b), pages=pages)
        browser.close()
        for k in ('A','B'):
            result[k] = base64.b64encode(result[k]).decode()
        return result


@app.after_request
def private(response):
    response.headers.update({
        'Cache-Control': 'no-store, no-cache, must-revalidate',
        'X-Frame-Options': 'SAMEORIGIN',
        'X-Content-Type-Options': 'nosniff',
        'Referrer-Policy': 'no-referrer',
        'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
        'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'",
    })
    if request.endpoint == 'design':
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Content-Security-Policy'] = ("default-src 'none'; "
            "script-src 'unsafe-inline' 'unsafe-eval' blob:; style-src 'unsafe-inline'; "
            "font-src blob: data:; img-src blob: data:; frame-ancestors 'self'; base-uri 'none'")
    return response


@app.get('/design/<name>')
def design(name):
    if name == 'landing':
        return send_file(HERE / 'login.html')
    if name not in ('animation',):
        abort(404)
    return send_file(HERE / (name + '.html'))


@app.before_request
def local():
    if request.path.startswith('/design/'):
        return  # landing and animation pages are public
    # In production (not localhost), accept key from cookie or query param without host check
    is_local = request.host.split(':')[0] == '127.0.0.1'
    if not is_local:
        # Production: key must be in query or cookie, but host can be anything
        if request.args.get('key', request.cookies.get('hourglass_key')) == KEY:
            return
        abort(403)
    if request.args.get('key', request.cookies.get('local_' + request.environ['SERVER_PORT'])) != KEY:
        abort(403)
    if request.method == 'POST' and request.headers.get('Origin') != request.host_url.rstrip('/'):
        abort(403)


@app.get('/')
def index():
    response = send_file(HERE/'index.html')
    response.set_cookie('local_' + request.environ['SERVER_PORT'], KEY, httponly=True, samesite='Strict')
    response.set_cookie('hourglass_key', KEY, httponly=True, samesite='Strict', secure=True)
    return response

@app.get('/scanner.js')
def script():
    return send_file(HERE/'scanner.js')

@app.get('/terms')
def terms():
    return send_file(HERE / 'terms.html')

@app.get('/privacy')
def privacy_page():
    return send_file(HERE / 'privacy.html')

@app.get('/marketing')
def marketing():
    return send_file(HERE / 'marketing.html')

@app.get('/handbook')
def handbook():
    return send_file(HERE / 'HourGlass Developer Handoff Handbook.pdf')


@app.get('/court-formats')
def court_formats():
    """Return the list of court/document format presets for the dropdown."""
    from court_formats import dropdown_options
    return jsonify(dropdown_options())

@app.get('/license')
def check_license():
    """Validate a license key without consuming credits."""
    key = request.args.get('license_key', '') or request.cookies.get('hourglass_key', '')
    valid, info = validate_license(key)
    return jsonify({'valid': valid, **info})


@app.post('/<action>')
def process(action):
    files = request.files.getlist('files')
    try:
        if action == 'preview':
            meta = json.loads(request.form['state'])
            with read_pdf(files[0].read()) as doc:
                page = doc[meta['page']]
                highlight(page, meta['rects'])
                scale = min(2, 1400 / max(page.rect.width, page.rect.height))
                return page.get_pixmap(matrix=pdf.Matrix(scale, scale)).tobytes(), {'Content-Type':'image/png'}
        if action == 'papers':
            return jsonify(prepare(files, json.loads(request.form['state'])))
        if action == 'prepare':
            options = json.loads(request.form.get('state', '{}'))
            modes = options.get('modes', ['auto'] * len(files))
            if len(modes) != len(files):
                raise ValueError('Reselect your files.')
            return jsonify(prepare(files, options.get('existing'), modes))
        if action == 'import':
            return jsonify([parse_bill(f.read(),f.filename) for f in files])
        if action == 'audit':
            # License check — one case per audit
            license_key = request.args.get('license_key') or request.cookies.get('hourglass_key', '')
            valid, info = validate_license(license_key)
            if not valid:
                return jsonify(error=info.get('error', 'License required')), 402
            # Run audit
            state = json.loads(request.form['state'])
            result = audit(state, [f.read() for f in files])
            # If this was a free trial/demo (no license key), don't consume
            if license_key:
                matter = state.get('title', 'Untitled')
                consume_license(license_key, f"{matter}:{datetime.now().isoformat()}")
                result['_license'] = {'remaining': max(0, info.get('remaining', 0) - 1), 'email': info.get('email', '')}
            return jsonify(result)
        if action == 'license':
            # Check license validity without consuming
            license_key = request.args.get('key') or request.cookies.get('hourglass_key', '')
            valid, info = validate_license(license_key)
            return jsonify({'valid': valid, **info})
    except (ValueError, InvalidOperation, KeyError, TypeError) as err:
        return jsonify(error=str(err) or 'Check the dates, amounts and PDFs.'), 400
    abort(404)


ready = threading.Event()


@app.post('/ready')
def browser_ready():
    ready.set()
    return '', 204


class LocalHandler(WSGIRequestHandler):
    def log_request(self, code='-', size='-'):
        # Keep the private launch URL out of console request logs.
        self.log('info', '%s %s %s', self.command, self.path.split('?')[0], code)


if __name__ == '__main__':
    server = make_server('127.0.0.1', 0, app, request_handler=LocalHandler)
    url = f'http://127.0.0.1:{server.server_port}/?key={KEY}'
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    print('Opening HourGlass. Leave this window open.\nPrivate launch address (do not share):', url, flush=True)
    edge = Path(os.environ.get('ProgramFiles(x86)', '')) / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
    try:
        if edge.is_file():
            subprocess.Popen([str(edge), '--new-window', url])
        else:
            webbrowser.open_new(url)
    except OSError:
        print('Browser could not start. Copy the full private address above into your browser.', flush=True)
    if ready.wait(15):
        print('HourGlass upload screen ready. Look for the WordWorth window.', flush=True)
    else:
        print('Upload screen not confirmed. Paste the full private address above into Edge or Chrome.', flush=True)
    try:
        worker.join()
    except KeyboardInterrupt:
        server.shutdown()
        server.server_close()
