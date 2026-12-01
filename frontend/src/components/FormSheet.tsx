import { useEffect, useRef, useState } from "react";
import { useVisit } from "../App";
import { signature } from "../lib/fields";
import { ageText } from "../lib/format";
import type { FormSection } from "../lib/sections";
import { FieldEntry } from "./FieldEntry";
import { Cell } from "./Outpatient";

const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/**
 * The three printed outpatient forms: every field is on paper from the start, so writing never shifts the layout.
 * Rows are the outpatient fields only; recorded specialty findings are written inside the field they detail.
 * Every field is an input the clinician can type or tick in during the visit too; entries carry over to review.
 */
export function FormSheet() {
  const ctl = useVisit();
  const [onlyFilled, setOnlyFilled] = useState(false);
  const scroller = useRef<HTMLElement>(null);
  const userScrolledAt = useRef(0);

  const all = ctl.reviewSections;
  const sections = all.filter(({ form }) => form === ctl.activeForm);
  const entriesOf = (name: string) => [...ctl.fields].filter(([, e]) => e.f.name === name);
  const recorded = (name: string) => name in ctl.cellValues || entriesOf(name).some(([, e]) => e.f.status !== "unknown");

  // follow the newest written entry — wide screens only, and not right after the doctor scrolled the sheet
  useEffect(() => {
    if (!ctl.lastFresh.length || Date.now() - userScrolledAt.current < 8000) return;
    if (window.matchMedia("(max-width: 900px)").matches) return;
    const el = scroller.current?.querySelector(`[data-key="${CSS.escape(ctl.lastFresh[0])}"]`);
    el?.scrollIntoView({ block: "nearest", behavior: reducedMotion() ? "auto" : "smooth" });
  }, [ctl.lastFresh]);

  // reveal(): a chip in the conversation or "next" in review → bring the entry into view and give it keyboard focus
  useEffect(() => {
    if (!ctl.revealSeq || !ctl.selected) return;
    const el = scroller.current?.querySelector<HTMLElement>(`[data-key="${CSS.escape(ctl.selected)}"]`);
    el?.scrollIntoView({ block: "center", behavior: reducedMotion() ? "auto" : "smooth" });
    el?.focus({ preventScroll: true });
    userScrolledAt.current = Date.now(); // do not let live-follow pull the sheet away right after
  }, [ctl.revealSeq]); // eslint-disable-line react-hooks/exhaustive-deps

  const markScroll = () => {
    userScrolledAt.current = Date.now();
  };
  return (
    <section className="sheet-scroll" aria-label="Phiếu khám" ref={scroller} onWheel={markScroll} onTouchMove={markScroll} onKeyDown={markScroll}>
      <article className={`sheet ${onlyFilled ? "only-filled" : ""}`}>
        <SheetHeader />
        <div className="sheet-tools">
          <p className="legend">
            <span className="ink-sample draft">Mực xanh</span> là nội dung ghi nháp. Bác sĩ có thể nhập hoặc sửa trực tiếp vào phiếu.
          </p>
          <label className="only-filled-toggle">
            <input type="checkbox" checked={onlyFilled} onChange={(e) => setOnlyFilled(e.target.checked)} /> Chỉ hiện mục đã ghi
          </label>
        </div>
        <FormTabs sections={all} filledIn={(names) => names.some(recorded)} />

        {sections.map((section) => {
          const filled = section.fields.filter(({ name, details }) => [name, ...details].some(recorded)).length;
          return (
            <section key={section.id} id={`grp-${section.id}`} className={`group ${filled ? "" : "empty"}`} aria-label={section.label}>
              <div className="group-head">
                <h3>{section.label}</h3>
              </div>
              <div className="slots">
                {section.fields.map(({ name, slot, details }) => (
                  <Cell key={name} slot={slot} items={[]} filled={[name, ...details].some(recorded)}>
                    {details.filter((d) => ctl.catalog[d] && entriesOf(d).length).map((d) => <div className="detail" key={d}>
                      <span className="detail-lbl">{ctl.catalog[d].label_vi}</span>
                      {/* key includes the signature: a changed value remounts → it is written again, in ink, on screen */}
                      {entriesOf(d).map(([key, entry]) =>
                        <FieldEntry key={`${key}|${signature(entry.f)}`} entryKey={key} entry={entry} spec={ctl.catalog[d]} />)}
                    </div>)}
                  </Cell>
                ))}
              </div>
            </section>
          );
        })}
      </article>
    </section>
  );
}

/** One tab per outpatient form; each form is its own page. `filledIn` tells whether any of the names is recorded. */
export function FormTabs({ sections, filledIn, badges = {} }: {
  sections: FormSection[]; filledIn: (names: string[]) => boolean; badges?: Record<string, string>;
}) {
  const ctl = useVisit();
  const forms = [...new Map(sections.map((s) => [s.form, s.formLabel])).entries()];
  return (
    <div className="form-tabs" role="tablist" aria-label="Loại phiếu">
      {forms.map(([form, label]) => {
        const fields = sections.filter((s) => s.form === form).flatMap((s) => s.fields);
        const filled = fields.filter(({ name, details }) => filledIn([name, ...details])).length;
        return (
          <button key={form} type="button" role="tab" aria-selected={ctl.activeForm === form}
            onClick={() => ctl.setActiveForm(form)}>
            {label}<small>{filled}/{fields.length}</small>
            {badges[form] && <span className="tab-badge">{badges[form]}</span>}
          </button>
        );
      })}
    </div>
  );
}

/** The patient the record belongs to (ADR 12) and the examining doctor (ADR 13): read-only, from the directories. */
export function SheetHeader() {
  const ctl = useVisit();
  const p = ctl.patient;
  const d = ctl.doctor;
  const day = ctl.startedAt ? new Date(ctl.startedAt) : new Date();
  if (!p) return null;
  return <>
    <header className="sheet-head">
      <div>
        <h1 id="outpatient-title">{p.patient_name}</h1>
        <p>{p.sex} · {ageText(p.birth_date, day)} · sinh {new Date(p.birth_date).toLocaleDateString("vi-VN")}
          {p.address && <> · {p.address}</>}</p>
        {d && <p className="sheet-doctor">{d.clinic} · {d.title} {d.name}</p>}
      </div>
      <dl className="sheet-meta">
        <div><dt>Mã BN</dt><dd>{p.patient_id.replace(/^MOCK_/, "")}</dd></div>
        <div><dt>{p.payer_type === "BHYT" ? "Số thẻ BHYT" : "Đối tượng"}</dt>
          <dd>{p.payer_type === "BHYT" ? p.insurance_number ?? "BHYT" : p.payer_type}</dd></div>
        <div><dt>Ngày khám</dt><dd>{day.toLocaleDateString("vi-VN")}</dd></div>
      </dl>
    </header>
    <PreviousVisit />
  </>;
}

/** The patient's previous visit (ADR 13): what it recorded, and a way to take it into this record. */
function PreviousVisit() {
  const ctl = useVisit();
  const last = ctl.patient?.last_visit;
  if (!last) return null;
  const date = new Date(last.visit_date).toLocaleDateString("vi-VN");
  const meds = last.home_medications ?? [];
  const remaining = ctl.carryCandidates.length;
  return <details className="previous-visit">
    <summary>
      <span className="previous-label">Lần khám trước {date}</span>
      {last.diagnosis && <span className="previous-dx">{last.diagnosis}</span>}
    </summary>
    <dl>
      {last.medical_history && <div><dt>Tiền sử bệnh</dt><dd>{last.medical_history}</dd></div>}
      {last.allergy_status && <div><dt>Dị ứng</dt><dd>{last.allergy_status}{last.allergens ? `: ${last.allergens}` : ""}</dd></div>}
      {meds.length > 0 && <div><dt>Thuốc đang dùng</dt><dd>{meds.map((m) => [m.name, m.dose_days].filter(Boolean).join(", ")).join("; ")}</dd></div>}
    </dl>
    {remaining > 0 && <button type="button" className="btn btn-quiet" onClick={() => ctl.carryAll()}>
      Lấy tiền sử, dị ứng và thuốc vào phiếu</button>}
    <p className="cell-note">Nội dung lấy từ lần trước được ghi nguồn riêng; sửa trong ô nếu đã thay đổi.</p>
  </details>;
}
