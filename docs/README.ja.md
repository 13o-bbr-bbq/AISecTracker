# AISecTracker（日本語版）

**[English README](../README.md)**

**AISecTracker** は、AIセキュリティ分野の論文をarXivから自動収集・分類・要約し、Obsidian Vaultに保存するとともに、Streamlitダッシュボードで研究動向を可視化するナレッジ管理ツールです。

> 開発者・研究者・学生がAIセキュリティの知識を深め、論文読解をスムーズに行えることを目的としています。

---

## 機能一覧（フェーズ1）

- **論文収集** — arXiv APIでAIセキュリティ関連論文・メタデータを自動取得
- **自動分類** — 15,000件の手動ラベルデータで学習した教師あり分類器でカテゴリを付与
- **LLM要約** — Claude / GPT APIで構造化された日本語要約を生成
- **Obsidianエクスポート** — YAMLフロントマター付きMarkdownでローカルVaultに保存
- **時系列グラフ** — カテゴリ別の論文数推移を折れ線グラフで表示
- **ダッシュボード** — Streamlitで論文閲覧・フィルタリングを統合

---

## マイルストーン

### フェーズ1 — コア機能（現フェーズ）

- [ ] arXiv API論文収集・メタデータ取得
- [ ] 教師あり機械学習分類器（sentence-transformers + scikit-learn）
- [ ] LLM要約生成（Claude API）
- [ ] Obsidian Vaultへのエクスポート（Markdown + YAMLフロントマター）
- [ ] カテゴリ別時系列折れ線グラフ（Plotly）
- [ ] Streamlitダッシュボード
- [ ] Docker Compose + nginx 構成

### フェーズ2 — 読解サポート強化

- [ ] 難易度スコア（初心者 / 中級者 / 上級者）
- [ ] 前提知識リスト（先に読むべき論文・概念）
- [ ] 専門用語インライングロッサリー
- [ ] 攻撃・防御対応マップ（どの攻撃にどの防御手法が有効か）
- [ ] RAGベースの論文Q&Aチャット
- [ ] 類似論文レコメンド（Sentence Embedding）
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
┌─────────────────────────────────────────────────┐
│  Docker Compose                                 │
│                                                 │
│  ┌──────────┐    ┌────────────────────────────┐ │
│  │  nginx   │───▶│  Streamlitダッシュボード    │ │
│  │ (プロキシ)│    │  - 時系列グラフ             │ │
│  └──────────┘    │  - 論文ブラウザ             │ │
│                  └───────────┬────────────────┘ │
│                              │                  │
│                  ┌───────────▼────────────────┐ │
│                  │      PostgreSQL             │ │
│                  │  papers / classifications  │ │
│                  │  summaries / exports       │ │
│                  └───────────┬────────────────┘ │
│                              │                  │
│  ┌───────────────────────────▼────────────────┐ │
│  │  パイプライン（バッチ処理）                  │ │
│  │  収集 → 分類 → 要約 → Obsidianエクスポート  │ │
│  └─────────────────────────────┬──────────────┘ │
└────────────────────────────────┼────────────────┘
                                 │ ボリュームマウント
                     ┌───────────▼──────────┐
                     │   Obsidian Vault     │
                     │  （ローカルMarkdown）│
                     └──────────────────────┘

Claude API / OpenAI API ──▶ 要約生成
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

| レイヤー | 技術 |
|---------|------|
| 言語 | Python 3.12 |
| DB | PostgreSQL |
| ORM/ドライバ | SQLAlchemy + psycopg2-binary |
| 論文収集 | arxiv ライブラリ |
| 分類器 | sentence-transformers + scikit-learn |
| LLM | Claude API (claude-sonnet-4-6) / OpenAI API |
| ダッシュボード | Streamlit + Plotly |
| インフラ | Docker Compose + nginx |
| 外部ストレージ | Obsidian（ローカルVault、volume mount）|

---

## プロジェクト構成

```
AISecTracker/
├── docker-compose.yml
├── nginx/
│   └── nginx.conf
├── data/
│   ├── raw/                        # arXiv取得生データ
│   ├── processed/                  # 分類・整形済みデータ
│   └── legacy/                     # 移行元の既存分類データ（15,000件）
├── src/
│   ├── pipeline/
│   │   ├── collector.py            # arXiv API収集
│   │   ├── classifier.py           # 分類器（推論）
│   │   ├── summarizer.py           # LLM要約生成
│   │   └── obsidian_exporter.py    # Obsidian Markdown出力
│   ├── migration/
│   │   ├── category_mapping.py     # 旧→新カテゴリマッピング定義
│   │   └── migrate.py              # 移行実行スクリプト
│   ├── models/
│   │   └── classifier/             # 学習済みモデル保存先
│   ├── db/
│   │   ├── schema.sql              # テーブル定義
│   │   └── database.py             # DB接続・クエリ
│   └── dashboard/
│       ├── app.py                  # Streamlitメイン
│       └── components/
│           ├── timeseries.py       # 時系列グラフ
│           └── paper_list.py       # 論文一覧
├── notebooks/
│   ├── 01_data_migration.ipynb     # 既存データ移行作業
│   └── 02_classifier_train.ipynb   # 分類器学習・評価
├── obsidian_vault/                 # Dockerボリュームマウント先
├── config/
│   └── settings.yaml               # APIキー・パス設定
├── docs/
│   ├── README.ja.md                # このファイル
│   ├── architecture.md             # アーキテクチャ詳細（英語）
│   └── category_taxonomy.md        # カテゴリ分類体系（英語）
├── CLAUDE.md
└── requirements.txt
```

---

## セットアップ

### 前提条件

- Docker / Docker Compose
- Obsidian（ローカルインストール済み）
- Claude API キー または OpenAI API キー

### 起動手順

```bash
# 1. リポジトリクローン
git clone https://github.com/your-org/AISecTracker.git
cd AISecTracker

# 2. 設定ファイルの作成
cp config/settings.yaml.example config/settings.yaml
# settings.yaml にAPIキー・Obsidian Vaultパスを記入

# 3. コンテナ起動
docker compose up -d

# 4. ダッシュボードにアクセス
# http://localhost
```

### 初回セットアップ（既存データ移行 + 分類器学習）

```bash
# 既存分類データ（15,000件）を data/legacy/ に配置後
docker compose exec pipeline python src/migration/migrate.py

# 分類器の学習
docker compose exec pipeline jupyter nbconvert --to notebook \
  --execute notebooks/02_classifier_train.ipynb
```

---

## ライセンス

MIT License
