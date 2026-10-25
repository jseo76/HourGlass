"""Build monthly invoices for the three fictional firms from invoice_data.py:
PDFs (Clio-style), one CSV of every entry, the entry-to-document map, and a JSON ledger with payments and trust."""
import csv, html, json, os, sys
from collections import defaultdict
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
import pymupdf
from playwright.sync_api import sync_playwright
from facts import FIRMS, SAMPLE, CASE_NO
import invoice_data as D
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "out", "tmp")
os.makedirs(TMP, exist_ok=True)

OUT = os.path.join(HERE, "out/invoices")
os.makedirs(OUT, exist_ok=True)
e = html.escape
money = lambda x: f"${x:,.2f}"
START_NO = {"CV": 20417, "LF": 3102, "RP": 88140}
FINAL = {"CV": "2026-03-13", "LF": "2025-09-26", "RP": "2026-03-13"}


WORDS = json.load(open(os.path.join(HERE, "out/words.json"))) if os.path.exists(os.path.join(HERE, "out/words.json")) else {}
KINDS = {d["id"]: d["kind"] for d in json.load(open(os.path.join(HERE, "out/docs.json")))} if os.path.exists(os.path.join(HERE, "out/docs.json")) else {}


def calls(firm):
    """Generated client calls (deterministic)."""
    import random
    R = random.Random(sum(map(ord, firm)) + 7)
    out = []
    for f, tk, a, b, per_week in D.CALLS:
        if f != firm:
            continue
        d0, d1 = date.fromisoformat(a), date.fromisoformat(b)
        days = [date.fromordinal(o) for o in range(d0.toordinal(), d1.toordinal() + 1) if date.fromordinal(o).weekday() < 5]
        pick = sorted(R.sample(days, min(len(days), round(len(days) / 5 * per_week))))
        for d in pick:
            desc = R.choice(D.CALL_DESC[FIRMS[firm]["side"]])
            out.append(f"{d.isoformat()}|{tk}|{R.choice([0.8, 0.9, 1.0, 1.0, 1.1, 1.2, 1.3])}|{desc}|")
    return "\n".join(out)


def ramp(firm, dt):
    for until, m in D.RAMP[firm]:
        if dt < until:
            return m


def calibrate(firm, rows):
    """Set the time on each paper from its original words: typical pace for the first months, then the firm's ramp."""
    if not WORDS:
        return
    by = defaultdict(list)
    for r in rows:
        if r["kind"] == "time" and r["doc"]:
            by[r["doc"]].append(r)
    for did, ents in by.items():
        words = WORDS[did]["wrote"]
        pace = D.PACE.get(KINDS.get(did), 600)
        target = max(0.2, words / pace * ramp(firm, min(r["date"] for r in ents)))
        orig = sum(r["hours"] for r in ents)
        for r in ents:
            r["hours"] = max(0.1, round(target * r["hours"] / orig, 1))
            r["amount"] = round(r["hours"] * r["rate"], 2)


def parse(firm, text):
    text = text + "\n" + calls(firm)
    rows = []
    for ln in text.strip().splitlines():
        if not ln.strip():
            continue
        dt, tk, x, desc, ref = ln.split("|")
        if tk == "EXP":
            amt, mk = float(x), float(ref or 0)
            billed = round(amt * (1 + mk / 100), 2)
            if mk:
                desc = f"{desc} (includes {mk:g}% administrative charge)"
            rows.append(dict(firm=firm, date=dt, tk="", name="", role="Expense", hours="", rate="", amount=billed, desc=desc, doc="", kind="expense"))
        else:
            name, role, rate = FIRMS[firm]["people"][tk]
            if dt >= "2026-01-01" and tk in D.RATES_2026:
                rate = D.RATES_2026[tk]
            h = float(x)
            rows.append(dict(firm=firm, date=dt, tk=tk, name=name, role=role, hours=h, rate=rate, amount=round(h * rate, 2),
                             desc=desc, doc=ref, kind="time"))
    rows.sort(key=lambda r: (r["date"], r["kind"] != "time"))
    calibrate(firm, rows)
    return rows


def month_end(dt):
    y, m = int(dt[:4]), int(dt[5:7])
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return (date.fromordinal(nxt.toordinal() - 1)).isoformat()


def build(firm):
    rows = [r for r in parse(firm, getattr(D, firm)) if r]
    groups = defaultdict(list)
    for r in rows:
        inv_date = month_end(r["date"])
        if inv_date > FINAL[firm] or r["date"][:7] == FINAL[firm][:7]:
            inv_date = FINAL[firm]
        groups[inv_date].append(r)
    invs = []
    for k, d in enumerate(sorted(groups)):
        no = START_NO[firm] + k
        items = groups[d]
        for j, r in enumerate(items):
            r["invoice"] = no
            r["entry_id"] = f"{firm}-{no}-{j + 1:03d}"
        invs.append(dict(firm=firm, no=no, date=d, items=items, charges=round(sum(r["amount"] for r in items), 2)))
    # payments and trust
    pays = sorted(D.PAY[firm])
    trust, outstanding, credited, missing = 0.0, 0.0, [], []
    pi = 0
    for inv in invs:
        inv["prev"] = round(outstanding, 2)
        inv["received"] = []
        while pi < len(pays) and pays[pi][0] <= inv["date"]:
            dt, kind, amt, note = pays[pi]; pi += 1
            if kind == "trust_in":
                trust += amt; inv["received"].append((dt, f"Deposit to trust: {note}", amt, "trust"))
            elif kind == "paid_all":
                inv["received"].append((dt, note, outstanding, "pay")); outstanding = 0.0
            elif kind == "paid":
                inv["received"].append((dt, note, amt, "pay")); outstanding -= amt
            elif kind == "evergreen":
                inv["received"].append((dt, note, outstanding, "trustpay")); outstanding = 0.0
            elif kind == "missing":
                missing.append((dt, amt, note))          # client paid, the firm never recorded it
        if firm == "RP":                                  # evergreen: each statement paid from trust when issued
            pass
        if inv["date"] == FINAL[firm] and firm in ("CV", "LF"):
            applied = min(trust, outstanding + inv["charges"])
            inv["received"].append((inv["date"], "Retainer applied from trust to final statement", applied, "trustapply"))
            outstanding -= applied; trust -= applied
        outstanding += inv["charges"]
        inv["balance"] = round(outstanding, 2)
        inv["trust"] = round(trust, 2)
    refund = 0.0
    while pi < len(pays):                                 # payments after the last statement
        dt, kind, amt, note = pays[pi]; pi += 1
        if kind in ("paid_all", "evergreen"):
            credited.append((dt, note, outstanding)); outstanding = 0.0
        elif kind == "close":
            credited.append((dt, "Final statement paid from trust", outstanding))
            refund = round(trust - outstanding, 2); credited.append((dt, "Remaining trust balance refunded to client", refund))
            outstanding = 0.0; trust = 0.0
    return rows, invs, missing, round(outstanding, 2), credited, round(trust, 2), refund


CSS = """@page{size:Letter;margin:64pt 48pt 56pt 48pt} body{font-family:'Liberation Sans',Arial,sans-serif;font-size:8.6pt;color:#111}
.hd{display:flex;justify-content:space-between;border-bottom:2pt solid #1d3557;padding-bottom:8pt;margin-bottom:10pt}
.fn{font-size:15pt;font-weight:bold;color:#1d3557;letter-spacing:.05em} .inv{font-size:18pt;font-weight:bold;text-align:right}
.meta{display:flex;justify-content:space-between;margin-bottom:10pt} .meta div p{margin:0 0 2pt}
table{border-collapse:collapse;width:100%;margin:6pt 0 10pt} th{background:#1d3557;color:#fff;text-align:left;padding:3pt 4pt;font-size:8pt}
td{padding:3pt 4pt;border-bottom:.5pt solid #ccc;vertical-align:top} td.r,th.r{text-align:right;white-space:nowrap}
tr.t td{font-weight:bold;border-top:1pt solid #000;border-bottom:0} h3{font-size:10pt;margin:10pt 0 2pt;color:#1d3557}
.box{border:1pt solid #1d3557;padding:6pt 8pt;margin-top:6pt} .box p{margin:0 0 2pt;display:flex;justify-content:space-between}
.due{font-size:11pt;font-weight:bold}"""


def inv_html(firm, inv, invs):
    f = FIRMS[firm]
    t = [r for r in inv["items"] if r["kind"] == "time"]
    x = [r for r in inv["items"] if r["kind"] == "expense"]
    rows = "".join(f"<tr><td>{r['date'][5:7]}/{r['date'][8:]}/{r['date'][:4]}</td><td>{r['tk']}</td><td>{e(r['desc'])}</td>"
                   f"<td class='r'>{r['hours']:.2f}</td><td class='r'>{money(r['rate'])}</td><td class='r'>{money(r['amount'])}</td></tr>" for r in t)
    tsum = sum(r["amount"] for r in t); hsum = sum(r["hours"] for r in t)
    h = (f"<div class='hd'><div><div class='fn'>{e(f['name'])}</div>{e(f['addr'])}<br>{f['phone']}</div>"
         f"<div class='inv'>INVOICE<br><span style='font-size:10pt'>No. {inv['no']}</span></div></div>"
         f"<div class='meta'><div><p><b>Bill to:</b> {e(f['client'])}</p><p><b>Matter:</b> In re Marriage of Hale, Case No. {CASE_NO}</p></div>"
         f"<div><p><b>Invoice date:</b> {inv['date'][5:7]}/{inv['date'][8:]}/{inv['date'][:4]}</p><p><b>Due:</b> upon receipt</p></div></div>"
         f"<h3>Time entries</h3><table><tr><th>Date</th><th>By</th><th>Description</th><th class='r'>Hours</th><th class='r'>Rate</th><th class='r'>Amount</th></tr>{rows}"
         f"<tr class='t'><td colspan=3>Total professional services</td><td class='r'>{hsum:.2f}</td><td></td><td class='r'>{money(tsum)}</td></tr></table>")
    if x:
        h += ("<h3>Expenses</h3><table><tr><th>Date</th><th>Description</th><th class='r'>Amount</th></tr>" +
              "".join(f"<tr><td>{r['date'][5:7]}/{r['date'][8:]}/{r['date'][:4]}</td><td>{e(r['desc'])}</td><td class='r'>{money(r['amount'])}</td></tr>" for r in x) +
              f"<tr class='t'><td colspan=2>Total expenses</td><td class='r'>{money(sum(r['amount'] for r in x))}</td></tr></table>")
    by = defaultdict(lambda: [0, 0, 0])
    for r in t:
        by[r["tk"]][0] += r["hours"]; by[r["tk"]][1] = r["rate"]; by[r["tk"]][2] += r["amount"]
    h += ("<h3>Timekeeper summary</h3><table><tr><th>Timekeeper</th><th>Title</th><th class='r'>Hours</th><th class='r'>Rate</th><th class='r'>Amount</th></tr>" +
          "".join(f"<tr><td>{f['people'][k][0]} ({k})</td><td>{f['people'][k][1]}</td><td class='r'>{v[0]:.2f}</td><td class='r'>{money(v[1])}</td><td class='r'>{money(v[2])}</td></tr>" for k, v in by.items()) + "</table>")
    rec = "".join(f"<p><span>{r[0][5:7]}/{r[0][8:]}/{r[0][:4]} {e(r[1])}</span><span>{money(r[2])}</span></p>" for r in inv["received"] if r[3] != "trust")
    dep = "".join(f"<p><span>{r[0][5:7]}/{r[0][8:]}/{r[0][:4]} {e(r[1])}</span><span>{money(r[2])}</span></p>" for r in inv["received"] if r[3] == "trust")
    h += (f"<div class='box'><p><span>Previous balance</span><span>{money(inv['prev'])}</span></p>{rec or '<p><span>Payments received</span><span>$0.00</span></p>'}"
          f"<p><span>Current charges</span><span>{money(inv['charges'])}</span></p><p class='due'><span>Balance due</span><span>{money(inv['balance'])}</span></p></div>"
          f"<div class='box'><p><b>Client trust account</b></p>{dep}<p><span>Trust balance after this statement</span><span>{money(inv['trust'])}</span></p></div>")
    return h


def main():
    ledger, all_rows = {}, []
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        for firm in ("CV", "LF", "RP"):
            rows, invs, missing, end_bal, after, trust_left, refund = build(firm)
            all_rows += rows
            for inv in invs:
                pg.set_content(f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{inv_html(firm, inv, invs)}</body></html>")
                pg.pdf(path=os.path.join(TMP, "inv_raw.pdf"), format="Letter", prefer_css_page_size=True, print_background=True)
                pdf = pymupdf.open(os.path.join(TMP, "inv_raw.pdf"))
                for k, page in enumerate(pdf):
                    w = pymupdf.get_text_length(SAMPLE, fontname="hebo", fontsize=8)
                    page.insert_text(((612 - w) / 2, 36), SAMPLE, fontname="hebo", fontsize=8, color=(0.7, 0, 0.13))
                    page.insert_text((520, 775), f"Page {k + 1} of {len(pdf)}", fontname="helv", fontsize=7)
                inv["file"] = f"{FIRMS[firm]['short']} Invoice {inv['no']} ({inv['date']}).pdf"
                inv["pages"] = len(pdf)
                pdf.save(os.path.join(OUT, inv["file"]))
            ledger[firm] = dict(invoices=[{k: v for k, v in i.items() if k != "items"} | {"entries": [r["entry_id"] for r in i["items"]]} for i in invs],
                                missing=missing, payments=D.PAY[firm], end_balance=end_bal, after=after, trust_left=trust_left, refund=refund,
                                billed=round(sum(i["charges"] for i in invs), 2))
        br.close()
    cols = ["entry_id", "firm", "invoice", "date", "tk", "name", "role", "hours", "rate", "amount", "desc", "kind"]
    with open(os.path.join(OUT, "all_time_entries.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(all_rows)
    with open(os.path.join(OUT, "entry_to_document_map.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["entry_id", "document_id", "description"])
        for r in all_rows:
            if r["doc"]:
                w.writerow([r["entry_id"], r["doc"], r["desc"]])
    json.dump(dict(ledger=ledger, entries=all_rows), open(os.path.join(HERE, "out/billing.json"), "w"), indent=1)
    for firm, L in ledger.items():
        print(firm, len(L["invoices"]), "invoices, billed", money(L["billed"]), "end balance", money(L["end_balance"]), "trust left", L["trust_left"], "refund", L["refund"], "missing", L["missing"])


if __name__ == "__main__":
    main()
