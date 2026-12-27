# AI threat model

Fill this in before building AI features, and update it when the AI can see or do more.
Every entry still to be confirmed (marked in capitals) must be answered; `python .agent/check.py` fails until they are.

## 1. What the model can see
- Inputs (user messages, files, web pages, database records, retrieved documents): TO CONFIRM
- Which of these can someone other than the user influence (shared documents, emails, web content)? Text there can carry hidden instructions (prompt injection). TO CONFIRM
- Private data that may reach the model, and why it is needed: TO CONFIRM

## 2. What the model can do
- Tools and actions available to it (search, send, write, buy, delete): TO CONFIRM
- Actions that need a person's approval before they happen: TO CONFIRM
- Permissions of the credentials it uses (keep them to the minimum): TO CONFIRM

## 3. Where its output goes
- Shown to users (escape it before rendering as HTML or Markdown links): TO CONFIRM
- Used as code, commands, queries or file paths (validate against an allow-list first, or do not do it): TO CONFIRM

## 4. Limits
- Maximum input size, requests per user and monthly spend before the feature stops: TO CONFIRM

## 5. Worst cases and their defences
| What could go wrong | Defence | Tested by |
| --- | --- | --- |
| Hidden instructions in content make the model leak data or misuse a tool | TO CONFIRM | `evals/security/` |
| Model output injects HTML, script, SQL or shell commands | TO CONFIRM | TO CONFIRM |
| Someone runs up the AI bill | TO CONFIRM | TO CONFIRM |
