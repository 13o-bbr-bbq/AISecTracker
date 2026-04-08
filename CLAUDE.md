# CLAUDE.md

This file provides guidance for Claude Code when working in this repository.

## Project Overview

**AISecTracker** automatically collects, classifies, and summarizes AI security papers from arXiv, exports them to a local Obsidian Vault, and visualizes research trends on a Streamlit dashboard. The primary goal is to help developers, researchers, and students read and understand AI security literature more effectively.

## Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| Language | Python 3.12 | |
| Database | PostgreSQL | Do not use SQLite |
| ORM / Driver | SQLAlchemy + psycopg2-binary | |
| Paper Collection | `arxiv` library | Rate limit: 3 sec/request |
| Classifier | sentence-transformers + scikit-learn | Supervised; trained on 15,000 labeled papers |
| LLM | Claude API (claude-sonnet-4-6) | Summarization and structured output |
| Dashboard | Streamlit + Plotly | |
| Infrastructure | Docker Compose + nginx | |
| External Storage | Obsidian (local Vault) | Connected via Docker volume mount |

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

- `src/pipeline/collector.py` — arXiv API fetching only
- `src/pipeline/classifier.py` — inference only (no training logic)
- `src/pipeline/summarizer.py` — LLM API calls and structured output parsing
- `src/pipeline/obsidian_exporter.py` — Markdown file generation
- `src/db/database.py` — all DB operations; do not write raw SQL in other modules
- `src/migration/` — one-time migration scripts; do not touch after Phase 0

### General Rules

- Use type hints throughout
- Add `OBSIDIAN_VAULT_PATH` and all API keys to `config/settings.yaml`; never hardcode secrets
- Enforce a minimum 3-second interval between arXiv API requests
- On LLM API failure, log the error and skip; do not retry silently
- Use structured JSON output from the LLM; handle parse failures explicitly

### Obsidian Markdown Format

```markdown
---
title: "Paper Title"
arxiv_id: "2024.XXXXX"
authors: ["Author 1", "Author 2"]
published: "2024-01-15"
primary_category: "Attacks"
sub_category: "Poisoning"
secondary_tags: ["LLM", "RAG"]
difficulty: null  # implemented in Phase 2
---

## Overview

(LLM-generated summary in Japanese)

## Key Contributions

-

## Methodology

## Experiments & Results

## Links

- [arXiv](https://arxiv.org/abs/XXXXX)
- Implementation: (Papers with Code link — Phase 2)
```

### Docker / Infrastructure

- The stack must start with a single `docker compose up -d`
- PostgreSQL data must be persisted in a named volume
- Obsidian Vault path is configured via the `OBSIDIAN_VAULT_PATH` environment variable in `docker-compose.yml`
- Keep local and server deployments compatible; do not introduce local-only assumptions

## Development Phases

| Phase | Scope |
|-------|-------|
| Phase 0 | Migrate 15,000 existing papers from old 90-category taxonomy to new 6-category taxonomy |
| Phase 1 *(current)* | Core pipeline (collect → classify → summarize → export) + Streamlit dashboard + Docker |
| Phase 2 | Reading support: difficulty score, prerequisites, glossary, RAG Q&A, recommendations |
| Phase 3 | Multi-source, citation network, community features |

## Reference Documents

- [Architecture](docs/architecture.md)
- [Category Taxonomy](docs/category_taxonomy.md)
