import { useVisit } from "../App";

export function Dock() {
  const ctl = useVisit();
  const total = ctl.fields.size;
  const decided = total - ctl.undecided;
  return (
    <footer className="dock">
      <p className={`dock-status ${ctl.status.kind}`} role="status" aria-atomic="true">
        {ctl.status.text}
      </p>
      {total > 0 && (
        <div className="dock-progress">
          <span className="dock-count">
            Đã duyệt <b>{decided}</b>/{total} mục
          </span>
          <span className="meter" aria-hidden="true">
            <span style={{ width: `${(100 * decided) / total}%` }} />
          </span>
        </div>
      )}
      <button className="btn btn-primary" type="button" disabled={!total || ctl.live || ctl.inflight} onClick={() => void ctl.exportForm()}>
        Xác nhận và xuất
      </button>
    </footer>
  );
}
