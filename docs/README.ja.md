[English](../README.md) | [日本語](README.ja.md)

![Release](https://img.shields.io/badge/release-2026.04-blue)
![License](https://img.shields.io/badge/License-MIT-%23326ce5)
![Python](https://img.shields.io/badge/Python-3.12-ffdd54)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-%23336791)
![Docker](https://img.shields.io/badge/Docker-%230db7ed)
![nginx](https://img.shields.io/badge/nginx-1.27-%23009639)
![Streamlit](https://img.shields.io/badge/Streamlit-1.41-%23FF4B4B)

# AISecTracker

AISecTracker は、AIセキュリティ分野の論文をarXivから自動収集・分類・要約し、Streamlitダッシュボードで研究動向を可視化する**ナレッジ管理ツール**です。

> 開発者・研究者・学生がAIセキュリティの知識を深め、論文読解をスムーズに行えることを目的としています。

---

## 概要

AISecTracker は **収集 → 分類 → 要約** の3ステージパイプラインをダッシュボードから直接起動します。arXivから論文を取得し、設定可能なキーワードでフィルタリングした後、LLMによるゼロショット推論で6カテゴリのAIセキュリティ分類体系に分類し、構造化された日本語サマリを生成します。

| 機能 | 説明 |
|:-----|:-----|
| **論文収集** | arXiv APIで論文・メタデータを取得。取得対象期間（days_back）を指定可能 |
| **キーワードプレフィルタ** | LLM処理前に非セキュリティ論文を除外。`cs.CR` は常にフィルタをバイパス |
| **LLM分類** | 設定したLLMプロバイダー（Claude / GPT / Gemini / Ollama）によるゼロショット分類 |
| **LLM要約** | ar5iv HTMLの全文またはアブストラクトをもとに構造化日本語サマリを生成 |
| **ダッシュボード** | 一覧・詳細・パイプライン操作・キーワード設定・フィルタ済み論文レビューの多ページUI |
| **Basic認証** | nginxによるHTTP Basic認証でダッシュボードを保護 |

---

## アーキテクチャ

```
arXiv API
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  Docker Compose                                             │
│                                                             │
│  ┌──────────┐    ┌───────────────────────────────────────┐  │
│  │  nginx   │───▶│  Streamlit ダッシュボード              │  │
│  │ (プロキシ│    │  ┌─────────────────────────────────┐  │  │
│  │ +Basic認証)   │  │  概要・論文・詳細               │  │  │
│  └──────────┘    │  │  収集・設定・フィルタ済み論文    │  │  │
│                  │  └─────────────────────────────────┘  │  │
│                  │                                        │  │
│                  │  パイプライン（オンデマンドのサブプロセス）│  │
│                  │  ┌─────────────────────────────────┐  │  │
│                  │  │  collector                       │  │  │
│                  │  │    ↓ キーワードフィルタ           │  │  │
│                  │  │  classifier（LLMゼロショット）    │  │  │
│                  │  │    ↓                             │  │  │
│                  │  │  summarizer（LLM + ar5iv）        │  │  │
│                  │  └─────────────────────────────────┘  │  │
│                  └──────────────┬────────────────────────┘  │
│                                 │                           │
│                  ┌──────────────▼────────────────────────┐  │
│                  │  PostgreSQL                            │  │
│                  │  papers · classifications · summaries  │  │
│                  │  keyword_filters · pipeline_runs       │  │
│                  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘

LLM API（Claude / GPT / Gemini / Ollama）──▶ 分類・要約
```

---

## ダッシュボードページ

| ページ | URL | 説明 |
|--------|-----|------|
| **🔒 Overview** | `/` | 総論文数・今月の論文数・要レビュー件数のメトリクスとトレンドグラフ |
| **📄 Papers** | `/Papers` | カテゴリ・キーワードフィルタ付き論文一覧（ページネーション・行番号・カラーバッジ）。論文選択でモーダル詳細を表示 |
| **🔍 Detail** | `/Detail` | Papers ページにリダイレクト。論文詳細はPapers一覧からモーダルで表示 |
| **📥 Collect** | `/Collect` | days_backを指定してパイプラインを起動。今回実行の結果と現在のDB実態を分けて表示 |
| **⚙️ Settings** | `/Settings` | キーワードフィルタの追加・有効化・無効化・削除 |
| **🚫 Filtered Papers** | `/Filtered_Papers` | キーワードフィルタで除外された論文の一覧。手動でアクティブに移動可能 |

---

## カテゴリ分類体系

論文は **Primary Category（1つ、必須）** と **Secondary Tags（複数可）** の2軸で管理します。

| # | Primary Category | サブカテゴリ |
|---|-----------------|------------|
| 1 | **Attacks** | Evasion / Poisoning / Extraction / Injection / Availability / Synthesis |
| 2 | **Defenses** | Robustness / Detection / Access Control / Reliability / Privacy & Unlearning |
| 3 | **AI Models & Architectures** | Language Models / Generative AI / Agentic Systems / Model Techniques |
| 4 | **Application Domains** | Security Ops / Physical Systems / Identity & Access / Media / Verticals |
| 5 | **Governance & Compliance** | Policy & Legal / Privacy / Supply Chain / Observability |
| 6 | **Research Infrastructure** | Dataset / Benchmark / Survey / Framework / General ML |

詳細は [category_taxonomy.md](category_taxonomy.md)（英語）を参照してください。

---

## 技術スタック

| カテゴリ | 技術 |
|---------|------|
| 言語 | Python 3.12 |
| DB | PostgreSQL 16 |
| ORM / ドライバ | SQLAlchemy + psycopg2-binary |
| 論文収集 | `arxiv` ライブラリ — リクエスト間隔: 3秒 |
| 全文取得 | `httpx` + `beautifulsoup4` — ar5iv HTML優先・アブストラクトフォールバック |
| 分類器 | LLMゼロショット — 学習不要 |
| LLM | Claude / GPT / Gemini / Ollama — `settings.yaml` でプロバイダー切替 |
| ダッシュボード | Streamlit 1.41 + Plotly |
| インフラ | Docker Compose + nginx — Basic認証付き |

---

## プロジェクト構成

```
AISecTracker/
├── docker-compose.yml
├── docker-compose.override.yml   # ローカル開発用オーバーライド（例: PostgreSQLポート公開）
├── docker/
│   ├── nginx/
│   │   ├── Dockerfile
│   │   ├── nginx.conf            # Basic認証 + リバースプロキシ
│   │   └── entrypoint.sh         # 起動時に .htpasswd を生成
│   └── streamlit/
│       └── Dockerfile            # ダッシュボードとパイプラインの依存を両方含む
├── config/
│   └── settings.yaml             # arXivカテゴリ・LLMプロバイダー・バッチサイズ等
├── data/
│   └── raw/                      # arXivから取得した生JSONデータ
├── src/
│   ├── db/
│   │   └── database.py           # 全DBモデルと操作
│   ├── pipeline/
│   │   ├── main.py               # エントリポイント — --days-back, --run-id 引数対応
│   │   ├── collector.py          # arXiv API収集 + キーワードフィルタ
│   │   ├── classifier.py         # LLMゼロショット分類
│   │   ├── summarizer.py         # LLM要約生成（ar5iv + アブストラクトフォールバック）
│   │   ├── llm_client.py         # 複数プロバイダー対応LLM抽象レイヤー
│   │   └── paper_fetcher.py      # ar5iv全文取得
│   ├── dashboard/
│   │   ├── app.py                # トップページ（統計概要）
│   │   └── pages/
│   │       ├── 1_Papers.py       # 論文一覧（フィルタ付き）
│   │       ├── 2_Detail.py       # 論文詳細
│   │       ├── 3_Collect.py      # パイプライン起動UI
│   │       ├── 4_Settings.py     # キーワードフィルタ管理
│   │       └── 5_Filtered.py     # フィルタ済み論文レビュー
│   └── migration/
│       └── init_db.py            # DBスキーマ初期化（フェーズ0）
├── requirements/
│   ├── base.txt
│   ├── pipeline.txt
│   └── dashboard.txt
└── docs/
    ├── README.ja.md              # このファイル
    ├── architecture.md
    └── category_taxonomy.md
```

---

## セットアップ

### 前提条件

- Docker / Docker Compose
- いずれか1つのLLM APIキー（Claude / GPT / Gemini）またはローカルのOllamaインスタンス

### 環境変数の設定

`.env.example` を `.env` にコピーして必要な値を設定してください。

```bash
cp .env.example .env
```

`.env` の主要な設定値：

```bash
# PostgreSQL
POSTGRES_PASSWORD=your-secure-password

# nginx Basic認証 — ダッシュボードへのログインに使用
NGINX_USER=admin
NGINX_PASSWORD=your-secure-password

# LLM APIキー — settings.yaml の llm.provider に合わせて1つだけ設定
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...
```

### LLMプロバイダーの選択

`config/settings.yaml` を編集して `llm.provider` を設定してください：

```yaml
llm:
  provider: anthropic   # anthropic | openai | gemini | ollama
  model: claude-sonnet-4-6
  max_tokens: 2048
```

**Ollama（ローカル）の追加設定:**

DockerコンテナからOllamaに接続するため、全インターフェースでListenさせる必要があります：

```bash
OLLAMA_HOST=0.0.0.0 ollama serve
```

`settings.yaml` の `ollama_base_url` は `localhost` ではなく `host.docker.internal` を指定してください：

```yaml
llm:
  provider: ollama
  model: llama3.2
  max_tokens: 2048
  ollama_base_url: http://host.docker.internal:11434
```

### 起動

```bash
docker compose up -d
```

初回起動時はDBスキーマの作成とデフォルトキーワードフィルタの投入が自動で行われます。

> **セキュリティ上の注意:** デフォルト設定では、ダッシュボードは HTTP（ポート80）+ Basic認証のみで提供されます。
> 認証情報はネットワーク上を平文で流れます。
> localhost 以外に公開する場合は、TLS終端リバースプロキシ（nginx + Let's Encrypt、Caddy、またはクラウドロードバランサー等）をスタックの前段に配置してください。

ブラウザで `http://localhost` を開き、`.env` で設定した `NGINX_USER` / `NGINX_PASSWORD` でログインしてください。

### 停止

```bash
docker compose down
```

---

## 論文の収集

パイプラインはダッシュボードの **Collect** ページから起動します。cronやCLIは不要です。

1. `http://localhost` を開く → **📥 Collect**
2. **Look-back period**（1〜30日）を設定
3. **▶ Fetch Papers** をクリック

ダッシュボードには取得件数・分類件数・要約件数のリアルタイム進捗と実行履歴が表示されます。

### 手動実行（任意）

```bash
docker compose exec streamlit python -m src.pipeline.main --days-back 7
```

---

## ロードマップ

```
Phase 0  既存論文を新6カテゴリ体系に移行                                    ✅ 完了
Phase 1  パイプライン（収集 → 分類 → 要約）+ ダッシュボード + Docker        ✅ 現フェーズ
Phase 2  読解サポート強化（難易度スコア・Q&Aチャット・レコメンド等）
Phase 3  マルチソース対応・引用ネットワーク・コミュニティ機能
```

### フェーズ2 — 読解サポート強化

- [ ] 難易度スコア（初心者 / 中級者 / 上級者）
- [ ] 前提知識リスト（先に読むべき論文・概念）
- [ ] 専門用語インライングロッサリー
- [ ] 攻撃・防御対応マップ
- [ ] RAGベースの論文Q&Aチャット
- [ ] 類似論文レコメンド
- [ ] Papers with Code連携（実装リポジトリリンク）
- [ ] カテゴリ別学習ロードマップ

### フェーズ3 — 拡張・コミュニティ

- [ ] 複数ソース対応（USENIX・IEEE・ACM・NeurIPS 等）
- [ ] 論文引用ネットワークのグラフ可視化
- [ ] 新着論文アラート（キーワード・著者・組織指定）
- [ ] 週次ダイジェスト自動生成
- [ ] チーム向け論文ディスカッション・アノテーション

---

## 謝辞

[arXiv](https://arxiv.org) のオープンアクセスAPIのご提供に感謝します。
本プロジェクトはarXiv APIを利用していますが、arXivによる推薦・提携関係はありません。

---

## ライセンス

MIT License
