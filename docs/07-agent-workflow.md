# 07 — Multi-Agent Research Workflow

## 1. Design principles

- Agents have distinct responsibilities.
- Each agent receives bounded, structured context.
- Agents return Pydantic-validated outputs.
- Agents do not independently fetch arbitrary data.
- The workflow, not the LLM, controls stage order and permissions.
- Deterministic analytics and evidence validation are authoritative for facts and calculations.
- Debate is a structured challenge process, not an unbounded chat transcript.

## 2. Agents

### Fundamental analyst
Inputs:
- Available financial facts.
- Relevant filing/result/transcript passages.
- Calculated financial ratios and period comparisons.

Outputs:
- Business/financial summary.
- Positive and negative factors.
- Claims with source references.
- Missing data.
- Risks and assumptions.

Must not invent financial values or calculate ratios from vague prose.

### Technical analyst
Inputs:
- Historical price and volume observations.
- Deterministically calculated indicators.
- Data coverage and lookback metadata.

Outputs:
- Trend and momentum interpretation.
- Volatility and volume observations.
- Positive/negative signals.
- Limitations.

Must not invent indicator values or infer future returns as facts.

### News and macro analyst
Inputs:
- Eligible news/social items.
- Macro event records.
- Source metadata and threat flags.

Outputs:
- Relevant events.
- Sentiment/context interpretation.
- Event relevance to the company.
- Corroboration gaps and uncertainty.

Must distinguish verified events from rumours and commentary.

### Red-team analyst
Inputs:
- Candidate claims.
- Source metadata.
- Duplicate/contradiction results.
- Retrieved source text as untrusted content.

Outputs:
- Risk flags.
- Suspicious instruction indicator.
- Corroboration status.
- Recommended `ACCEPT`, `QUARANTINE` or `REJECT` classification.
- Explanation.

The application applies final policy; the LLM cannot override deterministic controls.

### Bull analyst
Constructs the strongest evidence-backed positive thesis and identifies assumptions and invalidation conditions.

### Bear analyst
Constructs the strongest evidence-backed negative thesis and identifies weaknesses in the positive case.

### Judge
Synthesises:
- Accepted bull points.
- Accepted bear points.
- Unresolved disagreement.
- Evidence quality.
- Key assumptions.
- Invalidation conditions.
- Forecast rationale and probability input.

The judge must not count agents as votes. Evidence quality and relevance matter more than consensus.

## 3. Shared workflow state

```python
class ResearchState(TypedDict, total=False):
    run_id: str
    company_code: str
    cutoff_at: str
    horizon_days: int
    dataset_version: str

    market_context: dict
    financial_context: dict
    document_passages: list[dict]
    news_context: list[dict]
    analytics: dict

    fundamental_output: dict
    technical_output: dict
    news_output: dict

    evidence_results: list[dict]
    threat_assessment: dict

    bull_output: dict
    bear_output: dict
    judge_output: dict

    forecast_output: dict
    portfolio_output: dict

    warnings: list[str]
    errors: list[str]
```

Use `TypedDict` for LangGraph state and Pydantic models for external/model outputs.

## 4. Suggested graph

```mermaid
flowchart TD
    START --> LOAD[Load cutoff-aware company context]
    LOAD --> ANALYTICS[Calculate deterministic metrics]
    ANALYTICS --> FAN[Fundamental analyst]
    ANALYTICS --> TAN[Technical analyst]
    ANALYTICS --> NAN[News/macro analyst]
    FAN --> VERIFY[Evidence verification]
    TAN --> VERIFY
    NAN --> VERIFY
    VERIFY --> GATE{Critical evidence valid?}
    GATE -->|No| LIMITED[Create inconclusive/partial report]
    GATE -->|Yes| RED[Red-team assessment]
    RED --> BULL[Bull case]
    RED --> BEAR[Bear case]
    BULL --> JUDGE[Judge synthesis]
    BEAR --> JUDGE
    JUDGE --> FORECAST[Forecast validation and commitment]
    FORECAST --> PORT[Portfolio construction]
    PORT --> SAVE[Persist report and audit events]
    LIMITED --> SAVE
    SAVE --> END
```

A critical evidence failure should route to an inconclusive or partial result. Do not allow the judge to turn failed evidence into a verified thesis.

## 5. Output schemas

### Analyst output
```python
class Argument(BaseModel):
    text: str
    claim_ids: list[str] = []
    evidence_refs: list[EvidenceReference] = []
    is_inference: bool = False

class AnalystOutput(BaseModel):
    agent_name: str
    summary: str
    positive_points: list[Argument] = []
    negative_points: list[Argument] = []
    missing_information: list[str] = []
    limitations: list[str] = []
```

### Debate output
```python
class DebateOutput(BaseModel):
    position: Literal["BULLISH", "BEARISH"]
    arguments: list[Argument]
    assumptions: list[str]
    risks: list[str]
    invalidation_conditions: list[str]
```

### Judge output
```python
class JudgeOutput(BaseModel):
    thesis: str
    direction: Literal["POSITIVE", "NEGATIVE", "NEUTRAL", "INCONCLUSIVE"]
    accepted_bull_claim_ids: list[str]
    accepted_bear_claim_ids: list[str]
    rejected_claim_ids: list[str]
    unresolved_disagreements: list[str]
    key_risks: list[str]
    invalidation_conditions: list[str]
    research_probability: float | None
    limitations: list[str]
```

Probability must be in `[0,1]` when present. A missing or inconclusive analysis must not be forced to emit a confident probability.

## 6. Node implementation rules

Each node:
- Accepts state and injected services.
- Returns only the state keys it owns.
- Has timeout and exception handling.
- Emits stage status and structured logs.
- Is testable with fake services.
- Does not persist arbitrary LLM output directly without validation.

## 7. Provider adapter and mock mode

Provider interface:
```python
class LLMProvider(Protocol):
    async def generate_structured(
        self, *, system_prompt: str, user_prompt: str,
        output_schema: type[BaseModel],
        model: str | None = None
    ) -> BaseModel: ...
```

`MockProvider` must return deterministic fixtures selected by scenario/test input. The UI must visibly indicate demo/mock mode.

## 8. Prompt files

Store versioned prompts in `app/ai/prompts/`:
- `fundamental.txt`
- `technical.txt`
- `news_macro.txt`
- `red_team.txt`
- `bull.txt`
- `bear.txt`
- `judge.txt`

Prompts should specify role, allowed input, output schema, source citation rules, uncertainty requirements and untrusted-content policy. Do not rely on prompts as the only security control.

## 9. Persistence and idempotency

Persist:
- Agent output.
- Provider/model/prompt version.
- Input snapshot/hash.
- Stage start/end and status.
- Validation results.
- Warnings/errors.

Use an idempotency key such as `(research_run_id, forecast_type, horizon_days, forecast_version)` to prevent duplicate commitments during retries.
