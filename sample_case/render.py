"""Render every sample document to PDF: California pleading paper, simplified Judicial Council forms,
emails, letters, memos, expert reports and court orders. Every page carries a SAMPLE banner."""
import html, os, re, sys
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
import pymupdf
from playwright.sync_api import sync_playwright
from facts import COURT, CASE_NO, H, W, FIRMS, SAMPLE, COURT_ADDR
import docs_h, docs_w1, docs_w2, docs_more, docs_kids, records
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "out", "tmp")
os.makedirs(TMP, exist_ok=True)

OUT = os.path.join(HERE, "out/documents")
INV = os.path.join(HERE, "out/invoices")
os.makedirs(OUT, exist_ok=True)
RECS = records.all_records() + docs_kids.RECS
ALL = RECS + docs_h.DOCS + docs_w1.DOCS + docs_w2.DOCS + docs_more.DOCS + docs_kids.DOCS
BYID = {d["id"]: d for d in ALL}
e = html.escape
LH = 666 / 28                       # 28 numbered lines between 72pt and 738pt


def fmt(t):
    return e(t)


def nice_date(s):
    y, m, d = map(int, s.split("-"))
    return date(y, m, d).strftime(f"%B {d}, %Y")


def blocks(body, pleading=False):
    out = []
    for b in body:
        if b.startswith("## "):
            out.append(f"<p class='h'>{fmt(b[3:])}</p>")
        elif b.startswith("### "):
            out.append(f"<p class='sh'>{fmt(b[4:])}</p>")
        elif b.startswith("> "):
            out.append(f"<p class='bq'>{fmt(b[2:])}</p>")
        else:
            out.append(f"<p class='{'pl' if pleading else 'p'}'>{fmt(b)}</p>")
    return "".join(out)


BASE = """body{margin:0;color:#000} p{margin:0}
.banner{position:fixed;top:-46pt;left:0;right:0;text-align:center;font:bold 8pt 'Liberation Sans',Arial,sans-serif;color:#b00020;letter-spacing:.04em}"""

PLEAD_CSS = f"""@page{{size:Letter;margin:72pt 43pt 54pt 108pt}}
body{{font-family:'Liberation Serif','Times New Roman',serif;font-size:12pt}}
p.pl{{line-height:{LH:.3f}pt;text-indent:.5in}} p.h{{line-height:{LH:.3f}pt;text-align:center;font-weight:bold}}
p.sh{{line-height:{LH:.3f}pt;font-weight:bold}} p.bq{{line-height:{LH/2:.3f}pt;margin:0 .6in {LH/2:.3f}pt;font-style:italic}}
p.s{{line-height:{LH/2:.3f}pt}} p.c{{text-align:center;line-height:{LH/2:.3f}pt;font-weight:bold}}
table.cap{{border-collapse:collapse;width:100%;margin:{LH/2:.3f}pt 0 {LH:.3f}pt}} table.cap td{{vertical-align:top;line-height:{LH/2:.3f}pt;padding:0}}
table.cap td.l{{width:44%;border-bottom:1pt solid #000;padding-bottom:6pt}} table.cap td.m{{width:4%}} table.cap td.r{{padding-left:8pt}}
.pos{{page-break-before:always}}"""


def attorney_block(firm, party, partyname=None):
    f = FIRMS[firm]
    n, sbn, em = f["signer"]
    lines = [f"{n} ({sbn})", f["name"], *f["addr"].split(", ", 1), f"Telephone: {f['phone']}", f"Email: {em}", "",
             partyname or f"Attorneys for {party} {H if party == 'Petitioner' else W}"]
    return "".join(f"<p class='s'>{e(x) or '&nbsp;'}</p>" for x in lines)


def caption(title, hearing=None):
    left = [f"In re the Marriage of:", "", f"Petitioner: {H},", "", "and", "", f"Respondent: {W}."]
    right = [f"Case No. {CASE_NO}", "", *[f"<b>{e(t)}</b>" for t in title], ""]
    if hearing:
        right += [e(x) for x in hearing.split(" | ")]
    n = max(len(left), len(right))
    left += [""] * (n - len(left)); right += [""] * (n - len(right))
    return ("<table class='cap'><tr><td class='l'>" + "<br>".join(e(x) or "&nbsp;" for x in left) + "</td><td class='m'>" +
            "<br>".join([")"] * n) + "</td><td class='r'>" + "<br>".join(x or "&nbsp;" for x in right) + "</td></tr></table>")


def signature(d):
    f = FIRMS[d["author"]]
    out = []
    if d.get("decl"):
        out.append("<p class='pl'>I declare under penalty of perjury under the laws of the State of California that the foregoing is true and correct.</p>")
        out.append(f"<p class='pl'>Dated: {nice_date(d['date'])}</p>")
        out += [f"<p class='s' style='margin-left:3.2in'>{x}</p>" for x in ["&nbsp;", "______________________________", e(d["decl"]), "Declarant"]]
    else:
        out.append(f"<p class='pl'>Dated: {nice_date(d['date'])}</p>")
        out += [f"<p class='s' style='margin-left:3.2in'>{x}</p>" for x in
                ["&nbsp;", e(f["name"]), "&nbsp;", "By: ______________________________", e(f["signer"][0]),
                 e(d.get("partyname") or f"Attorneys for {d['party']}")]]
    return "".join(out)


def proof_of_service(d):
    f = FIRMS[d["author"]]
    other = "Brent Calder, Calder & Voss LLP, bcalder@caldervoss.example" if f["side"] != "H" else \
        ("Martin Linden, Linden Family Law, PC, mlinden@lindenfamilylaw.example" if d["date"] < "2025-09-09" else
         "Diana Reyes, Reyes Prescott LLP, dreyes@reyesprescott.example")
    txt = [f"I am employed in the County of Westbrook, State of California. I am over the age of 18 and not a party to this action. My business address is {f['addr']}.",
           f"On {nice_date(d['date'])}, I served the foregoing document on the interested parties in this action by electronic service, pursuant to Code of Civil Procedure section 1010.6, to: {other}.",
           "I declare under penalty of perjury under the laws of the State of California that the foregoing is true and correct."]
    return ("<div class='pos'><p class='c'>PROOF OF SERVICE</p><p class='s'>&nbsp;</p>" +
            "".join(f"<p class='pl'>{e(t)}</p>" for t in txt) +
            f"<p class='s' style='margin-left:3.2in'>&nbsp;</p><p class='s' style='margin-left:3.2in'>______________________________</p>"
            f"<p class='s' style='margin-left:3.2in'>{e(list(f['people'].values())[-1][0] if f['people'] else f['signer'][0])}</p></div>")


def pleading_html(d):
    parts = []
    if not d.get("nocaption"):
        parts.append(attorney_block(d["author"], d["party"], d.get("partyname")))
        parts.append("<p class='s'>&nbsp;</p>")
        parts.append(f"<p class='c'>{e(COURT)}</p>")
        parts.append(caption(d["title"], d.get("hearing")))
    parts.append(blocks(d["body"], pleading=True))
    if not d.get("nocaption"):
        parts.append(signature(d))
        parts.append(proof_of_service(d))
    else:
        parts.append("<p class='pl'>&nbsp;</p>")
        for who in (H, W):
            parts += [f"<p class='s'>Dated: ________________</p>", "<p class='s'>&nbsp;</p>",
                      "<p class='s' style='margin-left:3.2in'>______________________________</p>", f"<p class='s' style='margin-left:3.2in'>{e(who)}</p>", "<p class='s'>&nbsp;</p>"]
    return PLEAD_CSS, "".join(parts)


FORM_CSS = """@page{size:Letter;margin:72pt 50pt 60pt 50pt}
body{font-family:'Liberation Sans',Arial,sans-serif;font-size:8.5pt}
.ftop{display:flex;border:1pt solid #000} .ftop div{padding:4pt 6pt} .ftop .a{flex:1.4;border-right:1pt solid #000} .ftop .b{flex:1}
.fv{font-family:'Liberation Mono','Courier New',monospace;font-size:9pt}
.fno{float:right;font-weight:bold;font-size:11pt} .ftitle{border:1pt solid #000;border-top:0;padding:6pt;text-align:center;font-weight:bold;font-size:11pt}
.item{border:1pt solid #000;border-top:0;padding:5pt 6pt} .item .lab{margin-bottom:2pt}
.fsig{margin-top:14pt;display:flex;justify-content:space-between} .foot{position:fixed;bottom:-30pt;left:0;right:0;font-size:7pt;display:flex;justify-content:space-between}"""


def form_html(d):
    f = FIRMS.get(d["author"])
    n, sbn, em = f["signer"]
    atty = f"{n} (SBN {sbn.split()[-1]})<br>{e(f['name'])}<br>{e(f['addr'])}<br>TELEPHONE NO.: {f['phone']}<br>EMAIL: {em}<br>ATTORNEY FOR: {d['party']}"
    top = (f"<div class='ftop'><div class='a'>ATTORNEY OR PARTY WITHOUT ATTORNEY (Name, State Bar number, and address):<br><span class='fv'>{atty}</span>"
           f"<br><br>SUPERIOR COURT OF CALIFORNIA, COUNTY OF <span class='fv'>WESTBROOK</span><br>STREET ADDRESS: <span class='fv'>{e(COURT_ADDR)}</span>"
           f"<br><br>PETITIONER: <span class='fv'>{H}</span><br>RESPONDENT: <span class='fv'>{W}</span></div>"
           f"<div class='b'><span class='fno'>{d['form_no']}</span>FOR COURT USE ONLY<br><br><br><br>CASE NUMBER:<br><span class='fv'>{CASE_NO}</span></div></div>")
    items = "".join(f"<div class='item'><div class='lab'>{e(l)}</div><div class='fv'>{e(v)}</div></div>" for l, v in d["items"])
    sig = ""
    if d.get("sign"):
        who = {"Petitioner": "GREGORY ALAN HALE", "Respondent": "NATALIE MARIE HALE"}[d["party"]]
        sig = (f"<div class='fsig'><div>Date: <span class='fv'>{d['date'][5:7]}/{d['date'][8:]}/{d['date'][:4]}</span><br><span class='fv'>{who}</span><br>(TYPE OR PRINT NAME)</div>"
               f"<div>______________________________<br>(SIGNATURE OF {d['party'].upper()})</div></div>"
               "<p style='margin-top:8pt'>I declare under penalty of perjury under the laws of the State of California that the foregoing is true and correct.</p>")
    foot = f"<div class='foot'><span>Simplified sample of Judicial Council form {d['form_no']}</span><span>{e(d['form_title'])}</span></div>"
    return FORM_CSS, top + f"<div class='ftitle'>{e(d['form_title'])}</div>" + items + sig + foot


LET_CSS = """@page{size:Letter;margin:72pt 72pt 64pt 72pt}
body{font-family:'Liberation Serif','Times New Roman',serif;font-size:12pt;line-height:1.35}
.lh{text-align:center;border-bottom:1.5pt solid #000;padding-bottom:6pt;margin-bottom:18pt}
.lh .n{font-size:16pt;font-weight:bold;letter-spacing:.08em} .lh .a{font-size:9.5pt}
p.p{margin:0 0 10pt} p.h{font-weight:bold;margin:8pt 0 6pt;text-align:left} p.sh{font-weight:bold;margin:6pt 0 4pt}
.meta p{margin:0} .re{margin:12pt 0 12pt;font-weight:bold}
.mh{border-bottom:1pt solid #000;margin-bottom:14pt;padding-bottom:6pt} .mh p{margin:0 0 3pt}"""


def letterhead(name, addr, phone):
    return f"<div class='lh'><div class='n'>{e(name)}</div><div class='a'>{e(addr)} &nbsp;|&nbsp; {e(phone)}</div></div>"


def letter_html(d):
    f = FIRMS[d["author"]]
    h = letterhead(f["name"], f["addr"], f["phone"])
    h += f"<p class='p'>{nice_date(d['date'])}</p><div class='meta'>" + "".join(f"<p>{e(x)}</p>" for x in d["to"]) + "</div>"
    h += f"<p class='re'>Re: {e(d['re'])}</p>" + blocks(d["body"])
    h += f"<p class='p'>Very truly yours,</p><p class='p'>{e(f['name'])}</p><p class='p'>&nbsp;</p><p class='p'>{e(d['sign'])}</p>"
    return LET_CSS, h


def memo_html(d):
    f = FIRMS[d["author"]]
    h = letterhead(f["name"], f["addr"], f["phone"]) + "<p class='h' style='text-align:center'>MEMORANDUM – PRIVILEGED AND CONFIDENTIAL</p><div class='mh'>"
    h += "".join(f"<p><b>{k}:</b> {e(v)}</p>" for k, v in (("TO", d["to"]), ("FROM", d["frm"]), ("CC", d["cc"]), ("DATE", nice_date(d["date"])), ("RE", d["re"])))
    return LET_CSS, h + "</div>" + blocks(d["body"])


EM_CSS = """@page{size:Letter;margin:72pt 60pt 60pt 60pt}
body{font-family:'Liberation Sans',Arial,sans-serif;font-size:10.5pt;line-height:1.4}
.eh{border-bottom:1pt solid #999;padding-bottom:6pt;margin-bottom:10pt} .eh p{margin:0}
.subj{font-size:14pt;font-weight:bold;margin-bottom:8pt} p.p{margin:0 0 9pt}
.q{color:#555;border-left:2pt solid #bbb;padding-left:8pt;margin-top:10pt} .q p{margin:0 0 6pt}"""


def email_body(d, depth=0):
    h = "".join(f"<p class='p'>{e(b)}</p>" for b in d["body"])
    if d.get("quote"):
        q = BYID[d["quote"]]
        name = q["frm"].split(" <")[0]
        h += f"<div class='q'><p>On {e(q['sent'])}, {e(name)} wrote:</p>{email_body(q, depth + 1)}</div>"
    return h


def email_html(d):
    h = f"<div class='subj'>{e(d['subject'])}</div><div class='eh'>" + "".join(
        f"<p><b>{k}:</b> {e(v)}</p>" for k, v in (("From", d["frm"]), ("To", d["to"]), ("Sent", d["sent"]))) + "</div>"
    return EM_CSS, h + email_body(d)


def report_html(d):
    h = letterhead(d["frm"], "Laurel Bay, California", "Expert report") if d["kind"] == "report" else \
        f"<p class='h' style='text-align:center'>{e(COURT)}</p><p class='p' style='text-align:center'>In re the Marriage of Hale, Case No. {CASE_NO}</p>"
    h += f"<p class='h' style='text-align:center'>{e(d['title'])}</p><p class='p'>Date: {nice_date(d['date'])}</p>" + blocks(d["body"])
    if d["kind"] == "order":
        h += "<p class='p'>&nbsp;</p><p class='p'>IT IS SO ORDERED.</p><p class='p'>______________________________<br>Judge of the Superior Court</p>"
    return LET_CSS, h


def record_html(d):
    return records.REC_CSS, d["html"]


SHEET_CSS = "@page{size:Letter;margin:72pt} body{font-family:'Liberation Serif',serif}"


def sheet_html(label, desc):
    big = label if label.startswith("DOCUMENTS") else f"EXHIBIT {label}"
    return SHEET_CSS, (f"<div style='margin-top:250pt;text-align:center'><div style='font-size:40pt;font-weight:bold;letter-spacing:.08em'>{e(big)}</div>"
                       f"<div style='margin-top:18pt;font-size:11pt;color:#333'>{e(desc)}</div></div>")


RENDER = {"record": record_html, "pleading": pleading_html, "form": form_html, "letter": letter_html, "memo": memo_html,
          "email": email_html, "report": report_html, "order": report_html}


def fname(d):
    if d["kind"] == "record":
        t = re.sub(r"[^A-Za-z0-9 .,&'()-]", "", d["title"])[:90].strip()
        return f"{d['date']} {d['id']} {t}.pdf"
    t = d.get("form_no") and f"{d['form_no']} {d['form_title']}" or d.get("subject") or d.get("re") or \
        (" ".join(d["title"]) if isinstance(d.get("title"), list) else d.get("title"))
    t = re.sub(r"[^A-Za-z0-9 .,&'()-]", "", t.replace("–", "-"))[:90].strip()
    return f"{d['date']} {d['id']} {t}.pdf"


def render_all():
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        for d in sorted(ALL, key=lambda d: (d["date"], d["id"])):
            css, body = RENDER[d["kind"]](d)
            doc = f"<!doctype html><html><head><meta charset=utf-8><style>{BASE}{css}</style></head><body>{body}</body></html>"
            pg.set_content(doc)
            raw = os.path.join(TMP, "demo_raw.pdf")
            pg.pdf(path=raw, format="Letter", prefer_css_page_size=True, print_background=True)
            pdf = pymupdf.open(raw)
            for k, page in enumerate(pdf):
                if d["kind"] == "pleading":
                    for i in range(1, 29):
                        page.insert_text((72 - (6 if i > 9 else 0) - 2, 72 + i * LH - 6), str(i), fontname="tiro", fontsize=10)
                    for x in (92, 95):
                        page.draw_line((x, 0), (x, 792), width=.7)
                    page.draw_line((580, 0), (580, 792), width=.7)
                    t = " ".join(d["title"]) if isinstance(d["title"], list) else d["title"]
                    page.draw_line((108, 752), (569, 752), width=.6)
                    page.insert_text((108, 766), t[:95], fontname="tiro", fontsize=8)
                w = pymupdf.get_text_length(SAMPLE, fontname="hebo", fontsize=8)
                page.insert_text(((612 - w) / 2, 38), SAMPLE, fontname="hebo", fontsize=8, color=(0.7, 0, 0.13))
                s = str(k + 1)
                page.insert_text((306 - len(s) * 3, 782), s, fontname="tiro", fontsize=9)
            main_pages = len(pdf)
            seq = 0
            for label, desc, ids in d.get("attach", []):
                css2, body2 = sheet_html(label, desc)
                pg.set_content(f"<!doctype html><html><head><meta charset=utf-8><style>{BASE}{css2}</style></head><body>{body2}</body></html>")
                pg.pdf(path=os.path.join(TMP, "demo_sheet.pdf"), format="Letter", prefer_css_page_size=True)
                sh = pymupdf.open(os.path.join(TMP, "demo_sheet.pdf"))
                w = pymupdf.get_text_length(SAMPLE, fontname="hebo", fontsize=8)
                sh[0].insert_text(((612 - w) / 2, 38), SAMPLE, fontname="hebo", fontsize=8, color=(0.7, 0, 0.13))
                pdf.insert_pdf(sh)
                n_ex = 0
                for x in ids:
                    if x.startswith("INV:"):
                        _, firm, no = x.split(":")
                        src = pymupdf.open(next(os.path.join(INV, f) for f in os.listdir(INV) if f" {no} (" in f))
                    else:
                        src = pymupdf.open(os.path.join(OUT, BYID[x]["file"]))
                    start = len(pdf)
                    pdf.insert_pdf(src)
                    if d.get("pink") and x.startswith("R-CARD"):
                        for p in range(start, len(pdf)):
                            pgx = pdf[p]
                            for nm, _, _ in records.GF:
                                for r in pgx.search_for(nm):
                                    a = pgx.add_highlight_annot(pymupdf.Rect(44, r.y0 - 1, 568, r.y1 + 1))
                                    a.set_colors(stroke=(1.0, 0.41, 0.71)); a.update()
                    for p in range(start, len(pdf)):
                        n_ex += 1; seq += 1
                        stamp = f"HALE {seq:06d}" if d.get("bates") else f"{'Ex.' if not label.startswith('DOC') else ''} {label} - {n_ex}"
                        pdf[p].insert_text((470, 784), stamp, fontname="cour", fontsize=8.5, color=(0.1, 0.1, 0.5))
            d["file"] = fname(d)
            d["pages"] = len(pdf)
            d["main_pages"] = main_pages
            pdf.save(os.path.join(OUT, d["file"]), garbage=3, deflate=True)
        br.close()


if __name__ == "__main__":
    render_all()
    import json
    json.dump([{k: v for k, v in d.items()} for d in ALL], open(os.path.join(HERE, "out/docs.json"), "w"), indent=1)
    print(len(ALL), "documents,", sum(d["pages"] for d in ALL), "pages")
