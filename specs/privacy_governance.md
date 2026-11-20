# Privacy & governance

- Voice, transcripts and forms are sensitive health data (Vietnam Personal Data Protection Law 91/2025/QH15,
  Decree 13/2023) → handled as PHI.
- During the sprints: **synthetic data only**; speakers are team members (with consent). No recording in real clinics.
- **Approved exception (ADR 05):** while data is synthetic, the OpenAI API is used (`V2T_PROVIDER=openai`); the code
  refuses this mode unless `V2T_SYNTHETIC_ONLY` is on. Never used with real data.
- Local inference (faster-whisper, Ollama/vLLM) with `V2T_PROVIDER=local`. Cloud ASR/LLM with real data is forbidden and
  **blocked in code**: `assert_local_endpoint` refuses public LLM hosts; the API binds to `127.0.0.1` by default.
- `V2T_SYNTHETIC_ONLY=true` (default): the API refuses any `case_id` not starting with `MOCK_`.
- Audio uploaded to the API is written to a temp file and **deleted right after** recognition; replay audio exists only
  in the browser (object URL).
- Audio in `data/` (git-ignored) is deleted after evaluation; the retention policy for a pilot is OQ-02.
- Logs contain ids, field names and counts only — never transcript text or field values.
- Transcripts are untrusted data: the LLM prompt puts the transcript in a separate data block; output is forced through
  the schema + grounding validators.
- A pilot with real patients needs: department + Vinmec IT approval, recording consent, on-prem infrastructure
  (week-2 report §5).
