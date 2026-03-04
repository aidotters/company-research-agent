# 変更履歴 (CHANGELOG)

プロジェクトの主要な変更を記録します。

---

## [Unreleased]

### XBRL財務データ抽出機能 (フェーズ4) - 2026-03-03

#### 追加
- `XBRLParser`: BeautifulSoup/lxml による iXBRL 解析パーサー
- `xbrl_taxonomy`: JGAAP/IFRS 会計基準別要素名マッピング
- `xbrl_schemas`: `XBRLParseResult`, `FinancialStatementData`, `FinancialItem` データクラス
- `cra xbrl` CLIコマンド: XBRL財務データの抽出・表示
- BS/PL/CF の主要項目抽出（当期/前期対応）
- 連結/単体の自動判別
- IFRS フォールバック（業種別売上勘定科目等）
- ZIP ファイルの安全な展開（サイズ/エントリ数/パストラバーサル検証）
- ユニットテスト 28件

#### 修正
- `GeminiClient` ユニットテストの `api_key` 属性名を修正

---

## 過去のリリース

### IR資料取得機能 (フェーズP1) - 2026-01-29

#### 追加
- `IRScraperService`: 企業IRページスクレイピングサービス
- `ir_scraper/`: Playwright ベースの IRスクレイピング基盤
  - `template_loader`: YAML テンプレートによるスクレイピング
  - `template_generator`: LLM によるテンプレート自動生成
  - `llm_explorer`: LLM による IRページ動的探索
- `cra ir-fetch` / `cra ir-template` CLIコマンド
- IR系 LangChain ツール: `fetch_ir_documents`, `fetch_ir_news`, `explore_ir_page`

### Langfuse統合・CLI機能 (フェーズ3.5) - 2026-01-18

#### 追加
- `QueryOrchestrator`: ReAct エージェントベースの自然言語検索
- `cra query` / `cra chat` CLIコマンド
- Langfuse 統合（LLMトレース・コスト分析）
- LangChain ツール群（9種）

### LLM分析ワークフロー (フェーズ3) - 2026-01-17

#### 追加
- `AnalysisGraph`: LangGraph 並列分析ワークフロー
- LLM マルチプロバイダー対応（OpenAI, Google Gemini, Anthropic, Ollama）
- 事業要約、リスク抽出、財務分析、前期比較ノード

### PDF解析 (フェーズ2) - 2026-01-17

#### 追加
- `PDFParser`: 3戦略フォールバック（pymupdf4llm → yomitoku → Gemini）
- `cra markdown` CLIコマンド

### EDINET API連携 (フェーズ1) - 2026-01-16

#### 追加
- `EDINETClient`: EDINET API クライアント（リトライ機構付き）
- `EDINETDocumentService`: 書類検索サービス
- `EDINETCodeListClient`: 企業コードリスト・あいまい検索
- `LocalCacheService`: ダウンロード済み書類キャッシュ
- `cra search` / `cra list` / `cra download` / `cra cache` CLIコマンド

---

**作成日**: 2026-03-04
**バージョン**: 1.0
