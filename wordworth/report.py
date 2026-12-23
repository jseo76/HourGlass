"""Shared page styling and PDF helpers for the reports."""
import html

import pymupdf

e = html.escape


def money(x):
    return f"${x:,.2f}"


DISCLAIMER = """<p class='note' style='font-size:7.5pt;color:#888;margin-top:4pt;line-height:1.3'>HourGlass WordWorth and PadLock are estimation tools, not legal opinions. The word counts, cost estimates, and flagged charges are reproducible calculations based on documented rules — they are not findings of wrongdoing, legal advice, or determinations of liability. Every figure should be verified against the original records. The methodology uses an 8-word shingle isolation algorithm to detect original writing; quoted text, legal citations, form text, captions, and signature blocks are excluded per the rules documented in the patent filing. Classification rules and thresholds are stated in the source code. Results are only as reliable as the input documents and the metadata supplied with them. By using this report, you agree that the preparer and the software provider are not liable for any conclusions drawn from these estimates. HourGlass processes all documents in memory — no copies are retained on the server after the report is generated.</p>"""

CSS = """@page{size:Letter;margin:58pt 50pt 54pt 50pt} body{font-family:'Liberation Sans',Arial,sans-serif;color:#111;font-size:10pt;line-height:1.35}
h1{font-size:20pt;margin:0 0 6pt} h2{font-size:13pt;margin:14pt 0 6pt} .kick{font-size:9pt;letter-spacing:.06em;text-transform:uppercase;color:#555}
table{border-collapse:collapse;width:100%;font-size:8.8pt;margin:4pt 0 10pt} th,td{border:.6pt solid #888;padding:3pt 5pt;vertical-align:top;text-align:left}
th{background:#eee} td:first-child{white-space:nowrap} td.r,th.r{text-align:right;white-space:nowrap} tr.t td{font-weight:bold;background:#f5f5f5}
.state{border-left:4pt solid #111;background:#fafafa;padding:7pt 10pt;font-size:12pt;font-weight:bold;margin:12pt 0}
.hl{background:#ffff00;padding:0 3pt} .pb{page-break-after:always} .note{font-size:8.6pt;color:#333}
.big{display:flex;gap:10pt;margin:10pt 0} .box{flex:1;border:1.5pt solid #111;border-radius:4pt;padding:7pt 9pt} .box .n{font-size:17pt;font-weight:bold} .box .l{font-size:8.5pt}
.warn{border:1pt solid #b00020;background:#fff5f5;padding:6pt 8pt;font-size:8pt;color:#b00020;margin:8pt 0;border-radius:3pt}"""


def page_html(body):
    return f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{body}</body></html>"


def render(pg, body, path):
    """Render HTML to a PDF file with a Playwright page and return it opened."""
    pg.set_content(page_html(body))
    pg.pdf(path=path, format="Letter", print_background=True, prefer_css_page_size=True)
    return pymupdf.open(path)


def title_page(case, exhibit, firm, subtitle, extra):
    from datetime import datetime
    banner = f"<p class='note' style='margin-top:40pt;color:#b00020'><b>{e(case['banner'])}</b></p>" if case.get("banner") else ""
    generated = datetime.now().strftime("%B %d, %Y at %H:%M UTC")
    return (f"<div style='margin-top:120pt'><div class='kick'>{e(case['title'])} &middot; Case No. {e(case['case_no'])}</div>"
            f"<h1 style='font-size:28pt'>Exhibit {exhibit}</h1><h2 style='font-size:16pt'>{e(firm['name'])}: {subtitle}</h2>"
            f"<p>Prepared for {e(firm['client'])}. {extra}</p>{banner}"
            f"<div class='warn'><b>ESTIMATE ONLY — NOT A FINDING OF WRONGDOING.</b> The word counts, cost estimates, and flagged charges in this exhibit are reproducible calculations based on documented rules. They are not legal advice, not a determination of liability, and not a substitute for professional review of the original records. Every figure should be independently verified. See the last page for full disclaimer and methodology notes.</div>"
            f"<p class='note' style='margin-top:8pt'>Generated {generated}. Engine: 8-token shingle isolation, spatial coordinate classification, chronological corpus comparison. Every classification traces to a stated threshold in the source code. Patent Pending. &copy; Jean Seo. All rights reserved.</p>"
            f"</div>")


def footer(doc, label, engine_version="HourGlass engine.py v2 (8-token shingle isolation, spatial classification)"):
    for k, page in enumerate(doc):
        s = f"{label} – page {k + 1} of {len(doc)}"
        page.insert_text((612 - 50 - pymupdf.get_text_length(s, fontsize=7.5), 786), s, fontname="helv", fontsize=7.5)
        # Add methodology note on every page
        if k > 0:  # skip title page
            note = "Estimate only. Not a finding of wrongdoing. Verify against original records."
            page.insert_text((50, 786), note, fontname="helv", fontsize=6.5, color=(0.5, 0.5, 0.5))
            # Watermark on every body page
            tw = pymupdf.get_text_length("ESTIMATE ONLY - NOT A LEGAL OPINION", fontname="helv", fontsize=22)
            page.insert_text((306 - tw/2, 550), "ESTIMATE ONLY - NOT A LEGAL OPINION",
                            fontname="helv", fontsize=22, color=(0.88, 0.88, 0.88))
        # Patent notice on every page
        patent = "Patent Pending. \u00a9 Jean Seo. All rights reserved. HourGlass WordWorth + PadLock."
        page.insert_text((50, 776), patent, fontname="helv", fontsize=5.5, color=(0.7, 0.7, 0.7))


def rate_on(person, day):
    """A timekeeper's hourly rate in effect on a date (engagement rate, then any later changes)."""
    rate = person["rate"]
    for ch in sorted(person.get("rate_changes", []), key=lambda c: c["from"]):
        if day >= ch["from"]:
            rate = ch["rate"]
    return rate
