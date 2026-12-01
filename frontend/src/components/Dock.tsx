import { useVisit } from "../App";

export function Dock() {
  const ctl = useVisit();
  if (ctl.mode === "idle") return null; // nothing to report or export before the visit starts
  return (
    <footer className="dock">
      <p className={`dock-status ${ctl.status.kind}`} role="status" aria-atomic="true">
        {ctl.status.text}
      </p>
      {ctl.mode === "done" && <button className="btn btn-primary" type="button" disabled={!ctl.result || ctl.live || ctl.inflight || ctl.outpatientBusy || ctl.reviewEditing}
        onClick={() => void ctl.exportForm()}>
        Xuất hồ sơ
      </button>}
    </footer>
  );
}
