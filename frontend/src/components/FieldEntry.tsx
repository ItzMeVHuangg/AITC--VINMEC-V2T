import { useEffect, useRef, useState } from "react";
import { useVisit } from "../App";
import { FIELD_WARN, STATUS_VI, valueText } from "../lib/format";
import type { Action, Entry, FieldSpec, Status, Value } from "../types";

const ICONS: Record<Action, string> = {
  accept: "M4 12.5l5 5L20 6.5",
  edit: "M4 20h4L19 9l-4-4L4 16v4zM13.5 6.5l4 4",
  reject: "M6 6l12 12M18 6L6 18",
};
const ACTION_VI: Record<Action, string> = { accept: "Xác nhận", edit: "Sửa", reject: "Bỏ" };
const BOXES: [Status, string][] = [
  ["positive", "Có"],
  ["negative", "Không"],
  ["not_assessed", "Chưa khám"],
];

const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Text written character by character on mount (the entry remounts whenever its value changes). */
function Ink({ text, className = "" }: { text: string; className?: string }) {
  const [n, setN] = useState(() => (reduced() ? text.length : 0));
  useEffect(() => {
    if (n >= text.length) return;
    const step = Math.max(1, Math.ceil(text.length / 45)); // long values finish in < 1 s
    const id = window.setTimeout(() => setN((x) => Math.min(text.length, x + step)), 18);
    return () => window.clearTimeout(id);
  }, [n, text]);
  return (
    <span className={`val ${className} ${n < text.length ? "typing" : ""}`} aria-label={text}>
      {text.slice(0, n)}
    </span>
  );
}

function Boxes({ status }: { status: Status | null }) {
  return (
    <span className="boxes">
      {BOXES.map(([s, label]) => (
        <span key={s} className={`box ${status === s ? `on ${s}` : ""}`}>
          <i>
            {status === s && (
              <svg className="tick" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M5 13l4 4 10-11" />
              </svg>
            )}
          </i>
          {label}
        </span>
      ))}
    </span>
  );
}

export function BlankEntry({ spec }: { spec: FieldSpec }) {
  return (
    <div className="entry blank">
      {spec.kind === "finding" ? <Boxes status={null} /> : <div className="writing" aria-label="Chưa ghi" />}
    </div>
  );
}

export function FieldEntry({ entryKey, entry, spec }: { entryKey: string; entry: Entry; spec: FieldSpec }) {
  const ctl = useVisit();
  const reviewable = ctl.mode === "done";
  const node = useRef<HTMLDivElement>(null);
  const d = ctl.decisions.get(entryKey);
  const editing = Boolean(d?.editing);
  const shown = d?.action === "edit" && !editing ? { status: d.status ?? entry.f.status, value: d.value ?? null } : { status: entry.f.status, value: entry.f.value };
  const warnings = [
    ...new Set((ctl.result?.warnings ?? []).filter((w) => w.field === entry.f.name && FIELD_WARN[w.code]).map((w) => FIELD_WARN[w.code])),
  ];
  const value = valueText(shown.value);
  const cls = ["entry", "filled", "fresh", d && !editing ? d.action : "", ctl.selected === entryKey ? "sel" : ""].join(" ");

  return (
    <div
      ref={node}
      className={cls}
      data-key={entryKey}
      tabIndex={0}
      role="button"
      aria-label={`${spec.label_vi}: ${STATUS_VI[shown.status]} ${value}.${reviewable ? " Phím A xác nhận, S sửa, X bỏ, N mục tiếp theo." : ""}`}
      onClick={(e) => {
        if (!(e.target as HTMLElement).closest("button, input, select")) ctl.select(entryKey);
      }}
      onKeyDown={(e) => {
        if (e.target !== e.currentTarget || e.ctrlKey || e.metaKey || e.altKey) return; // not while typing in the editor
        const k = e.key.toLowerCase();
        if (k === "enter" || k === " ") ctl.select(entryKey);
        else if (!reviewable) return;
        else if (k === "a" || k === "x") {
          const action = k === "a" ? "accept" : "reject";
          if (d?.action !== action) ctl.decide(entryKey, action);
          ctl.revealNext(entryKey); // review keeps moving: decide, then the next undecided entry
        } else if (k === "s") ctl.decide(entryKey, "edit");
        else if (k === "n") ctl.revealNext(entryKey);
        else return;
        e.preventDefault();
      }}
    >
      <div className="writing">
        {d?.action === "accept" && (
          <svg className="seal" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M5 12.5l4.5 4.5L19 7" />
          </svg>
        )}
        {spec.kind === "finding" ? (
          <>
            <Boxes status={shown.status} />
            {value && <Ink className="note" text={value} />}
          </>
        ) : shown.status === "not_assessed" ? (
          <span className="val na-text">Chưa khám</span>
        ) : (
          <Ink className={spec.kind === "number" ? "num" : ""} text={value} />
        )}
        {warnings.map((w) => (
          <span key={w} className="tag warn">
            {w}
          </span>
        ))}
        {d?.action === "edit" && !editing && <span className="tag">BS sửa</span>}
        {ctl.reopened.has(entryKey) && !d && <span className="tag updated">vừa cập nhật theo lời nói</span>}
      </div>
      {reviewable && (editing ? <Editor entryKey={entryKey} entry={entry} spec={spec} /> : <Actions entryKey={entryKey} />)}
    </div>
  );
}

export function ReviewActions({ selected, onAction, disabled = false }: {
  selected?: Action; onAction: (action: Action) => void; disabled?: boolean;
}) {
  return <div className="acts" role="group" aria-label="Duyệt nội dung">
    {(Object.keys(ICONS) as Action[]).map((action) => <button key={action} type="button"
      className={`act ${action}`} title={ACTION_VI[action]} aria-label={ACTION_VI[action]}
      aria-pressed={selected === action} disabled={disabled} onClick={(e) => { e.stopPropagation(); onAction(action); }}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[action]} /></svg>
    </button>)}
  </div>;
}

function Actions({ entryKey }: { entryKey: string }) {
  const ctl = useVisit();
  const d = ctl.decisions.get(entryKey);
  return <ReviewActions selected={d?.action} onAction={(action) => ctl.decide(entryKey, action)} />;
}

function Editor({ entryKey, entry, spec }: { entryKey: string; entry: Entry; spec: FieldSpec }) {
  const ctl = useVisit();
  const d = ctl.decisions.get(entryKey);
  const [status, setStatus] = useState<Status>(d?.status ?? entry.f.status);
  const [text, setText] = useState(valueText(d?.value ?? entry.f.value));
  const [err, setErr] = useState("");
  const options: Status[] = spec.kind === "finding" ? ["positive", "negative", "not_assessed"] : ["present", "not_assessed"];
  const noValue = status === "not_assessed" || (spec.kind === "finding" && status === "negative");
  const input = useRef<HTMLInputElement>(null);
  const select = useRef<HTMLSelectElement>(null);

  useEffect(() => {
    (noValue ? select.current : input.current)?.focus(); // once, when the editor opens
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const save = () => {
    let v: Value = noValue ? null : text.trim() || null;
    if (status === "present" && v === null) return setErr("Nhập giá trị.");
    if (spec.kind === "number" && v !== null) {
      const n = Number(String(v).replace(",", "."));
      const { min_value: lo, max_value: hi } = spec;
      if (!Number.isFinite(n) || (lo !== null && n < lo) || (hi !== null && n > hi)) return setErr(`Nhập số từ ${lo} đến ${hi}.`);
      v = n;
    }
    ctl.saveEdit(entryKey, status, v);
  };

  return (
    <div className="editor" onClick={(e) => e.stopPropagation()}>
      <select ref={select} aria-label="Trạng thái" value={status} onChange={(e) => setStatus(e.target.value as Status)}>
        {options.map((s) => (
          <option key={s} value={s}>
            {STATUS_VI[s]}
          </option>
        ))}
      </select>
      <input
        ref={input}
        value={noValue ? "" : text}
        disabled={noValue}
        placeholder={spec.kind === "number" && spec.min_value !== null ? `${spec.min_value}–${spec.max_value}` : "Giá trị"}
        inputMode={spec.kind === "number" ? "decimal" : undefined}
        aria-label={`Giá trị ${spec.label_vi}`}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") save();
          if (e.key === "Escape") ctl.cancelEdit(entryKey);
        }}
      />
      <button type="button" className="btn btn-primary" onClick={save}>
        Lưu
      </button>
      <button type="button" className="btn btn-quiet" onClick={() => ctl.cancelEdit(entryKey)}>
        Hủy
      </button>
      {err && (
        <span className="err" role="alert">
          {err}
        </span>
      )}
    </div>
  );
}
