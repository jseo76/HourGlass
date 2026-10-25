"""Read Me First: the story, every document, every invoice, the planted problems and where each one shows up."""
import html, json, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
from facts import FIRMS, SAMPLE, CASE_NO
from export_case import OUT
from collections import defaultdict as _dd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "wordworth"))
from report import page_html, money as _money, e as _e
from wordworth import CLASS_NAME
J = lambda n: json.load(open(os.path.join(OUT, n)))
class X:
    BASE = OUT
    money = staticmethod(_money)
    page_html = staticmethod(page_html)
    CLASS_NAME = CLASS_NAME
    DOCS = {d["id"]: d for d in J("documents.json")}
    W = J("words.json")
    ENTRIES = J("entries.json")
    L = {"ledger": J("ledger.json")}
    WW = J("wordworth.json")
    PL = J("padlock.json")
    TITLE_OF = staticmethod(lambda d: d["title"])

e = html.escape
money = X.money
S = {f: dict(A=X.WW[f], B=X.PL[f]) for f in X.PL}
led = X.L["ledger"]
who = {"CV": "Calder & Voss (husband's lawyers)", "LF": "Linden Family Law (wife's first lawyer)", "RP": "Reyes Prescott (wife's second lawyer)",
       "GF": "Holland & Pike (girlfriend's lawyer)", "COURT": "Court", "EXP": "Expert", "CLIENT_H": "Gregory Hale (client)", "CLIENT_W": "Natalie Hale (client)"}


def flag_counts(firm):
    return {k: v for k, v in X.PL[firm]["groups"].items()}, X.WW[firm]["papers"]


STORY = """<p>Gregory and Natalie Hale were married in 2009 and separated in December 2024. They have two daughters, Olivia (12) and Sophie (10).
Natalie worked full time as a real estate agent and, for thirteen years, also managed the family's four apartment buildings without pay, about sixty hours a week in all.
Gregory never worked; his parents paid him about $15,000 a month, and in 2011 they advanced $1,200,000 to start the apartment company. Gregory says the buildings are his.</p>
<p><b>He files first and shops for a court.</b> Before filing, Gregory emails his lawyer asking for a "father-friendly" court and a particular judge. His firm bills a partner, an associate, a senior partner and a paralegal
to answer a question with a fixed legal answer (where either spouse has lived for three months), in two emails, two calls, internal conferences and a memo that repeats the email.</p>
<p><b>The fights.</b> Temporary custody and support; his claim that his parents' money is not income; discovery answered with boilerplate objections; a motion to compel and sanctions;
two appraisals of the house (he wants it valued high so she gets less of everything else, and offers her the house for 60% of the rest); St. Brigid Catholic School against Westbrook Preparatory Academy;
a request to keep the house for the girls; his request for long-term spousal support from her.</p>
<p><b>The girlfriend.</b> Natalie's forensic accountant finds about $10,400 a month of company money going to spa weekends, romantic dinners, lingerie, Sephora, and $6,500 a month to the girlfriend's "wellness" company.
The girls come home talking about "Daddy's friend Vanessa." Natalie asks her lawyer to subpoena the girlfriend's bank records. He refuses. She fires him, hires a bigger firm,
and the papers for changing lawyers follow: termination email, substitution of attorney, demand for the file, final statement, notice of the right to fee arbitration.</p>
<p><b>Whose business is it?</b> Natalie says the buildings are hers: she practically lived in the leasing office while he never worked. Greg says at least half is his because he collected the rent on the first of every month, and more because his parents put up the money. Each lawyer privately explains that neither is how California decides it: property acquired during marriage is community, half each, no matter who worked. The fight goes to a bifurcated hearing with the father's declaration, the maintenance supervisor's declaration, the note and the payment history; the court finds the buildings community property.</p>
<p><b>The new firm</b> subpoenas the bank, the girlfriend moves to quash, the court allows part of it, and the records show $61,000 moved into a secret joint account of Gregory and the girlfriend.
The case settles: the buildings are community property, Natalie keeps the house at $2,450,000, the girls stay at St. Brigid, no spousal support, and Gregory repays the community.</p>"""


def main():
    docs = sorted(X.DOCS.values(), key=lambda d: (d["date"], d["id"]))
    drows = "".join(f"<tr><td>{d['id']}</td><td>{d['date']}</td><td>{e(who.get(d['author'], d['author']))}</td><td>{e(X.TITLE_OF(d))}</td><td class='r'>{d['pages']}</td>"
                    f"<td class='r'>{X.W[d['id']]['wrote']:,}</td></tr>" for d in docs)
    irows = ""
    for f in ("CV", "LF", "RP"):
        for i in led[f]["invoices"]:
            irows += f"<tr><td>{e(FIRMS[f]['short'])}</td><td>{i['no']}</td><td>{i['date']}</td><td class='r'>{len(i['entries'])}</td><td class='r'>{money(i['charges'])}</td></tr>"
        irows += f"<tr class='t'><td colspan=3>{e(FIRMS[f]['short'])} total</td><td class='r'>{sum(len(i['entries']) for i in led[f]['invoices'])}</td><td class='r'>{money(led[f]['billed'])}</td></tr>"
    key = ""
    special = {
        "CV": [f"The venue thread (documents H01–H05): the memo H04 repeats {X.W['H04']['counts'].get('copy', 0)} words of the email H02, and the email H05 repeats the memo; research on the same question billed by two lawyers.",
               f"Boilerplate discovery objections: in H15, {X.W['H15']['counts'].get('repeat', 0)} words repeat earlier text in the same paper.",
               "$2,500 in sanctions for the firm's own discovery responses billed to the client.",
               f"{money(led['CV']['trust_left'])} of the $15,000 retainer still in trust after the final statement, never refunded."],
        "LF": [f"The client's $5,000 check of June 10, 2025, never credited. The final statement claims {money(led['LF']['end_balance'])} is owed; the firm actually owes the client {money(5000 - led['LF']['end_balance'])}.",
               "Research on the third-party subpoena billed, then the subpoena refused.",
               "Refused to sign the substitution or release the file until paid, so the client had to go to court (ex parte application and order, documents W221–W224 and C05); the firm then billed her for the refusal letter, opposing her application and attending the hearing.",
               "Termination, file copying and delivery of the file billed to the client."],
        "RP": ["Natalie's own pink-highlighted card statements (documents W113 and W225) and near-daily hour-long calls billed at $875 to $950 an hour.",
               "Three lawyers billed 26.5 hours to read the file the client had already paid the first firm to create.",
               f"The trial brief W218 reuses {X.W['W218']['counts'].get('copy', 0)} words from earlier filings; only {X.W['W218']['wrote']} are new.",
               "10% added to every expert and vendor invoice passed through.",
               "Three lawyers at the motion to quash hearing and the settlement conference; the senior partner reviewing every paper."],
    }
    for f in ("CV", "LF", "RP"):
        g, figs = flag_counts(f)
        A, B = S[f]["A"], S[f]["B"]
        key += (f"<h2>{e(FIRMS[f]['name'])} – {e(who[f].split('(')[1][:-1])}</h2>"
                f"<p>Billed {money(B['billed'])}. Writing: {A['words']:,} original words in {len(figs)} papers, billed {money(A['billed'])}; per original word {money(A['pw0'])} early in the case, "
                f"{money(A['pw1'])} late. Reasonable value of all the work {money(B['lo'])} – {money(B['hi'])}.</p><ul>" +
                "".join(f"<li>{e(s)}</li>" for s in special[f]) +
                "".join(f"<li>{e(k)}: {v[0]} {"entry" if v[0] == 1 else "entries"}, {money(v[1])} billed, {money(v[2])} allowed.</li>" for k, v in sorted(g.items(), key=lambda kv: -kv[1][1])) + "</ul>")
    # the pile: every page in the case, sorted
    tot = defaultdict(int)
    for did, w in X.W.items():
        for k, v in w["counts"].items():
            if k not in ("banner", "margin", "punct"):
                tot[k] += v
    all_pages = sum(d["pages"] for d in docs)
    rec_pages = sum(d["pages"] for d in docs if d["kind"] == "record")
    att_pages = sum(d["pages"] - d.get("main_pages", d["pages"]) for d in docs if d["kind"] != "record")
    nwords = sum(tot.values())
    pile = ("<h2>The pile, sorted</h2><table><tr><th>What</th><th class='r'>Count</th></tr>"
            f"<tr><td>Documents (filings, forms, letters, emails, orders, records)</td><td class='r'>{len(docs)}</td></tr>"
            f"<tr><td>Pages in the case file</td><td class='r'>{all_pages:,}</td></tr>"
            f"<tr><td>Pages of bank, card, school, tax and expert records</td><td class='r'>{rec_pages:,}</td></tr>"
            f"<tr><td>Pages of exhibits stapled behind filings and letters (copies)</td><td class='r'>{att_pages:,}</td></tr>"
            f"<tr><td>Words on all pages</td><td class='r'>{nwords:,}</td></tr>"
            f"<tr><td>Words a lawyer wrote for the first time in a billed paper (highlighted)</td><td class='r'>{sum(S[f]['A']['words'] for f in S):,} ({sum(S[f]['A']['words'] for f in S) / nwords:.1%})</td></tr></table>"
            "<table><tr><th>Kind of text across the whole file</th><th class='r'>Words</th><th class='r'>Share</th></tr>" +
            "".join(f"<tr><td>{n}</td><td class='r'>{tot.get(k, 0):,}</td><td class='r'>{tot.get(k, 0) / nwords:.1%}</td></tr>" for k, n in X.CLASS_NAME + [("record", "Records (statements, reports, logs, letters from third parties)")] if tot.get(k)) + "</table>")
    # what changing lawyers cost
    sw = [r for r in X.ENTRIES if (r["firm"] == "LF" and r["date"] >= "2025-09-02") or
          (r["firm"] == "RP" and (r["date"] <= "2025-09-25" and r["kind"] == "time" and not r["doc"].startswith("W20") or r["doc"] in ("W221", "W222", "W223", "W224", "W236", "W202", "W203")))]
    sw = [r for r in sw if not (r["firm"] == "RP" and r["desc"].startswith(("Research re third-party", "Draft deposition", "Draft Attachment", "Prepare notice", "Prepare deposition", "Arrange service", "Review and revise subpoenas", "Conference with L. Hsu", "Review client's email and marked", "Review client's marked", "Initial consultation", "Prepare monthly")))]
    sw_lf = sum(r["amount"] for r in sw if r["firm"] == "LF"); sw_rp = sum(r["amount"] for r in sw if r["firm"] == "RP")
    switch = ("<h2>What changing lawyers cost Natalie</h2><table><tr><th>Item</th><th class='r'>Billed</th></tr>"
              f"<tr><td>Linden Family Law, after she fired him: refusal letter, opposing her application, the hearing, copying and delivering the file, the final statement</td><td class='r'>{money(sw_lf)}</td></tr>"
              f"<tr><td>Reyes Prescott, getting into the case: the ex parte application and hearing to force the substitution, three lawyers re-reading the file, the strategy meeting, the case assessment</td><td class='r'>{money(sw_rp)}</td></tr>"
              f"<tr class='t'><td>Cost of the switch</td><td class='r'>{money(sw_lf + sw_rp)}</td></tr></table>"
              f"<p>Her new firm's budget in its September 30, 2025 assessment was $180,000 to $240,000 through trial. It billed {money(led['RP']['billed'])}.</p>")
    body = (f"<div class='kick'>In re Marriage of Hale &middot; Case No. {CASE_NO}</div><h1>Read Me First</h1>"
            f"<p style='color:#b00020'><b>{e(SAMPLE)}</b> Every person, firm, county, court number, bank and business in this set is invented.</p>"
            "<h2>What is in this set</h2><table><tr><th>Folder</th><th>Contents</th></tr>"
            f"<tr><td>1 Documents</td><td>{len(docs)} documents in date order ({sum(d['pages'] for d in docs)} pages): emails, letters, memos, simplified Judicial Council forms, pleadings on California pleading paper, expert reports and court orders.</td></tr>"
            f"<tr><td>2 Invoices</td><td>{sum(len(led[f]['invoices']) for f in led)} monthly invoices from three firms, plus <i>all_time_entries.csv</i> (every entry) and <i>entry_to_document_map.csv</i> (which entries produced which paper, the step the user confirms in App 1).</td></tr>"
            "<tr><td>3 Results</td><td>For each firm: Exhibit A, its papers with original words highlighted in fluorescent yellow, cover sheets and summary pages; and Exhibit B, every other charge flagged, with payments and the trust account reconciled.</td></tr></table>"
            "<h2>The story</h2>" + STORY + pile + switch +
            "<div class='pb'></div><h1>Answer key: what was planted, and what the apps found</h1>" + key +
            "<div class='pb'></div><h1>Every document</h1><table><tr><th>No.</th><th>Date</th><th>Written by</th><th>Document</th><th class='r'>Pages</th><th class='r'>Original words</th></tr>" + drows + "</table>"
            "<h1>Every invoice</h1><table><tr><th>Firm</th><th>No.</th><th>Date</th><th class='r'>Entries</th><th class='r'>Amount</th></tr>" + irows + "</table>"
            "<h2>How the numbers are made</h2><p>Original words: every word in each PDF is sorted by the rules in the program <i>engine.py</i>: printed form text, captions, headers, signature blocks, quoted emails, quotations and citations are excluded, and any run of 8 or more words that appeared in any earlier document in the case is counted as copied. "
            "Cost per word: what the firm billed for the entries tied to that paper, divided by its original words. Should have cost: the paper's original words at a typical pace (270 words an hour for court papers and memos, 540 to 1,080 for forms, letters and emails), at the firm's own rate for that paper. "
            "Flags: the rules in <i>exhibits.py</i>, each with the amount it allows and the record that would prove the charge.</p>")
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        pg.set_content(X.page_html(body))
        pg.pdf(path=f"{X.BASE}/Read Me First.pdf", format="Letter", print_background=True, prefer_css_page_size=True)
        br.close()
    print("ok")


if __name__ == "__main__":
    main()
