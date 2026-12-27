---
name: checkpoint
description: Record a clean checkpoint after validated work. Run the checks, rewrite .agent/CHECKPOINT.md, record decisions and durable memory, then recommend a Git commit.
---

# Record a checkpoint

Use this only when the current task is finished and checked, never in the middle of a change.

1. Run `python .agent/verify.py`. Report failures and skipped checks honestly; a skipped check did not pass.
2. Rewrite `.agent/CHECKPOINT.md` (do not append): date, branch, version (if the project has a `VERSION` file), who worked on it last (your tool's name), `Handoff: not done`, what is verified, what is in progress, unresolved issues and the next step. Keep it under 80 lines.
3. If a significant decision was made, add it to `.agent/DECISIONS.md` with the reason.
4. If durable knowledge changed (principles, terminology, owner preferences, rejected approaches), update `.agent/MEMORY.md`. Never add secrets, private details or chat transcripts.
5. Tick finished items in `.agent/PLANS.md` and add any new ones.
6. Record notable user-facing changes in `CHANGELOG.md` under Unreleased.
7. Run `python .agent/session.py save "YOUR TOOL"`, with your tool's name. It stops if the checkpoint was not updated.
8. Recommend a Git commit with a one-line message. Commit only if the owner says so.
9. Remind the owner in one line: say "I'm switching to another assistant" before opening a different one or a new session, so you can hand off.
