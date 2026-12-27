---
name: start-session
description: Start a work session in this project. Read the shared project files, check Git, and summarize where things stand and the next step before changing anything.
---

# Start a work session

1. Read `AGENTS.md`, `PROJECT_SPEC.md`, `.agent/MEMORY.md`, `.agent/CHECKPOINT.md` and `.agent/PLANS.md`.
2. Check Git: current branch, uncommitted changes, and whether the branch matches `AGENTS.md`.
3. Run `python .agent/session.py check "YOUR TOOL"`, with your tool's name (such as Codex). It says who worked here last and whether they handed off. If Python is missing, compare the checkpoint's "Last worked on by" and "Handoff" lines with Git instead, and say the check did not run.
4. Compare the checkpoint with what you find. Trust files and Git over memory or chat history.
5. If a handoff was missed or files changed afterwards, say so first. Ask whether the other assistant is closed. Read the changed files, list what looks finished, unfinished and unclear, and offer to correct the checkpoint. Never undo or finish that work without the owner's answer.
6. Report in a few lines: where the project stands, anything that disagrees with the checkpoint, and the next step from `.agent/PLANS.md`.
7. If any of these documents still has TODO or TO CONFIRM entries, suggest the spec-interview workflow before building: @@MUSTFILL_MD@@.
8. Wait for the owner to confirm the next step. Change nothing until then.
9. Once the owner confirms, run `python .agent/session.py start "YOUR TOOL"`, correct the checkpoint if you agreed to, and begin.
