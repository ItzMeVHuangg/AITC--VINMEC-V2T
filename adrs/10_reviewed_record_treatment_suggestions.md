# 10. Treatment suggestions from a reviewed VM21 outpatient record

- Date: 2026-11-27
- Status: Accepted. The Owner confirmed the combined product scope and approved moving the workflow into VM21.
- References: [standalone architecture](09_standalone_repo_react_frontend.md), [field inventory and mapping](../docs/product_brief_vi.md), [current export contract](../specs/form_contract.md).

## Context

The live VM21 visit produces transcript-backed field drafts. A review export may contain both clinician-verified and undecided values. VM20's general copilot can run through its own FastAPI endpoint. Its eight-section treatment plan has a data contract, while plan generation and per-section validation are still outstanding. The two projects also have different review targets. VM21 verifies a recorded fact, whereas VM20 reviews a proposed action.

## Proposed decision

1. Keep capture, normalization, extraction, validation, FastAPI and the React visit controller in VM21. Give each summary statement transcript anchors and preserve the field-level evidence checked by VM21. Version the expanded form catalog and support reading existing exports. The photographed forms supply display labels, while clinical concepts shared between forms reference the same reviewed value.
2. Project a reviewed case from the active visit. Use only clinician-confirmed values, preserve repeated entries and source links, and identify the revision with a snapshot hash. Give field occurrences stable identifiers so that two rows from one transcript can be referenced independently. Missing or rejected inputs remain missing. Keep the current export available for its original consumers.
3. Adapt VM20's `src/processing/snapshot.py`, `src/copilot/{contract,plan}.py`, `src/knowledge/retrieval.py` and the relevant validation and medication policies behind a VM21 service wired in `src/v2t/container.py`. The reviewed-case projection and the plan-to-EForm mapping belong to VM21. Development and tests must work from this checkout alone. For the plan step, require eligible, clinically reviewed KB evidence for the target item. A disabled service, missing evidence or invalid result leaves the documentation workflow available.
4. Bind each proposal to a case, snapshot revision, target form field, supporting patient field occurrences, KB document/chunk and version, rationale and review decision. Present the original AI text alongside any clinician edit. Accepting a proposal fills the selected plan field. Recording a completed intervention, observed outcome, confirmed appointment or author requires its own source. Recheck dependent proposals after the source record changes.

## Acceptance example

A synthetic visit yields two home medication entries and one proposed test. The doctor edits one medication and rejects the test. The suggestion service receives the edited medication and its verified provenance. The rejected test and any undecided fields are absent. A later investigation suggestion with approved evidence can be accepted into the planned investigations field. The completed-test and result fields remain empty pending evidence of performance. Replaying the same review must not duplicate medications or plan items.

## Reference implementation boundary

In VM20, see `adrs/17_treatment_plan_draft.md`, `src/copilot/service.py`, `src/api/app.py` and `tasks/todos.md` (T-059–T-066). Its eight section codes and destination fields are mapped in the field inventory. General copilot validation and the eight-section plan validator have different completion states. Review the local source registry and clinical approval state before enabling a clinical workflow. Use synthetic cases for development under the existing VM21 privacy policy.
