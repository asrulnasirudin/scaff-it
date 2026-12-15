---
name: spec-interview
description: Complete PROJECT_SPEC.md by interviewing the owner. Ask about each TODO or TO CONFIRM entry, a few questions at a time, and write the answers into the spec.
---

# Complete the project specification

1. Read `PROJECT_SPEC.md` and list every TODO and TO CONFIRM entry.
2. Ask the owner about them in small groups (two or three questions at a time), in plain language. Offer options or examples when a question is hard to answer.
3. Write each answer into the spec in the owner's terms, and remove the marker once the owner has confirmed it.
4. Make sure the spec states what "done" means for the first usable version as testable acceptance criteria, for example: "Given ..., when ..., then ...".
5. Record any choice with lasting consequences (architecture, storage, licences) in `.agent/DECISIONS.md` with the reason.
6. Do not invent requirements. Leave unknowns marked TO CONFIRM and say what is still missing.
7. Finish by running `python .agent/check.py`; it fails while TODO or TO CONFIRM remain.
