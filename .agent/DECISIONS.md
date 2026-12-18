# Decisions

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
