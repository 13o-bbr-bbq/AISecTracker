# AISecTracker

**AISecTracker** is a knowledge management tool that automatically collects, classifies, and summarizes AI security papers from arXiv, exports them to Obsidian, and visualizes research trends on a Streamlit dashboard.

> Designed to help developers, researchers, and students navigate the complex landscape of AI security literature.

**[日本語版 README はこちら](docs/README.ja.md)**

---

## Features (Phase 1)

- **Paper Collection** — Fetch AI security papers and metadata via the arXiv API
- **Auto Classification** — Categorize papers using a supervised ML classifier trained on 15,000 labeled samples
- **LLM Summarization** — Generate structured summaries with Claude / GPT API
- **Obsidian Export** — Save summaries as Markdown files to a local Obsidian Vault
- **Time-Series Charts** — Visualize paper volume trends per category over time
- **Dashboard** — Integrated Streamlit UI for browsing and filtering papers

## Milestones

### Phase 1 — Core Features *(current)*

- [ ] arXiv API paper collection with metadata
- [ ] Supervised ML classifier (sentence-transformers + scikit-learn)
- [ ] LLM-based structured summarization (Claude API)
- [ ] Obsidian Vault export (Markdown with YAML front matter)
- [ ] Time-series line chart by category (Plotly)
- [ ] Streamlit dashboard
- [ ] Docker Compose + nginx deployment

### Phase 2 — Reading Support

- [ ] Difficulty score (beginner / intermediate / advanced)
- [ ] Prerequisite knowledge list (papers / concepts to read first)
- [ ] Inline terminology glossary
- [ ] Attack–Defense mapping (which defense counters which attack)
- [ ] RAG-based Q&A chat per paper
- [ ] Similar paper recommendations (Sentence Embedding)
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
┌─────────────────────────────────────────────────┐
│  Docker Compose                                 │
│                                                 │
│  ┌──────────┐    ┌────────────────────────────┐ │
│  │  nginx   │───▶│  Streamlit Dashboard       │ │
│  │ (proxy)  │    │  - Time-series charts      │ │
│  └──────────┘    │  - Paper browser           │ │
│                  └───────────┬────────────────┘ │
│                              │                  │
│                  ┌───────────▼────────────────┐ │
│                  │      PostgreSQL             │ │
│                  │  papers / classifications  │ │
│                  │  summaries / exports       │ │
│                  └───────────┬────────────────┘ │
│                              │                  │
│  ┌───────────────────────────▼────────────────┐ │
│  │  Pipeline (batch)                          │ │
│  │  collector → classifier → summarizer       │ │
│  │                        → obsidian_exporter │ │
│  └─────────────────────────────┬──────────────┘ │
└────────────────────────────────┼────────────────┘
                                 │ volume mount
                     ┌───────────▼──────────┐
                     │   Obsidian Vault     │
                     │  (local Markdown)    │
                     └──────────────────────┘

Claude API / OpenAI API ──▶ summarizer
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

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12 |
| Database | PostgreSQL |
| ORM / Driver | SQLAlchemy + psycopg2-binary |
| Paper Collection | `arxiv` library |
| Classifier | sentence-transformers + scikit-learn |
| LLM | Claude API (claude-sonnet-4-6) / OpenAI API |
| Dashboard | Streamlit + Plotly |
| Infrastructure | Docker Compose + nginx |
| External Storage | Obsidian (local Vault via volume mount) |

## Project Structure

```
AISecTracker/
├── docker-compose.yml
├── nginx/
│   └── nginx.conf
├── data/
│   ├── raw/                        # Raw data fetched from arXiv
│   ├── processed/                  # Classified and enriched data
│   └── legacy/                     # Existing 15,000 labeled papers (migration source)
├── src/
│   ├── pipeline/
│   │   ├── collector.py            # arXiv API collection
│   │   ├── classifier.py           # Inference with trained classifier
│   │   ├── summarizer.py           # LLM summarization
│   │   └── obsidian_exporter.py    # Obsidian Markdown export
│   ├── migration/
│   │   ├── category_mapping.py     # Old → new category mapping
│   │   └── migrate.py              # Migration script
│   ├── models/
│   │   └── classifier/             # Saved model artifacts
│   ├── db/
│   │   ├── schema.sql              # Table definitions
│   │   └── database.py             # DB connection and queries
│   └── dashboard/
│       ├── app.py                  # Streamlit entry point
│       └── components/
│           ├── timeseries.py       # Time-series chart
│           └── paper_list.py       # Paper list / browser
├── notebooks/
│   ├── 01_data_migration.ipynb     # Phase 0: existing data migration
│   └── 02_classifier_train.ipynb   # Classifier training and evaluation
├── obsidian_vault/                 # Docker volume mount point
├── config/
│   └── settings.yaml               # API keys, paths, thresholds
├── docs/
│   ├── README.ja.md                # Japanese README
│   ├── architecture.md             # Detailed architecture
│   └── category_taxonomy.md        # Category definitions and guidelines
├── CLAUDE.md
└── requirements.txt
```

## Setup

### Prerequisites

- Docker & Docker Compose
- Obsidian (installed locally)
- Claude API key or OpenAI API key

### Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/your-org/AISecTracker.git
cd AISecTracker

# 2. Configure settings
cp config/settings.yaml.example config/settings.yaml
# Edit settings.yaml: add API keys and Obsidian Vault path

# 3. Start all services
docker compose up -d

# 4. Open the dashboard
# http://localhost
```

### Initial Setup (data migration + classifier training)

```bash
# Place existing labeled data in data/legacy/, then:
docker compose exec pipeline python src/migration/migrate.py

# Train the classifier
docker compose exec pipeline jupyter nbconvert --to notebook \
  --execute notebooks/02_classifier_train.ipynb
```

## Development Roadmap

```
Phase 0  Migrate existing 15,000 papers to the new 6-category taxonomy
Phase 1  Train classifier on migrated data + implement core features
Phase 2  Reading support (difficulty score, Q&A chat, etc.)
Phase 3  Multi-source, citation network, community features
```

## License

MIT License
