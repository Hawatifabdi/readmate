# Test results, 28 December 2026

Tested on the `fardosa-testing` branch (the main version of 27 December plus the word help changes), on one Windows
laptop in the app's built-in browser. Test again after the `hawa-ai` and `makena-app-design` branches are merged.

**Automated tests:** 123 passed, 0 failed.

"Simulated" means the browser's speech or microphone was replaced by a stand-in to check what the app does.
No one listened to the sound or spoke into a microphone.

| Check | English | Kiswahili |
|---|---|---|
| Survey: answer, skip, reset | Pass | Pass |
| Visual steps follow the text being read | Pass | Pass |
| Upload: PDF, TXT, and scanned, locked, damaged, empty, wrong-type and over 10 MB files | Pass | Pass |
| Read, pause, resume, repeat, stop | Pass (simulated) | Pass (simulated) |
| Ask by typing | Pass | Pass |
| Ask by voice | **Not tested** | **Not tested** |
| Microphone refused: message shown, typing still works | Not tested | Pass (simulated) |
| AI replies keep names, numbers and warnings | **Problem 1** | **Problems 1 and 2** |
| AI says when the passage has no answer | Pass (1 question) | Pass (1 question) |
| Quiz: up to three questions, right and wrong answers explained | Pass | Pass; wording needs a fluent speaker |
| Spelling help and hearing a word | Pass | Explains that spelling is English only |
| Word meanings and feedback buttons | Pass | Pass |
| Difficulty check | Pass | Explains that it is English only |
| All screen text changes language; the passage stays the same | Pass | Pass |
| Phone width (375 px) and 200% zoom: no sideways scrolling | Pass | Not tested |
| Keyboard only | Pass for spelling help; other parts not tested | Not tested |

## Problems found

| No. | Problem | How often | Owner |
|---|---|---|---|
| 1 | "Simplify" sometimes fails with "The AI service could not complete this request." Pressing again usually works. | 5 of 11 requests | Hawa |
| 2 | Kiswahili "Simplify" writes numbers as words: "vidonge 2 kwa saa 24" became "vidonge viwili kwa saa ishirini na nne". The meaning is kept, but the app promises to keep numbers unchanged. | 3 of 3 answers | Hawa |
| 3 | Explain and Summarise answers have no "AI-generated" label. | Always | Hawa, Makena |
| 4 | The test laptop has no Kiswahili voice, so Kiswahili cannot be read aloud on it. The app shows a message. | Always | Mumo: choose the demo device |

AI model used: `gemini-3.5-flash-lite`, with one short passage in each language. This is a small sample.

## Spelling help, before and after

Two lists of misspelled words. The first was used while improving the checker, so the second is the fairer test.

| List | Right word suggested, before | After | Right word first, before | After |
|---|---|---|---|---|
| 22 words used while improving | 16 | 22 | 14 | 21 |
| 30 new words | 14 | 23 | 12 | 18 |

It still misses some words, such as *enuf* (enough) and *naybor* (neighbour). It cannot notice a real word used in the
wrong place, such as *rite* for *write*.

## Still to do

- Listen to real speech and ask a question by voice, in both languages.
- A fluent speaker checks the Kiswahili (`docs/QUIZ_REVIEW.md` and the screen text).
- Repeat this table on the final merged version.
