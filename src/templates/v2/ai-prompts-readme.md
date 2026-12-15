# prompts/

Prompt templates the product sends to AI models. Treat them like code:

- One file per prompt, named for what it does (for example `summarize-ticket.md`).
- Note at the top of each file which model and settings it was tested with.
- Change prompts in small steps and run the evals in `evals/` after every change.
- Keep user data out of the files; insert it at run time.
