---
name: start-session
description: Start a work session in this project. Read the shared project files, check Git, and summarize where things stand and the next step before changing anything.
---

# Start a work session

1. Read `AGENTS.md`, `PROJECT_SPEC.md`, `.agent/MEMORY.md`, `.agent/CHECKPOINT.md` and `.agent/PLANS.md`.
2. Check Git: current branch, uncommitted changes, and whether the branch matches `AGENTS.md`.
3. Compare the checkpoint with what you find. Trust files and Git over memory or chat history.
4. Report in a few lines: where the project stands, anything that disagrees with the checkpoint, and the next step from `.agent/PLANS.md`.
5. If `PROJECT_SPEC.md` still has TODO or TO CONFIRM entries, suggest the spec-interview workflow before building.
6. Wait for the owner to confirm the next step. Change nothing during this workflow.
