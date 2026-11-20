# T-004 — ASR adapter + benchmark

- Sprint: 01 · Status: [~]
- Read first: `specs/pipeline.md` §2, `specs/metrics.md`
- Clinical review: not needed

## Goal

Choose the local ASR model by WER/CER/MTER/RTF on synthetic recordings.

## Result so far (2026-11-19)

- `src/v2t/asr/faster_whisper.py`: lazy loading, `language=vi`, hotwords (abbreviations / proper names first) +
  initial_prompt from the lexicon, confidence, `close()` frees VRAM. Tested with a fake engine.
- `eval/run_asr_benchmark.py`: WER/CER, MTER, spine-level + number recall, RTF; saves transcripts to `data/asr/` for
  the extraction eval.
- **Not measured**: no audio yet (T-003); the dev machine has an MX550 2 GB and the CUDA wheels (end of `requirements.txt`) are not installed.

## Next

Install the CUDA wheels noted in `requirements.txt`, convert PhoWhisper to CT2 (command in the module docstring), run
`--models large-v3-turbo models/phowhisper-medium-ct2`, record results + an ADR choosing the model.
