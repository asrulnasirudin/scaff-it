---
name: security-audit
description: Check this project's code and settings for security weaknesses, and save the findings for the owner. Changes no code. Use before a release and after changes to sign-in, permissions, data, payments, uploads or outside connections.
---

# Security audit

Look for real weaknesses and report them. Do not change code, settings or data during this workflow.

1. Read `AGENTS.md`, and `docs/developer/security.md` and `docs/developer/ai-threat-model.md` if they exist. Note the commit you check, and any uncommitted changes.
2. Tell the owner if you wrote the code yourself, and suggest that a different AI tool or a person also checks it.
3. List the ways in: pages, forms, addresses, files, commands, scheduled jobs, outside services and administrator tools.
4. Follow outside input through the code, and check each area that applies:
   - **Access:** permission is checked for each record on the server, and refused by default.
   - **Input and output:** queries, commands, file paths, HTML, uploads and fetched addresses are safe.
   - **Sign-in and sessions:** attempts are limited, recovery is safe, sessions end.
   - **Secrets and encryption:** none in code, history, logs or browser files; proven libraries are used.
   - **Settings:** debug, sample accounts, headers, cookies, allowed sites, cloud and file permissions.
   - **Packages and build:** versions are locked, sources are trusted, known weaknesses are checked.
   - **Errors and logs:** failures refuse the action, reveal nothing, and important events are logged.
   - **Misuse:** limits on money, quantity, speed and repeated actions.
5. Confirm each finding by reading the whole path in the code, or with a harmless test on a local copy. Never test a live system, use real accounts or data, or run attack tools without the owner's written approval.
6. Save `.agent/reviews/YYYY-MM-DD-security-audit.md` with: what was checked and how, what was **not** checked, and each finding with its file and line, how it could be misused, severity (Critical, High, Medium, Low), a suggested fix, and CONFIRMED or SUSPECTED. Show where a secret is, never its value.
7. If you found nothing in an area, write "no problem found", not "secure". Do not add findings to fill the list.
8. Give the owner a short summary, most serious first. Fix nothing until the owner chooses. After a fix, check the finding again and record the result in the same file.
