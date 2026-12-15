---
name: handoff
description: Prepare this project for the next session or another AI tool. Bring the shared files up to date so work can continue without this conversation.
---

# Hand off to the next session

The next agent will not see this conversation. Everything it needs must be in the project files.

1. Make sure `.agent/CHECKPOINT.md` describes the current state, including unfinished work: which files are mid-change, what was tried, and what failed.
2. Put open questions for the owner in the checkpoint's unresolved issues.
3. Move findings worth keeping (API quirks, measurements, research) into `.agent/context/` and link them from the checkpoint.
4. List the exact next step in `.agent/PLANS.md`, specific enough to start without asking.
5. State whether uncommitted changes are ready to commit, need checking, or should be discarded. Do not commit or discard them yourself.
6. Finish with a short summary for the owner: what was done, what is left, and where to start.
