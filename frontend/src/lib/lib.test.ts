import { describe, expect, it, vi } from "vitest";
import { api } from "../api";
import type { Decision, FieldDraft, OutpatientSlot } from "../types";
import { carryDecisions, diffFields, entriesByTurn, keyFields, nextUndecided, reviewPayload } from "./fields";
import { fmtClock, valueText } from "./format";
import { parseConversation } from "./paste";
import { VisitController } from "./visit";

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
  it("walks undecided entries in form order and wraps around", () => {
    const queue = [{ key: "chief_complaint#1" }, { key: "outpatient:pain_vas", action: "accept" as const }, { key: "fever#1" }];
    expect(nextUndecided(queue, null)).toBe("chief_complaint#1");
    expect(nextUndecided(queue, "chief_complaint#1")).toBe("fever#1");
    expect(nextUndecided(queue, "fever#1")).toBe("chief_complaint#1");
  });

  it("returns null once all entries have decisions", () => {
    expect(nextUndecided([{ key: "fever#1", action: "accept" }], null)).toBeNull();
    expect(nextUndecided([{ key: "fever#1" }], null)).toBe("fever#1");
  });

  it("maps each quoted turn to the entries written from it", () => {
    const two = keyFields([
      { ...f("numbness", "positive"), evidence: [{ segment_id: "t2", quote: "tê" }, { segment_id: "t2", quote: "chân" }] },
      { ...f("fever", "negative"), evidence: [{ segment_id: "t1", quote: "sốt" }, { segment_id: "t2", quote: "không" }] },
    ]);
    expect(Object.fromEntries(entriesByTurn(two))).toEqual({ t2: ["numbness#1", "fever#1"], t1: ["fever#1"] });
  });
});

it("reviews shared fields once, keeps separate MRI findings, and sends equivalent decisions to both contracts", async () => {
  const ctl = new VisitController();
  ctl.mode = "done";
  ctl.verifiedBy = "Bác sĩ kiểm thử";
  const slot = (name: string): OutpatientSlot => ({ name, label: name, kind: "text", options: [], when: null, manual: false });
  ctl.outpatientCatalog = { version: "test", medication_columns: {}, forms: [
    { id: "examination", label: "Exam", groups: [{ label: "Exam", fields: [slot("working_diagnosis"),
      slot("allergy_status"), slot("completed_investigations")] }] },
    { id: "assessment", label: "Assessment", groups: [{ label: "Assessment", fields: [slot("pain_vas"), slot("allergy_status")] }] },
  ] };
  const fields = [f("pain_vas", "present", 6), f("mri_report_text", "present", "thoát vị L4-L5"),
    f("mri_report_text", "present", "hẹp ống sống L3-L4"), f("working_diagnosis", "present", "Diễn giải cũ"),
    f("allergies", "present", "Không")];
  const spec = (name: string, group: string) => ({ name, group, kind: "text" as const, label_vi: name,
    min_value: null, max_value: null, multiple: false });
  ctl.catalog = {
    pain_vas: spec("pain_vas", "symptoms"), working_diagnosis: spec("working_diagnosis", "assessment"),
    mri_report_text: spec("mri_report_text", "paraclinical"), allergies: spec("allergies", "history"),
  };
  ctl.fields = keyFields(fields);
  ctl.result = { case_id: "MOCK_TEST", dictation_id: "d", asr_model: "test", warnings: [],
    transcript: { dictation_id: "d", asr_model: "test", segments: [] },
    draft: { case_id: "MOCK_TEST", dictation_id: "d", fields } };
  const candidate = (name: string, value: string | number) => [name, { name, value, evidence: fields[0].evidence }] as const;
  ctl.outpatientDraft = { summary: [], spoken: [], candidates: Object.fromEntries([
    candidate("pain_vas", 6), candidate("working_diagnosis", "Chẩn đoán đã đọc"), candidate("allergy_status", "Không"),
    candidate("completed_investigations", "MRI có thoát vị L4-L5"),
  ]) };

  expect(ctl.reviewForms[1].groups[0].fields.map(({ name }) => name)).toEqual(["pain_vas"]);
  expect(ctl.reviewQueue.map(({ key }) => key)).toEqual([
    "outpatient:pain_vas", "outpatient:allergy_status", "mri_report_text#2",
    "outpatient:completed_investigations", "outpatient:working_diagnosis",
  ]);
  ctl.reveal("mri_report_text#1");
  expect(ctl.selected).toBe("outpatient:completed_investigations");
  ctl.reviewCell("completed_investigations", "accept");
  ctl.reviewCell("pain_vas", "accept");
  ctl.reviewCell("working_diagnosis", "accept");
  ctl.reviewCell("allergy_status", "accept");
  expect(ctl.reviewProgress).toMatchObject({ total: 5, accepted: 4, undecided: 1 });
  const suggestions = vi.spyOn(api, "suggestions").mockResolvedValue({ revision: "r", run_id: "r", sections: [] });
  try {
    await ctl.generatePlan();
    const payload = suggestions.mock.calls[0][0];
    expect(payload.accepted).toEqual(["completed_investigations", "pain_vas", "working_diagnosis", "allergy_status"]);
    expect(payload.review.decisions).toEqual([
      { index: 0, action: "accept" }, { index: 1, action: "accept" }, { index: 4, action: "accept" },
    ]);
  } finally {
    suggestions.mockRestore();
  }
  ctl.reviewCell("allergy_status", "reject");
  ctl.reviewCell("pain_vas", "clear", 5);
  ctl.reviewCell("completed_investigations", "clear");
  ctl.acceptAllDrafts();
  expect(ctl.cellReviews.get("allergy_status")).toBe("reject");
  expect(ctl.cellValues.pain_vas).toBe(5);
  expect(ctl.cellReviews.get("completed_investigations")).toBe("accept");
  expect(ctl.decisions.get("mri_report_text#2")).toEqual({ action: "accept" });
  expect(ctl.reviewProgress.undecided).toBe(0);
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
