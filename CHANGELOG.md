# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- A guided setup window, now the default for the portable app, that explains every option in plain words, shows what each choice does to the project, defines terms on request, and ends with how to start the first AI session and a ready-to-copy first message. It can also add Scaff It to existing projects and update them.
- `START-HERE.md` in every new project, recording each choice and its meaning, how to open the project in each AI tool, the first message to send, everyday habits, the safety rules and a glossary.
- Profile keys `chosen`, `first_session` and `recommended`, and a plain-language glossary.
- Selected public light/dark logos and an illustrated project-folder preview for the GitHub README.
- Brand guide for the selected folder logo, flowing S ribbon, gold tab, and small square with a rounded bottom-right corner.
- Shared cream, gold, garnet, burgundy, and ink palette for interactive menu styling, with plain output for logs, unsupported consoles, and NO_COLOR.

- Optional **Enforced AI safety rules** extra: a shared `.agent/guard.py` that blocks AI tools from reading or changing secret files, editing protected paths, or changing the guard rails, with hook settings for Claude Code and Codex, advisory guidance for Antigravity, and a Git pre-commit check that runs the repository safety check.
- Profile layers can join automatically with `auto_when` once all listed layers are selected.

- Ready-made AI workflows (start-session, checkpoint, handoff, spec-interview) in `.agents/skills/`, copied to each selected tool's own location.
- GitHub Copilot, Cursor, and Windsurf as AI tool choices; Cursor gets a `.cursorignore` for secret files when the safety rules extra is chosen.
- `.agent/verify.py`: one command that runs the project's code checks, readiness, and safety checks with a single summary, reporting missing tools as skipped.
- Optional **GitHub checks on every change** extra that runs `verify.py` on pull requests.
- Optional **AI features in the product** extra with prompt and eval folders and an AI features guide.
- `--update` and a menu option to bring created projects up to date, refreshing only files nobody has edited.
- Acceptance criteria in the generated specification, a first-slice plan item, and task claiming for parallel agents.
- Private data folders in profiles (user testing recordings, notes, participant data and consent); the AI guard blocks reading them and Cursor hides them.
- The AI guard blocks commands that download code and run it straight away, and protects MCP server settings and `CODEOWNERS`.
- Generated `AGENTS.md` rules against prompt injection, unverified packages and unapproved MCP servers.
- Claude Code and Codex ask before deleting files or uncommitted work and before installing packages.
- An inactive `.github/CODEOWNERS` template for the safety files in the GitHub checks extra.
- An AI threat model, starter security evals and a security section for the AI features extra.

### Changed

- The readiness check warns when `AGENTS.md` grows past 32 KiB.
- Python projects list `python -m unittest discover -s tests` as an active check, so `verify.py` runs their tests; a test run that finds no tests is reported as skipped, not passed.
- Vertically centre the Scaff It wordmark with the folder symbol in both public logo variants.
- Restructure the GitHub README to match FrameShelf's product-first format, with user/developer quick starts, feature and documentation tables, feedback, and release status.
- Introduce Scaff It in plain language around organised project folders and shared information for AI assistants.
- Update the selected logo tab, brand board, and handoff exports from teal to gold using the shared interface palette.

### Fixed

- Make the GitHub whitespace check compare pull requests and pushes with their base commit, instead of a fresh checkout that never has changes to check.

### Security

- Exclude temporary AI notes, transcripts, checkpoint snapshots, machine-specific assistant settings, and test reports from version control while retaining shared project guidance and product templates.

## [0.1.0] - 2026-11-04

### Added

- Publish Scaff It: Set up your project. Start building.
- Guided Windows menu and CLI for new projects and additive existing-project scaffolding.
- Previewable profiles, documentation, AI handoffs, project descriptors, and changelogs.
- Optional local Git initialization and separately consented Ruff/ESLint code checks.
- Portable Windows x64 download with Python 3.14.10, Tcl/Tk, native Ruff, and component notices.
- Pinned GitHub Actions for lint, tests, readiness, and repository safety.

### Security

- Scan candidate and staged files, example configuration, and large/non-UTF-8 files for credential patterns without printing values.
- Reject linked destinations, preserve existing files, and restrict cleanup to unchanged run-created items.
- Start public history from a reviewed source snapshot using public/noreply commit attribution.
