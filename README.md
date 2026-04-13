[English](README.md) | [日本語](docs/README.ja.md)

![Release](https://img.shields.io/badge/release-2026.04-blue)
![License](https://img.shields.io/badge/License-MIT-%23326ce5)
![Python](https://img.shields.io/badge/Python-3.12-ffdd54)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-%23336791)
![Docker](https://img.shields.io/badge/Docker-%230db7ed)
![nginx](https://img.shields.io/badge/nginx-1.27-%23009639)
![Streamlit](https://img.shields.io/badge/Streamlit-1.41-%23FF4B4B)

# AISecTracker

AISecTracker is a **knowledge management tool** that automatically collects, classifies, and summarizes AI security papers from arXiv, and visualizes research trends on a Streamlit dashboard.

> Designed to help developers, researchers, and students navigate the complex landscape of AI security literature.

---

## Overview

AISecTracker runs a three-stage pipeline — **collect → classify → summarize** — triggered directly from the dashboard. Papers are fetched from arXiv, filtered by configurable keywords, classified into a 6-category AI security taxonomy using zero-shot LLM inference, and summarized into structured Japanese text.

| Feature | Description |
|:--------|:------------|
| **Paper Collection** | Fetch AI security papers and metadata via the arXiv API with configurable look-back period |
| **Keyword Pre-filter** | Filter non-security papers before LLM processing; `cs.CR` always bypasses the filter |
| **LLM Classification** | Zero-shot categorization using the configured LLM provider (Claude / GPT / Gemini / Ollama) |
| **LLM Summarization** | Generate structured Japanese summaries using full paper text (ar5iv HTML) or abstract fallback |
| **Dashboard** | Multi-page Streamlit UI — list, detail, pipeline control, keyword settings, filtered papers review |
| **Basic Auth** | nginx-level HTTP Basic Authentication for the dashboard |

---

## Architecture

```
arXiv API
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  Docker Compose                                             │
│                                                             │
│  ┌──────────┐    ┌───────────────────────────────────────┐  │
│  │  nginx   │───▶│  Streamlit Dashboard                  │  │
│  │ (proxy + │    │  ┌─────────────────────────────────┐  │  │
│  │  Basic   │    │  │  Overview · Papers · Detail     │  │  │
│  │  Auth)   │    │  │  Collect · Settings · Filtered  │  │  │
│  └──────────┘    │  └─────────────────────────────────┘  │  │
│                  │                                        │  │
│                  │  Pipeline (subprocess on demand)       │  │
│                  │  ┌─────────────────────────────────┐  │  │
│                  │  │  collector                       │  │  │
│                  │  │    ↓ keyword filter              │  │  │
│                  │  │  classifier (LLM zero-shot)      │  │  │
│                  │  │    ↓                             │  │  │
│                  │  │  summarizer (LLM + ar5iv)        │  │  │
│                  │  └─────────────────────────────────┘  │  │
│                  └──────────────┬────────────────────────┘  │
│                                 │                           │
│                  ┌──────────────▼────────────────────────┐  │
│                  │  PostgreSQL                            │  │
│                  │  papers · classifications · summaries  │  │
│                  │  keyword_filters · pipeline_runs       │  │
│                  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘

LLM API (Claude / GPT / Gemini / Ollama) ──▶ classifier + summarizer
```

---

## Dashboard Pages

| Page | URL | Description |
|------|-----|-------------|
| **🔒 Overview** | `/` | Metrics (total papers, this month, needs review) and trend charts |
| **📄 Papers** | `/Papers` | Paper list with category/keyword filters, pagination, and in-page detail modal |
| **🔍 Detail** | `/Detail` | Redirects to Papers; paper details open as a modal dialog from the Papers list |
| **📥 Collect** | `/Collect` | Trigger pipeline with days_back selector; shows latest run stats and current database totals |
| **⚙️ Settings** | `/Settings` | Manage keyword filter list (add / enable / disable / delete) |
| **🚫 Filtered Papers** | `/Filtered_Papers` | Review papers excluded by keyword filter; manually move to active pipeline |

---

## Category Taxonomy

Papers are managed with one **Primary Category** (required) and multiple optional **Secondary Tags**.

| # | Primary Category | Subcategories |
|---|-----------------|---------------|
| 1 | **Attacks** | Evasion / Poisoning / Extraction / Injection / Availability / Synthesis |
| 2 | **Defenses** | Robustness / Detection / Access Control / Reliability / Privacy & Unlearning |
| 3 | **AI Models & Architectures** | Language Models / Generative AI / Agentic Systems / Model Techniques |
| 4 | **Application Domains** | Security Ops / Physical Systems / Identity & Access / Media / Verticals |
| 5 | **Governance & Compliance** | Policy & Legal / Privacy / Supply Chain / Observability |
| 6 | **Research Infrastructure** | Dataset / Benchmark / Survey / Framework / General ML |

See [docs/category_taxonomy.md](docs/category_taxonomy.md) for the full taxonomy and classification guidelines.

---

## Tech Stack

| Category | Technology |
|----------|-----------|
| Language | Python 3.12 |
| Database | PostgreSQL 16 |
| ORM / Driver | SQLAlchemy + psycopg2-binary |
| Paper Collection | `arxiv` library — rate limit: 3 sec/request |
| Full-text Fetch | `httpx` + `beautifulsoup4` — ar5iv HTML; fallback to abstract |
| Classifier | LLM zero-shot — no training required |
| LLM | Claude / GPT / Gemini / Ollama — provider selectable in `settings.yaml` |
| Dashboard | Streamlit 1.41 + Plotly |
| Infrastructure | Docker Compose + nginx — Basic Auth enabled |

---

## Project Structure

```
AISecTracker/
├── docker-compose.yml
├── docker-compose.override.yml   # Local dev overrides (e.g. expose PostgreSQL port)
├── docker/
│   ├── nginx/
│   │   ├── Dockerfile
│   │   ├── nginx.conf            # Basic Auth + reverse proxy
│   │   └── entrypoint.sh         # Generates .htpasswd at startup
│   └── streamlit/
│       └── Dockerfile            # Includes both dashboard and pipeline dependencies
├── config/
│   └── settings.yaml             # arXiv categories, LLM provider, batch size
├── data/
│   └── raw/                      # Raw JSON fetched from arXiv
├── src/
│   ├── db/
│   │   └── database.py           # All DB models and operations
│   ├── pipeline/
│   │   ├── main.py               # Entry point — accepts --days-back, --run-id
│   │   ├── collector.py          # arXiv API fetching + keyword filter
│   │   ├── classifier.py         # LLM zero-shot classification
│   │   ├── summarizer.py         # LLM summarization (ar5iv + abstract fallback)
│   │   ├── llm_client.py         # Multi-provider LLM abstraction
│   │   └── paper_fetcher.py      # ar5iv full-text retrieval
│   ├── dashboard/
│   │   ├── app.py                # Top page (statistics overview)
│   │   └── pages/
│   │       ├── 1_Papers.py       # Paper list with filters
│   │       ├── 2_Detail.py       # Paper detail view
│   │       ├── 3_Collect.py      # Pipeline trigger UI
│   │       ├── 4_Settings.py     # Keyword filter management
│   │       └── 5_Filtered.py     # Filtered papers review
│   └── migration/
│       └── init_db.py            # DB schema initialization (Phase 0)
├── requirements/
│   ├── base.txt
│   ├── pipeline.txt
│   └── dashboard.txt
└── docs/
    ├── README.ja.md
    ├── architecture.md
    └── category_taxonomy.md
```

---

## Setup

### Prerequisites

- Docker / Docker Compose
- API key for at least one LLM provider (Claude / GPT / Gemini) — or a local Ollama instance

### Configure Environment Variables

Copy `.env.example` to `.env` and fill in the required values.

```bash
cp .env.example .env
```

Key variables in `.env`:

```bash
# PostgreSQL
POSTGRES_PASSWORD=your-secure-password

# nginx Basic Auth — used to log in to the dashboard
NGINX_USER=admin
NGINX_PASSWORD=your-secure-password

# LLM API keys — set only the one matching llm.provider in settings.yaml
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...
```

### Select LLM Provider

Edit `config/settings.yaml` and set `llm.provider`:

```yaml
llm:
  provider: anthropic   # anthropic | openai | gemini | ollama
  model: claude-sonnet-4-6
  max_tokens: 2048
```

**Ollama (local) additional setup:**

Ollama must listen on all network interfaces so the Docker container can reach it:

```bash
OLLAMA_HOST=0.0.0.0 ollama serve
```

Set `ollama_base_url` to `host.docker.internal` (not `localhost`) in `settings.yaml`:

```yaml
llm:
  provider: ollama
  model: llama3.2
  max_tokens: 2048
  ollama_base_url: http://host.docker.internal:11434
```

### Start

```bash
docker compose up -d
```

The database schema is created and default keyword filters are seeded automatically on first run.

> **Security note:** The default configuration serves the dashboard over HTTP (port 80) with Basic Auth only.
> Credentials are transmitted in plaintext on the network.
> For any deployment beyond localhost, place a TLS-terminating reverse proxy (e.g. nginx with Let's Encrypt, Caddy, or a cloud load balancer) in front of the stack before exposing it to the internet.

Open `http://localhost` in your browser and log in with the credentials set in `NGINX_USER` / `NGINX_PASSWORD`.

### Stop

```bash
docker compose down
```

---

## Collecting Papers

The pipeline is triggered from the **Collect** page in the dashboard — no cron job or CLI commands required.

1. Open `http://localhost` → **📥 Collect**
2. Set **Look-back period** (1–30 days)
3. Click **▶ Fetch Papers**

The dashboard shows real-time progress (collected / classified / summarized) and run history.

### Manual execution (optional)

```bash
docker compose exec streamlit python -m src.pipeline.main --days-back 7
```

---

## Roadmap

```
Phase 0  Migrate existing papers to the new 6-category taxonomy             ✅ done
Phase 1  Pipeline (collect → classify → summarize) + dashboard + Docker     ✅ current
Phase 2  Reading support (difficulty score, Q&A chat, recommendations, …)
Phase 3  Multi-source, citation network, community features
```

### Phase 2 — Reading Support

- [ ] Difficulty score (beginner / intermediate / advanced)
- [ ] Prerequisite knowledge list (papers / concepts to read first)
- [ ] Inline terminology glossary
- [ ] Attack–Defense mapping (which defense counters which attack)
- [ ] RAG-based Q&A chat per paper
- [ ] Similar paper recommendations
- [ ] Papers with Code integration (link to implementations)
- [ ] Category-based learning roadmap

### Phase 3 — Scale & Community

- [ ] Multi-source support (USENIX, IEEE, ACM, NeurIPS, etc.)
- [ ] Citation network graph visualization
- [ ] New paper alerts (by keyword, author, or organization)
- [ ] Weekly digest auto-generation
- [ ] Team discussion / annotation features

---

## Acknowledgements

Thank you to [arXiv](https://arxiv.org) for use of its open access interoperability.
This project uses the arXiv API but is not endorsed or affiliated with arXiv.

---

## License

MIT License
