# Combined outpatient workflow

## Documentation and review

VM21 hosts the visit. The examining doctor is selected in the top bar and remembered on the workstation (ADR 13). The clinician first chooses the patient from the patient directory (ADR 12); the record header shows the administrative data read-only, and the record takes it from the directory with `source_type: patient_registry`, age derived from the birth date. The live sheet and the review sheet show only the three outpatient forms (ADR 11), each on its own page selected by a tab: **Phiếu khám ngoại trú** (Lý do vào viện, Hỏi bệnh, Khám bệnh; Hành chính comes from the directory), **Đánh giá ban đầu người bệnh ngoại trú thông thường** (Đánh giá chung, Dấu hiệu sinh tồn, Dị ứng, Đau, Có thai và cho con bú, Sàng lọc ban đầu bệnh dịch truyền nhiễm) and **Kế hoạch điều trị và chăm sóc** (Kế hoạch điều trị và chăm sóc, Mục tiêu, Kết quả, Người xây dựng). Each form has one row per field in that list. The 53-field specialty catalog still powers the live draft, but its fields have no rows: a specialty finding the conversation records is written and reviewed inside the outpatient field it details, for example a red flag inside Khám chuyên khoa and MRI inside Các xét nghiệm, thăm dò chính. Unmentioned specialty fields are not shown. Personalization (ADR 13): for a male patient pregnancy and breastfeeding are hidden and recorded as “Không áp dụng”; the screening note shows the rule for the patient's age; the header summarizes the previous visit and offers its medical history, allergies and medications, which enter the record as `prior_visit`; each text field has the doctor's phrase menu. Every field is an input the clinician can type or tick in at any time, during the visit and in review, with no separate edit mode. Drafts are pre-written in draft ink with confirm and discard icons. Typing or ticking records a clinician entry, clearing a field discards its draft, and entering the drafted value confirms it. Entries made during the visit carry over to review. Choice fields are tick boxes. A conditional field appears only once its condition is ticked. A new draft is written into its field character by character; clicking in shows it whole. Each draft has a small source icon beside its confirm and discard icons: the quote appears on hover and a click plays the turn. BMI shows the value derived from weight and height as a hint. Conversation chips use the form's field names. Moving to a field in the review queue or from the conversation opens its form. Outpatient-only fields are drafted from the whole conversation after the visit or entered by the clinician. Review controls use consistent confirm, edit and reject icons. Blank fields are visible by default, with an optional recorded-only view. Each populated field links to its transcript evidence. A shared field, such as allergies, appears on each form that lists it as one value reviewed once. MRI entries are grouped only when the same finding is supported by the same transcript passage. The unified review count and keyboard navigation include both specialty entries and outpatient candidates. Clinicians can review each field or explicitly select **Xác nhận tất cả** to accept pending, applicable drafts in one action. Prior decisions and clinician edits stay intact. The configured VM21 model can select complete statements for supplemental narrative fields, and read vital signs, blood pressure and tick fields (allergy and home-medication status, pain frequency, analgesics, the screening questions) from natural sentences; a number is kept only if it appears in the quoted sentence (ADR 14). Explicit field labels and clinician entries also work in rules-only mode. For multiple home medications in pasted text, use one `Thuốc tại nhà:` line per medication.

The outpatient catalog defines choice, multi-choice, dates, blood pressure and repeated medication rows (Tên thuốc, Liều/số ngày, Đường dùng, Ngày dùng gần nhất). Allergies are shared across the examination and assessment. The export can derive age at visit and BMI from reviewed values. When the clinician has not entered a screening result, the export derives it: through age six, question 1 or 2 *Có* is positive; over six, question 1 or 2 *Có* and at least two symptoms is positive, and both questions *Không* or fewer than two symptoms is negative. Incomplete answers derive nothing.

## Treatment

Once the record has approved data, **Tiến hành đề xuất** requests a plan and opens the **Kế hoạch điều trị và chăm sóc** tab, where the suggestions appear above the care plan fields. The tab shows how many suggestions are still pending and the panel shows review progress. Each suggestion is a card with its group, the field it fills, the text, ✓ / ✕ and a one-line source that expands to the rationale and excerpt. A confirmed suggestion is written into its form field, marked as coming from a suggestion. The service adapts VM20's eight plan sections, section-to-field mapping and reviewed-source filtering. It matches the reference conditions against the clinician-reviewed VM21 snapshot and selects up to four approved entries per section. A clinician edits each suggestion in place, confirms it with ✓ or discards it with ✕; ticking the same icon again returns it to undecided. The target field is named only when it differs from the group heading. Export rechecks both the record revision and the available suggestions. The plan audit retains proposed text, revised text, sources and reviewer decisions.

The sample **Khám và lập kế hoạch chăm sóc L4-L5** replays a synthetic encounter with vitals, pain, examination, an existing MRI and a clinician-stated working diagnosis. Confirm the VAS and initial diagnosis in the outpatient forms before selecting **Tạo gợi ý**. Confirm the existing MRI for the investigations proposal and the allergy, home-medication and medical-history entries for the medication proposal. These reviews unlock nine labeled **Mô phỏng** proposals across eight sections. They include a conditional ibuprofen example, baseline creatinine/eGFR if needed before NSAID use, a seven-day follow-up for this specific scenario, and emergency return precautions. The dose, duration and follow-up interval are example plan values for this fixture. The medication proposal requires clinician assessment before starting and produces no order. The recorded outcome, author, care level and confirmed appointment require clinician entries. The original follow-up-only demo remains available on the other synthetic cases.

The demo references [NICE NG59](https://www.nice.org.uk/guidance/ng59/chapter/recommendations), [NHS ibuprofen guidance](https://www.nhs.uk/medicines/ibuprofen-for-adults/), [NHS SPS NSAID monitoring](https://sps.nhs.uk/monitorings/nsaids-monitoring/), and [NHS sciatica guidance](https://www.nhs.uk/conditions/sciatica/). These are source references for the synthetic plan and are not registered as site-approved clinical protocols.

Demo proposals run only in synthetic-only mode with no configured registry, and the full plan is limited to the specific sample case. The reserved demo source cannot be activated by relabeling it as approved in a registry. With a configured registry the service uses deterministic matching against approved reference entries. Medication suggestions for clinical use remain unavailable pending the site's approved medication catalog and safety checks. Real patient data follows the on-premises path in [Privacy & governance](privacy_governance.md).

If the full sample is missing a matching reviewed diagnosis or pain finding, the plan panel displays one message naming the field and its form. After those reviews, any missing prerequisites for medication or investigations appear with the affected section. Generate the plan again after completing those reviews.

Set `V2T_TREATMENT_KB_PATH` to the local JSON file and restart the app. Each registry row has `document_id`, `chunk_id`, `version`, `title`, `excerpt`, `status`, `section`, `target`, `requirements`, `text` and `rationale`. A requirement has `field` and `equals`. A requirement has `equals` (whole value) or `includes` (a phrase within a spoken statement, carrying its own negation). All requirements must match verified values. Supported destinations are defined by `PLAN_TARGETS` in [the catalog](../src/v2t/contract/outpatient_catalog.py). Only `approved` and `published` entries are eligible. `V2T_TREATMENT_ENABLED=false` disables suggestions. Withdrawn sources and new versions take effect after a restart.

### Synthetic RAG

**Khám và lập kế hoạch chăm sóc L4-L5 (RAG)** replays the original L4-L5 transcript under
`MOCK_V2T_L4L5_RAG`. Numbered samples `MOCK_V2T_001` through `MOCK_V2T_020` also use RAG when a chat model is
configured. Confirm the initial diagnosis or chief complaint, plus any other relevant record fields,
then select **Tiến hành đề xuất**. VM21 searches for source passages by keyword.
Confirmed positive findings can supply search terms when a working diagnosis is still unavailable.
For recognized synthetic samples, the retriever also prioritizes the URLs mapped to that sample. When the draft
has relevant confirmed facts but lacks a working diagnosis, the sample topic can help form the search query.
The query terms do not become new findings in the record. VM21 sends selected passages
with selected confirmed facts to the configured OpenAI chat model. The model returns structured drafts for goals,
care methods, medication considerations, procedural indications, investigations, follow-up (two fields) and patient instructions.
Each returned item links to a retrieved passage and known facts. Procedural indications are written to the care plan's
`plan_methods` field (ADR 11), separately from procedures already performed. Target outcomes in the trace are keyed
`section:target` because two sections share that field.
The working diagnosis can also be carried verbatim from the confirmed record as a separate reviewable item.
It retains record provenance, is excluded from the eight model-target metrics and is skipped when a plan diagnosis
has already been confirmed.
The original sample keeps the deterministic plan path.

The grouped retriever reads all matching pages from Supabase and ranks the candidates by the needs of each
suggestion section before keeping up to three sources per section. It expands relevant lumbar phrases from the
reviewed record into Vietnamese and English terms, including cervical radiculopathy and myelopathy. Scoring considers
topic overlap, headings, categories and section-specific phrases. The three new groups require a signal for the relevant
type of evidence. Follow-up candidates require explicit follow-up or escalation wording. Other grouped suggestions
exclude procedure, imaging and diagnostic categories and medication headings. The shortlist deduplicates excerpts.
The model considers each eligible target and can use only passages selected for its section. The API checks that
each quoted excerpt exists in the passage the model received. Each target reports whether it has an accepted item,
lacks confirmed search data, lacks a retrieved source, was omitted by the model, failed validation or could not run.
The synthetic trace contains the extraction, confirmed facts, search terms, shortlist, exact model input and
output, and rejected item reasons. It is returned to the browser and is not written to application logs.

With both `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` unset, retrieval uses the bundled corpus in
`eval/knowledge/l4l5_rag.json`. To switch the clone to Supabase, set both variables in VM21 and restart.
The server reads the VM20-compatible `kb_staging_chunks` table through the Supabase Data API and uses its
`text_tsv` full-text column. The integration applies no approval-state filter. If configured Supabase is unavailable,
the plan displays a connection error. The clone requires `V2T_SYNTHETIC_ONLY=true`, provider `openai` and
`OPENAI_API_KEY`. Existing `OPENAI_LLM_MODEL` and `OPENAI_BASE_URL` settings select the model and API endpoint.

The **Kho tài liệu** page at `/knowledge` runs a comparison on a fixed L4-L5 extraction. The baseline shares
the historical shortlist for the original model sections. The three new sections use evidence filtering in both runs.
The grouped run ranks before limiting. Both use the same confirmed
fields, model and validators. The page shows source coverage by category, distinct documents, valid suggestions,
latency, target outcomes and model output. Compare the same reviewed facts and keep both JSON outputs.
Record the number of targets with selected passages and the number with technically valid suggestions. Have a reviewer
check which passages directly support the suggested content. A no-source test should leave the eight model targets empty.

The same page imports public HTTPS URLs into `kb_staging_documents` and `kb_staging_chunks`. It extracts HTML,
plain text or text PDFs, splits and deduplicates passages, embeds them with `text-embedding-3-small` at 1,024 dimensions,
and writes the source and embedding model with each passage. HTML sections retain their heading path and receive
a section-specific category when a heading matches. The selected category applies to headings without a match and
to PDF or plain text. Repeating an identical import reuses the existing version. An updated source or changed heading
metadata creates a new version. Text search can see the new passages after import. Embedding-based
retrieval stays outside the measured baseline. VM21 does not compare OpenAI vectors with existing hashing vectors.
For remote import set `V2T_KNOWLEDGE_IMPORT_TOKEN` on the backend and enter it on the knowledge page. Local loopback
usage can import from the same browser without a token.

### Candidate sources by synthetic case

Start with one or two of the L4–L5 sources below in a test project. Import one URL per line and group each batch by
its fallback category. Using **Run comparison** before and after import exposes the selected document and version.
These URLs were fetched and parsed through the VM21 importer on 2026-12-01 without writes or embeddings.

| Source URL | Main subjects | Fallback category | Extracted passages |
| --- | --- | --- | ---: |
| [NIAMS · Back pain: diagnosis, treatment and steps to take](https://www.niams.nih.gov/health-topics/back-pain/diagnosis-treatment-and-steps-to-take) | Management, physical function and education for lumbar cases 001, 011, 019 and the L4–L5 clone | `treatment_indications` | 15 |
| [NIAMS · Living with back pain](https://www.niams.nih.gov/community-outreach-initiative/understanding-muscle-health/living-with-back-pain) | Education and function for lumbar cases 001, 011, 019 and the L4–L5 clone | `treatment_indications` | 11 |
| [VA/DoD · Low back pain patient summary (PDF)](https://www.healthquality.va.gov/guidelines/Pain/lbp/VADoDLBPCPGPatientSummaryFinal508.pdf) | Self-management and discussion of care options for lumbar cases | `treatment_indications` | 5 |
| [VA/DoD · Low back pain clinician summary (PDF)](https://www.healthquality.va.gov/guidelines/Pain/lbp/VADoDLBPCPGProviderSummaryFinal508.pdf) | Reassessment, red flags and imaging context for lumbar cases and cases 002, 017, 020 | `diagnostic_criteria` | 22 |
| [NHS · Sciatica](https://www.nhs.uk/conditions/sciatica/) | Self-management, review triggers and patient instructions for lumbar cases | `rehabilitation_follow_up` | 16 |

NIAMS publishes [text reuse terms](https://www.niams.nih.gov/disclaimer). Confirm reuse terms and attribution for
each provider before ingesting its full text, including the [NHS website terms](https://www.nhs.uk/our-policies/terms-and-conditions/).
NICE distinguishes [UK and international licences](https://www.nice.org.uk/reusing-our-content/what-content-is-available-for-reuse-).
The direct importer received HTTP 403 from NICE NG59 and NHS inform Sciatica during the URL trial, so use them as
reading references unless the provider supplies an accessible copy VM21 has permission to process.
The following links are candidates for source review and test-case design. Vietnamese import candidates and their
intended test cases are listed in [the source manifest](../eval/knowledge/treatment_sources_vi.json).
The December 1 batch loaded 28 documents and 460 passages into the configured staging tables. One 108 Military
Central Hospital URL failed TLS certificate verification and was skipped.
Retrieval on all 20 numbered fixtures selected at least one mapped document for one of the three new sections.
Retrieval selected mapped sources in all three sections on 15 fixtures. This count measures source selection.

| Cases | Evidence to look for | Candidate sources |
| --- | --- | --- |
| L4–L5, 001, 011, 019 | Functional goals, self-management, review triggers | [NICE NG59](https://www.nice.org.uk/guidance/ng59/chapter/recommendations), [NHS sciatica](https://www.nhs.uk/conditions/sciatica/), [NHS inform sciatica](https://www.nhsinform.scot/illnesses-and-conditions/muscle-bone-and-joints/neck-and-back-problems-and-conditions/sciatica/) |
| 002, 017 | Cauda equina and neurological referral | [NICE NG127](https://www.nice.org.uk/guidance/ng127/chapter/Recommendations-for-adults-aged-over-16) |
| 003, 012 | Degenerative cervical myelopathy | [AO Spine and CSRS guideline](https://pmc.ncbi.nlm.nih.gov/articles/PMC5684840/) |
| 004, 015 | Stenosis, prior lumbar surgery and new symptoms | [NHS inform spinal stenosis](https://www.nhsinform.scot/illnesses-and-conditions/muscle-bone-and-joints/neck-and-back-problems-and-conditions/spinal-stenosis/), [ACR low back pain, variant 5](https://acsearch.acr.org/docs/69483/Narrative/), [NHS lumbar decompression recovery](https://www.nhs.uk/tests-and-treatments/lumbar-decompression-surgery/) |
| 005, 013 | Head injury assessment, including anticoagulant or antiplatelet use | [NICE NG232](https://www.nice.org.uk/guidance/ng232/chapter/Recommendations) |
| 006, 014 | Vertebral infection and discitis | [IDSA vertebral osteomyelitis](https://www.idsociety.org/practice-guideline/vertebral-osteomyelitis/), [ACR suspected spine infection](https://acsearch.acr.org/docs/3148734/Narrative/) |
| 007 | Back pain in pregnancy and escalation | [NHS back pain in pregnancy](https://www.nhs.uk/pregnancy/common-symptoms/back-pain/) |
| 008 | Thunderclap headache and diagnostic evaluation | [NICE NG228](https://www.nice.org.uk/guidance/ng228/chapter/Recommendations) |
| 009, 016 | Cervical radiculopathy assessment and referral | [NICE NG127](https://www.nice.org.uk/guidance/ng127/chapter/Recommendations-for-adults-aged-over-16), [ACR cervical pain or radiculopathy](https://acsearch.acr.org/docs/69426/Narrative/) |
| 010 | First suspected seizure and assessment | [NICE NG217](https://www.nice.org.uk/guidance/ng217/chapter/diagnosis-and-assessment-of-epilepsy), [NINDS epilepsy and seizures](https://www.ninds.nih.gov/health-information/disorders/epilepsy-and-seizures) |
| 018 | Suspected spinal metastases and cord compression | [NICE NG234](https://www.nice.org.uk/guidance/ng234/chapter/Recommendations) |
| 020 | Spine trauma and imaging context | [NICE NG41](https://www.nice.org.uk/guidance/ng41/chapter/recommendations), [ACR low back pain, variant 6](https://acsearch.acr.org/docs/69483/Narrative/) |

Export uses the exact generated run shown for review. Runs live in the app process (last 128 runs); after a
restart, eviction, or request on a different worker, regenerate the draft before exporting.

## API and compatibility

The original `/v2t/v1` contract serves the 53-field extraction draft. The outpatient panel uses `/v2t/v2/outpatient`.

- `GET /catalog` returns the version, screen groups, field types, conditions and the patient field labels.
- `GET /v2t/v2/patients` lists the registered patients with their previous visit (synthetic only, `V2T_PATIENTS_PATH`).
- `GET /v2t/v2/doctors` lists doctors with title, specialty, clinic and default phrases (`V2T_DOCTORS_PATH`).
- `POST /suggestions` and `POST /exports` also accept `doctor_id` and `carried` (field names only).
- `POST /suggestions` and `POST /exports` accept `patient_id` and `visit_time`; administrative fields cannot be submitted as values.
- `POST /drafts` accepts the specialty draft and normalized transcript. It returns summary statements and additional draft values.
- `POST /suggestions` also accepts clinician decisions and entries. It returns section results bound to a reviewed record revision.
- `POST /exports` accepts the same review and optional proposal decisions. The response adds `form.outpatient` with reviewed values, evidence, derived-value provenance and proposal decisions. Legacy `form.fields` may still carry undecided entries marked `unverified`.

The UI holds the active visit and review in memory. The JSON export contains the evidence and reviewer label. The label comes from the current prototype's clinician input.
