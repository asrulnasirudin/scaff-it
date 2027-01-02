# Using Scaff It

## Portable Windows app (no Python installation)

Extract the complete **Scaff-It-Windows.zip**, then double-click **Scaff It.exe**. It opens the setup window described below. Keep the **_internal** folder next to the executable. Windows x64 is required; no administrator installation is needed. The app is unsigned, so Windows may show a publisher confirmation.

The full menu, profiles, templates, native folder browser, and Ruff checker are included. Python code checks can use bundled Ruff without downloads or a separate Python installation, after you choose to run the check. Git is optional. JavaScript/TypeScript lint installation still needs Node.js/npm; other application development tools are separate from the scaffolder.

For advanced commands below, replace **python src/new_project.py** with **Scaff It.exe** when using the portable build. The source scripts and CMD launchers described below require Python; the EXE does not.

## The setup window

The first screen offers **Quick setup** (a few questions, with suggested answers for the rest), **Full setup** (every question), adding Scaff It to an existing project, or updating a project made with it. See [Quick or full setup](#quick-or-full-setup).

The window asks one question at a time. The question, a short explanation and the buttons are on the left; the answers are cards on the right. Click a card to choose it, or its **+** to read what it means and what it adds to your project without choosing it. Links under the question explain terms such as Git, commit or prompt injection. **Next** is grey until the question is answered, then turns green; click it while it is grey to see what is missing. On the questions you are asked, recommended choices are marked but never chosen for you, and *Undecided*, *None yet* and *No extras* are always fine. With the keyboard, use Tab and the arrow keys to move, Space to choose, and the right arrow to open a card.

Nothing is written until the review page, which lists each choice in plain words and every file to be created. Open a row and choose **Change** to edit an answer. Sharing and change history start with sensible settings and are changed there too. After creating the project, the window shows how to open it in your AI tool and a first message to send (with a Copy button), which asks the assistant to interview you and fill in the project documents. The text menu and command line print the same message when they finish.

**About** says why Scaff It was built and who made it. **Open the text menu** on the first page starts the full text menu for code checks and changelogs. From Python source, open the window with `python src/setup_window.py`. With the portable app, `Scaff It.exe --menu` opens the text menu directly.

## START-HERE.md

Every new project includes `START-HERE.md`. It records each choice you made and what it means, how to open the project in your AI tools, the first message to send, habits for working with an assistant day to day, how to switch to another assistant, what the safety rules protect, and a glossary. Recommended extras you skipped are listed with how to add them later. AI assistants read it too.

## Run from Python source

Run from the repository folder with Python 3.11 or newer:

```powershell
python src/new_project.py
```

Choose the project name and parent folder, then answer questions about the kind of project, where people will use it, the host program, technology, AI tools, information about people, version numbers, user guide, extras, credits, and Git. Add `--quick` to be asked only the essentials. Choose an undecided technology when appropriate. Tool installation is optional and requires a separate opt-in.

Review the proposed tree and security summary. Choose C to create, M to modify an answer, B to revisit the last question, or X to cancel. Cancelling writes nothing. Missing flag values are asked interactively even when `--yes` is supplied; `--quick` uses the suggested answers for most of them.

Preview an example without creating it (the parent folder is an example relative location):

```powershell
python src/new_project.py "Demo" --description "Example project" --out ../projects --category tool --platform windows --target none --stack python --state new --ai codex --distribution none --features none --no-git --quick --dry-run
```

Remove `--dry-run` to review and create. Add `--yes` only when you intentionally want to bypass the confirmation menu. See `python src/new_project.py --help` for all flags.

The new-project workflow requires a new or empty destination. To add missing scaffold files to an existing project while preserving its files, use the complete launcher described below. Conflicting new-project destinations are refused. Compatible partial creation can be resumed by repeating the same inputs. On failure, cleanup is offered for unchanged items created by that run; keep the partial output if uncertain.

Git initialization is optional. A first commit is off by default; `--first-commit` explicitly requests one after the safety check and requires your own Git identity. The tool never pushes or configures remotes. If Git initialization fails, the generated project files may still exist; read the reported error.

After creation, open the generated PROJECT_SPEC.md and fill its outstanding requirements before starting application development. Follow AGENTS.md and the generated QA checklist.

Profiles describe target technologies; their presence does not certify a particular tool installation or host version. Optional lint setup and installation are supported below; general existing-project migration is not supported. This scaffolder is distributed under MIT, copyright 2026 Kriio Works. Include its LICENSE when sharing the source; separately downloaded tools retain their own licenses.

## Understanding the choices

To make an extension or plugin for a program that is not listed, choose **Other program** and type its name and version (on the command line: `--target "other_program=Maya@2027"`). Scaff It has no built-in knowledge of that program. It adds `docs/developer/host-program.md`, which the AI interview fills in with the official documentation, how to install and test an add-on, and its limits. Assistants must confirm each feature there or mark it UNVERIFIED, and start with the smallest add-on that loads.

If you know what you want to build with and it is not listed, choose **Other technology** and type its name (on the command line: `--stack "other_technology=Next.js 16"`). It works the same way, using `docs/developer/technology.md`. Creative projects and teaching modules can choose **No programming needed**. If you are still exploring, keep **Undecided** and let the AI interview help you choose.

### Quick or full setup

**Quick setup** asks for the name, the kind of project, the AI tools you use, and anything that cannot be guessed, such as Windows or macOS for a computer app. Everything else gets a suggested answer. The review shows all of them, and you can change any before the project is created. On the command line, add `--quick`.

**Full setup** asks every question.

### Information about people

For apps, websites, web apps, games, extensions and undecided projects, setup asks whether the project handles information about people, such as names, emails, orders or visitor statistics. Unless you answer **No**, the project gets:

- `docs/developer/data-inventory.md`: what is collected, why, where it is stored, who sees it and when it is deleted. Complete this before building.
- `docs/developer/privacy-checklist.md`: steps to prepare for PDPA, GDPR and similar laws, with links to official regulators.
- `docs/developer/privacy-notice.md`: a draft notice for your users.

**Sensitive details**, such as health, bank or ID details or anything about children, add stricter rules. To change the answer later, use `--update PROJECT --privacy basic`.

The **Terms and licence** extra adds an outline for a EULA or terms of use, and a list of the licences of what you reuse.

**These documents are not legal advice and do not prove that you follow the law.** Ask a qualified person to check them before launch.

### Version numbers

Setup asks how versions should be numbered and suggests a system that suits the project:

| System | Example | Good for |
| --- | --- | --- |
| Semantic Versioning | 1.4.2 | Apps, tools, plugins and games |
| Semantic Versioning with a build number | 1.4.2+57 | Phone apps |
| Calendar versions | 2026.12.1 | Websites and anything updated often |
| Simple numbers | 1, 2, 3 | Designs, videos, music, documents and courses |
| My own system | Rev A, Rev B | A system your team or client already uses |
| No version numbers | | A dated list of changes only |

AI assistants raise the version after every successful build, or finished export, and update `VERSION`, `README.md`, `CHANGELOG.md` and any other file that shows it. They use `.agent/version.py`, which puts the old version back when a build fails. The project's `docs/developer/versioning.md` explains the rules.

For a project made with an earlier version of Scaff It, choose a system with `--update PROJECT --versioning simple`, then have your assistant record the version it already has.

### User guide

For software, websites, games, simulations and CAD, setup asks whether your AI assistant should write a guide for the people who use the product: a **PDF**, a **web page**, both or none. If you want one, you also choose:

- **When to update it:** when users would notice a change (recommended), after every successful build, or only when you ask.
- **Tone and style:** friendly, simple step by step, professional, technical, or your own words.
- **Language:** optional.

The text is kept in `docs/user/guide.md`, and the PDF or web page is made from it. The assistant chooses the design. It may need an extra tool to make a PDF, and asks before installing one. To add a guide later, use `--update PROJECT --guide web`.

### Credits and branding

This step is optional. Type a creator or company name, and if you like a credit line, a website or contact, and brand colours. They are kept in `docs/developer/branding.md`, and the credit line appears in `README.md`. Put logo files in `branding/`. **These details become public if you publish the project.**

### Choosing the kind of project

Setup asks what kind of project you are planning, and then for the exact type:

| Kind | Types |
| --- | --- |
| **Creative visuals and audio** | Graphics, video, 3D, screen design, social media, music |
| **Creative writing** | Novel or story, script, social media, course book |
| **Applications** | Computer app, mobile app, web app, game, plugin, command-line tool |
| **Website** | Pages people mostly read |
| **Academic and teaching** | Thesis, article or research, lessons |
| **Engineering and simulation** | CAD or product design, simulation |
| **Not sure yet** | A general starting folder |

Social media, course books and other creative work appear under two kinds. Both lead to the same type.

### Novels, stories and scripts

**Novel or story** starts with `docs/developer/story-plan.md`, which also records how much the AI may do. `docs/developer/story-bible.md` keeps names, dates and facts consistent, and each chapter has a file in `manuscript/`.

**Script or screenplay** starts with `docs/developer/script-plan.md` and tracks every scene in `docs/developer/scene-list.md`. Drafts are numbered in `script/`.

You stay the author: AI assistants suggest changes to approved text and wait for your answer. Check what your publisher, producer or competition says about AI use.

### Mobile apps

**Mobile app** offers Android, and iPhone and iPad. Building for iPhone needs a Mac with Apple's Xcode, or an online build service. Scaff It has no ready-made technology rules for iPhone yet, so choose **Other technology** or **Undecided**. `docs/developer/store-checklist.md` lists what to prepare for the app stores.

### Graphics and screen design

**Graphics or illustration** starts with `docs/developer/design-brief.md`: the message, look, sizes, file formats and approval. Record every font and image in `docs/developer/asset-licences.md`, and find finished work in `exports/`.

**UI/UX design or prototype** starts with `docs/developer/user-flows.md` (people, tasks and screens) and `docs/developer/design-system.md` (colours, type and components). Use a design program, or choose **Static HTML/CSS/JS** to have your AI assistant build pages people can click through. Complete `docs/developer/handover.md` before developers start. To build the real product afterwards, create an app or web app project.

### Video and film

**Video or film** starts with `docs/developer/video-brief.md` and a shot list in `docs/developer/shot-list.md`. Scripts, storyboards, graphics, subtitles and editing projects have their own folders. Large files go in `local/`:

- `local/raw/` for original A-roll, B-roll and sound, which AI assistants are told never to change
- `local/audio/` for voice-over, music and sound effects
- `local/proxies/` for smaller editing copies, and `local/exports/` for drafts and final versions
- `local/releases/` for signed permission forms, which AI assistants must not read

**Back up `local/` yourself.** Git leaves it out, so it is not in the project history or on GitHub.

### Music and audio

**Music or audio** is for songs, albums, scores, podcasts and sound design. It starts with `docs/developer/music-brief.md`. `docs/developer/track-list.md` records the approved version of each track, and `docs/developer/credits-rights.md` records who did what, agreed shares and sample licences.

Lyrics or scripts, notation, reference notes and artwork have their own folders. Sessions, original recordings, samples, stems, mixes and masters go in `local/`. As with video, **back up `local/` yourself**. Signed agreements go in `local/agreements/`, which AI assistants must not read.

### Social media

**Social media content** is for planning, writing and managing posts. It starts with `docs/developer/content-strategy.md`. `docs/developer/content-calendar.md` shows what goes out, where, when and who approved it, and each post has a folder in `posts/`. Agents prepare posts and replies; you approve and publish them, and never share account passwords. Photos and video go in `local/`, so back them up separately.

### 3D, CAD and simulation

- **3D model or scene** starts with `docs/developer/model-spec.md`: units, scale, detail limits, textures and export formats.
- **CAD or product design** starts with `docs/developer/design-requirements.md`: dimensions, tolerances, materials, loads and how it is made. Record every version you send out in `docs/developer/release-record.md`.
- **Simulation** starts with `docs/developer/simulation-plan.md`: the question, assumptions, inputs and accuracy. Compare its results with known answers in `docs/developer/validation.md`.

AI assistants can be confidently wrong about sizes, strength and results. Have a qualified person check anything that could hurt someone or cause damage before you make it or rely on it.

### Web apps and security

Choose **Web app** when people sign in or save data, and **Website** for pages people mostly read. A web app starts with `docs/developer/web-app.md`: accounts and permissions, data, connections and hosting.

Every software project gets basic security rules in `AGENTS.md`; websites and web apps get more. The **Security hardening** extra adds:

- `docs/developer/security.md`, a security plan with a checklist that follows the [OWASP Top 10:2025](https://top10.owasp.org/2025/)
- `docs/developer/launch-checklist.md`, for going live, regular upkeep and what to do in a breach
- `SECURITY.md`, which tells people how to report a problem
- `.github/dependabot.yml`, so GitHub proposes package updates once the project is there. Turn on Dependabot alerts in the repository settings too

These lower the risk; they cannot make a product hack-proof. Get an independent security test before launching anything that handles payments, health data or a lot of personal data.

### Improving or redesigning something that exists

These are extras, so they work with any kind of project:

- **Improve what already exists** appears when you add Scaff It to an existing project. The assistant studies the system first and fills in `docs/developer/current-system.md` (how it works, what must not break, a baseline and the backup) and `docs/developer/change-plan.md` (small changes, each with a check and a way back).
- **Redesign or rebuild** is for replacing a system, in the same project or a new one. `docs/developer/redesign-plan.md` covers your rights to the original, what to keep, change or drop, and how to move over. Put reference copies in `local/original-system/`. Scaff It gives no legal advice; check that you may redesign something you do not own.

If your project already has its own `AGENTS.md`, Scaff It keeps it, so the new rules are not added there. Ask your assistant to read the documents above and to copy the rules you want. An existing `.gitignore` is kept too: check that it ignores `local/` before you put anything there.

### Writing and research projects

**Writing or research** is for a thesis, article, paper or report. It is built to catch invented references:

- The assistant records each source in `sources/sources.toml` with the exact supporting words, and cites it in the text as `[@source-id]`.
- You open the source and confirm it with `python sources/check_sources.py --verify source-id`. This needs a real terminal window, so an assistant cannot normally answer for you.
- `python sources/check_sources.py` fails until every cited source is complete and verified. It also runs as part of `verify.py`. Python 3.11 or newer is needed on your computer.
- With the Enforced AI safety rules extra, supported tools also block changes to the verification record, the check and `data/raw/`.

It reads Word (`.docx`), Markdown, LaTeX and text files in `manuscript/`. It cannot judge whether a source is reliable or supports the sentence, so read the cited passages yourself before submitting.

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

**Ready-made workflows.** Six workflows live in `.agents/skills/`, with a copy in each selected tool's own folder (`.claude/skills/`, `.github/prompts/`, `.cursor/commands/`, `.windsurf/workflows/`). Codex and Antigravity read `.agents/skills/` directly.

- **start-session**: read the project notes, check Git and who worked last, and summarize where things stand.
- **build-task**: carry out one feature, fix or other change from start to finish. The assistant agrees what "done" means, studies what exists, makes the smallest change that works, tries the real result as a user would, fixes its own mistakes, cleans up, and reports what it ran and what it did not check. After three failed attempts at the same problem it stops and asks you. Small fixes use a shorter version.
- **checkpoint**: after every finished task, run the checks and bring the checkpoint, decisions and plan up to date.
- **handoff**: only when you switch to another assistant or session, prepare everything it needs. Ask for it before you switch; an assistant cannot tell that you are about to. `START-HERE.md` has the steps and messages to copy.
- **security-audit**: look for security weaknesses in the code and settings and save the findings in `.agent/reviews/`, without changing anything. Use a different AI tool from the one that wrote the code if you can.
- **spec-interview**: the AI asks you one question at a time until the project documents are complete: `PROJECT_SPEC.md`, plus the ones your choices add, such as the architecture notes, game design document, sitemap, style guide, learning objectives, AI features guide or AI threat model. It also writes the README's one-sentence description and offers to continue with optional documents. You can stop and continue later.

**Missed handoffs.** Assistants record who is working with `.agent/session.py`. When a new session starts, it checks whether the last assistant handed off and which files changed since. If something is missing, the assistant tells you and asks before it continues. The record, `.agent/session.json`, stays on your computer and out of Git, so it cannot see a handoff missed on another computer. Seeing changed files needs Git. Assistants run this check because their instructions say so; if one skips it, ask for the start-session workflow.

**One command for every check.** `python .agent/verify.py` runs the project's code checks, the readiness check and the safety check, then prints one summary. A check whose tool is not installed is shown as SKIP, never as a pass. A new project reports a readiness failure until those documents are filled in; that is intended.

**More optional extras.**

- **GitHub checks on every change** adds `.github/workflows/checks.yml`, which runs `verify.py` on every pull request once the project is on GitHub. Make it a required check so AI-written changes are checked before they reach the main version.
- **AI features in the product** is for products that use an AI model themselves. It adds `prompts/`, `evals/` (quality tests for AI output) and `docs/developer/ai-features.md` for model choice, costs, private data and keys, plus the private-settings files. For security it adds `docs/developer/ai-threat-model.md` (what the AI can see and do, and the defences) and starter attack tests in `evals/security/`, covering hidden instructions, data leaks, unsafe output, tool misuse and cost abuse. The readiness check fails until the threat model is filled in.

## Enforced AI safety rules

The optional extra **Enforced AI safety rules** is offered when you choose at least one AI tool. Written rules in `AGENTS.md` only ask an assistant to behave; this extra makes the supported tools check them:

- `.agent/guard.py` checks each file read, file change and shell command before the AI tool runs it. It blocks:
  - secret files (such as `.env` and `*.pem`, but not `.env.example`)
  - private data about people, such as the participant data, consent forms and recordings from the user testing extra
  - commands that download code and run it straight away (`curl ... | sh` and similar)
  - changes under protected paths, and changes to the guard rails themselves, the code-check hook, AI tool hook settings, MCP server settings and `CODEOWNERS`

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

## Code checks after every AI edit

The optional extra **Code checks after every AI edit** is offered when you choose an AI tool and either Python or Node.js + TypeScript. After Claude Code or Codex changes a code file, `.agent/lint_hook.py` checks that file and gives any problems back to the assistant, so mistakes are fixed while it is still working on them.

- **Python** files are checked with Ruff from `.venv-lint`, `.venv` or your computer.
- **JavaScript and TypeScript** files are checked with the ESLint installed in the project's `node_modules`.
- It reports problems and never changes your code. It installs and downloads nothing.
- Secret files, private data folders and files outside the project are skipped.
- If the linter is missing, slow or broken, the edit is simply not checked and the assistant carries on.

It starts working once Ruff or ESLint is installed. To see whether it is active, run `python .agent/lint_hook.py check PATH` on one of your code files: OK or a list of problems means it works, and SKIP says why it does not.

Codex uses the hook only after you mark the project as trusted and review the hook. Other AI tools get a written rule in `AGENTS.md` instead.

**ESLint settings are code.** ESLint runs `eslint.config.mjs`, so with this extra that file runs after each JavaScript or TypeScript edit, including when an assistant has just changed it. Choose the extra only for projects you trust. Ruff settings cannot run code. With **Enforced AI safety rules**, assistants cannot edit the hook script or the hook settings.

To add it to an existing project, name every extra you want to keep as well, for example `--update "C:/Projects/MyProject" --features agent_guardrails,lint_after_edit`.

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
