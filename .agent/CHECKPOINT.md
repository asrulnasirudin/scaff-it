# Checkpoint

## Current source - 2026-12-27

- main includes the CI whitespace fix, Enforced AI safety rules, the AI workflow kit with --update, the dogfood update and AI project security (pull request #4, 2026-12-15).
- main also includes (pull request #5, 2026-12-18) the guided setup window (src/scaffolder/tooling/window.py over wizard.py), now the portable app's default with the text menu as fallback; START-HERE.md in every project; profile keys chosen, first_session and recommended; src/layers/glossary.toml. See DECISIONS.md (2026-12-18).
- Validation: the full suite passed with the existing Windows link-permission skip; the window was driven page by page with screenshots on a scaled Windows display and created a project. Keyboard-only use was checked on 2026-12-22. The packaged setup window was clicked through on 2026-12-27 and the problems found were fixed. Not yet checked: screen readers.

- 2027-01-02 (unreleased): build-task workflow (skill-build-task.md, copied by every AI tool layer; tests in tests/test_workflow_kit.py). See DECISIONS.md.
- 2027-01-02 (unreleased): extra `lint_after_edit` (agent-lint-hook.py, claude_code_lint and codex_lint layers, guard and CODEOWNERS entries, tests/test_lint_hook.py). Hook formats follow the Claude Code and Codex documentation; not yet tried inside a live Claude Code or Codex session. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): the spec-interview workflow and starter message cover every must-fill document, the open questions and the README description; the text menu and command line print the starter message. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): the setup window was redesigned as two columns (window.py, new look.py, question order in wizard.py). All tests, Ruff, readiness and safety checks passed; every screen was driven on Python 3.11 with Tk 8.6 and Python 3.14 with Tk 9, with keyboard use and 100-200% scaling. The packaged setup window was clicked through on 2026-12-27 and the problems found were fixed. Not yet checked: screen readers. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): START-HERE.md explains switching assistants (guide.py switching_markdown); generated and own AGENTS.md ask agents for the latest build path in manual reviews and a preview of visual changes before a commit. Tests, readiness and safety checks passed. Team mode is only a proposal; nothing is implemented.
- 2026-12-22 (released in 0.2.0): Other program choice for extensions (target/other_program.toml, host-program.md, ask_name in layers.py, resolve.py, intake.py, wizard.py, window.py and update.py; tests/test_other_program.py). See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): Other technology and No programming needed (stack/other_technology.toml, stack/no_code.toml, technology.md), profile keys last, suits and suggest_undecided; tests/test_build_options.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): Writing or research type (category/writing.toml, cat-writing-* templates, check-sources.py, tests/test_writing.py). See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): extras improve_existing and redesign with current-system.md, change-plan.md and redesign-plan.md; tests/test_existing_goals.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): Web app type, security_baseline and web_security (automatic), security_hardening extra, security-audit workflow; tests/test_web_and_security.py. dependabot.yml has not been tried on GitHub. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): broad kinds of project (guide.GROUPS, `group` in category profiles, Wizard.group), graphics and ui_design types; tests/test_design_types.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): model_3d, cad and simulation types in the `spatial` group; tests are in tests/test_design_types.py. This completes the agreed list of project types.
- 2026-12-22 (released in 0.2.0): video type in the `design` group; test in tests/test_design_types.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): music type in the `design` group; test in tests/test_design_types.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): versioning question, profiles in src/layers/versioning, version_rules and version_tool layers, `.agent/version.py` template; tests/test_versioning.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): credits and branding step, user guide questions (guide, guide_when and guide_style kinds) and the social_media type; tests/test_branding_guide_social.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): privacy question (src/layers/privacy, privacy_rules) and the legal_terms extra; tests/test_privacy_and_terms.py. The legal templates have not been reviewed by a lawyer. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): Quick setup (Wizard.quick, `--quick`), new kinds of project (guide.GROUPS), types novel, script and mobile_app, platform ios; profile keys offers, quick_asks and system; tests/test_quick_setup.py. See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): handoffs (agent-session.py, agent-gitignore, workflow templates, guide.SWITCHING, last screen of window.py; tests/test_handoff.py). See DECISIONS.md.
- 2026-12-22 (released in 0.2.0): screens change without flicker (`Still` and `@steady` in look.py). Recordings of a full run showed no half-drawn frames on Python 3.11 with Tk 8.6 and Python 3.14 with Tk 9. All 25 test files, Ruff, readiness and safety checks passed. User guide, spec, developer guide and README were brought up to date. See DECISIONS.md.
- Public baseline: Scaff It 0.2.0. Published Windows downloads remain unchanged by source updates.
- Selected identity: folder with flowing S and a small square rounded only at bottom-right. Gold tab; cream #F0E8D0, gold #B09050, garnet #A02838, burgundy #6A1828, ink #200808. See docs/developer/BRANDING.md.
- Source launcher and CLI use the shared palette in supported interactive terminals. Logs, NO_COLOR, dumb terminals, and unsupported consoles stay plain. Windows folder dialogs retain system styling.
- Keep shared AI guidance and product templates public. Temporary drafts, transcripts, old checkpoints, local settings, exports, and generated reports remain ignored. See docs/developer/PUBLICATION.md.
- README follows the FrameShelf product-page format. Selected light/dark logos and an illustrative generated-folder preview are public in assets/; older concepts, unused variants, full boards, and icon handoffs remain ignored in local/. A portable rebuild is separate work.
- README validation: 38 links/image references and all section anchors resolve; six selected public assets parse/render and remain below the size limit. The illustrated file names match a Python/Codex dry-run example. No runtime source changed for this page revision.
- Light/dark public wordmarks now vertically centre the lettering with the folder symbol; SVG and PNG variants stay matched. No runtime source changed for this alignment correction.
- Validation: 149 tests ran successfully with one existing Windows link-permission skip; readiness, repository safety, whitespace, SVG/PNG/ICO, and bundle checks passed. Windows terminal colour support was verified. Ruff is in the ignored build environment (build/windows-venv/Scripts/ruff.exe); the protected GitHub check runs the pinned checker.
- Local restricted execution cannot create temporary Git config files; regression tests pass with normal permissions.
- Publish source updates through a pull request and required checks; keep the public origin and noreply identity. No Windows release rebuild is included.
- Open acceptance work: clean Windows profile/VM, real links/junctions, and optional Node dependency re-audit when dependencies change.
