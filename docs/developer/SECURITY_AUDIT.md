# Security verification and scope

Public baseline reviewed: 2026-11-04. Scaff It 0.1.0.

The public repository starts from a reviewed source snapshot with independent Git
history and public/noreply attribution. Local working material, recovery backups,
installed environments, caches, and previous Git databases are excluded.

## Checks

- Scan all candidate and staged files for credential patterns without emitting values.
- Review documentation, metadata, filenames, and commit identity for private details.
- Run Ruff, unittest, readiness, safety, and whitespace checks.
- Run hosted checks on pushes and pull requests with pinned Actions, read-only
  repository permissions, and checkout credentials not retained on disk.
- Build the portable app with security-patched Python 3.14.10 and retain Python,
  Tcl/Tk, Ruff, and PyInstaller notices. Verify ZIP integrity and a SHA-256 checksum.
- Verify the extracted app's runtime/Tk/resources, CLI/menu, dry-run, new/existing
  project operations, file preservation, and offline lint pass/failure without
  Python, Git, or npm on PATH.

## Limits

The optional AI guard (`.agent/guard.py`) is a guard rail, not a sandbox. Shell
commands are matched by the file names they mention, input it cannot parse is
allowed so a tool update cannot lock users out, and each AI tool decides whether
to run project hooks (Codex needs a trusted project; Antigravity permissions are
user settings). Hook formats follow each tool's documentation as of 2026-12-15.
Download-and-run detection covers common forms (`curl ... | sh`, `sh -c "$(curl ...)"`,
`iex (irm ...)`); other ways to fetch and execute code are not recognised. Private-data
paths are matched by folder, so copies outside those folders are not protected. Prompt-
injection guidance in generated projects is written policy; no tool can enforce it fully.

The optional `lint_after_edit` extra runs a linter after each AI edit. ESLint
configuration is code, so an assistant that can edit `eslint.config.*` can have it
run without a separate command approval. The extra is opt-in and says so. Ruff
settings are data. The hook starts only the project's own ESLint and virtual
environments, or programs installed outside the project, and never downloads.

Heuristic scanning cannot prove the absence of every encoded, split, unknown-format,
or semantically private value. Review future diffs before publishing. Existing
ESLint configuration executes code; run tooling only in projects you trust.
The optional Node dependency graph needs a fresh audit when resolved or updated;
no Node lockfile here establishes a current transitive dependency inventory.

Filesystem rechecks are not atomic protection against a hostile process changing
paths concurrently. Clean Windows profile/VM and real symlink/junction acceptance
remain open. The unsigned initial release is not a penetration-test certification.

## Initial release verification

- Python 3.14.10 regression suite: 143 cases, 142 passed and one existing Windows symlink-privilege skip.
- Ruff, readiness, repository safety, and whitespace checks pass.
- Extracted Windows ZIP passes runtime/Tk/resources, menu/help, no-host-tools PATH, dry-run, real new/existing creation, preservation, and offline Ruff pass/failure checks.
- All 42 profiles, current scanner content, component notices, and standalone package security documentation are retained.
- ZIP size: 24597880 bytes.
- ZIP SHA-256: `b1ce46c98269e20b42675092522d23467fc221bf5340470cff4d3a3d910b6937`.
- [Hosted checks passed](https://github.com/asrulnasirudin/scaff-it/actions/runs/41769541911). The public v0.1.0 ZIP/checksum were independently downloaded and verified; a public clone matches the released source tree.
