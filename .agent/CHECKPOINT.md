# Checkpoint

## Current source - 2026-12-15

- Branch feat/enforced-agent-rules (not yet committed): optional Enforced AI safety rules extra. Shared .agent/guard.py, Claude Code and Codex hook adapters joined through the new auto_when layer key, advisory Antigravity guidance, and a .githooks/pre-commit safety check. See DECISIONS.md (2026-12-15).
- Validation: 165 tests passed with the existing Windows link-permission skip; readiness, safety and whitespace checks passed. A generated project blocked .env reads through the real Claude and Codex hook commands and blocked a commit containing a test key. Ruff was not run locally. Hooks were not exercised inside live Claude Code or Codex sessions.
- The CI whitespace fix is on its own pushed branch, fix/ci-whitespace-check; its pull request has not been opened yet.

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
