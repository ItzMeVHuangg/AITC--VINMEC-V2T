/* Mirrors of the backend models (src/v2t/contract/*.py, specs/form_contract.md). */

export type FieldKind = "finding" | "text" | "number";
export type Status = "positive" | "negative" | "present" | "not_assessed" | "unknown";
export type Value = string | number | null;

export interface FieldSpec {
  name: string;
  group: string;
  kind: FieldKind;
  label_vi: string;
  min_value: number | null;
  max_value: number | null;
  multiple: boolean;
}

export interface Evidence {
  segment_id: string;
  quote: string;
}

export interface FieldDraft {
  name: string;
  status: Status;
  value: Value;
  evidence: Evidence[];
  confidence?: number | null;
}

export interface FormDraft {
  case_id: string;
  dictation_id: string;
  fields: FieldDraft[];
}

export interface Segment {
  segment_id: string;
  start_s: number;
  end_s: number;
  text: string;
  confidence?: number | null;
  raw_text?: string | null;
}

export interface Transcript {
  dictation_id: string;
  language?: string;
  asr_model: string;
  segments: Segment[];
}

export interface PipelineWarning {
  code: string;
  field?: string | null;
  segment_id?: string | null;
  detail?: string | null;
}

export interface DictationResult {
  dictation_id: string;
  case_id: string;
  asr_model: string;
  transcript: Transcript;
  draft: FormDraft;
  warnings: PipelineWarning[];
}

export interface Health {
  asr: boolean;
  cloud: boolean;
  credentials: boolean;
  synthetic_only: boolean;
  extractor: string;
}

export type Speaker = "doctor" | "patient" | "relative" | "";

export interface SampleTurn {
  segment_id: string;
  text: string;
  start_s: number;
  end_s: number;
  speaker: Speaker;
}

export interface Sample {
  id: string;
  case_id: string;
  style: string;
  topic: string;
  turns: SampleTurn[];
}

export type Action = "accept" | "edit" | "reject";

export interface Decision {
  action: Action;
  status?: Status;
  value?: Value;
  editing?: boolean;
}

export interface ReviewDecision {
  index: number;
  action: Action;
  status?: Status;
  value?: Value;
}

export interface ReviewStats {
  accepted: number;
  edited: number;
  rejected: number;
  undecided: number;
}

export interface ExportResponse {
  form: { case_id: string; fields: Record<string, unknown>; outpatient?: unknown };
  stats: ReviewStats | null;
}

export type MedicationRow = Record<string, string>;
export type CellValue = string | number | string[] | MedicationRow[];

export interface OutpatientSlot {
  name: string;
  label: string;
  kind: "text" | "number" | "choice" | "multi" | "medications" | "date" | "datetime-local" | "pressure";
  options: string[];
  when: [string, string] | null;
  manual: boolean;
}

export interface OutpatientCatalog {
  version: string;
  medication_columns: Record<string, string>;
  patient_fields?: Record<string, string>;
  forms: { id: string; label: string; groups: { label: string; fields: OutpatientSlot[] }[] }[];
}

export interface Candidate {
  name: string;
  value: CellValue;
  evidence: Evidence[];
}

export interface OutpatientDraft {
  candidates: Record<string, Candidate>;
  summary: { name: string; label: string; status: Status; value: CellValue | null; evidence: Evidence[]; group: string }[];
  spoken: { name: string; segment_id: string; quote: string }[];
}

export interface ReviewedVisit {
  draft: FormDraft;
  transcript: Transcript;
  review: { verified_by: string; decisions: ReviewDecision[] };
  values: Record<string, CellValue>;
  accepted: string[];
  rejected: string[];
  spoken: OutpatientDraft["spoken"];
  patient_id?: string;
  visit_time?: string;
  doctor_id?: string;
  carried?: string[];
}

/** What the previous visit recorded (ADR 13); carryable fields can be taken into the new record. */
export interface LastVisit {
  visit_date: string;
  diagnosis: string;
  medical_history?: string | null;
  allergy_status?: string | null;
  allergens?: string | null;
  home_medication_status?: string | null;
  home_medications?: MedicationRow[] | null;
}

/** The examining doctor (ADR 13). `phrases` are the defaults for their phrase book. */
export interface Doctor {
  doctor_id: string;
  name: string;
  title: string;
  specialty: string;
  clinic: string;
  phrases: Record<string, string[]>;
}

/** A registered patient (ADR 12): administrative data the visit starts from. */
export interface Patient {
  patient_id: string;
  patient_name: string;
  birth_date: string;
  sex: "Nam" | "Nữ" | "Khác";
  address: string;
  payer_type: string;
  insurance_number: string | null;
  last_visit?: LastVisit | null;
}

export interface Suggestion {
  id: string;
  target: string;
  text: string;
  rationale: string;
  citation: { title: string; excerpt: string; document_id: string; chunk_id: string; version: string; status: string;
    source_url?: string | null };
  field_ids: string[];
  demo: boolean;
}

export interface SuggestionRun {
  revision: string;
  run_id: string;
  sections: { section: string; targets: string[]; status: string; reason: string | null; items: Suggestion[] }[];
  trace?: RagTrace;
}

export type RagTargetOutcome = "accepted" | "missing_data" | "no_source" | "omitted" | "rejected" | "unavailable";

export interface RagTrace {
  strategy?: "baseline" | "grouped";
  method?: "full_text";
  store?: "supabase" | "local";
  model?: string | null;
  error?: string;
  target_outcomes?: Record<string, RagTargetOutcome>;
  retrieval?: {
    terms: string[];
    candidate_count: number;
    ms: number;
    groups: Record<string, { chunk_id: string; score: number }[]>;
    passages: Record<string, { title: string; category: string; document_id: string; version: string }>;
  };
  llm_input?: { passages: Record<string, string>; fields: Record<string, unknown> };
  llm_output?: string;
  llm_ms?: number;
  metrics?: {
    document_count: number;
    target_count: number;
    source_target_count?: number;
    accepted_count: number;
    model_item_count: number;
    rejected: { section?: string; target: string; reason: string }[];
    category_hits: Record<string, number>;
  };
}

export interface KnowledgeEvaluation {
  case_id: string;
  extraction: unknown;
  runs: Record<"baseline" | "grouped", Pick<SuggestionRun, "sections" | "trace">>;
}

export interface KnowledgeImportResult {
  url: string;
  title: string;
  document_id: string;
  chunks: number;
  embedding_model: string;
  dimensions: number;
  reused: boolean;
  preview: string;
}

export interface SuggestionDecision {
  suggestion_id: string;
  action: Action;
  text?: string;
}

/** One line of the conversation as shown on screen. */
export interface Turn {
  id: string;
  speaker: Speaker;
  text: string; // raw text, what is sent to the server
  shown: string | null; // normalized text from the last extraction ("lờ bốn lờ năm" → "L4-L5")
  start_s: number;
  end_s: number;
  confidence: number | null;
  audio: { url: string; offset: number } | null;
  pending: boolean; // live chunk still being transcribed
  failed: boolean;
  speaking: boolean; // still being typed in (replay)
  low: boolean; // LOW_ASR_CONFIDENCE
}

/** A field as currently written on the form. Key = "name#n" (n-th entry of a `multiple` field). */
export interface Entry {
  f: FieldDraft;
  i: number; // index in result.draft.fields (needed by the review API)
}
