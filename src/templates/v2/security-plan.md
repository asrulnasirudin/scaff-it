# Security plan

What needs protecting and how. The checklist follows the OWASP Top 10:2025
(https://top10.owasp.org/2025/); for detailed requirements see the OWASP Application Security
Verification Standard (ASVS). This lowers the risk. It does not make the product hack-proof.

## What we protect
- Data and functions that matter most, and what happens if they leak, change or stop: TO CONFIRM
- Who might attack or misuse it, and why: TO CONFIRM
- Ways in: public pages, sign-in, uploads, connections, admin tools, build and hosting accounts: TO CONFIRM

## Decisions
- Sign-in method, and extra protection for administrators (or "no accounts"): TO CONFIRM
- Who may do what (or where this is written): TO CONFIRM
- Where secrets are kept on the live system, and who can reach them: TO CONFIRM
- What is encrypted, moving and stored: TO CONFIRM
- What is logged, who is alerted, and how long logs are kept: TO CONFIRM
- Laws, contracts or payment rules that apply, checked by the owner: TO CONFIRM

## Checklist
For each line, note where it is handled in the code and how it was tested, or why it does not apply.

| Risk (OWASP Top 10:2025) | What we do about it | Where, and how it was tested |
| --- | --- | --- |
| A01 Broken access control | Check permission for each record on the server; refuse by default | |
| A02 Security misconfiguration | Secure defaults, no sample accounts, debug off, security headers | |
| A03 Software supply chain failures | Few, known packages; versions locked; alerts on; updates reviewed | |
| A04 Cryptographic failures | HTTPS; proven libraries; passwords stored with a slow password hash | |
| A05 Injection | Parameters for queries and commands; escaped output | |
| A06 Insecure design | Limits and abuse cases considered before building | |
| A07 Authentication failures | Limited attempts, safe recovery, sessions that end | |
| A08 Software or data integrity failures | Trusted build and update sources; no unsafe loading of data | |
| A09 Security logging and alerting failures | Important events logged without secrets; someone is alerted | |
| A10 Mishandling of exceptional conditions | Errors refuse the action, undo part-finished work, reveal nothing | |
