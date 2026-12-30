# AI system (Hawa)

## Setup
In `.env`: `AI_PROVIDER=gemini`, `AI_API_KEY=your key`, `AI_MODEL=gemini-3.8-flash`.
Use `AI_PROVIDER=mock` to work without a key. Restart the app after editing `.env`.
All other settings are listed with defaults in `.env.example`.

## How one request flows (`app/services/ai_service.py`)
validate and clean -> safety screen -> cache -> hide contact details -> choose context ->
model (retries, backup model) -> format check -> rule checks -> second-model review ->
one repair attempt -> safe fallback -> log

## The 26 components

| # | Component | Where | What it really does |
|---|---|---|---|
| 1 | Input validation | ai/text_input.py | Length limits, readable text, one word for define |
| 2 | Preprocessing | ai/text_input.py | NFC, removes hidden characters, rejoins PDF lines |
| 3 | Context management | ai/context.py | Whole passage if short, relevant sentences if long |
| 4 | Memory | app.js, ai/text_input.py | Last 3 turns, kept in the browser tab only |
| 5 | Structured outputs | ai/prompts.py | A JSON schema for each task |
| 6 | Output validation | ai/checks.py | Required fields and types |
| 7 | Semantic validation | ai/checks.py | Language, relevance, length, lost warnings |
| 8 | Guardrails | ai/safety.py | No diagnosis, no links or HTML, crisis reply |
| 9 | Hallucination detection | ai/checks.py, ai_service.py | Numbers, names, exact quotes, second-model review |
| 10 | Fallback | ai/fallback.py, ai/provider.py | Backup model, then the reader's own sentences |
| 11 | Error handling | ai/provider.py, routes.py | Timeouts, API errors, blocked or cut-off replies |
| 12 | Retry | ai/provider.py | Temporary errors only, backoff, 75 s deadline, circuit breaker |
| 13 | Rate limiting | ai/limits.py | Per device, per minute and per day |
| 14 | Content moderation | ai/safety.py, ai/provider.py | Question screen and Gemini safety settings |
| 15 | RAG | ai/context.py, knowledge/ | Keyword-style retrieval (TF-IDF) and a team glossary |
| 16 | Function calling | ai/tools.py | For define: search the passage, look up the glossary |
| 17 | Orchestration | services/ai_service.py | Runs the steps above |
| 18 | Caching | ai/cache.py | 1 hour, in memory |
| 19 | Logging and monitoring | ai/monitoring.py | No text in logs; `/api/admin/metrics` |
| 20 | Evaluation | scripts/evaluate.py, eval/ | Pass rate, consistency, speed, tokens |
| 21 | Security | security.py, run.py | Headers, same-site POSTs, admin token, debugger off |
| 22 | Prompt injection | ai/safety.py, ai/prompts.py | Blocks in questions, warns for passages |
| 23 | Human-in-the-loop | ai/review.py, scripts/review.py | "Ask a person to check this" with consent |
| 24 | Token and cost | ai/limits.py | Output caps, daily budget, cost estimate |
| 25 | Feedback | feedback.js, ai/review.py | Helpful / Not helpful, without any text |
| 26 | Privacy | ai/privacy.py | Emails and phone numbers hidden from Google |

## API
`POST /api/assist` `{text, task, language, question?, history?: [{question, answer}]}`

| Task | Fields |
|---|---|
| simplify, explain, summary, define | task, result, language |
| voice_question | task, result, language, found_in_passage, evidence |
| visual_outline | task, result, language, title, steps: [{id, label}] |

Extra fields when they apply: `checks`, `answer_id`, `fallback`, `reason`, `notice`, `warning`,
`guardrail`, `context`, `cached`, `mock`.

`POST /api/feedback` `{answer_id, rating: "helpful"|"notHelpful"}`
`POST /api/review` `{answer_id, question, answer, note?, consent: true}`
`GET /api/admin/metrics` with header `X-Admin-Token`

Errors are `{"error": message}`: 400 bad or blocked input, 403 other website, 413 too long,
429 rate or usage limit, 501 no key, 502 provider or unusable reply, 504 timeout.
With `AI_FALLBACK=on`, simplify, explain, summary, outline and questions show the reader's
own text instead of a 429, 502 or 504.

## Limits (say these in the report)
- No system makes AI answers always right. The checks catch changed numbers, lost warnings,
  invented names and fake quotes; a wrong meaning can still pass.
- The word lists for safety and injection can be worded around.
- Rate limits, cache, budget and metrics are in memory, for one server, and reset on restart.
- Retrieval matches letters, not meaning, and an English question may miss Kiswahili text.
- Privacy hiding covers emails and phone numbers, not names or health details.
- Kiswahili messages, patterns and checks need review by a fluent speaker.

## Quota and data
On the free tier `gemini-3.8-flash` has a small daily allowance (about 20 requests was reported in
September 2026; see your limits in Google AI Studio). One answer can use two requests or more. The app
moves to the backup model when the limit is reached.
On the free tier Google may use what is sent to improve its products: do not use private documents.
Terms: https://ai.google.dev/gemini-api/terms
