# Checkpoint

## Current source - 2026-12-15

- Three pushed or pending branches, merge in this order: fix/ci-whitespace-check (CI whitespace check), feat/enforced-agent-rules (optional Enforced AI safety rules: .agent/guard.py, Claude Code and Codex hooks, .githooks/pre-commit, auto_when layers), and feat/ai-workflow-kit, stacked on the guard branch.
- feat/ai-workflow-kit adds the shared workflows in .agents/skills/, GitHub Copilot, Cursor and Windsurf, .agent/verify.py, the GitHub checks and AI features extras, acceptance criteria and task claiming, and --update with a menu option. See DECISIONS.md (2026-12-15).
- chore/dogfood-update, stacked on feat/ai-workflow-kit: Scaff It ran --update on its own repository (added .agent/verify.py and .agents/skills/, refreshed .agent/check.py; edited files kept, with the useful new lines copied into AGENTS.md, .gitignore and ruff.toml by hand). Dogfooding found that Python verify runs skipped tests; the Python profile (version 2) now runs unittest, and empty test runs report SKIP.
- Validation: the full test suite passed with the existing Windows link-permission skip; readiness, safety and whitespace checks passed. A generated project blocked .env reads through the real Claude and Codex hook commands and blocked a commit containing a test key; --update refreshed an older generated project, kept an edited file, preserved CRLF and was idempotent. Ruff was not run locally. Hooks and workflows were not exercised inside live AI tool sessions.

- Public baseline: Scaff It 0.1.0. The existing Windows download remains unchanged by source updates.
- Selected identity: folder with flowing S and a small square rounded only at bottom-right. Gold tab; cream #F0E8D0, gold #B09050, garnet #A02838, burgundy #6A1828, ink #200808. See docs/developer/BRANDING.md.
- Source launcher and CLI use the shared palette in supported interactive terminals. Logs, NO_COLOR, dumb terminals, and unsupported consoles stay plain. Windows folder dialogs retain system styling.
- Keep shared AI guidance and product templates public. Temporary drafts, transcripts, old checkpoints, local settings, exports, and generated reports remain ignored. See docs/developer/PUBLICATION.md.
- README follows the FrameShelf product-page format. Selected light/dark logos and an illustrative generated-folder preview are public in assets/; older concepts, unused variants, full boards, and icon handoffs remain ignored in local/. A portable rebuild is separate work.
- README validation: 38 links/image references and all section anchors resolve; six selected public assets parse/render and remain below the size limit. The illustrated file names match a Python/Codex dry-run example. No runtime source changed for this page revision.
- Light/dark public wordmarks now vertically centre the lettering with the folder symbol; SVG and PNG variants stay matched. No runtime source changed for this alignment correction.
- Validation: 149 tests ran successfully with one existing Windows link-permission skip; readiness, repository safety, whitespace, SVG/PNG/ICO, and bundle checks passed. Windows terminal colour support was verified. Ruff is unavailable locally; the protected GitHub check runs the pinned checker.
- Local restricted execution cannot create temporary Git config files; regression tests pass with normal permissions.
- Publish source updates through a pull request and required checks; keep the public origin and noreply identity. No Windows release rebuild is included.
- Open acceptance work: clean Windows profile/VM, real links/junctions, and optional Node dependency re-audit when dependencies change.
