# Presentation Script — Generative AI with Python and SQL + SentinelAI

**Presenter:** Ramesh B Totager · USN 2LB23CS071 · CSE, BGMIT Mudhol
**Deck:** `Ramesh_Totager_Internship_and_SentinelAI_26slides.pptx` (26 slides)
**Target length:** ~17 minutes speaking (≈2,500 spoken words) + 3–5 minutes Q&A

This is a spoken script, not an essay. Read it a few times, then present from the slide titles only — do not memorise it word for word. Text in *[square brackets and italics]* is a stage direction, not something you say out loud.

---

## Timing at a glance

| Section | Slides | Words | Time | Running total |
|---|---|---|---|---|
| Opening | 1–2 | 158 | 1:03 | 1:03 |
| Part One — the internship | 3–9 | 607 | 4:02 | 5:05 |
| Part Two — SentinelAI | 10–16 | 644 | 4:18 | 9:23 |
| Architecture, detection, safety | 17–24 | 961 | 6:24 | 15:47 |
| Close | 25–26 | 154 | 1:02 | 16:49 |

(Times assume about 150 words per minute. If you speak faster, you land near 15 minutes; slower, near 19.)

**If you are running long (cut ~3 minutes):** shorten Slides 6, 7 and 8 to one sentence each (they are the "topics covered" slides), cut Slide 18 (tech stack) to two rows, and trim Slide 4 to its last paragraph. That gets you to roughly 14 minutes.

**If you have only 10 minutes:** keep Slides 1, 11, 12, 13, 14, 16, 17, 22, 24, 26 and say one sentence on each of the others. Never cut Slides 11, 13, 14, 21 or 22 — they are the story.

---

# OPENING

## SLIDE 1 — Title

> Good morning, everyone. My name is Ramesh B Totager, from the Computer Science and Engineering department at BGMIT, Mudhol. My university seat number is 2LB23CS071.
>
> Today I'm presenting my industry internship at Pyspiders on **Generative AI with Python and SQL** — and the capstone project I built during it, called **SentinelAI**.
>
> SentinelAI is best described in one line, and I'll come back to it: it is an **AI watchdog for silent data failures** — the kind of failure where the program reports SUCCESS and the data is still wrong.

*[Pause. Let the title sit for two seconds before advancing.]*

## SLIDE 2 — Internship details

> A quick summary before we start. The internship was an industry internship programme at Pyspiders, in the academic year 2026 to 2027, covering three things together: Python programming, SQL and relational databases, and Generative AI.
>
> My presentation has two parts. **Part one** is the internship — what I learned. **Part two** is the project — what I built with it. That is the structure for the next twenty minutes.

---

# PART ONE — THE INTERNSHIP

## SLIDE 3 — Section divider

> Let me start with the internship itself.

*[Advance quickly — dividers need one sentence, no more.]*

## SLIDE 4 — Three technologies, one skill set

> Modern software is built on three things, and the internship covered all three.
>
> **Python** is the language: it is what we use for automation, for data processing, and for AI development. **SQL** is how we store and retrieve structured data reliably — it is the difference between data that exists and data you can actually trust and query. And **Generative AI** is the newest layer: models that produce new content — text, code, summaries — from patterns they learned in training.
>
> The important point is that they are not three separate subjects. They solve three different parts of the same problem: **write the program, store the data, make the system intelligent.** My project in the second half uses all three in one system, and that is why I'm presenting them together.

## SLIDE 5 — Objectives

> The internship had four objectives.
>
> First, develop real Python skills — syntax, data structures, control flow — enough to write working scripts, not just read them. Second, understand SQL and relational database management: designing tables and writing queries that answer actual business questions. Third, learn the fundamentals of Artificial Intelligence and Generative AI — how models learn patterns, and where they are genuinely useful. And fourth, see how AI assists information processing and application development — using AI as a working tool rather than as theory.
>
> That fourth objective is the one that turned into the project.

## SLIDE 6 — Python

> The Python portion started with fundamentals: variables and data types, operators and expressions, conditionals, loops, and then functions, lists, dictionaries and file handling. Later we moved on to the libraries used for data and AI work.
>
> *[Gesture to the code panel.]* This small function is representative of the level: it loops over rows, adds up a total, and returns it. Nothing fancy — but control flow and functions are exactly what the project later uses to process a hundred thousand rows at a time.

## SLIDE 7 — From AI to Generative AI

> On the AI side, we started with the definition: Artificial Intelligence is about systems performing tasks that normally require human intelligence.
>
> **Generative AI** is the part of that which produces new content — text, code, images, summaries — based on patterns learned from training data. And large language models are the practical form of it: you give a prompt, the model predicts a useful continuation. With tools attached, it can also look things up and act on what it finds.
>
> So the flow is simple: training data gives patterns, the model turns a prompt into an output, and that output can be an answer, a summary, SQL, or an explanation. That last part — **a model that can produce SQL and explain what it found** — is exactly the copilot in my project.

## SLIDE 8 — SQL

> SQL covered the concepts you'd expect, and they matter: database, table, row, column; data types and primary keys; foreign keys and relationships; DDL for defining structure and DML for changing data; and then querying with SELECT, WHERE, ORDER BY and GROUP BY.
>
> *[Gesture to the query panel.]* This is a row count per day — group by day, count the rows, order by day. It looks trivial. It is also **the exact check that catches a silent drop** in my project: if the count for one day suddenly falls, that query is how you see it.

## SLIDE 9 — Internship conclusion

> To close part one. The internship gave me three complementary technologies: **Python to write the logic, SQL to store and query, and Generative AI to explain and decide.**
>
> Completing the training and applying it through practical exercises gave me a foundation for building data-driven and AI-enabled applications. Part two is the proof — one system that uses all three.

---

# PART TWO — CAPSTONE PROJECT: SENTINELAI

## SLIDE 10 — Section divider

> Part two is SentinelAI.
>
> Companies move data through pipelines every single day. Sometimes those pipelines break loudly and show an error — that is the easy case. The hard case is when they break **silently**: the job finishes, the status says SUCCESS, and the data inside is wrong.
>
> SentinelAI watches the data, notices when something looks wrong, finds out why, and suggests a fix that a human approves. Detect, investigate, fix.

## SLIDE 11 — The problem

> Let me make that concrete, because it sounds abstract until you see a number.
>
> Imagine a daily pipeline that cleans customer records and feeds a sales dashboard. One morning the job runs and reports **SUCCESS**. But when you look at the dashboard, **37.6% of the customers have disappeared.** No error. No alert. Nothing red anywhere.
>
> Three consequences follow. First, there is no error message to search for — the pipeline finished green and reported SUCCESS. Second, managers plan and make decisions on numbers that no longer include those customers, so the damage is already happening. Third, it gets found days later, by hand, when somebody happens to notice the dashboard looks wrong.
>
> That is a **silent data failure**: a failure no error message reports, because the program itself ran fine. It was the *data* that went wrong.
>
> SentinelAI exists to close exactly this gap — to check the data, not just the job status.

## SLIDE 12 — The idea

> Think of SentinelAI as a security guard for data. It works in three steps.
>
> **Detect.** After every pipeline run, it compares today's numbers against the previous fourteen days and raises an alert when something is unusual.
>
> **Investigate.** When an alert fires, an AI agent checks data flow, logs, recent code changes and the data itself to find the likely cause.
>
> **Fix.** It drafts corrected SQL together with a rollback plan — and applies nothing until a human clicks Approve.
>
> Detect, investigate, fix. The rest of the presentation walks through those three steps on one realistic failure.

## SLIDE 13 — The demo story

> To demonstrate it, I built a realistic scenario with simulated data. I'll tell it as a story, because the story is the point.
>
> **Days one to fourteen are normal.** About a hundred thousand customer rows a day, and twelve percent of them are guest checkouts.
>
> **Day fifteen is a weekend promotion.** The sale works: guest checkouts jump from twelve percent to about thirty-eight percent. And guests, by definition, have no registration date.
>
> **On the same day, a developer pushes commit a8f92c1.** It is described as a small fix: a filter that removes rows with no registration date. On any normal day that filter removes almost nothing. On day fifteen it removes every guest.
>
> **The result:** 62,400 rows instead of 101,200. Roughly forty thousand customers gone — and the job still reports **SUCCESS**.
>
> Two harmless things, one normal day, and one invisible disaster. That is exactly the situation SentinelAI is built to catch automatically.

## SLIDE 14 — Execution: detect

> Now the guardrail catches what SUCCESS hid.
>
> The dashboard shows a drop of **37.6%** in `dim_customers` against the fourteen-day baseline. The z-score of that drop is **minus 27.8** — and the status is still SUCCESS, which is the whole problem in one screenshot.
>
> The job did nothing wrong. The data did.

## SLIDE 15 — Execution: incident

> The incident opens itself — nobody has to notice it.
>
> Incident number one is raised at **CRITICAL** severity. The null rate in the affected column is **38.34%**, against a baseline of 12%. And the system immediately marks the downstream SLA **at risk**, because it knows which dashboards depend on this table.
>
> So within seconds of a bad run, there is a ticket, a severity, and a blast radius.

## SLIDE 16 — Execution: recovery

> A human reviews that diff and clicks Approve. Then the pipeline re-runs day fifteen.
>
> Rows go from **62,400 back to 101,200** — they match the input exactly. The guardrails pass on the re-run, and the recovery is marked **CONFIRMED**, so the incident closes.
>
> One click, and the missing customers are back.

# ARCHITECTURE, METHOD AND SAFETY

## SLIDE 17 — Architecture

> Now the architecture, from left to right.
>
> On the left is the **Streamlit dashboard** — charts, incidents, the Approve button and the chat. It talks to a **FastAPI backend**, which exposes endpoints to simulate, investigate, approve and chat. Inside the backend are the **three engines**: the quality engine for the fourteen-day statistical checks, the LangGraph agent that finds the root cause, and the Data Copilot. Three engines, not three agents — the investigation itself is a single agent that runs three stages. All of them read and write one **SQLite** database that holds the data, metrics, incidents and chat history.
>
> And the constraint I set myself: the whole thing runs on one laptop, installs with one command using `uv`, and needs no cloud account.

## SLIDE 18 — Tech stack

> Quickly, the tools and why.
>
> Streamlit with Plotly for the dashboard, because it gives an interactive web app written in pure Python. FastAPI for the backend, because it is fast and documents itself. LangGraph and LangChain for the agent, because they are built for a step-by-step tool-using loop. **GPT-4o-mini is optional** — without a key the project runs fully offline. SQLite for storage, because there is no setup, it is one file, and it handles the 1.5 million rows in this demo. pandas and Pydantic for data handling and validated reports. And `uv` plus `pytest` for one-command setup and 13 automated tests.

## SLIDE 19 — Step 1: detect, in detail

> Back to detection, because this is where the intelligence actually is — and it is not AI, it is statistics.
>
> The chart is customer rows per day for days one to fifteen. Days one to fourteen sit close to the hundred-thousand line. Day fifteen drops to **62,400**, which is **37.6% below the fourteen-day mean**.
>
> SentinelAI converts that into a **z-score of minus 27.8**. Normal variation sits within plus or minus three. Minus twenty-seven is not noise — it is not a bad day, it is a broken pipeline.
>
> Three checks run after every run: a row drop of fifteen percent or more, or a z-score below minus three, raises CRITICAL; a jump in missing values of more than ten points; and duplicate customer IDs. On day fifteen the row-drop rule fires and the incident is created automatically — before anyone opens the dashboard.

## SLIDE 20 — Step 2: investigate

> Investigation is the AI part, and I deliberately limited what the AI is allowed to do.
>
> It is a single LangGraph agent, deliberately not a swarm of agents, and it runs three fixed stages: **gather evidence, rank the causes, draft a safe fix.** Each stage is its own node with its own job, but they share one state and produce one audited trace. To gather evidence it has **five forensic tools** — lineage, which tells it where data comes from and which dashboards consume it; the profiler, for row counts and missing values against the fourteen-day normal; job logs, for status and rows in versus rows out; git diff, for recent code changes; and safe SQL for custom queries.
>
> Every one of those five is **read-only**. The investigation can look at the data, but it can never change the data it is inspecting. That is a design decision, not a detail.

## SLIDE 21 — The verdict

> And here is the verdict it produces — ranked, scored, and evidenced.
>
> **Cause one, 96%: a code change.** Commit a8f92c1 added a filter that drops every guest checkout. *[Point to the red line.]* That is the line: `AND registration_date IS NOT NULL`.
>
> **Cause two, 74%: a data change.** The sale pushed missing registration dates from twelve to 38.3%, which is what made that filter so destructive.
>
> **Cause three, 66%: a process gap.** Nothing compared rows in with rows out, which is why the job still reported SUCCESS.
>
> Notice the honesty in that ranking. The agent only blames a commit if the code really contains such a filter — it checks rather than assumes. And on a healthy day, it reports that nothing is wrong.

## SLIDE 22 — Step 3: fix

> Step three is the fix, and this is the most important design decision in the project: **a human stays in control.**
>
> The flow is: the agent proposes SQL. A human clicks Approve. Day fifteen re-runs. The rows are verified. Only then does the incident resolve. You cannot approve before the investigation is finished — the button isn't available.
>
> Before the fix: 62,400 rows delivered, incident open. After: 101,200 rows, matching input exactly, incident resolved.
>
> And if verification had failed? The old SQL is put back automatically and the incident is marked **FIX_FAILED** instead of being quietly closed. A bad fix is treated as an incident, not as a success.

## SLIDE 23 — Data Copilot

> One more capability: the **Data Copilot** — asking the data questions in plain English.
>
> The question here is "why did `dim_customers` drop on day fifteen?" The answer names commit a8f92c1, explains that with 38.3% guest checkouts about 38,800 rows were silently dropped, and states that 62,400 of 101,200 arrived. Underneath, it lists the tools it used — git diff, job logs, profiler — so the reasoning is auditable.
>
> There are two modes. **Offline is the default**: no API key, keyword understanding, and answers built from live database queries. **Live mode is optional**: with an OpenAI key, the model chooses its own tools, writes natural answers, and remembers the last twelve messages.
>
> In both modes it is **read-only**. The chatbot can answer questions about the data; it can never change it.

## SLIDE 24 — Safety

> Because this system can change data, safety had to be a first-class feature, not a disclaimer. Four rules.
>
> **One: read-only investigation.** The tools can only read, and even custom SQL runs on a database connection that cannot write.
>
> **Two: a human approval gate.** No fix without a completed investigation and an explicit Approve click.
>
> **Three: verify before closing.** An incident closes only when the output rows match the rows that came in.
>
> **Four: it works offline.** Same tools, same checks, no API key and no AI cost — so the demo can never fail because of a network or a quota.
>
> All of it is covered by **13 automated tests**: detect, investigate, approve and verify.
>
> One rule sits above all four: **the machine proposes, the person decides.**

# CLOSE

## SLIDE 25 — Wrap-up

> So, what I'm taking away.
>
> **First: "SUCCESS" is not enough.** Data can be wrong while the job runs perfectly — so you have to check the data itself, not just the status.
>
> **Second: statistics plus an AI agent.** The statistical check tells you *that* something broke; the agent tells you *why*. Together, the cause is found in seconds instead of hours.
>
> **Third: AI should suggest, humans should decide** — especially when data is being changed.
>
> For future work, four directions: let users upload their own CSV and check real files instead of demo data; send Slack and email alerts when an incident opens; add more checks such as schema changes and late-arriving data; and connect to real warehouses like BigQuery, Snowflake or Postgres.

## SLIDE 26 — Thank you

> Thank you for listening. If you remember three words, they are: **detect, investigate, fix.**
>
> The full code is on GitHub at the link on the screen. I'm happy to take questions.

---

# Q&A PREPARATION

Answer in two or three sentences, then stop. Short answers sound confident; long ones sound like guessing.

**"Why SQLite instead of a real database?"**
> Because the goal was a demo that runs on any laptop with no setup — one file, no server. The design isn't tied to it: the quality engine and the agent talk to the database through a small layer, so the same code can point at Postgres or Snowflake.

**"What if the AI gets the cause wrong?"**
> It only proposes. The agent can't change anything, its tools are read-only, and any fix needs a human to approve it. Then the fix is verified — rows out must equal rows in — before the incident can close. If verification fails, the old SQL is restored and the incident is marked FIX_FAILED.

**"Does this need an API key or cost money to run?"**
> No. Offline mode is the default and covers the whole demo: same statistical checks, same five tools, answers generated from live SQL queries. The OpenAI key only upgrades the wording and lets the model choose its own tools.

**"Is this just an AI wrapper?"**
> No — the detection is plain statistics, a fourteen-day mean and a z-score, and it works without any model. The AI is only used for the investigation, where you need to reason across lineage, logs, git history and data at once. That's where a model genuinely adds value.

**"How is this different from existing tools like Great Expectations or Monte Carlo?"**
> Tools like Great Expectations are excellent at *detecting* a failed expectation. The gap SentinelAI targets is the step after detection: automatically correlating a data anomaly with recent code changes to produce a ranked root cause, a reviewable SQL fix and a documented rollback — with a human approval step.

**"How long did it take, and what was hardest?"**
> *[Fill in your own real answer.]* The hardest technical part was making the investigation safe: giving the agent enough access to find a real cause while guaranteeing it cannot write. The hardest design part was deciding what the agent should *not* be allowed to do.

**"Why a z-score instead of a fixed threshold?"**
> Because data volume naturally moves — weekends, promotions, growth. A fixed number either fires constantly or misses real drops. The z-score compares the drop to that table's own fourteen-day variation, so the same rule works for a table with a hundred rows and one with a hundred thousand. There is also a simple percentage threshold as a second, explainable rule.

**"What happens with real, messy data?"**
> That is the first item in future work: replacing simulated data with uploaded CSVs and real warehouse tables. The checks are already expressed generically — per table, per day, against that table's own baseline — so it's a matter of pointing them at real sources and handling schema variation.

---

# DELIVERY NOTES

1. **Time yourself twice.** The story slides (11–16) are where you will naturally speed up. Slow down there — the numbers are the argument.
2. **Say the numbers once, clearly.** 101,200 → 62,400. 37.6%. z minus 27.8. 96%. Commit a8f92c1. Don't re-explain a number you already said; let it land.
3. **Don't read the slides.** Every slide has a title plus a picture or a number. Your job is to say what the picture does *not* say — the cause and the consequence.
4. **Pause after Slide 11's "37.6%"** and after Slide 22's "101,200". Those are the two moments the audience should feel.
5. **Slide 18 (tech stack) is the safest slide to rush.** If time is short, name the layers and move on.
6. **If the demo is live:** run the sequence first, keep it at the healthy-baseline state before you start, and have these screenshots open in a second window as a fallback. Do not debug in front of the audience — switch to screenshots and keep talking.
7. **Last line, memorised:** "Detect, investigate, fix." Then stop talking and invite questions.
