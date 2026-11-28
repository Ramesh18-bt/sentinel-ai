"""SentinelAI Data Copilot.

Answers pipeline-health questions and always grounds the reply in live SQLite
facts. Offline mode routes intent deterministically and calls the same
``core.tools`` functions the agent uses; live mode binds those tools to
``ChatOpenAI(gpt-4o-mini, temperature=0.1)``.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from typing import Any

from agent.state import COPILOT_MODEL, TRANSFORM_SQL_PATH, agent_mode, is_live_mode
from core.database import JOB_NAME, query_all, query_one
from core.tools import FORENSIC_TOOLS, invoke_tool

SYSTEM_PROMPT = (
    "You are SentinelAI's Data Copilot, a senior analytics engineer embedded in the "
    "reliability platform. Answer using ONLY the read-only forensic tools. Cite concrete "
    "numbers, commit hashes and downstream assets. If a tool returns an error, say so "
    "plainly. Be concise and operational."
)

INTENT_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("git", ("git", "commit", "diff", "a8f92c1", "code change", "blame", "revert")),
    ("downstream", ("downstream", "dashboard", "impact", "blast", "consumer", "revenue", "sla", "lineage", "upstream")),
    ("nulls", ("null", "guest", "registration_date", "missing", "nulls", "coalesce", "timestamp")),
    ("rows", ("row", "count", "volume", "drop", "62400", "62,400", "101200", "101,200", "shr", "rows_out")),
    ("logs", ("job", "status", "success", "log", "duration", "pipeline_run", "orchestrat")),
    ("fix", ("fix", "propose", "proposed", "sql", "rollback", "approve", "remediat", "repair")),
    ("incident", ("incident", "severity", "alert", "health", "status", "resolved", "recovered")),
    ("root", ("why", "root cause", "rca", "cause", "explain", "reason")),
)


# ---------------------------------------------------------------------------
# Similarity routing corpus (exemplar phrasings per intent)
# ---------------------------------------------------------------------------

INTENT_EXEMPLARS: dict[str, tuple[str, ...]] = {
    "git": (
        "which code change broke the pipeline",
        "who committed the filter that dropped rows",
        "show me the deployed diff for the transform",
        "was this caused by a recent release",
        "which version of the sql is running",
    ),
    "downstream": (
        "which reports are affected by this",
        "how many teams depend on this table",
        "does the executive dashboard look wrong",
        "what breaks if the customer table is stale",
        "is the revenue number off for leadership",
    ),
    "nulls": (
        "how many guest checkouts are missing a date",
        "why is the signup date blank in the source",
        "percentage of empty values in the feed",
        "share of anonymous customers without a timestamp",
    ),
    "rows": (
        "how many customers did we lose",
        "volume is lower than usual",
        "why is the output smaller than the input",
        "what happened to the totals since yesterday",
        "the numbers shrank after the last load",
    ),
    "logs": (
        "did the pipeline run finish",
        "how long did the job take",
        "what does the orchestrator say about the load",
        "was there an error in the run",
        "when did the scheduled refresh execute",
    ),
    "fix": (
        "how do we repair this",
        "what should i change in the sql",
        "can we roll this back",
        "give me the remediation steps",
        "put the previous version back and reload",
    ),
    "incident": (
        "is everything healthy right now",
        "was anybody paged about this",
        "did the ticket get closed",
        "what severity is it",
        "are we still in a degraded state",
    ),
    "root": (
        "what caused this",
        "where did it go wrong",
        "trace the problem to its origin",
        "why is the data inconsistent",
        "what is behind the discrepancy",
    ),
}

_STOPWORDS = frozenset(
    """
    a an the and or but if then than that this these those there their them they we our us
    i me my you your he she it its is are was were be been being am do does did done doing
    have has had having for of to in on at by with from into over under as so about any some
    can could should would will shall may might must not no nor too very just also still now
    what which who whom whose when where why how please show tell give help explain
    """.split()
)

_WORD_RE = re.compile(r"[a-z0-9_]+")

# Cosines on short questions are small; this is the floor for a similarity match.
SIMILARITY_THRESHOLD = 0.20
_SIMILARITY_RELATIVE_CUTOFF = 0.72


# ---------------------------------------------------------------------------
# Tool access with per-turn caching
# ---------------------------------------------------------------------------


class _Session:
    """Caches tool output within one chat turn and records citations."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], dict[str, Any]] = {}
        self.citations: list[dict[str, Any]] = []
        self.outputs: dict[str, dict[str, Any]] = {}

    def call(self, name: str, **arguments: Any) -> dict[str, Any]:
        key = (name, json.dumps(arguments, sort_keys=True, default=str))
        if key in self._cache:
            return self._cache[key]
        try:
            output = invoke_tool(name, arguments)
        except Exception as exc:  # noqa: BLE001 - surfaced in the reply
            output = {"tool": name, "ok": False, "error": str(exc)}
        self._cache[key] = output
        self.citations.append(
            {"tool": name, "arguments": arguments, "ok": bool(output.get("ok", False))}
        )
        self.outputs.setdefault(_alias(name), output)
        return output


def _alias(tool_name: str) -> str:
    return {
        "inspect_lineage": "lineage",
        "profile_upstream_table": "profile",
        "query_job_logs": "logs",
        "get_git_diff": "git",
        "run_readonly_diagnostic_sql": "sql",
    }.get(tool_name, tool_name)


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _latest_incident() -> dict[str, Any] | None:
    return query_one(
        """
        SELECT incident_id, table_name, run_day, severity, anomaly_type, summary,
               status, approved_by, resolved_at, created_at
        FROM incidents
        ORDER BY (status = 'RESOLVED'), incident_id DESC
        LIMIT 1
        """
    )


def _metric_pair(run_day: int = 15) -> dict[str, Any]:
    raw = query_one(
        "SELECT COUNT(*) AS c FROM raw_users WHERE run_day = ?", (run_day,)
    ) or {"c": 0}
    dim = query_one(
        "SELECT COUNT(*) AS c FROM dim_customers WHERE run_day = ?", (run_day,)
    ) or {"c": 0}
    baseline = query_one(
        """
        SELECT AVG(row_count) AS avg_rows, AVG(null_rate) AS avg_null
        FROM metric_history
        WHERE table_name = 'dim_customers' AND run_day < ?
        """,
        (run_day,),
    ) or {"avg_rows": 0, "avg_null": 0}
    raw_baseline = query_one(
        """
        SELECT AVG(null_rate) AS avg_null
        FROM metric_history
        WHERE table_name = 'raw_users' AND run_day < ?
        """,
        (run_day,),
    ) or {"avg_null": 0}
    return {
        "raw_rows": int(raw["c"]),
        "dim_rows": int(dim["c"]),
        "baseline_rows": _num(baseline.get("avg_rows")),
        "baseline_null": _num(raw_baseline.get("avg_null")),
    }


# ---------------------------------------------------------------------------
# Intent detection
# ---------------------------------------------------------------------------


def _stem(word: str) -> str:
    """Collapse plurals and simple verb endings so phrasings line up."""
    for suffix, minimum in (("ing", 6), ("ed", 5), ("es", 5), ("s", 4)):
        if word.endswith(suffix) and len(word) >= minimum and not word.endswith("ss"):
            word = word[: -len(suffix)]
            break
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiou":
        word = word[:-1]
    return word


def _tokens(text: str) -> list[str]:
    return [
        _stem(token)
        for token in _WORD_RE.findall((text or "").lower())
        if token not in _STOPWORDS and len(token) > 1
    ]


def _tfidf(tokens: list[str], idf: dict[str, float], default_idf: float) -> dict[str, float]:
    counts = Counter(tokens)
    return {
        term: (1.0 + math.log(count)) * idf.get(term, default_idf)
        for term, count in counts.items()
    }


@lru_cache(maxsize=1)
def _intent_index() -> tuple[dict[str, dict[str, float]], dict[str, float], float]:
    """L2-normalised tf-idf centroid per intent, built from the exemplars."""
    corpus = {
        intent: [_tokens(phrase) for phrase in phrases]
        for intent, phrases in INTENT_EXEMPLARS.items()
    }
    documents = [tokens for phrases in corpus.values() for tokens in phrases]
    document_frequency: Counter[str] = Counter()
    for tokens in documents:
        document_frequency.update(set(tokens))
    total = max(len(documents), 1)
    idf = {
        term: math.log((1.0 + total) / (1.0 + frequency)) + 1.0
        for term, frequency in document_frequency.items()
    }
    default_idf = math.log(1.0 + total) + 1.0

    vectors: dict[str, dict[str, float]] = {}
    for intent, phrases in corpus.items():
        centroid: dict[str, float] = {}
        for tokens in phrases:
            for term, weight in _tfidf(tokens, idf, default_idf).items():
                centroid[term] = centroid.get(term, 0.0) + weight
        norm = math.sqrt(sum(weight * weight for weight in centroid.values())) or 1.0
        vectors[intent] = {term: weight / norm for term, weight in centroid.items()}
    return vectors, idf, default_idf


def similarity_intents(
    message: str,
    threshold: float = SIMILARITY_THRESHOLD,
    limit: int = 3,
) -> list[tuple[str, float]]:
    """Rank intents by cosine similarity to the exemplar centroids."""
    vectors, idf, default_idf = _intent_index()
    query = _tfidf(_tokens(message), idf, default_idf)
    norm = math.sqrt(sum(weight * weight for weight in query.values()))
    if not norm:
        return []
    query = {term: weight / norm for term, weight in query.items()}

    scored = [
        (intent, sum(weight * vector.get(term, 0.0) for term, weight in query.items()))
        for intent, vector in vectors.items()
    ]
    scored = [pair for pair in scored if pair[1] >= threshold]
    if not scored:
        return []
    scored.sort(key=lambda pair: (-pair[1], pair[0]))
    best = scored[0][1]
    return [pair for pair in scored if pair[1] >= max(threshold, best * _SIMILARITY_RELATIVE_CUTOFF)][:limit]


def _keyword_intents(message: str) -> list[str]:
    text = (message or "").lower()
    hits: list[str] = []
    for intent, keywords in INTENT_RULES:
        if any(re.search(rf"\b{re.escape(word)}", text) for word in keywords):
            hits.append(intent)
    if "root" not in hits and any(word in text for word in ("why", "what happened", "explain")):
        hits.insert(0, "root")
    return hits


def detect_intents_detailed(message: str) -> dict[str, Any]:
    """Route an utterance: deterministic keywords first, similarity second.

    The keyword table stays authoritative - it is fast, explainable and covers
    the demo scripts. Only when it finds nothing does the embedding-free
    tf-idf similarity pass vote, which is what rescues off-script phrasing.
    """
    keyword_hits = _keyword_intents(message)
    if keyword_hits:
        return {"intents": keyword_hits, "intent_source": "keywords", "intent_scores": {}}

    scored = similarity_intents(message)
    if scored:
        return {
            "intents": [intent for intent, _ in scored],
            "intent_source": "similarity",
            "intent_scores": {intent: round(score, 3) for intent, score in scored},
        }
    return {"intents": ["overview"], "intent_source": "fallback", "intent_scores": {}}


def detect_intents(message: str) -> list[str]:
    """Ordered, de-duplicated intents (keyword path, then similarity)."""
    return detect_intents_detailed(message)["intents"]


# ---------------------------------------------------------------------------
# Offline responder
# ---------------------------------------------------------------------------


def _offline_answer(message: str) -> dict[str, Any]:
    session = _Session()
    routing = detect_intents_detailed(message)
    intents = routing["intents"]
    run_day = 15
    if re.search(r"day\s*(\d{1,2})", message.lower()):
        run_day = max(1, min(15, int(re.search(r"day\s*(\d{1,2})", message.lower()).group(1))))

    snapshot = _metric_pair(run_day)
    lineage = session.call("inspect_lineage", table_name="dim_customers")
    profile = session.call(
        "profile_upstream_table", table_name="raw_users", run_day=run_day
    )
    logs = session.call("query_job_logs", job_name=JOB_NAME, run_day=run_day)
    git = session.call("get_git_diff", file_path=TRANSFORM_SQL_PATH)
    incident = _latest_incident()

    rows_in = int(logs.get("rows_in") or snapshot["raw_rows"] or 0)
    rows_out = int(logs.get("rows_out") or snapshot["dim_rows"] or 0)
    baseline_rows = _num(profile.get("baseline_14d_avg_row_count"), snapshot["baseline_rows"]) or 100_000.0
    null_rate = _num(profile.get("null_rate"), 0.0)
    baseline_null = _num(profile.get("baseline_14d_avg_null_rate"), snapshot["baseline_null"])
    drop_pct = round(((rows_out - baseline_rows) / baseline_rows) * 100.0, 2) if baseline_rows else 0.0
    suspects = [c for c in (git.get("suspect_commits") or []) if isinstance(c, dict)]
    suspect = suspects[0] if suspects else None
    commit_hash = str((suspect or {}).get("commit_hash") or git.get("latest_commit") or "n/a")
    author = str((suspect or {}).get("author") or git.get("latest_author") or "n/a")
    diff_text = str((suspect or {}).get("diff_text") or git.get("diff_text") or "").strip()
    row_loss = max(rows_in - rows_out, 0)
    loss_pct = (row_loss / rows_in * 100.0) if rows_in else 0.0
    anomaly = bool((baseline_rows and drop_pct <= -15.0) or loss_pct > 2.0)
    assets = ", ".join(str(a) for a in (lineage.get("impacted_assets") or ["exec_revenue_dashboard"]))
    status = str(logs.get("status") or "UNKNOWN")
    severity = str((incident or {}).get("severity") or "NONE")
    incident_status = str((incident or {}).get("status") or "NONE")

    blocks: list[str] = []

    if "overview" in intents or len(intents) > 3:
        blocks.append(
            f"**Pipeline snapshot (run_day {run_day})**\n"
            f"- `raw_users`: **{rows_in:,}** rows ingested\n"
            f"- `dim_customers`: **{rows_out:,}** rows materialised "
            f"({drop_pct:+.1f}% vs the {int(profile.get('baseline_window_days') or 14)}-day mean of {baseline_rows:,.0f})\n"
            f"- Guest checkouts with NULL `registration_date`: **{null_rate:.2f}%** "
            f"(baseline {baseline_null:.2f}%)\n"
            f"- Job `{JOB_NAME}`: **{status}** in {logs.get('duration_sec', 0)}s\n"
            f"- Incident state: **{severity} / {incident_status}**"
        )

    if ("root" in intents or "git" in intents) and not anomaly:
        latest = str(git.get("latest_commit") or "n/a")
        blocks.append(
            f"**No drop to explain for run_day {run_day}**\n"
            f"`dim_customers` materialised **{rows_out:,}** of **{rows_in:,}** ingested rows "
            f"({drop_pct:+.1f}% vs baseline), which is within guardrails. "
            f"Latest change to `{TRANSFORM_SQL_PATH}` is `{latest}` by "
            f"**{git.get('latest_author') or 'n/a'}** and it does not add a row filter."
            + (f"\n```diff\n{str(git.get('diff_text') or '').strip()}\n```" if "git" in intents else "")
        )
    elif ("root" in intents or "git" in intents) and suspect:
        blocks.append(
            f"**Root cause**\n"
            f"Commit `{commit_hash}` by **{author}** changed `{TRANSFORM_SQL_PATH}`:\n"
            f"```diff\n{diff_text}\n```\n"
            f"That predicate removes every guest checkout (NULL `registration_date`) before it "
            f"reaches `dim_customers`. With NULLs at {null_rate:.2f}% vs {baseline_null:.2f}% baseline, "
            f"the transform emitted **{rows_out:,}** rows from **{rows_in:,}** ingested "
            f"({row_loss:,} rows silently filtered)."
        )
    elif "root" in intents or "git" in intents:
        blocks.append(
            f"**Root cause (unconfirmed)**\n"
            f"The transform emitted **{rows_out:,}** rows from **{rows_in:,}** ingested "
            f"({row_loss:,} rows filtered), but no recent commit to `{TRANSFORM_SQL_PATH}` adds a "
            f"row-dropping NULL filter. Check the deployed SQL and the upstream feed."
        )

    if "downstream" in intents:
        blocks.append(
            f"**Downstream blast radius**\n"
            f"- Impacted assets: **{assets}**\n"
            f"- Impacted jobs: {', '.join(str(j) for j in (lineage.get('impacted_jobs') or ['build_exec_mart']))}\n"
            f"- Upstream sources: {', '.join(str(u['upstream_table']) for u in (lineage.get('upstream_sources') or []))}\n"
            + (
                f"- `exec_revenue_dashboard` is reporting revenue off a customer base missing "
                f"{loss_pct:.1f}% of rows until the fix lands."
                if anomaly
                else "- No impact right now: the customer dimension is complete for this run day."
            )
        )

    if "rows" in intents:
        daily = query_all(
            """
            SELECT r.run_day, r.c AS raw_rows, COALESCE(d.c, 0) AS dim_rows
            FROM (SELECT run_day, COUNT(*) AS c FROM raw_users GROUP BY run_day) r
            LEFT JOIN (SELECT run_day, COUNT(*) AS c FROM dim_customers GROUP BY run_day) d
              ON d.run_day = r.run_day
            WHERE r.run_day BETWEEN ? AND ?
            ORDER BY r.run_day
            """,
            (max(1, run_day - 3), run_day),
        )
        detail = "\n".join(
            f"- Day {row['run_day']}: raw {int(row['raw_rows']):,} -> dim {int(row['dim_rows']):,}"
            for row in daily
        )
        blocks.append(f"**Row counts (Day {max(1, run_day - 3)} to Day {run_day})**\n{detail}")

    if "nulls" in intents:
        diag = session.call(
            "run_readonly_diagnostic_sql",
            query=(
                "SELECT run_day, COUNT(*) AS rows, "
                "SUM(CASE WHEN registration_date IS NULL THEN 1 ELSE 0 END) AS nulls, "
                "ROUND(100.0 * SUM(CASE WHEN registration_date IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS null_pct "
                f"FROM raw_users WHERE run_day BETWEEN {max(1, run_day - 2)} AND {run_day} "
                "GROUP BY run_day ORDER BY run_day"
            ),
        )
        series = diag.get("rows") or []
        detail = "\n".join(
            f"- Day {row['run_day']}: {row['null_pct']}% NULL "
            f"({int(row['nulls']):,} of {int(row['rows']):,})"
            for row in series
        )
        blocks.append(
            f"**NULL `registration_date` comparison**\n{detail}\n"
            f"14-day baseline: **{baseline_null:.2f}%**. Day {run_day} is "
            f"**{null_rate - baseline_null:+.2f}pp** above baseline."
        )

    if "logs" in intents:
        blocks.append(
            f"**Job telemetry**\n"
            f"- `{JOB_NAME}` run_day {run_day}: status **{status}**, rows_in **{rows_in:,}**, "
            f"rows_out **{rows_out:,}**, {logs.get('duration_sec', 0)}s\n"
            f"- Silent failure detected: **{logs.get('silent_failure')}** "
            f"({logs.get('dropped_rows', max(rows_in - rows_out, 0)):,} rows unaccounted for)"
        )

    if "fix" in intents and not anomaly:
        blocks.append(
            f"**No fix needed for run_day {run_day}** - the transform is healthy and every "
            f"ingested row reached `dim_customers`."
        )
    elif "fix" in intents:
        revert = f"`git revert {commit_hash}`" if suspect else "restore the last known-good transform"
        blocks.append(
            "**Safe remediation**\n"
            "```sql\n"
            "DELETE FROM dim_customers WHERE run_day = :run_day;\n\n"
            "INSERT INTO dim_customers (user_id, run_day, email, effective_reg_date)\n"
            "SELECT user_id, run_day, email, COALESCE(registration_date, created_at)\n"
            "FROM raw_users\n"
            "WHERE run_day = :run_day;\n"
            "```\n"
            f"Rollback: {revert}, re-run Day {run_day}, assert "
            f"`dim_customers` is within 1% of the {rows_in:,} ingested rows, then refresh "
            f"{assets}."
        )

    if "incident" in intents and incident:
        blocks.append(
            f"**Incident #{incident['incident_id']}** - {incident['severity']} "
            f"({incident['status']}) on `{incident['table_name']}` run_day {incident['run_day']}.\n"
            f"{incident['summary']}"
        )

    if not blocks:
        blocks.append(
            f"`dim_customers` currently holds **{rows_out:,}** rows for run_day {run_day} "
            f"against a {baseline_rows:,.0f} baseline. Ask me about the root cause, the "
            f"downstream impact, the git diff, or the exact NULL-rate comparison."
        )

    reply = "\n\n".join(blocks)
    return {
        "reply": reply,
        "tool_citations": session.citations,
        "mode": "offline",
        "intents": intents,
        "intent_source": routing["intent_source"],
        "intent_scores": routing["intent_scores"],
    }


# ---------------------------------------------------------------------------
# Live responder
# ---------------------------------------------------------------------------


def _history_messages(history: list[dict[str, Any]] | None) -> list[Any]:
    from langchain_core.messages import AIMessage, HumanMessage

    messages: list[Any] = []
    for item in history or []:
        role = str(item.get("role", "user"))
        content = str(item.get("content", ""))
        if not content.strip():
            continue
        messages.append(AIMessage(content=content) if role == "assistant" else HumanMessage(content=content))
    return messages


def _live_answer(message: str, history: list[dict[str, Any]] | None) -> dict[str, Any]:
    from langchain_core.messages import SystemMessage, ToolMessage
    from langchain_openai import ChatOpenAI

    session = _Session()
    llm = ChatOpenAI(model=COPILOT_MODEL, temperature=0.1).bind_tools(FORENSIC_TOOLS)
    messages: list[Any] = [SystemMessage(content=SYSTEM_PROMPT)]
    messages.extend(_history_messages(history))
    messages.append(_history_user(message))

    reply_text = ""
    try:
        for _ in range(6):
            response = llm.invoke(messages)
            messages.append(response)
            tool_calls = getattr(response, "tool_calls", None) or []
            if not tool_calls:
                reply_text = str(response.content or "").strip()
                break
            for call in tool_calls:
                name = call.get("name", "")
                args = call.get("args", {}) or {}
                output = session.call(name, **args)
                messages.append(
                    ToolMessage(
                        content=json.dumps(output, default=str),
                        tool_call_id=call.get("id", f"call-{len(session.citations)}"),
                    )
                )
    except Exception as exc:  # noqa: BLE001 - degrade to the deterministic engine
        fallback = _offline_answer(message)
        fallback["reply"] = (
            f"_Live agent unavailable ({exc}). Deterministic engine answer:_\n\n"
            + str(fallback["reply"])
        )
        fallback["mode"] = "offline-fallback"
        return fallback

    if not reply_text:
        reply_text = (
            "I gathered forensic evidence but could not synthesise a final answer. "
            f"Latest job status: {(session.outputs.get('logs') or {}).get('status', 'UNKNOWN')}."
        )

    routing = detect_intents_detailed(message)
    return {
        "reply": reply_text,
        "tool_citations": session.citations,
        "mode": "live",
        "intents": routing["intents"],
        "intent_source": routing["intent_source"],
        "intent_scores": routing["intent_scores"],
    }


def _history_user(message: str) -> Any:
    from langchain_core.messages import HumanMessage

    return HumanMessage(content=message)


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------


def answer_question(
    message: str,
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Chat entrypoint used by ``POST /chat`` and the Streamlit copilot tab."""
    clean = (message or "").strip()
    if not clean:
        return {
            "reply": "Ask me about pipeline health, the Day 15 drop, downstream impact, or the git diff.",
            "tool_citations": [],
            "mode": agent_mode(),
            "intents": [],
            "intent_source": "fallback",
            "intent_scores": {},
        }
    if is_live_mode():
        return _live_answer(clean, history)
    return _offline_answer(clean)


def suggested_prompts() -> list[str]:
    """Quick-prompt chips rendered by the UI."""
    return [
        "Why did dim_customers drop on Day 15?",
        "Which dashboards are impacted?",
        "Show me the exact git diff causing this",
        "Compare Day 15 null rate vs 14-day baseline",
        "What job telemetry did the pipeline emit?",
        "What is the safe fix and rollback plan?",
    ]


__all__ = [
    "answer_question",
    "detect_intents",
    "detect_intents_detailed",
    "similarity_intents",
    "suggested_prompts",
]
