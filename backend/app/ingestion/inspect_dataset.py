"""Phase 0 dataset reconnaissance CLI (python -m app.ingestion.inspect_dataset)."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

from app.core.config import get_settings


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest of a file in chunks."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _inspect_csv(file_path: Path, delimiter: str = ",", sample_rows: int = 3) -> dict:
    with file_path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        columns = list(reader.fieldnames or [])
        samples: list[dict] = []
        row_count = 0
        for row in reader:
            row_count += 1
            if len(samples) < sample_rows:
                samples.append(dict(row))
    return {
        "format": "csv" if delimiter == "," else "tsv",
        "columns": columns,
        "row_count": row_count,
        "sample_rows": samples,
    }


def _inspect_json(file_path: Path, sample_rows: int = 3) -> dict:
    raw = file_path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        return {"format": "json", "empty": True}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        # Try JSONL
        lines = [line for line in raw.splitlines() if line.strip()]
        samples = []
        for line in lines[:sample_rows]:
            try:
                samples.append(json.loads(line))
            except json.JSONDecodeError:
                samples.append({"raw": line[:200]})
        return {
            "format": "jsonl",
            "line_count": len(lines),
            "sample_rows": samples,
        }

    if isinstance(parsed, list):
        return {
            "format": "json_array",
            "record_count": len(parsed),
            "sample_rows": parsed[:sample_rows],
        }
    if isinstance(parsed, dict):
        return {
            "format": "json_object",
            "top_level_keys": list(parsed.keys()),
        }
    return {"format": "json_scalar", "type": type(parsed).__name__}


def inspect_directory(dataset_dir: Path, sample_rows: int = 3) -> dict:
    """Recursively inventory files in dataset_dir without modifying or inferring identities."""
    if not dataset_dir.exists():
        return {
            "dataset_path": str(dataset_dir),
            "exists": False,
            "file_count": 0,
            "files": [],
            "message": "Dataset directory does not exist yet.",
        }

    files_inventory: list[dict] = []
    for path in sorted(p for p in dataset_dir.rglob("*") if p.is_file()):
        ext = path.suffix.lower()
        entry: dict = {
            "relative_path": str(path.relative_to(dataset_dir)),
            "extension": ext,
            "size_bytes": path.stat().st_size,
            "sha256": compute_sha256(path),
        }
        try:
            if ext == ".csv":
                entry["inspection"] = _inspect_csv(path, delimiter=",", sample_rows=sample_rows)
            elif ext == ".tsv":
                entry["inspection"] = _inspect_csv(path, delimiter="\t", sample_rows=sample_rows)
            elif ext in {".json", ".jsonl"}:
                entry["inspection"] = _inspect_json(path, sample_rows=sample_rows)
            else:
                entry["inspection"] = {
                    "format": ext.lstrip(".") or "unknown",
                    "note": "Header inspection not implemented for this format yet.",
                }
        except Exception as exc:
            entry["inspection_error"] = str(exc)

        files_inventory.append(entry)

    return {
        "dataset_path": str(dataset_dir),
        "exists": True,
        "file_count": len(files_inventory),
        "files": files_inventory,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="VERITAS Phase 0 dataset reconnaissance tool."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=None,
        help="Path to dataset directory (defaults to DATASET_PATH setting).",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=3,
        help="Number of sample rows to inspect per tabular/JSON file.",
    )
    args = parser.parse_args(argv)
    target = Path(args.path or get_settings().dataset_path).resolve()
    report = inspect_directory(target, sample_rows=args.samples)
    print(json.dumps(report, indent=2, default=str))
    return 0 if report["exists"] else 1


if __name__ == "__main__":
    sys.exit(main())
