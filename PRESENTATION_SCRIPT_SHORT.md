# Short Presentation Script — SentinelAI

**Deck:** `Ramesh_Totager_Internship_and_SentinelAI.pptx` (31 slides)
**Target length:** ~7 minutes speaking (1,091 spoken words at ~150 words/min) + Q&A
**If you have 4 minutes:** say only Slides 1, 12, 16, 20, 27, 29, 31.

*[Brackets are stage directions — do not say them.]*

---

## SLIDE 1 — Title

> Good morning. I'm Ramesh B Totager, CSE, BGMIT Mudhol, seat number 2LB23CS071.
>
> I did my internship at Pyspiders on **Generative AI with Python and SQL**, and I built a capstone project called **SentinelAI** — an AI watchdog for silent data failures: the kind where the job says SUCCESS and the data is still wrong.

## SLIDE 2 — Internship details

> The internship covered Python, SQL and Generative AI. Part one is what I learned; part two is what I built with it.

## SLIDE 3 — Divider

> First, the internship.

## SLIDE 4 — Three technologies, one skill set

> **Python to write the logic, SQL to store and query the data, Generative AI to make the system intelligent.** Three subjects, one problem — and my project uses all three together.

## SLIDE 5 — Objectives

> Four objectives: real Python skills, SQL and database design, the fundamentals of AI and Generative AI, and using AI as a working tool rather than as theory. That last one became the project.

## SLIDE 6 — Python

> Python went from variables and loops to functions, dictionaries and file handling, then to the data libraries. *[Gesture.]* This function loops over rows and totals them — simple, but that is exactly what processes a hundred thousand rows later.

## SLIDE 7 — From AI to Generative AI

> AI is systems doing tasks that need human intelligence. **Generative AI produces new content** — text, code, SQL — from patterns in training data. A model that can write SQL and explain what it found is exactly the copilot in my project.

## SLIDE 8 — SQL

> SQL gave me tables, keys, relationships, and queries. *[Gesture.]* This is a row count per day — trivial, and also the exact check that catches a silent drop.

## SLIDE 9 — Internship conclusion

> So: Python to write it, SQL to store it, Generative AI to explain it. Part two is the proof.

## SLIDE 10 — Divider

> Pipelines fail loudly with an error — that's easy. The hard case is when they fail **silently**. SentinelAI detects, investigates, and fixes.

## SLIDE 11 — The problem

> A pipeline cleans customers and feeds a dashboard. One morning it reports **SUCCESS** — and **37.6% of the customers have disappeared.** No error, no alert. Managers decide on wrong numbers, and nobody notices for days.
>
> That is a silent data failure: the program ran fine, the **data** went wrong.

## SLIDE 12 — The idea

> Think of it as a security guard for data. **Detect** — compare today against the last fourteen days. **Investigate** — an AI agent checks lineage, logs, code changes and the data. **Fix** — it drafts corrected SQL, and nothing happens until a human approves.

## SLIDE 13 — The demo story

> Days one to fourteen: about 100,000 rows a day, 12% guest checkouts. Day fifteen: a promotion pushes guests to 38% — and guests have no registration date. The same day, a developer pushes commit **a8f92c1**, a filter that drops rows with no registration date. Normally it removes almost nothing; on day fifteen it removes every guest.
>
> Result: **62,400 rows instead of 101,200** — and the job still says SUCCESS.

## SLIDE 14 — Detect

> Now the guardrail catches what SUCCESS hid: a **37.6% drop**, a **z-score of minus 27.8**, and the job status still SUCCESS. The job did nothing wrong. The data did.

## SLIDE 15 — Incident

> An incident opens by itself at **CRITICAL**, with a null rate of **38.34%** against a 12% baseline, and the downstream SLA is flagged at risk.

## SLIDE 16 — Recovery

> A human clicks Approve, day fifteen re-runs, and rows go from **62,400 back to 101,200** — matching input exactly. Recovery **CONFIRMED**, incident closed.

## SLIDE 17 — Architecture

> A **Streamlit** dashboard for charts, incidents, approvals and chat; a **FastAPI** backend exposing simulate, investigate, approve and chat; and inside it three engines — the statistical quality engine, the **LangGraph** agent, and the copilot — all on one **SQLite** database. Three engines, not three agents: the investigation is one agent in three stages. It runs on one laptop, installs with one `uv` command, no cloud account.

## SLIDE 18 — Tech stack

> Streamlit and Plotly, FastAPI, LangGraph and LangChain, pandas and Pydantic, SQLite, `uv` and `pytest` with 13 tests. **GPT-4o-mini is optional** — without a key everything still runs, offline.

## SLIDE 19 — Detection in detail

> Detection is statistics, not AI. Days one to fourteen sit near 100,000; day fifteen is **62,400**, **37.6% below the mean** → a **z-score of minus 27.8**, where normal is plus or minus three. Rules: a 15% row drop or z below minus three is CRITICAL, a 10-point jump in missing values, and duplicate IDs. The incident opens before anyone looks at a dashboard.

## SLIDE 20 — Investigation in detail

> Investigation is the AI part, deliberately limited: one agent, three stages — **gather evidence, rank causes, draft a fix** — using five forensic tools, and **all five are read-only.** It can look at the data; it can never change it.

## SLIDE 21 — The verdict

> The verdict: **96% a code change** — that filter, `AND registration_date IS NOT NULL`; **74% a data change** — guests at 38.3% made the filter destructive; **66% a process gap** — nobody compared rows in with rows out. It only blames a commit when the code really contains that filter.

## SLIDE 22 — The fix

> The key decision: **a human stays in control.** Agent proposes, human approves, day fifteen re-runs, rows are verified, and only then does the incident resolve. Before: 62,400 rows, incident open. After: 101,200, resolved. If verification fails, the old SQL is restored and the incident is marked **FIX_FAILED** — a bad fix is an incident, not a success.

## SLIDE 23 — Data Copilot

> The copilot has two modes. **Offline is the default** — no key, answers built from live SQL. **Live is optional** — with an OpenAI key the model picks its own tools and remembers the last twelve messages. In both modes it is read-only.

## SLIDE 24 — Safety

> Four rules: **read-only investigation**, even for custom SQL; a **human approval gate**; **verify before closing**; and it **works offline**. All of it covered by 13 automated tests.
>
> Above all four: **the machine proposes, the person decides.**

## SLIDE 25 — Wrap-up

> Three takeaways. **"SUCCESS" is not enough** — check the data, not the status. **Statistics plus an agent** — statistics says something broke, the agent says why. And **AI should suggest, humans should decide.**
>
> Next: real uploaded data, Slack and email alerts, schema and late-data checks, and real warehouses like BigQuery or Snowflake.

## SLIDE 26 — Thank you

> Thank you. If you remember three words: **detect, investigate, fix.** The code is on GitHub at the link on screen — I'm happy to take questions.

---

# Q&A — short answers

**Why SQLite?** One file, no setup, and it handles the 1.5 million rows in this demo. The database layer is separate, so it can point at Postgres or Snowflake.

**What if the AI is wrong?** It only proposes. Tools are read-only, a human approves, and the fix is verified — rows out must equal rows in — or it's rolled back and marked FIX_FAILED.

**Does it need an API key?** No. Offline is the default; the key only improves the wording.

**Is it just an AI wrapper?** No — detection is a fourteen-day mean and a z-score and needs no model. AI is only used for the investigation.

**How long did it take?** *[Fill in your own real answer.]*

---

# Delivery notes

- Pause after Slide 12's **37.6%** and Slide 27's **101,200**.
- Say each number once, clearly. Don't repeat it.
- Slide 23 is the safest one to rush if you're behind.
- Last line, memorised: **"Detect, investigate, fix."** Then stop.
