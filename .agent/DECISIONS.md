# Decisions

## 2027-01-02: Codex hooks find the project without Git

- Codex gives hooks no project path. `git rev-parse --show-toplevel` failed without Git, which blocked every edit, and named the wrong folder inside another repository. The commands now look upwards from the working folder for the script.
- One Python command works in both PowerShell (Windows) and sh, so it may contain no `$`, backticks or inner double quotes. `python -I` stops project files from replacing Python's own modules.
- A missing guard still blocks; a missing lint hook does not.

## 2027-01-02: The build-task workflow

- Owner decision: a standard workflow in every project with an AI tool, not an optional extra. It is only instructions, so it runs and installs nothing.
- It fills the gap between start-session and checkpoint. The full steps stay in the workflow so `AGENTS.md` grows by one line.
- Self-repair is limited to problems the change caused, stops after three attempts, and never widens what needs approval. Small fixes use fewer steps.
- No "role" step: `AGENTS.md` already describes the project, and a clear objective and a definition of done matter more.

## 2027-01-02: Code checks after every AI edit

- Ultracite was considered and not added: it covers only JavaScript/TypeScript, overlaps the generated `AGENTS.md` and hooks, and is strict for beginners. Its idea of checking after each edit was borrowed, using the Ruff and ESLint setup projects already get.
- It is a separate, opt-in extra rather than part of the safety rules, because ESLint configuration is code and would run after each edit.
- Report only, never fix: automatic fixes can remove an import the assistant is about to use.
- Missing, slow or broken linters let the work continue. ESLint is started through node, never `npx` (it may download) or the `.cmd` file (cmd.exe interprets characters in file names).
- Codex replaces the edit's result with the hook's message, so the message starts by saying the edit was saved.

## 2026-12-22: Screen changes without flicker

- Tk paints each widget separately, so half-drawn screens showed for up to 0.3 seconds. On Windows, `Still` in look.py now holds a picture of the old screen in front until the new one is fully painted. Put `@steady` on any window method that rebuilds much of the screen.
- Building hidden widgets first was not chosen, because Tk still paints them one by one when they appear.

## 2026-12-22: Handoffs

- Owner decision: a checkpoint after every finished task, a handoff only when switching assistant or session.
- An assistant cannot know it is being replaced, so the incoming one checks. `.agent/session.py` compares file contents, not commits, because committing after a handoff is recommended.
- The record is ignored by `.agent/.gitignore`, so it causes no merge conflicts, each worktree has its own, and existing projects need no change to their own `.gitignore`. Missed handoffs on another computer are not seen; the checkpoint's "Last worked on by" and "Handoff" lines travel with Git instead.
- `save` and `handoff` refuse when files changed but the checkpoint did not. `check` only reads.

## 2026-12-22: Quick setup and kinds of project

- The first question follows how people describe their work (visuals, writing, applications), not the tools they use. A type may belong to more than one kind.
- Quick setup is the same wizard with fewer questions, not a second path. Each type lists what cannot be guessed in `quick_asks`; the rest takes the usual suggestion and stays editable in the review.
- Quick setup records "Not sure yet" for information about people, so the privacy documents are kept.
- Where a place of use is needed but not asked, the computer running setup is used.
- Mobile app is its own type, limited to phones with `offers`. The older app type still accepts Android, so existing projects and commands work.
- iPhone and iPad is a place of use without a technology profile. Its rules say that building needs a Mac.

## 2026-12-22: Privacy, terms and licences

- Privacy law and user terms are separate choices: a law applies whether or not there are terms. Privacy is a setup question; terms are an extra.
- "Not sure yet" is the default and adds the privacy documents, because people often collect more than they expect.
- Templates name official regulators but state no exact legal rules or deadlines. Laws change, and published summaries disagree on details such as when a breach deadline starts.
- Agents may never claim compliance. Every legal text is a draft until a qualified person approves it.
- The data inventory must be filled in before building. The notice and terms are not, because they describe the finished product.

## 2026-12-22: Branding, user guide and social media

- Credits are optional and typed, so they are stored as text in `.project.json` (`branding`) and add a hidden profile, not a visible extra. Nothing is added without a name.
- Logos are not copied during setup, because setup writes text files only. People put them in `branding/`.
- The user guide is three questions with their own profile kinds (`guide`, `guide_when`, `guide_style`). The window asks the last two on one page. The suggested time is "when users would notice a change", because rewriting a guide after every fix costs time and AI usage.
- The guide has one text source, `docs/user/guide.md`. Scaff It includes no PDF tool; agents ask before installing one.
- The guide is offered only for things people operate. Creative, writing, teaching and social media work does not ask.
- Social media agents never post, reply or handle passwords. A person approves each exact version.

## 2026-12-22: Version numbers

- Versioning is a setup question with its own profile kind (`src/layers/versioning/`), so a system can be added without code changes in setup.
- The new number is written before the build, so the build contains it, and the old one is restored if the build fails. Raising it afterwards would leave every build showing the previous number.
- A script does this, not written rules alone, because assistants miss places when they edit numbers by hand. `VERSION` is the source; `.agent/version-files.json` lists the other places.
- A rebuild with nothing under Unreleased is refused, so numbers always stand for a change.
- Projects that existed before the question keep the earlier wording until their owner chooses a system, and are never given a made-up first version.

## 2026-12-22: Music or audio

- One type covers music, podcasts and sound design, because the folders and risks are the same: large files, original recordings, and rights.
- Sessions live in `local/` because many programs keep recordings inside the session folder.
- Credits and shares are recorded only as agreed by the people involved; agents never suggest them as fact.

## 2026-12-22: Video or film

- Video has its own type because it needs many folders and careful handling of originals. The `creative` type keeps stories and other work.
- Footage, sound and exports live in `local/`, outside Git, because the files are too large. The brief therefore requires a backup plan.
- `local/raw` is a protected path and `local/releases` is private, so the optional guard blocks AI file tools there.

## 2026-12-22: 3D, CAD and simulation

- Three types, because their risks differ: rework and licences for 3D, unsafe or unusable parts for CAD, and misplaced trust for simulation.
- Approval of CAD releases and simulation results stays with a qualified person. Agents show calculations and assumptions, and never call a design safe.
- The rules name no CAD, 3D or simulation program. Scaff It does not open or check their files.

## 2026-12-22: Broad kinds of project, graphics and UI/UX design

- Setup asks for a broad kind first because one long list needed scrolling. A type joins a kind with `group` in its profile; a type without one (Game, Generic) stands alone and skips the second question.
- Groups are only for menus. `.project.json` and `--category` still use the type, so older projects and commands keep working.
- UI/UX design is separate from Web app: its result is an approved design, not finished software.
- Licences are recorded by hand in a table. A script cannot tell whether a use is allowed.

## 2026-12-22: Web apps and security hardening

- Web app is separate from Website because accounts and saved data need different decisions and rules.
- Basic rules join every software project automatically (hidden `auto_when` layers), so nobody has to know to ask for them. The plan, checklist and policy are an extra, recommended by project type through `recommends`.
- Follow the OWASP Top 10:2025 in plain words, and link to it rather than copying it. Never claim a product is secure.
- The workflow is called `security-audit` because Claude Code has its own `/security-review`. It only reports; the owner decides on fixes.
- Dependabot settings come from `package_ecosystems` in the technology profiles. Nothing scans packages on the user's computer, because that needs downloads.

## 2026-12-22: Improving and redesigning existing systems

- These are goals, not kinds of product, so they are extras that combine with every project type.
- Both share `current-system.md`: the assistant studies the system before planning, and marks findings CONFIRMED or ASSUMED.
- A redesign starts with the rights to the original. Assistants must not get around access limits or copy what is not allowed.
- Existing AGENTS.md and .gitignore files are still never edited, so the documents repeat the key safety rules.

## 2026-12-22: Writing and research

- Written rules alone do not stop invented references, so a script fails on any citation that is not recorded, complete and verified by a person. Drafts fail until sources are verified, by design.
- Verification is a separate step that needs a terminal and stores a hash of the entry, so a later change to the source voids it. The record, the check and raw data are protected paths. This makes cheating hard, not impossible, and the documents say so.
- The check stays offline and uses only the standard library. Looking up DOIs online was left out; the person opens the link instead.
- Uncertain findings (numbers, typed references) are warnings, because they have false positives.

## 2026-12-22: Build options that fit

- Unlisted technologies reuse the typed-name approach (`ask_name`), so every project type can use any technology at a general level. Popular ones can get full profiles later.
- `suits` hides poor matches in the menus only. `requires` would have stopped existing projects from updating.
- Generic projects recommend Undecided (`suggest_undecided`); catch-all choices are listed last (`last`).

## 2026-12-22: Extensions for programs that are not listed

- One profile with a typed name (`ask_name`) instead of a profile per program: any host works at a general level, and listed programs keep their specific rules.
- Scaff It cannot know the program, so `host-program.md` is must-fill and assistants must confirm features in official documentation or mark them UNVERIFIED. This is written policy; nothing can enforce it fully.
- Typed names and versions go into AI instructions, so they are reduced to one short plain line without markup or template tokens.

## 2026-12-22: Two-column setup window

- One question per screen: question, help and buttons on the left, answer cards on the right. Next is grey until the question is answered, so nothing is chosen in advance and "none" or "undecided" is an explicit card. The recommended safety rules are therefore marked, not pre-ticked.
- Ask in the order what, host program, where, how, AI tools, extras (later questions were added; `ASKED` in wizard.py has the current order). Sharing and change history keep their defaults and are changed from the review, which replaced More options.
- Selection is green, not garnet, because red reads as an error. The window has its own neutral palette; the logo and text menu keep the brand palette.
- Draw rounded shapes as images with tkinter alone (no new dependency). Keep their stretchable middles large: ttk tiles them, and small ones made the window take over 30 seconds to open.
- Use Segoe UI. Inter Tight would have to be downloaded and bundled with its licence, which has not been approved.

## 2026-12-22: Interview covers every must-fill document

- Keep the interview in the user's AI tool rather than adding a form to Scaff It: an assistant can ask follow-up questions and suggest answers, and Scaff It stays offline.
- Render the document list from the profiles' `must_fill`, so the interview, `AGENTS.md`, `START-HERE.md`, start-session and `check.py` always agree and a new category needs no extra wording.
- Ask one question at a time everywhere, so beginners are not faced with a list.
- Introductions of must-fill documents must not contain the literal markers, because `check.py` searches the whole file; a test enforces it.

## 2026-12-18: Guided setup window for beginners

- Build the window with the bundled tkinter toolkit: offline, no new dependencies, already in the portable build. A browser page or web view was rejected (local server or extra runtime, and a confusing browser tab for beginners).
- Keep explanations in profile data (`chosen`, `first_session`, `recommended`, glossary.toml) so a new option cannot ship without them; tests enforce it.
- Write START-HERE.md into every project so the explanations outlive the window and AI assistants can read them.
- The window only collects answers; planning and writing reuse the text-menu code, so previews, refusals of occupied folders and kept edited files behave the same.
- The portable app opens the window when double-clicked and falls back to the text menu if no window can be shown; source runs keep the text menu unless setup_window.py is used.

## 2026-12-15: AI project security

- Treat private data about people like secrets for AI tools: profiles declare private folders, the guard blocks reading them, and Cursor hides them. Research summaries stay readable.
- Block download-and-run commands outright rather than asking, because Codex hooks cannot ask; owners run them by hand after review. Keep the pattern narrow so `curl ... | python -m json.tool` still works.
- Ask (not deny) before deleting files or work and installing packages, so owners can still approve them.
- Prompt injection cannot be prevented by rules alone: state the rule in AGENTS.md, limit what agents can run, and for products, require a threat model and security evals before building AI features.
- Never invent a GitHub owner: CODEOWNERS ships commented out with a QA item to activate it.

## 2026-12-15: AI workflow kit and project updates

- Write each workflow once as an Agent Skills `SKILL.md` (name and description frontmatter) in `.agents/skills/`, which Codex and Antigravity read directly. Copy the same file to Claude Code skills, Copilot prompt files, Cursor commands, and Windsurf workflows, so there is one template per workflow.
- Add Copilot, Cursor, and Windsurf as thin layers: each reads `AGENTS.md` natively, so they only add workflow files (Copilot also gets a pointer in `copilot-instructions.md`, which its code review reads). Enforce only where a project file is reliable: `.cursorignore` for Cursor; Copilot and Windsurf are advisory.
- `verify.py` runs the uncommented `commands` from the stack profiles, so no new profile key is needed. Missing tools are SKIP, never PASS.
- `--update` replaces a file only while it still matches its recorded hash, compares text with LF line endings, re-renders with the original creation date, keeps the owner's descriptor settings, and never deletes. Edited files are listed rather than merged.
- The CI extra fails until `PROJECT_SPEC.md` is complete, by design. MCP configuration was left out: there is no safe default worth generating.

## 2026-12-15: enforced AI safety rules

- Offer enforcement as an optional extra, only when an AI tool is chosen, because hooks run local commands.
- Keep one standard-library rule checker (`.agent/guard.py`) that reads `.project.json`; each AI tool gets a thin adapter layer joined through `auto_when`, so technology names stay in profile data.
- Enforce where a tool supports project files: Claude Code (settings hooks and ask rules) and Codex (hooks and command rules, trusted projects only). Antigravity keeps permissions in user settings, so it gets advisory guidance. Gemini CLI was replaced by Antigravity CLI in June 2026 and gets no adapter.
- Deny secret-file access and edits to the guard rails themselves; ask (not deny) before pushes and history rewrites, so the owner can still request them.
- Make Git the universal backstop: a tracked `.githooks/pre-commit` runs the safety check. New repositories set `core.hooksPath` after any first commit; existing projects are told the command, preserving their Git settings.
- Allow input the guard cannot parse, so AI tool updates cannot lock users out; document that it is a guard rail, not a sandbox.

## 2026-11-04: FrameShelf-style public README

- Follow FrameShelf's README presentation: centered logo and message, navigation, product preview, feature table, user/developer quick starts, development commands, layout, documentation, feedback, and status/terms. Keep Scaff It-specific claims and download instructions accurate.
- With owner approval, add assets/ containing only the selected light/dark logos (SVG and PNG) and an illustrative project-folder preview (SVG and PNG). Use PNGs in the README to preserve lettering without requiring the viewer's system fonts.
- Keep old concepts, unused variants, full boards, icon handoffs, and working exports in ignored local/. Distinguish newer source branding from the unchanged public 0.1.0 app.

## 2026-11-04: public guidance and local working material

- Keep the essential AI instructions, requirements, decisions, current checkpoint, plans, QA, and useful maintainer documents public. Product Markdown templates stay tracked.
- Put drafts, transcripts, old checkpoint snapshots, and other temporary work in ignored local/. Add explicit ignore patterns for temporary assistant notes/settings and generated test reports; do not blanket-ignore .agent/ or Markdown.
- Keep CHECKPOINT.md concise and current; preserve old working snapshots locally. No currently tracked throwaway documents were found to untrack, and no history rewrite is needed.
- Publish the reviewed palette/UI changes together with this cleanup through a pull request, preserving the required Tests and repository safety check on main.

## 2026-11-04: shared interface and brand palette

- Adopt the supplied cream #F0E8D0, gold #B09050, garnet #A02838, burgundy #6A1828, and ink #200808 palette. The folder tab changes from teal to gold; the selected geometry stays unchanged.
- Use cream on ink for the interactive text menu, gold headings, cream on garnet for action labels, and cream on burgundy for section labels. Use cream surfaces and ink text for light branding. Do not use cream text on gold.
- Keep terminal styling standard-library only, restore terminal settings on exit, and preserve plain output for redirection, NO_COLOR, dumb terminals, and unsupported Windows consoles. Native Windows folder dialogs retain system styling.
- UI code is updated in source; published releases remain unchanged until an authorized build and release.

## 2026-11-04: selected Scaff It branding

- Use the folder mark with a flowing S-shaped ribbon and a small square; round only the square's bottom-right corner. Keep the teal folder tab.
- Keep the existing tagline. Use the headline One project folder. A clear plan for every AI.
- Explain organised project folders and shared plans, decisions, and progress in everyday language. Say AI assistant and project notes in public-facing explanations.
- Store the durable brand guide in docs/developer/BRANDING.md. Current logo, board, PNG, and Windows icon exports remain in ignored local/ for handoff; application integration and release publication are separate work.
- Keep earlier exploration files as reference. The selected branding bundle contains only the current identity.

## 2026-11-04: public Scaff It baseline

- Use Scaff It as the public name, scaff-it as the repository slug, and Scaff It.exe for the Windows app.
- Use the tagline Set up your project. Start building.
- Initialize independent public history from reviewed maintained source. Include no earlier Git database or local recovery material.
- Keep the existing Python architecture, v2 profile format, preview/preservation behavior, and standard-library runtime.
- Use a portable Windows ZIP with patched Python and retained component notices. An initial 0.1.0 release records the actual first public publication.
- Use public/noreply commit attribution. The initial public repository, push, and verified download are owner-authorized; normal future commit/push policy remains ask.
