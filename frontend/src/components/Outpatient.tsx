import { useState } from "react";
import { useVisit } from "../App";
import type { CellValue, Evidence, MedicationRow, OutpatientSlot, Status, Suggestion } from "../types";
import { FieldEntry } from "./FieldEntry";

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
const statusLabels: Record<Status, string> = {
  positive: "Có", negative: "Không", present: "", not_assessed: "Chưa đánh giá", unknown: "Chưa có dữ liệu",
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
  const [active, setActive] = useState("examination");
  if (!ctl.outpatientCatalog || !ctl.result || ctl.live) return null;
  const forms = ctl.outpatientCatalog.forms;
  const selected = forms.find((form) => form.id === active) ?? forms[0];
  const candidates = ctl.outpatientDraft?.candidates ?? {};
  const shown = (name: string) => {
    if (ctl.cellReviews.get(name) === "reject") return undefined;
    if (name in ctl.cellValues) return ctl.cellValues[name];
    if (candidates[name]) return candidates[name].value;
    const field = ctl.fields.get(name + "#1")?.f;
    const decision = ctl.decisions.get(name + "#1");
    if (decision?.action === "reject") return undefined;
    const status = decision?.action === "edit" && !decision.editing ? decision.status : field?.status;
    if (status === "positive" || status === "negative") return statusLabels[status];
    if (name === "pain_present") {
      const vas = ctl.cellValues.pain_vas ?? candidates.pain_vas?.value ?? ctl.fields.get("pain_vas#1")?.f.value;
      if (typeof vas === "number" && vas > 0) return "Có";
    }
    return (decision?.action === "edit" && !decision.editing ? decision.value : field?.value) ?? undefined;
  };

  return <section className="outpatient form" id="outpatient" aria-label="Hồ sơ ngoại trú">
    <details open className="visit-summary">
      <summary>Tóm tắt hội thoại</summary>
      {ctl.outpatientDraft?.summary.length ? <ul className="summary-items">
        {ctl.outpatientDraft.summary.map((item, index) => <li key={item.name + index}>
          <b>{item.label}</b> <span>{display(item.value) || statusLabels[item.status]}</span>
          <Sources evidence={item.evidence} />
        </li>)}
      </ul> : <p>{ctl.outpatientBusy ? "Đang tổng hợp…" : "Chưa có dữ kiện để tóm tắt."}</p>}
      {!ctl.outpatientDraft && !ctl.outpatientBusy &&
        <button type="button" className="btn btn-quiet" onClick={() => void ctl.loadOutpatient()}>Tải lại bản tóm tắt</button>}
    </details>

    <nav aria-label="Biểu mẫu ngoại trú" className="outpatient-nav">
      {forms.map((form) => <button key={form.id} type="button" className="section-chip" aria-pressed={active === form.id}
        onClick={() => setActive(form.id)}>{form.label}</button>)}
    </nav>
    {ctl.outpatientError && <p role="alert">{ctl.outpatientError}</p>}
    {selected.id === "care_plan" && <Plan />}
    {selected.groups.map((group) => <fieldset key={selected.id + group.label} className="outpatient-group">
      <legend>{group.label}</legend>
      {group.fields.filter((slot) => (!slot.when || (shown(slot.when[0]) === slot.when[1] &&
          (slot.when[0] !== "analgesic_used" || shown("pain_present") === "Có"))) &&
          (slot.name !== "home_medications" || shown("home_medication_status") !== "Không")).map((slot) => (
        <Cell key={slot.name} slot={slot} candidate={candidates[slot.name]} />
      ))}
      {group.label.startsWith("Sàng lọc") && <p className="cell-note">
        Người trên 6 tuổi cần bác sĩ xác nhận kết quả theo quy tắc của cơ sở.
      </p>}
    </fieldset>)}
  </section>;
}

function Cell({ slot, candidate }: { slot: OutpatientSlot; candidate?: { value: CellValue; evidence: Evidence[] } }) {
  const ctl = useVisit();
  const [edit, setEdit] = useState(false);
  const [value, setValue] = useState<CellValue>("");
  const previous = ctl.cellValues[slot.name];
  const decision = ctl.cellReviews.get(slot.name);
  const key = slot.name + "#1";
  const legacy = ctl.fields.get(key);
  const legacySpec = ctl.catalog[slot.name];
  const priorValue = ctl.decisions.get(key)?.value ?? legacy?.f.value;
  const current = previous ?? candidate?.value;
  const items = ctl.stalePlan ? [] : (ctl.plan?.sections.flatMap((s) => s.items) ?? []).filter(
    (item) => item.target === slot.name && ["accept", "edit"].includes(ctl.planDecisions.get(item.id)?.action ?? ""),
  );
  const id = "outpatient-" + slot.name;
  const begin = () => {
    const fallback = slot.kind === "medications" ? [{ name: "" }] : slot.kind === "multi" ? [] : "";
    const status = ctl.decisions.get(key)?.status ?? legacy?.f.status;
    const fromLegacy = slot.kind === "choice" && (status === "positive" || status === "negative") ?
      statusLabels[status] : priorValue;
    setValue(current ?? fromLegacy ?? fallback);
    setEdit(true);
  };
  const save = () => {
    const prepared = slot.kind === "number" && value !== "" ? Number(value) : value;
    if (typeof prepared === "number" && !Number.isFinite(prepared)) return;
    const empty = prepared === "" || (Array.isArray(prepared) && !prepared.length);
    ctl.reviewCell(slot.name, empty ? "reject" : "clear", empty ? undefined : prepared);
    setEdit(false);
  };
  return <div className="outpatient-cell">
    <label htmlFor={id}>{slot.label}</label>
    {edit ? <form onSubmit={(e) => { e.preventDefault(); save(); }}>
      <CellInput id={id} slot={slot} value={value} setValue={setValue} />
      <div className="review-actions">
        <button className="btn btn-quiet" type="submit">Lưu mục</button>
        <button className="btn btn-quiet" type="button" onClick={() => setEdit(false)}>Hủy</button>
      </div>
    </form> : <>
      {legacy && legacySpec && previous === undefined && !candidate && !decision &&
        <FieldEntry entryKey={key} entry={legacy} spec={legacySpec} />}
      {decision !== "reject" && current !== undefined && <p className={decision === "accept" || previous !== undefined ? "cell-verified" : "cell-draft"}>
        {display(current)} <small>{previous !== undefined ? "Bác sĩ nhập" : decision === "accept" ? "Đã xác nhận" : "Nháp từ hội thoại"}</small>
      </p>}
      {decision === "reject" && <small>Đã bỏ</small>}
      {candidate && <Sources evidence={candidate.evidence} />}
      {items.map((item) => <p key={item.id} className="cell-verified">{ctl.planDecisions.get(item.id)?.text ?? item.text} <small>Gợi ý đã duyệt</small></p>)}
      <div className="review-actions">
        {candidate && !decision && previous === undefined && <>
          <button type="button" className="btn btn-quiet" onClick={() => ctl.reviewCell(slot.name, "accept")}>Xác nhận</button>
          <button type="button" className="btn btn-quiet" onClick={() => ctl.reviewCell(slot.name, "reject")}>Bỏ</button>
        </>}
        <button id={id} type="button" className="btn btn-quiet" onClick={begin}>{current !== undefined || legacy ? "Sửa" : "Nhập"}</button>
        {(decision || previous !== undefined) && <button type="button" className="btn btn-quiet" onClick={() => ctl.reviewCell(slot.name, "clear")}>Hoàn tác</button>}
      </div>
    </>}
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
  return <section className="plan-review" aria-label="Gợi ý điều trị">
    <h2>Gợi ý từ hồ sơ đã duyệt</h2>
    <button type="button" className="btn btn-primary" disabled={ctl.outpatientBusy} onClick={() => void ctl.generatePlan()}>
      {ctl.plan ? "Tạo lại gợi ý" : "Tạo gợi ý"}
    </button>
    {ctl.stalePlan && <p role="status">Hồ sơ đã đổi. Tạo lại gợi ý để tiếp tục duyệt.</p>}
    {ctl.plan?.sections.map((section) => <div key={section.section} className="plan-section">
      <h3>{sectionNames[section.section]}</h3>
      {section.reason && <p>{section.reason}</p>}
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
      <p>{item.citation.title} · {item.citation.version}</p><blockquote>{item.citation.excerpt}</blockquote>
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
    </form> : <div className="review-actions">
      <button type="button" className="btn btn-quiet" disabled={ctl.stalePlan || ctl.outpatientBusy}
        onClick={() => ctl.decidePlan({ suggestion_id: item.id, action: "accept" })}>Xác nhận</button>
      <button type="button" className="btn btn-quiet" disabled={ctl.stalePlan || ctl.outpatientBusy}
        onClick={() => { setText(decision?.text ?? item.text); setEdit(true); }}>Sửa</button>
      <button type="button" className="btn btn-quiet" disabled={ctl.stalePlan || ctl.outpatientBusy}
        onClick={() => ctl.decidePlan({ suggestion_id: item.id, action: "reject" })}>Bỏ</button>
    </div>}
  </article>;
}
