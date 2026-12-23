# HourGlass — Pitch Deck Outline
## For investors, law firms, and legal tech buyers

---

### Slide 1: The Hook
**"Your lawyer billed 8 hours. They wrote 45 minutes of new words."**

HourGlass reads every word of every court paper, finds what was actually written for the first time, and shows what it should have cost. The rest was copied from earlier filings — and you paid for it again.

---

### Slide 2: The Problem
**Legal billing rewards recycling.**

- A motion repeats 80% of a prior brief → billed as if every word is new
- Per-word costs tripled over a real case while the hourly rate barely moved
- Invoices show task descriptions, not output
- No existing tool measures what the client actually got

**The result:** Clients can't tell if they're paying for original work or copy-paste. Law firms have no incentive to be efficient.

---

### Slide 3: The Solution
**Algorithmic original-word measurement.**

HourGlass uses an 8-token shingle isolation algorithm (patent-pending) to:
1. Read every word with its exact position, font, and size
2. Classify each word region: caption, body, margin, signature, quotation, citation
3. Compare 8-word sequences across all documents in date order
4. Flag any run already used in an earlier document
5. Highlight the remaining original words in fluorescent yellow
6. Match billing entries to each paper and compute cost per original word

**Output:** Two court-ready PDF exhibits with every number traceable to a documented rule.

---

### Slide 4: The Proof
**Case dismissed. Bar investigated. Three days.**

First real-world use: 18 court papers, 17 invoices, 102 pages.

| Metric | Result |
|--------|--------|
| Original words found | 7,989 |
| Billed for writing | $29,125 |
| Should have cost | $7,000 – $8,000 |
| Per-word cost change | $1.72 → $5.12 (3×) |
| Hourly rate change | $325 → $350 (barely moved) |
| Time to case dismissal | 3 days |
| State Bar investigation | Opened same week |

The hourly rate barely moved. The per-word cost tripled. **The invoice alone could never show that.**

---

### Slide 5: Market
**Every billing dispute. Every fee application. Every client reviewing an invoice.**

- **U.S. legal market:** $400B+ annually
- **Billing disputes:** 10-15% of all legal malpractice/ethics claims involve fees
- **Fee applications:** Every court in America reviews attorney fee requests — currently done by gut feel
- **Insurance defense:** Carriers audit law firm bills — currently done with keyword search, not content analysis
- **Family law:** The most common billing dispute context (one spouse paying both sides)

**Initial target:** Plaintiffs and clients in billing disputes. **Scale target:** Law firms, insurance carriers, and courts as a standard audit tool.

---

### Slide 6: Competitive Moat
**Not AI. Deterministic. Reproducible by anyone.**

| Competitor | What they do | HourGlass advantage |
|---|---|---|
| Legal billing software | Reads task codes | Reads the documents themselves |
| Forensic accountants | Manual word counting (weeks) | Automated (minutes) |
| AI/ML document tools | Black-box classification | Every threshold is a literal number in the source code |
| E-billing platforms | Keyword flagging | Content comparison across documents |

**Patent protection:** U.S. Provisional Patent Application filed. Covers the method of using spatial coordinates + N-word shingles + chronological corpus to classify words and audit billing. The method, not the specific numbers.

**Source code in the patent appendix:** Any competitor trying to replicate the method would need to navigate the patent. Any court can verify the numbers independently.

---

### Slide 7: Business Model
**Per-case pricing. No subscription. No per-user fees.**

| Tier | Price | What |
|------|-------|------|
| Single | $495 | One case, up to 50 documents |
| 10-pack | $2,495 | 10 case credits, priority support |
| Enterprise | Custom | Unlimited cases, API access, white-label |

**Why per-case:** Clients pay when they have a dispute. Law firms pay when they have a case. No one pays for software they don't need.

**Low overhead:** The engine runs on a single server. No cloud AI costs. No per-query API fees. The heaviest dependency is Chromium for PDF rendering.

---

### Slide 8: Traction
**One case. One result. One State Bar investigation.**

- Inventor used it in her own defense: Seo v. Enara
- Court dismissed the case within 3 days of filing the exhibits
- Arizona State Bar opened an investigation within the same week
- The patent examiner reviewed and accepted the provisional filing
- Methodology verified against the sample case in the patent (same numbers)

**Not venture-backed. Not a startup. A working product with real results.**

---

### Slide 9: What's Next
**Deploy. Sell. Build.**

- **Now:** Deploy to whoneedsher.lol. Sell to billing dispute clients.
- **Q1 2027:** Add OCR for scanned PDFs. Add Stripe for automated license key delivery.
- **Q2 2027:** Insurance defense carrier pilot. LEDES e-billing format import.
- **Q3 2027:** Multi-firm comparison (both sides of the same case). Peer benchmark database from public fee applications.
- **Q4 2027:** API for integration with legal billing platforms. White-label for law firm internal use.

---

### Slide 10: The Ask
**This is not a pitch for funding. This is a product you can use today.**

HourGlass exists. It works. It produced court-filed exhibits that got a case dismissed and a bar investigation opened in three days.

What it needs:
- Clients with billing disputes
- Law firms that want to audit their own bills before sending them
- Insurance carriers that audit outside counsel
- Courts that want a standard tool for fee applications

**The first 10 users get it at cost. The next 100 pay market rate. After that, it's a business.**

---

### Contact
Jean Seo · Inventor, HourGlass WordWorth + PadLock
Patent Pending. U.S. Provisional Patent Application.
whoneedsher.lol
