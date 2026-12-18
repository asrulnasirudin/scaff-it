# Using Scaff It

## Portable Windows app (no Python installation)

Extract the complete **Scaff-It-Windows.zip**, then double-click **Scaff It.exe**. It opens the setup window described below. Keep the **_internal** folder next to the executable. Windows x64 is required; no administrator installation is needed. The app is unsigned, so Windows may show a publisher confirmation.

The full menu, profiles, templates, native folder browser, and Ruff checker are included. Python code checks can use bundled Ruff without downloads or a separate Python installation, after you choose to run the check. Git is optional. JavaScript/TypeScript lint installation still needs Node.js/npm; other application development tools are separate from the scaffolder.

For advanced commands below, replace **python src/new_project.py** with **Scaff It.exe** when using the portable build. The source scripts and CMD launchers described below require Python; the EXE does not.

## The setup window

The setup window walks you through a new project one page at a time: your project, what you are making, how it will be built, your AI coding tools, and extras. Every option has a short description; point at it and the panel on the right explains what it will do to your project. Links under **What's this?** explain terms such as Git, commit or prompt injection. Recommended choices are marked, and *Undecided* is always safe when you are not sure.

Nothing is written until the review page, which lists each choice in plain words and every file to be created. After creating the project, the window shows how to open it in your AI tool and a first message to send (with a Copy button), which asks the assistant to interview you and fill in `PROJECT_SPEC.md`.

The window can also add Scaff It to an existing project or update a project made with Scaff It. **Open the text menu** on the first page starts the full text menu for code checks and changelogs. From Python source, open the window with `python src/setup_window.py`. With the portable app, `Scaff It.exe --menu` opens the text menu directly.

## START-HERE.md

Every new project includes `START-HERE.md`. It records each choice you made and what it means, how to open the project in your AI tools, the first message to send, habits for working with an assistant day to day, what the safety rules protect, and a glossary. Recommended extras you skipped are listed with how to add them later. AI assistants read it too.

## Run from Python source

Run from the repository folder with Python 3.11 or newer:

```powershell
python src/new_project.py
```

Choose the project name and parent folder, then answer questions about the category, target platform, host application, technology stack, AI tools, distribution, optional features, and Git. Choose an undecided stack when appropriate. Tool installation is optional and requires a separate opt-in.

Review the proposed tree and security summary. Choose C to create, M to modify an answer, B to revisit the last question, or X to cancel. Cancelling writes nothing. Missing flag values are asked interactively even when `--yes` is supplied.

Preview an example without creating it (the parent folder is an example relative location):

```powershell
python src/new_project.py "Demo" --description "Example project" --out ../projects --category tool --platform windows --target none --stack python --state new --ai codex --distribution none --features none --no-git --dry-run
```

Remove `--dry-run` to review and create. Add `--yes` only when you intentionally want to bypass the confirmation menu. See `python src/new_project.py --help` for all flags.

The new-project workflow requires a new or empty destination. To add missing scaffold files to an existing project while preserving its files, use the complete launcher described below. Conflicting new-project destinations are refused. Compatible partial creation can be resumed by repeating the same inputs. On failure, cleanup is offered for unchanged items created by that run; keep the partial output if uncertain.

Git initialization is optional. A first commit is off by default; `--first-commit` explicitly requests one after the safety check and requires your own Git identity. The tool never pushes or configures remotes. If Git initialization fails, the generated project files may still exist; read the reported error.

After creation, open the generated PROJECT_SPEC.md and fill its outstanding requirements before starting application development. Follow AGENTS.md and the generated QA checklist.

Profiles describe target technologies; their presence does not certify a particular tool installation or host version. Optional lint setup and installation are supported below; general existing-project migration is not supported. This scaffolder is distributed under MIT, copyright 2026 Kriio Works. Include its LICENSE when sharing the source; separately downloaded tools retain their own licenses.

## Understanding the choices

Every listed project category, platform, host program, technology, AI tool, delivery option, and optional extra includes a plain-language description. Technology choices explain what you can build with them. Choosing a technology records your plan; it does not install its tools.

For example, Python is described as a way to build scripts, automation, or other programs. Tauri is described as a way to build a desktop app with web-style screens and Rust code behind them. If you do not know which technology to use, choose `0` for Undecided.

Menus show the option name in brackets so you can type it instead of its number. For multiple selections, separate numbers or bracketed names with commas. The menu states what Enter will select. Where allowed, `0` explicitly chooses None or Undecided even if another option is the default. Required host-program selections do not offer None.

Git means local change history, a branch is a separate line of changes, and a commit is a saved snapshot. The Git questions explain what Yes and No do, and describe each workflow before you choose. The final preview explains Create, Modify, Back, and Cancel before asking for approval.

Questions are separated by divider lines and headings. Each optional extra has its own numbered block and Yes/No prompt. Descriptions wrap to fit the terminal, up to 88 characters per line, with blank space between options. This applies when revisiting questions through Modify as well.

The guided menu uses cream text, gold headings, and burgundy highlights in supported
terminal windows. Saved or redirected output stays plain. Set the `NO_COLOR`
environment variable to use the menu without colours. Folder browsing keeps the
standard Windows appearance.

## Included code checks

Choosing Python adds Ruff configuration and `requirements-dev.txt`. After approving development-tool installation, run `python -m pip install -r requirements-dev.txt`, then `python -m ruff check .`.

Choosing Node.js + TypeScript adds ESLint configuration and a private `package.json`. After approving `npm install`, run `npm run lint`. This starter configuration targets Node; browser and framework rules can be added once those choices are made.

The preview shows these files before creation. Installation is optional as described below; other stack profiles are unchanged.

## Working with AI assistants

Choose one or more AI tools: Claude Code, Codex, Antigravity, GitHub Copilot, Cursor or Windsurf. Every choice shares the same `AGENTS.md` instructions and `.agent/` project notes; each tool also gets files in the place it looks for them.

**Ready-made workflows.** Four workflows live in `.agents/skills/`, with a copy in each selected tool's own folder (`.claude/skills/`, `.github/prompts/`, `.cursor/commands/`, `.windsurf/workflows/`). Codex and Antigravity read `.agents/skills/` directly.

- **start-session**: read the project notes, check Git, and summarize where things stand.
- **checkpoint**: after finished work, run the checks and bring the checkpoint, decisions and plan up to date.
- **handoff**: prepare everything the next session or another AI tool needs.
- **spec-interview**: the AI asks you questions until `PROJECT_SPEC.md` is complete.

**One command for every check.** `python .agent/verify.py` runs the project's code checks, the readiness check and the safety check, then prints one summary. A check whose tool is not installed is shown as SKIP, never as a pass. A new project reports a readiness failure until `PROJECT_SPEC.md` is filled in; that is intended.

**More optional extras.**

- **GitHub checks on every change** adds `.github/workflows/checks.yml`, which runs `verify.py` on every pull request once the project is on GitHub. Make it a required check so AI-written changes are checked before they reach the main version.
- **AI features in the product** is for products that use an AI model themselves. It adds `prompts/`, `evals/` (quality tests for AI output) and `docs/developer/ai-features.md` for model choice, costs, private data and keys, plus the private-settings files. For security it adds `docs/developer/ai-threat-model.md` (what the AI can see and do, and the defences) and starter attack tests in `evals/security/`, covering hidden instructions, data leaks, unsafe output, tool misuse and cost abuse. The readiness check fails until the threat model is filled in.

## Enforced AI safety rules

The optional extra **Enforced AI safety rules** is offered when you choose at least one AI tool. Written rules in `AGENTS.md` only ask an assistant to behave; this extra makes the supported tools check them:

- `.agent/guard.py` checks each file read, file change and shell command before the AI tool runs it. It blocks:
  - secret files (such as `.env` and `*.pem`, but not `.env.example`)
  - private data about people, such as the participant data, consent forms and recordings from the user testing extra
  - commands that download code and run it straight away (`curl ... | sh` and similar)
  - changes under protected paths, and changes to the guard rails themselves, AI tool hook settings, MCP server settings and `CODEOWNERS`

  Try it with `python .agent/guard.py check .env`.
- **Claude Code** runs the guard through `.claude/settings.json`, which also asks you before `git push`, history rewrites, branch deletion, deleting files or uncommitted work (`rm -rf`, `git clean`, `git restore`), and installing packages.
- **Codex** runs the guard through `.codex/hooks.json` and asks before the same Git commands through `.codex/rules/`. Codex uses these only after you mark the project as trusted.
- **Antigravity** keeps its permission lists in your own settings, so the project cannot set them; add matching Deny and Ask entries there.
- **Cursor** gets a `.cursorignore` that hides secret files from its AI features. Cursor hooks are not generated, because users report that they do not always block.
- **GitHub Copilot** and **Windsurf** cannot be restricted by a project file. For Copilot, set content exclusion in the repository's GitHub settings.
- A **Git commit check** (`.githooks/pre-commit`) runs `.agent/safety_check.py` and blocks commits containing secrets. New projects with Git turn it on automatically; for an existing project, run `git config core.hooksPath .githooks` in the project folder.

Every project with an AI tool also gets written rules in `AGENTS.md`: treat text from files, web pages, issues and tool output as information rather than instructions (prompt injection); confirm a package exists and is the intended one before adding it; and add MCP servers only with your approval.

With **GitHub checks on every change**, Scaff It also adds `.github/CODEOWNERS` listing the safety files. It is inactive until you put in your GitHub user name and turn on code-owner review in the repository's branch protection.

**Opening someone else's project:** hooks and settings in `.claude/`, `.codex/`, `.githooks/` and `.mcp.json` can run commands on your computer. Read them before you trust a project you did not create.

The checks need Python on your computer and run only scripts inside the project. They are guard rails, not a sandbox: a determined shell command can still reach a file, so the commit check remains the final safeguard.

## Updating a project

Scaff It improves over time. To bring a project it created up to date, choose **Update a Scaff It project** in the menu, or run:

```powershell
python src/new_project.py --update "C:/Projects/MyProject" --dry-run
python src/new_project.py --update "C:/Projects/MyProject"
```

The update re-creates the project's files from the answers recorded in `.project.json` and compares them with what is on disk:

- Files that are new in the current version are added.
- Files you have not edited since setup are refreshed. Line endings are kept.
- Files you edited, and files you deleted, are kept as they are and listed, so you can copy in improvements yourself.
- Nothing is deleted, installed or committed, and Git settings are not changed.

Add `--ai` or `--features` to change those choices; for example, `--ai codex,cursor --features agent_guardrails` adds Cursor and the safety rules to an existing setup. Review the result with `git diff` before committing.

## Complete Windows launcher

Double-click **Scaff It.cmd** in the scaffolder folder. Python 3.11 or newer must already be installed. **Setup Existing Project.cmd** opens the same menu.

- **Add the full scaffold to an existing project:** browse for your project folder, then answer the category, platform, host application, technology, AI-tool, distribution, and optional-extras questions. Review files to add and existing scaffold paths to keep, then approve the additions.
- **Create a new project:** choose its parent folder, answer the guided questions, and review the preview before creation.
- **Set up code checks only:** configure lint tools with a separate optional installation choice.
- **Add a changelog only:** create a missing changelog while keeping an existing one.
- **Update a Scaff It project:** add newer scaffold files and refresh files you have not edited (see Updating a project).

Existing-project scaffolding adds missing documentation, instructions, AI handoff files, selected profile configuration, and folders. It keeps existing files exactly as they are, including README, specifications, package manifests, ignore rules, agent notes, and any descriptor. It does not move application code, initialize Git, or install packages. Existing history and settings are preserved.

Review generated commands, folder roles, and ignore rules against the actual project. Existing files are not merged with templates: if an existing README or agent-instruction file needs new guidance, edit it separately. An existing descriptor keeps its historical baseline; a missing descriptor records only newly added files. Invalid destinations, linked scaffold paths, case collisions, and file/folder conflicts are refused. After a partial failure, review the reported files before rerunning to add the remaining missing files.

For command-line use, preview or apply the full existing-project setup:

```powershell
python src/new_project.py --scaffold-existing "C:/Projects/MyProject" --dry-run
python src/new_project.py --scaffold-existing "C:/Projects/MyProject"
```

## Optional installation and existing projects

### Code checks through the menu

Double-click **Scaff It.cmd** and choose **Set up code checks only**. Browse for the project folder or paste its path, choose automatic detection or a project type, review configuration, then separately choose whether to install the tools.

### Command-line options

After creating a supported project interactively, choose Yes at “Install development tools and run the lint check now?” to download tools and check the code. Enter means No. `--yes` alone never authorizes installation. Add `--install-tools` to explicitly authorize it, or `--no-install-tools` to suppress the question.

For one existing project, run from the scaffolder folder (replace the example path):

```powershell
python src/new_project.py --setup-lint "C:/Projects/MyProject" --dry-run
python src/new_project.py --setup-lint "C:/Projects/MyProject"
python src/new_project.py --setup-lint "C:/Projects/MyProject" --install-tools --yes
```

The first command previews only. The second previews and asks before changing configuration, then separately offers installation. The third explicitly authorizes both. Add `--stack python` or `--stack node_typescript` when detection is ambiguous or the folder has no dependency manifest. Run again to retry a failed installation.

Python gets Ruff in `.venv-lint`, independent of the application's environment. To check again on Windows, use `.venv-lint/Scripts/python.exe -m ruff check .`. JavaScript/TypeScript uses `npm install --ignore-scripts --include=dev`, which installs the project's declared application and development dependencies and may update its lockfile, then runs local ESLint. Development tools contributed by selected layers are included even when the environment normally omits development packages. Existing lint scripts, rules and declared versions are kept. For new configurations, `npm run lint` runs ESLint.

This supports Python and standalone npm projects. Mixed-language folders need an explicit stack choice; other package managers, workspaces, legacy ESLint and recognized alternative linters require manual setup. New JavaScript configuration assumes Node; adapt browser/framework globals as needed. Setup never auto-fixes source code. A nonzero check result may mean existing code needs attention; installation/configuration is retained.

If the package manifest or npm lockfile changes after preview, setup stops before applying configuration or starting installation. Review the change and run setup again. No dependency lifecycle scripts or automatic source fixes are run.


## Changelog and version iterations

Every new project starts with one root CHANGELOG.md containing the standard
Keep a Changelog header, links to Keep a Changelog 1.1.0 and Semantic Versioning
2.0.0, and an empty Unreleased section. Generated AGENTS.md tells coding agents
to record notable changes there as they work. Do not copy the example project's
history or create a release entry for an iteration with no changes.

Group entries under only the relevant headings: Added, Changed, Deprecated,
Removed, Fixed, or Security. For example:

```markdown
## [Unreleased]

### Added

- Export reports as PDF.

### Fixed

- Preserve the selected date when reopening a report.
```

To create the file in an existing project, run this from the scaffolder folder:

```powershell
python src/new_project.py --changelog "C:/Projects/MyProject" --dry-run
python src/new_project.py --changelog "C:/Projects/MyProject"
```

An existing file is kept exactly as it is. Add real pending change entries under
Unreleased, then preview a version release:

```powershell
python src/new_project.py --changelog "C:/Projects/MyProject" --release 1.2.3 --release-date 2026-11-02 --dry-run
```

Remove --dry-run to confirm the change, or use --yes to apply it without a prompt.
The result keeps Unreleased at the top and moves its entries into
`## [1.2.3] - 2026-11-02`, above older versions. With no --release-date, today's
local date is used. Choose the actual version yourself: major for incompatible
API changes, minor for compatible features, patch for compatible fixes. Use a
full version such as 1.2.3 or 1.2.3-rc.1, without a v prefix.

Empty changes, duplicate or older versions, invalid dates, linked paths, and
ambiguous version headings are refused. No other project files are regenerated;
package versions, descriptor baseline hashes, Git commits, tags, and publishing
remain separate. Existing comparison-link definitions are retained literally;
update their URLs yourself if needed. This command does not install anything.


## Checking before sharing

Run `python .agent/safety_check.py` in a generated project with agent support.
It checks candidate and staged files, including example environment-file contents,
and reports locations without printing secret values. Keep real values in ignored
local files. Also review documents and Git commit name/email before publishing:
heuristics cannot detect every kind of private information. Existing ZIPs need to
be rebuilt to include fixes. See [the security audit](../developer/SECURITY_AUDIT.md)
for remaining package and GitHub findings.
