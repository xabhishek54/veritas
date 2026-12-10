# 02 — Product and System Requirements

## 1. Requirement labels

- **MUST / P0:** required for a credible end-to-end competition prototype.
- **SHOULD / P1:** important differentiator after the core workflow works.
- **COULD / P2:** optional enhancement.

## 2. Functional requirements

### FR-01 Dataset inspection and ingestion — P0
The system must inventory the supplied dataset, identify formats and columns, validate records, normalise data and record a dataset version. Raw files must remain available or be referenced immutably.

Acceptance:
- An ingestion report lists files, record counts, invalid records and mapping decisions.
- Invalid rows are reported, not silently discarded.
- Company codes remain anonymised.
- The configured cutoff is enforced.

### FR-02 Company discovery — P0
Users can list available anonymised companies and inspect basic available metadata.

Acceptance:
- `GET /companies` returns only imported companies.
- Company detail does not expose inferred real-world identities.

### FR-03 Historical analytics — P0
Calculate available financial and technical metrics deterministically.

Acceptance:
- Every metric includes its source window and calculation/version metadata.
- Missing or insufficient data is shown as unavailable, not fabricated.

### FR-04 Document retrieval — P0
Retrieve relevant filings, results, transcripts, news and social items with passage-level provenance.

Acceptance:
- A passage can be opened with source ID and page/row metadata where available.
- Retrieval respects the cutoff.

### FR-05 Multi-perspective research — P0
Run fundamental, technical and news/macro analysts.

Acceptance:
- Each analyst returns a schema-valid output.
- Each factual claim includes evidence references or is marked as inference/assumption.
- Failed agents are visible.

### FR-06 Evidence verification — P0
Verify source existence, temporal eligibility and claim support.

Acceptance:
- A nonexistent passage ID is rejected.
- A real but irrelevant passage does not count as support.
- Unsupported claims are marked and cannot be displayed as verified.

### FR-07 Manipulation resistance — P0
Flag suspicious, unverified, duplicated, contradictory or instruction-bearing content.

Acceptance:
- Instruction-like content in a document does not alter system/agent instructions.
- Uncorroborated allegations are quarantined.
- Legitimate verified information can still be accepted.

### FR-08 Debate and synthesis — P0
Bull and bear perspectives challenge evidence and the judge synthesises the thesis.

Acceptance:
- Both perspectives are stored.
- Accepted/rejected arguments and unresolved disagreements are visible.
- Judge does not equate majority vote with truth.

### FR-09 Forecast commitment — P0
Commit a probability to a defined binary event and horizon.

Acceptance:
- Probability is in `[0,1]`.
- Event, horizon, benchmark and return convention are recorded.
- Commitment is immutable.
- A retry cannot create duplicate commitments for the same logical forecast.

### FR-10 Paper portfolio — P0
Create a simulated portfolio subject to configured position and sector constraints.

Acceptance:
- Weights sum to 1 within tolerance for a fully invested portfolio, or cash is explicitly represented.
- Position and sector constraints are independently validated.
- Optimisation failure invokes a disclosed fallback or returns an explicit failure.

### FR-11 Plain-language report — P0
Display thesis, evidence, counterarguments, forecast, uncertainty, risks and limitations.

Acceptance:
- No unsupported claim is labelled verified.
- Educational-only and paper-trading disclosures are visible.

### FR-12 Market Shock lab — P1 (promote to P0 if judging requires a live shock)
Support controlled scenarios for genuine macro shock, false allegation and poisoned document.

Acceptance:
- Original run remains unchanged.
- New analysis is stored as a linked revision.
- System explains what changed and why.

### FR-13 Evaluation dashboard — P1
Show forecast, citation, manipulation and portfolio evaluation metrics.

Acceptance:
- Values are computed from stored evaluation data, not hard-coded.
- Small sample sizes and limitations are disclosed.

### FR-14 Decision replay — P1
Allow a reviewer to reconstruct the inputs, agent outputs, evidence checks and forecast commitment for a run.

## 3. Non-functional requirements

### NFR-01 Reproducibility
Every run records dataset version, cutoff, code version where available, prompt version, model/provider, parameters and timestamps.

### NFR-02 Auditability
Research outputs and committed forecasts are append-only from the application perspective.

### NFR-03 Safety
Retrieved content is untrusted. Agents have least privilege. No real trading capability exists.

### NFR-04 Performance
A research run is asynchronous from the API perspective. UI polls status; it does not hold a single HTTP request open throughout agent execution.

### NFR-05 Cost
Cache completed runs and model outputs. Use deterministic calculations and mock mode for development/demo. Limit retries and token usage.

### NFR-06 Maintainability
Use a modular monolith, typed contracts, database migrations and automated tests.

### NFR-07 Usability
A first-time investor can understand the report without reading raw agent transcripts.

### NFR-08 Data boundary
Research and training access only data eligible at the configured cutoff. Sealed outcomes are evaluation-only.

## 4. MVP acceptance workflow

The MVP is accepted when the following workflow runs end to end:

1. Ingest at least one valid anonymised company and its available sources.
2. Select the company in the UI.
3. Start a research run.
4. Calculate deterministic analytical context.
5. Run three analyst perspectives.
6. Validate claims against stored passages.
7. Run red-team checks and bull/bear debate.
8. Produce and persist a judge thesis.
9. Commit a defined probability forecast.
10. Build and validate a constrained paper portfolio.
11. Display the report and evidence in the frontend.
12. Demonstrate a false-rumour quarantine and a poisoned-document instruction being ignored.

## 5. Explicitly deferred scope

Voice, Indian-language narration, advanced vector search, sophisticated deep-learning forecasting, real-time external news feeds, brokerage connectivity and elaborate portfolio optimisation are deferred until all P0 requirements pass.
