"""Financial and expert records for the fictional case: business card and bank statements, the subpoenaed
VR Wellness and Bayview statements, the 2011 note and its payment history, Meridian's schedules and invoices,
appraisals and rent rolls. All banks and businesses are invented. Deterministic (seeded)."""
import random
from datetime import date, timedelta

R = random.Random(20250318)
MONTHS = [(2024, m) for m in range(1, 13)] + [(2025, m) for m in range(1, 7)]
money = lambda x: f"{x:,.2f}"

OPS = [("Laurel Bay Plumbing & Rooter", 180, 2400), ("Coastline Hardware #112", 40, 900), ("Bayside Appliance Repair", 150, 1300),
       ("Crestview Electric Co.", 220, 3100), ("Harbor Lock & Key", 60, 420), ("PaintPro Supply", 90, 1600), ("Greenline Landscaping", 450, 1800),
       ("TenantScreen Online", 35, 140), ("RentLedger Software", 299, 299), ("Westbrook Waste Services", 610, 980), ("Pacific Pest Control", 140, 520),
       ("Carpet Kings of Laurel Bay", 380, 2900), ("Bay Area Roofing Group", 600, 5200), ("Office Depot Supply #31", 25, 260), ("Westbrook County Recorder", 15, 95),
       ("Shoreline Glass & Window", 160, 1450), ("AquaPure Water Heater Svc", 420, 1900), ("Signature Elevator Maint.", 850, 850), ("Laurel Bay Gas & Fuel", 45, 120),
       ("CityLink Internet - Bldg Svc", 189, 189)]
GF = [("Cypress Cove Spa & Resort - Couples Massage", 420, 980), ("Cypress Cove Spa & Resort - Lodging", 690, 1480), ("Maison Lune Lingerie", 180, 760),
      ("Sephora #0441 Laurel Bay", 85, 410), ("Osteria Lucca Napa", 210, 520), ("Le Jardin Laurel Bay", 240, 610), ("Vintner's Table Restaurant", 260, 590),
      ("Bellamy Fine Jewelers", 450, 1900), ("Blue Harbor Florist", 95, 260), ("Solstice Day Spa", 150, 420), ("Wine Country Inn - Lodging", 520, 990)]
GF_CARD_TOTAL = 70400.00      # + 18 x $6,500 VR Wellness = $187,400


def eom(y, m):
    n = date(y + (m == 12), m % 12 + 1, 1)
    return n - timedelta(days=1)


def txns_card():
    """Business card transactions per month; non-business charges sum exactly to GF_CARD_TOTAL."""
    out, gf_all = {}, []
    for y, m in MONTHS:
        rows = []
        for _ in range(R.randint(38, 52)):
            n, lo, hi = R.choice(OPS)
            rows.append([date(y, m, R.randint(1, eom(y, m).day)), n, round(R.uniform(lo, hi), 2), "ops"])
        for _ in range(R.randint(6, 10)):
            n, lo, hi = R.choice(GF)
            r = [date(y, m, R.randint(1, eom(y, m).day)), n, round(R.uniform(lo, hi), 2), "gf"]
            rows.append(r); gf_all.append(r)
        out[(y, m)] = rows
    s = sum(r[2] for r in gf_all)
    for r in gf_all:
        r[2] = round(r[2] * GF_CARD_TOTAL / s, 2)
    gf_all[-1][2] = round(gf_all[-1][2] + GF_CARD_TOTAL - sum(r[2] for r in gf_all), 2)
    for k in out:
        out[k].sort(key=lambda r: r[0])
    return out


CARD = txns_card()


def table(head, rows, right=()):
    h = "".join(f"<th{' class=r' if i in right else ''}>{x}</th>" for i, x in enumerate(head))
    b = "".join("<tr>" + "".join(f"<td{' class=r' if i in right else ''}>{x}</td>" for i, x in enumerate(r)) + "</tr>" for r in rows)
    return f"<table class='st'><tr>{h}</tr>{b}</table>"


def stmt_head(bank, title, acct, period, extra=""):
    return (f"<div class='bk'><div class='bn'>{bank}</div><div>{title}</div></div>"
            f"<div class='sm'><div><b>{acct}</b><br>{extra}</div><div>Statement period<br><b>{period}</b></div></div>")


def card_statement(y, m):
    rows = CARD[(y, m)]
    close = eom(y, m)
    prev = sum(r[2] for r in CARD.get((y, m - 1) if m > 1 else (y - 1, 12), []))
    tot = sum(r[2] for r in rows)
    body = stmt_head("PACIFIC CREST BANK", "Business Card Account Statement", "HALE PROPERTIES LLC<br>Account ending 8813",
                     f"{date(y, m, 1):%m/%d/%Y} - {close:%m/%d/%Y}", "Card members: GREGORY A HALE (-8821), NATALIE M HALE (-8839)")
    body += table(["Summary", "Amount"], [["Previous balance", money(prev)], ["Payment received - thank you", "-" + money(prev)],
                                          ["New charges", money(tot)], ["New balance", money(tot)], ["Payment due date", f"{close + timedelta(days=25):%m/%d/%Y}"]], (1,))
    body += "<h3>Transactions</h3>" + table(["Date", "Card", "Description", "Amount"],
                                            [[f"{r[0]:%m/%d}", "-8821" if r[3] == "gf" or R.random() < 0.5 else "-8839", r[1], money(r[2])] for r in rows], (3,))
    return dict(id=f"R-CARD-{y}{m:02d}", date=close.isoformat(), kind="record", author="REC",
                title=f"Pacific Crest Bank business card statement, Hale Properties LLC, {close:%B %Y}", html=body)


def bank_statement(y, m):
    close = eom(y, m)
    rows, bal = [], 412000 + R.uniform(-40000, 40000)
    open_bal = bal
    for b, units, avg in (("Bayview Terrace", 24, 2650), ("Crestview Gardens", 30, 2480), ("Harbor Point", 18, 3150), ("Laurel Commons", 24, 2890)):
        for d in (1, 3, 5):
            amt = round(units * avg / 3 * R.uniform(0.92, 1.03), 2)
            rows.append([date(y, m, d), f"DEPOSIT - RENT ROLL {b.upper()}", "", money(amt)]); bal += amt
    for nm, amt in (("FIRST COASTAL MTG LN 0041 BAYVIEW TERRACE", 21480.11), ("FIRST COASTAL MTG LN 0042 CRESTVIEW GARDENS", 24112.60),
                    ("SUMMIT CAPITAL MTG LN 7718 HARBOR POINT", 15890.44), ("SUMMIT CAPITAL MTG LN 7719 LAUREL COMMONS", 19940.08)):
        rows.append([date(y, m, 10), f"ACH DEBIT - {nm}", money(amt), ""]); bal -= amt
    pc = sum(r[2] for r in CARD[(y, m - 1) if m > 1 else (y - 1, 12)]) if (y, m) != (2024, 1) else 31250.00
    rows.append([date(y, m, 14), "ONLINE PMT - PACIFIC CREST BANK CARD -8813", money(pc), ""]); bal -= pc
    rows.append([date(y, m, 15), "ACH DEBIT - VR WELLNESS STUDIO LLC CONSULTING", money(6500), ""]); bal -= 6500
    for nm, lo, hi in (("PAYROLL - BAYLINE PAYROLL SVCS (MAINT STAFF)", 18500, 21000), ("WESTBROOK WATER DISTRICT", 3900, 6200),
                       ("PACIFIC GAS & POWER CO-OP", 2800, 5400), ("HARBORLINE INSURANCE PREMIUM", 7420, 7420), ("WESTBROOK CO TAX COLLECTOR", 0, 0)):
        if nm.startswith("WESTBROOK CO") and m not in (4, 12):
            continue
        amt = 61340.22 if nm.startswith("WESTBROOK CO") else round(R.uniform(lo, hi), 2)
        rows.append([date(y, m, R.randint(16, 26)), f"ACH DEBIT - {nm}", money(amt), ""]); bal -= amt
    dist = 12000 if (y, m) in ((2025, 5), (2025, 6)) else (15000 if R.random() < 0.4 and y == 2024 else 0)
    if dist:
        rows.append([date(y, m, 28), "TRANSFER TO CHK ...0117 GREGORY A HALE - MEMBER DISTRIBUTION", money(dist), ""]); bal -= dist
    rows.sort(key=lambda r: r[0])
    out, run = [], open_bal
    for r in rows:
        run += (float(r[3].replace(",", "")) if r[3] else 0) - (float(r[2].replace(",", "")) if r[2] else 0)
        out.append([f"{r[0]:%m/%d}", r[1], r[2], r[3], money(run)])
    body = stmt_head("FIRST COASTAL BANK", "Business Checking Statement", "HALE PROPERTIES LLC<br>Operating Account ending 2290",
                     f"{date(y, m, 1):%m/%d/%Y} - {close:%m/%d/%Y}", "Authorized signers: GREGORY A HALE, NATALIE M HALE")
    body += table(["Summary", "Amount"], [["Beginning balance", money(open_bal)], ["Ending balance", money(run)]], (1,))
    body += "<h3>Account activity</h3>" + table(["Date", "Description", "Withdrawals", "Deposits", "Balance"], out, (2, 3, 4))
    return dict(id=f"R-BANK-{y}{m:02d}", date=close.isoformat(), kind="record", author="REC",
                title=f"First Coastal Bank operating account statement, Hale Properties LLC, {close:%B %Y}", html=body)


BAYVIEW = []                                 # transfers from VR Wellness to the joint account: 61,000 total
_t = [3000, 3500, 3500, 4000, 3500, 3500, 4000, 4000, 3500, 3500, 4000, 3500, 3500, 4000, 3500, 4000]  # Mar 2024 - Jun 2025
_t[-1] += 61000 - sum(_t)                  # final transfer 6/2025 brings the total to $61,000
assert sum(_t) == 61000
VR_OUT = dict(zip([(2024, m) for m in range(3, 13)] + [(2025, m) for m in range(1, 7)], _t))


def vr_statement(y, m):
    close = eom(y, m)
    rows = [[f"{date(y, m, 15):%m/%d}", "ACH CREDIT - HALE PROPERTIES LLC CONSULTING", "", money(6500)]]
    if (y, m) in VR_OUT:
        rows.append([f"{date(y, m, 18):%m/%d}", "ONLINE TRANSFER TO BAYVIEW CREDIT UNION ...4471", money(VR_OUT[(y, m)]), ""])
    body = stmt_head("FIRST COASTAL BANK", "Business Checking Statement – Produced under Order of 11/06/2025",
                     "VR WELLNESS STUDIO LLC<br>Account ending 6604", f"{date(y, m, 1):%m/%d/%Y} - {close:%m/%d/%Y}",
                     "CONFIDENTIAL – SUBJECT TO PROTECTIVE ORDER. Limited to transactions with Hale Properties LLC, Gregory Hale, or accounts in which Gregory Hale has an interest.")
    body += "<h3>Account activity (limited per court order)</h3>" + table(["Date", "Description", "Withdrawals", "Deposits"], rows, (2, 3))
    return dict(id=f"R-VR-{y}{m:02d}", date=close.isoformat(), kind="record", author="REC",
                title=f"VR Wellness Studio LLC statement (subpoenaed), {close:%B %Y}", html=body)


def bayview_statements():
    out, bal = [], 0.0
    ms = [(2024, m) for m in range(3, 13)] + [(2025, m) for m in range(1, 12)]
    for y, m in ms:
        close = eom(y, m)
        rows = []
        if (y, m) == (2024, 3):
            rows.append([f"{date(y, m, 12):%m/%d}", "ACCOUNT OPENED - JOINT SAVINGS", "", "25.00"]); bal += 25
        if (y, m) in VR_OUT:
            rows.append([f"{date(y, m, 19):%m/%d}", "TRANSFER IN FROM FIRST COASTAL ...6604 VR WELLNESS", "", money(VR_OUT[(y, m)])]); bal += VR_OUT[(y, m)]
        if (y, m) == (2024, 3):
            pass
        intr = round(bal * 0.0009, 2)
        if (y, m) == (2025, 11):
            intr = round(61840.00 - bal, 2)
        rows.append([f"{close:%m/%d}", "DIVIDEND EARNED", "", money(intr)]); bal += intr
        body = stmt_head("BAYVIEW CREDIT UNION", "Savings Statement – Produced under Subpoena", "VANESSA ROYCE and GREGORY A HALE, JOINT<br>Share Savings ending 4471",
                         f"{date(y, m, 1):%m/%d/%Y} - {close:%m/%d/%Y}", "Mailing address: 1540 Vista Grande Avenue, Laurel Bay, CA 94902")
        body += table(["Date", "Description", "Withdrawals", "Deposits"], rows, (2, 3))
        body += table(["Ending balance", ""], [[money(bal), ""]], ())
        out.append(dict(id=f"R-BAY-{y}{m:02d}", date=close.isoformat(), kind="record", author="REC",
                        title=f"Bayview Credit Union joint savings statement (subpoenaed), {close:%B %Y}", html=body))
    return out


def note_and_history():
    note = ("<div class='bk'><div class='bn'>PROMISSORY NOTE</div><div>$1,200,000.00 &nbsp;&nbsp; Crestview, California &nbsp;&nbsp; March 4, 2011</div></div>"
            "<p>FOR VALUE RECEIVED, the undersigned, GREGORY A. HALE and NATALIE M. HALE, husband and wife (\"Borrowers\"), jointly and severally promise to pay to RICHARD HALE and ELEANOR HALE, "
            "Trustees of the Hale Family Trust dated May 1, 1998 (\"Lenders\"), the principal sum of One Million Two Hundred Thousand Dollars ($1,200,000.00), with interest on the unpaid principal at the rate of four percent (4%) per annum.</p>"
            "<p>1. Payments. Principal and interest shall be payable in monthly installments of $12,149.42 beginning April 1, 2012, and continuing until paid in full. Payments may be made from the accounts of Hale Properties LLC on behalf of Borrowers.</p>"
            "<p>2. Prepayment. Borrowers may prepay all or part of the principal at any time without penalty.</p>"
            "<p>3. Default. If any installment is not paid within thirty days after it is due, the entire unpaid principal and accrued interest shall become immediately due at the option of the holder.</p>"
            "<p>4. Governing law. This note shall be governed by the laws of the State of California.</p>"
            "<p>Borrowers: ______________________ GREGORY A. HALE &nbsp;&nbsp;&nbsp; ______________________ NATALIE M. HALE</p>")
    rows, bal, d = [], 1200000.00, date(2012, 4, 1)
    while bal > 0.01:
        intr = round(bal * 0.04 / 12, 2)
        pay = 12149.42 if d < date(2019, 8, 1) else round(bal + intr, 2)
        prin = round(pay - intr, 2); bal = round(bal - prin, 2)
        rows.append([f"{d:%m/%d/%Y}", "First Coastal ...2290 (Hale Properties LLC)", money(pay), money(intr), money(prin), money(max(bal, 0))])
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        if d > date(2019, 8, 30):
            break
    rows[-1][0] = "08/30/2019"
    hist = ("<div class='bk'><div class='bn'>HALE FAMILY TRUST</div><div>Payment history – Note dated March 4, 2011</div></div>" +
            table(["Date", "Paid from", "Payment", "Interest", "Principal", "Balance"], rows, (2, 3, 4, 5)) +
            "<p><b>PAID IN FULL 08/30/2019.</b></p>")
    return [dict(id="R-NOTE", date="2011-03-04", kind="record", author="REC", title="Promissory note, $1,200,000, March 4, 2011", html=note),
            dict(id="R-NOTEHIST", date="2019-08-30", kind="record", author="REC", title="Payment history of the 2011 note, 2012-2019", html=hist)]


def meridian_schedules():
    gf = sorted([r for k in CARD for r in CARD[k] if r[3] == "gf"], key=lambda r: r[0])
    rows1 = [[f"{r[0]:%m/%d/%Y}", r[1], "-8821 (G. Hale)", money(r[2])] for r in gf]
    s2 = ("<div class='bk'><div class='bn'>MERIDIAN FORENSIC ACCOUNTING</div><div>Schedule 2 – Non-business charges, Hale Properties LLC business card, Jan 2024 – Jun 2025</div></div>"
          "<p>Prepared at the request of counsel. Attorney work product. Each charge below was reviewed against the property ledgers, vendor files and lease files of Hale Properties LLC; none relates to the operation of the four buildings.</p>" +
          table(["Date", "Merchant", "Card", "Amount"], rows1 + [["", "<b>Total</b>", "", f"<b>{money(sum(r[2] for r in gf))}</b>"]], (3,)))
    rows3 = [[f"{date(y, m, 15):%m/%d/%Y}", "ACH to VR Wellness Studio LLC, memo 'consulting'", money(6500), "No invoice, contract or work product located"] for y, m in MONTHS]
    s3 = ("<div class='bk'><div class='bn'>MERIDIAN FORENSIC ACCOUNTING</div><div>Schedule 3 – Payments to VR Wellness Studio LLC</div></div>" +
          table(["Date", "Transaction", "Amount", "Support found"], rows3 + [["", "<b>Total</b>", "<b>117,000.00</b>", ""]], (2,)))
    by_m = [[f"{date(y, m, 1):%b %Y}", money(sum(r[2] for r in CARD[(y, m)] if r[3] == 'gf')), "6,500.00",
             money(sum(r[2] for r in CARD[(y, m)] if r[3] == 'gf') + 6500)] for y, m in MONTHS]
    s4 = ("<div class='bk'><div class='bn'>MERIDIAN FORENSIC ACCOUNTING</div><div>Schedule 4 – Summary by month</div></div>" +
          table(["Month", "Card charges", "VR Wellness", "Total"], by_m + [["<b>Total</b>", "<b>70,400.00</b>", "<b>117,000.00</b>", "<b>187,400.00</b>"]], (1, 2, 3)))
    s1 = ("<div class='bk'><div class='bn'>MERIDIAN FORENSIC ACCOUNTING</div><div>Schedule 1 – Tracing of the 2011 advance</div></div>"
          "<p>Source of the $1,200,000 deposited to First Coastal ...2290 on March 7, 2011: wire from the Hale Family Trust. Documented by promissory note dated March 4, 2011, signed by both spouses as borrowers.</p>" +
          table(["Period", "Payments on the note", "Paid from", "Character of funds"],
                [["04/2012 – 12/2014", money(12149.42 * 33), "Operating account (rents)", "Community"], ["01/2015 – 12/2017", money(12149.42 * 36), "Operating account (rents)", "Community"],
                 ["01/2018 – 08/2019", "Balance and payoff", "Operating account (rents)", "Community"]], (1,)) +
          "<p>Conclusion: the note was repaid in full from community rents by August 30, 2019. The advance was a loan to the community, not a separate property contribution.</p>")
    dist = [["05/28/2025", "Transfer to CHK ...0117 Gregory A Hale - member distribution", "12,000.00", "After order of 04/24/2025 prohibiting distributions"],
            ["06/28/2025", "Transfer to CHK ...0117 Gregory A Hale - member distribution", "12,000.00", "After order of 04/24/2025 prohibiting distributions"]]
    s5 = ("<div class='bk'><div class='bn'>MERIDIAN FORENSIC ACCOUNTING</div><div>Schedule 5 – Distributions after the April 24, 2025 order</div></div>" +
          table(["Date", "Transaction", "Amount", "Note"], dist, (2,)))
    return [dict(id="R-MFA-S1", date="2025-08-08", kind="record", author="REC", title="Meridian Schedule 1 - Tracing of the 2011 advance", html=s1),
            dict(id="R-MFA-S2", date="2025-08-08", kind="record", author="REC", title="Meridian Schedule 2 - Non-business card charges", html=s2),
            dict(id="R-MFA-S3", date="2025-08-08", kind="record", author="REC", title="Meridian Schedule 3 - Payments to VR Wellness", html=s3),
            dict(id="R-MFA-S4", date="2025-08-08", kind="record", author="REC", title="Meridian Schedule 4 - Summary by month", html=s4),
            dict(id="R-MFA-S5", date="2025-08-08", kind="record", author="REC", title="Meridian Schedule 5 - Distributions after court order", html=s5)]


def meridian_invoices():
    out = []
    for no, d, amt, rows in (("2025-061", "2025-06-30", 15000.00, [("L. Hsu, CPA, CFF (Principal)", 18.5, 495), ("J. Moreno, CPA (Manager)", 11.0, 325), ("Staff analyst", 6.2, 185)]),
                             ("2025-114", "2025-11-25", 28400.00, [("L. Hsu, CPA, CFF (Principal)", 31.0, 495), ("J. Moreno, CPA (Manager)", 26.5, 325), ("Staff analyst", 26.8, 185)]),
                             ("2025-139", "2025-12-15", 19600.00, [("L. Hsu, CPA, CFF (Principal)", 22.0, 495), ("J. Moreno, CPA (Manager)", 17.0, 325), ("Staff analyst", 16.3, 185)])):
        t = [[n, f"{h:.1f}", money(r), money(h * r)] for n, h, r in rows]
        tot = sum(h * r for _, h, r in rows)
        body = (f"<div class='bk'><div class='bn'>MERIDIAN FORENSIC ACCOUNTING</div><div>Invoice {no} &nbsp; {d}</div></div>"
                f"<p>Client: Natalie Hale, c/o counsel. Matter: In re Marriage of Hale.</p>" + table(["Professional", "Hours", "Rate", "Amount"], t, (1, 2, 3)) +
                f"<p><b>Total professional fees: {money(tot)}</b></p><p>Amount due this invoice: <b>{money(amt)}</b>{' (retainer)' if no == '2025-061' else ''}</p>")
        out.append(dict(id=f"R-MFA-INV{no[-3:]}", date=d, kind="record", author="REC", title=f"Meridian Forensic Accounting invoice {no}", html=body))
    return out


def appraisal_and_rents():
    comps = [["123 Crestview Heights Dr", "06/2025", "3,610", "1999", "2,795,000"], ["77 Summit Ridge Ct", "08/2025", "3,380", "2004", "2,720,000"],
             ["15 Crestview Heights Dr", "09/2025", "3,450", "2001", "2,760,000"]]
    pv = ("<div class='bk'><div class='bn'>PACIFIC VALUATION</div><div>Appraisal Report – 418 Laurel Crest Drive (prepared for Petitioner)</div></div>"
          "<p>Effective date: October 15, 2025. Opinion of market value: <b>$2,650,000</b>.</p>" +
          table(["Comparable", "Sale date", "Sq. ft.", "Built", "Sale price"], comps, (2, 3, 4)) +
          "<p>Adjustments: none required for condition. The subject is in average condition consistent with the comparables.</p>")
    units = []
    for b, n, avg in (("Bayview Terrace", 24, 2650), ("Crestview Gardens", 30, 2480), ("Harbor Point", 18, 3150), ("Laurel Commons", 24, 2890)):
        for u in range(1, n + 1):
            units.append([b, f"{100 * (1 + (u - 1) // 8) + (u - 1) % 8 + 1}", R.choice(["1 BR", "2 BR", "2 BR", "3 BR"]),
                          money(round(avg * R.uniform(0.85, 1.15), -1)), R.choice(["Occupied"] * 9 + ["Vacant"]), f"{R.randint(1, 12):02d}/{R.choice([2023, 2024, 2025])}"])
    rr = ("<div class='bk'><div class='bn'>SUMMIT COMMERCIAL APPRAISAL</div><div>Addendum C – Rent rolls, four buildings, as of December 1, 2025</div></div>" +
          table(["Building", "Unit", "Type", "Monthly rent", "Status", "Lease start"], units, (3,)))
    sm = ("<div class='bk'><div class='bn'>SUMMIT COMMERCIAL APPRAISAL</div><div>Appraisal Summary – Hale Properties LLC, four apartment buildings</div></div>"
          "<p>Effective date: December 1, 2025. Prepared for Respondent's counsel.</p>" +
          table(["Building", "Units", "Net operating income", "Cap rate", "Value"],
                [["Bayview Terrace", "24", "235,400", "5.4%", "4,360,000"], ["Crestview Gardens", "30", "258,900", "5.6%", "4,620,000"],
                 ["Harbor Point", "18", "178,200", "5.2%", "3,430,000"], ["Laurel Commons", "24", "131,700", "5.5%", "2,390,000"],
                 ["<b>Total</b>", "<b>96</b>", "", "", "<b>14,800,000</b>"]], (1, 2, 3, 4)))
    return [dict(id="R-PV-APPR", date="2025-10-20", kind="record", author="REC", title="Pacific Valuation appraisal of the residence (Petitioner)", html=pv),
            dict(id="R-SCA-SUM", date="2025-12-05", kind="record", author="REC", title="Summit Commercial Appraisal summary, four buildings", html=sm),
            dict(id="R-SCA-RR", date="2025-12-05", kind="record", author="REC", title="Summit Commercial Appraisal rent rolls (Addendum C)", html=rr)]


def all_records():
    recs = [card_statement(y, m) for y, m in MONTHS] + [bank_statement(y, m) for y, m in MONTHS] + [vr_statement(y, m) for y, m in MONTHS]
    recs += bayview_statements() + note_and_history() + meridian_schedules() + meridian_invoices() + appraisal_and_rents() + extra_records() + fight_records()
    return recs


REC_CSS = """@page{size:Letter;margin:60pt 44pt 54pt 44pt} body{font-family:'Liberation Sans',Arial,sans-serif;font-size:8.4pt;color:#111}
.bk{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2pt solid #333;padding-bottom:4pt;margin-bottom:8pt}
.bn{font-size:15pt;font-weight:bold;letter-spacing:.06em} .sm{display:flex;justify-content:space-between;margin-bottom:8pt}
table.st{border-collapse:collapse;width:100%;margin:4pt 0 8pt} table.st th{background:#e6e6e6;text-align:left;padding:2pt 4pt;font-size:7.8pt}
table.st td{padding:1.6pt 4pt;border-bottom:.4pt solid #ccc} .r{text-align:right;white-space:nowrap} h3{font-size:9pt;margin:8pt 0 2pt} p{margin:0 0 6pt}"""


def extra_records():
    """School records, the prep school acceptance, tax return summaries and the vocational report."""
    grades = [["Mathematics (Accelerated)", "A", "A", "Excellent problem solver; ready for Algebra I"], ["English Language Arts", "A-", "A", "Strong reader"],
              ["Science", "A", "A-", "Science fair finalist"], ["Social Studies", "B+", "A-", ""], ["Religion", "A", "A", ""], ["Spanish", "B+", "B+", ""],
              ["Physical Education", "A", "A", ""], ["Music", "A", "A", "Choir"]]
    sb = ("<div class='bk'><div class='bn'>ST. BRIGID CATHOLIC SCHOOL</div><div>Progress Report 2024–2025 – Olivia Hale, Grade 6</div></div>" +
          table(["Subject", "Trimester 1", "Trimester 2", "Teacher comment"], grades) +
          "<p>Attendance: 2 absences, 0 tardies. Olivia is a kind and focused student and a leader in her class. Parent conferences attended by: Mrs. Hale (11/14/2024), Mrs. Hale (03/06/2025).</p>"
          "<div class='bk' style='margin-top:20pt'><div class='bn'>ST. BRIGID CATHOLIC SCHOOL</div><div>Progress Report 2024–2025 – Sophie Hale, Grade 5</div></div>" +
          table(["Subject", "Trimester 1", "Trimester 2", "Teacher comment"], [[g[0].replace(" (Accelerated)", ""), "A-", "A", ""] for g in grades]) +
          "<p>Attendance: 4 absences, 1 tardy. Sophie is cheerful and curious.</p>"
          "<p style='margin-top:16pt'>To whom it may concern: Olivia and Sophie Hale have been enrolled at St. Brigid since kindergarten. Olivia has been placed in our accelerated mathematics track since grade 5. "
          "Tuition for 2025–2026 is $9,850 per student. – Sr. Margaret Doyle, Principal, September 30, 2025</p>")
    prep = ("<div class='bk'><div class='bn'>WESTBROOK PREPARATORY ACADEMY</div><div>Office of Admission</div></div>"
            "<p>October 6, 2025</p><p>Dear Mr. Hale,</p><p>We are pleased to offer admission to Olivia for Grade 7 and to Sophie for Grade 6 for the 2026–2027 school year. "
            "Enrollment contracts and a non-refundable deposit of $5,000 per student are due by December 1, 2025.</p>" +
            table(["2026–2027 tuition and fees", "Per student"], [["Tuition", "42,400.00"], ["Technology fee", "1,250.00"], ["Activity fee", "900.00"], ["Transportation (optional)", "2,800.00"],
                                                          ["Total", "47,350.00"]], (1,)) + "<p>Sincerely, Office of Admission</p>")
    tax = ("<div class='bk'><div class='bn'>HARRIS & LOWE CPAs</div><div>Federal return summaries prepared for the Hale household</div></div>" +
           table(["Line", "2023 (joint)", "2024 (joint)"], [["Wages and commissions – Natalie (Schedule C, real estate)", "131,880", "140,214"],
                                                             ["Rental real estate – Hale Properties LLC (Schedule E, K-1)", "1,226,410", "1,311,906"],
                                                             ["Interest and dividends", "18,422", "21,055"], ["Gifts received (not reported; Forms 709 filed by donors)", "180,000", "180,000"],
                                                             ["Adjusted gross income", "1,341,902", "1,436,515"], ["Total tax", "402,118", "437,280"]], (1, 2)) +
           "<p>Note: Hale Properties LLC is taxed as a partnership; both spouses are listed as members on the 2023 and 2024 Schedules K-1, each 50%.</p>")
    voc = ("<div class='bk'><div class='bn'>SANDRA MILLS, M.S., CRC</div><div>Vocational Evaluation – Gregory Alan Hale (Fam. Code § 4331)</div></div>"
           "<p>Date of report: January 5, 2026. Evaluation conducted December 22, 2025, by order of the Court.</p>"
           "<h3>Background</h3><p>Mr. Hale is 44, holds a B.A. in Economics, and reports no employment since 2010. Since 2011 he has managed the finances of Hale Properties LLC, "
           "including lender relationships, refinancing of four loans, budgeting for 96 units, and review of monthly financial statements.</p>"
           "<h3>Testing</h3>" + table(["Instrument", "Result"], [["Wonderlic Personnel Test", "Above average (78th percentile)"], ["Career interest inventory", "Enterprising / Conventional"],
                                                           ["Computer skills", "Proficient: spreadsheets, property management software"]]) +
           "<h3>Labor market survey</h3>" + table(["Position", "Employer type", "Salary range"], [["Commercial property manager", "REIT / management company", "$118,000 – $135,000"],
                                                                                  ["Asset manager, multifamily", "Investment firm", "$125,000 – $160,000"],
                                                                                  ["Real estate analyst", "Lender / brokerage", "$85,000 – $105,000"]]) +
           "<h3>Opinion</h3><p>Mr. Hale has both the ability and the opportunity to work. He could obtain employment as a commercial property manager within three to six months at $118,000 to $135,000 per year.</p>")
    return [dict(id="R-SCHOOL", date="2025-09-30", kind="record", author="REC", title="St. Brigid progress reports and principal's letter", html=sb),
            dict(id="R-PREP", date="2025-10-06", kind="record", author="REC", title="Westbrook Preparatory Academy admission letter and tuition", html=prep),
            dict(id="R-TAX", date="2025-03-01", kind="record", author="REC", title="Federal return summaries, 2023 and 2024", html=tax),
            dict(id="R-VOC", date="2026-01-05", kind="record", author="REC", title="Vocational evaluation of Gregory Hale", html=voc)]


def fight_records():
    log = []
    ev = dict(zip(range(2012, 2025), [2, 3, 2, 1, 3, 2, 4, 2, 3, 2, 3, 2, 2]))
    for y in range(2012, 2025):
        log.append([str(y), f"{R.randint(8, 16)}", f"{ev[y]}", f"{R.randint(180, 260)}", f"{R.randint(1180, 1420):,}", f"{R.randint(1700, 1950):,}"])
    lg = ("<div class='bk'><div class='bn'>RENTLEDGER – USER ACTIVITY</div><div>Management log summary, user N. Hale, Hale Properties LLC</div></div>" +
          table(["Year", "Units turned over", "Evictions", "Work orders approved", "Hours logged (buildings)", "Hours (real estate, calendar)"], log, (1, 2, 3, 4, 5)) +
          "<p>Source: RentLedger audit log (logins, work orders, lease signatures, rent postings) and Google Calendar export for natalie.hale.realtor. User G. Hale: 14 logins, 2012–2024; 0 work orders; 0 leases signed.</p>")
    cm = ("<div class='bk'><div class='bn'>COLDWELL RIDGE REALTY</div><div>Annual commission statements – Natalie Hale, agent #44871</div></div>" +
          table(["Year", "Closed transactions", "Gross commission income", "Brokerage split", "Net to agent"],
                [["2023", "27", "219,812", "87,932", "131,880"], ["2024", "29", "233,690", "93,476", "140,214"]], (1, 2, 3, 4)))
    tn = ("<div class='bk'><div class='bn'>CORRESPONDENCE</div><div>Sample tenant and lender correspondence addressed to Natalie Hale, 2016–2024</div></div>" +
          table(["Date", "From", "Subject", "Excerpt"],
                [["03/02/2016", "Tenant, Bayview Terrace #204", "Leak under sink", "Natalie, thank you for sending Luis so fast."],
                 ["11/19/2017", "First Coastal Bank, loan servicing", "Annual operating statement", "Ms. Hale, we received the rent rolls and operating report for Crestview Gardens."],
                 ["06/07/2018", "Summit Capital, underwriting", "Refinance - Crestview Gardens", "Natalie, please send the trailing twelve months by Friday."],
                 ["01/14/2020", "Tenant, Harbor Point #112", "Rent payment plan", "Thank you for working with us on the payment plan."],
                 ["09/03/2021", "Westbrook Code Enforcement", "Inspection - Laurel Commons", "Ms. Hale, the reinspection is confirmed for 9/10."],
                 ["04/22/2023", "Tenant, Laurel Commons #301", "Move-out walkthrough", "See you at 7 a.m. Saturday for the walkthrough."],
                 ["10/30/2024", "First Coastal Bank, loan servicing", "Insurance renewal", "Ms. Hale, please provide the renewed certificate."]]))
    rb1 = ("<div class='bk'><div class='bn'>PACIFIC VALUATION</div><div>Rebuttal – Review of Westbrook Appraisal Group report</div></div>"
           "<p>The Westbrook report understates value by restricting comparables to Laurel Crest Drive, where only two sales closed in 2025. Its condition adjustments are excessive. Our opinion of $2,650,000 is unchanged.</p>")
    rb2 = ("<div class='bk'><div class='bn'>WESTBROOK APPRAISAL GROUP</div><div>Rebuttal – Review of Pacific Valuation report</div></div>"
           "<p>Pacific Valuation's comparables are 12 to 17 years newer, average 6% larger, and are in a gated community with private amenities. No adjustment was made for the subject's 1987 roof (replacement bid $48,500), original kitchen, or pool equipment (bid $14,200). Our opinion of $2,300,000 is unchanged.</p>")
    return [dict(id="R-LOG", date="2025-12-20", kind="record", author="REC", title="RentLedger management log summary, N. Hale, 2012-2024", html=lg),
            dict(id="R-COMM", date="2025-03-01", kind="record", author="REC", title="Coldwell Ridge commission statements 2023-2024", html=cm),
            dict(id="R-TENANT", date="2025-12-20", kind="record", author="REC", title="Tenant and lender correspondence addressed to Natalie Hale", html=tn),
            dict(id="R-RB1", date="2025-12-08", kind="record", author="REC", title="Pacific Valuation rebuttal report", html=rb1),
            dict(id="R-RB2", date="2025-12-15", kind="record", author="REC", title="Westbrook Appraisal Group rebuttal report", html=rb2)]
