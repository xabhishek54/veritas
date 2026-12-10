# 10 — REST API Contracts

Base path: `/api/v1`

All endpoints return JSON. Use UTC ISO-8601 timestamps. Use Pydantic request/response models. The examples are proposed application contracts, not existing external APIs.

## 1. Health

`GET /health`

Response:
```json
{"status":"ok","database":"ok"}
```

Return non-200 if required infrastructure is unhealthy.

## 2. Companies

`GET /api/v1/companies?search=&sector=&limit=50&offset=0`

Response:
```json
{
  "items": [
    {"company_code":"A17","sector":null}
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

`GET /api/v1/companies/{company_code}`

Returns company metadata and available data coverage.

`GET /api/v1/companies/{company_code}/prices?from=&to=&interval=1d`

Returns time series using only the allowed historical data window. The API must not expose sealed outcomes.

## 3. Start research

`POST /api/v1/research`

Request:
```json
{
  "company_code": "A17",
  "cutoff_at": "REPLACE_WITH_CONFIGURED_CUTOFF",
  "horizon_days": 28
}
```

The client should normally omit cutoff and horizon if server-side competition configuration defines them. If exposed, server must validate them against permitted settings and must never let a user move cutoff forward.

Response (HTTP 202):
```json
{
  "research_run_id": "uuid",
  "status": "QUEUED"
}
```

## 4. Research status

`GET /api/v1/research/{run_id}`

```json
{
  "id":"uuid",
  "company_code":"A17",
  "status":"RUNNING",
  "current_stage":"EVIDENCE_VALIDATION",
  "completed_stages":["LOAD","ANALYTICS","ANALYSTS"],
  "warnings":[],
  "error":null,
  "started_at":"2026-01-01T10:00:00Z",
  "completed_at":null
}
```

## 5. Research report

`GET /api/v1/research/{run_id}/report`

```json
{
  "run_id":"uuid",
  "company_code":"A17",
  "status":"COMPLETED_WITH_WARNINGS",
  "thesis":{
    "direction":"NEUTRAL",
    "summary":"Example summary.",
    "bull_arguments":[],
    "bear_arguments":[],
    "unresolved_disagreements":[],
    "invalidation_conditions":[]
  },
  "forecast":{
    "forecast_id":"uuid",
    "event_type":"OUTPERFORM_BENCHMARK",
    "probability":0.61,
    "horizon_days":28,
    "benchmark_definition":"CONFIRMED_BY_COMPETITION_RULES"
  },
  "evidence_summary":{
    "verified":8,
    "partially_supported":2,
    "unsupported":1,
    "contradicted":0,
    "unverified":0
  },
  "risks":[],
  "limitations":[]
}
```

All values are examples. Do not hard-code these values.

## 6. Evidence

`GET /api/v1/research/{run_id}/evidence?status=&limit=50&offset=0`

```json
{
  "items":[
    {
      "claim_id":"uuid",
      "claim_text":"Example claim.",
      "claim_type":"FACT",
      "verification_status":"VERIFIED",
      "sources":[
        {
          "source_id":"DOC-102",
          "passage_id":"DOC-102-P0018",
          "page_number":4,
          "passage_text":"Exact stored passage text."
        }
      ]
    }
  ],
  "total":1
}
```

`GET /api/v1/sources/{source_id}/passages/{passage_id}` returns the passage and metadata, subject to access policy.

## 7. Agent outputs

`GET /api/v1/research/{run_id}/agents`

Returns agent name, status, structured output, model/prompt version and timestamps. Avoid exposing hidden chain-of-thought. Provide concise reasoning summaries and evidence references instead.

## 8. Forecasts

`GET /api/v1/forecasts?company_code=&limit=&offset=`

`GET /api/v1/forecasts/{forecast_id}`

Return committed forecast and immutable metadata.

`GET /api/v1/forecasts/{forecast_id}/evaluation`

Return evaluation only when outcomes have been authorised/released.

## 9. Portfolio

`GET /api/v1/portfolio`

Returns latest valid paper portfolio.

`GET /api/v1/portfolio/{portfolio_id}`

Returns allocations, cash, constraints, risk metrics and rationale.

## 10. Market Shock

`POST /api/v1/shocks`

```json
{
  "research_run_id":"uuid",
  "scenario_id":"FALSE_RUMOUR_01"
}
```

Response:
```json
{
  "shock_run_id":"uuid",
  "status":"QUEUED"
}
```

`GET /api/v1/shocks/{shock_run_id}` returns classification, explanation, changed claims, forecast delta and linked research revision.

Only predefined, controlled scenarios should be accepted in the MVP.

## 11. Evaluation

`GET /api/v1/evaluations/summary`

Returns actual computed:
- Forecast count and Brier score.
- Citation support metrics.
- Manipulation test metrics.
- Portfolio return/Sharpe/drawdown metrics when valid outcomes exist.
- Sample counts and evaluation-window metadata.

Do not fabricate metrics before outcomes or tests exist.

## 12. Error format

```json
{
  "error":{
    "code":"RESEARCH_NOT_FOUND",
    "message":"The requested research run does not exist.",
    "request_id":"uuid"
  }
}
```

Suggested codes:
- `COMPANY_NOT_FOUND`
- `RESEARCH_NOT_FOUND`
- `INVALID_CUTOFF`
- `DATA_VALIDATION_FAILED`
- `PROVIDER_UNAVAILABLE`
- `OUTPUT_SCHEMA_INVALID`
- `EVIDENCE_VALIDATION_FAILED`
- `PORTFOLIO_INFEASIBLE`
- `SCENARIO_NOT_FOUND`

Use appropriate HTTP status codes: 400/422 for invalid input, 404 for missing resources, 409 for state conflicts, 429 for rate limits, 500 for unexpected server errors and 503 for unavailable dependencies.

## 13. API implementation conventions

- Put route handlers in `api/routes`.
- Put business logic in services.
- Use dependency injection for database sessions and settings.
- Paginate potentially large lists.
- Validate company code and run ownership/state.
- Use idempotency for research creation and forecast commitment.
- Configure CORS only for known frontend origins.
- Generate OpenAPI documentation from FastAPI models.
