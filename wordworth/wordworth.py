"""WordWorth: what the writing was actually worth.

Reads a case folder, counts the words each lawyer actually wrote for the first time in every paper they billed for,
divides what was billed by those words, prices the writing at a typical drafting pace, and builds Exhibit A for each
firm: summary pages, a cover sheet in front of each paper, and every page with the original words highlighted in
fluorescent yellow.

usage: python wordworth.py CASE_DIR        (run engine.py CASE_DIR first)

CASE_DIR must contain case.json, firms.json, documents.json, documents/*.pdf, words.json (from engine.py)
and entries.json (time entries; an entry's "doc" names the paper it produced).
Writes CASE_DIR/reports/Exhibit A - <firm>.pdf and CASE_DIR/wordworth.json (read by PadLock when present)."""
import json, os, string, sys
from collections import defaultdict
from datetime import date

import pymupdf
from playwright.sync_api import sync_playwright

from report import e, footer, money, rate_on, render, title_page

YELLOW = (1.0, 1.0, 0.0)                      # fluorescent highlighter yellow
BRIEF_KINDS = ("pleading", "memo")            # court papers and memos: research and argument
PACE = {"brief": (270, 270), "routine": (540, 1080)}   # words per billed hour (slow, fast)
KIND_NAME = {"pleading": "Court paper", "form": "Court form", "email": "Email", "letter": "Letter", "memo": "Memo"}
CLASS_NAME = [("wrote", "Original writing (highlighted)"), ("copy", "Copied from an earlier document in the case"),
              ("repeat", "Repeated from earlier in the same document"), ("quote", "Quotations"), ("cite", "Statute and code citations"),
              ("form", "Printed form text"), ("caption", "Caption, attorney block, form header"), ("signature", "Signature blocks, verifications, proof of service"),
              ("header", "Letterhead, addressee, email and memo headers"), ("quoted", "Earlier emails quoted in a reply"),
              ("sheet", "Exhibit cover sheets"), ("attachment", "Exhibits: copies of statements, records, declarations and earlier papers")]
_ACR = {"Llc": "LLC", "Cpa": "CPA", "Cff": "CFF", "Vr": "VR", "Re:": "re:", "(uccjea)": "(UCCJEA)", "Uccjea": "UCCJEA", "Ii": "II"}


def nice_title(t):
    return " ".join(_ACR.get(w, w) for w in string.capwords(t.lower()).split(" ")) if t.isupper() or t.istitle() else t


def load(case_dir):
    j = lambda n: json.load(open(os.path.join(case_dir, n)))
    return j("case.json"), j("firms.json"), {d["id"]: d for d in j("documents.json")}, j("words.json"), j("entries.json")


def papers(firm_id, docs, words, entries):
    """One row per paper the firm wrote and billed for: original words, billed, per word, typical-pace cost."""
    by = defaultdict(list)
    for r in entries:
        if r["firm"] == firm_id and r.get("doc") and r["kind"] == "time":
            by[r["doc"]].append(r)
    rows = []
    for did, ents in by.items():
        d, w = docs[did], words[did]
        if d.get("firm_business"):
            continue                                   # engagement letters, final statements: PadLock's business
        billed = round(sum(r["amount"] for r in ents), 2)
        hours = sum(r["hours"] for r in ents)
        rate = billed / hours
        slow, fast = PACE["brief" if d["kind"] in BRIEF_KINDS else "routine"]
        rows.append(dict(id=did, date=d["date"], title=nice_title(d["title"]), kind=d["kind"], pages=w["pages"],
                         main=d.get("main_pages", w["pages"]), wrote=w["wrote"], counts=w["counts"], billed=billed, hours=hours,
                         rate=rate, per_word=billed / w["wrote"] if w["wrote"] else 0,
                         should_lo=round(w["wrote"] / fast * rate, 2), should_hi=round(w["wrote"] / slow * rate, 2),
                         entries=ents, pace="research brief" if d["kind"] in BRIEF_KINDS else "routine paper"))
    rows.sort(key=lambda r: (r["date"], r["id"]))
    return rows


def shown(lo, hi, sep=" &ndash; "):
    return money(hi) if lo == hi else money(lo) + sep + money(hi)


def summary_html(firm, figs):
    words = sum(x["wrote"] for x in figs); billed = sum(x["billed"] for x in figs); pages = sum(x["pages"] for x in figs)
    by_m = defaultdict(lambda: [0, 0.0, 0, 0.0, []])
    for x in figs:
        m = by_m[x["date"][:7]]; m[0] += x["wrote"]; m[1] += x["billed"]; m[2] += 1; m[3] += x["hours"]; m[4].append(x["id"])
    months = sorted(by_m)
    mrow = lambda m: (by_m[m][1] / by_m[m][0] if by_m[m][0] else 0, by_m[m][1] / by_m[m][3])
    nmo = 3 if len(months) >= 6 else max(1, len(months) // 2)
    early, late = months[:nmo], months[-nmo:]
    agg = lambda ms: sum(by_m[m][1] for m in ms) / max(1, sum(by_m[m][0] for m in ms))
    pw0, pw1 = agg(early), agg(late)
    lead = firm["people"][firm["lead"]]
    r0, r1 = rate_on(lead, months[0] + "-01"), rate_on(lead, months[-1] + "-28")
    cls = defaultdict(int)
    for x in figs:
        for k, v in x["counts"].items():
            cls[k] += v
    tot = sum(v for k, v in cls.items() if k not in ("banner", "margin", "punct"))
    s_lo = sum(x["should_lo"] for x in figs); s_hi = sum(x["should_hi"] for x in figs)
    mlabel = lambda m: date(int(m[:4]), int(m[5:]), 1).strftime("%B %Y")
    h = (f"<div class='kick'>Exhibit A &middot; {e(firm['name'])}</div><h1>What it all comes to</h1>"
         f"<p>{len(figs)} papers written and billed by {e(firm['name'])} for {e(firm['client'])}, {pages} pages. "
         "Every word was read and sorted. Only the words the firm actually wrote for each paper, for the first time, are highlighted.</p>"
         f"<div class='big'><div class='box'><div class='n'>{words:,}</div><div class='l'>original words in {len(figs)} papers</div></div>"
         f"<div class='box'><div class='n'>{money(billed)}</div><div class='l'>billed for writing those papers</div></div>"
         f"<div class='box'><div class='n'>{money(billed / max(1, words))}</div><div class='l'>billed per original word</div></div></div>"
         f"<div class='state'>Billed per original word: {money(pw0)} for the papers of the first {nmo} months ({mlabel(early[0])} to {mlabel(early[-1])}), "
         f"{money(pw1)} for the papers of the last {nmo} months ({mlabel(late[0])} to {mlabel(late[-1])}), "
         f"{'about ' + format(pw1 / pw0, '.1f') + ' times as much for each word' if pw0 and pw1 > pw0 * 1.15 else 'about the same'}. "
         f"{lead['name']}'s hourly rate {'went from ' + money(r0) + ' to ' + money(r1) if r1 != r0 else 'stayed at ' + money(r0)}.</div>"
         "<h2>By month</h2><table><tr><th>Month</th><th>Papers</th><th class='r'>Original words</th><th class='r'>Billed</th><th class='r'>Average hourly rate</th><th class='r'>Per word</th></tr>" +
         "".join(f"<tr><td>{mlabel(m)}</td><td>{', '.join(by_m[m][4])}</td><td class='r'>{by_m[m][0]:,}</td><td class='r'>{money(by_m[m][1])}</td>"
                 f"<td class='r'>{money(mrow(m)[1])}</td><td class='r'>{money(mrow(m)[0])}</td></tr>" for m in months) +
         f"<tr class='t'><td>Whole case</td><td>{len(figs)}</td><td class='r'>{words:,}</td><td class='r'>{money(billed)}</td>"
         f"<td class='r'>{money(billed / sum(x['hours'] for x in figs))}</td><td class='r'>{money(billed / max(1, words))}</td></tr></table><div class='pb'></div>"
         f"<div class='kick'>Exhibit A &middot; Totals</div><h1>Every paper</h1><table><tr><th>No.</th><th>Date</th><th>Paper</th><th class='r'>Pages</th>"
         "<th class='r'>Of which exhibits</th><th class='r'>Original words</th><th class='r'>Billed</th><th class='r'>Per word</th></tr>" +
         "".join(f"<tr><td>{x['id']}</td><td>{x['date']}</td><td>{e(x['title'])}</td><td class='r'>{x['pages']}</td><td class='r'>{x['pages'] - x['main'] or ''}</td>"
                 f"<td class='r'>{x['wrote']:,}</td><td class='r'>{money(x['billed'])}</td><td class='r'>{money(x['per_word'])}</td></tr>" for x in figs) +
         f"<tr class='t'><td colspan=3>Total</td><td class='r'>{pages}</td><td class='r'>{pages - sum(x['main'] for x in figs)}</td><td class='r'>{words:,}</td>"
         f"<td class='r'>{money(billed)}</td><td class='r'>{money(billed / max(1, words))}</td></tr></table>"
         "<h2>What the words on those pages are</h2><table><tr><th>Kind of text</th><th class='r'>Words</th><th class='r'>Share</th></tr>" +
         "".join(f"<tr><td>{'<span class=hl>' if k == 'wrote' else ''}{n}{'</span>' if k == 'wrote' else ''}</td><td class='r'>{cls[k]:,}</td>"
                 f"<td class='r'>{cls[k] / tot:.0%}</td></tr>" for k, n in CLASS_NAME if cls.get(k)) +
         f"<tr class='t'><td>All text on the pages</td><td class='r'>{tot:,}</td><td class='r'>100%</td></tr></table>"
         "<p class='note'>Copied text is any run of 8 or more words that already appeared in an earlier document in the case, from either side, the court or the experts. "
         "Page numbers, line numbers and banners are not counted.</p><div class='pb'></div>"
         f"<div class='kick'>Exhibit A &middot; Totals</div><h1>What the writing should have cost</h1>"
         "<p>Each paper is priced at the firm's own hourly rates for that paper, at a typical drafting pace:</p>"
         "<table><tr><th>Kind of paper</th><th>Typical pace</th></tr><tr><td>Court papers and memos (research and argument)</td><td>About one full legal page, 270 words, per billed hour, research included</td></tr>"
         "<tr><td>Forms, letters and emails</td><td>2 to 4 legal pages, 540 to 1,080 words, per billed hour</td></tr></table>"
         "<table><tr><th>No.</th><th>Paper</th><th class='r'>Original words</th><th class='r'>Firm's rate</th><th class='r'>Billed</th><th class='r'>Should have cost</th></tr>" +
         "".join(f"<tr><td>{x['id']}</td><td>{e(x['title'])}</td><td class='r'>{x['wrote']:,}</td><td class='r'>{money(x['rate'])}</td>"
                 f"<td class='r'>{money(x['billed'])}</td><td class='r'>{shown(x['should_lo'], x['should_hi'])}</td></tr>" for x in figs) +
         f"<tr class='t'><td colspan=2>Total</td><td class='r'>{words:,}</td><td></td><td class='r'>{money(billed)}</td><td class='r'>{money(s_lo)} &ndash; {money(s_hi)}</td></tr></table>"
         f"<div class='state'>Billed {money(billed)} for writing that would have cost {money(s_lo)} to {money(s_hi)} at the firm's own rates.</div>")
    return h, dict(words=words, billed=billed, s_lo=s_lo, s_hi=s_hi, pw0=pw0, pw1=pw1, first=months[0], last=months[-1], r0=r0, r1=r1)


def cover_html(x):
    ents = "".join(f"<tr><td>{r['date']}</td><td>{e(r['name'])}</td><td>{e(r['desc'])}</td><td class='r'>{r['hours']:.2f}</td><td class='r'>{money(r['amount'])}</td></tr>" for r in x["entries"])
    c = x["counts"]
    behind = f", and {x['pages'] - x['main']} pages of exhibits behind it" if x["pages"] > x["main"] else ""
    return (f"<div class='kick'>Paper {x['id']} &middot; {x['date']} &middot; {KIND_NAME.get(x['kind'], x['kind'])}</div><h1 style='font-size:16pt'>{e(x['title'])}</h1>"
            f"<div class='big'><div class='box'><div class='n'><span class='hl'>{x['wrote']:,}</span></div><div class='l'>original words (highlighted)</div></div>"
            f"<div class='box'><div class='n'>{money(x['billed'])}</div><div class='l'>billed for this paper</div></div>"
            f"<div class='box'><div class='n'>{money(x['per_word'])}</div><div class='l'>per original word</div></div></div>"
            f"<p>{x['main']} pages of the paper itself{behind}. Copied or repeated words: {c.get('copy', 0) + c.get('repeat', 0):,}. "
            f"Quotations and citations: {c.get('quote', 0) + c.get('cite', 0):,}. "
            f"Printed form text, captions, headers and signature blocks: {sum(c.get(k, 0) for k in ('form', 'caption', 'header', 'signature', 'quoted')):,}.</p>"
            f"<h2>Time billed for this paper</h2><table><tr><th>Date</th><th>By</th><th>Entry</th><th class='r'>Hours</th><th class='r'>Amount</th></tr>{ents}"
            f"<tr class='t'><td colspan=3>Total</td><td class='r'>{x['hours']:.2f}</td><td class='r'>{money(x['billed'])}</td></tr></table>"
            f"<p>At a typical pace for a {x['pace']}, at the firm's own rate of {money(x['rate'])} an hour, this writing would have cost "
            f"<b>{shown(x['should_lo'], x['should_hi'], ' to ')}</b>.</p>")


def highlight(page, rects):
    rs = sorted((pymupdf.Rect(r) for r in rects), key=lambda r: (round(r.y0), r.x0))
    merged = []
    for r in rs:
        if merged and abs(merged[-1].y0 - r.y0) < 2 and r.x0 - merged[-1].x1 < 7:
            merged[-1] |= r
        else:
            merged.append(pymupdf.Rect(r))
    for r in merged:
        a = page.add_highlight_annot(r)
        a.set_colors(stroke=YELLOW); a.update()


def main(case_dir):
    case, firms, docs, words, entries = load(case_dir)
    out_dir = os.path.join(case_dir, "reports"); os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(out_dir, ".tmp.pdf")
    results = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        for fid, firm in firms.items():
            figs = papers(fid, docs, words, entries)
            if not figs:
                continue
            sh, s = summary_html(firm, figs)
            A = pymupdf.open()
            A.insert_pdf(render(pg, title_page(case, "A", firm, "Papers with original words highlighted",
                                               f"{len(figs)} papers, {s['words']:,} original words highlighted in yellow. Summary pages 2 to 5."), tmp))
            A.insert_pdf(render(pg, sh, tmp))
            for x in figs:
                A.insert_pdf(render(pg, cover_html(x), tmp))
                src = pymupdf.open(os.path.join(case_dir, "documents", docs[x["id"]]["file"]))
                start = len(A)
                A.insert_pdf(src)
                for p in range(len(src)):
                    highlight(A[start + p], words[x["id"]]["rects"][str(p)])
            footer(A, f"Exhibit A – {firm['short']}")
            A.save(os.path.join(out_dir, f"Exhibit A - {firm['short']} papers highlighted.pdf"), garbage=3, deflate=True)
            results[fid] = dict(s, pages=len(A), priced_entries=[r["entry_id"] for x in figs for r in x["entries"]],
                                papers=[{k: x[k] for k in ("id", "date", "title", "wrote", "billed", "per_word", "should_lo", "should_hi")} for x in figs])
            print(f"{firm['short']}: {len(figs)} papers, {s['words']:,} original words, billed {money(s['billed'])}, "
                  f"per word {money(s['pw0'])} early -> {money(s['pw1'])} late, Exhibit A {len(A)} pages")
        br.close()
    if os.path.exists(tmp):
        os.remove(tmp)
    json.dump(results, open(os.path.join(case_dir, "wordworth.json"), "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
