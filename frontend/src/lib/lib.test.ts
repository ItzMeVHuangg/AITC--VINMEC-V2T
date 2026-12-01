import { describe, expect, it, vi } from "vitest";
import { api } from "../api";
import type { Decision, FieldDraft, OutpatientSlot } from "../types";
import { carryDecisions, diffFields, entriesByTurn, keyFields, nextUndecided, reviewPayload } from "./fields";
import { ageOn, ageText, fmtClock, plain, valueText } from "./format";
import { parseConversation } from "./paste";
import { insertPhrase, loadPhrases, withPhrase, withoutPhrase } from "./phrases";
import { formOf, formSections } from "./sections";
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

  expect(ctl.reviewSections.map(({ fields }) => fields.map(({ name, details }) => [name, ...details].join("+")))).toEqual([
    ["working_diagnosis", "allergy_status+allergies", "completed_investigations+mri_report_text"],
    ["pain_vas", "allergy_status+allergies"],
  ]);
  expect(ctl.reviewQueue.map(({ key }) => key)).toEqual([
    "outpatient:working_diagnosis", "outpatient:allergy_status", "outpatient:completed_investigations",
    "mri_report_text#2", "outpatient:pain_vas",
  ]);
  ctl.setActiveForm("assessment");
  ctl.reveal("mri_report_text#1");
  expect(ctl.selected).toBe("outpatient:completed_investigations");
  expect(ctl.activeForm).toBe("examination"); // each form is its own page: reveal opens the form that shows the field
  ctl.reveal("outpatient:pain_vas");
  expect(ctl.activeForm).toBe("assessment");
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

describe("formSections", () => {
  const slot = (name: string): OutpatientSlot => ({ name, label: name, kind: "text", options: [], when: null, manual: false });
  const spec = (name: string, group: string) => ({ name, group, kind: "text" as const, label_vi: name,
    min_value: null, max_value: null, multiple: false });

  it("has rows for the outpatient fields only and attaches specialty fields to the field they detail", () => {
    const sections = formSections({ version: "t", medication_columns: {}, forms: [
      { id: "examination", label: "Phiếu khám ngoại trú", groups: [
        { label: "Hỏi bệnh", fields: [slot("illness_course"), slot("allergy_status")] },
        { label: "Khám bệnh", fields: [slot("specialty_exam"), slot("working_diagnosis")] },
      ] },
      { id: "assessment", label: "Đánh giá ban đầu", groups: [{ label: "Dị ứng", fields: [slot("allergy_status")] }] },
      { id: "care_plan", label: "Kế hoạch", groups: [{ label: "Mục tiêu", fields: [slot("treatment_goals")] }] },
    ] }, {
      numbness: spec("numbness", "symptoms"), fever: spec("fever", "red_flags"), reflexes: spec("reflexes", "neuro_exam"),
      allergies: spec("allergies", "history"), working_diagnosis: spec("working_diagnosis", "assessment"),
      egfr: spec("egfr", "medication_safety"),
    });
    expect(sections.map(({ form, label }) => [form, label])).toEqual([
      ["examination", "Hỏi bệnh"], ["examination", "Khám bệnh"], ["assessment", "Dị ứng"], ["care_plan", "Mục tiêu"],
    ]);
    expect(sections[0].fields.map(({ name, details }) => [name, details])).toEqual([
      ["illness_course", ["numbness"]], ["allergy_status", ["allergies"]],
    ]);
    // egfr's anchor (completed_investigations) is not on these forms → falls back to the specialty examination
    expect(sections[1].fields.map(({ name, details }) => [name, details])).toEqual([
      ["specialty_exam", ["fever", "reflexes", "egfr"]], ["working_diagnosis", []],
    ]);
    expect([formOf(sections, "reflexes"), formOf(sections, "treatment_goals"), formOf(sections, "unknown")])
      .toEqual(["examination", "care_plan", null]);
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

describe("patient", () => {
  it("computes age at the visit and searches names without accents", () => {
    const visit = new Date(2026, 11, 1);
    expect(ageOn("1981-03-14", visit)).toBe(45);
    expect(ageOn("1981-12-02", visit)).toBe(44);
    expect(ageText("2025-10-15", visit)).toBe("13 tháng");
    expect(plain("Trần Đức Quân")).toBe("tran duc quan");
  });

  it("starts a visit only for a chosen patient and sends the patient with the review", async () => {
    const ctl = new VisitController();
    ctl.patients = [{ patient_id: "MOCK_BN-0001", patient_name: "Trần Minh Khoa", birth_date: "1981-03-14", sex: "Nam",
      address: "", payer_type: "BHYT", insurance_number: "MOCK-BHYT-0001" }];
    ctl.runPaste("BS: Đau ở đâu?");
    expect(ctl.mode).toBe("idle");
    expect(ctl.notices[0]).toContain("Chọn bệnh nhân");
    ctl.selectPatient("MOCK_BN-0001");
    expect(ctl.caseId).toBe("MOCK_BN-0001");
    ctl.mode = "done";
    ctl.startedAt = new Date(2026, 11, 1, 9, 5).getTime();
    ctl.result = { case_id: "MOCK_BN-0001", dictation_id: "d", asr_model: "t", warnings: [],
      transcript: { dictation_id: "d", asr_model: "t", segments: [] }, draft: { case_id: "MOCK_BN-0001", dictation_id: "d", fields: [] } };
    const suggestions = vi.spyOn(api, "suggestions").mockResolvedValue({ revision: "r", run_id: "r", sections: [] });
    try {
      ctl.cellValues = { chief_complaint: "Đau lưng" };
      await ctl.generatePlan();
      expect(suggestions.mock.calls[0][0]).toMatchObject({ patient_id: "MOCK_BN-0001", visit_time: "2026-12-01T09:05" });
    } finally {
      suggestions.mockRestore();
    }
    ctl.selectPatient(null);
    expect(ctl.patient?.patient_id).toBe("MOCK_BN-0001"); // cannot change patient once the visit has started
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

describe("personalization", () => {
  const doctor = { doctor_id: "MOCK_BS-01", name: "Nguyễn Văn An", title: "BS", specialty: "Ngoại thần kinh", clinic: "PK 3",
    phrases: { follow_up: ["Tái khám sau 2 tuần."] } };

  it("keeps each doctor's phrase book, seeded from the directory", () => {
    const store = new Map<string, string>();
    const fake = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    expect(loadPhrases(doctor, fake)).toEqual({ follow_up: ["Tái khám sau 2 tuần."] });
    let book = withPhrase(loadPhrases(doctor, fake), "follow_up", "  Hạn chế mang vác nặng. ");
    book = withPhrase(book, "follow_up", "Tái khám sau 2 tuần.");
    expect(book.follow_up).toEqual(["Tái khám sau 2 tuần.", "Hạn chế mang vác nặng."]);
    expect(withoutPhrase(book, "follow_up", "Tái khám sau 2 tuần.").follow_up).toEqual(["Hạn chế mang vác nặng."]);
    fake.setItem("v2t.phrases.MOCK_BS-01", "not json");
    expect(loadPhrases(doctor, fake).follow_up).toHaveLength(1);
    expect(insertPhrase("", "A.")).toBe("A.");
    expect(insertPhrase("B.", "A.")).toBe("B.\nA.");
    expect(insertPhrase("B.\nA.", "A.")).toBe("B.\nA.");
  });

  it("carries previous-visit fields by name, hides pregnancy for a male patient and sends the doctor", async () => {
    const ctl = new VisitController();
    ctl.doctors = [doctor];
    ctl.selectDoctor("MOCK_BS-01");
    expect(ctl.verifiedBy).toBe("Nguyễn Văn An");
    ctl.patients = [{ patient_id: "MOCK_BN-0001", patient_name: "Trần Minh Khoa", birth_date: "1981-03-14", sex: "Nam",
      address: "", payer_type: "BHYT", insurance_number: null,
      last_visit: { visit_date: "2026-10-12", diagnosis: "Đau thắt lưng", medical_history: "Tăng huyết áp", allergy_status: "Không" } }];
    ctl.selectPatient("MOCK_BN-0001");
    const slot = (name: string): OutpatientSlot => ({ name, label: name, kind: "choice", options: ["Không", "Có", "Không áp dụng"], when: null, manual: false });
    expect(ctl.isRelevant(slot("pregnancy"))).toBe(false);
    ctl.mode = "done";
    ctl.result = { case_id: "MOCK_BN-0001", dictation_id: "d", asr_model: "t", warnings: [],
      transcript: { dictation_id: "d", asr_model: "t", segments: [] }, draft: { case_id: "MOCK_BN-0001", dictation_id: "d", fields: [] } };
    ctl.carryAll();
    expect([...ctl.carried].sort()).toEqual(["allergy_status", "medical_history"]);
    ctl.reviewCell("medical_history", "clear", "Tăng huyết áp, đái tháo đường"); // typing over makes it the clinician's
    const suggestions = vi.spyOn(api, "suggestions").mockResolvedValue({ revision: "r", run_id: "r", sections: [] });
    try {
      await ctl.generatePlan();
      expect(suggestions.mock.calls[0][0]).toMatchObject({ doctor_id: "MOCK_BS-01", carried: ["allergy_status"],
        values: { medical_history: "Tăng huyết áp, đái tháo đường" } });
    } finally {
      suggestions.mockRestore();
    }
  });
});
