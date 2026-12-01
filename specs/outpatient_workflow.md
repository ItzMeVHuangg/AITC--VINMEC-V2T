# Combined outpatient workflow

## Documentation and review

VM21 hosts the visit. Its 53-field specialty catalog powers the live, read-only draft. After the visit, the same printed sheet layout groups the specialty and outpatient fields in a single scrollable form. Review controls use consistent confirm, edit and reject icons. Blank fields are visible by default, with an optional recorded-only view. Each populated field links to its transcript evidence. Shared fields, such as allergies and VAS, appear once. MRI entries are grouped only when the same finding is supported by the same transcript passage. The unified review count and keyboard navigation include both specialty entries and outpatient candidates. Clinicians can review each field or explicitly select **Xác nhận tất cả** to accept pending, applicable drafts in one action. Prior decisions and clinician edits stay intact. The configured VM21 model can select complete statements for supplemental narrative fields. Explicit field labels and clinician entries also work in rules-only mode. For multiple home medications in pasted text, use one `Thuốc tại nhà:` line per medication.

The outpatient catalog defines choice, multi-choice, dates, blood pressure and repeated medication rows. Allergies are shared across the examination and assessment. The export can derive age at visit and BMI from reviewed values. The supplied screening rule applies through age six. A clinician can enter the result for older patients while OQ-09 remains open.

## Treatment

Once the record has approved data, **Tiến hành đề xuất** requests a plan and displays the suggestion groups below the form. The service adapts VM20's eight plan sections, section-to-field mapping and reviewed-source filtering. It matches the reference conditions against the clinician-reviewed VM21 snapshot and selects up to four approved entries per section. A clinician can accept, edit or reject each suggestion. Export rechecks both the record revision and the available suggestions. The plan audit retains proposed text, revised text, sources and reviewer decisions.

The sample **Khám và lập kế hoạch chăm sóc L4-L5** replays a synthetic encounter with vitals, pain, examination, an existing MRI and a clinician-stated working diagnosis. Confirm the VAS and initial diagnosis in the outpatient forms before selecting **Tạo gợi ý**. Confirm the existing MRI for the investigations proposal and the allergy, home-medication and medical-history entries for the medication proposal. These reviews unlock nine labeled **Mô phỏng** proposals across eight sections. They include a conditional ibuprofen example, baseline creatinine/eGFR if needed before NSAID use, a seven-day follow-up for this specific scenario, and emergency return precautions. The dose, duration and follow-up interval are example plan values for this fixture. The medication proposal requires clinician assessment before starting and produces no order. The recorded outcome, author, care level and confirmed appointment require clinician entries. The original follow-up-only demo remains available on the other synthetic cases.

The demo references [NICE NG59](https://www.nice.org.uk/guidance/ng59/chapter/recommendations), [NHS ibuprofen guidance](https://www.nhs.uk/medicines/ibuprofen-for-adults/), [NHS SPS NSAID monitoring](https://sps.nhs.uk/monitorings/nsaids-monitoring/), and [NHS sciatica guidance](https://www.nhs.uk/conditions/sciatica/). These are source references for the synthetic plan and are not registered as site-approved clinical protocols.

Demo proposals run only in synthetic-only mode with no configured registry, and the full plan is limited to the specific sample case. The reserved demo source cannot be activated by relabeling it as approved in a registry. With a configured registry the service uses deterministic matching against approved reference entries. Medication suggestions for clinical use remain unavailable pending the site's approved medication catalog and safety checks. Real patient data follows the on-premises path in [Privacy & governance](privacy_governance.md).

If the full sample is missing a matching reviewed diagnosis or pain finding, the plan panel displays one message naming the field and its form. After those reviews, any missing prerequisites for medication or investigations appear with the affected section. Generate the plan again after completing those reviews.

Set `V2T_TREATMENT_KB_PATH` to the local JSON file and restart the app. Each registry row has `document_id`, `chunk_id`, `version`, `title`, `excerpt`, `status`, `section`, `target`, `requirements`, `text` and `rationale`. A requirement has `field` and `equals`. All requirements must match verified values. Supported destinations are defined by `PLAN_TARGETS` in [the catalog](../src/v2t/contract/outpatient_catalog.py). Only `approved` and `published` entries are eligible. `V2T_TREATMENT_ENABLED=false` disables suggestions. Withdrawn sources and new versions take effect after a restart.

### Synthetic RAG clone

**Khám và lập kế hoạch chăm sóc L4-L5 (RAG)** replays the original L4-L5 transcript under
`MOCK_V2T_L4L5_RAG`. Confirm the initial diagnosis or chief complaint, plus any other relevant record fields,
then select **Tiến hành đề xuất**. VM21 searches for source passages by keyword and sends the matched passages
with selected confirmed facts to the configured OpenAI chat model. The model returns structured drafts for goals,
care methods, follow-up and patient instructions. Each returned item links to a retrieved passage and known facts.
The original sample keeps the deterministic plan path.

The grouped retriever reads all matching pages from Supabase and ranks the candidates by the needs of each
suggestion section before keeping up to two sources per section. Scoring considers overlap with the reviewed
record, section headings, content categories and section-specific terms. Follow-up candidates must be classified as
rehabilitation/follow-up or be uncategorized with explicit follow-up wording. The model can use only the passages
selected for its section. The API checks that each quoted excerpt exists in the passage the model received.
The synthetic trace contains the extraction, confirmed facts, search terms, shortlist, exact model input and
output, and rejected item reasons. It is returned to the browser and is not written to application logs.

With both `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` unset, retrieval uses the bundled corpus in
`eval/knowledge/l4l5_rag.json`. To switch the clone to Supabase, set both variables in VM21 and restart.
The server reads the VM20-compatible `kb_staging_chunks` table through the Supabase Data API and uses its
`text_tsv` full-text column. The integration applies no approval-state filter. If configured Supabase is unavailable,
the plan displays a connection error. The clone requires `V2T_SYNTHETIC_ONLY=true`, provider `openai` and
`OPENAI_API_KEY`. Existing `OPENAI_LLM_MODEL` and `OPENAI_BASE_URL` settings select the model and API endpoint.

The **Kho tài liệu** page at `/knowledge` runs a comparison on a fixed L4-L5 extraction. The baseline shares
the historical shortlist across sections. The grouped run ranks before limiting. Both use the same confirmed
fields, model and validators. The page shows source coverage by category, distinct documents, valid suggestions,
latency and model output. Use the JSON download to keep a run for evaluation. These metrics describe retrieval
coverage and technical validity, while reading each suggestion against its source assesses content quality.

The same page imports public HTTPS URLs into `kb_staging_documents` and `kb_staging_chunks`. It extracts HTML,
plain text or text PDFs, splits and deduplicates passages, embeds them with `text-embedding-3-small` at 1,024 dimensions,
and writes the source and embedding model with each passage. Repeating an identical import reuses the existing
version. Each updated version is kept separately. Text search can see the new passages after import. Embedding-based
retrieval stays outside the measured baseline. VM21 does not compare OpenAI vectors with existing hashing vectors.
For remote import set `V2T_KNOWLEDGE_IMPORT_TOKEN` on the backend and enter it on the knowledge page. Local loopback
usage can import from the same browser without a token.

Export uses the exact generated run shown for review. Runs live in the app process (last 128 runs); after a
restart, eviction, or request on a different worker, regenerate the draft before exporting.

## API and compatibility

The original `/v2t/v1` contract serves the 53-field workflow. The outpatient panel uses `/v2t/v2/outpatient`.

- `GET /catalog` returns the version, screen groups, field types and conditions.
- `POST /drafts` accepts the specialty draft and normalized transcript. It returns summary statements and additional draft values.
- `POST /suggestions` also accepts clinician decisions and entries. It returns section results bound to a reviewed record revision.
- `POST /exports` accepts the same review and optional proposal decisions. The response adds `form.outpatient` with reviewed values, evidence, derived-value provenance and proposal decisions. Legacy `form.fields` may still carry undecided entries marked `unverified`.

The UI holds the active visit and review in memory. The JSON export contains the evidence and reviewer label. The label comes from the current prototype's clinician input.
