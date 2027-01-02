# Maintaining Scaff It

See the [brand guide](BRANDING.md) for the selected logo, colours, and plain-language messaging.
See [publication guidance](PUBLICATION.md) for shared project documents and local-only material.

## Layout

- Scaff It.cmd and src/project_scaffolder.py open the complete Windows menu.
- src/setup_window.py opens the guided setup window; the portable Scaff It.exe opens it when
  double-clicked (`--menu` for the text menu, any other flag for the command line).
- Setup Existing Project.cmd is an alternate entry point.
- src/new_project.py exposes the direct command-line interface (`--quick` for Quick setup).
- src/scaffolder/ contains intake, profile loading, resolution, rendering, path safety, creation/recovery, existing-project adoption, Git, and lint adapters.
- src/layers/ contains TOML profiles; src/templates/v2/ contains document templates.
- tests/ contains standard-library unittest cases. .agent/ holds concise maintenance context.

Beginner guidance is profile data. Every visible layer has `description` (what it is,
when to choose it) and `chosen` (what it does to the project); AI layers add
`first_session` (how to open the project in that tool); `recommended = true` marks
an extra in the window (it is never chosen in advance) and lists it in START-HERE.md when skipped. Plain-language terms
live in src/layers/glossary.toml. src/scaffolder/guide.py turns these into the review
summary and START-HERE.md. The window is src/scaffolder/tooling/window.py (screens and wording)
and look.py (colours, sizes, fonts and rounded shapes, drawn with tkinter alone) over
wizard.py (question order and answers, tested without a display), which reuses resolve, apply,
adoption and update, so the preview-before-write and keep-edited-files rules are shared.

Tk paints each widget separately. Put `@steady` (look.py) on any window method that rebuilds
much of the screen: on Windows it holds a picture of the old screen in front until the new
one is painted, so no half-drawn screen shows.

Profile keys that steer the questions (validated in src/scaffolder/layers.py):

| Key | Effect |
| --- | --- |
| `group` | The broad kinds of project a category is listed under; the kinds are in guide.py. |
| `quick_asks` | Questions Quick setup must still ask for this category. |
| `offers` | Limits a kind of choice to these options, such as phones for a mobile app. |
| `suits` | Hides an option that fits poorly. Unlike `requires`, it never rejects a project. |
| `suggest_undecided` | Recommends leaving the technology undecided. |
| `ask_name` | Asks the person to type a name, for choices that are not listed. |
| `last` | Lists the option after the others. |
| `system` | The operating system a platform matches, used to suggest this computer. |
| `package_ecosystems` | Package types to put in the Dependabot settings. |

A layer with `auto_when = ["kind:id", ...]` joins automatically, as an implied layer, once
every listed layer is selected. The AI guard adapters use it to combine the optional
guard extra with each selected AI tool without technology names in the core. The
`claude_code_lint` and `codex_lint` adapters do the same for the `lint_after_edit` extra.

`--update` (src/scaffolder/update.py) re-renders a project from its descriptor with the
original creation date, then compares LF-normalised hashes with the recorded
managed files: missing files are added, files matching their record are refreshed,
and edited or deleted files are kept. It never deletes files or changes Git settings.
Keep generated output deterministic apart from the creation date, or every update
will report changes.

Resource lookup is relative to modules. Keep layers and templates alongside the
package. Keep technology-specific rules in profile data. Existing-project setup
preserves files, descriptors, and Git history. Existing ignore rules need owner
review. Filesystem rechecks do not promise race-free concurrent-path protection.

## Checks

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m unittest discover -s tests -v
python .agent/check.py
python .agent/safety_check.py
git diff --check
```

Install development dependencies only with consent. Tests use temporary projects;
first-commit behavior is mocked. A Windows symlink case skips if privileges are
unavailable. GitHub Actions runs the source checks on Windows with Python 3.14.10.
Templates use LF in fresh checkouts to keep generation and hashes deterministic.

## Portable Windows build

Use official 64-bit Python 3.14.10 or newer on Windows. Create an isolated build
environment, install requirements-build.txt, and download the matching official
Python license page to build/python-VERSION-license.html.

```powershell
python -m venv build/windows-venv
build/windows-venv/Scripts/python.exe -m pip install -r requirements-build.txt
build/windows-venv/Scripts/python.exe tools/build_windows.py
```

Output: dist/windows/Scaff It/ and dist/Scaff-It-Windows.zip. Preserve prior output
before rebuilding; the script refuses to overwrite it. Keep _internal and notices
beside Scaff It.exe. Python 3.14 Tcl/Tk 9 notices are inside runtime library ZIPs;
the build retains them explicitly. Do not reexecute the frozen bootloader as a
Python interpreter. Python lint checks use bundled native Ruff after consent.

Verify the extracted ZIP with no Python/Git/npm on PATH: --check-runtime, --help,
menu cancellation, dry-run, real new/additive creation, preservation, and offline
Ruff pass/failure. Record the SHA-256 checksum and verify the actual public asset
bytes after publishing. Clean-profile/VM and real junction acceptance remain open.

See [security scope](SECURITY_AUDIT.md) and [license provenance](PROVENANCE.md).
