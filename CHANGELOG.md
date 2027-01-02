# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.0] - 2027-01-02

### Added

- **Code checks after every AI edit**, an optional extra for Python and Node.js + TypeScript projects. Claude Code and Codex check each code file right after changing it, with Ruff or the project's own ESLint, and get the problems back to fix. It changes no code, installs nothing, and skips secret files and private folders. `--update --features` adds it to existing projects.
- A **build-task** workflow in every project with an AI tool. It takes one task from agreeing the objective to a report with evidence: inspect first, make the smallest change, try the real result, repair mistakes within limits, and clean up. `--update` adds it to existing projects.

### Fixed

- In projects without Git, the enforced safety rules blocked every command and edit in Codex, because the hook looked for the project folder through Git. It now finds the folder by itself. `--update` fixes existing projects; Codex then asks you to review the changed hook.

## [0.2.0] - 2026-12-27

### Added

- A guided setup window, now the default for the portable app, that explains every option in plain words, shows what each choice does to the project, defines terms on request, and ends with how to start the first AI session and a ready-to-copy first message. It can also add Scaff It to existing projects and update them. Questions are on the left and answers are cards on the right; Next turns green once a question is answered, answers can be changed from the review, and About says why Scaff It was built.
- `START-HERE.md` in every new project, recording each choice and its meaning, how to open the project in each AI tool, the first message to send, everyday habits, the safety rules and a glossary.
- `START-HERE.md` and the last setup screen explain how to switch to another AI assistant, with messages to copy and what to do if the handoff was missed.
- AI assistants save a checkpoint after every finished task and hand off only when you switch. `.agent/session.py` records who worked last, and a new session reports a missed handoff and the files changed since, before it continues.
- Generated `AGENTS.md` files tell AI assistants to give the path of the latest build when asking for a manual review, and to show visual changes for approval before a commit.
- Setup asks how versions should be numbered: Semantic Versioning, with or without a build number, calendar versions, simple numbers, your own system, or none. AI assistants raise the version after every successful build and update it in `VERSION`, `README.md`, `CHANGELOG.md` and any other tracked file. The included `.agent/version.py` does this in one step and puts the old version back when a build fails.
- `--versioning`, also with `--update`, to choose or change the system from the command line.
- Setup asks whether a project handles information about people. If it does, or you are not sure, the project gets a data inventory, a checklist for PDPA, GDPR and similar laws with links to official regulators, a draft privacy notice and rules for AI assistants. `--privacy` sets this from the command line, also with `--update`.
- **Terms and licence**, an extra with an outline for a EULA or terms of use and a record of the licences of reused code and files.
- An optional **Credits and branding** step for the creator's name, credit line, contact and colours. They are kept in `docs/developer/branding.md`, with a `branding/` folder for logos, and the credit line appears in `README.md`.
- An optional **user guide** as a PDF, a web page or both, with a choice of when to update it, tone, style and language. The assistant writes it from the finished build.
- **Social media content** project type, with a content strategy, a calendar, folders for posts, campaigns, templates, replies and reports, and rules that keep posting and account access with people.
- `--guide`, `--guide-when`, `--guide-style`, `--guide-language` and `--brand-name`, `--brand-credit`, `--brand-contact`, `--brand-colours`, also with `--update`.
- **Quick setup**, which asks only the essentials, uses suggested answers for the rest and lets you change them in the review. **Full setup** still asks everything. `--quick` does the same on the command line.
- Setup asks what kind of project you are planning (creative visuals and audio, creative writing, applications, website, academic and teaching, engineering and simulation, or not sure yet), then the exact type. The text menu lists types under the same headings.
- **Novel or story** and **Script or screenplay** project types, with a plan, a story bible or scene list, and rules that keep the author in charge.
- **Mobile app** project type with an app store checklist, and **iPhone and iPad** as a place people will use a project.
- **Graphics or illustration** project type, with a design brief and a record of font and image licences.
- **UI/UX design or prototype** project type, with user flows, a design system, a developer handover checklist, and rules on accessibility and honest user research.
- **Video or film** project type, with folders for script, storyboard, graphics, A-roll, B-roll, voice-over, music and exports, a brief, a shot list, and rules that protect original footage.
- **Music or audio** project type, with folders for lyrics, notation, recordings, samples, stems, mixes and masters, a brief, a track list, and a record of credits and rights.
- **3D model or scene** project type, with units, scale, detail limits and export formats agreed before modelling.
- **CAD or product design** project type, with sourced dimensions, tolerances, and a release record that a qualified person must approve.
- **Simulation** project type, with recorded assumptions, repeatable runs and comparison with known results.
- **Web app** project type, with a design document for accounts, data, connections and hosting.
- Security rules in `AGENTS.md` for every software project, with more for websites and web apps, and a `security-audit` workflow that reports weaknesses without changing code.
- **Security hardening**, an extra recommended for apps, web apps and websites: a security plan based on the OWASP Top 10:2025, a launch and breach checklist, `SECURITY.md`, and Dependabot settings that match the technology.
- **Writing or research** project type for theses, articles, papers and reports, with a research plan, a source list and a citation check. The check fails on citations that are missing, incomplete or not verified by a person, on quotations that differ from the recorded words, and on claims still marked `[source needed]`.
- **Improve what already exists**, an extra recommended when adding Scaff It to an existing project: records how the system works, what must not break and a baseline, then plans small changes that can be undone.
- **Redesign or rebuild**, an extra for any project type: covers rights to the original, what to keep, change or drop, moving data, and going back.
- **Other program** for extensions and plugins: type the name and version of any host program that is not listed. The project gets `docs/developer/host-program.md` for its official documentation, and rules that stop AI assistants from guessing its features.
- **Other technology**: type any language, framework or engine that is not listed. The project gets `docs/developer/technology.md` for its official documentation and commands, and rules against guessing.
- **No programming needed** for creative projects and teaching modules, recommended by default.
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

- The AI interview now covers every document the readiness check requires (such as the architecture notes, game design document, sitemap or AI threat model), the specification's open questions and the README description, asks one question at a time, and can be continued later. `AGENTS.md`, `START-HERE.md` and the start-session workflow list the same documents.
- **Generic / undecided** is now the last project type in the setup window and text menu, and recommends leaving the technology undecided.
- Web apps and websites recommend the web browser as the platform, and extras can be recommended for particular project types.
- "Creative project" is now called "Story or other creative work". Its id is still `creative`, and existing projects are not affected.
- Electron and Tauri are offered only for platforms they can run on. Existing projects are not affected.
- The text menu and command line finish with the ready-to-copy interview message, for new and existing projects.
- The readiness check warns when `AGENTS.md` grows past 32 KiB.
- Python projects list `python -m unittest discover -s tests` as an active check, so `verify.py` runs their tests; a test run that finds no tests is reported as skipped, not passed.
- Vertically centre the Scaff It wordmark with the folder symbol in both public logo variants.
- Restructure the GitHub README to match FrameShelf's product-first format, with user/developer quick starts, feature and documentation tables, feedback, and release status.
- Introduce Scaff It in plain language around organised project folders and shared information for AI assistants.
- Update the selected logo tab, brand board, and handoff exports from teal to gold using the shared interface palette.

### Fixed

- The readiness check no longer keeps failing on a finished specification, AI features guide or AI threat model because their introductions contained the marker it looks for.
- Make the GitHub whitespace check compare pull requests and pushes with their base commit, instead of a fresh checkout that never has changes to check.
- Setup no longer says that no commit was made when it goes on to save a first snapshot.
- In the setup window's review, **Cancel** is always available and puts every answer back, suggested answers are marked when you change them, long answers are shown in full, the guide's language is listed, and clicking a link no longer scrolls the page.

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
