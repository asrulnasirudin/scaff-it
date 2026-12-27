---
name: spec-interview
description: Complete the project documents by interviewing the owner. Ask about each TODO or TO CONFIRM entry in PROJECT_SPEC.md and the other documents to complete, one question at a time, and write the answers into them.
---

# Complete the project documents

Documents to complete, in this order: @@MUSTFILL_MD@@.

1. Read them and list every TODO and TO CONFIRM entry, plus the open questions in `PROJECT_SPEC.md`. If a listed document does not exist, say so and carry on. If nothing is left, say so and stop.
2. Tell the owner roughly how many questions there are, and that they can stop at any time and continue later.
3. Ask one question at a time, in plain language. Offer options or examples when a question is hard to answer. For technical entries, recommend an answer with a short reason and let the owner decide.
4. If the project's own files or an existing system can answer an entry, look there before asking. Write what you found and where, and let the owner confirm it. Otherwise use what is already answered. When one answer also fills an entry in another document, write it there too instead of asking again.
5. Write each answer into its document as you go, in the owner's terms, and remove the marker once the owner has confirmed it. If an entry does not apply, write "Not applicable" and why. Remove each open question once its answer is written down.
6. Make sure the spec states what "done" means for the first usable version as testable acceptance criteria, for example: "Given ..., when ..., then ...".
7. Record any choice with lasting consequences (architecture, storage, licences) in `.agent/DECISIONS.md` with the reason.
8. Do not invent requirements. Leave unknowns marked TO CONFIRM and say what is still missing.
9. If `README.md` still has a TODO for its one-sentence description, write one from the answers and ask the owner to confirm it. Then name any other project documents that still have TODO or TO CONFIRM entries (such as a settings list, game levels or module outlines) and offer to continue with them; these can wait.
10. Finish by running `python .agent/check.py`; it fails while TODO or TO CONFIRM remain in the documents listed above. If it reports a marker in a sentence that only explains the marker, reword that sentence.
