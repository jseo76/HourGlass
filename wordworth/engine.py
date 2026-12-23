"""Generic original-word engine (App 1). Works from the PDFs themselves.

For every document, in date order, each word is put in one class:
  excluded parts : SAMPLE banner, pleading line numbers and footer, caption and attorney block, printed form text,
                   email headers and quoted earlier emails, letterhead / addressee / Re line, memo header,
                   signature blocks, proof of service pages
  quote / cite   : text inside double quotation marks; statute and code citations
  copy           : part of a run of 8+ words that already appears in any earlier document in the case
                   (either side, the court, the experts) or earlier in the same document
  wrote          : everything else (highlighted)
The only inputs besides the PDFs are each document's date and type (letter, form, pleading, email, memo, order, report,
record), which the user confirms, listed in CASE_DIR/documents.json."""
import json, os, re, sys
import pymupdf

try:
    from court_formats import PRESETS as COURT_FORMATS, apply_preset as _apply_preset
except ImportError:
    COURT_FORMATS = {}
    def _apply_preset(d, key): return d

N = 8
TOK = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’]*")
CITE = re.compile(r"\((?:[^()]|\([^()]*\))*?(?:Code|§|Cal\.|Evid\.|Fam\.)(?:[^()]|\([^()]*\))*?\)|"
                  r"(?:Family|Evidence|Business and Professions|Civil|Code of Civil Procedure)(?: Code)? sections? [\d.,() a-z–-]+?(?=[ ,.;]|$)|"
                  r"(?:Code of Civil Procedure|Evidence Code|Family Code|rule) (?:section )?\d[\d.()a-z]*")
AZ_CITE = re.compile(CITE.pattern + r'|(?:A\.R\.S\.|ARCP|(?:Ariz|Fed)\.\s*R\.\s*(?:Civ\.\s*P\.|Sup\.\s*Ct\.))\s*§*\s*\d[\w.()–-]*'
                     r'|\b\d+\s+U\.S\.C\.\s*§+\s*\d[\w()–-]*|\bId\.(?:\s*at\s*\d+)?'
                     r'|\b[A-Z][\w.-]*(?:\s+[A-Z][\w.-]*){0,4}\s+v\.\s+[^;]{1,90}?,\s*\d+\s+(?:Ariz\.|P\.\s*[23]d|F\.\s*(?:[23]d|4th)|U\.S\.)\s*\d+(?:,\s*\d+)*(?:\s*\([^)]{1,40}\))?')
SANS = ("Sans", "Arial", "Helvetica")

# ── Default signature triggers by document kind ──
DEFAULT_SIG_TRIGGERS = {
    "pleading": ["Dated:", "Respectfully submitted", "I declare under penalty of perjury",
                 "CERTIFICATE OF SERVICE", "CERTIFICATE OF MAILING", "CERTIFICATE OF DELIVERY",
                 "PROOF OF SERVICE"],
    "form": ["Date:", "I declare under penalty", "TYPE OR PRINT NAME", "Signature of"],
    "letter": ["Very truly yours", "Sincerely", "Kind regards", "Best regards"],
    "order": ["Dated:", "IT IS SO ORDERED", "JUDGE OF THE"],
}
FEDERAL_SIG_TRIGGERS = ["Dated:", "Respectfully submitted", "I declare under penalty of perjury",
                        "CERTIFICATE OF SERVICE", "CERTIFICATE OF MAILING", "CERTIFICATE OF DELIVERY"]


def words_of(page):
    """[(text, rect, font, size, line_y0, line_x0, line_text)] for every word on the page."""
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for ln in b.get("lines", []):
            lt = "".join(c["c"] for sp in ln["spans"] for c in sp["chars"])
            for sp in ln["spans"]:
                cur, rect = "", None
                for c in sp["chars"] + [{"c": " ", "bbox": None}]:
                    ch = c["c"].replace("\xa0", " ")
                    if ch.strip() == "":
                        if cur:
                            out.append((cur, rect, sp["font"], sp["size"], round(ln["bbox"][1], 1), round(ln["bbox"][0], 1), lt))
                        cur, rect = "", None
                    else:
                        cur += ch
                        r = pymupdf.Rect(c["bbox"])
                        rect = r if rect is None else rect | r
    return out


def caption_bottom(page):
    ys = [d["rect"].y1 for d in page.get_drawings() if d["rect"].width > 150 and d["rect"].height < 3 and d["rect"].y1 < 600 and d["rect"].x0 > 100]
    return min(ys) if ys else 0


def classify(doc_meta, pdf):
    kind = doc_meta["kind"]
    fmt = doc_meta.get("format_config") or {}
    
    # ── Apply court format preset if specified ──
    if doc_meta.get("format_id") and not fmt:
        doc_meta = _apply_preset(doc_meta, doc_meta["format_id"])
        fmt = doc_meta.get("format_config", {})
    
    res = []                                    # per page: list of [word, rect, cls]
    state = dict(after_sig=False, quoted=False, attach=False)
    
    # ── Build format-specific rules ──
    sig_triggers = doc_meta.get("_sig_triggers") or fmt.get("signature", {}).get("triggers") or DEFAULT_SIG_TRIGGERS.get(kind, [])
    italic_is_quote = fmt.get("signature", {}).get("italic_is_quote", kind in ("pleading", "letter", "memo"))
    cap_cfg = fmt.get("caption", {})
    mar_cfg = fmt.get("margin", {})
    banner_y = fmt.get("banner_y", 45)
    footer_y = fmt.get("footer_y", 750)
    fallback_cap_y = doc_meta.get("_caption_fallback") or cap_cfg.get("fallback_y")
    
    for pno, page in enumerate(pdf):
        ws = words_of(page)
        ws.sort(key=lambda w: (w[4], w[5], w[1].x0))
        body_ws = [w for w in ws if banner_y <= w[4] <= footer_y]
        if body_ws and len(body_ws) < 40 and re.match(r"^(EXHIBIT \S+|DOCUMENTS( PRODUCED)?)$", body_ws[0][6].strip()):
            state["attach"] = True
            for w in ws:
                res.append([pno, w[0], w[1], "banner" if w[4] < banner_y else ("margin" if w[4] > footer_y else "sheet"), w[4]])
            continue
        if pno + 1 in doc_meta.get('excluded_pages', ()):
            for w in ws:
                res.append([pno, w[0], w[1], 'user_excluded', w[4]])
            continue
        if state["attach"] or kind == "record":
            for w in ws:
                res.append([pno, w[0], w[1], "banner" if w[4] < banner_y else ("margin" if w[4] > footer_y else ("attachment" if state["attach"] else "record")), w[4]])
            continue
        
        # ── Caption detection ──
        cap = 0
        margin = 90
        
        # Auto-detect margin from vertical rules (pleading paper)
        if kind == 'pleading' and (doc_meta.get('detect_pleading_rules') or mar_cfg.get("auto_detect")):
            rules = [item['rect'] for item in page.get_drawings()]
            margin = max((r.x1 for r in rules if r.height > page.rect.height * .8 and 40 < r.x1 < 105), default=mar_cfg.get("default_x", 55))
            # Auto-detect caption bottom from horizontal rules
            if pno == 0 and not doc_meta.get('nocaption') and cap_cfg.get("detect_rule", True):
                cap = next((r.y1 for r in rules if r.width > 150 and r.height < 3 and 150 < r.y1 < 600
                            and any(v.height > 60 and abs(v.x0-r.x1) < 3 and abs(v.y1-r.y1) < 3 for v in rules)), cap)
        else:
            margin = mar_cfg.get("default_x", 90)
            # For documents with fallback caption y (federal, non-pleading-paper)
            if pno == 0 and not doc_meta.get('nocaption') and fallback_cap_y and cap_cfg.get("fallback_y"):
                cap = fallback_cap_y
        
        # Also try standard rule-based caption detection if not found yet
        if cap == 0 and kind == "pleading" and pno == 0 and not doc_meta.get("nocaption"):
            cap = caption_bottom(page)
        
        # ── Signature page detection ──
        pos_page = False
        if mar_cfg.get("detect_certificate", True) and kind in ("pleading", "order", "form"):
            pos_page = kind == "pleading" and any(w[6].strip() == "PROOF OF SERVICE" for w in ws)
            pos_page |= any(re.match(r'CERTIFICATE OF (SERVICE|MAILING|DELIVERY)', w[6].strip(), re.I) for w in ws)
        
        # ── Letter/memo header detection ──
        re_y = None
        if kind == "letter" and pno == 0:
            re_y = max((w[4] for w in ws if w[6].startswith("Re:")), default=None)
        memo_end = None
        if kind == "memo" and pno == 0:
            memo_end = max((w[4] for w in ws if w[6].startswith("RE:")), default=None)
        title_y = None
        if kind == "form" and pno == 0:
            title_y = min((w[4] for w in ws if w[6].strip() == doc_meta.get("form_title")), default=None)
        
        # ── Word-by-word classification ──
        for w in ws:
            t, r, font, size, y, x, lt = w
            cls = None
            
            # Banner / header
            if y < banner_y:
                cls = "banner"
            # Left margin (pleading line numbers)
            elif kind == "pleading" and (r.x0 < margin or y > footer_y - 5):
                cls = "margin"
            # Footer
            elif y > footer_y:
                cls = "margin"
            # Signature / certificate page
            elif pos_page:
                cls = "signature"
            # Caption
            elif cap and y < cap + 2:
                cls = "caption"
            # Right-column caption text (attorney block on pleading paper)
            elif kind == "pleading" and pno == 0 and not doc_meta.get("nocaption") and y < 250 and r.x0 > (cap_cfg.get("right_x") or 330) and not cap:
                cls = "caption"
            # Form title area
            elif title_y is not None and y <= title_y:
                cls = "caption"
            # Form text (sans-serif font)
            elif kind == "form" and any(s in font for s in SANS):
                cls = "form"
            # Email headers
            elif kind == "email":
                if re.match(r"^(From|To|Cc|Sent|Subject):", lt) or (pno == 0 and size >= 13):
                    cls = "header"
                elif re.match(r"^On .+ wrote:$", lt.strip()) or state["quoted"]:
                    state["quoted"] = True
                    cls = "quoted"
            # Letter header
            elif kind == "letter":
                if re_y is not None and y <= re_y:
                    cls = "header"
                elif lt.strip().startswith("Very truly yours"):
                    state["after_sig"] = True
            # Memo header
            elif kind == "memo" and memo_end is not None and y <= memo_end:
                cls = "header"
            
            # ── Signature detection after body text ──
            for trigger in sig_triggers:
                if lt.strip().startswith(trigger):
                    state["after_sig"] = True
                    break
            
            if cls is None and state["after_sig"]:
                cls = "signature"
            if cls is None and "Italic" in font and italic_is_quote:
                cls = "quote"
            res.append([pno, t, r, cls, y])
    return res


def norm(t):
    return t.lower().replace("’", "'")


def shingles(tokens):
    return {tuple(tokens[i:i + N]) for i in range(len(tokens) - N + 1)}


def run(docs, pdf_path, token_pattern=TOK):
    """docs: list of metadata dicts (id, date, kind, ...), in any order. Returns per-document results."""
    order = sorted(docs, key=lambda d: (d["date"], d["id"]))
    corpus = set()
    results = {}
    for d in order:
        source = pdf_path(d)
        pdf = pymupdf.open(stream=source, filetype='pdf') if isinstance(source, bytes) else pymupdf.open(source)
        words = classify(d, pdf)
        body = [w for w in words if w[3] is None]
        # quotes and citations, found on the body text joined in reading order
        text, spans = "", []
        for w in body:
            spans.append((len(text), len(text) + len(w[1])))
            text += w[1] + " "
        qmask = [False] * len(body)
        for m in re.finditer(r"[\"“][^\"”]{3,}[\"”]", text):
            if d.get('detect_pleading_rules') and len(token_pattern.findall(m.group())) < 3:
                continue  # Short defined terms count in the archived Enara methodology.
            for i, (a, b) in enumerate(spans):
                if a >= m.start() and b <= m.end():
                    qmask[i] = True
        cmask = [False] * len(body)
        citation_pattern = AZ_CITE if d.get('detect_pleading_rules') else CITE
        for m in citation_pattern.finditer(text):
            for i, (a, b) in enumerate(spans):
                if a >= m.start() and b <= m.end() + 1:
                    cmask[i] = True
        # tokens (a printed "word" may hold more than one token, e.g. "2-2-5-5"; keep the first token's class)
        toks, owner = [], []
        for i, w in enumerate(body):
            for m in token_pattern.finditer(w[1]):
                toks.append(norm(m.group(0))); owner.append(i)
        copied = [None] * len(toks)
        own = set()
        for i in range(len(toks) - N + 1):
            sh = tuple(toks[i:i + N])
            src = "earlier document" if sh in corpus else ("earlier in this document" if sh in own else None)
            if src:
                for j in range(i, i + N):
                    copied[j] = copied[j] or src
            own.add(sh)
        wcls = [None] * len(body)
        for k, i in enumerate(owner):
            c = "copy" if copied[k] == "earlier document" else ("repeat" if copied[k] else None)
            if wcls[i] is None or c:
                wcls[i] = c
        for i, w in enumerate(body):
            if qmask[i]:
                w[3] = "quote"
            elif cmask[i]:
                w[3] = "cite"
            elif wcls[i]:
                w[3] = wcls[i]
            elif not token_pattern.search(w[1]):
                w[3] = "punct"
            else:
                w[3] = "wrote"
        # everything on the document, including excluded parts, joins the corpus for later documents
        all_toks = [norm(m.group(0)) for w in words if w[3] not in ("banner", "margin") for m in token_pattern.finditer(w[1])]
        corpus |= shingles(all_toks)
        counts = {}
        for w in words:
            counts[w[3]] = counts.get(w[3], 0) + len(token_pattern.findall(w[1]))
        results[d["id"]] = dict(id=d["id"], pages=len(pdf), counts=counts, wrote=counts.get("wrote", 0),
                                rects={str(p): [list(w[2]) for w in words if w[0] == p and w[3] == "wrote"] for p in range(len(pdf))},
                                per_page={str(p): sum(len(token_pattern.findall(w[1])) for w in words if w[0] == p and w[3] == "wrote") for p in range(len(pdf))})
    return results


def main(case_dir):
    """Read CASE_DIR/documents.json and CASE_DIR/documents/*.pdf; write CASE_DIR/words.json."""
    docs = json.load(open(os.path.join(case_dir, "documents.json")))
    res = run(docs, lambda d: os.path.join(case_dir, "documents", d["file"]))
    json.dump(res, open(os.path.join(case_dir, "words.json"), "w"))
    for d in sorted(docs, key=lambda d: (d["date"], d["id"])):
        r = res[d["id"]]
        print(f"{d['id']:10} {d['kind']:8} p{r['pages']:<4} original words {r['wrote']:6,}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python engine.py CASE_DIR")
    main(sys.argv[1])
