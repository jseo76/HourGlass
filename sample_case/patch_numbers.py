import os
"""Write the invoice-derived figures into the documents that quote them (Linden's demand, the fee request)."""
import json, re
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "out", "tmp")
os.makedirs(TMP, exist_ok=True)
L = json.load(open(os.path.join(HERE, "out/billing.json"))); E = L["entries"]
lf = L["ledger"]["LF"]["invoices"]
aug = [i for i in lf if i["date"] == "2025-08-31"][0]["balance"]
inc = sum(r["amount"] for r in E if r["firm"] in ("LF", "RP") and r["date"] <= "2025-11-14")
paid = 7500 + 5000 + 25000
for f in ("LF", "RP"):
    for i in L["ledger"][f]["invoices"]:
        for r in i["received"]:
            if r[0] <= "2025-11-14" and r[3] in ("pay", "trustpay"):
                paid += r[2]
A, P, I = f"${aug:,.2f}", f"${paid:,.2f}", f"${inc:,.2f}"
for fn in ("docs_w1.py", "docs_w2.py"):
    s = open(fn).read()
    s = re.sub(r"outstanding balance of \$[\d,]+\.\d\d", f"outstanding balance of {A}", s)
    s = re.sub(r"Respondent has paid \$[\d,.]+ in fees, costs and trust deposits", f"Respondent has paid {P} in fees, costs and trust deposits", s)
    s = re.sub(r"Fees, costs and trust deposits paid to date: \$[\d,.]+\. Fees and costs incurred to date: \$[\d,.]+\.",
               f"Fees, costs and trust deposits paid to date: {P}. Fees and costs incurred to date: {I}.", s)
    open(fn, "w").write(s)
print("Linden balance", A, "paid", P, "incurred", I)
