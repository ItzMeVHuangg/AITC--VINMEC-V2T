import { describe, expect, it } from "vitest";
import type { Decision, FieldDraft } from "../types";
import { carryDecisions, diffFields, entriesByTurn, keyFields, nextUndecided, reviewPayload } from "./fields";
import { fmtClock, valueText } from "./format";
import { parseConversation } from "./paste";

const f = (name: string, status: FieldDraft["status"], value: FieldDraft["value"] = null): FieldDraft => ({
  name,
  status,
  value,
  evidence: [{ segment_id: "t1", quote: "x" }],
});

describe("keyFields / diffFields", () => {
  it("keys multiple entries of one field by position", () => {
    const keys = [...keyFields([f("mri_report_text", "present", "a"), f("fever", "negative"), f("mri_report_text", "present", "b")]).keys()];
    expect(keys).toEqual(["mri_report_text#1", "fever#1", "mri_report_text#2"]);
  });

  it("marks new and changed entries as fresh, never unchanged ones", () => {
    const prev = keyFields([f("fever", "negative"), f("pain_vas", "present", 6)]);
    const next = keyFields([f("fever", "positive"), f("pain_vas", "present", 6), f("numbness", "positive")]);
    const d = diffFields(prev, next);
    expect([...d.fresh].sort()).toEqual(["fever#1", "numbness#1"]);
    expect([...d.changed]).toEqual(["fever#1"]);
    expect(d.removed.size).toBe(0);
    expect(diffFields(next, keyFields([])).removed.size).toBe(3);
  });
});

describe("carryDecisions (invariant 1)", () => {
  const decisions = new Map<string, Decision>([
    ["fever#1", { action: "accept" }],
    ["pain_vas#1", { action: "accept" }],
    ["numbness#1", { action: "reject" }],
  ]);

  it("drops a decision when later speech changes the entry and reports it for review", () => {
    const prev = keyFields([f("fever", "negative"), f("pain_vas", "present", 6), f("numbness", "positive")]);
    const next = keyFields([f("fever", "positive"), f("pain_vas", "present", 6)]);
    const { kept, reopened } = carryDecisions(decisions, diffFields(prev, next), null);
    expect([...kept.keys()]).toEqual(["pain_vas#1"]);
    expect([...reopened]).toEqual(["fever#1"]);
  });

  it("never touches the entry the doctor is editing", () => {
    const prev = keyFields([f("fever", "negative")]);
    const next = keyFields([f("fever", "positive")]);
    const { kept } = carryDecisions(new Map([["fever#1", { action: "edit", editing: true } as Decision]]), diffFields(prev, next), "fever#1");
    expect(kept.has("fever#1")).toBe(true);
  });
});

describe("reviewPayload", () => {
  it("maps keys to current draft indexes and skips open editors", () => {
    const fields = keyFields([f("chief_complaint", "present", "đau lưng"), f("pain_vas", "present", 6), f("fever", "negative")]);
    const decisions = new Map<string, Decision>([
      ["fever#1", { action: "reject" }],
      ["pain_vas#1", { action: "edit", status: "present", value: 7 }],
      ["chief_complaint#1", { action: "edit", status: "present", value: "x", editing: true }],
      ["gone#1", { action: "accept" }],
    ]);
    expect(reviewPayload(decisions, fields)).toEqual([
      { index: 1, action: "edit", status: "present", value: 7 },
      { index: 2, action: "reject" },
    ]);
  });
});

describe("nextUndecided / entriesByTurn (review navigation)", () => {
  const fields = keyFields([f("chief_complaint", "present", "a"), f("pain_vas", "present", 6), f("fever", "negative")]);

  it("walks undecided entries in form order and wraps around", () => {
    const decisions = new Map<string, Decision>([["pain_vas#1", { action: "accept" }]]);
    expect(nextUndecided(fields, decisions, null)).toBe("chief_complaint#1");
    expect(nextUndecided(fields, decisions, "chief_complaint#1")).toBe("fever#1");
    expect(nextUndecided(fields, decisions, "fever#1")).toBe("chief_complaint#1");
  });

  it("counts an open editor as undecided and returns null when all are decided", () => {
    const all = new Map<string, Decision>([...fields.keys()].map((k) => [k, { action: "accept" } as Decision]));
    expect(nextUndecided(fields, all, null)).toBeNull();
    all.set("fever#1", { action: "edit", editing: true });
    expect(nextUndecided(fields, all, null)).toBe("fever#1");
  });

  it("maps each quoted turn to the entries written from it", () => {
    const two = keyFields([
      { ...f("numbness", "positive"), evidence: [{ segment_id: "t2", quote: "tê" }, { segment_id: "t2", quote: "chân" }] },
      { ...f("fever", "negative"), evidence: [{ segment_id: "t1", quote: "sốt" }, { segment_id: "t2", quote: "không" }] },
    ]);
    expect(Object.fromEntries(entriesByTurn(two))).toEqual({ t2: ["numbness#1", "fever#1"], t1: ["fever#1"] });
  });
});

describe("parseConversation", () => {
  it("reads speaker prefixes and splits unlabelled text into sentences", () => {
    expect(parseConversation("BS: Có sốt không?\nBN: Không sốt.\n# comment\nĐau lưng. VAS sáu.")).toEqual([
      { speaker: "doctor", text: "Có sốt không?" },
      { speaker: "patient", text: "Không sốt." },
      { speaker: "", text: "Đau lưng." },
      { speaker: "", text: "VAS sáu." },
    ]);
  });

  it("keeps an ellipsis inside one turn and ignores unknown prefixes", () => {
    expect(parseConversation("Người nhà: Ông bị... bị từ hôm qua.")).toEqual([{ speaker: "relative", text: "Ông bị... bị từ hôm qua." }]);
    expect(parseConversation("Ghi chú: VAS 6")[0]).toEqual({ speaker: "", text: "Ghi chú: VAS 6" });
  });
});

describe("format", () => {
  it("formats the clock and Vietnamese decimals only for numbers", () => {
    expect(fmtClock(510)).toBe("08:30");
    expect(valueText(6.5)).toBe("6,5");
    expect(valueText("L4-L5. Hẹp")).toBe("L4-L5. Hẹp");
    expect(valueText(null)).toBe("");
  });
});
