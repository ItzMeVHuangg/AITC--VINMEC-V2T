/* Each doctor's phrase book (ADR 13): sentences they often write in a field, inserted with one click.
 * Kept on the workstation (localStorage), seeded from the doctor directory's defaults. Phrases are templates:
 * the UI never offers to save a field that came from the conversation without the doctor choosing it. */
import type { Doctor } from "../types";

export type PhraseBook = Record<string, string[]>;
type Store = Pick<Storage, "getItem" | "setItem">;

export const MAX_PHRASES = 20;
export const MAX_PHRASE_LENGTH = 1000;
const key = (doctorId: string) => `v2t.phrases.${doctorId}`;

/** The stored book for this doctor, or the directory defaults on first use. A damaged entry falls back too. */
export function loadPhrases(doctor: Doctor, store: Store | null): PhraseBook {
  const raw = store?.getItem(key(doctor.doctor_id));
  if (raw) {
    try {
      const book = JSON.parse(raw) as unknown;
      if (book && typeof book === "object" && Object.values(book).every((v) => Array.isArray(v) && v.every((x) => typeof x === "string"))) {
        return book as PhraseBook;
      }
    } catch {
      /* fall back to the defaults */
    }
  }
  return Object.fromEntries(Object.entries(doctor.phrases ?? {}).map(([field, list]) => [field, [...list]]));
}

export function savePhrases(doctorId: string, book: PhraseBook, store: Store | null) {
  store?.setItem(key(doctorId), JSON.stringify(book));
}

/** Adds a phrase (trimmed, no duplicates, newest first, at most MAX_PHRASES per field). */
export function withPhrase(book: PhraseBook, field: string, text: string): PhraseBook {
  const phrase = text.trim().slice(0, MAX_PHRASE_LENGTH);
  if (!phrase) return book;
  const list = [phrase, ...(book[field] ?? []).filter((p) => p !== phrase)].slice(0, MAX_PHRASES);
  return { ...book, [field]: list };
}

export function withoutPhrase(book: PhraseBook, field: string, text: string): PhraseBook {
  return { ...book, [field]: (book[field] ?? []).filter((p) => p !== text) };
}

/** The field text after inserting a phrase: on a new line, unless the field already contains it. */
export function insertPhrase(current: string, phrase: string): string {
  const text = current.trim();
  if (!text) return phrase;
  if (text.includes(phrase)) return text;
  return `${text}\n${phrase}`;
}
