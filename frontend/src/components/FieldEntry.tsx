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

/** Có / Không / Chưa khám. With `onPick` (review) each box is a button the clinician ticks. */
function Boxes({ status, onPick }: { status: Status | null; onPick?: (status: Status) => void }) {
  return (
    <span className="boxes">
      {BOXES.map(([s, label]) => {
        const inner = <>
          <i>
            {status === s && (
              <svg className="tick" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M5 13l4 4 10-11" />
              </svg>
            )}
          </i>
          {label}
        </>;
        return onPick
          ? <button key={s} type="button" className={`box ${status === s ? `on ${s}` : ""}`} aria-pressed={status === s}
            onClick={(e) => { e.stopPropagation(); onPick(s); }}>{inner}</button>
          : <span key={s} className={`box ${status === s ? `on ${s}` : ""}`}>{inner}</span>;
      })}
    </span>
  );
}

export type InlineKind = "text" | "number" | "pressure" | "date" | "datetime-local";

/**
 * A printed field the clinician can type in at any time. It shows `value` (draft or entered) and calls `onCommit`
 * with the trimmed text when the clinician leaves the field or presses Enter; `validate` returns an error message.
 */
export function InlineText({ id, value, kind, label, placeholder, tone, validate, onCommit }: {
  id?: string; value: string; kind: InlineKind; label: string; placeholder?: string; tone?: "draft" | "ok";
  validate?: (text: string) => string; onCommit: (text: string) => void;
}) {
  const [text, setText] = useState(value);
  const [focused, setFocused] = useState(false);
  const [error, setError] = useState("");
  // a new draft is written in, character by character (the clinician can click in at any time to take over)
  const [typed, setTyped] = useState<number | null>(() => tone === "draft" && value && !reduced() ? 0 : null);
  useEffect(() => {
    if (focused) return; // follow new drafts and decisions, never while the clinician is typing
    setText(value);
    if (tone === "draft" && value && !reduced()) setTyped(0);
  }, [value, focused]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (typed === null) return;
    if (typed >= text.length) return setTyped(null);
    const step = Math.max(1, Math.ceil(text.length / 45)); // long values finish in < 1 s
    const id = window.setTimeout(() => setTyped(typed + step), 18);
    return () => window.clearTimeout(id);
  }, [typed, text]);
  const commit = () => {
    const t = text.trim();
    if (t === value.trim()) return setError("");
    const problem = t ? validate?.(t) ?? "" : "";
    setError(problem);
    if (!problem) onCommit(t);
  };
  const common = {
    id, "aria-label": label, placeholder, value: typed === null ? text : text.slice(0, typed), maxLength: 4000,
    className: `inline-input ${tone ?? ""} ${error ? "invalid" : ""} ${typed !== null ? "typing" : ""}`,
    onFocus: () => { setTyped(null); setFocused(true); },
    onBlur: () => { setFocused(false); commit(); },
    onClick: (e: { stopPropagation: () => void }) => e.stopPropagation(),
  };
  return <span className="inline-field">
    {kind === "text"
      ? <textarea {...common} rows={1} onChange={(e) => setText(e.target.value)} />
      : <input {...common} type={kind === "date" || kind === "datetime-local" ? kind : "text"}
        inputMode={kind === "number" ? "decimal" : undefined} onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} />}
    {error && <span className="err" role="alert">{error}</span>}
  </span>;
}

/** Number text → number, or an error message (Vietnamese decimal comma accepted). */
export function parseNumber(text: string, lo: number | null, hi: number | null): number | string {
  const n = Number(text.replace(",", "."));
  if (!/^-?\d+([.,]\d+)?$/.test(text) || !Number.isFinite(n)) return "Nhập một số.";
  if ((lo !== null && n < lo) || (hi !== null && n > hi)) return `Nhập số từ ${lo ?? "…"} đến ${hi ?? "…"}.`;
  return n;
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
  // "fresh" = just written: the highlighter wash plays while the visit is live, not when the review sheet opens
  const cls = ["entry", "filled", reviewable ? "" : "fresh", d && !editing ? d.action : "", ctl.selected === entryKey ? "sel" : ""].join(" ");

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
        } else if (k === "s") node.current?.querySelector<HTMLElement>("textarea, input, button.box")?.focus();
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
        {reviewable ? <ReviewValue entryKey={entryKey} entry={entry} spec={spec} shown={shown} /> : spec.kind === "finding" ? (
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
      {reviewable && <Actions entryKey={entryKey} />}
    </div>
  );
}

export function ReviewActions({ selected, onAction, disabled = false, actions = ["accept", "edit", "reject"] }: {
  selected?: Action; onAction: (action: Action) => void; disabled?: boolean; actions?: Action[];
}) {
  return <div className="acts" role="group" aria-label="Duyệt nội dung">
    {actions.map((action) => <button key={action} type="button"
      className={`act ${action}`} title={ACTION_VI[action]} aria-label={ACTION_VI[action]}
      aria-pressed={selected === action} disabled={disabled} onClick={(e) => { e.stopPropagation(); onAction(action); }}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[action]} /></svg>
    </button>)}
  </div>;
}

function Actions({ entryKey }: { entryKey: string }) {
  const ctl = useVisit();
  const d = ctl.decisions.get(entryKey);
  return <ReviewActions selected={d?.action === "edit" ? undefined : d?.action} actions={["accept", "reject"]}
    onAction={(action) => ctl.decide(entryKey, action)} />;
}

/**
 * The value of a specialty entry during review, editable in place: tick a box (findings) or type over the text.
 * Ticking or typing the drafted value back confirms the draft; anything else is a clinician edit; clearing rejects.
 */
function ReviewValue({ entryKey, entry, spec, shown }: {
  entryKey: string; entry: Entry; spec: FieldSpec; shown: { status: Status; value: Value };
}) {
  const ctl = useVisit();
  const d = ctl.decisions.get(entryKey);
  const tone = d?.action === "accept" || d?.action === "edit" ? "ok" : "draft";
  const set = (status: Status, value: Value) => {
    if (status === entry.f.status && value === entry.f.value) ctl.decide(entryKey, "accept");
    else ctl.saveEdit(entryKey, status, value);
  };
  if (spec.kind === "finding") return <>
    <Boxes status={d?.action === "reject" ? null : shown.status} onPick={(status) =>
      set(status, status === "positive" ? shown.value : null)} />
    {shown.status === "positive" && <InlineText value={valueText(shown.value)} kind="text" tone={tone}
      label={`Ghi chú ${spec.label_vi}`} placeholder="Ghi chú" onCommit={(t) => set("positive", t || null)} />}
  </>;
  return <InlineText value={d?.action === "reject" || shown.status === "not_assessed" ? "" : valueText(shown.value)}
    kind={spec.kind === "number" ? "number" : "text"} tone={tone} label={spec.label_vi}
    placeholder={shown.status === "not_assessed" ? "Chưa khám" : d?.action === "reject" ? "Đã bỏ" : undefined}
    validate={spec.kind === "number" ? (t) => {
      const n = parseNumber(t, spec.min_value, spec.max_value);
      return typeof n === "string" ? n : "";
    } : undefined}
    onCommit={(t) => {
      if (!t) return d?.action !== "reject" && ctl.decide(entryKey, "reject");
      const value = spec.kind === "number" ? parseNumber(t, spec.min_value, spec.max_value) as number : t;
      set("present", value);
    }} />;
}

/**
 * Printed tick boxes for a choice (one box) or multi-choice (several boxes) field. With `onPick` each box is a button
 * the clinician ticks directly; without it the boxes only show the value (live sheet, drafts).
 */
export function ChoiceBoxes({ options, value, tone, onPick, disabled, label }: {
  options: readonly string[];
  value: string | string[] | undefined;
  tone?: "draft" | "ok";
  onPick?: (option: string) => void;
  disabled?: boolean;
  label: string;
}) {
  const ticked = new Set(value === undefined ? [] : Array.isArray(value) ? value : [value]);
  return (
    <span className={`boxes choice ${tone ?? ""}`} role="group" aria-label={label}>
      {options.map((option) => {
        const on = ticked.has(option);
        const inner = <>
          <i>
            {on && (
              <svg className="tick" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M5 13l4 4 10-11" />
              </svg>
            )}
          </i>
          {option}
        </>;
        return onPick
          ? <button key={option} type="button" className={`box ${on ? "on" : ""}`} aria-pressed={on} disabled={disabled}
            onClick={() => onPick(option)}>{inner}</button>
          : <span key={option} className={`box ${on ? "on" : ""}`}>{inner}</span>;
      })}
    </span>
  );
}
