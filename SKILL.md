---
name: govt-navigator-graphrag
description: GraphRAG navigator over official Indian government job notifications — cited Q&A, eligibility checking, and live job matching, running fully locally. Use when the user asks about Indian government jobs, exams, schemes, eligibility, deadlines, or fees from official notifications.
---

# Govt Navigator GraphRAG

A GraphRAG system that answers questions about Indian government jobs, exams, and schemes from official notifications — with citations, not guesses. It also checks a person's eligibility for each exam and lists the jobs they can still apply to.

## What it does

1. **Cited Q&A** — ask in plain language (age limits, last dates, fees, documents, eligibility rules). Answers carry `[n]` citations to the retrieved evidence and abstain when the documents do not contain the answer.
2. **Eligibility check** — give a date of birth, qualification, and category; get a per-exam verdict (ELIGIBLE / NOT_ELIGIBLE / CLOSED / UNKNOWN / RELAXATION_MAYBE) with reasons.
3. **Job matching** — lists open jobs the person is eligible for, with closing dates and days left. Closed jobs never show as open: a last-date classifier separates submission deadlines from fee-payment and modification-window dates.

## How it works (so the agent can explain it)

- Corpus: 9 official notification PDFs (IBPS PO + PwBD notice, IBPS Clerk, SBI PO, RBI Grade B, SSC CGL, SSC CHSL, RRB NTPC, UPSC CSE) — 1,184 chunks.
- Knowledge graph: 1,434 nodes / 2,064 edges, built from 6,658 entities and 2,375 relations extracted with free-tier LLMs.
- Retrieval is hybrid: local BGE-base dense search plus 2-hop graph facts. Generation uses rotating free-tier LLMs (Groq, z.ai, NVIDIA NIM) with automatic failover on daily limits.
- Measured: 15/16 on a labelled Q&A eval, 4/4 abstention probes, 15/15 gold-fact recall; guardrails 49/49.

## Requirements — read before running

Everything runs on the buyer's machine. Nothing runs on a server operated by the skill author. All services below are free tiers; no paid account is needed.

- Python 3.11 and git.
- About 2 GB free disk (BGE embedding model ~440 MB downloads on first use, plus the repo and a virtual environment).
- At least ONE free LLM key in `.env` (all free, no card):
  - `GROQ_API_KEY` — console.groq.com (recommended first)
  - `ZHIPU_API_KEY` — z.ai (GLM-4.7-Flash is permanently free)
  - `NVIDIA_API_KEY` — NVIDIA NIM (free developer account)
- `TAVILY_API_KEY` — only needed for the daily ingestion pipeline that fetches new notifications (tavily.com, free 1,000 credits/month). Not needed for Q&A, eligibility, or job matching on the bundled corpus.
- CPU-only machines: install CPU torch first (see Setup) — the default torch wheel is a ~2.5 GB CUDA build.

## Setup

```bash
git clone https://github.com/Sujal-Jain03/govt-navigator-graphrag
cd govt-navigator-graphrag
python -m venv .venv
# Windows: .venv\Scripts\activate — macOS/Linux: source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu   # CPU-only machines; skip on GPU machines
pip install -r requirements.txt
cp .env.example .env   # then fill in at least one LLM key (see above)
```

No build step is needed for Q&A: the prebuilt corpus ships in the repo (`processed_data/` — extraction results, graph, and the embedding index). The BGE model downloads automatically on the first query (~440 MB, one time).

## Usage

### Ask one question (no server needed)

```bash
python run_ask.py "What is the age limit for IBPS PO?"
```

Prints the answer with `[n]` citations, the model used, and whether it abstained. Exit code 2 means the question was blocked by guardrails (prompt injection / PII / empty / too long); exit code 3 means no LLM key is configured.

### Eligibility and job matching (Python)

```python
from datetime import date
from app.api.service import check_eligibility, list_jobs, list_exams

check_eligibility("Asha", date(2004, 5, 10), qualifications=["bachelor's degree"], category="General")
list_jobs("Asha", date(2004, 5, 10), qualifications=["bachelor's degree"])
list_exams()
```

### API + web UI (optional, human-facing)

```bash
python run_api.py          # FastAPI on http://localhost:8000
streamlit run ui/app.py    # Streamlit UI on http://localhost:8501
```

Or `docker compose up --build -d` for the containerised stack.

## Keeping the corpus fresh (optional)

New notifications are ingested by the daily pipeline (`python run_pipeline.py`), which discovers them with Tavily, extracts entities, and rebuilds the graph and index. It needs `TAVILY_API_KEY` plus LLM keys. Without it, the bundled corpus stays as-is.

## Limits — state these to the user

- The bundled corpus is 9 notifications from 2026, all closed as of November 2026. Job matching returns open jobs only after new notifications are ingested through the pipeline.
- India-specific: Indian government jobs, exams, and schemes only.
- Answers cite the retrieved chunks. If the graph and a chunk disagree, the chunk text is the authority.
- The skill never invents deadlines, fees, or eligibility rules. If the documents do not contain the answer, it says so instead of guessing.
- The daily pipeline and the Streamlit Cloud deployment are not part of this skill; the skill is the local engine.

## Troubleshooting

- `No LLM key configured` — put at least one of GROQ_API_KEY / ZHIPU_API_KEY / NVIDIA_API_KEY in `.env`. All three are free; the skill rotates between them automatically.
- First query is slow — the BGE model (~440 MB) downloads once, and the first embedding run takes a few minutes on CPU.
- `pip install` pulls a huge torch — install CPU torch first (see Setup).
- Windows-only files (`run_pipeline.bat`, Task Scheduler setup) are optional conveniences, not requirements.
