# Vibe Coding History: Db2 MCP Server Build Log

このドキュメントは、**IBM Db2 Warehouse MCP Server** をゼロから構築する際に行われた、ユーザー（人間）とAI（Antigravity）の対話履歴（プロンプト）を整理したものです。

"Vibe Coding"（AIとの対話を通じて、コードを一行も書かずにアプリを構築するスタイル）の実践例として、同様のプロジェクトを開始する際の参考にしてください。

---

## Phase 1: プロジェクトの立ち上げと基本機能の実装

最初のゴール設定です。何を作りたいか、どの技術スタックを使いたいかを明確に伝えます。

**User Request:**
> IBM Db2 Warehouse (SaaS) に接続する MCP Server を Python で開発したいです。
> 以下の機能を実装してください：
> 1. プロジェクト構成のセットアップ（venv, requirements.txt, .env）
> 2. `list_tables` ツール: テーブル一覧の取得
> 3. `sql_query` ツール: 任意のSQL実行
> 4. SaaS接続にはSSLが必要です。設定ファイルで管理できるようにしてください。

**AI Action:**
- プロジェクトディレクトリの作成
- `requirements.txt` (`mcp`, `ibm_db`, `python-dotenv`) の作成
- `.env` テンプレートの作成
- `server.py` の基本実装（接続ロジック、基本ツールのみ）

---

## Phase 2: 機能の拡張と洗練

基本機能が動いた後、より実用的な機能を追加し、使い勝手を向上させます。

**User Request (スキーマ一覧):**
> スキーマの一覧を取得する `list_schemas` ツールを追加してください。
> また、`list_tables` はスキーマ名を引数で指定してフィルタリングできるようにしてください。

**User Request (DDL取得):**
> 指定したテーブルの DDL (CREATE TABLE文) を生成する `get_table_ddl` ツールを実装してください。

**User Request (DDL改善):**
> DDL生成の実装が、単純にカラム情報を並べただけの力業になっています。
> Db2のメタデータ（`SYSCAT` ビューなど）を活用して、主キー（Primary Key）やインデックス情報も含めた、よりスマートな実装にリファクタリングしてください。

**AI Action:**
- `SYSCAT.SCHEMATA`, `SYSCAT.TABCONST`, `SYSCAT.INDEXES` などを活用するロジックへの書き換え
- 検証用スクリプトによる動作確認

---

## Phase 3: セキュリティ強化

プロトタイプからプロダクション品質へ近づけるために、セキュリティの専門家視点でのレビューと修正を依頼します。

**User Request (セキュリティレビュー):**
> コード全体にわたって、セキュリティ上で問題ある実装やライブラリがないかチェックし、問題があれば報告の上、解決してください。

**AI Report & Fix:**
- **SQLインジェクション対策**: `list_tables`, `get_table_ddl` でパラメータ埋め込み（`?` プレースホルダ）を使用するように修正。

**User Request (実行権限の制限):**
> `sql_query` ですが、SELECT 以外の DELETE/UPDATE なども実行できてしまいませんか？
> アプリケーション側でこれらを防ぐように変更してください（Read-Only化）。

**AI Action:**
- `sql_query` ツール内で、SQL文が `SELECT`, `WITH`, `VALUES` で始まっているかチェックするバリデーションを追加。

---

## Phase 4: 認証方式の拡張 (SaaS対応)

SaaS環境特有の要件に対応します。

**User Request:**
> Db2 SaaS (Warehouse on Cloud) の場合、IAM API Key でも接続可能です。
> `.env` に API Key を設定した場合、ID/Password ではなく API Key でログインできるように接続ロジックを拡張してください。

**AI Action:**
- `ibm_db` の接続文字列に `Authentication=GSSPLUGIN` と `ApiKey` パラメータを追加するロジックを実装。

---

## Phase 5: プロジェクトの仕上げ (Documentation & Cleanup)

成果物を他者に共有できる状態にします。

**User Request (README作成):**
> GitHubにアップロードする際に一般的に作成するような README.md を作成してください。
> 機能一覧、インストール方法、設定方法を含めてください。

**User Request (不要ファイル削除):**
> 実装や検証に使用した一時ファイル（`run_*.py`, `verify_*.py` など）を削除してディレクトリをきれいにしてください。

**User Request (Git設定):**
> `.env` や `antigravity_mcp_config.json` などの機密情報を含むファイルが、誤って GitHub に登録されないように (`.gitignore`) してください。

---

## Vibe Coding Tips

1.  **段階的に作る**: 最初から完璧を目指さず、まずは「接続してテーブル一覧を出す」ところから始め、徐々に機能を足していくのがスムーズです。
2.  **具体的に指摘する**: 「もっとスマートに」「セキュリティ上の懸念は？」のように、改善の視点を与えることで、AIはコード品質を向上させることができます。
3.  **検証を任せる**: 「テストしてください」「検証スクリプトを書いて実行してください」と依頼することで、動作確認の手間を削減できます。
