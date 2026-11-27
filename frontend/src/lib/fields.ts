import type { Action, Decision, Entry, FieldDraft, ReviewDecision } from "../types";

/** Status + value: what the doctor reviews. Evidence changes alone do not re-open a decision. */
export const signature = (f: FieldDraft) => `${f.status}|${JSON.stringify(f.value ?? null)}`;

/** Stable keys "name#n" so the n-th entry of a `multiple` field keeps its identity across extractions. */
export function keyFields(fields: FieldDraft[]): Map<string, Entry> {
  const out = new Map<string, Entry>();
  const counts: Record<string, number> = {};
  fields.forEach((f, i) => {
    counts[f.name] = (counts[f.name] ?? 0) + 1;
    out.set(`${f.name}#${counts[f.name]}`, { f, i });
  });
  return out;
}

export interface FieldDiff {
  fresh: Set<string>; // new or changed → written again on the form
  changed: Set<string>; // existed with another status/value
  removed: Set<string>;
}

export function diffFields(prev: Map<string, Entry>, next: Map<string, Entry>): FieldDiff {
  const fresh = new Set<string>();
  const changed = new Set<string>();
  const removed = new Set<string>();
  for (const [key, { f }] of next) {
    const p = prev.get(key);
    if (!p) fresh.add(key);
    else if (signature(p.f) !== signature(f)) {
      fresh.add(key);
      changed.add(key);
    }
  }
  for (const key of prev.keys()) if (!next.has(key)) removed.add(key);
  return { fresh, changed, removed };
}

/**
 * Carry review decisions over a new extraction (invariant 1): a decision survives only while the entry it was made on
 * is unchanged. Returns the kept decisions and the keys whose decision was dropped because later speech changed them.
 */
export function carryDecisions(decisions: Map<string, Decision>, diff: FieldDiff, editing: string | null) {
  const kept = new Map(decisions);
  const reopened = new Set<string>();
  for (const key of [...diff.changed, ...diff.removed]) {
    if (key === editing || !kept.has(key)) continue;
    kept.delete(key);
    if (diff.changed.has(key)) reopened.add(key);
  }
  return { kept, reopened };
}

/** The next entry without a saved decision, wrapping once through the review queue. */
export function nextUndecided(queue: { key: string; action?: Action }[], after: string | null): string | null {
  const start = queue.findIndex(({ key }) => key === after) + 1;
  return [...queue.slice(start), ...queue.slice(0, start)].find((item) => item.key !== after && !item.action)?.key ?? null;
}

/** Turn id → keys of the entries that quote it (what was written on the form from that turn). */
export function entriesByTurn(fields: Map<string, Entry>): Map<string, string[]> {
  const out = new Map<string, string[]>();
  for (const [key, { f }] of [...fields].sort((a, b) => a[1].i - b[1].i)) {
    for (const seg of new Set(f.evidence.map((e) => e.segment_id))) out.set(seg, [...(out.get(seg) ?? []), key]);
  }
  return out;
}

/** Decisions → the review payload, by the entry's current index in the draft. */
export function reviewPayload(decisions: Map<string, Decision>, fields: Map<string, Entry>): ReviewDecision[] {
  const out: ReviewDecision[] = [];
  for (const [key, d] of decisions) {
    const entry = fields.get(key);
    if (!entry || d.editing) continue;
    out.push(d.action === "edit" ? { index: entry.i, action: "edit", status: d.status, value: d.value ?? null } : { index: entry.i, action: d.action });
  }
  return out.sort((a, b) => a.index - b.index);
}
