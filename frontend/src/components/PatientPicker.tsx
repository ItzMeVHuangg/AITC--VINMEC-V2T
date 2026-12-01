import { useState } from "react";
import { useVisit } from "../App";
import { ageText, plain } from "../lib/format";

/** First step of a visit (ADR 12): choose the registered patient; administrative data comes with them. */
export function PatientPicker() {
  const ctl = useVisit();
  const [query, setQuery] = useState("");
  const today = new Date();
  const q = plain(query.trim());
  const found = ctl.patients.filter((p) =>
    !q || plain(p.patient_name).includes(q) || plain(p.patient_id).includes(q) || p.birth_date.startsWith(q));

  return (
    <div className="picker">
      <label className="picker-search">
        <span>Tìm bệnh nhân</span>
        <input type="search" value={query} autoFocus autoComplete="off" spellCheck={false}
          placeholder="Họ tên, mã bệnh nhân hoặc năm sinh" onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && found.length === 1) ctl.selectPatient(found[0].patient_id); }} />
      </label>
      {ctl.patients.length === 0 ? <p className="muted">Chưa tải được danh sách bệnh nhân.</p>
        : found.length === 0 ? <p className="muted">Không có bệnh nhân phù hợp.</p>
        : <ul className="patient-list">
          {found.map((p) => <li key={p.patient_id}>
            <button type="button" onClick={() => ctl.selectPatient(p.patient_id)}>
              <strong>{p.patient_name}</strong>
              <span>{p.sex} · {ageText(p.birth_date, today)} · {p.patient_id.replace(/^MOCK_/, "")}</span>
              <span className="patient-last">{p.last_visit
                ? `Khám lần trước ${new Date(p.last_visit.visit_date).toLocaleDateString("vi-VN")}${p.last_visit.diagnosis ? `: ${p.last_visit.diagnosis}` : ""}`
                : "Khám lần đầu"}</span>
            </button>
          </li>)}
        </ul>}
    </div>
  );
}
