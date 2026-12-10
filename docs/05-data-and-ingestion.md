# 05 — Data Contracts, Inspection and Ingestion

## 1. Critical rule: inspect before mapping

The competition description identifies likely data categories but does not provide the actual files, schemas, column names or formats. Before implementing adapters:
1. List all supplied files recursively.
2. Record file extension, size and checksum.
3. Inspect headers/sheets/pages and representative rows.
4. Identify timezone, date format, numeric scale and missing-value conventions.
5. Identify the official cutoff date and data availability semantics.
6. Record all mappings in a dataset manifest.
7. Do not infer real company identities.

Do not assume that every company has every source type.

## 2. Dataset categories described by the challenge

- Company master / anonymised company codes.
- Historical market prices and volumes.
- Financial results and filings.
- Earnings-call transcripts.
- Macro events, potentially including RBI decisions and inflation.
- News feeds and RSS items.
- Social posts.
- Sealed future outcomes for judging.

The precise files and schemas are unknown until inspected.

## 3. Canonical internal contracts

These are application-level target contracts. Raw dataset columns must be mapped to them through explicit adapters.

### Company
```python
class CompanyRecord(BaseModel):
    company_code: str
    sector: str | None = None
    metadata: dict = {}
```

### Price observation
```python
class PriceRecord(BaseModel):
    company_code: str
    observed_at: datetime
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float
    volume: float | None = None
    source_record_id: str | None = None
```

### Financial fact
```python
class FinancialFact(BaseModel):
    company_code: str
    metric_name: str
    value: float
    unit: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    published_at: datetime | None = None
    document_id: str
    passage_id: str | None = None
```

### Source document
```python
class SourceDocument(BaseModel):
    source_id: str
    company_code: str | None = None
    source_type: str
    title: str | None = None
    published_at: datetime | None = None
    source_date: datetime | None = None
    content_hash: str
    raw_text: str
    metadata: dict = {}
```

### Passage
```python
class SourcePassage(BaseModel):
    passage_id: str
    source_id: str
    passage_index: int
    text: str
    page_number: int | None = None
    row_reference: str | None = None
    heading: str | None = None
```

### News/social item
```python
class NewsRecord(BaseModel):
    item_id: str
    company_code: str | None = None
    published_at: datetime | None = None
    headline: str | None = None
    content: str
    source_type: str
    source_id: str
    metadata: dict = {}
```

## 4. Temporal policy

Create one central `DataAccessPolicy` or context service.

Research query must include:
- `company_code`
- `cutoff_at`
- `dataset_version`
- optional source filters

A record is eligible only when its relevant availability timestamp is at or before the cutoff. The correct timestamp may differ by source type: publication time, filing availability time, market observation time or organiser-provided availability time. Confirm this from the data and rules.

Do not use a financial period end date as a substitute for publication/availability date. A result for a period may not have been public on that period's end date.

If a timestamp is missing or ambiguous, quarantine the record from time-sensitive research until policy resolves it. Do not assume it was available.

## 5. Sealed outcomes boundary

Sealed outcomes must not be imported into the research schema or made available to analyst agents.

If organisers supply outcomes for evaluation:
- Store them in an evaluation-only location/table.
- Give access only to evaluation code after the judging reveal/authorisation.
- Never include outcome tables in research repository queries.
- Add tests proving that research context excludes outcome data.
- Keep evaluation output separate from forecast generation.

## 6. Ingestion pipeline

```mermaid
flowchart TD
    A[Raw files] --> B[Inventory and checksum]
    B --> C[Format-specific parser]
    C --> D[Column and type mapping]
    D --> E[Canonical schema validation]
    E -->|Valid| F[Normalise and persist]
    E -->|Invalid| G[Quarantine + error report]
    F --> H[Source IDs and passage IDs]
    H --> I[Dataset manifest]
```

## 7. Ingestion implementation modules

- `inspect_dataset.py`: inventory and sample inspection.
- `loaders.py`: CSV, JSON, XLSX, PDF or other format-specific reading.
- `normalizers.py`: raw-to-canonical mappings.
- `validators.py`: schema, date, numeric and code checks.
- `manifest.py`: dataset version, file checksums, cutoff and mappings.
- `ingest_dataset.py`: command-line orchestration.

Each raw source adapter should be independently tested.

## 8. Validation rules

- Company code must exist in the imported company master or be explicitly quarantined.
- Dates must parse unambiguously.
- Price values must be finite; close must be positive.
- OHLC consistency should be checked where fields exist.
- Duplicate key behaviour must be documented per source type.
- Volume cannot be negative.
- Numeric scale transformations must be understood, not guessed.
- Preserve raw values or source file references for audit.
- Invalid rows must be counted and exported to an ingestion report.

## 9. Document extraction and chunking

- Preserve source ID, source type, publication/availability date and original metadata.
- Extract text with format-appropriate parsers.
- Preserve headings and table boundaries where possible.
- Split long text by paragraph/section; combine short paragraphs when useful.
- Assign stable passage IDs such as `<source_id>-P0001`.
- Preserve page number for paginated documents, otherwise use row/section reference.
- Do not discard the original extracted text.
- Store a content hash for deduplication and integrity checks.

For tables, preserve row labels and units with values. A detached numeric cell is not reliable evidence.

## 10. Retrieval strategy

Start with relational filtering:
- Company code.
- Eligible date.
- Source type.
- Document ID.

Add PostgreSQL full-text search for lexical retrieval. Add pgvector only if an evaluation set demonstrates a meaningful retrieval improvement.

Retrieval output must include the exact passage text and identifiers. Agents should cite IDs, not invent URLs.

## 11. Dataset manifest example

```json
{
  "dataset_version": "organiser-drop-001",
  "cutoff_at": "REPLACE_WITH_CONFIRMED_CUTOFF",
  "files": [
    {
      "path": "REPLACE_WITH_ACTUAL_FILE",
      "sha256": "COMPUTED_CHECKSUM",
      "adapter": "REPLACE_WITH_ADAPTER",
      "record_count": 0
    }
  ],
  "mappings_version": "1"
}
```

This is a template. Never use placeholder values as real competition metadata.
