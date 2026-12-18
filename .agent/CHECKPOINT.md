# Checkpoint

## Current source - 2026-12-18

- main includes the CI whitespace fix, Enforced AI safety rules, the AI workflow kit with --update, the dogfood update and AI project security (pull request #4, 2026-12-15).
- feat/guided-window (in progress): guided setup window (src/scaffolder/tooling/window.py over wizard.py), now the portable app's default with the text menu as fallback; START-HERE.md in every project; profile keys chosen, first_session and recommended; src/layers/glossary.toml. See DECISIONS.md (2026-12-18).
- Validation: the full suite passed with the existing Windows link-permission skip; the window was driven page by page with screenshots on a scaled Windows display and created a project. Not yet checked: the rebuilt portable app, keyboard-only use and screen readers. Ruff runs in CI only.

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
