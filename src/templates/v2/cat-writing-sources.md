# Sources

This folder keeps the text honest. AI assistants can write convincing references that do not exist,
so a source counts only after a person has opened it.

## How it works

1. **The assistant adds a source** to `sources.toml` after opening it: who, what, when, where to find
   it, and the exact words that support the claim.
2. **The text cites it** as `[@source-id]`, or `[@source-id, p. 12]`. LaTeX `\cite{source-id}` works too.
3. **You verify it.** In a terminal in the project folder, run:

   ```
   python sources/check_sources.py --verify source-id
   ```

   Open the source yourself, compare it with what is shown, and answer the questions.
4. **The check runs:** `python sources/check_sources.py`. It fails until every cited source is verified.

If an entry changes after you verified it, it must be verified again.

## Markers in the text

- `[source needed]`: a claim still without a source. The check fails until it is resolved.
- `[data: data/processed/results.csv]`: a number, table or quotation from your own data.

## What the check can and cannot do

It reads Markdown, text, LaTeX and Word (`.docx`) files in the manuscript folder, without using the
internet. It finds missing, incomplete and unverified sources, and quotations that differ from the
recorded words. It also warns about numbers, quotations and typed references without a source.

It cannot tell whether a source is reliable, or whether it really supports the sentence. It cannot
prove who ran the verification either. Read the passages yourself before you submit or publish.
