import type { Speaker, Status, Value } from "../types";

export const BASELINE_S = 8.5 * 60; // EForm data entry per visit, field reports weeks 1–2

export const fmtClock = (s: number) =>
  `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

/** Numbers use the Vietnamese decimal comma; text values are shown verbatim. */
export const valueText = (v: Value | undefined): string =>
  v === null || v === undefined || v === "" ? "" : typeof v === "number" ? String(v).replace(".", ",") : String(v);

export const STATUS_VI: Record<Status, string> = {
  positive: "Có",
  negative: "Không",
  present: "Có giá trị",
  not_assessed: "Chưa khám",
  unknown: "Chưa rõ",
};

export const SPEAKER_VI: Record<Exclude<Speaker, "">, string> = { doctor: "BS", patient: "BN", relative: "Người nhà" };

/** [group, title on the form, short name for the section index] */
export const GROUPS: [string, string, string][] = [
  ["symptoms", "Triệu chứng", "Triệu chứng"],
  ["neuro_exam", "Khám thần kinh", "Khám TK"],
  ["history", "Tiền sử", "Tiền sử"],
  ["paraclinical", "Cận lâm sàng", "CLS"],
  ["red_flags", "Dấu hiệu cảnh báo", "Cảnh báo"],
  ["medication_safety", "An toàn thuốc", "Thuốc"],
  ["assessment", "Chẩn đoán", "Chẩn đoán"],
];
export const CHECKLIST_GROUPS = new Set(["red_flags"]);

export const FIELD_WARN: Record<string, string> = {
  LOW_ASR_CONFIDENCE: "nghe lại",
  MIXED_MENTIONS: "nói nhiều lần khác nhau",
};
