import { useEffect, useRef, useState } from "react";
import { useVisit } from "../App";
import { BASELINE_S, fmtClock } from "../lib/format";

export function ExportCard() {
  const ctl = useVisit();
  const card = useRef<HTMLElement>(null);
  const [copied, setCopied] = useState(false);
  const exported = ctl.exported;

  useEffect(() => {
    card.current?.scrollIntoView({ block: "start", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }, [exported]);

  if (!exported) return null;
  const { response, elapsed } = exported;
  const s = response.stats;
  const json = JSON.stringify(response.form, null, 2);
  const faster = elapsed < BASELINE_S;

  const download = () => {
    const url = URL.createObjectURL(new Blob([json], { type: "application/json" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: `${response.form.case_id}.form.json` });
    document.body.append(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  return (
    <section className="export" ref={card} aria-labelledby="export-title">
      <h2 id="export-title">Đã xuất phiếu</h2>
      <p className="export-time">
        Thời gian ca <b className={faster ? "good" : "bad"}>{fmtClock(elapsed)}</b>, {faster ? "nhanh hơn" : "chậm hơn"} nhập EForm{" "}
        {fmtClock(Math.abs(BASELINE_S - elapsed))}.
      </p>
      {s && (
        <ul className="tallies">
          <li>
            <b>{s.accepted}</b>
            <span>xác nhận</span>
          </li>
          <li>
            <b>{s.edited}</b>
            <span>bác sĩ sửa</span>
          </li>
          <li>
            <b>{s.rejected}</b>
            <span>bỏ</span>
          </li>
          <li className={s.undecided ? "undecided" : ""}>
            <b>{s.undecided}</b>
            <span>chưa duyệt, gửi ở trạng thái chưa xác nhận</span>
          </li>
        </ul>
      )}
      <div className="export-actions">
        <button className="btn btn-quiet" type="button" onClick={download}>
          Tải JSON
        </button>
        <button
          className="btn btn-quiet"
          type="button"
          onClick={() => void navigator.clipboard?.writeText(json).then(() => setCopied(true))}
        >
          {copied ? "Đã sao chép" : "Sao chép"}
        </button>
      </div>
      <details>
        <summary>Xem JSON</summary>
        <pre>{json}</pre>
      </details>
    </section>
  );
}
