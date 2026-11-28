"""Real ingestion path for SentinelAI.

The ``/simulate`` endpoints replay a fixed Day 15 storyline. This module is the
opposite: the caller supplies the rows, the **deployed** transform materialises
them, and the quality engine decides on its own whether an incident is needed.
Nothing here knows about Day 15, commit ``a8f92c1`` or 62,400 rows - whatever
the caller sends and whatever ``sql/transform_daily_customers.sql`` currently
says is what gets measured.
"""

from __future__ import annotations

import time
from typing import Any, Iterable, Mapping

from core.database import (
    JOB_NAME,
    connection,
    execute_transform_sql,
    init_schema,
    read_transform_sql,
    utc_now,
)
from core.quality_engine import evaluate_quality

INSERT_RAW_USERS_SQL = """
INSERT INTO raw_users (user_id, run_day, email, registration_date, created_at)
VALUES (?, ?, ?, ?, ?)
"""


class IngestError(ValueError):
    """Raised when an ingest payload cannot be applied."""


def _prepare_row(
    row: Mapping[str, Any],
    run_day: int,
    index: int,
    ingested_at: str,
) -> tuple[str, int, str, str | None, str]:
    user_id = str(row.get("user_id") or "").strip()
    if not user_id:
        raise IngestError(f"row {index} is missing a user_id")
    email = str(row.get("email") or "").strip() or f"{user_id}@unknown.invalid"
    registration_date = row.get("registration_date")
    registration_date = str(registration_date).strip() if registration_date is not None else ""
    created_at = str(row.get("created_at") or "").strip() or ingested_at
    return (user_id, run_day, email, registration_date or None, created_at)


def ingest_partition(
    run_day: int,
    rows: Iterable[Mapping[str, Any]],
    *,
    replace: bool = True,
) -> dict[str, Any]:
    """Land one day of rows, run the deployed transform and evaluate quality.

    ``replace=True`` (the default) makes ingestion idempotent: re-sending the
    same ``run_day`` overwrites that partition instead of appending duplicates.
    The pipeline job is always recorded as ``SUCCESS`` - if rows go missing, the
    *data* is at fault, which is exactly what this project exists to catch.
    """
    run_day = int(run_day)
    if run_day < 1:
        raise IngestError("run_day must be >= 1")

    ingested_at = utc_now()
    prepared = [_prepare_row(row, run_day, index, ingested_at) for index, row in enumerate(rows)]
    if not prepared:
        raise IngestError("ingest payload contained no rows")

    started = time.perf_counter()
    with connection() as conn:
        init_schema(conn)
        if replace:
            conn.execute("DELETE FROM raw_users WHERE run_day = ?", (run_day,))
        conn.executemany(INSERT_RAW_USERS_SQL, prepared)

        rows_in = len(prepared)
        transform = execute_transform_sql(run_day, read_transform_sql(), conn=conn)
        rows_out = int(transform["rows_out"])

        duration_sec = round(time.perf_counter() - started, 3)
        conn.execute(
            """
            INSERT INTO pipeline_runs
                (job_name, run_day, status, rows_in, rows_out, duration_sec, executed_at)
            VALUES (?, ?, 'SUCCESS', ?, ?, ?, ?)
            """,
            (JOB_NAME, run_day, rows_in, rows_out, duration_sec, ingested_at),
        )
        verdict = evaluate_quality("dim_customers", run_day, "raw_users", conn=conn)

    null_rows = sum(1 for row in prepared if row[3] is None)
    dropped_rows = rows_in - rows_out
    return {
        "action": "ingest_day",
        "run_day": run_day,
        "rows_ingested": rows_in,
        "rows_materialised": rows_out,
        "dropped_rows": dropped_rows,
        "drop_pct": round((dropped_rows / rows_in) * 100.0, 2) if rows_in else 0.0,
        "null_registration_pct": round((null_rows / rows_in) * 100.0, 2) if rows_in else 0.0,
        "pipeline_status": "SUCCESS",
        "silent_failure": dropped_rows > 0,
        "quality_status": verdict["status"],
        "incident_id": verdict.get("incident_id"),
        "duration_sec": duration_sec,
        "verdict": verdict,
        "ingested_at": ingested_at,
    }


__all__ = ["IngestError", "ingest_partition"]
