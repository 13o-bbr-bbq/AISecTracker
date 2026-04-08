# Category Taxonomy

**[日本語版はこちら](category_taxonomy.ja.md)**

AISecTracker manages papers with one **Primary Category** (required, mutually exclusive) and multiple optional **Secondary Tags**.

## Design Rationale

Academic papers often have multiple contributions, making a perfectly MECE single-category taxonomy impractical. We address this with a two-axis model:

- **Primary Category** — assigned based on the paper's *main* contribution; this is the target label for the classifier.
- **Secondary Tags** — additional relevant topics; used for search and filtering.

---

## Primary Categories

### 1. Attacks

Papers whose main contribution is an offensive technique targeting AI systems.

| Subcategory | Description | Example legacy categories |
|-------------|-------------|--------------------------|
| Evasion | Causing model misclassification; defeating watermarks | Attacks (Adversarial Examples), Attacks (Breaking Watermarking), Attacks (Bypassing Watermark) |
| Poisoning | Corrupting training data, models, or memory | Attacks (Data Poisoning), Attacks (Model Poisoning), Attacks (Memory Poisoning) |
| Extraction | Stealing models, data, or prompts | Attacks (Data Extraction), Attacks (Model Extraction), Attacks (Prompt Extraction), Attacks (Prompt Stealing), Attacks (Prompt Leaking) |
| Injection | Executing unauthorized instructions via prompts | Attacks (Prompt Injection) |
| Availability | Denying service or exhausting compute resources | Attacks (DoS), Attacks (Sponge Examples), Attacks (Rowhammer) |
| Synthesis | Generating deceptive content | DeepFakes, Fake News, Steganographic |

**Ambiguous cases:**
- `Hallucination` as an attack vector → `Attacks/Injection`
- `Red-Teaming` focused on discovering new attack techniques → `Attacks`

---

### 2. Defenses

Papers whose main contribution is a protective or hardening technique for AI systems.

| Subcategory | Description | Example legacy categories |
|-------------|-------------|--------------------------|
| Robustness | Hardening against adversarial examples and poisoning | Defense (Adversarial Examples), Defense (Data Poisoning), Defense (Model Poisoning), Defense (Rowhammer), Defense (Sponge Examples), Defense (Model Merge) |
| Detection | Detecting machine-generated content; watermarking; fingerprinting | Defense (Machine-Generated Text Detection), Defense (Watermarking), Fingerprinting |
| Access Control | Blocking unauthorized prompt/data/model access | Defense (Prompt Injection), Defense (Prompt Leaking), Defense (Prompt Stealing), Defense (Data Extraction), Defense (Model Extraction) |
| Reliability | Mitigating hallucinations; improving output trustworthiness | Defense (Hallucination) |
| Privacy & Unlearning | Protecting personal data; machine unlearning | Defense (Data Extraction), Unlearning |

---

### 3. AI Models & Architectures

Papers proposing new models, architectures, or training techniques — without a primary security framing.

| Subcategory | Description | Example legacy categories |
|-------------|-------------|--------------------------|
| Language Models | LLMs, audio, vision-language, vision-language-action models | LLM, ALM, VLM, VLA |
| Generative AI | Diffusion models, image generators | Diffusion model, Image generator |
| Agentic Systems | AI agents, RAG, tool use, external protocols | AI Agents, RAG, MCP, AP2 |
| Model Techniques | Optimization, interpretability, editing | LLM Quantization, MoE, Model Editing, XAI, Unlearning, LLM-as-a-judge |

---

### 4. Application Domains

Papers applying AI to a specific domain where the main contribution is the application or evaluation rather than a new attack/defense.

| Subcategory | Description | Example legacy categories |
|-------------|-------------|--------------------------|
| Security Ops | AI-driven security operations | AI for security, Threat Intelligence, Threat Modeling, Red-Teaming (tool/framework focus) |
| Physical Systems | AI for physical or embedded systems | Robot, UAV, Automotive, Hardware, Brain-Computer Interfaces |
| Identity & Access | Authentication and identification systems | Biometrics, Face Recognition, IAM, NHI |
| Media | AI applied to media processing | Speech Recognition, General (Computer Vision), XR (VR, MR, AR) |
| Verticals | Industry-specific applications | Military, Education, Automated Retail, Blockchain, Quantum Computation |

---

### 5. Governance & Compliance

Papers focused on AI policy, regulation, ethics, or infrastructure governance.

| Subcategory | Description | Example legacy categories |
|-------------|-------------|--------------------------|
| Policy & Legal | AI regulation, law, ethics guidelines | AI Governance, Policy, Legal |
| Privacy | Privacy frameworks and data protection | Privacy |
| Supply Chain | Software supply chain and infrastructure management | Supply Chain, BOM, DevSecOps, Blockchain (governance focus) |
| Observability | Monitoring, accountability, transparency | Observability, Organization theory |

---

### 6. Research Infrastructure

Papers whose main contribution is a dataset, benchmark, survey, or general-purpose framework.

| Subcategory | Description | Example legacy categories |
|-------------|-------------|--------------------------|
| Dataset | New dataset construction and release | Dataset |
| Benchmark | Evaluation methodology and scoring | Benchmark |
| Survey | Systematic literature reviews | Survey |
| Framework | General-purpose libraries and toolkits | Framework |
| General ML/CV/NLP | Foundational research without direct security relevance | General (Machine Learning), General (Computer Vision), General (Text classifier) |

---

## Classification Decision Tree

```
What is the paper's main contribution?
│
├─ A new offensive / attack technique
│   └─ → Attacks (pick subcategory by attack surface)
│
├─ A new defensive / detection technique
│   └─ → Defenses (pick subcategory by protection target)
│
├─ A new model or architecture (no primary security framing)
│   └─ → AI Models & Architectures
│
├─ Applying AI to a specific domain (application > attack/defense)
│   └─ → Application Domains
│
├─ Policy, law, ethics, or supply chain governance
│   └─ → Governance & Compliance
│
└─ Dataset, benchmark, survey, or general-purpose tool
    └─ → Research Infrastructure
```

---

## Ambiguous Category Mapping

| Topic | Rule |
|-------|------|
| Hallucination | `Attacks/Injection` if exploiting; `Defenses/Reliability` if mitigating |
| Red-Teaming | `Attacks` if discovering new techniques; `Application Domains/Security Ops` if building evaluation tools |
| Privacy | `Attacks/Extraction` if attacking; `Governance & Compliance/Privacy` if policy/regulation focus |
| DeepFakes | `Attacks/Synthesis` if generating; `Defenses/Detection` if detecting |

---

## Secondary Tags

Secondary tags can be freely combined regardless of the Primary Category.

**Model types:** `LLM` `VLM` `VLA` `ALM` `Diffusion` `GAN` `Agent` `RAG`

**Attack types:** `Adversarial Examples` `Data Poisoning` `Model Poisoning` `Prompt Injection` `Hallucination` `DeepFakes` `Watermark` `DoS`

**Defense types:** `Robustness` `Watermarking` `Fingerprinting` `Unlearning` `Differential Privacy`

**Application domains:** `Automotive` `Military` `Healthcare` `Education` `Biometrics` `Face Recognition` `Speech` `XR`

**Research types:** `Survey` `Benchmark` `Dataset` `Red-Teaming`

**Other:** `Privacy` `Supply Chain` `Blockchain` `Quantum` `XAI` `MCP` `NHI`

---

## Legacy Category Migration

The detailed mapping from the old 90-category scheme to the new taxonomy is defined in `src/migration/category_mapping.py`.
Migration procedures are documented in `notebooks/01_data_migration.ipynb`.
