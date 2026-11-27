import { useVisit } from "../App";

export function Dock() {
  const ctl = useVisit();
  return (
    <footer className="dock">
      <p className={`dock-status ${ctl.status.kind}`} role="status" aria-atomic="true">
        {ctl.status.text}
      </p>
      {!ctl.live && ctl.result && <button className="btn btn-quiet" type="button"
        onClick={() => document.getElementById("outpatient")?.scrollIntoView({ block: "start" })}>
        Đến hồ sơ
      </button>}
      <button className="btn btn-primary" type="button" disabled={!ctl.result || ctl.live || ctl.inflight || ctl.outpatientBusy || ctl.reviewEditing}
        onClick={() => void ctl.exportForm()}>
        Xuất hồ sơ
      </button>
    </footer>
  );
}
