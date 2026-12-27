---
name: handoff
description: Prepare this project for the next session or another AI tool. Bring the shared files up to date so work can continue without this conversation.
---

# Hand off to the next session

Use this only when the owner is about to switch to another assistant or session, even if the task is unfinished. After a finished task, use the checkpoint workflow instead.

The next agent will not see this conversation. Everything it needs must be in the project files.

1. Make sure `.agent/CHECKPOINT.md` describes the current state, including unfinished work: which files are mid-change, what was tried, and what failed. Set "Last worked on by" to your tool's name and write `Handoff: complete`, with the date.
2. Put open questions for the owner in the checkpoint's unresolved issues.
3. Move findings worth keeping (API quirks, measurements, research) into `.agent/context/` and link them from the checkpoint.
4. List the exact next step in `.agent/PLANS.md`, specific enough to start without asking.
5. State whether uncommitted changes are ready to commit, need checking, or should be discarded. Do not commit or discard them yourself.
6. As the last change, run `python .agent/session.py handoff "YOUR TOOL"`, with your tool's name. If it stops, fix what it names and run it again. Change nothing afterwards; if you must, repeat the handoff.
7. Finish with a short summary for the owner: what was done, what is left, and where to start. Tell the owner to close this session, open the next assistant in this same folder, and ask it to run the start-session workflow.
