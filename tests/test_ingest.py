"""Real ingestion tests: rows in -> transform -> quality engine -> incident.

These exercise ``POST /ingest`` (via the same function the endpoint calls), so
the detection path is covered without going through ``/simulate/*``.
"""

from __future__ import annotations

import pytest

from api import main
from pydantic import ValidationError

from core.database import BUGGY_TRANSFORM_SQL, HEALTHY_TRANSFORM_SQL, query_one, write_transform_sql
from data.seed_generator import reset_and_seed_baseline


@pytest.fixture(autouse=True)
def fresh_baseline() -> None:
    reset_and_seed_baseline()
    yield
    # Never leave the throwaway transform on the faulty script for later tests.
    write_transform_sql(HEALTHY_TRANSFORM_SQL)


def _rows(count: int, null_every: int = 0, day: int = 15) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for index in range(count):
        guest = null_every > 0 and index % null_every == 0
        rows.append(
            {
                "user_id": f"ING-{day}-{index}",
                "email": f"ing{index}@example.com",
                "registration_date": None if guest else "2024-01-01",
                "created_at": "2024-01-15T02:00:00+00:00",
            }
        )
    return rows


def _ingest(run_day: int, rows: list[dict[str, object]]) -> dict:
    return main.ingest(main.IngestRequest(run_day=run_day, rows=rows))


def test_ingest_healthy_rows_passes_without_an_incident() -> None:
    # Day 1 has no earlier history, so the guardrails measure the run itself.
    result = _ingest(1, _rows(500, day=1))

    assert result["rows_ingested"] == 500
    assert result["rows_materialised"] == 500
    assert result["dropped_rows"] == 0
    assert result["silent_failure"] is False
    assert result["quality_status"] == "PASS"
    assert result["incident_id"] is None
    assert query_one("SELECT COUNT(*) AS c FROM incidents")["c"] == 0


def test_ingest_raises_incident_when_the_deployed_transform_drops_rows() -> None:
    # Deploy the faulty script exactly as a bad commit would, then ingest real rows.
    write_transform_sql(BUGGY_TRANSFORM_SQL)
    rows = _rows(1000, null_every=2)  # half the rows are guest checkouts

    result = _ingest(15, rows)

    assert result["rows_ingested"] == 1000
    assert result["null_registration_pct"] == 50.0
    # The job still reports SUCCESS while the dimension loses the guest rows.
    assert result["pipeline_status"] == "SUCCESS"
    assert result["rows_materialised"] == 500
    assert result["silent_failure"] is True
    assert result["quality_status"] == "CRITICAL"
    assert result["incident_id"]

    incident = query_one(
        "SELECT run_day, status, severity, anomaly_type FROM incidents WHERE incident_id = ?",
        (result["incident_id"],),
    )
    assert incident["run_day"] == 15
    assert incident["status"] == "OPEN"
    assert incident["severity"] == "CRITICAL"
    assert "ROW_COUNT_DROP" in incident["anomaly_type"]
    assert main._system_state()["status"] == "CRITICAL INCIDENT"


def test_ingest_is_idempotent_per_run_day() -> None:
    _ingest(1, _rows(300, day=1))
    second = _ingest(1, _rows(300, day=1))

    assert second["rows_ingested"] == 300
    assert query_one("SELECT COUNT(*) AS c FROM raw_users WHERE run_day = 1")["c"] == 300
    assert query_one("SELECT COUNT(*) AS c FROM dim_customers WHERE run_day = 1")["c"] == 300


def test_ingest_rejects_an_empty_day_and_a_row_without_a_user_id() -> None:
    with pytest.raises(ValidationError):
        main.IngestRequest(run_day=2, rows=[])
    with pytest.raises(ValidationError):
        main.IngestRequest(run_day=2, rows=[{"user_id": "", "email": "x@example.com"}])
