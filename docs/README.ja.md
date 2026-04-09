# AISecTracker

**[English README](../README.md)**

**AISecTracker** は、AIセキュリティ分野の論文をarXivから自動収集・分類・要約し、Streamlitダッシュボードで研究動向を可視化するナレッジ管理ツールです。  

> 開発者・研究者・学生がAIセキュリティの知識を深め、論文読解をスムーズに行えることを目的としています。

---

## 機能一覧（フェーズ1）

- **論文収集** — arXiv APIでAIセキュリティ関連論文・メタデータを自動取得
- **LLM分類** — 学習不要なゼロショット分類（Claude / GPT / Gemini / Ollama 対応）
- **LLM要約** — ar5iv HTMLの全文またはアブストラクトをもとに構造化された日本語要約を生成
- **研究動向の可視化** — カテゴリ別・月別の論文数をグラフで表示
- **ダッシュボード** — 多ページ構成のStreamlit UI（一覧 → 詳細）でカテゴリ・キーワード絞り込みが可能
- **Basic認証** — nginxによるHTTP Basic認証でダッシュボードを保護

---

## マイルストーン

### フェーズ1 — コア機能（現フェーズ）

- [x] arXiv API論文収集・メタデータ取得
- [x] LLMゼロショット分類器（学習不要）
- [x] LLM要約生成（ar5iv全文 + アブストラクトフォールバック）
- [x] 複数LLMプロバイダー対応（Claude / GPT / Gemini / Ollama）
- [x] PostgreSQLへの論文・分類・要約の保存
- [x] カテゴリ別時系列折れ線グラフ（Plotly）
- [x] 多ページStreamlitダッシュボード（一覧 → 詳細）
- [x] Docker Compose + nginx（Basic認証付き）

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

## アーキテクチャ

```
arXiv API
    │
    ▼
┌────────────────────────────────────────────────┐
│  Docker Compose                                │
│                                                │
│  ┌──────────┐    ┌──────────────────────────┐  │
│  │  nginx   │───▶│  Streamlitダッシュボード  │  │
│  │ (プロキシ│    │  - 概要（グラフ）         │  │
│  │ +Basic認証)   │  - 論文一覧（フィルタ付き）│  │
│  └──────────┘    │  - 論文詳細（要約全文）   │  │
│                  └────────────┬─────────────┘  │
│                               │                │
│                  ┌────────────▼─────────────┐  │
│                  │      PostgreSQL           │  │
│                  │  papers / classifications │  │
│                  │  summaries               │  │
│                  └────────────┬─────────────┘  │
│                               │                │
│  ┌────────────────────────────▼─────────────┐  │
│  │  パイプライン（バッチ処理）               │  │
│  │  収集 → 分類 → 要約                      │  │
│  └──────────────────────────────────────────┘  │
└────────────────────────────────────────────────┘

LLM API（Claude / GPT / Gemini / Ollama）──▶ 分類・要約
```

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

| レイヤー | 技術 | 備考 |
|---------|------|------|
| 言語 | Python 3.12 | |
| DB | PostgreSQL | |
| ORM/ドライバ | SQLAlchemy + psycopg2-binary | |
| 論文収集 | `arxiv` ライブラリ | リクエスト間隔: 3秒 |
| 全文取得 | `httpx` + `beautifulsoup4` | ar5iv HTML優先・アブストラクトフォールバック |
| 分類器 | LLM（ゼロショット） | 学習不要 |
| LLM | Claude / GPT / Gemini / Ollama | settings.yaml でプロバイダー切替 |
| ダッシュボード | Streamlit + Plotly | 多ページ構成 |
| インフラ | Docker Compose + nginx | Basic認証付き |

---

## プロジェクト構成

```
AISecTracker/
├── docker-compose.yml
├── docker/
│   ├── nginx/
│   │   ├── Dockerfile
│   │   ├── nginx.conf          # Basic認証 + リバースプロキシ
│   │   └── entrypoint.sh       # 起動時に .htpasswd を生成
│   ├── pipeline/
│   │   └── Dockerfile
│   └── streamlit/
│       └── Dockerfile
├── config/
│   └── settings.yaml           # arXivカテゴリ・LLMプロバイダー・バッチサイズ等
├── data/
│   ├── raw/                    # arXivから取得した生JSONデータ
│   └── legacy/                 # フェーズ0移行用の既存データ
├── src/
│   ├── db/
│   │   └── database.py         # 全DBモデルと操作
│   ├── pipeline/
│   │   ├── main.py             # パイプラインエントリポイント
│   │   ├── collector.py        # arXiv API収集
│   │   ├── classifier.py       # LLMゼロショット分類
│   │   ├── summarizer.py       # LLM要約生成
│   │   ├── llm_client.py       # 複数プロバイダー対応LLM抽象レイヤー
│   │   └── paper_fetcher.py    # ar5iv全文取得
│   ├── dashboard/
│   │   ├── app.py              # トップページ（統計概要）
│   │   └── pages/
│   │       ├── 1_Papers.py     # 論文一覧（フィルタ付き）
│   │       └── 2_Detail.py     # 論文詳細
│   ├── migration/
│   │   └── init_db.py          # DBスキーマ初期化
│   └── utils/                  # ユーティリティスクリプト
├── notebooks/
│   └── 01_data_migration.ipynb # フェーズ0: 既存データ移行
├── requirements/
│   ├── base.txt
│   ├── pipeline.txt
│   └── dashboard.txt
└── docs/
    ├── README.ja.md            # このファイル
    ├── architecture.md         # アーキテクチャ詳細（英語）
    └── category_taxonomy.md    # カテゴリ分類体系（英語）
```

---

## セットアップ

### 前提条件

- Docker / Docker Compose
- いずれか1つのLLM APIキー（Claude / GPT / Gemini）またはローカルのOllamaインスタンス

### 起動手順

**1. リポジトリをクローン**
```bash
git clone https://github.com/your-org/AISecTracker.git
cd AISecTracker
```

**2. 環境変数を設定**
```bash
cp .env.example .env
# .env を編集: POSTGRES_PASSWORD、NGINX_USER、NGINX_PASSWORD、使用するLLMのAPIキーを設定
```

**3. LLMプロバイダーを選択**

`config/settings.yaml` を編集し、`llm.provider` を `anthropic` / `openai` / `gemini` / `ollama` のいずれかに設定してください。

**4. コンテナを起動**
```bash
docker compose up -d
```

**5. DBを初期化（初回のみ）**
```bash
docker compose run --rm pipeline python -m src.migration.init_db
```

**6. ダッシュボードにアクセス**

http://localhost を開き、`.env` で設定した `NGINX_USER` / `NGINX_PASSWORD` でログインしてください。

---

## パイプラインの実行

### 通常運用（日次）

```bash
docker compose run --rm pipeline python -m src.pipeline.main
```

`config/settings.yaml` の `arxiv.days_back`（デフォルト: 2）で指定した日数分の論文を取得します。重複論文は `arxiv_id` で自動スキップされます。

#### ホストcronへの登録（推奨）

```cron
0 9 * * * cd /path/to/AISecTracker && docker compose run --rm pipeline python -m src.pipeline.main >> logs/pipeline.log 2>&1
```

### イレギュラー対応（過去に遡って取得）

初回セットアップ時や取得漏れが生じた場合は、以下の手順で対処してください。

1. `config/settings.yaml` の `arxiv.days_back` を任意の日数に変更（例: `30`）
2. パイプラインを手動実行: `docker compose run --rm pipeline python -m src.pipeline.main`
3. 完了後、`arxiv.days_back` を `2` に戻す

---

## ライセンス

MIT License
