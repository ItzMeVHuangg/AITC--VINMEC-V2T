"""T-004 — ASR benchmark: WER / CER / MTER (lexicon terms) / spine-level & number recall / RTF per model.

Audio (git-ignored, synthetic scripts read aloud — T-003) is expected as
    data/audio/case_XXX__<speaker>__<style>.wav     e.g. data/audio/case_001__spk1__A.wav
Each model is loaded once, run on every file, then freed (fits a 6 GB GPU).

    .venv/Scripts/python.exe eval/run_asr_benchmark.py --models large-v3-turbo models/phowhisper-medium-ct2 \
        [--device cuda --compute-type int8_float16] [--no-normalize] [--out eval/results/asr.json]

Writes the (normalized) transcripts to data/asr/<case>.<model>.json for run_extraction_eval.py --asr-dir.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.v2t.asr.faster_whisper import FasterWhisperStt  # noqa: E402
from src.v2t.contract.draft import Transcript  # noqa: E402
from src.v2t.eval.metrics import entity_accuracy, term_error_rate, wer_cer  # noqa: E402
from src.v2t.normalize.lexicon import load_lexicon  # noqa: E402
from src.v2t.normalize.normalizer import RuleNormalizer  # noqa: E402


def _tag(model: str) -> str:
    return Path(model).name.replace("/", "_")


def _mean(xs: list[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 4) if xs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--audio-dir", default=str(ROOT / "data" / "audio"))
    ap.add_argument("--cases", default=str(ROOT / "eval" / "scripts"))
    ap.add_argument("--asr-out", default=str(ROOT / "data" / "asr"))
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--compute-type", default="int8_float16")
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--no-lexicon", action="store_true", help="disable hotwords/initial_prompt (ablation)")
    ap.add_argument("--no-normalize", action="store_true", help="score raw ASR text (ablation)")
    ap.add_argument("--out")
    args = ap.parse_args()

    audio = sorted(p for p in Path(args.audio_dir).glob("case_*.*") if p.suffix.lower() in {".wav", ".flac", ".mp3", ".m4a", ".webm", ".ogg"})
    if not audio:
        print(f"no audio in {args.audio_dir} (T-003: record eval/scripts/case_XXX.txt)", file=sys.stderr)
        return 1
    lexicon = load_lexicon()
    normalizer = RuleNormalizer(lexicon=lexicon)
    Path(args.asr_out).mkdir(parents=True, exist_ok=True)
    report: dict = {"models": {}}

    for model in args.models:
        stt = FasterWhisperStt(model, device=args.device, compute_type=args.compute_type, beam_size=args.beam_size,
                               lexicon=None if args.no_lexicon else lexicon)
        rows = []
        for path in audio:
            case_stem = path.stem.split("__")[0]
            case_file = Path(args.cases) / f"{case_stem}.json"
            if not case_file.is_file():
                continue
            ref_t = Transcript(**json.loads(case_file.read_text(encoding="utf-8"))["transcript"])
            t0 = time.perf_counter()
            hyp_t = stt.transcribe(path, ref_t.dictation_id)
            elapsed = time.perf_counter() - t0
            if not args.no_normalize:
                hyp_t = normalizer.normalize(hyp_t)
            (Path(args.asr_out) / f"{path.stem}.{_tag(model)}.json").write_text(
                hyp_t.model_dump_json(indent=1), encoding="utf-8")
            ref = " ".join(s.text for s in ref_t.segments)
            hyp = " ".join(s.text for s in hyp_t.segments)
            wer, cer = wer_cer(ref, hyp)
            mter, n_terms = term_error_rate(ref, hyp, list(lexicon.terms))
            ent = entity_accuracy(ref, hyp)
            dur = stt.last_audio_duration_s or 0
            rows.append({"file": path.name, "wer": round(wer, 4), "cer": round(cer, 4), "mter": round(mter, 4),
                         "terms": n_terms, **ent, "rtf": round(elapsed / dur, 3) if dur else None})
            print(f"{_tag(model):<28} {path.name:<32} WER {wer:.3f} CER {cer:.3f} MTER {mter:.3f}")
        stt.close()
        report["models"][_tag(model)] = {
            "files": len(rows),
            **{k: _mean([r[k] for r in rows]) for k in ("wer", "cer", "mter", "spine_levels", "numbers", "rtf")},
            "rows": rows,
        }
    print(json.dumps({m: {k: v for k, v in r.items() if k != "rows"} for m, r in report["models"].items()}, indent=1))
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
