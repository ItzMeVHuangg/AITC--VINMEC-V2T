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
        <small className="brand-version">v1.0.2</small>
      </div>
      <div className="bar-fields">
        <label className="bar-field">
          <span>Mã ca</span>
          <input value={ctl.caseId.replace(/^MOCK_/, "")} disabled={ctl.mode !== "idle"} autoComplete="off" spellCheck={false}
            onChange={(e) => ctl.setCase(ctl.health?.synthetic_only !== false ? `MOCK_${e.target.value.replace(/^MOCK_/, "")}` : e.target.value, ctl.verifiedBy)} />
        </label>
        <label className="bar-field">
          <span>Bác sĩ</span>
          <input value={ctl.verifiedBy} placeholder="Nhập tên bác sĩ" autoComplete="off" spellCheck={false} onChange={(e) => ctl.setCase(ctl.caseId, e.target.value)} />
        </label>
      </div>
      <div className="clock" title="Thời gian ca khám so với nhập EForm trung bình 8 phút 30 giây">
        <span className={s > BASELINE_S ? "over" : ""}>{fmtClock(s)}</span>
        <small>EForm</small>
      </div>
      <button className="btn btn-ghost" type="button" onClick={() => ctl.newCase()}>
        Ca mới
      </button>
      <a className="knowledge-link" href="/knowledge" target="_blank" rel="noreferrer">Kho tài liệu</a>
    </header>
  );
}
