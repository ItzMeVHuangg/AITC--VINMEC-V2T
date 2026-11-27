import { useVisit } from "../App";
import { BASELINE_S, fmtClock } from "../lib/format";
import { useClock } from "./useClock";

export function TopBar() {
  const ctl = useVisit();
  const s = useClock(ctl);
  return (
    <header className="bar">
      <div className="brand">
        <svg className="brand-mark" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M9 4.5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0z" />
          <path d="M5.5 10.5a6.5 6.5 0 0 0 9.2 5.9M18.5 10.5a6.5 6.5 0 0 1-.7 2.9M12 17v3.5" />
          <path d="M15.5 20.5l4.8-4.8 1.5 1.5-4.8 4.8h-1.5z" />
        </svg>
        <span>VoiceForm</span>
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
    </header>
  );
}
