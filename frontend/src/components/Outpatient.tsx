import { useLayoutEffect, useRef, useState } from "react";
import { useVisit } from "../App";
import { CHECKLIST_GROUPS } from "../lib/format";
import type { CellValue, Evidence, MedicationRow, OutpatientSlot, Suggestion } from "../types";
import { BlankEntry, FieldEntry, ReviewActions } from "./FieldEntry";
import { SheetHeader } from "./FormSheet";
import { RagTargetStatuses, RagTraceDetails } from "./Knowledge";

const sectionNames: Record<string, string> = {
  working_diagnosis: "Chẩn đoán làm việc",
  treatment_goals: "Mục tiêu",
  non_pharmacological: "Điều trị không dùng thuốc",
  medication: "Thuốc",
  procedure_indication: "Can thiệp",
  investigations: "Xét nghiệm và thăm dò",
  follow_up: "Theo dõi",
  patient_instructions: "Lời dặn và giáo dục sức khỏe",
};
function display(value: CellValue | null) {
  if (!Array.isArray(value)) return value ?? "";
  return value.map((entry) => typeof entry === "string" ? entry : Object.values(entry).join(" · ")).join("; ");
}

function Sources({ evidence }: { evidence: Evidence[] }) {
  const ctl = useVisit();
  return <ul className="outpatient-sources">{evidence.map((ev) => <li key={ev.segment_id + ev.quote}>
    <button type="button" className="source-quote" onClick={() => {
      const turn = ctl.turns.find((t) => t.id === ev.segment_id);
      if (turn) {
        ctl.playTurn(turn);
        document.getElementById("turn-" + turn.id)?.scrollIntoView({ block: "nearest" });
      }
    }}>{ev.quote}</button>
  </li>)}</ul>;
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

  const groups = ctl.reviewSections.map((group) => {
    const fields = group.fields.flatMap(({ name, slot }) => {
      const spec = ctl.catalog[name];
      const original = [...ctl.fields].filter(([, entry]) => entry.f.name === name && entry.f.status !== "unknown");
      const entries = original.filter(([key]) => !ctl.outpatientReviewTarget(key));
      if (!slot && (!spec || (original.length && !entries.length))) return [];
      const items = proposals.filter((item) => item.target === name);
      const filled = (!slot || ctl.isRelevant(slot)) && Boolean(entries.length || ctl.hasOutpatientDraft(name) || items.length);
      return [{ name, slot, spec, entries, items, filled }];
    });
    return { ...group, fields, filled: fields.filter((field) => field.filled).length };
  }).filter((group) => group.fields.length && (!onlyFilled || group.filled));
  const draftCount = ctl.reviewProgress.undecided;
  const locked = ctl.outpatientBusy || ctl.reviewEditing;

  return <>
    <article className={`sheet ${onlyFilled ? "only-filled" : ""}`} id="outpatient" aria-labelledby="outpatient-title" ref={sheet}>
      <SheetHeader caseId={ctl.caseId} />
      <div className="sheet-tools">
        <label className="only-filled-toggle"><input type="checkbox" checked={onlyFilled}
          onChange={(e) => setOnlyFilled(e.target.checked)} /> Chỉ hiện mục đã ghi</label>
        <div className="review-actions">
          <button type="button" className="btn btn-quiet" disabled={locked || !draftCount}
            onClick={() => ctl.acceptAllDrafts()}>Xác nhận tất cả</button>
          <button type="button" className="btn btn-primary" disabled={locked || !ctl.hasApprovedRecord}
            onClick={() => void ctl.generatePlan()}>Tiến hành đề xuất</button>
        </div>
        <p className="legend">Xác nhận tất cả áp dụng cho các mục đã ghi còn chờ duyệt.</p>
      </div>
      {ctl.outpatientError && <p role="alert">{ctl.outpatientError}</p>}
      {!ctl.outpatientDraft && <button type="button" className="btn btn-quiet" onClick={() => void ctl.loadOutpatient()}>
        Tải lại bản nháp
      </button>}
      {groups.map((group) => <section key={group.id} id={`grp-${group.id}`}
        className={`group ${CHECKLIST_GROUPS.has(group.id) ? "checklist" : ""}`} aria-label={group.label}>
        <div className="group-head"><h2>{group.label}</h2><span className="tally">{group.filled}/{group.fields.length}</span></div>
        <div className="slots">
          {group.fields.map(({ name, slot, spec, entries, items, filled }) => slot
            ? <Cell key={name} slot={slot} candidate={candidates[name]} items={items} filled={filled} />
            : <div className={`slot ${spec.kind} ${filled ? "" : "empty"}`} key={name}>
              <span className="lbl">{spec.label_vi}</span>
              <div className="entries">
                {entries.length ? entries.map(([key, entry]) => <div key={key}>
                  <FieldEntry entryKey={key} entry={entry} spec={spec} />
                  <Sources evidence={entry.f.evidence} />
                </div>) : <BlankEntry spec={spec} />}
              </div>
            </div>)}
        </div>
        {group.label.startsWith("Sàng lọc") && <p className="cell-note">
          Người trên 6 tuổi cần bác sĩ xác nhận kết quả theo quy tắc của cơ sở.
        </p>}
      </section>)}
    </article>
    {plan && <div className="treatment-sheet" ref={planPanel}><Plan /></div>}
  </>;
}

function Cell({ slot, candidate, items, filled }: {
  slot: OutpatientSlot; candidate?: { value: CellValue; evidence: Evidence[] }; items: Suggestion[]; filled: boolean;
}) {
  const ctl = useVisit();
  const [value, setValue] = useState<CellValue>("");
  const edit = ctl.editingCell === slot.name;
  const relevant = ctl.isRelevant(slot);
  const previous = ctl.cellValues[slot.name];
  const decision = ctl.cellReviews.get(slot.name);
  const key = slot.name + "#1";
  const legacy = ctl.fields.get(key);
  const legacySpec = ctl.catalog[slot.name];
  const priorValue = ctl.decisions.get(key)?.value ?? legacy?.f.value;
  const current = previous ?? candidate?.value;
  const id = "outpatient-" + slot.name;
  const reviewKey = `outpatient:${slot.name}`;
  const useLegacy = Boolean(legacy && legacy.f.status !== "unknown" && legacySpec && !ctl.hasOutpatientDraft(slot.name));
  const begin = () => {
    if (ctl.reviewEditing) return;
    const fallback = slot.kind === "medications" ? [{ name: "" }] : slot.kind === "multi" ? [] : "";
    const status = ctl.decisions.get(key)?.status ?? legacy?.f.status;
    const fromLegacy = slot.kind === "choice" && (status === "positive" || status === "negative") ?
      (status === "positive" ? "Có" : "Không") : priorValue;
    setValue(current ?? fromLegacy ?? fallback);
    ctl.setCellEditing(slot.name);
  };
  const save = () => {
    const prepared = slot.kind === "number" && value !== "" ? Number(value) : value;
    if (typeof prepared === "number" && !Number.isFinite(prepared)) return;
    const empty = prepared === "" || (Array.isArray(prepared) && !prepared.length);
    ctl.reviewCell(slot.name, empty ? "reject" : "clear", empty ? undefined : prepared);
    ctl.setCellEditing(null);
  };
  return <div className={`slot outpatient-cell ${filled ? "" : "empty"}`} tabIndex={candidate && relevant ? 0 : undefined} data-review-key={reviewKey}
    onKeyDown={candidate && relevant && !ctl.reviewEditing ? (e) => {
      if (e.target !== e.currentTarget || e.ctrlKey || e.metaKey || e.altKey) return;
      const key = e.key.toLowerCase();
      if (key === "a" || key === "x") {
        if (previous !== undefined) return;
        ctl.reviewCell(slot.name, key === "a" ? "accept" : "reject");
        ctl.revealNext(reviewKey);
      } else if (key === "s") begin();
      else if (key === "n") ctl.revealNext(reviewKey);
      else return;
      e.preventDefault();
    } : undefined}>
    <span className="lbl">{slot.label}</span>
    <div className="entries">
    {!relevant ? <p className="cell-note">Chưa áp dụng</p> : edit ? <form onSubmit={(e) => { e.preventDefault(); save(); }}>
      <CellInput id={id} slot={slot} value={value} setValue={setValue} />
      <div className="review-actions">
        <button className="btn btn-quiet" type="submit">Lưu mục</button>
        <button className="btn btn-quiet" type="button" onClick={() => ctl.setCellEditing(null)}>Hủy</button>
      </div>
    </form> : <>
      {useLegacy && <>
        <FieldEntry entryKey={key} entry={legacy!} spec={legacySpec!} />
        <Sources evidence={legacy!.f.evidence} />
      </>}
      {!useLegacy && candidate && previous === undefined ? <div className="review-line">
        <div className="review-line-content">
          {decision !== "reject" && current !== undefined && <p className={decision === "accept" ? "cell-verified" : "cell-draft"}>
            {display(current)} <small>{decision === "accept" ? "Đã xác nhận" : "Nháp từ hội thoại"}</small>
          </p>}
          {decision === "reject" && <small>Đã bỏ</small>}
        </div>
        <ReviewActions selected={decision} disabled={ctl.reviewEditing}
          onAction={(action) => action === "edit" ? begin() : ctl.reviewCell(slot.name, decision === action ? "clear" : action)} />
      </div> : <>
        {decision !== "reject" && current !== undefined && <p className={decision === "accept" || previous !== undefined ? "cell-verified" : "cell-draft"}>
          {display(current)} <small>{previous !== undefined ? "Bác sĩ nhập" : decision === "accept" ? "Đã xác nhận" : "Nháp từ hội thoại"}</small>
        </p>}
        {decision === "reject" && <small>Đã bỏ</small>}
      </>}
      {candidate && <Sources evidence={candidate.evidence} />}
      {items.map((item) => <p key={item.id} className="cell-verified">{ctl.planDecisions.get(item.id)?.text ?? item.text} <small>Gợi ý đã duyệt</small></p>)}
      <div className="review-actions">
        {!useLegacy && (!candidate || previous !== undefined) && <button id={id} type="button" className="btn btn-quiet"
          disabled={ctl.reviewEditing} onClick={begin}>{current !== undefined ? "Sửa" : "Nhập"}</button>}
        {previous !== undefined && <button type="button" className="btn btn-quiet" onClick={() => ctl.reviewCell(slot.name, "clear")}>Hoàn tác</button>}
      </div>
    </>}
    </div>
  </div>;
}

function CellInput({ slot, value, setValue, id }: {
  slot: OutpatientSlot; value: CellValue; setValue: (value: CellValue) => void; id: string;
}) {
  const ctl = useVisit();
  if (slot.kind === "medications") {
    const rows = value as MedicationRow[];
    return <div id={id}>
      {rows.map((row, i) => <fieldset className="medication-row" key={i}>
        <legend>Thuốc {i + 1}</legend>
        {Object.entries(ctl.outpatientCatalog!.medication_columns).map(([key, label]) => <label key={key}>
          {label}<input required={key === "name"} maxLength={300} value={row[key] ?? ""}
            onChange={(e) => setValue(rows.map((old, j) => j === i ? { ...old, [key]: e.target.value } : old))} />
        </label>)}
        <button className="btn btn-quiet" type="button" onClick={() => setValue(rows.filter((_, j) => j !== i))}>Xóa dòng</button>
      </fieldset>)}
      <button className="btn btn-quiet" type="button" disabled={rows.length >= 50} onClick={() => setValue([...rows, { name: "" }])}>Thêm thuốc</button>
    </div>;
  }
  if (slot.kind === "choice") return <select id={id} value={String(value)} onChange={(e) => setValue(e.target.value)}>
    <option value="">Chọn…</option>{slot.options.map((option) => <option key={option}>{option}</option>)}
  </select>;
  if (slot.kind === "multi") {
    const selected = value as string[];
    return <div id={id} className="multi-options">{slot.options.map((option) => <label key={option}>
      <input type="checkbox" checked={selected.includes(option)} onChange={(e) =>
        setValue(!e.target.checked ? selected.filter((x) => x !== option) :
          option === "Không" ? [option] : [...selected.filter((x) => x !== "Không"), option])} /> {option}
    </label>)}</div>;
  }
  const type = slot.kind === "pressure" ? "text" : slot.kind;
  return <input id={id} type={type} step={type === "number" ? "any" : undefined}
    min={type === "number" && slot.name !== "temperature_c" ? 0 : undefined}
    max={slot.name === "pain_vas" ? 10 : slot.name === "oxygen_saturation" ? 100 : slot.name === "age_years" ? 130 : undefined}
    pattern={slot.kind === "pressure" ? "[1-9][0-9]{0,2}/[1-9][0-9]{0,2}" : undefined}
    placeholder={slot.kind === "pressure" ? "Tâm thu/tâm trương" : undefined}
    maxLength={4000} value={String(value)} onChange={(e) => setValue(e.target.value)} />;
}

function Plan() {
  const ctl = useVisit();
  const sections = ctl.plan?.sections ?? [];
  const trace = ctl.plan?.trace;
  const firstReason = sections[0]?.reason;
  const sharedReason = firstReason && sections.every((section) =>
    section.status === "insufficient_data" && section.reason === firstReason && !section.items.length,
  ) ? firstReason : null;
  return <section className="plan-review" aria-label="Gợi ý điều trị">
    <h2>Gợi ý từ hồ sơ đã duyệt</h2>
    {trace?.strategy && !ctl.stalePlan && <RagTraceDetails trace={trace}
      extraction={{ draft: ctl.result?.draft, transcript: ctl.result?.transcript,
        candidates: ctl.outpatientDraft?.candidates }} />}
    {ctl.stalePlan && <p role="status">Hồ sơ đã đổi. Nhấn “Tiến hành đề xuất” để cập nhật gợi ý.</p>}
    {sharedReason && !ctl.stalePlan && <p role="status">{sharedReason}</p>}
    {!sharedReason && sections.map((section) => <div key={section.section} className="plan-section">
      <h3>{sectionNames[section.section]}</h3>
      {section.reason && <p>{section.reason}</p>}
      {trace && !section.reason && !ctl.stalePlan && <RagTargetStatuses trace={trace} names={section.targets} />}
      {section.items.map((item) => <PlanItem key={item.id} item={item} />)}
    </div>)}
  </section>;
}

function PlanItem({ item }: { item: Suggestion }) {
  const ctl = useVisit();
  const decision = ctl.planDecisions.get(item.id);
  const [edit, setEdit] = useState(false);
  const [text, setText] = useState("");
  const label = ctl.outpatientCatalog?.forms.flatMap((form) => form.groups.flatMap((g) => g.fields))
    .find((slot) => slot.name === item.target)?.label;
  const sourceLabels = item.field_ids.map((id) => {
    const name = id.split(":")[0];
    return ctl.catalog[name]?.label_vi ?? ctl.outpatientCatalog?.forms
      .flatMap((form) => form.groups.flatMap((g) => g.fields)).find((slot) => slot.name === name)?.label ?? name;
  });
  return <article className="plan-item">
    <b>{label}</b> {item.demo && <small>Mô phỏng</small>}
    <p>{item.text}</p>
    <details><summary>Căn cứ</summary>
      <p>{item.rationale}</p><p>Hồ sơ: {sourceLabels.join(", ")}</p>
      <p>{item.citation.source_url?.startsWith("https://")
        ? <a href={item.citation.source_url} target="_blank" rel="noreferrer">{item.citation.title}</a>
        : item.citation.title} · {item.citation.version}</p><blockquote>{item.citation.excerpt}</blockquote>
    </details>
    {decision && <p>{decision.action === "reject" ? "Đã bỏ" : decision.text ?? "Đã xác nhận"}</p>}
    {edit ? <form onSubmit={(e) => {
      e.preventDefault();
      if (!text.trim()) return;
      ctl.decidePlan({ suggestion_id: item.id, action: "edit", text: text.trim() });
      setEdit(false);
    }}>
      <textarea aria-label="Nội dung bác sĩ sửa" required maxLength={4000} value={text} onChange={(e) => setText(e.target.value)} />
      <button type="submit" className="btn btn-quiet" disabled={ctl.stalePlan || ctl.outpatientBusy}>Lưu</button>
      <button type="button" className="btn btn-quiet" onClick={() => setEdit(false)}>Hủy</button>
    </form> : <ReviewActions selected={decision?.action} disabled={ctl.stalePlan || ctl.outpatientBusy}
      onAction={(action) => action === "edit" ? (setText(decision?.text ?? item.text), setEdit(true)) :
        ctl.decidePlan({ suggestion_id: item.id, action })} />}
  </article>;
}
