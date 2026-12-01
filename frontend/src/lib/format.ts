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

export const FIELD_WARN: Record<string, string> = {
  LOW_ASR_CONFIDENCE: "nghe lại",
  MIXED_MENTIONS: "nói nhiều lần khác nhau",
};

/** Completed years between an ISO birth date and a day (the patient's age at the visit). */
export function ageOn(birthDate: string, on: Date): number {
  const [y, m, d] = birthDate.split("-").map(Number);
  const before = on.getMonth() + 1 < m || (on.getMonth() + 1 === m && on.getDate() < d);
  return on.getFullYear() - y - (before ? 1 : 0);
}

/** Age as written on a form: children under two in months. */
export function ageText(birthDate: string, on: Date): string {
  const years = ageOn(birthDate, on);
  if (years >= 2) return `${years} tuổi`;
  const [y, m, d] = birthDate.split("-").map(Number);
  const months = (on.getFullYear() - y) * 12 + on.getMonth() + 1 - m - (on.getDate() < d ? 1 : 0);
  return `${Math.max(0, months)} tháng`;
}

/** Accent- and case-insensitive text for searching names ("nguyen van" finds "Nguyễn Văn"). */
export const plain = (text: string) =>
  text.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
