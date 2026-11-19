"""T-008 — extraction eval on the synthetic gold cases (eval/scripts/case_*.json).

Runs the gold transcript (= ideal ASR) or, with --asr-dir, real ASR output JSON through the configured pipeline
(rules only, or rules + LLM when LLM_BASE_URL/LLM_MODEL_EXTRACT are set) and reports field P/R/F1, status
confusion, value accuracy, hallucinations and "dangerous negatives" per dictation style (A/B).

    .venv/Scripts/python.exe eval/run_extraction_eval.py [--no-llm] [--out eval/results/extraction.json] [-v]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.v2t.container import Settings, build_service  # noqa: E402
from src.v2t.contract.draft import FormDraft, Transcript  # noqa: E402
from src.v2t.eval.metrics import ExtractionScore, score_extraction  # noqa: E402
from src.v2t.eval.spokenize import spokenize  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=str(ROOT / "eval" / "scripts"))
    ap.add_argument("--asr-dir", help="dir with <case>.<model>.json transcripts from run_asr_benchmark.py")
    ap.add_argument("--asr-model", help="model tag of the ASR transcripts to use with --asr-dir")
    ap.add_argument("--spoken", action="store_true",
                    help="convert gold transcripts to spoken form first (numbers/levels as words) — ASR-like stress test")
    ap.add_argument("--no-llm", action="store_true", help="rules only, even if an LLM is configured")
    ap.add_argument("--out", help="write the JSON report here")
    ap.add_argument("-v", "--verbose", action="store_true", help="print each error (synthetic data only)")
    args = ap.parse_args()

    settings = Settings.from_env()
    if args.no_llm:
        settings = Settings(**{**settings.__dict__, "extractor_mode": "rules"})
    service = build_service(settings)

    totals: dict[str, ExtractionScore] = {"all": ExtractionScore()}
    per_case, latencies = [], []
    for path in sorted(Path(args.cases).glob("case_*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        transcript = Transcript(**case["transcript"])
        if args.asr_dir:
            asr_path = Path(args.asr_dir) / f"{path.stem}.{args.asr_model}.json"
            if not asr_path.is_file():
                continue
            transcript = Transcript(**json.loads(asr_path.read_text(encoding="utf-8")))
        elif args.spoken:
            transcript = transcript.model_copy(update={"segments": [
                s.model_copy(update={"text": spokenize(s.text)}) for s in transcript.segments]})
        t0 = time.perf_counter()
        result = service.run_transcript(transcript, case["case_id"])
        latencies.append(time.perf_counter() - t0)
        sc = score_extraction(result.draft, FormDraft(**case["gold"]))
        for key in (case["style"], "all"):
            totals.setdefault(key, ExtractionScore()).add(sc)
        per_case.append({"case": path.stem, "style": case["style"], "mix": case["language_mix"], **sc.summary(),
                         "warnings": sorted({w.code.value for w in result.warnings})})
        if args.verbose:
            for e in sc.errors:
                print(path.stem, e)

    confusion = {f"{g}->{p}": n for (g, p), n in sorted(totals["all"].status_confusion.items()) if g != p}
    report = {
        "extractor": service.extractor.name,
        "source": f"asr:{args.asr_model}" if args.asr_dir else ("gold-spoken" if args.spoken else "gold-transcript"),
        "cases": len(per_case),
        "by_style": {k: totals[k].summary() for k in sorted(totals, key=lambda k: (k == "all", k))},
        "status_errors": confusion,
        "latency_s": {"mean": round(sum(latencies) / len(latencies), 3) if latencies else None,
                      "max": round(max(latencies), 3) if latencies else None},
        "per_case": per_case,
    }
    print(f"extractor={report['extractor']}  source={report['source']}  cases={report['cases']}")
    print(f"{'style':<5} {'P':>6} {'R':>6} {'F1':>6} {'value':>6} {'halluc':>6} {'danger-':>7}")
    for k, s in report["by_style"].items():
        print(f"{k:<5} {s['precision']:>6} {s['recall']:>6} {s['f1']:>6} {s['value_accuracy']:>6} "
              f"{s['hallucinated']:>6} {s['dangerous_negatives']:>7}")
    print("status errors (gold->pred):", confusion or "none")
    print("latency mean/max s:", report["latency_s"]["mean"], report["latency_s"]["max"])
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
