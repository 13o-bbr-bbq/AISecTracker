# AISecTracker

**AISecTracker** is a knowledge management tool that automatically collects, classifies, and summarizes AI security papers from arXiv, and visualizes research trends on a Streamlit dashboard.

> Designed to help developers, researchers, and students navigate the complex landscape of AI security literature.

**[日本語版 README はこちら](docs/README.ja.md)**

---

## Features (Phase 1)

- **Paper Collection** — Fetch AI security papers and metadata via the arXiv API
- **LLM Classification** — Zero-shot categorization using the configured LLM provider (Claude / GPT / Gemini / Ollama)
- **LLM Summarization** — Generate structured Japanese summaries using full paper text (ar5iv HTML) or abstract fallback
- **Research Trends** — Time-series and category breakdown charts via Plotly
- **Dashboard** — Multi-page Streamlit UI (list view + detail view) with category/keyword filters
- **Basic Auth** — nginx-level HTTP Basic Authentication for the dashboard

## Milestones

### Phase 1 — Core Features *(current)*

- [x] arXiv API paper collection with metadata
- [x] LLM-based zero-shot classifier (no training required)
- [x] LLM-based structured summarization (ar5iv full-text + abstract fallback)
- [x] Multi-provider LLM support (Claude / GPT / Gemini / Ollama)
- [x] PostgreSQL storage for papers, classifications, and summaries
- [x] Time-series line chart by category (Plotly)
- [x] Multi-page Streamlit dashboard (list → detail)
- [x] Docker Compose + nginx with Basic Auth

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

## Architecture

```
arXiv API
    │
    ▼
┌────────────────────────────────────────────────┐
│  Docker Compose                                │
│                                                │
│  ┌──────────┐    ┌──────────────────────────┐  │
│  │  nginx   │───▶│  Streamlit Dashboard     │  │
│  │ (proxy + │    │  - Overview (charts)     │  │
│  │  Basic   │    │  - Papers (list + filter)│  │
│  │  Auth)   │    │  - Detail (full summary) │  │
│  └──────────┘    └────────────┬─────────────┘  │
│                               │                │
│                  ┌────────────▼─────────────┐  │
│                  │      PostgreSQL           │  │
│                  │  papers / classifications │  │
│                  │  summaries               │  │
│                  └────────────┬─────────────┘  │
│                               │                │
│  ┌────────────────────────────▼─────────────┐  │
│  │  Pipeline (batch)                        │  │
│  │  collector → classifier → summarizer     │  │
│  └──────────────────────────────────────────┘  │
└────────────────────────────────────────────────┘

LLM API (Claude / GPT / Gemini / Ollama) ──▶ classifier + summarizer
```

## Category Taxonomy

Papers are managed with one **Primary Category** and multiple optional **Secondary Tags**.

| # | Primary Category | Subcategories |
|---|-----------------|---------------|
| 1 | **Attacks** | Evasion / Poisoning / Extraction / Injection / Availability / Synthesis |
| 2 | **Defenses** | Robustness / Detection / Access Control / Reliability / Privacy & Unlearning |
| 3 | **AI Models & Architectures** | Language Models / Generative AI / Agentic Systems / Model Techniques |
| 4 | **Application Domains** | Security Ops / Physical Systems / Identity & Access / Media / Verticals |
| 5 | **Governance & Compliance** | Policy & Legal / Privacy / Supply Chain / Observability |
| 6 | **Research Infrastructure** | Dataset / Benchmark / Survey / Framework / General ML |

See [docs/category_taxonomy.md](docs/category_taxonomy.md) for the full taxonomy and classification guidelines.

## Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| Language | Python 3.12 | |
| Database | PostgreSQL | |
| ORM / Driver | SQLAlchemy + psycopg2-binary | |
| Paper Collection | `arxiv` library | Rate limit: 3 sec/request |
| Full-text Fetch | `httpx` + `beautifulsoup4` | ar5iv HTML; fallback to abstract |
| Classifier | LLM (zero-shot) | No training required |
| LLM | Claude / GPT / Gemini / Ollama | Provider selectable in settings.yaml |
| Dashboard | Streamlit + Plotly | Multi-page |
| Infrastructure | Docker Compose + nginx | Basic Auth enabled |

## Project Structure

```
AISecTracker/
├── docker-compose.yml
├── docker/
│   ├── nginx/
│   │   ├── Dockerfile
│   │   ├── nginx.conf          # Basic Auth + reverse proxy
│   │   └── entrypoint.sh       # Generates .htpasswd at startup
│   ├── pipeline/
│   │   └── Dockerfile
│   └── streamlit/
│       └── Dockerfile
├── config/
│   └── settings.yaml           # arXiv categories, LLM provider, batch size
├── data/
│   ├── raw/                    # Raw JSON fetched from arXiv
│   └── legacy/                 # Source data for Phase 0 migration
├── src/
│   ├── db/
│   │   └── database.py         # All DB models and operations
│   ├── pipeline/
│   │   ├── main.py             # Pipeline entry point (collect→classify→summarize)
│   │   ├── collector.py        # arXiv API fetching
│   │   ├── classifier.py       # LLM zero-shot classification
│   │   ├── summarizer.py       # LLM summarization
│   │   ├── llm_client.py       # Multi-provider LLM abstraction
│   │   └── paper_fetcher.py    # ar5iv full-text retrieval
│   ├── dashboard/
│   │   ├── app.py              # Top page (statistics overview)
│   │   └── pages/
│   │       ├── 1_Papers.py     # Paper list with filters
│   │       └── 2_Detail.py     # Paper detail view
│   ├── migration/
│   │   └── init_db.py          # DB schema initialization
│   └── utils/                  # Utility scripts (e.g. Redmine importer)
├── notebooks/
│   └── 01_data_migration.ipynb # Phase 0: legacy data migration
├── requirements/
│   ├── base.txt
│   ├── pipeline.txt
│   └── dashboard.txt
└── docs/
    ├── README.ja.md
    ├── architecture.md
    └── category_taxonomy.md
```

## Setup

### Prerequisites

- Docker & Docker Compose
- API key for at least one LLM provider (Claude / GPT / Gemini) — or a local Ollama instance

### Quick Start

**1. Clone the repository**
```bash
git clone https://github.com/your-org/AISecTracker.git
cd AISecTracker
```

**2. Configure environment variables**
```bash
cp .env.example .env
# Edit .env: set POSTGRES_PASSWORD, NGINX_USER, NGINX_PASSWORD, and your LLM API key
```

**3. Select LLM provider**

Edit `config/settings.yaml` and set `llm.provider` to one of: `anthropic` / `openai` / `gemini` / `ollama`

**4. Start all services**
```bash
docker compose up -d
```

**5. Initialize the database (first run only)**

PostgreSQL が起動してから実行してください（手順4の直後）。

```bash
docker compose run --rm pipeline python -m src.migration.init_db
```

**6. Open the dashboard**

Navigate to http://localhost and enter the credentials set in `NGINX_USER` / `NGINX_PASSWORD`.

### Run the pipeline (daily)

```bash
# Collect → Classify → Summarize
docker compose run --rm pipeline python -m src.pipeline.main
```

By default this fetches papers from the past `days_back` days (configured in `config/settings.yaml`, default: 2).
Duplicate papers are automatically skipped based on `arxiv_id`.

#### Recommended: host cron (daily at 9:00 AM)

```cron
0 9 * * * cd /path/to/AISecTracker && docker compose run --rm pipeline python -m src.pipeline.main >> logs/pipeline.log 2>&1
```

#### Irregular operation: fetching papers from further back

If you need to retrieve papers from more than `days_back` days ago (e.g. initial setup or gap recovery):

1. Edit `config/settings.yaml` and set `arxiv.days_back` to the desired number of days
2. Run the pipeline manually: `docker compose run --rm pipeline python -m src.pipeline.main`
3. Restore `arxiv.days_back` to `2` after the run

## Development Roadmap

```
Phase 0  Migrate existing papers to the new 6-category taxonomy
Phase 1  LLM-based pipeline (collect → classify → summarize) + dashboard + Docker  ← current
Phase 2  Reading support (difficulty score, Q&A chat, recommendations, etc.)
Phase 3  Multi-source, citation network, community features
```

## License

MIT License
