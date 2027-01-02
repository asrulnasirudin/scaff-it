---
name: build-task
description: Carry out one task from start to finish. Agree what done means, study what exists, plan, make the smallest change that works, try the real result, repair your own mistakes, clean up and report with evidence. Use for every feature, fix or other change to the project.
---

# Carry out one task

For a small, obvious fix (a typo, one line, a wording change), do steps 2, 4, 5, 9, 10 and 11 only, and keep the report to a few lines.

Everything in `AGENTS.md` still applies, including what needs the owner's approval. This workflow does not widen it.

1. **Objective.** State in a few lines: the result the owner wants, how you will both know it is done, what you will change, and what you will leave alone. Ask only if the answer would change what you build.
2. **Inspect first.** Read the files involved, what uses them and their tests before changing anything. Reuse what is already there. For a fix, reproduce the problem and find its cause first. If what you find disagrees with the request or `PROJECT_SPEC.md`, say so before continuing.
3. **Plan.** Write a short plan based on what you found, naming the files. Wait for the owner's agreement if it changes the structure, data, dependencies or anything hard to undo; otherwise continue.
4. **Make the smallest change that meets the objective.** Match the existing style. Note other problems for the report instead of fixing them.
5. **Run it.** Use the real product: start the app, run the command, build or open the file. Passing checks or a successful build is not enough. If you cannot run it here, say so and tell the owner exactly how to try it.
6. **Check it as the person who will use it.** Follow their steps from the beginning. Try empty, wrong and unusually large input, and what happens when something fails.
7. **Criticise your own work.** Reread the whole change as if someone else wrote it. Look for missed cases, wrong assumptions, needless complexity and anything that could expose secrets or private data.
8. **Repair what your change caused,** then repeat steps 5 to 7. After three failed attempts at the same problem, stop: explain what you tried and what you think is wrong, and ask the owner. Never make a check pass by weakening or removing it.
9. **Protect what already worked.** Run `python .agent/verify.py`. When the project has automated tests, add one for the new behaviour; for a fix, one that fails without it. Compare failures with how things were before your change.
10. **Clean up what you added:** unused code, debug output, temporary files and workarounds. Keep files you did not create. Then run the checks again if anything changed.
11. **Report with evidence:** what changed and in which files, the commands you ran and their real results, what you tried by hand, what was **not** checked, and problems you noticed but left alone. Never describe something as working if you did not see it work.

When the task is finished and checked, continue with the checkpoint workflow.
