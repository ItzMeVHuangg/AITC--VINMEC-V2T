import { useLayoutEffect, useMemo, useRef } from "react";
import { useVisit } from "../App";
import { entriesByTurn } from "../lib/fields";
import { SPEAKER_VI, fmtClock } from "../lib/format";
import type { Turn } from "../types";
import { StartCard } from "./Console";
import { PatientPicker } from "./PatientPicker";

/** Marks the selected entry's quotes inside a turn (case-insensitive, verbatim). */
function Highlighted({ text, quotes }: { text: string; quotes: string[] }) {
  if (!quotes.length) return <>{text}</>;
  const lower = text.toLocaleLowerCase("vi");
  const spans = quotes
    .map((q) => {
      const k = lower.indexOf(q.toLocaleLowerCase("vi"));
      return k >= 0 ? ([k, k + q.length] as const) : null;
    })
    .filter((x): x is readonly [number, number] => x !== null)
    .sort((a, b) => a[0] - b[0]);
  const parts: React.ReactNode[] = [];
  let cur = 0;
  spans.forEach(([a, b], i) => {
    if (a < cur) return;
    parts.push(text.slice(cur, a), <mark key={i}>{text.slice(a, b)}</mark>);
    cur = b;
  });
  parts.push(text.slice(cur));
  return <>{parts}</>;
}

interface Captured {
  key: string;
  label: string;
}

function TurnRow({ turn, quotes, captured }: { turn: Turn; quotes: string[]; captured: Captured[] }) {
  const ctl = useVisit();
  const who = turn.speaker ? SPEAKER_VI[turn.speaker] : null;
  const text = turn.pending ? "Đang nhận dạng đoạn này…" : (turn.shown ?? turn.text);
  const cls = ["turn", turn.speaker || "unknown", turn.speaking && "speaking", turn.pending && "pending", turn.failed && "failed",
    turn.audio && "has-audio", quotes.length && "linked"].filter(Boolean).join(" ");
  return (
    <li className={cls} id={`turn-${turn.id}`} data-id={turn.id} onClick={turn.audio ? () => ctl.playTurn(turn) : undefined}>
      {who ? <span className={`who ${turn.speaker}`}>{who}</span> : <span className="who time">{fmtClock(turn.start_s)}</span>}
      <div className="said-wrap">
        <p className="said" title={turn.shown && turn.shown !== turn.text ? `Nguyên văn: ${turn.text}` : undefined}>
          <Highlighted text={text} quotes={quotes} />
          {turn.low && <span className="flag-low">nghe lại</span>}
        </p>
        {captured.length > 0 && (
          <div className="captured" aria-label="Đã ghi vào phiếu">
            {captured.map((c) => {
              const target = ctl.mode === "done" ? ctl.outpatientReviewTarget(c.key) : null;
              const action = target ? (target in ctl.cellValues ? "edit" : ctl.cellReviews.get(target))
                : ctl.decisions.get(c.key)?.action;
              return <button
                key={c.key}
                type="button"
                className={`cap ${ctl.selected === (target ? `outpatient:${target}` : c.key) ? "on" : ""} ${action ?? ""}`}
                title={c.label}
                onClick={(e) => {
                  e.stopPropagation();
                  ctl.reveal(c.key);
                }}
              >
                {c.label.split(" (")[0]}
              </button>;
            })}
          </div>
        )}
      </div>
    </li>
  );
}

export function Conversation() {
  const ctl = useVisit();
  const scroller = useRef<HTMLDivElement>(null);
  const stick = useRef(true); // follow new turns while the doctor is at the bottom
  const selected = ctl.selected;
  const evidence = ctl.evidenceFor(selected);
  const firstSource = evidence[0]?.segment_id;
  const spoken = ctl.turns.filter((t) => !t.pending).length;
  const byTurn = useMemo(() => entriesByTurn(ctl.fields), [ctl.fields]);

  useLayoutEffect(() => {
    const el = scroller.current;
    if (el && stick.current) el.scrollTop = el.scrollHeight;
  }, [ctl.turns, byTurn]);

  useLayoutEffect(() => {
    if (!firstSource) return;
    scroller.current?.querySelector(`[data-id="${CSS.escape(firstSource)}"]`)?.scrollIntoView({ block: "nearest" });
  }, [firstSource]);

  const idle = ctl.turns.length === 0 && ctl.mode === "idle";
  return (
    <>
      <div className="talk-head">
        <h2 id="talk-title">{idle && !ctl.patient ? "Chọn bệnh nhân" : "Cuộc trò chuyện"}</h2>
        {spoken > 0 && <span className="muted">{spoken} lượt nói</span>}
      </div>
      <div
        className={`turns-scroll ${idle ? "is-idle" : ""}`}
        ref={scroller}
        onScroll={(e) => {
          const el = e.currentTarget;
          stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
        }}
      >
        {idle ? (
          ctl.patient ? <StartCard /> : <PatientPicker />
        ) : (
          <ol className="turns">
            {ctl.turns.map((t) => (
              <TurnRow
                key={t.id}
                turn={t}
                quotes={evidence.filter((e) => e.segment_id === t.id).map((e) => e.quote)}
                captured={(byTurn.get(t.id) ?? []).map((key) => ({ key, label: ctl.fieldLabel(ctl.fields.get(key)!.f.name) }))}
              />
            ))}
          </ol>
        )}
      </div>
    </>
  );
}
