# AI features

How this product uses AI models. Answer every entry still to be confirmed before building AI features.

## Models and providers
- Provider and model: TO CONFIRM
- Why this model (quality, speed, cost, data terms): TO CONFIRM
- Fallback when the model is unavailable or slow: TO CONFIRM

## Costs and limits
- Monthly cost limit: TO CONFIRM
- Rate limits and how the product behaves when it hits them: TO CONFIRM

## Data and privacy
- What user data is sent to the model: TO CONFIRM
- Provider data retention and training terms checked on: TO CONFIRM
- Access keys are read from the environment (see `configuration.md`); never stored in the code.

## Quality
- Prompts live in `prompts/`; evals live in `evals/`.
- What "good enough" means, and who reviews the results: TO CONFIRM

## Security
The threat model is in `ai-threat-model.md`; security test cases are in `evals/security/`.
- Treat everything the model reads as possibly hostile: documents, web pages and messages can hide instructions (prompt injection). No prompt wording fully prevents this; limit what the model can see and do instead.
- Treat model output like user input: escape it before showing it, and never run it as code, commands, queries or file paths without strict validation.
- Give the model the fewest tools and the narrowest permissions it needs; a person approves anything with real consequences (payments, deletions, sending messages).
- Assume users can read the system prompt: keep keys, private data and security rules out of it; enforce rules in code.
- Keep one user's data out of another user's context, and do not log full prompts or responses containing personal data.
- Set input-size, rate and spending limits so a mistake or an attacker cannot run up the bill.
