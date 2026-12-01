import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { useVisit } from "../App";
import { ageOn } from "../lib/format";
import type { CellValue, Evidence, MedicationRow, OutpatientSlot, Suggestion } from "../types";
import { ChoiceBoxes, FieldEntry, InlineText, parseNumber, ReviewActions } from "./FieldEntry";
import { FormTabs, SheetHeader } from "./FormSheet";
import { RagTargetStatuses, RagTraceDetails } from "./Knowledge";

const sectionNames: Record<string, string> = {
  working_diagnosis: "Chẩn đoán",
  treatment_goals: "Mục tiêu",
  non_pharmacological: "Điều trị không dùng thuốc",
  medication: "Thuốc",
  procedure_indication: "Can thiệp",
  investigations: "Xét nghiệm và thăm dò",
  follow_up: "Theo dõi",
  patient_instructions: "Lời dặn và giáo dục sức khỏe",
};

/**
 * Where a draft came from, as a small icon beside the review actions: the quote shows on hover, a click plays the
 * turn and scrolls the conversation to it.
 */
function Sources({ evidence }: { evidence: Evidence[] }) {
  const ctl = useVisit();
  if (!evidence.length) return null;
  const quotes = evidence.map((ev) => `“${ev.quote}”`).join("\n");
  return <button type="button" className="act source" title={`Câu gốc:\n${quotes}`} aria-label={`Nghe lại câu gốc: ${quotes}`}
    onClick={(e) => {
      e.stopPropagation();
      const turn = ctl.turns.find((t) => t.id === evidence[0].segment_id);
      if (turn) {
        ctl.playTurn(turn);
        document.getElementById("turn-" + turn.id)?.scrollIntoView({ block: "nearest" });
      }
    }}>
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H10l-4 3.5V16H4z" /><path d="M8.5 9.5h7M8.5 12.5h4" /></svg>
  </button>;
}

export function Outpatient() {
  const ctl = useVisit();
  const [onlyFilled, setOnlyFilled] = useState(false);
  const sheet = useRef<HTMLElement>(null);
  const planPanel = useRef<HTMLDivElement>(null);
  const candidates = ctl.outpatientDraft?.candidates ?? {};
  const proposals = ctl.reviewedProposals;
  const loading = ctl.inflight || (ctl.outpatientBusy && !ctl.outpatientDraft);
  const revealSeq = ctl.revealSeq;
  const reviewKey = ctl.selected;
  const plan = ctl.plan;

  useLayoutEffect(() => {
    if (!reviewKey || !revealSeq || loading) return;
    const key = CSS.escape(reviewKey);
    const target = sheet.current?.querySelector<HTMLElement>(`[data-key="${key}"], [data-review-key="${key}"]`);
    target?.scrollIntoView({ block: "center" });
    target?.focus({ preventScroll: true });
  }, [loading, revealSeq, reviewKey]);

  useLayoutEffect(() => {
    if (plan) planPanel.current?.scrollIntoView({ block: "start" });
  }, [plan]);

  if (loading) return <p role="status">Đang hoàn tất hồ sơ…</p>;
  if (!ctl.result) return <p>Chưa có dữ kiện để duyệt.</p>;

  const allGroups = ctl.reviewSections.map((group) => {
    const fields = group.fields.map(({ name, slot, details }) => {
      // specialty findings recorded in the conversation, written inside this field (not rows of their own)
      const recorded = details.flatMap((detail) => {
        const spec = ctl.catalog[detail];
        const entries = [...ctl.fields].filter(([key, entry]) => entry.f.name === detail && entry.f.status !== "unknown" &&
          !ctl.outpatientReviewTarget(key));
        return spec && entries.length ? [{ spec, entries }] : [];
      });
      const items = proposals.filter((item) => item.target === name);
      const filled = ctl.isRelevant(slot) && Boolean(recorded.length || ctl.hasOutpatientDraft(name) || items.length ||
        [...ctl.fields].some(([, entry]) => entry.f.name === name && entry.f.status !== "unknown"));
      return { name, slot, recorded, items, filled };
    });
    return { ...group, fields, filled: fields.filter((field) => field.filled).length };
  });
  const filledNames = new Set(allGroups.flatMap(({ fields }) => fields.filter((f) => f.filled).map((f) => f.name)));
  // each outpatient form is its own page (ADR 11)
  const groups = allGroups.filter((group) => group.form === ctl.activeForm && (!onlyFilled || group.filled));
  // only the rule for this patient's age (ADR 11): applied at export when the clinician has not entered a result
  const age = ctl.patient ? ageOn(ctl.patient.birth_date, ctl.startedAt ? new Date(ctl.startedAt) : new Date()) : null;
  const screeningRule = (age === null ? "Đến 6 tuổi: dương tính khi câu 1 hoặc câu 2 là Có. Trên 6 tuổi: cần thêm từ 2 triệu chứng trở lên."
    : age <= 6 ? "Bệnh nhi đến 6 tuổi: dương tính khi câu 1 hoặc câu 2 là Có."
    : "Dương tính khi câu 1 hoặc câu 2 là Có và có từ 2 triệu chứng trở lên.") +
    " Kết quả tự tính khi xuất hồ sơ nếu chưa nhập.";
  const draftCount = ctl.reviewProgress.undecided;
  const locked = ctl.outpatientBusy || ctl.reviewEditing;

  return <>
    <article className={`sheet ${onlyFilled ? "only-filled" : ""}`} id="outpatient" aria-labelledby="outpatient-title" ref={sheet}>
      <SheetHeader />
      <div className="sheet-tools">
        <label className="only-filled-toggle"><input type="checkbox" checked={onlyFilled}
          onChange={(e) => setOnlyFilled(e.target.checked)} /> Chỉ hiện mục đã ghi</label>
        <div className="review-actions">
          <button type="button" className="btn btn-quiet" disabled={locked || !draftCount}
            onClick={() => ctl.acceptAllDrafts()}>Xác nhận tất cả</button>
          <button type="button" className="btn btn-primary" disabled={locked || !ctl.hasApprovedRecord}
            onClick={() => void ctl.generatePlan()}>Tiến hành đề xuất</button>
        </div>
      </div>
      {ctl.outpatientError && <p role="alert">{ctl.outpatientError}</p>}
      {!ctl.outpatientDraft && <button type="button" className="btn btn-quiet" onClick={() => void ctl.loadOutpatient()}>
        Tải lại bản nháp
      </button>}
      <FormTabs sections={ctl.reviewSections} filledIn={(names) => filledNames.has(names[0])}
        badges={plan && !ctl.stalePlan && ctl.planProgress.pending ? { care_plan: `${ctl.planProgress.pending} gợi ý chờ duyệt` } : {}} />
      {plan && ctl.activeForm === "care_plan" && <div className="treatment-sheet" ref={planPanel}><Plan /></div>}
      {groups.map((group) => <section key={group.id} id={`grp-${group.id}`} className="group" aria-label={group.label}>
        <div className="group-head"><h3>{group.label}</h3></div>
        <div className="slots">
          {group.fields.map(({ name, slot, recorded, items, filled }) =>
            <Cell key={name} slot={slot} candidate={candidates[name]} items={items} filled={filled}>
              {recorded.map(({ spec, entries }) => <div className="detail" key={spec.name}>
                <span className="detail-lbl">{spec.label_vi}</span>
                {entries.map(([key, entry]) => <div key={key} className="detail-entry">
                  <FieldEntry entryKey={key} entry={entry} spec={spec} />
                  <Sources evidence={entry.f.evidence} />
                </div>)}
              </div>)}
            </Cell>)}
        </div>
        {group.label.startsWith("Sàng lọc") && <p className="cell-note">{screeningRule}</p>}
      </section>)}
    </article>
  </>;
}

/** The value as it is written in a field: numbers with the Vietnamese decimal comma. */
const asText = (value: CellValue | undefined) =>
  value === undefined ? "" : typeof value === "number" ? String(value).replace(".", ",") : String(value);
const same = (a: CellValue | undefined, b: CellValue | undefined) => JSON.stringify(a) === JSON.stringify(b);
const LIMITS: Record<string, [number | null, number | null]> = {
  pain_vas: [0, 10], oxygen_saturation: [0, 100], age_years: [0, 130], temperature_c: [null, null],
};

/**
 * One printed field, always editable (ADR 11): the clinician types or ticks in it at any time. A draft from the
 * conversation is pre-written in draft ink with confirm / discard; typing over it records a clinician entry.
 * `children` are the specialty findings recorded for it, each reviewed on its own.
 */
export function Cell({ slot, candidate, items, filled, children }: {
  slot: OutpatientSlot; candidate?: { value: CellValue; evidence: Evidence[] }; items: Suggestion[]; filled: boolean;
  children?: ReactNode;
}) {
  const ctl = useVisit();
  const relevant = ctl.isRelevant(slot);
  const previous = ctl.cellValues[slot.name];
  const key = slot.name + "#1";
  const legacy = ctl.fields.get(key);
  const legacySpec = ctl.catalog[slot.name];
  const legacyDecision = ctl.decisions.get(key);
  const id = "outpatient-" + slot.name;
  const reviewKey = `outpatient:${slot.name}`;
  const ticks = slot.kind === "choice" || slot.kind === "multi";
  // a specialty finding with this name and no outpatient draft: shown with its own Có / Không / Chưa khám review
  const legacyFinding = Boolean(ticks && legacy && legacy.f.status !== "unknown" && legacySpec?.kind === "finding" &&
    !ctl.hasOutpatientDraft(slot.name));
  // the draft written from the conversation: the outpatient candidate, else the live specialty entry of the same name
  const legacyDraft = !candidate && !ticks && legacy && legacy.f.status === "present" && !ctl.cellReviews.has(slot.name);
  const draft: CellValue | undefined = candidate?.value ??
    (legacyDraft ? (legacyDecision?.action === "edit" ? legacyDecision.value : legacy.f.value) ?? undefined : undefined);
  const draftDecision = candidate ? ctl.cellReviews.get(slot.name) : legacyDraft ? legacyDecision?.action : undefined;
  // ADR 13: a field taken from the previous visit shows that value until the clinician changes it
  const prior = ctl.priorValue(slot.name);
  const lastDate = ctl.patient?.last_visit ? new Date(ctl.patient.last_visit.visit_date).toLocaleDateString("vi-VN") : "";
  const isCarried = ctl.carried.has(slot.name) && prior !== undefined && previous === undefined;
  const current = previous ?? (isCarried ? prior : draftDecision === "reject" ? undefined : draft);
  const tone = previous !== undefined || isCarried || draftDecision === "accept" ? "ok" : "draft";
  const decideDraft = (action: "accept" | "reject") => {
    if (previous !== undefined) ctl.reviewCell(slot.name, "clear"); // back to the draft before deciding it
    if (candidate) ctl.reviewCell(slot.name, draftDecision === action ? "clear" : action);
    else if (legacyDraft) ctl.decide(key, action);
  };
  /** A clinician entry; an empty value discards the draft, the drafted value itself confirms it. */
  const commit = (next: CellValue | undefined) => {
    const empty = next === undefined || next === "" || (Array.isArray(next) && !next.length);
    if (isCarried) {
      if (empty) ctl.uncarry(slot.name);
      else if (!same(next, prior)) ctl.reviewCell(slot.name, "clear", next); // now the clinician's own entry
      return;
    }
    if (empty) {
      if (previous !== undefined) ctl.reviewCell(slot.name, "clear");
      if (draft !== undefined && draftDecision !== "reject") decideDraft("reject");
    } else if (draft !== undefined && same(next, draft)) {
      if (previous !== undefined) ctl.reviewCell(slot.name, "clear");
      if (draftDecision !== "accept") decideDraft("accept");
    } else ctl.reviewCell(slot.name, "clear", next);
  };
  const pick = (option: string) => {
    const shown = current as string | string[] | undefined;
    if (slot.kind === "choice") return commit(shown === option ? undefined : option);
    const selected = Array.isArray(shown) ? shown : [];
    const next = selected.includes(option) ? selected.filter((x) => x !== option)
      : option === "Không" ? [option] : [...selected.filter((x) => x !== "Không"), option];
    commit(slot.options.filter((x) => next.includes(x))); // keep printed order
  };
  const pending = draft !== undefined && previous === undefined && !isCarried;
  const preview = (value: CellValue) => {
    const text = Array.isArray(value) ? value.map((v) => typeof v === "string" ? v : v.name).join(", ") : asText(value);
    return text.length > 70 ? text.slice(0, 70) + "…" : text;
  };

  if (!relevant) return null; // a conditional field appears only once its condition is ticked
  return <div className={`slot outpatient-cell ${filled ? "" : "empty"}`} tabIndex={0} data-review-key={reviewKey}
    data-key={legacyDraft ? key : undefined}
    onKeyDown={(e) => {
      if (e.target !== e.currentTarget || e.ctrlKey || e.metaKey || e.altKey) return;
      const k = e.key.toLowerCase();
      if ((k === "a" || k === "x") && pending) {
        decideDraft(k === "a" ? "accept" : "reject");
        ctl.revealNext(reviewKey);
      } else if (k === "s") e.currentTarget.querySelector<HTMLElement>("textarea, input, button.box")?.focus();
      else if (k === "n") ctl.revealNext(reviewKey);
      else return;
      e.preventDefault();
    }}>
    <span className="lbl">{slot.label}</span>
    <div className="entries">
    {<>
      {legacyFinding ? <>
        <div className="detail-entry">
          <FieldEntry entryKey={key} entry={legacy!} spec={legacySpec!} />
          <Sources evidence={legacy!.f.evidence} />
        </div>
      </> : <div className="review-line">
        <div className="review-line-content">
          {items.map((item) => <p key={item.id} className="plan-fill">
            {ctl.planDecisions.get(item.id)?.text ?? item.text} <small>từ gợi ý</small></p>)}
          {ticks ? <ChoiceBoxes options={slot.options} value={current as string | string[] | undefined} tone={tone}
            label={slot.label} onPick={pick} />
            : slot.kind === "medications" ? <Medications id={id} rows={(current as MedicationRow[] | undefined) ?? []}
              tone={tone} onCommit={commit} />
            : <InlineText id={id} value={asText(current)} label={slot.label} tone={tone}
              kind={slot.kind === "number" ? "number" : slot.kind === "pressure" ? "pressure" : slot.kind === "date" ? "date"
                : slot.kind === "datetime-local" ? "datetime-local" : "text"}
              placeholder={draftDecision === "reject" && previous === undefined ? "Đã bỏ" : items.length && current === undefined ? "Thêm nội dung khác…"
                : slot.kind === "pressure" ? "Tâm thu/tâm trương"
                : slot.name === "bmi" && ctl.derivedBmi !== undefined ? `${String(ctl.derivedBmi).replace(".", ",")} (tự tính từ cân nặng, chiều cao)` : undefined}
              validate={slot.kind === "number" ? (t) => {
                const [lo, hi] = LIMITS[slot.name] ?? [0, null];
                const n = parseNumber(t, lo, hi);
                return typeof n === "string" ? n : "";
              } : slot.kind === "pressure" ? (t) => /^[1-9]\d{0,2}\/[1-9]\d{0,2}$/.test(t.replace(/\s*mmHg$/i, "")) ? ""
                : "Nhập dạng tâm thu/tâm trương, ví dụ 120/80." : undefined}
              onCommit={(t) => commit(!t ? undefined : slot.kind === "number" ? parseNumber(t, null, null) as number
                : slot.kind === "pressure" ? t.replace(/\s*mmHg$/i, "") : t)} />}
          {isCarried && <p className="carry-tag">Từ lần khám {lastDate}
            <button type="button" className="btn-link" onClick={() => ctl.uncarry(slot.name)}>Bỏ</button></p>}
          {!isCarried && prior !== undefined && current === undefined && <button type="button" className="carry-btn"
            onClick={() => ctl.carry(slot.name)} title="Lấy nội dung đã ghi ở lần khám trước">
            Lần khám {lastDate}: <span>{preview(prior)}</span> <b>Lấy vào</b></button>}
        </div>
        <span className="cell-acts">
          {pending && <ReviewActions selected={draftDecision} actions={["accept", "reject"]}
            onAction={(action) => decideDraft(action as "accept" | "reject")} />}
          <Sources evidence={candidate?.evidence ?? (legacyDraft ? legacy!.f.evidence : [])} />
          {slot.kind === "text" && <PhraseMenu field={slot.name} label={slot.label} current={asText(current)}
            onInsert={(text) => commit(text)} />}
        </span>
      </div>}
      {children}
    </>}
    </div>
  </div>;
}

/**
 * The doctor's phrase book for one field (ADR 13): insert a saved sentence, save the field's text as a phrase,
 * or remove one. Inserted text is the clinician's own entry.
 */
function PhraseMenu({ field, label, current, onInsert }: {
  field: string; label: string; current: string; onInsert: (text: string) => void;
}) {
  const ctl = useVisit();
  const menu = useRef<HTMLDetailsElement>(null);
  const phrases = ctl.phrasesFor(field);
  if (!ctl.doctor) return null;
  const close = () => menu.current?.removeAttribute("open");
  const canSave = current.trim().length > 0 && !phrases.includes(current.trim());
  return <details className="phrase-menu" ref={menu}>
    <summary className="act" title={`Câu mẫu của bác sĩ cho ${label}`} aria-label={`Câu mẫu cho ${label}`}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 4h12v16l-6-4-6 4z" /></svg>
    </summary>
    <div className="phrase-pop" role="menu">
      <p className="phrase-title">Câu mẫu · {label}</p>
      {phrases.length === 0 && <p className="cell-note">Chưa có câu mẫu cho mục này.</p>}
      <ul>{phrases.map((phrase) => <li key={phrase}>
        <button type="button" role="menuitem" className="phrase-use" onClick={() => {
          onInsert(ctl.withPhrase(current, phrase));
          close();
        }}>{phrase}</button>
        <button type="button" className="phrase-del" aria-label={`Xóa câu mẫu: ${phrase}`} title="Xóa câu mẫu"
          onClick={() => ctl.removePhrase(field, phrase)}>×</button>
      </li>)}</ul>
      {canSave && <button type="button" className="btn btn-quiet phrase-save" onClick={() => {
        ctl.addPhrase(field, current);
        close();
      }}>Lưu nội dung ô này làm câu mẫu</button>}
    </div>
  </details>;
}

/** Home medication rows typed in place; rows without a name are dropped when the clinician leaves the table. */
function Medications({ id, rows, tone, onCommit }: {
  id: string; rows: MedicationRow[]; tone: "draft" | "ok"; onCommit: (rows: MedicationRow[] | undefined) => void;
}) {
  const ctl = useVisit();
  const [edit, setEdit] = useState<MedicationRow[]>(rows.length ? rows : [{ name: "" }]);
  const [focused, setFocused] = useState(false);
  useEffect(() => {
    if (!focused) setEdit(rows.length ? rows : [{ name: "" }]);
  }, [rows, focused]);
  const columns = Object.entries(ctl.outpatientCatalog?.medication_columns ?? {});
  return <div id={id} className={`medication-table ${tone}`}
    onFocus={() => setFocused(true)}
    onBlur={(e) => {
      if (e.currentTarget.contains(e.relatedTarget as Node | null)) return;
      setFocused(false);
      const kept = edit.map((row) => Object.fromEntries(Object.entries(row).map(([k, v]) => [k, v.trim()]).filter(([, v]) => v)))
        .filter((row) => row.name);
      if (!same(kept, rows)) onCommit(kept.length ? kept : undefined);
    }}>
    {edit.map((row, i) => <div className="medication-row" key={i} role="group" aria-label={`Thuốc ${i + 1}`}>
      {columns.map(([key, label]) => <input key={key} aria-label={label} placeholder={label} maxLength={300}
        className={`inline-input ${tone}`} value={row[key] ?? ""}
        onChange={(e) => setEdit(edit.map((old, j) => j === i ? { ...old, [key]: e.target.value } : old))} />)}
      <button className="btn btn-quiet" type="button" aria-label={`Xóa thuốc ${i + 1}`}
        onClick={() => setEdit(edit.length > 1 ? edit.filter((_, j) => j !== i) : [{ name: "" }])}>Xóa</button>
    </div>)}
    <button className="btn btn-quiet" type="button" disabled={edit.length >= 50}
      onClick={() => setEdit([...edit, { name: "" }])}>Thêm thuốc</button>
  </div>;
}

function Plan() {
  const ctl = useVisit();
  const sections = ctl.plan?.sections ?? [];
  const trace = ctl.plan?.trace;
  const items = sections.flatMap((section) => section.items);
  const allDemo = items.length > 0 && items.every((item) => item.demo);
  const { total, decided } = ctl.planProgress;
  const firstReason = sections[0]?.reason;
  const sharedReason = firstReason && sections.every((section) =>
    section.status === "insufficient_data" && section.reason === firstReason && !section.items.length,
  ) ? firstReason : null;
  return <section className="plan-review" aria-label="Gợi ý điều trị">
    <header className="plan-head">
      <h2>Gợi ý từ hồ sơ đã duyệt</h2>
      {total > 0 && !ctl.stalePlan && <span className={`plan-progress ${decided === total ? "done" : ""}`}>
        Đã duyệt {decided}/{total}</span>}
      {allDemo && <span className="tag">Mô phỏng, dữ liệu giả lập</span>}
    </header>
    <p className="plan-hint">Sửa trực tiếp nội dung. ✓ đưa vào phiếu bên dưới, ✕ bỏ gợi ý.</p>
    {ctl.stalePlan && <p className="plan-stale" role="status">Hồ sơ đã đổi sau khi tạo gợi ý. Nhấn “Tiến hành đề xuất” để cập nhật.</p>}
    {sharedReason && !ctl.stalePlan && <p className="plan-empty" role="status">{sharedReason}</p>}
    {!sharedReason && <div className="plan-cards">
      {sections.map((section) => {
        const name = sectionNames[section.section];
        if (section.items.length) return section.items.map((item) =>
          <PlanItem key={item.id} item={item} section={name} showDemo={!allDemo} />);
        return <div key={section.section} className="plan-card empty">
          <span className="plan-group">{name}</span>
          {section.reason && <p className="plan-empty">{section.reason}</p>}
          {trace && !section.reason && !ctl.stalePlan &&
            <RagTargetStatuses trace={trace} names={section.targets.map((target) => `${section.section}:${target}`)} />}
        </div>;
      })}
    </div>}
    {trace?.strategy && !ctl.stalePlan && <RagTraceDetails trace={trace}
      extraction={{ draft: ctl.result?.draft, transcript: ctl.result?.transcript,
        candidates: ctl.outpatientDraft?.candidates }} />}
  </section>;
}

/**
 * One suggestion card: its group, the form field it fills (when that name differs), the text edited in place,
 * ✓ / ✕, and a one-line source that opens the rationale and quoted excerpt.
 */
function PlanItem({ item, section, showDemo }: { item: Suggestion; section: string; showDemo: boolean }) {
  const ctl = useVisit();
  const decision = ctl.planDecisions.get(item.id);
  const locked = ctl.stalePlan || ctl.outpatientBusy;
  const label = ctl.fieldLabel(item.target);
  const sourceLabels = [...new Set(item.field_ids.map((id) => ctl.fieldLabel(id.split(":")[0])))];
  const text = decision?.action === "reject" ? "" : decision?.text ?? item.text;
  const state = decision?.action === "reject" ? "reject" : decision ? "accept" : "pending";
  const decide = (action: "accept" | "reject") => decision?.action === action
    ? ctl.clearPlanDecision(item.id) : ctl.decidePlan({ suggestion_id: item.id, action });
  return <article className={`plan-card ${state}`} aria-label={`Gợi ý ${section}`}>
    <header className="plan-card-head">
      <span className="plan-group">{section}</span>
      {label !== section && <span className="plan-target">vào ô {label}</span>}
      {showDemo && item.demo && <span className="tag">Mô phỏng</span>}
      <span className="plan-state">{state === "accept" ? (decision?.action === "edit" ? "Đã sửa và nhận" : "Đã nhận")
        : state === "reject" ? "Đã bỏ" : ""}</span>
    </header>
    <div className="review-line">
      <InlineText value={text} kind="text" label={`Gợi ý ${section}`} tone={decision ? "ok" : "draft"}
        placeholder={state === "reject" ? "Đã bỏ gợi ý này" : undefined}
        onCommit={(t) => {
          if (locked) return;
          if (!t) ctl.decidePlan({ suggestion_id: item.id, action: "reject" });
          else if (t === item.text) ctl.decidePlan({ suggestion_id: item.id, action: "accept" });
          else ctl.decidePlan({ suggestion_id: item.id, action: "edit", text: t });
        }} />
      <ReviewActions selected={decision?.action === "edit" ? "accept" : decision?.action} disabled={locked}
        actions={["accept", "reject"]} onAction={(action) => decide(action as "accept" | "reject")} />
    </div>
    <details className="plan-basis">
      <summary><span className="plan-basis-label">Căn cứ</span> {item.citation.title}</summary>
      <div className="plan-basis-body">
        <p>{item.rationale}</p>
        <p className="plan-basis-meta">Dựa trên: {sourceLabels.join(", ")}</p>
        <blockquote>{item.citation.excerpt}</blockquote>
        <p className="plan-basis-meta">{item.citation.source_url?.startsWith("https://")
          ? <a href={item.citation.source_url} target="_blank" rel="noreferrer">{item.citation.title}</a>
          : item.citation.title} · phiên bản {item.citation.version}</p>
      </div>
    </details>
  </article>;
}
