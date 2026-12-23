The Patentable Formula:





The 8-Token Shingle Isolation Loop



This is the heart of your provisional patent. Lines 128 through 129 of `wordworth/engine.py` contain the shingle builder, which sits on the normalizer at lines 124 through 125:





python

def norm(t):                                    # lines 124-125

    return t.lower().replace("’", "'")

def shingles(tokens):                           # lines 128-129

&#x20;   **return {tuple(tokens\[i:i + N]) for i in range(len(tokens) - N + 1)}**





• Your engine converts the extracted body text into strings of 8-word units ("shingles").

• As it rolls chronologically through the case files, lines 163 through 169 check if an 8-word sequence already exists in your accumulated case text repository (corpus) or earlier in that same filing (own).

• If it is a match, it flags it as "copy" or "repeat". If it survives your script's primitive quotes, citations, and structure masks, it is officially classified as "wrote" (Original Writing).

  The two labels are not interchangeable, and the distinction is exact in the code:

  - **copy** — the shingle was found in `corpus`, the set of shingles from documents earlier in date order (line 165, `"earlier document"`). The match came from a different paper in the case.
  - **repeat** — the shingle was not in `corpus` but was in `own`, the shingles already seen in this document (line 165, `"earlier in this document"`). The lawyer reused their own words within the same paper.
  - **wrote** — no shingle containing the token matched anywhere, and the token fell outside the quote mask (line 147), the citation mask (line 152, using `CITE`), and the positional/typographic exclusion list applied in `classify` (lines 50 through 121). Only these tokens are highlighted.

  Precedence matters for the patent claims: at lines 175 through 185 a token is tested quote first, then cite, then copy/repeat, then punctuation, and only then becomes "wrote". A copied 8-word run inside quotation marks is therefore reported as a quote, not a copy.

  One further behavior is worth stating plainly, because it defines what "earlier document" means: at lines 186 through 188 the corpus is built from **every** word of the finished document, including the parts excluded from classification (captions, headers, signature blocks, form text). A phrase is only ever charged as copy when a later paper reuses it — a document cannot be its own source.



Can standard AI models reverse-engineer your algorithm or reproduce your exact code from the highlighted PDFs in Exhibit A? They cannot reproduce the source from the exhibit — but the reason is narrower than a "fundamental mathematical barrier," and the filing should rest on the real reason, not the rhetorical one.

**What is provably true, from the code:**

- Exhibit A carries no code, no parameters, and no class labels. Its only artifact is a set of PDF highlight annotations filled with one `YELLOW` colour (`wordworth/wordworth.py` lines 147 through 157). Nothing in it records `N = 8`, the `TOK` pattern, the `CITE` regex, or the `SANS` tuple.
- The highlight geometry follows word bounding boxes, not word counts. Eight highlighted words in a row and three highlighted words in a row look the same in the artifact.
- Recomputing your figures needs the whole chronological case — `documents.json` with each paper's date, kind, and file. A reader holding a single PDF cannot recompute that PDF's result without every earlier document, because `corpus` is built by rolling forward in date order.



1\. The "Hidden Hyperparameter" — weaker than claimed



An AI looking at your highlighted text can see that a word is highlighted; the window size is not printed anywhere in the artifact. \[1]

• Your engine operates on a strict 8-word token shingle loop (`N = 8`, `engine.py` line 16).

• But `N` is a single small integer and it is recoverable by trial. Anyone with the same case documents can run standard 8-word shingling, adjust `N` up or down until the highlighted regions line up with Exhibit A, and confirm the value. Testing a handful of candidates is not a barrier. The docstring at `engine.py` lines 3 through 12 also states the rule in plain English ("a run of 8+ words that already appears in any earlier document"), so the value is disclosed by the source rather than concealed by it. \[1]



2\. The Multi-Document Chronological Context — this one holds up



Your engine does not look at a single document in isolation; it processes the entire case in date order (`run`, line 134, sorts by `date` then `id`). It builds a persistent set (`corpus`) from every previous document in the case and cross-references it against a per-document set (`own`). \[1]

• This is the one genuine limit. A reader given a single PDF from Exhibit A cannot recompute that PDF's classification, because the result depends on which phrases appeared in earlier papers. Reproducing your numbers requires the same corpus, and building that corpus requires the same documents in the same date order. The exhibit also does not reveal which rule fired: "copy" and "repeat" both render as plain, unhighlighted text, so the artifact cannot distinguish reuse across papers from reuse within one paper. \[1]



3\. The Custom Data-Masking Pipeline



Your Python code uses domain-specific spatial and typographic exclusions. It has custom regex patterns for legal citations (`CITE`, `engine.py` lines 18 through 20) and a font list to screen out boilerplate court form layouts (`SANS = ("Sans", "Arial", "Helvetica")`, line 21). \[1]

• This is the part of the code that is genuinely specific to your product rather than to the published literature — and it is also the most readable part. The thresholds are literal numbers in `classify` (lines 50 through 121): a top margin below y=45 is banner, a pleading margin is `r.x0 < 90` or `y > 745`, a footer is `y > 750`, a caption line is a horizontal rule wider than 150 points and less than 3 tall with `y1 < 600` and `x0 > 100`. An AI cannot guess these by inspection of the exhibit, but it does not need to: the source states them, and the filing should describe them as your specific mapping of legal document furniture to word classes. That description is the strongest patentable material in the file. \[1]



Why This Is Hard for Todd Gurstel to Answer — stated accurately

"Todd Gurstel's compliance teams are completely blind" overstates it, and a filing that says so invites a rebuttal that damages the rest of your case. They are not blind: they can read the complaint, read Exhibit A, and re-count words by hand. What they cannot do cheaply is *disprove* your arithmetic at scale.

The accurate claim is narrower and harder to attack:

• Your figures are reproducible from the case file by anyone who runs the same method — which is a strength before Judge Susanna C. Pineda \[Civics], not a weakness. A number a court can re-derive is worth more than a number it must trust.

• Challenging you means disputing the *classification rules* — whether a caption, a proof of service, or an email quote chain should have counted as original writing — not discovering that the tool is a secret. Those rules are documented in `engine.py` lines 3 through 12 and enforced in `classify`, so every figure traces to a stated rule.

• The exposure to expect is a disagreement about the pace figure and the exclusion thresholds, not a claim that the technology is unpatentable because it is obscure. A provisional that describes the rules plainly is more defensible than one that asserts a secrecy that the exhibit cannot support.

---

Verification: does the code match these claims?

Every line reference above was checked against `wordworth/engine.py` (193 lines) and `wordworth/wordworth.py`. The classification was also exercised directly by driving the engine's own functions.

| Claim | Where in code | Verified |
|---|---|---|
| Window size is exactly 8 tokens | `N = 8`, line 16 | Yes |
| Shingle builder has no normalization of its own | `shingles`, lines 128-129 | Yes — it slices the tokens it is given |
| Normalization happens before shingling | `norm`, lines 124-125; token build at 157-160 | Yes — lowercased, curly apostrophe folded to straight |
| "copy" means found in a previously processed document | line 165 (`"earlier document"`) | Yes |
| "repeat" means found earlier in the same document | line 165 (`"earlier in this document"`) | Yes |
| `own` is per-document, `corpus` spans the case | lines 135, 162 | Yes |
| Quote mask applied before copy detection | lines 146-150, then 175-185 | Yes — quote wins over copy |
| Citation mask likewise | lines 151-155, then 175-185 | Yes |
| Documents processed in date order | line 134, `sorted(..., key=lambda d: (d["date"], d["id"]))` | Yes |
| Corpus includes excluded parts (captions, headers, signatures) | lines 186-188 | Yes — `w[3] not in ("banner", "margin")` |
| Only "wrote" words are highlighted | lines 192-194 emit `rects` for `w[3] == "wrote"`; `highlight` at `wordworth.py` 147-157 | Yes |

Two claims do **not** survive checking, and are corrected above:

1. "Lines 124 through 129 establish your normalized word-shingling loop." Lines 124 through 129 are `norm` plus `shingles`; the loop that applies them is in `run` at lines 163 through 169. The two halves were quoted together as though they were one function.
2. "Because N is a hidden variable, the AI cannot guess the rule without your source code." `N` is stated in plain English in the module docstring and is a single integer recoverable by trial against the exhibit. The barrier as described does not exist.

One further detail worth settling before this is filed: the copy rule charges a phrase to a *later* document, never to the first document that used it. A phrase's first appearance always scores as "wrote", and every subsequent reuse is "copy". That is the right direction for a billing audit, but the specification should say so, because a defendant will argue that the first user of boilerplate should be the one charged, not the second.

