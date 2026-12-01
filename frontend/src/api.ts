import type {
  DictationResult, Doctor, ExportResponse, FieldSpec, FormDraft, Health, KnowledgeEvaluation, KnowledgeImportResult, OutpatientCatalog, OutpatientDraft, Patient, ReviewDecision, ReviewedVisit, Sample, Segment, SuggestionDecision, SuggestionRun, Transcript,
} from "./types";

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, init);
  let body: unknown = null;
  try {
    body = await r.json();
  } catch {
    /* non-JSON error page */
  }
  if (!r.ok) {
    let msg = (body as { detail?: unknown } | null)?.detail;
    if (Array.isArray(msg)) msg = msg.map((d: { msg?: string }) => d.msg).join("; ");
    throw new Error(typeof msg === "string" && msg ? msg : `HTTP ${r.status}`);
  }
  return body as T;
}

const postJson = <T>(path: string, body: unknown, headers?: Record<string, string>) =>
  call<T>(path, { method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body) });

export const api = {
  health: () => call<Health>("/health/ready"),
  catalog: () => call<FieldSpec[]>("/v2t/v1/catalog"),
  samples: () => call<Sample[]>("/v2t/v1/samples").catch(() => [] as Sample[]),
  outpatientCatalog: () => call<OutpatientCatalog>("/v2t/v2/outpatient/catalog"),
  patients: () => call<Patient[]>("/v2t/v2/patients"),
  doctors: () => call<Doctor[]>("/v2t/v2/doctors").catch(() => [] as Doctor[]),
  outpatientDraft: ({ draft, transcript }: DictationResult) => postJson<OutpatientDraft>("/v2t/v2/outpatient/drafts", { draft, transcript }),
  suggestions: (visit: ReviewedVisit) => postJson<SuggestionRun>("/v2t/v2/outpatient/suggestions", visit),
  evaluateKnowledge: () => postJson<KnowledgeEvaluation>("/v2t/v2/knowledge/evaluate", {}),
  importKnowledge: (url: string, category: string, token: string) =>
    postJson<KnowledgeImportResult>("/v2t/v2/knowledge/import", { url, category },
      token ? { "X-Knowledge-Import-Token": token } : undefined),
  exportOutpatient: (visit: ReviewedVisit, plan?: { revision: string; run_id: string; decisions: SuggestionDecision[] }) =>
    postJson<ExportResponse>("/v2t/v2/outpatient/exports", { ...visit, plan }),

  /** ASR only, one chunk of a live visit or a whole uploaded file. */
  transcribe(caseId: string, dictationId: string, audio: Blob, filename: string) {
    const fd = new FormData();
    fd.append("case_id", caseId);
    fd.append("dictation_id", dictationId);
    fd.append("audio", audio, filename);
    return call<Transcript>("/v2t/v1/transcriptions", { method: "POST", body: fd });
  },

  /** Normalize → extract → validate the whole (growing) raw transcript. */
  extract(caseId: string, dictationId: string, asrModel: string, segments: Segment[]) {
    return postJson<DictationResult>("/v2t/v1/dictations/transcript", {
      case_id: caseId,
      transcript: { dictation_id: dictationId, asr_model: asrModel, segments },
    });
  },

  exportForm(draft: FormDraft, verifiedBy: string, decisions: ReviewDecision[], elapsedS: number) {
    return postJson<ExportResponse>("/v2t/v1/exports", {
      draft,
      review: { verified_by: verifiedBy, decisions },
      elapsed_s: elapsedS,
    });
  },
};
