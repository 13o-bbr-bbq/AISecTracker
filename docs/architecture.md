# Architecture

**[日本語版はこちら](architecture.ja.md)**

## System Overview

```
arXiv API
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│  Docker Compose                                         │
│                                                         │
│  ┌──────────────┐                                       │
│  │    nginx     │  Listens on port 80/443               │
│  │ (rev. proxy) │                                       │
│  └──────┬───────┘                                       │
│         │                                               │
│         ▼                                               │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Streamlit Dashboard                             │   │
│  │                                                  │   │
│  │  ┌──────────────────┐  ┌────────────────────┐   │   │
│  │  │ Time-series chart│  │ Paper browser      │   │   │
│  │  │ (Plotly)         │  │ Category filter    │   │   │
│  │  └──────────────────┘  └────────────────────┘   │   │
│  └──────────────────────────┬───────────────────────┘   │
│                             │                           │
│                             ▼                           │
│  ┌──────────────────────────────────────────────────┐   │
│  │  PostgreSQL                                      │   │
│  │                                                  │   │
│  │  papers | classifications | summaries | exports  │   │
│  └──────────────────────────┬───────────────────────┘   │
│                             │                           │
│  ┌──────────────────────────▼───────────────────────┐   │
│  │  Pipeline (batch)                                │   │
│  │                                                  │   │
│  │  collector → classifier → summarizer             │   │
│  │                        → obsidian_exporter       │   │
│  └──────────────────────────┬───────────────────────┘   │
└────────────────────────────┼────────────────────────────┘
                             │ volume mount
                 ┌───────────▼──────────────┐
                 │   Obsidian Vault         │
                 │   (local Markdown files) │
                 └───────────────────────────┘

Claude API / OpenAI API ──▶ summarizer
```

---

## Data Flow

### Normal Operation (ingesting new papers)

```
1. collector.py  (scheduled batch)
   arXiv API → fetch new papers (cs.CR, cs.LG, cs.CV, etc.)
       ↓
   Save raw JSON to data/raw/
       ↓
   Insert into papers table (deduplicated by arxiv_id)

2. classifier.py
   Fetch unclassified papers from DB
       ↓
   Encode title + abstract with sentence-transformers
       ↓
   Infer with trained scikit-learn model
       ↓
   Write primary_category + secondary_tags to classifications table

3. summarizer.py
   Fetch papers without summaries
       ↓
   Send abstract to Claude API (structured output mode)
       ↓
   Parse JSON response → write to summaries table

4. obsidian_exporter.py
   Fetch papers not yet exported
       ↓
   Render Markdown file with YAML front matter
       ↓
   Write to obsidian_vault/{primary_category}/
```

### Phase 0: Legacy Data Migration

```
data/legacy/  (old 90-category scheme, 15,000 papers)
       ↓
category_mapping.py  (defines old → new mapping)
       ↓
migrate.py  (auto-convert; flag ambiguous cases for review)
       ↓
Insert into papers + classifications tables
       ↓
notebooks/01_data_migration.ipynb  (manual review of flagged cases)
       ↓
notebooks/02_classifier_train.ipynb  (train classifier on migrated data)
```

---

## Database Schema

```sql
-- Core paper metadata
papers (
    id              SERIAL PRIMARY KEY,
    arxiv_id        VARCHAR UNIQUE NOT NULL,
    title           TEXT NOT NULL,
    abstract        TEXT,
    authors         JSONB,          -- ["Author 1", "Author 2"]
    published_at    DATE,
    updated_at      DATE,
    source          VARCHAR,        -- "arxiv"
    raw_data        JSONB,          -- full raw API response
    created_at      TIMESTAMP DEFAULT now()
)

-- Classification results
classifications (
    id                  SERIAL PRIMARY KEY,
    paper_id            INTEGER REFERENCES papers(id),
    primary_category    VARCHAR NOT NULL,   -- e.g. "Attacks"
    sub_category        VARCHAR,            -- e.g. "Poisoning"
    secondary_tags      VARCHAR[],          -- e.g. ["LLM", "RAG"]
    confidence          FLOAT,              -- classifier confidence score
    classified_by       VARCHAR,            -- "model_v1" | "manual"
    needs_review        BOOLEAN DEFAULT false,
    classified_at       TIMESTAMP DEFAULT now()
)

-- LLM-generated summaries
summaries (
    id              SERIAL PRIMARY KEY,
    paper_id        INTEGER REFERENCES papers(id),
    overview        TEXT,           -- Japanese summary
    contributions   JSONB,          -- bullet list of key contributions
    methodology     TEXT,
    results         TEXT,
    model_used      VARCHAR,        -- e.g. "claude-sonnet-4-6"
    created_at      TIMESTAMP DEFAULT now()
)

-- Obsidian export tracking
obsidian_exports (
    id              SERIAL PRIMARY KEY,
    paper_id        INTEGER REFERENCES papers(id),
    file_path       VARCHAR,        -- relative path within Vault
    exported_at     TIMESTAMP DEFAULT now()
)
```

---

## Docker Compose Services

| Service | Role | Port |
|---------|------|------|
| `nginx` | Reverse proxy to Streamlit | 80 / 443 |
| `streamlit` | Dashboard application | 8501 (internal) |
| `postgres` | Primary data store | 5432 (internal) |
| `pipeline` | Batch processing container | — |

### Volumes

| Volume | Purpose |
|--------|---------|
| `postgres_data` | PostgreSQL data persistence |
| `${OBSIDIAN_VAULT_PATH}` | Obsidian Vault bind mount |
| `./data` | Raw and processed paper data |
| `./src/models/classifier` | Trained model artifacts |

---

## Classifier Design

### Training Data

- 15,000 manually labeled papers (migrated from the old taxonomy in Phase 0)
- Input: `title + abstract` (English text)
- Label: Primary Category (6 classes)

### Model Pipeline

```
sentence-transformers (all-MiniLM-L6-v2)
    ↓ encode to 384-dim vector
scikit-learn classifier (SVM or LogisticRegression)
    ↓ predict
Primary Category + confidence score
```

### Confidence Thresholds

| Score | Action |
|-------|--------|
| ≥ 0.80 | Accept classification automatically |
| < 0.80 | Set `needs_review = true`; add to manual review queue |

---

## LLM Summarization

Claude API is called with a structured output instruction. Input is the abstract only (full-text PDF ingestion is out of scope until Phase 2).

### Expected JSON output

```json
{
  "overview": "3–5 sentence summary in Japanese",
  "contributions": ["Key contribution 1", "Key contribution 2"],
  "methodology": "Description of the proposed method in Japanese",
  "results": "Summary of experiments and results in Japanese"
}
```

On parse failure, log the error and mark the paper as `summary_failed`; do not retry automatically.
