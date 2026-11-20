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
  form: { case_id: string; fields: Record<string, unknown> };
  stats: ReviewStats | null;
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
