/* Live visit controller (ADR 08): turns in, re-extraction after every finished turn, field diff, review state.
 *
 * Imperative engines (replay pacing, microphone chunking) live here, outside React; components subscribe through
 * `useSyncExternalStore` and re-render on every `emit()`. Speaker labels are display-only — the server receives text
 * only (ADR 06). Every value stays a draft until the doctor accepts or edits it (invariant 1). */
import { api } from "../api";
import type {
  Action, CellValue, Decision, DictationResult, Entry, ExportResponse, FieldSpec, Health, OutpatientCatalog,
  OutpatientDraft, OutpatientSlot, ReviewedVisit, Sample, Speaker, Status, SuggestionDecision, SuggestionRun, Turn, Value,
} from "../types";
import { carryDecisions, diffFields, keyFields, nextUndecided, reviewPayload } from "./fields";
import { GROUPS } from "./format";
import { parseConversation } from "./paste";

export type Mode = "idle" | "mic" | "replay" | "transcribing" | "done";
export type StatusKind = "" | "listening" | "writing" | "done";

/** Live-mic chunking: cut at a pause once enough speech is collected (each chunk is a standalone audio file). */
export const VAD = { level: 0.07, pauseMs: 750, minMs: 1600, maxMs: 18000, tickMs: 50 };
/** Replay pace at 1×: ~3 words per second, like unhurried clinic speech. */
export const PACE = { msPerWord: 330, minTurnMs: 900, gapMs: 520 };

const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const RELATED_REVIEW_FIELDS: Record<string, readonly string[]> = {
  allergies: ["allergy_status", "allergens"],
  current_medications: ["home_medication_status"],
  mri_report_text: ["completed_investigations"],
};
const SUPPLEMENTAL_SECTION: Record<string, string> = {
  illness_course: "symptoms", pain_present: "symptoms", pain_location: "symptoms", pain_onset: "symptoms",
  pain_frequency: "symptoms", pain_quality: "symptoms", specialty_exam: "neuro_exam",
  family_history: "history", allergy_status: "history", allergens: "history", home_medication_status: "history",
  home_medications: "history", completed_investigations: "paraclinical", secondary_diagnoses: "assessment",
  discharge_diagnosis: "assessment", discharge_icd10: "assessment", analgesic_used: "medication_safety",
  analgesics: "medication_safety", analgesia_effect: "medication_safety",
};

interface TurnSpec {
  speaker?: Speaker;
  text: string;
  start_s?: number;
  end_s?: number;
  confidence?: number | null;
  audio?: Turn["audio"];
}

interface Replay {
  queue: TurnSpec[];
  paused: boolean;
  cur: { turn: Turn; words: string[]; i: number; full: string; end_s?: number; perWord: number } | null;
  timer: number;
}

interface Mic {
  stream: MediaStream;
  ctx: AudioContext;
  analyser: AnalyserNode;
  buf: Uint8Array<ArrayBuffer>;
  mime: string;
  rec: MediaRecorder;
  chunk: { seq: number; t0: number; offset: number; parts: Blob[]; voiced: boolean; done: boolean };
  seq: number;
  lastVoice: number;
  timer: number;
  pending: number;
  closing: boolean;
}

export class VisitController {
  /* ---- configuration */
  health: Health | null = null;
  catalog: Record<string, FieldSpec> = {};
  samples: Sample[] = [];
  outpatientCatalog: OutpatientCatalog | null = null;
  outpatientDraft: OutpatientDraft | null = null;
  cellValues: Record<string, CellValue> = {};
  cellReviews = new Map<string, "accept" | "reject">();
  editingCell: string | null = null;
  plan: SuggestionRun | null = null;
  planDecisions = new Map<string, SuggestionDecision>();
  planInput = "";
  outpatientBusy = false;
  outpatientError = "";

  /* ---- visit state (read by components) */
  caseId = "MOCK_BN-0001";
  verifiedBy = "Nguyễn Văn An";
  mode: Mode = "idle";
  turns: Turn[] = [];
  result: DictationResult | null = null;
  fields = new Map<string, Entry>();
  decisions = new Map<string, Decision>();
  reopened = new Set<string>();
  selected: string | null = null;
  revealSeq = 0; // bumped by reveal(): the sheet scrolls to and focuses `selected`
  editing: string | null = null;
  lastFresh: string[] = [];
  status: { text: string; kind: StatusKind } = { text: "Chưa bắt đầu khám", kind: "" };
  notices: string[] = [];
  speed = 1;
  paused = false;
  liveLabel = "Đang nghe";
  startedAt: number | null = null;
  endedAt: number | null = null;
  inflight = false;
  exported: { response: ExportResponse; elapsed: number } | null = null;
  playing: { stopAt: number } | null = null;

  /* ---- internals */
  private version = 0;
  private listeners = new Set<() => void>();
  private dirty = false;
  private visit = 0;
  private turnSeq = 0;
  private dictationId = "";
  private asrModel = "text-input";
  private replay: Replay | null = null;
  private mic: Mic | null = null;
  private audioUrls: string[] = [];
  onLevel: ((level: number) => void) | null = null; // 20 Hz: written straight to the DOM, not through React
  player: HTMLAudioElement | null = null;

  subscribe = (fn: () => void) => {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  };
  getSnapshot = () => this.version;
  private emit() {
    this.version += 1;
    for (const fn of this.listeners) fn();
  }

  /* ================================================================ boot */

  async load() {
    const [health, catalog, samples, outpatient] = await Promise.all([
      api.health(), api.catalog(), api.samples(), api.outpatientCatalog(),
    ]);
    this.health = health;
    this.catalog = Object.fromEntries(catalog.map((f) => [f.name, f]));
    this.samples = samples;
    this.outpatientCatalog = outpatient;
    this.emit();
  }

  get live() {
    return this.mode === "mic" || this.mode === "replay" || this.mode === "transcribing";
  }
  elapsed() {
    return this.startedAt ? ((this.endedAt ?? Date.now()) - this.startedAt) / 1000 : 0;
  }
  setCase(caseId: string, verifiedBy: string) {
    if (this.verifiedBy !== verifiedBy) this.exported = null;
    this.caseId = caseId;
    this.verifiedBy = verifiedBy;
    this.emit();
  }
  notice(text: string) {
    this.notices = [...this.notices, text];
    this.emit();
  }
  private setStatus(text: string, kind: StatusKind = "") {
    this.status = { text, kind };
  }
  private idleStatus() {
    if (this.mode === "mic") this.setStatus("Đang nghe", "listening");
    else if (this.mode === "replay") this.setStatus(this.paused ? "Đã tạm dừng" : "Đang nghe", "listening");
    else if (this.mode === "transcribing") this.setStatus("Đang nhận dạng file audio…", "writing");
    else if (this.mode === "done") this.setStatus("Đã kết thúc khám", "done");
    else this.setStatus("Chưa bắt đầu khám");
  }

  /* ================================================================ lifecycle */

  private begin(mode: Mode): boolean {
    this.notices = [];
    if (!this.caseId.trim() || this.caseId.trim() === "MOCK_") {
      this.notice("Nhập mã ca ở thanh trên trước khi bắt đầu.");
      return false;
    }
    if (this.health?.synthetic_only !== false && !this.caseId.startsWith("MOCK_")) {
      this.notice("Chỉ dùng dữ liệu giả lập: mã ca phải bắt đầu bằng MOCK_.");
      return false;
    }
    this.reset();
    this.mode = mode;
    this.dictationId = `dict_${Date.now().toString(36)}`;
    this.startedAt = Date.now();
    this.idleStatus();
    this.emit();
    return true;
  }

  private end() {
    if (this.mode === "done" || this.mode === "idle") return;
    this.mode = "done";
    this.endedAt = Date.now();
    for (const t of this.turns) t.speaking = false;
    this.turns = [...this.turns];
    this.scheduleExtract();
    this.idleStatus();
    this.emit();
  }

  /** Stops engines and forgets the visit (audio object URLs included). */
  reset() {
    this.stopReplay();
    this.stopMic(true);
    for (const u of this.audioUrls) URL.revokeObjectURL(u);
    this.player?.pause();
    this.visit += 1;
    Object.assign(this, {
      mode: "idle" as Mode, turns: [], result: null, fields: new Map(), decisions: new Map(), reopened: new Set(),
      selected: null, editing: null, lastFresh: [], startedAt: null, endedAt: null, inflight: false, exported: null,
      audioUrls: [], paused: false, turnSeq: 0, dirty: false, playing: null, liveLabel: "Đang nghe",
      outpatientDraft: null, cellValues: {}, cellReviews: new Map(), editingCell: null, plan: null, planDecisions: new Map(),
      planInput: "", outpatientBusy: false, outpatientError: "",
    });
    this.idleStatus();
  }

  newCase() {
    this.reset();
    this.notices = [];
    this.emit();
  }

  finish() {
    if (this.mode === "mic") return this.stopMic();
    const rp = this.replay;
    if (rp) {
      // finishing early: write the rest of the script at once, then close the visit
      window.clearTimeout(rp.timer);
      if (rp.cur) Object.assign(rp.cur.turn, { text: rp.cur.full, speaking: false });
      for (const spec of rp.queue) this.addTurn(spec);
      this.replay = null;
    }
    this.end();
  }

  /* ================================================================ conversation */

  private addTurn(spec: TurnSpec & { pending?: boolean; speaking?: boolean }, before?: Turn): Turn {
    const now = this.elapsed();
    const turn: Turn = {
      id: `t${++this.turnSeq}`, speaker: spec.speaker ?? "", text: spec.text, shown: null,
      start_s: spec.start_s ?? now, end_s: spec.end_s ?? now, confidence: spec.confidence ?? null,
      audio: spec.audio ?? null, pending: Boolean(spec.pending), failed: false, speaking: Boolean(spec.speaking), low: false,
    };
    const list = [...this.turns];
    const at = before ? list.indexOf(before) : -1;
    if (at >= 0) list.splice(at, 0, turn);
    else list.push(turn);
    this.turns = list;
    return turn;
  }

  private touchTurn(turn: Turn, patch: Partial<Turn>) {
    Object.assign(turn, patch);
    this.turns = [...this.turns]; // new array → React re-renders the list
  }

  /* ================================================================ live extraction loop */

  private scheduleExtract() {
    this.dirty = true;
    void this.pump();
  }

  private async pump() {
    if (this.inflight || !this.dirty) return;
    const segments = this.turns
      .filter((t) => !t.pending && !t.failed && !t.speaking && t.text.trim())
      .map((t) => ({ segment_id: t.id, start_s: Math.max(0, t.start_s), end_s: Math.max(t.start_s, t.end_s), text: t.text, confidence: t.confidence }));
    this.dirty = false;
    if (!segments.length) return;
    const visit = this.visit;
    this.inflight = true;
    if (this.mode !== "mic") this.setStatus("Đang ghi vào phiếu…", "writing");
    this.emit();
    try {
      const r = await api.extract(this.caseId, this.dictationId, this.asrModel, segments);
      if (visit === this.visit) this.apply(r);
    } catch (e) {
      if (visit === this.visit) this.notices = [...this.notices, `Không ghi được vào phiếu: ${(e as Error).message}`];
    } finally {
      if (visit === this.visit) {
        this.inflight = false;
        if (this.dirty) void this.pump();
        else if (this.mode === "done" || !this.lastFresh.length) {
          this.idleStatus();
          if (this.mode === "done" && this.result) void this.loadOutpatient();
        }
        this.emit();
      }
    }
  }

  private apply(r: DictationResult) {
    const next = keyFields(r.draft.fields);
    const diff = diffFields(this.fields, next);
    const { kept, reopened } = carryDecisions(this.decisions, diff, this.editing);
    this.decisions = kept;
    this.reopened = new Set([...this.reopened].filter((k) => next.has(k) && !kept.has(k)));
    for (const k of reopened) this.reopened.add(k);
    if (this.selected && !next.has(this.selected)) this.selected = null;
    if (this.editing && !next.has(this.editing)) this.editing = null;
    this.result = r;
    this.fields = next;
    this.lastFresh = [...diff.fresh];

    // show normalized text ("VAS sáu" → "VAS 6") and low-confidence flags in the conversation
    const low = new Set(r.warnings.filter((w) => w.code === "LOW_ASR_CONFIDENCE").map((w) => w.segment_id));
    const byId = new Map(r.transcript.segments.map((s) => [s.segment_id, s.text]));
    this.turns = this.turns.map((t) => (byId.has(t.id) ? { ...t, shown: byId.get(t.id) ?? null, low: low.has(t.id) } : t));

    if (diff.fresh.size) {
      const labels = this.lastFresh.map((k) => this.catalog[next.get(k)!.f.name]?.label_vi ?? k);
      this.setStatus(
        labels.length === 1 ? `Vừa ghi: ${labels[0]}` : `Vừa ghi ${labels.length} mục: ${labels.slice(0, 3).join(", ")}${labels.length > 3 ? "…" : ""}`,
        "writing",
      );
    } else this.idleStatus();
  }

  /* ================================================================ review */

  get reviewForms() {
    const seen = new Set<string>();
    return (this.outpatientCatalog?.forms ?? []).map((form) => ({
      ...form,
      groups: form.groups.map((group) => ({
        ...group,
        label: group.label === "Dị ứng và đau" ? "Đau và an toàn thuốc" : group.label,
        fields: group.fields.filter(({ name }) => {
          if (seen.has(name)) return false;
          seen.add(name);
          return true;
        }),
      })),
    }));
  }

  get reviewSections() {
    const forms = this.reviewForms;
    const slots = new Map(forms.flatMap((form) => form.groups.flatMap((group) => group.fields.map((slot) => [slot.name, slot] as const))));
    const used = new Set<string>();
    const sections = GROUPS.map(([id, label, short]) => {
      const names = Object.values(this.catalog).filter((spec) => spec.group === id).map(({ name }) => name);
      for (const name of slots.keys()) {
        if (SUPPLEMENTAL_SECTION[name] === id && !names.includes(name)) names.push(name);
      }
      names.forEach((name) => used.add(name));
      return { id, label, short, fields: names.map((name) => ({ name, slot: slots.get(name) })) };
    });
    for (const form of forms) {
      for (const [index, group] of form.groups.entries()) {
        const fields = group.fields.filter(({ name }) => !used.has(name));
        if (!fields.length) continue;
        const label = form.id === "care_plan" && group.label === "Kế hoạch" ? "Kế hoạch điều trị và chăm sóc" : group.label;
        sections.push({ id: `${form.id}-${index}`, label, short: label,
          fields: fields.map((slot) => ({ name: slot.name, slot })) });
      }
    }
    return sections;
  }

  private outpatientValue(name: string): CellValue | undefined {
    if (this.cellReviews.get(name) === "reject") return undefined;
    const cell = this.cellValues[name] ?? this.outpatientDraft?.candidates[name]?.value;
    if (cell !== undefined) return cell;
    if (name === "pain_present") {
      const vas = this.outpatientValue("pain_vas");
      return typeof vas === "number" && vas > 0 ? "Có" : undefined;
    }
    const entry = this.fields.get(name + "#1")?.f;
    const decision = this.decisions.get(name + "#1");
    if (decision?.action === "reject") return undefined;
    const edited = decision?.action === "edit" && !decision.editing;
    const status = edited ? decision.status : entry?.status;
    if (status === "positive" || status === "negative") return status === "positive" ? "Có" : "Không";
    return (edited ? decision.value : entry?.value) ?? undefined;
  }

  isRelevant(slot: OutpatientSlot) {
    if (slot.name === "home_medications") return this.outpatientValue("home_medication_status") !== "Không";
    if (!slot.when) return true;
    const [field, expected] = slot.when;
    return this.outpatientValue(field) === expected &&
      (field !== "analgesic_used" || this.outpatientValue("pain_present") === "Có");
  }

  hasOutpatientDraft(name: string) {
    return Boolean(this.outpatientDraft?.candidates[name] || name in this.cellValues || this.cellReviews.has(name));
  }

  private sameReviewValue(key: string, name: string) {
    const field = this.fields.get(key)?.f;
    const candidate = this.outpatientDraft?.candidates[name];
    if (!field || !candidate || field.status !== "present") return false;
    const normalized = (value: CellValue | null) => typeof value === "string"
      ? value.normalize("NFC").trim().toLowerCase().replace(/[.。]$/, "") : value;
    const recorded = normalized(field.value);
    const draft = normalized(candidate.value);
    const sameValue = name === "completed_investigations" && field.name === "mri_report_text" && typeof recorded === "string" &&
      typeof draft === "string" ? draft.replace(/^mri (có|ghi nhận) /, "") === recorded.replace(/^mri (có|ghi nhận) /, "")
      : recorded === draft;
    return sameValue && field.evidence.some((evidence) => candidate.evidence.some((source) =>
      evidence.segment_id === source.segment_id && (source.quote.includes(evidence.quote) || evidence.quote.includes(source.quote)),
    ));
  }

  outpatientReviewTarget(key: string) {
    const field = this.fields.get(key)?.f.name;
    if (!field) return null;
    if (this.hasOutpatientDraft(field)) return field;
    return RELATED_REVIEW_FIELDS[field]?.find((name) => this.sameReviewValue(key, name)) ?? null;
  }

  get reviewedProposals() {
    return this.stalePlan ? [] : (this.plan?.sections.flatMap((s) => s.items) ?? []).filter(
      (item) => ["accept", "edit"].includes(this.planDecisions.get(item.id)?.action ?? ""),
    );
  }

  get reviewQueue() {
    const rows = this.reviewSections.flatMap(({ fields }) => fields);
    const slots = new Map(rows.map(({ name, slot }) => [name, slot]));
    const rank = new Map(rows.map(({ name }, index) => [name, index]));
    const queue: { key: string; action?: Action; order: number }[] = [];
    for (const [key, entry] of this.fields) {
      const name = entry.f.name;
      const slot = slots.get(name);
      if (entry.f.status === "unknown" || (slot && !this.isRelevant(slot)) || this.outpatientReviewTarget(key)) continue;
      const decision = this.decisions.get(key);
      queue.push({ key, action: decision?.editing ? undefined : decision?.action,
        order: rank.get(name) ?? rank.size });
    }
    for (const name of Object.keys(this.outpatientDraft?.candidates ?? {})) {
      const slot = slots.get(name);
      if (!slot || !this.isRelevant(slot)) continue;
      queue.push({ key: `outpatient:${name}`, action: name in this.cellValues ? "edit" : this.cellReviews.get(name),
        order: rank.get(name) ?? 0 });
    }
    return queue.sort((left, right) => left.order - right.order);
  }

  get reviewEditing() {
    return Boolean(this.editing || this.editingCell);
  }

  setCellEditing(name: string | null) {
    this.editingCell = name;
    this.emit();
  }

  get hasApprovedRecord() {
    return Object.keys(this.cellValues).length > 0 || this.reviewQueue.some(({ action }) => action === "accept" || action === "edit");
  }

  acceptAllDrafts() {
    if (this.mode !== "done" || this.inflight || this.outpatientBusy || this.reviewEditing) return;
    const decisions = new Map(this.decisions);
    const cells = new Map(this.cellReviews);
    for (const { key, action } of this.reviewQueue) {
      if (action) continue;
      if (key.startsWith("outpatient:")) cells.set(key.slice("outpatient:".length), "accept");
      else decisions.set(key, { action: "accept" });
    }
    this.decisions = decisions;
    this.cellReviews = cells;
    this.exported = null;
    this.emit();
  }

  get reviewProgress() {
    const queue = this.reviewQueue;
    return {
      total: queue.length,
      accepted: queue.filter(({ action }) => action === "accept").length,
      edited: queue.filter(({ action }) => action === "edit").length,
      rejected: queue.filter(({ action }) => action === "reject").length,
      undecided: queue.filter(({ action }) => !action).length,
    };
  }

  evidenceFor(key: string | null) {
    if (!key) return [];
    if (key.startsWith("outpatient:")) return this.outpatientDraft?.candidates[key.slice("outpatient:".length)]?.evidence ?? [];
    return this.fields.get(key)?.f.evidence ?? [];
  }

  select(key: string) {
    this.selected = this.selected === key ? null : key;
    const entry = this.selected ? this.fields.get(key) : undefined;
    if (entry) {
      const first = this.turns.find((t) => entry.f.evidence.some((e) => e.segment_id === t.id));
      if (first) this.playTurn(first);
    }
    this.emit();
  }

  decide(key: string, action: Action) {
    const entry = this.fields.get(key);
    if (!entry) return;
    if (this.reviewEditing && this.editing !== key) return;
    const cur = this.decisions.get(key);
    const next = new Map(this.decisions);
    this.reopened.delete(key);
    if (action === "edit") {
      next.set(key, { ...(cur?.action === "edit" ? cur : { action: "edit", status: entry.f.status, value: entry.f.value }), editing: true });
      this.editing = key;
    } else if (cur?.action === action) next.delete(key);
    else next.set(key, { action });
    this.decisions = next;
    this.exported = null;
    this.emit();
  }

  saveEdit(key: string, status: Status, value: Value) {
    this.decisions = new Map(this.decisions).set(key, { action: "edit", status, value });
    this.editing = null;
    this.exported = null;
    this.emit();
  }

  cancelEdit(key: string) {
    const entry = this.fields.get(key);
    const cur = this.decisions.get(key);
    const next = new Map(this.decisions);
    if (cur?.editing && entry && cur.status === entry.f.status && cur.value === entry.f.value) next.delete(key);
    else if (cur) next.set(key, { ...cur, editing: false });
    this.decisions = next;
    this.editing = null;
    this.emit();
  }

  /** Select an entry and ask the sheet to scroll to it and focus it (chips in the conversation, "next" in review). */
  reveal(key: string) {
    if (this.reviewEditing && this.editing !== key && key !== `outpatient:${this.editingCell}`) return;
    const target = this.mode === "done" && this.outpatientReviewTarget(key);
    if (target) key = `outpatient:${target}`;
    const evidence = this.evidenceFor(key);
    if (!evidence.length && !this.fields.has(key) && !key.startsWith("outpatient:")) return;
    this.selected = key;
    this.revealSeq += 1;
    const first = this.turns.find((t) => evidence.some((e) => e.segment_id === t.id));
    if (first) this.playTurn(first);
    this.emit();
  }

  revealNext(after: string | null = this.selected) {
    const key = nextUndecided(this.reviewQueue, after);
    if (key) this.reveal(key);
    return key;
  }

  async loadOutpatient() {
    const result = this.result;
    if (!result || this.outpatientBusy) return;
    const visit = this.visit;
    this.outpatientBusy = true;
    this.outpatientError = "";
    this.emit();
    try {
      const draft = await api.outpatientDraft(result);
      if (visit === this.visit && result === this.result) this.outpatientDraft = draft;
    } catch (e) {
      if (visit === this.visit) this.outpatientError = (e as Error).message;
    } finally {
      if (visit === this.visit) {
        this.outpatientBusy = false;
        this.emit();
      }
    }
  }

  reviewCell(name: string, action: "accept" | "reject" | "clear", value?: CellValue) {
    if (this.reviewEditing && this.editingCell !== name) return;
    const next = { ...this.cellValues };
    delete next[name];
    this.cellReviews.delete(name);
    if (value !== undefined) next[name] = value;
    else if (action !== "clear") this.cellReviews.set(name, action);
    this.cellValues = next;
    this.exported = null;
    this.emit();
  }

  private reviewedVisit(): ReviewedVisit | null {
    if (!this.result || this.live || this.inflight || this.reviewEditing || !this.verifiedBy.trim()) return null;
    const decisions = new Map(this.decisions);
    for (const key of this.fields.keys()) {
      const target = this.outpatientReviewTarget(key);
      if (!target) continue;
      const action = this.cellReviews.get(target);
      if (action && this.sameReviewValue(key, target)) decisions.set(key, { action });
      else decisions.delete(key);
    }
    return {
      draft: this.result.draft, transcript: this.result.transcript,
      review: { verified_by: this.verifiedBy.trim(), decisions: reviewPayload(decisions, this.fields) },
      values: this.cellValues,
      accepted: [...this.cellReviews].filter(([, action]) => action === "accept").map(([name]) => name),
      rejected: [...this.cellReviews].filter(([, action]) => action === "reject").map(([name]) => name),
      spoken: this.outpatientDraft?.spoken ?? [],
    };
  }

  private recordKey(input: ReviewedVisit) {
    return JSON.stringify(input);
  }

  get stalePlan() {
    const input = this.reviewedVisit();
    return Boolean(this.plan && (!input || this.planInput !== this.recordKey(input)));
  }

  async generatePlan() {
    const input = this.reviewedVisit();
    if (this.outpatientBusy) return;
    if (!input) return this.flash("Hoàn tất lượt khám, nhập tên bác sĩ và lưu mục đang sửa.");
    if (!this.hasApprovedRecord) return this.flash("Xác nhận ít nhất một mục trong hồ sơ trước khi đề xuất.");
    const visit = this.visit;
    const key = this.recordKey(input);
    this.outpatientBusy = true;
    this.outpatientError = "";
    this.emit();
    try {
      const run = await api.suggestions(input);
      const current = this.reviewedVisit();
      if (visit !== this.visit || !current || key !== this.recordKey(current)) return;
      if (run.run_id !== this.plan?.run_id) this.planDecisions = new Map();
      this.plan = run;
      this.planInput = key;
      this.exported = null;
    } catch (e) {
      if (visit === this.visit) this.outpatientError = (e as Error).message;
    } finally {
      if (visit === this.visit) {
        this.outpatientBusy = false;
        this.emit();
      }
    }
  }

  decidePlan(decision: SuggestionDecision) {
    if (this.stalePlan) return;
    this.planDecisions.set(decision.suggestion_id, decision);
    this.exported = null;
    this.emit();
  }

  async exportForm() {
    if (!this.result || this.live) return;
    if (this.reviewEditing) return this.flash("Lưu hoặc hủy mục đang sửa trước khi xuất.");
    if (!this.verifiedBy.trim()) return this.flash("Nhập tên bác sĩ ở thanh trên trước khi xuất.");
    const input = this.reviewedVisit();
    if (!input || this.outpatientBusy) return;
    if (this.stalePlan) return this.flash("Hồ sơ đã đổi. Tạo lại gợi ý trước khi xuất.");
    const visit = this.visit;
    const key = this.recordKey(input);
    const decisions = [...this.planDecisions.values()];
    const plan = this.plan ? { revision: this.plan.revision, run_id: this.plan.run_id, decisions } : undefined;
    const elapsed = this.elapsed();
    this.outpatientBusy = true;
    this.emit();
    try {
      const response = await api.exportOutpatient(input, plan);
      const current = this.reviewedVisit();
      if (visit !== this.visit || !current || key !== this.recordKey(current) ||
          JSON.stringify(decisions) !== JSON.stringify([...this.planDecisions.values()])) return;
      this.exported = { response, elapsed };
      this.setStatus("Đã xuất", "done");
    } catch (e) {
      if (visit === this.visit) this.setStatus(`Không xuất được: ${(e as Error).message}`);
    } finally {
      if (visit === this.visit) {
        this.outpatientBusy = false;
        this.emit();
      }
    }
  }

  private flash(text: string) {
    this.setStatus(text);
    this.emit();
  }

  playTurn(t: Turn) {
    const p = this.player;
    if (!t.audio || !p || this.live) return;
    if (p.src !== t.audio.url) p.src = t.audio.url;
    const from = Math.max(0, t.start_s - t.audio.offset - 0.2);
    this.playing = { stopAt: t.end_s - t.audio.offset + 0.25 };
    const go = () => {
      p.currentTime = from;
      p.play().catch(() => {});
    };
    if (p.readyState >= 1) go();
    else p.addEventListener("loadedmetadata", go, { once: true });
  }

  /* ================================================================ replay: sample, pasted text, uploaded file */

  runSample(id: string) {
    const s = this.samples.find((x) => x.id === id);
    if (!s) return;
    this.caseId = s.case_id;
    if (!this.begin("replay")) return;
    this.asrModel = "text-input";
    this.startReplay(s.turns.map((t) => ({ speaker: t.speaker, text: t.text })));
  }

  runPaste(text: string) {
    const specs = parseConversation(text);
    if (!specs.length) return this.notice("Dán hội thoại vào ô trước, mỗi lượt nói một dòng.");
    if (!this.begin("replay")) return;
    this.asrModel = "text-input";
    this.startReplay(specs);
  }

  async runFile(file: File) {
    if (!this.begin("transcribing")) return;
    const visit = this.visit;
    const url = URL.createObjectURL(file);
    this.audioUrls.push(url);
    try {
      const t = await api.transcribe(this.caseId, this.dictationId, file, file.name);
      if (visit !== this.visit) return;
      this.asrModel = t.asr_model;
      this.mode = "replay";
      this.startReplay(
        t.segments
          .filter((s) => s.text.trim())
          .map((s) => ({ text: s.text, start_s: s.start_s, end_s: s.end_s, confidence: s.confidence ?? null, audio: { url, offset: 0 } })),
      );
    } catch (e) {
      if (visit !== this.visit) return;
      this.notices = [...this.notices, (e as Error).message];
      this.end();
    }
  }

  private startReplay(specs: TurnSpec[]) {
    if (!specs.length) {
      this.notice("Không có lượt nói nào để chạy.");
      return this.end();
    }
    this.replay = { queue: [...specs], paused: false, cur: null, timer: 0 };
    this.paused = false;
    this.idleStatus();
    this.replayNext();
  }

  private replayNext() {
    const rp = this.replay;
    if (!rp || rp.paused) return;
    const spec = rp.queue.shift();
    if (!spec) {
      this.replay = null;
      return this.end();
    }
    const turn = this.addTurn({ ...spec, text: "", speaking: true });
    const words = spec.text.split(/(\s+)/);
    const n = Math.max(1, words.filter((w) => w.trim()).length);
    rp.cur = { turn, words, i: 0, full: spec.text, end_s: spec.end_s, perWord: Math.max(PACE.minTurnMs, n * PACE.msPerWord) / n };
    this.replayTick();
  }

  private replayTick() {
    const rp = this.replay;
    if (!rp || rp.paused || !rp.cur) return;
    const c = rp.cur;
    if (reducedMotion()) c.i = c.words.length;
    else {
      c.i += 1;
      while (c.i < c.words.length && !c.words[c.i - 1].trim()) c.i += 1;
    }
    if (c.i >= c.words.length) {
      this.touchTurn(c.turn, { text: c.full, speaking: false, end_s: c.end_s ?? this.elapsed() });
      rp.cur = null;
      this.scheduleExtract();
      this.emit();
      rp.timer = window.setTimeout(() => this.replayNext(), (reducedMotion() ? PACE.gapMs * 2 : PACE.gapMs) / this.speed);
      return;
    }
    this.touchTurn(c.turn, { text: c.words.slice(0, c.i).join("") });
    this.emit();
    rp.timer = window.setTimeout(() => this.replayTick(), c.perWord / this.speed);
  }

  private stopReplay() {
    if (this.replay) window.clearTimeout(this.replay.timer);
    this.replay = null;
  }

  setSpeed(n: number) {
    this.speed = n;
    this.emit();
  }

  togglePause() {
    const rp = this.replay;
    if (!rp) return;
    rp.paused = !rp.paused;
    this.paused = rp.paused;
    window.clearTimeout(rp.timer);
    if (!rp.paused) {
      if (rp.cur) this.replayTick();
      else this.replayNext();
    }
    this.idleStatus();
    this.emit();
  }

  /* ================================================================ live microphone */

  async startMic() {
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true } });
    } catch (e) {
      return this.notice(`Không mở được micro (${(e as Error).message}). Cho phép trình duyệt dùng micro rồi bấm ghi âm lại.`);
    }
    if (!this.begin("mic")) {
      stream.getTracks().forEach((t) => t.stop());
      return;
    }
    this.asrModel = "live";
    const ctx = new AudioContext();
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    ctx.createMediaStreamSource(stream).connect(analyser);
    const mime = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"].find((m) => MediaRecorder.isTypeSupported(m)) ?? "";
    this.mic = {
      stream, ctx, analyser, buf: new Uint8Array(analyser.fftSize), mime,
      rec: null as unknown as MediaRecorder, chunk: null as unknown as Mic["chunk"],
      seq: 0, lastVoice: 0, timer: 0, pending: 0, closing: false,
    };
    this.startChunk();
    this.mic.timer = window.setInterval(() => this.vadTick(), VAD.tickMs); // not rAF: keeps cutting in a hidden tab
    this.emit();
  }

  private startChunk() {
    const m = this.mic!;
    const rec = new MediaRecorder(m.stream, m.mime ? { mimeType: m.mime } : {});
    const chunk = { seq: ++m.seq, t0: Date.now(), offset: this.elapsed(), parts: [] as Blob[], voiced: false, done: false };
    rec.ondataavailable = (ev) => {
      if (ev.data.size) chunk.parts.push(ev.data);
    };
    rec.onstop = () => void this.finishChunk(m, chunk, rec.mimeType || m.mime || "audio/webm");
    rec.start();
    m.rec = rec;
    m.chunk = chunk;
  }

  private vadTick() {
    const m = this.mic;
    if (!m || m.closing) return;
    m.analyser.getByteTimeDomainData(m.buf);
    let sum = 0;
    for (const v of m.buf) {
      const x = (v - 128) / 128;
      sum += x * x;
    }
    const level = Math.min(1, Math.sqrt(sum / m.buf.length) * 5);
    this.onLevel?.(level);
    const now = Date.now();
    if (level > VAD.level) {
      m.lastVoice = now;
      m.chunk.voiced = true;
    }
    const age = now - m.chunk.t0;
    if ((m.chunk.voiced && now - m.lastVoice > VAD.pauseMs && age > VAD.minMs) || age > VAD.maxMs) {
      m.rec.stop();
      this.startChunk();
    }
  }

  private async finishChunk(m: Mic, chunk: Mic["chunk"], type: string) {
    chunk.done = true;
    if (this.mic !== m) return;
    if (!chunk.voiced) return this.maybeCloseMic(); // silence only: never sent (whisper invents text on silence)
    const ext = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
    const blob = new Blob(chunk.parts, { type });
    const url = URL.createObjectURL(blob);
    this.audioUrls.push(url);
    const placeholder = this.addTurn({ text: "", pending: true, start_s: chunk.offset, end_s: chunk.offset });
    m.pending += 1;
    this.emit();
    try {
      const t = await api.transcribe(this.caseId, `${this.dictationId}_c${chunk.seq}`, blob, `chunk_${chunk.seq}.${ext}`);
      if (!this.turns.includes(placeholder)) return; // visit reset meanwhile
      const segs = t.segments.filter((s) => s.text.trim());
      for (const s of segs) {
        this.addTurn(
          { text: s.text, start_s: chunk.offset + s.start_s, end_s: chunk.offset + s.end_s, confidence: s.confidence ?? null, audio: { url, offset: chunk.offset } },
          placeholder,
        );
      }
      this.turns = this.turns.filter((x) => x !== placeholder);
      if (segs.length) this.scheduleExtract();
    } catch (e) {
      this.touchTurn(placeholder, { pending: false, failed: true, text: `Không nhận dạng được đoạn này (${(e as Error).message})`, audio: { url, offset: chunk.offset } });
    } finally {
      if (this.mic === m) {
        m.pending -= 1;
        this.maybeCloseMic();
      }
      this.emit();
    }
  }

  private maybeCloseMic() {
    const m = this.mic;
    if (m && m.closing && m.pending === 0 && m.chunk.done) {
      this.mic = null;
      this.end();
    }
  }

  private stopMic(discard = false) {
    const m = this.mic;
    if (!m) return;
    m.closing = true;
    window.clearInterval(m.timer);
    if (discard) {
      m.chunk.voiced = false;
      this.mic = null;
    }
    if (m.rec.state !== "inactive") m.rec.stop();
    m.stream.getTracks().forEach((t) => t.stop());
    m.ctx.close().catch(() => {});
    this.onLevel?.(0);
    if (!discard) {
      this.liveLabel = "Đang nhận dạng đoạn cuối";
      this.emit();
      this.maybeCloseMic();
    }
  }
}
