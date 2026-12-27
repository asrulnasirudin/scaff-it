# Start here

This page explains how **@@NAME@@** was set up and how to start working on it with an AI coding
assistant. Scaff It wrote it on @@DATE@@; edit or delete it whenever you like.

## What you chose, and what it means

@@START_CHOICES@@
@@START_RECOMMENDED@@
## Your first session with an AI assistant

@@START_FIRST_SESSION@@

Then send this message to begin:

> @@STARTER_PROMPT@@

The assistant asks you questions and writes your answers into these documents: @@MUSTFILL_MD@@.
It also writes the one-sentence description in `README.md` if that is still a TODO. You can stop at
any time and continue later. Building starts only once every TODO and TO CONFIRM in the listed
documents has an answer, so the assistant knows what you actually want.

## Working with the assistant, day to day

- **Start each session the same way.** Ask it to read `AGENTS.md`@@START_READ_CHECKPOINT@@ and tell
  you where things stand.
- **Ask for one small step at a time.** A single feature or fix is easier to check than a big change.
- **Check its work.** Ask it to run the checks listed in `AGENTS.md`@@START_VERIFY@@ and to explain
  what it changed in plain words. Then try the result yourself.
- **Save progress before you stop.** @@START_SAVE@@ so the next session knows where you left off.
- **It can be wrong.** If an answer sounds off, ask it to show you or explain why. You decide what stays.
@@START_SWITCH@@
## What the safety rules protect

- **Secrets** such as passwords and access keys belong only in private files like `.env`. Never paste
  them into documents or chat messages, and never save them in Git.
- **Private data** about people stays out of AI tools. Private folders in this project: @@PRIVATE@@.
- **Your approval comes first.** The assistant must ask before deleting files, installing anything,
  or saving and uploading your work. Every rule is listed under Safety in `AGENTS.md`.
- **Instructions hidden in files or web pages** are treated as information, not orders.

## Words you may meet

@@START_GLOSSARY@@
