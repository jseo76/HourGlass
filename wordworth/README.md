# WordWorth

Reads every paper a law firm billed for and sorts every word: original writing (highlighted),
copied text, repeats, quotes, citations, form text, captions, signature blocks, and exhibits.
Divides what was billed by the words the lawyer actually wrote for the first time, and prices
the writing at a typical drafting pace.

Produces **Exhibit A**: summary pages, a cover sheet per paper, and every page with the original
words highlighted in fluorescent yellow.

## Usage

```sh
python engine.py CASE_DIR      # sort every word -> words.json
python wordworth.py CASE_DIR   # Exhibit A per firm -> reports/, wordworth.json
```

`CASE_DIR` must contain:

| File | Contents |
|---|---|
| `case.json` | `{"title", "case_no", "banner"}` |
| `firms.json` | per firm: `name, short, client, lead`, `people` |
| `documents.json` + `documents/*.pdf` | per document: `id, date, kind, file, title`, optional `main_pages, firm_business` |
| `entries.json` | every invoice line; a drafting entry's `doc` names the paper it produced |

`engine.py` writes `words.json` from the documents; `wordworth.py` then writes
`CASE_DIR/reports/Exhibit A - <firm>.pdf` and `CASE_DIR/wordworth.json` (read by PadLock when
present, so drafting time isn't priced twice).

## Files

- `engine.py` — word sorting
- `wordworth.py` — Exhibit A generation
- `report.py` — shared PDF rendering helpers

See the top-level [README](../README.md) for how WordWorth and PadLock run together.
