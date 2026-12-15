# evals/

Quality tests for AI output. AI answers vary, so ordinary tests are not enough.

- Keep a small set of realistic example inputs with what a good answer must (and must not) contain.
- Include hard and unusual cases: empty input, very long input, other languages, attempts to make the model ignore its instructions.
- Run the evals after every prompt or model change and record the result before merging.
- Use made-up or anonymised examples only; never real personal data.
