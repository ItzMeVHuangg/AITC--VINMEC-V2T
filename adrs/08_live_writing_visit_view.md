# 08. Live-writing visit view: re-extract the growing transcript after every turn

- Date: 2026-11-20
- Status: Accepted (Owner request 2026-11-20: "show the screen like a real visit; the doctor sees the form being filled
  as the conversation goes")

## Context

The web app (ADR 05/07) extracted once, after the recording was finished. The Owner wants a live-writing view: each
field appears on the form as soon as it has been said. Whisper-1 and the extractors are batch APIs; there is no
streaming extractor.

## Decision

1. **Client-assembled transcript, re-extracted per turn.** The browser keeps the raw turns and, after every finished turn,
   sends the whole transcript to `POST /v2t/v1/dictations/transcript` (normalize → extract → validate, same pipeline).
   At most one request is in flight; turns arriving meanwhile are batched into the next request.
2. **Live microphone = chunked ASR.** The browser cuts the recording at pauses (level-based, ≥ 1.6 s of audio, ≤ 18 s)
   into standalone files and sends each to `POST /v2t/v1/transcriptions` (ASR only). Silent chunks are never sent
   (whisper invents text on silence). Audio stays in the browser for replay; the server deletes the temp file at once.
3. **Diff by field key** (`name#n`): only new or changed entries are animated. If a value the doctor already decided on
   changes because of later speech, the decision is dropped and the entry is flagged "updated" — it must be reviewed again
   (invariant 1).
4. Sample visits, pasted text and uploaded files are replayed at speaking pace (1×/2×/4×) through the same loop. Speaker
   labels are shown but never sent to the server (ADR 06).

## Alternatives considered

- Extract only the new turn — cheaper, but loses context across turns (question in one turn, answer in the next) and
  breaks self-correction ("last statement wins").
- Server-side session state / websockets — more moving parts and server-held PHI; the stateless endpoint is enough.

## Consequences

- One extraction call per turn (bounded by the single in-flight request): with the OpenAI provider this costs roughly
  turns × one gpt-4.1 call per visit; the rule extractor is instant and free.
- LLM non-determinism can make a field flicker between runs; validators still run on every result.
- Chunk boundaries can split a sentence; the transcript is still extracted as a whole, so this only affects display.
