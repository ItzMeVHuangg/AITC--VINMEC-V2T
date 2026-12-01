# 11. The three outpatient forms are the visit layout

- Date: 2026-12-01
- Status: Accepted

## Context

The visit view was organized around the seven groups of the 53-field specialty catalog (symptoms, neurological
examination, 22 red flags, paraclinical, …), with fields of the three outpatient forms inserted between them. The Owner
specified that a visit consists of three forms only: *Phiếu khám ngoại trú*, *Đánh giá ban đầu người bệnh ngoại trú
thông thường* and *Kế hoạch điều trị và chăm sóc*, each with a defined list of sections and fields.

The 53-field catalog is also the extraction target of the rule and LLM extractors, the 20 gold forms, the evaluation
harness and the `/v2t/v1` API.

## Decision

Owner, 2026-12-01:

1. **Display only.** The live sheet and the review sheet show the three forms in the Owner's order, **each form on
   its own page** selected by a tab (Owner follow-up, same day). Navigating to a field (review queue, conversation
   chip) opens the form that shows it. A field shared by two forms (allergies) appears on both pages as one value,
   reviewed once. Choice and multi-choice fields are printed tick boxes. **Every field is an input the clinician can
   type or tick in at any time**, during the visit and in review; there is no separate edit mode. A draft is
   pre-written in the input with confirm / discard; typing over it records a clinician entry, clearing it discards
   the draft, and typing the drafted value back confirms it. Specialty findings inside a field are edited the same way. The 53-field
   catalog stays as the extraction, evaluation and v1 contract. The sheets have one row per outpatient field and no
   rows for specialty fields (Owner follow-up, same day). A specialty field that the conversation records is shown
   and reviewed inside the outpatient field it details; unmentioned specialty fields are not shown
   (`frontend/src/lib/sections.ts`): symptoms → *Quá trình bệnh lý*; history and
   medication safety → *Tiền sử bệnh*; neurological examination and red flags → *Khám chuyên khoa*; paraclinical and
   eGFR → *Các xét nghiệm, thăm dò chính*; assessment → *Chẩn đoán ban đầu*; allergies → *Tiền sử dị ứng*; current
   medications → *Thuốc đang dùng tại nhà*. A field with the same name in both catalogs is shown as the outpatient field.
2. **Fields match the Owner's list.** *Hành chính* is not a form section: it comes from the patient directory
   (ADR 12). Removed: *Tiền sử gia đình*, *Tiền sử phẫu thuật*, ICD-10 at first diagnosis and
   discharge, *Bệnh kèm theo*, *Kế hoạch can thiệp* and the medication strength column. Home medication rows have
   four columns: name, dose/days, route, last-used date. *Có dùng thuốc tại nhà* is kept as the gate that separates
   "no medications" from "not asked" (invariant 2). Earlier labels stay as dictation aliases.
3. **Procedural indications** from treatment suggestions go to *Phương pháp điều trị và kế hoạch chăm sóc chính*.
   Because two suggestion sections now share that field, RAG target outcomes are keyed `section:target`.
4. **Infection screening, over six years:** positive when question 1 or 2 is *Có* **and** at least two symptoms are
   selected (*Ho và khó thở* counts as one). Negative when both questions are *Không* or fewer than two symptoms are
   selected. Incomplete answers derive nothing. A clinician entry always takes precedence.

## Alternatives considered

- Replace the 53-field catalog with the three forms as the extraction target: one source of truth, but rewrites the
  rules, prompt, 20 gold forms, evaluation and v1 API, and turns structured red flags into free text. Not chosen.
- Keep the extra fields and only reorder: no loss of data, but the forms would not match the Owner's specification.

## Consequences

- The specialty ICD-10 and previous-surgery fields are still extracted; when recorded they appear inside
  *Chẩn đoán ban đầu* and *Tiền sử bệnh*.
- The outpatient catalog version is `2026-12-01.3`. Exports with the old `planned_procedures`, `family_history` or
  medication `strength` fields are no longer produced.
- The over-six screening rule still needs confirmation of the questionnaire version by the infection-control team (OQ-09).
