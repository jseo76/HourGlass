# How HourGlass Works — Court-Ready Explanation

Prepared for Jean Seo · Seo v Enara

---

## What HourGlass Is

HourGlass is a two-part system for auditing billed professional time in legal cases. It has two engines:

1. **WordWorth** (Exhibit A): Measures how many words a law firm actually wrote for the first time in each paper they billed for, divides what was billed by those words, and prices the writing at a typical drafting pace. Produces PDFs with original words highlighted in fluorescent yellow.

2. **PadLock** (Exhibit B): Flags padded and unsupported charges on a law firm's invoices. Each entry is tested against rules (with the reason, the amount the rule allows, and the record that would prove the charge). Reconciles payments and trust accounts. Produces a flagged-charges PDF.

Both engines process the same case file — a folder containing every document in date order, plus the firm's invoices and payment records.

---

## The 10-Stage Pipeline (How WordWorth Classifies Every Word)

Every word on every page of every PDF goes through 10 stages. Each stage applies a documented, reproducible rule. The source code (`engine.py`) states every threshold as a literal number.

### Stage 1: Ingestion & Spatial Coordinate Mapping

The engine reads every word from the PDF, recording:
- The word's text
- Its bounding box (x0, y0, x1, y1) on the page
- The font name and size
- The full text of the line it sits on

This uses PyMuPDF's `get_text("rawdict")` method, which reads the PDF's internal text objects — not OCR, not approximation.

**Code reference**: `words_of()` in `engine.py`, lines 26-40.

### Stage 2: Spatial Sorting

Words are sorted by vertical position (y-coordinate), then horizontal position (x-coordinate), then left-to-right within the line. This puts the words in reading order.

**Code reference**: Line 56 in `engine.py`: `ws.sort(key=lambda w: (w[4], w[5], w[1].x0))`

### Stage 3: Bounded Margin Amputation

Words above y=45 (page header/banner area) and below y=750 (footer area) are excluded. These are standard letter-page coordinates.

**Code reference**: Lines 87-91 in `engine.py`: `if y < 45: cls = "banner"` and `elif y > 750: cls = "margin"`

### Stage 4: Left-Margin Pleading Erasure

On pleading documents, words whose x-coordinate is less than the detected margin (typically 90 points) are excluded. These are the line numbers printed along the left side of California pleading paper. The margin is detected by finding vertical rules (lines) in the PDF drawing layer.

**Code reference**: Lines 74-77 in `engine.py`: `rules = [item['rect'] ... margin = max((r.x1 for r in rules ...))`

### Stage 5: Vector Primitive Scan (Caption Detection)

The engine scans the PDF's vector drawing layer for horizontal rules (lines wider than 150 points, shorter than 3 points high, below y=600, with x > 100). These mark the bottom of the caption block on pleading paper. The lowest such rule defines the caption boundary.

**Code reference**: `caption_bottom()` in `engine.py`, lines 44-47.

### Stage 6: The Caption Line Intercept

Text above the detected caption rule is classified as "caption" (the court header, attorney block, case number, title of the paper). On two-column captions, the engine detects a short horizontal rule joined to a vertical divider.

Additional rules by document type:
- **Letters**: Text up to and including the "Re:" line is "header" (letterhead, addressee)
- **Memos**: Text up to and including "RE:" is "header"
- **Forms**: Text matching `SANS` fonts (Sans, Arial, Helvetica) in the form title area is "form"
- **Emails**: "From:", "To:", "Cc:", "Sent:", "Subject:" lines are "header"; quoted reply text ("On ... wrote:") is "quoted"

**Code reference**: Lines 84-121 in `engine.py`.

### Stage 7: Statutory Citation Pruning

Recognized legal citations are masked. The citation pattern matches:
- California codes: `(Code of Civil Procedure section 473)`, `(Fam. Code, § 271)`, `(Evid. Code, § 352)`
- Arizona codes: `A.R.S. § 25-324`, `ARCP 65(c)`
- Federal citations: `28 U.S.C. § 1746`, `Id. at 3`
- Case citations: `In re Marriage of Smith (2019) 35 Cal.App.5th 473`

**Code reference**: `CITE` and `AZ_CITE` regex patterns, lines 18-23.

### Stage 8: Quotation Masking

Text enclosed in double quotation marks (regular `"` and curly `"` `"`) of at least 3 tokens is classified as "quote". On documents with pleading rules, short defined terms (fewer than 3 tokens in quotes) are NOT masked — they count as writing.

**Code reference**: Lines 148-155 in `engine.py`.

### Stage 9: The 8-Word Token Window (Shingle Isolation)

This is the heart of the patent. The engine:

1. Normalizes every token (lowercase, curly apostrophe → straight apostrophe)
2. Builds all 8-token sequences ("shingles") from the body text
3. Checks each shingle against:
   - `corpus`: The set of all shingles from every earlier document in the case (sorted by date)
   - `own`: The shingles already seen in the current document
4. Classifies each word:
   - **"copy"**: Part of an 8-word run found in an earlier document in the case (from either side, the court, or experts)
   - **"repeat"**: Part of an 8-word run found earlier in the same document
   - Neither: Remains unclassified until Stage 10

**Critical detail**: The corpus is built from EVERY word of the finished document, including parts excluded from classification (captions, headers, signature blocks). A phrase is only ever charged as "copy" when a later paper reuses it — a document cannot be its own source. The first use of a phrase always scores as "wrote."

**Code reference**: `shingles()` and `run()` in `engine.py`, lines 128-189.

### Stage 10: The Fluorescent Yellow Verdict

After all masks are applied, the remaining unclassified words that contain letter tokens are classified as "wrote" (original writing). Only these words are highlighted in fluorescent yellow in Exhibit A.

**Classification precedence** (tested in order): quote → cite → copy/repeat → punctuation → wrote. A copied 8-word run inside quotation marks is reported as a quote, not a copy.

**Code reference**: Lines 175-185 in `engine.py`; highlighting in `wordworth.py`, lines 147-157.

---

## What Exhibit A Shows

For each law firm that billed for writing papers:

1. **Summary page**: Total original words across all papers, total billed, billed per original word, month-by-month trend, per-word cost comparison (early vs. late in the case)

2. **Every-paper table**: Each paper with its original word count, billed amount, and per-word cost

3. **What-should-it-cost table**: Each paper priced at typical drafting pace:
   - Court papers and memos: ~270 words per billed hour (about one full legal page, research included)
   - Forms, letters, emails: 540–1,080 words per billed hour
   - Priced at the firm's own hourly rate for that paper

4. **Highlighted papers**: The original PDFs with every "wrote" word highlighted in fluorescent yellow, with a cover sheet per paper showing the time entries, word counts, and cost comparison

**Code reference**: `wordworth.py`, lines 72-133.

---

## What Exhibit B Shows

For each law firm:

1. **Flagged charges**: Every time entry tested against rules, with:
   - The category (e.g., "The firm's own business", "Senior partner reviewing", "Clerical work billed as professional time")
   - Why it is questioned
   - The amount the rule allows
   - The record that would prove the charge

2. **Bottom-line table**: Total billed, reasonable value, payments made, trust account status, overpayment/shortfall

3. **Payment reconciliation**: Every deposit, payment, and trust application traced

**Code reference**: `padlock.py`, lines 31-96.

---

## Why the Numbers Are Verifiable

Every figure in Exhibits A and B traces to a stated rule in the source code:

| Claim | Where | Rule |
|-------|-------|------|
| Window size is exactly 8 tokens | `engine.py` line 16 | `N = 8` |
| Normalization: lowercase, straight apostrophe | `engine.py` lines 124-125 | `norm()` |
| "copy" = found in earlier document | `engine.py` line 165 | `"earlier document"` |
| "repeat" = found earlier in same document | `engine.py` line 165 | `"earlier in this document"` |
| Documents processed in date order | `engine.py` line 134 | `sorted(..., key=lambda d: (d["date"], d["id"]))` |
| Corpus includes excluded parts | `engine.py` lines 186-188 | `w[3] not in ("banner", "margin")` |
| Only "wrote" words highlighted | `wordworth.py` lines 192-194, 147-157 | Yellow annotations |
| Quote wins over copy | `engine.py` lines 175-185 | Order of `if/elif` chain |
| Pace: 270 words/hour for briefs | `wordworth.py` line 22 | `PACE = {"brief": (270, 270), ...}` |

A court or opposing party can:
1. Run the same program on the same case files and reproduce every number
2. Dispute the classification *rules* (e.g., whether a particular text block should count as a caption), but cannot claim the tool is a black box

---

## Verification Against Sample Case

The sample case (In re Marriage of Hale, WFL25-00318) produces these numbers, matching the provisional patent:

| Firm | Papers | Original Words | Billed for Writing | Per Word (Early→Late) |
|------|--------|---------------|---------------------|-----------------------|
| Calder & Voss (husband) | 34 | 5,389 | $22,526.50 | $1.67 → $8.06 |
| Linden Family Law (wife #1) | 15 | 2,399 | $5,512.50 | $1.62 → $2.65 |
| Reyes Prescott (wife #2) | 32 | 4,618 | $26,785.00 | $2.48 → $9.12 |

Total reasonable value: $71,669.90 – $183,606.63 across all three firms.
