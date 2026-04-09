# VSCode デバッグ手順

パイプライン（`src/pipeline/main.py`）を VSCode + Docker でデバッグする手順です。

---

## 前提条件

- Docker / Docker Compose がインストール済み
- VSCode 拡張機能 `ms-vscode-remote.remote-containers`（Dev Containers）がインストール済み
- `.env` が設定済み（`.env.example` を参考に作成）

---

## 1. docker-compose.override.yml の配置

リポジトリルートに `docker-compose.override.yml` を作成します。  
このファイルは `.gitignore` に登録されているため、**本番環境には配置しないでください**。

```yaml
# docker-compose.override.yml
services:
  pipeline:
    command: sleep infinity   # コンテナを起動したまま維持する
    ports:
      - "5678:5678"           # debugpy のポート
    restart: "no"
```

---

## 2. コンテナの起動

```bash
docker compose up -d
```

`docker-compose.override.yml` が存在する場合、`pipeline` コンテナは `sleep infinity` で起動し続けます。

起動確認：

```bash
docker ps | grep pipeline
# → STATUS が "Up XX seconds" であればOK
```

---

## 3. Dev Containers でコンテナにアタッチ

1. VSCode で `F1` を押す
2. `Dev Containers: Attach to Running Container` を選択
3. `aisectracker-pipeline-1` を選択

新しい VSCode ウィンドウが開き、コンテナ内の環境に接続されます。

---

## 4. ブレークポイントの設定

**ローカルの VSCode ウィンドウ**でソースコードを開き、止めたい行の左端をクリックしてブレークポイントを設定します。

---

## 5. debugpy の起動

アタッチした VSCode ウィンドウでターミナルを開きます（`` Ctrl + ` ``）。

```bash
pip install debugpy   # 初回のみ
python -m debugpy --listen 0.0.0.0:5678 --wait-for-client -m src.pipeline.main
```

`--wait-for-client` により、デバッガーがアタッチされるまで処理が待機します。

---

## 6. デバッガーのアタッチ

**ローカルの VSCode ウィンドウ**（アタッチしていない元のウィンドウ）で操作します。

1. `F5` を押す
2. `Pipeline: Attach to debugpy` を選択

デバッガーが接続されると処理が再開し、設定したブレークポイントで停止します。

---

## デバッグ終了後

通常の本番実行（cron）はコンテナの `override` に関係なく以下で実行できます。

```bash
docker compose run --rm pipeline python -m src.pipeline.main
```

開発が完了したら `docker-compose.override.yml` を削除またはリポジトリルートに置かないようにすることで、通常の `docker compose up -d` でも本番と同じ動作になります。

---

## トラブルシューティング

| 症状 | 原因 | 対処 |
|-----|------|------|
| Dev Containers に pipeline-1 が表示されない | コンテナが終了している | `docker compose down && docker compose up -d` を再実行 |
| ブレークポイントで止まらない | `python` を直接実行している | `python -m debugpy --listen ...` で起動しているか確認 |
| `Connection refused` (ポート5678) | override でポートが公開されていない | `docker-compose.override.yml` の `ports` を確認してコンテナを再起動 |
| `OPENAI_API_KEY is not set` | `.env` が読み込まれていない | `docker compose down && docker compose up -d` を再実行 |
