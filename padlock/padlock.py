"""PadLock: flags padded and unsupported charges on a law firm's invoices.

Reads every time entry and expense on a firm's invoices, flags each one that matches a rule (with the reason, the amount
the rule allows and the record that would prove the charge), reconciles payments and the trust account, and builds
Exhibit B for each firm.

usage: python padlock.py CASE_DIR

CASE_DIR must contain case.json, firms.json, entries.json and ledger.json (invoices, payments, trust).
documents.json is optional (marks the firm's own business letters). If CASE_DIR/wordworth.json exists (from WordWorth),
the time spent writing papers is priced by the word there and is not counted again here; otherwise drafting entries are
listed as "not priced by the word" and allowed in full.
Writes CASE_DIR/reports/Exhibit B - <firm>.pdf and CASE_DIR/padlock.json."""
import json, os, re, sys
from collections import defaultdict

import pymupdf
from playwright.sync_api import sync_playwright

from report import e, footer, money, rate_on, render, title_page

CALL = r"(Telephone conference with client|Lengthy telephone call with client|Call with client re status and concerns|Extended call with client|Call with client re )"
ADMIN = r"(monthly|final) (invoice|statement)|Review monthly statement|Open new matter|conflict check|engagement|right to fee arbitration"
CLERICAL = r"(File|E-file|Serve|Arrange|Deliver|Copy|Verify|Review and process|Prepare and file|Bates|Index|Assemble|Prepare exhibits)"


def load(case_dir):
    j = lambda n: json.load(open(os.path.join(case_dir, n)))
    opt = lambda n: j(n) if os.path.exists(os.path.join(case_dir, n)) else None
    docs = {d["id"]: d for d in (opt("documents.json") or [])}
    return j("case.json"), j("firms.json"), j("entries.json"), j("ledger.json"), docs, opt("wordworth.json")


def flags(fid, firm, entries, docs, ww):
    """Every entry of the firm with its category, reason, allowed amount and proof."""
    ents = [r for r in entries if r["firm"] == fid]
    priced = set((ww or {}).get(fid, {}).get("priced_entries", []))
    lead_tk = firm["lead"]
    para_rate = min((p["rate"] for p in firm["people"].values() if p["role"] == "Paralegal"), default=None)
    firm_docs = {k for k, d in docs.items() if d.get("firm_business")}
    key = lambda d: re.sub(r"\b(with|re:?)\b.*", "", d.split(";")[0]).strip(". ").lower()[:40]
    sameday = defaultdict(list)
    for r in ents:
        if r["kind"] == "time":
            sameday[(r["date"], key(r["desc"]))].append(r)
    out = []
    for r in ents:
        desc, amt, cat, why, allow, proof = r["desc"], r["amount"], None, "", r["amount"], ""
        lead = r["tk"] == lead_tk
        if r["entry_id"] in priced:
            cat = "drafting"
        elif r["kind"] == "expense":
            if "Sanctions" in desc:
                cat, why, allow, proof = "Sanctions billed to the client", "The court sanctioned the client and counsel for the firm's own discovery responses; the firm paid it and billed it to the client.", 0, "The sanctions order and the firm's discovery responses."
            elif m := re.search(r"includes (\d+(?:\.\d+)?)% administrative charge", desc):
                pct = float(m.group(1))
                cat, why, allow, proof = "Markup on outside costs", f"{pct:g}% added on top of the vendor's own invoice.", round(amt / (1 + pct / 100), 2), "The vendor's invoice."
        elif re.search(ADMIN, desc, re.I) or r.get("doc") in firm_docs:
            cat, why, allow, proof = "The firm's own business", "Billing, opening the file, or the engagement terms is the firm's overhead, not work on the case.", 0, "None needed."
        elif firm.get("discharged_on") and r["date"] >= firm["discharged_on"] and re.search(r"transfer|termination|substitution|Deliver client file", desc, re.I):
            cat, why, allow, proof = "Leaving the case", "Work caused by the client ending the representation. The file belongs to the client and must be released whether or not fees are paid.", 0, "None needed."
        elif "Review entire client file" in desc:
            cat, why, allow, proof = "New firm re-reading the file", "Several lawyers billed to read a file the client already paid the prior firm to create. Allowed: 4 hours for the lead attorney.", min(amt, 4.0 * r["rate"] if lead else 0), "The file index and page count."
        elif r["role"] == "Senior Partner" and desc.startswith(("Review", "Conference")):
            cat, why, allow, proof = "Senior partner reviewing", "A second, more expensive partner reviewing work the responsible attorney already handled.", 0, "What the review changed."
        elif re.match(r"Conference with [A-Z]\. [A-Z]", desc) and not re.search(r"client|Hsu", desc):
            group = [x for x in ents if x["date"] == r["date"] and x["kind"] == "time" and re.match(r"Conference with [A-Z]\. [A-Z]", x["desc"]) and not re.search(r"client|Hsu", x["desc"])]
            if r is not min(group, key=lambda x: x["rate"]):
                cat, why, allow, proof = "Lawyers billing to talk to each other", "Every lawyer in the same internal meeting billed for it. Allowed: one.", 0, "Notes of the meeting."
        elif desc.startswith(("Attend", "Take deposition", "Conference with L. Hsu")):
            group = [x for x in ents if x["date"] == r["date"] and x["kind"] == "time" and x["desc"].startswith(("Attend", "Take deposition", "Conference with L. Hsu"))]
            if len(group) > 1 and not lead:
                cat, why, allow, proof = "More than one lawyer at the same event", f"{len(group)} timekeepers billed for the same hearing, deposition or meeting. Allowed: the responsible attorney.", 0, "Why a second lawyer was needed."
            elif "including travel" in desc:
                cat, why, allow, proof = "Time that cannot be checked", "Travel and waiting time lumped into the hearing time.", amt, "The court's minute entry with start and end times."
        elif desc.startswith("Review") and not lead and any(x["tk"] == lead_tk for x in sameday[(r["date"], key(desc))]):
            cat, why, allow, proof = "Two lawyers reading the same document", "The responsible attorney billed to read the same document on the same day. Allowed: one.", 0, "What each reviewer did with it."
        elif r["kind"] == "time" and r["hours"] >= 0.8 and re.match(CALL, desc):
            cat, why, allow, proof = "Long client calls with no legal task recorded", "An hour-long call billed at the attorney's full rate, with no advice, decision or task recorded. Allowed: 0.3 hour.", round(0.3 * r["rate"], 2), "Call notes showing the legal advice given."
        elif r["role"] != "Paralegal" and r["kind"] == "time" and para_rate and re.search(r"Bates|\btab\b|Index|Assemble|organize trial exhibits|Prepare exhibits", desc):
            cat, why, allow, proof = "Lawyer doing clerical work", f"Bates-stamping, tabbing and assembling exhibits billed at a lawyer's rate. Allowed at the paralegal rate of {money(para_rate)}.", round(r["hours"] * para_rate, 2), "None needed."
        elif r["role"] == "Paralegal" and re.match(CLERICAL, desc):
            cat, why, allow, proof = "Clerical work billed as professional time", "Filing, serving, copying and calendaring are office overhead.", 0, "None needed."
        elif r["kind"] == "time" and r["hours"] <= 0.2 and re.match(r"(Email to client|Review client email|Telephone call with client|Review email from client)", desc):
            cat, why, allow, proof = "Minimum charges", "A 0.2-hour minimum charged for a short email or call.", round(0.1 * r["rate"], 2), "The email or call record."
        elif desc.startswith("Research"):
            cat, why, allow, proof = "Research not tied to a filing", "Research billed separately from the paper it supported; part of it repeats research already billed or has a fixed answer.", round(amt * 0.5, 2), "The research notes and what they were used for."
        elif r.get("doc"):
            cat, why, allow, proof = "Drafting, not priced by the word", "Time spent writing a paper. Run WordWorth to price it by the words actually written.", amt, "The paper itself."
        elif ";" in desc:
            cat, why, allow, proof = "Several tasks in one entry", "Tasks lumped into one line, so the time for each cannot be checked. Allowed: 75%.", round(amt * 0.75, 2), "The original time entries for each task."
        if r["kind"] == "time" and cat != "drafting" and r["tk"] in firm["people"]:
            old = firm["people"][r["tk"]]["rate"]
            if allow and old < r["rate"]:
                allow = round(allow * old / r["rate"], 2)
                if cat is None:
                    cat, why, proof = "Rate increase during the case", f"Billed at {money(r['rate'])}, up from {money(old)} in the engagement.", "The client's written agreement to the new rate."
                else:
                    why += f" Also billed at the new rate of {money(r['rate'])}."
        out.append(dict(r, cat=cat, why=why, allow=round(allow, 2), proof=proof))
    return out


def reconcile(led):
    """Money that left the client's hands: trust deposits and direct payments, plus any payment the firm never
    credited, less any trust refund. Statements paid from trust are not counted twice."""
    paid, lines = 0.0, []
    for dt, kind, amt, note in led["payments"]:
        if kind == "trust_in":
            paid += amt; lines.append((dt, "Deposit to trust: " + note, amt))
    for inv in led["invoices"]:
        for dt, note, amt, k in inv["received"]:
            if k == "pay":
                paid += amt; lines.append((dt, note, amt))
            elif k == "trustpay":
                paid += amt; lines.append((dt, "Client replenished trust after statement was paid from trust", amt))
            elif k == "trustapply":
                lines.append((dt, note + " (from the deposit above)", 0.0))
    for dt, note, amt in led.get("after", []):
        if "refunded" in note:
            paid -= amt; lines.append((dt, note, -amt))
        elif "trust" in note.lower():
            lines.append((dt, note + " (from the deposit above)", 0.0))
        else:
            paid += amt; lines.append((dt, note, amt))
    for dt, amt, note in led.get("missing", []):
        paid += amt; lines.append((dt, note + " – NOT CREDITED BY THE FIRM", amt))
    lines.sort()
    return round(paid, 2), lines


def report_html(firm, fl, led, ww_firm):
    flagged = [r for r in fl if r["cat"] and r["cat"] != "drafting"]
    ok = [r for r in fl if r["cat"] is None]
    billed = sum(r["amount"] for r in fl)
    nd_billed = sum(r["amount"] for r in fl if r["cat"] != "drafting")
    nd_allow = sum(r["allow"] for r in fl if r["cat"] != "drafting")
    groups = defaultdict(lambda: [0, 0.0, 0.0])
    for r in flagged:
        g = groups[r["cat"]]; g[0] += 1; g[1] += r["amount"]; g[2] += r["allow"]
    paid, plines = reconcile(led)
    s_lo, s_hi = (ww_firm["s_lo"], ww_firm["s_hi"]) if ww_firm else (0, 0)
    lo, hi = s_lo + nd_allow, s_hi + nd_allow
    missing = sum(m[1] for m in led.get("missing", []))
    rows = "".join(f"<tr><td>{r['date']}</td><td>{e(r['name'] or 'Expense')}</td><td>{e(r['desc'])}</td><td class='r'>{'' if r['hours'] == '' else format(r['hours'], '.2f')}</td>"
                   f"<td class='r'>{money(r['amount'])}</td><td class='r'>{money(r['allow'])}</td><td>{e(r['cat'])}: {e(r['why'])}<br><i>Proof: {e(r['proof'])}</i></td></tr>" for r in flagged)
    n_draft = sum(1 for r in fl if r["cat"] == "drafting")
    intro = (f"The {n_draft} entries for writing papers are priced by the word in Exhibit A (WordWorth). " if ww_firm else
             "Writing time is listed below as not priced by the word; run WordWorth to price it. ")
    h = (f"<div class='kick'>Exhibit B &middot; {e(firm['name'])}</div><h1>Charges flagged</h1>"
         f"<p>{len(fl)} charges billed by {e(firm['name'])} to {e(firm['client'])}. {intro}"
         f"{len(flagged)} are questioned below; {len(ok)} are allowed in full.</p>"
         "<table><tr><th>Category</th><th class='r'>Entries</th><th class='r'>Billed</th><th class='r'>Allowed</th></tr>" +
         "".join(f"<tr><td>{e(k)}</td><td class='r'>{v[0]}</td><td class='r'>{money(v[1])}</td><td class='r'>{money(v[2])}</td></tr>" for k, v in sorted(groups.items(), key=lambda kv: kv[1][2] - kv[1][1])) +
         f"<tr class='t'><td>All questioned charges</td><td class='r'>{len(flagged)}</td><td class='r'>{money(sum(v[1] for v in groups.values()))}</td><td class='r'>{money(sum(v[2] for v in groups.values()))}</td></tr></table>"
         "<h2>Bottom line</h2><table>"
         f"<tr><td>Billed for the whole case ({len(led['invoices'])} invoices)</td><td class='r'>{money(billed)}</td></tr>"
         + (f"<tr><td>Writing the papers (Exhibit A)</td><td class='r'>{money(ww_firm['billed'])} billed; should have cost {money(s_lo)} &ndash; {money(s_hi)}</td></tr>" if ww_firm else "")
         + f"<tr><td>{'Everything else (this exhibit)' if ww_firm else 'All charges (this exhibit)'}</td><td class='r'>{money(nd_billed)} billed; {money(nd_allow)} allowed</td></tr>"
         f"<tr class='t'><td>Reasonable value of the work</td><td class='r'>{money(lo)}{' &ndash; ' + money(hi) if hi != lo else ''}</td></tr>"
         f"<tr><td>Paid by the client (including trust deposits{' and the uncredited payment' if missing else ''})</td><td class='r'>{money(paid)}</td></tr>"
         f"<tr class='t'><td>{'Overpaid' if paid > hi else 'Difference'}</td><td class='r'>{money(paid - hi)}{' &ndash; ' + money(paid - lo) if hi != lo else ''}</td></tr></table>"
         "<h2>Payments and trust account</h2><table><tr><th>Date</th><th>Payment</th><th class='r'>Amount</th></tr>" +
         "".join(f"<tr><td>{d}</td><td>{e(n)}</td><td class='r'>{money(a)}</td></tr>" for d, n, a in plines) +
         f"<tr class='t'><td colspan=2>Total paid</td><td class='r'>{money(paid)}</td></tr></table>"
         + (f"<div class='state'>{money(led['trust_left'])} of the client's retainer was still in the firm's trust account when the case closed, "
            "and no refund appears on the final statement.</div>" if led.get("trust_left") else "")
         + (f"<div class='state'>The client paid {money(missing)} on {led['missing'][0][0]} that never appears on any statement. "
            f"The firm's final statement claims {money(led['end_balance'])} is still owed; with the missing payment credited, "
            f"{'the firm owes the client ' + money(missing - led['end_balance']) if missing > led['end_balance'] else 'the client owes ' + money(led['end_balance'] - missing)}.</div>" if missing else "")
         + "<div class='pb'></div><div class='kick'>Exhibit B &middot; Detail</div><h1>Every questioned charge</h1>"
         "<table><tr><th>Date</th><th>By</th><th>Entry</th><th class='r'>Hours</th><th class='r'>Billed</th><th class='r'>Allowed</th><th>Why it is questioned, and the proof the firm should have</th></tr>"
         + rows + "</table>")
    return h, dict(billed=billed, lo=lo, hi=hi, paid=paid, groups={k: v for k, v in groups.items()})


def main(case_dir):
    case, firms, entries, ledger, docs, ww = load(case_dir)
    out_dir = os.path.join(case_dir, "reports"); os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(out_dir, ".tmp_b.pdf")
    results = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        for fid, firm in firms.items():
            if fid not in ledger:
                continue
            fl = flags(fid, firm, entries, docs, ww)
            h, s = report_html(firm, fl, ledger[fid], (ww or {}).get(fid))
            B = pymupdf.open()
            B.insert_pdf(render(pg, title_page(case, "B", firm, "Charges flagged", f"{len(fl)} charges reviewed; payments and trust account reconciled."), tmp))
            B.insert_pdf(render(pg, h, tmp))
            footer(B, f"Exhibit B – {firm['short']}")
            B.save(os.path.join(out_dir, f"Exhibit B - {firm['short']} flagged charges.pdf"), garbage=3, deflate=True)
            results[fid] = dict(s, pages=len(B), flags=[{k: r[k] for k in ("entry_id", "cat", "amount", "allow")} for r in fl if r["cat"]])
            print(f"{firm['short']}: {len(fl)} charges, billed {money(s['billed'])}, reasonable {money(s['lo'])}-{money(s['hi'])}, paid {money(s['paid'])}, Exhibit B {len(B)} pages")
        br.close()
    if os.path.exists(tmp):
        os.remove(tmp)
    json.dump(results, open(os.path.join(case_dir, "padlock.json"), "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
