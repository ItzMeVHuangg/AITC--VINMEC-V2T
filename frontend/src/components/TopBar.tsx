import { useVisit } from "../App";
import { BASELINE_S, fmtClock } from "../lib/format";
import { useClock } from "./useClock";

export function TopBar() {
  const ctl = useVisit();
  const s = useClock(ctl);
  return (
    <header className="bar">
      <div className="brand">
        <img className="brand-mark" src="/favicon.svg" alt="A12" />
        <span className="brand-name">Clinical AI Assistant</span>
      </div>
      <div className="bar-fields">
        {ctl.doctors.length ? <label className="bar-field">
          <span>Bác sĩ</span>
          <select value={ctl.doctor?.doctor_id ?? ""} disabled={ctl.live} onChange={(e) => ctl.selectDoctor(e.target.value)}>
            {ctl.doctors.map((d) => <option key={d.doctor_id} value={d.doctor_id}>{d.title} {d.name} · {d.specialty}</option>)}
          </select>
        </label> : <label className="bar-field">
          <span>Bác sĩ</span>
          <input value={ctl.verifiedBy} placeholder="Nhập tên bác sĩ" autoComplete="off" spellCheck={false} onChange={(e) => ctl.setCase(ctl.caseId, e.target.value)} />
        </label>}
      </div>
      <div className="clock" title="Thời gian ca khám so với nhập EForm trung bình 8 phút 30 giây">
        <span className={s > BASELINE_S ? "over" : ""}>{fmtClock(s)}</span>
      </div>
      <button className="btn btn-ghost" type="button" onClick={() => ctl.newCase()}>
        Khám bệnh nhân khác
      </button>
      <a className="knowledge-link" href="/knowledge" target="_blank" rel="noreferrer">Kho tài liệu</a>
    </header>
  );
}
