import { useEffect, useRef, useState, type ReactNode } from "react";
import { useVisit } from "../App";
import { CHECKLIST_GROUPS, GROUPS } from "../lib/format";
import { signature } from "../lib/fields";
import type { Entry, FieldSpec } from "../types";
import { BlankEntry, FieldEntry } from "./FieldEntry";

const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** The printed outpatient form: every field is on paper from the start, so writing never shifts the layout. */
export function FormSheet({ children }: { children?: ReactNode }) {
  const ctl = useVisit();
  const [onlyFilled, setOnlyFilled] = useState(false);
  const scroller = useRef<HTMLElement>(null);
  const userScrolledAt = useRef(0);

  const byGroup: Record<string, FieldSpec[]> = {};
  for (const spec of Object.values(ctl.catalog)) (byGroup[spec.group] ??= []).push(spec);
  const entriesOf = (name: string) => [...ctl.fields].filter(([, e]) => e.f.name === name);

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
  const jump = (g: string) => {
    scroller.current?.querySelector(`#grp-${g}`)?.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
    markScroll();
  };
  const counts = GROUPS.map(([g, title, short]) => {
    const specs = byGroup[g] ?? [];
    return { g, title, short, total: specs.length, filled: specs.filter((s) => entriesOf(s.name).length > 0).length };
  }).filter((c) => c.total > 0);

  return (
    <section className="sheet-scroll" aria-label="Phiếu khám" ref={scroller} onWheel={markScroll} onTouchMove={markScroll} onKeyDown={markScroll}>
      <nav className="sections" aria-label="Các nhóm trong phiếu">
        {counts.map((c) => (
          <button
            key={c.g}
            type="button"
            className={`section-chip ${c.filled ? "has" : ""}`}
            title={`${c.title}: ${c.filled}/${c.total} mục đã ghi`}
            aria-label={`${c.title}, ${c.filled} trên ${c.total} mục đã ghi`}
            onClick={() => jump(c.g)}
          >
            {c.short}
            {/* remounts when the count changes → the number flashes as the group gets written */}
            <span key={c.filled} className="section-count">
              {c.filled}
            </span>
          </button>
        ))}
      </nav>
      <article className={`sheet ${onlyFilled ? "only-filled" : ""}`}>
        <header className="sheet-head">
          <div>
            <h1>Phiếu khám ngoại trú</h1>
            <p>Ngoại thần kinh, cột sống</p>
          </div>
          <dl className="sheet-meta">
            <div>
              <dt>Mã ca</dt>
              <dd>{ctl.caseId}</dd>
            </div>
            <div>
              <dt>Ngày khám</dt>
              <dd>{new Date().toLocaleDateString("vi-VN")}</dd>
            </div>
          </dl>
        </header>
        <div className="sheet-tools">
          <p className="legend">
            <span className="ink-sample draft">Mực xanh</span> là AI ghi nháp từ lời nói. <span className="ink-sample ok">Mực đen</span> là đã được bác sĩ
            xác nhận.
          </p>
          <label className="only-filled-toggle">
            <input type="checkbox" checked={onlyFilled} onChange={(e) => setOnlyFilled(e.target.checked)} /> Chỉ hiện mục đã ghi
          </label>
        </div>

        {GROUPS.map(([g, title]) => {
          const specs = byGroup[g] ?? [];
          if (!specs.length) return null;
          const filled = specs.filter((s) => entriesOf(s.name).length > 0).length;
          return (
            <section key={g} id={`grp-${g}`} className={`group ${CHECKLIST_GROUPS.has(g) ? "checklist" : ""} ${filled ? "" : "empty"}`} aria-label={title}>
              <div className="group-head">
                <h2>{title}</h2>
                <span className="tally">
                  {filled}/{specs.length}
                </span>
              </div>
              <div className="slots">
                {specs.map((spec) => (
                  <Slot key={spec.name} spec={spec} entries={entriesOf(spec.name)} />
                ))}
              </div>
            </section>
          );
        })}
      </article>
      {children}
    </section>
  );
}

function Slot({ spec, entries }: { spec: FieldSpec; entries: [string, Entry][] }) {
  return (
    <div className={`slot ${spec.kind} ${entries.length ? "" : "empty"}`}>
      <span className="lbl">{spec.label_vi}</span>
      <div className="entries">
        {entries.length === 0 ? (
          <BlankEntry spec={spec} />
        ) : (
          // key includes the signature: a changed value remounts → it is written again, in ink, on screen
          entries.map(([key, entry]) => <FieldEntry key={`${key}|${signature(entry.f)}`} entryKey={key} entry={entry} spec={spec} />)
        )}
      </div>
    </div>
  );
}
