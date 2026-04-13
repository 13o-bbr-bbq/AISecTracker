# CLAUDE.md

This file provides guidance for Claude Code when working in this repository.

## Project Overview

**AISecTracker** automatically collects, classifies, and summarizes AI security papers from arXiv, and visualizes research trends on a Streamlit dashboard. The primary goal is to help developers, researchers, and students read and understand AI security literature more effectively.

## Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| Language | Python 3.12 | |
| Database | PostgreSQL | Do not use SQLite |
| ORM / Driver | SQLAlchemy + psycopg2-binary | |
| Paper Collection | `arxiv` library | Rate limit: 3 sec/request |
| Full-text Fetch | `httpx` + `beautifulsoup4` | ar5iv HTML preferred; abstract fallback |
| Classifier | LLM (zero-shot) | No ML training; use llm_client.py |
| LLM | Claude / GPT / Gemini / Ollama | Provider selected via config/settings.yaml |
| Dashboard | Streamlit + Plotly | Multi-page (app.py + pages/) |
| Infrastructure | Docker Compose + nginx | nginx has HTTP Basic Auth |

## Category Taxonomy

Papers are managed with one **Primary Category** (required) and multiple optional **Secondary Tags**.

### Primary Categories

```
1. Attacks
   - Evasion          # Adversarial examples, watermark breaking/bypassing
   - Poisoning        # Data poisoning, model poisoning, memory poisoning
   - Extraction       # Data/model/prompt extraction, stealing, leaking
   - Injection        # Prompt injection
   - Availability     # DoS, Sponge Examples, Rowhammer
   - Synthesis        # DeepFakes, Fake News, Steganography

2. Defenses
   - Robustness       # Against adversarial examples, poisoning
   - Detection        # Machine-generated text detection, watermarking, fingerprinting
   - Access Control   # Against prompt injection, extraction, leaking
   - Reliability      # Hallucination mitigation
   - Privacy & Unlearning

3. AI Models & Architectures
   - Language Models  # LLM, ALM, VLM, VLA
   - Generative AI    # Diffusion models, image generation
   - Agentic Systems  # AI Agents, RAG, MCP, AP2
   - Model Techniques # Quantization, MoE, Model Editing, XAI, Unlearning

4. Application Domains
   - Security Ops     # AI for security, threat intel, threat modeling, red-teaming
   - Physical Systems # Robot, UAV, automotive, hardware, BCI
   - Identity & Access# Biometrics, face recognition, IAM, NHI
   - Media            # Speech recognition, computer vision, XR
   - Verticals        # Military, education, retail, blockchain, quantum

5. Governance & Compliance
   - Policy & Legal   # AI governance, policy, legal frameworks
   - Privacy          # Privacy, NHI
   - Supply Chain     # Supply chain, BOM, DevSecOps
   - Observability

6. Research Infrastructure
   - Dataset
   - Benchmark
   - Survey
   - Framework
   - General ML/CV/NLP
```

### Classification Ambiguities

| Paper Type | Decision Rule |
|-----------|--------------|
| Hallucination | `Attacks/Injection` if proposing an attack vector; `Defenses/Reliability` if proposing a mitigation |
| Red-Teaming | `Attacks` if proposing new attack techniques; `Application Domains/Security Ops` if proposing a tool or evaluation framework |
| Privacy | `Attacks/Extraction` if attacking; `Governance/Privacy` if discussing regulation or protection policy |
| DeepFakes | `Attacks/Synthesis` if generating; `Defenses/Detection` if detecting |

See [docs/category_taxonomy.md](docs/category_taxonomy.md) for full guidelines.

## Coding Conventions

### Module Responsibilities

- `src/pipeline/collector.py` — arXiv API fetching + keyword filter; saves all papers to DB with `filtered_out` flag
- `src/pipeline/classifier.py` — LLM zero-shot classification via `llm_client.py`; skips `filtered_out=True` papers; no ML training logic
- `src/pipeline/summarizer.py` — LLM API calls and structured output parsing via `llm_client.py`; skips `filtered_out=True` papers
- `src/pipeline/llm_client.py` — multi-provider LLM abstraction (Anthropic / OpenAI / Gemini / Ollama)
- `src/pipeline/paper_fetcher.py` — ar5iv full-text fetch; abstract fallback
- `src/pipeline/main.py` — pipeline entry point; accepts `--days-back N` and `--run-id ID` CLI args; loops classify and summarize until all papers are processed (not just one batch); updates `pipeline_runs` table
- `src/db/database.py` — all DB operations; do not write raw SQL in other modules
- `src/migration/` — one-time migration scripts; do not touch after Phase 0
- `src/utils/` — standalone utility scripts (e.g. data importers)

### Dashboard Pages

| File | URL | Description |
|------|-----|-------------|
| `src/dashboard/app.py` | `/` | Statistics overview (metrics + charts) |
| `src/dashboard/pages/1_Papers.py` | `/Papers` | Paper list with category/keyword filters |
| `src/dashboard/pages/2_Detail.py` | `/Detail` | Redirects to Papers page; detail is shown as a modal dialog in Papers |
| `src/dashboard/pages/3_Collect.py` | `/Collect` | Trigger pipeline from dashboard; shows "Latest Run" stats and "Current Database State" in real time |
| `src/dashboard/pages/4_Settings.py` | `/Settings` | Keyword filter management (add/enable/disable/delete) |
| `src/dashboard/pages/5_Filtered.py` | `/Filtered_Papers` | Review papers excluded by keyword filter; move to active |

### Database Schema

| Table | Key Columns | Notes |
|-------|------------|-------|
| `papers` | `arxiv_id`, `filtered_out`, `filter_reason` | `filtered_out=True` skips classify/summarize |
| `classifications` | `paper_id`, `primary_category`, `sub_category`, `confidence`, `needs_review` | `needs_review=True` if confidence < 0.80 |
| `summaries` | `paper_id`, `overview`, `contributions`, `methodology`, `results` | Japanese structured summary |
| `keyword_filters` | `keyword`, `enabled` | Managed from Settings page; seeded with 31 defaults on first run |
| `pipeline_runs` | `status`, `days_back`, `collected_count`, `classified_count`, `summarized_count` | Tracks pipeline execution triggered from dashboard |

### Schema Management

- Call `migrate_tables()` (not `create_tables()`) on application startup — it runs `CREATE TABLE IF NOT EXISTS` for new tables and `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` for new columns on existing tables, then seeds `keyword_filters` defaults if empty.
- Do not use raw `ALTER TABLE` in application code outside of `migrate_tables()`.

### Keyword Filter

- Papers are filtered in `collector.py` after fetching, before insert.
- `cs.CR` (Cryptography and Security) always bypasses the keyword filter.
- Papers with no matching keyword → `filtered_out=True`, `filter_reason="No matching security keywords"`.
- Existing papers already in DB are never overwritten by the filter (manual unfilter decisions are preserved).
- Keywords are case-insensitive; matched against `title + abstract`.

### Pipeline Execution

- The pipeline is **not** started automatically on container startup.
- It is triggered from the **Collect** page (`/Collect`) in the dashboard.
- Internally, the dashboard calls `subprocess.Popen(["python", "-m", "src.pipeline.main", "--days-back", N, "--run-id", ID])`.
- To run manually: `docker compose exec streamlit python -m src.pipeline.main --days-back 7`
- `create_pipeline_run()` uses a PostgreSQL transaction-level advisory lock (`pg_try_advisory_xact_lock`) to prevent concurrent runs. It returns `None` if another run is already in progress; callers must handle `None`.
- Classify and summarize stages loop with `while n > 0:` until no unprocessed papers remain, so a single run always completes all pending papers regardless of `batch_size`.

### General Rules

- Use type hints throughout
- Store all API keys and configurable values in `config/settings.yaml` or `.env`; never hardcode secrets
- Enforce a minimum 3-second interval between arXiv API requests
- On LLM API failure, log the error and skip; do not retry silently
- Use structured JSON output from the LLM; handle parse failures explicitly
- Do not use `sentence-transformers` or `scikit-learn` for classification — the classifier uses LLM zero-shot only
- Dashboard language is **English** (paper titles, authors, and abstracts remain in their original language as fetched from arXiv)

### LLM Provider Selection

Provider is configured in `config/settings.yaml` under `llm.provider`:

```yaml
llm:
  provider: anthropic   # anthropic | openai | gemini | ollama
  model: claude-sonnet-4-6
  max_tokens: 1024
  # ollama_base_url: http://host.docker.internal:11434
```

Required environment variables per provider:

| Provider | Env var |
|---------|---------|
| `anthropic` | `ANTHROPIC_API_KEY` |
| `openai` | `OPENAI_API_KEY` |
| `gemini` | `GOOGLE_API_KEY` |
| `ollama` | *(none required; URL configured via `ollama_base_url` in settings.yaml)* |

**Ollama local setup notes:**
- Use `ollama_base_url: http://host.docker.internal:11434` (not `localhost`) so the Docker container can reach the host.
- Ollama must listen on all interfaces: start with `OLLAMA_HOST=0.0.0.0 ollama serve`.
- `docker-compose.override.yml` adds `extra_hosts: host.docker.internal:host-gateway` to the streamlit service so `host.docker.internal` resolves on Linux (Docker Desktop handles this automatically on Mac/Windows).

### Docker / Infrastructure

- The stack must start with a single `docker compose up -d`
- PostgreSQL data must be persisted in a named volume
- nginx uses HTTP Basic Auth; credentials are set via `NGINX_USER` and `NGINX_PASSWORD` in `.env`
- The `streamlit` service requires `env_file: .env` to receive LLM API keys
- `PYTHONPATH=/app` must be set in the `streamlit` service environment so `src.*` imports resolve correctly
- There is no Obsidian volume mount — summaries are stored in PostgreSQL only
- Keep local and server deployments compatible; do not introduce local-only assumptions
- `docker-compose.override.yml` is used for local development only; current entries: PostgreSQL port 5433 exposure, `extra_hosts: host.docker.internal:host-gateway` for Ollama access from the container; do not commit production settings there

### arXiv API Attribution

Per arXiv API terms of use, the dashboard must display:
> "Thank you to arXiv for use of its open access interoperability."

This is rendered in the footer of `app.py`. Do not use arXiv's name or logo in ways that imply endorsement.

## Development Phases

| Phase | Scope |
|-------|-------|
| Phase 0 | Migrate existing papers from old 90-category taxonomy to new 6-category taxonomy |
| Phase 1 *(current)* | Core pipeline (collect → classify → summarize) + Streamlit dashboard + Docker |
| Phase 2 | Reading support: difficulty score, prerequisites, glossary, RAG Q&A, recommendations |
| Phase 3 | Multi-source, citation network, community features |

## Reference Documents

- [Architecture](docs/architecture.md)
- [Category Taxonomy](docs/category_taxonomy.md)
