# XBRL解析・財務データ抽出

> 作成日: 2026-03-03
> 更新日: 2026-03-03
> ステータス: completed (Phase 2)
> 優先度: P0
> PRD対応: 機能要件 3. XBRL解析・財務データ抽出 / フェーズ4: XBRL解析（PoC）

## 概要

EDINETからダウンロードしたXBRL（インラインXBRL）ファイルを解析し、財務三表（BS/PL/CF）の主要項目を自動抽出する機能。Phase 1として日本基準/IFRS 1社でBS/PLの抽出を実装・検証済み。

## 背景

### 現状の課題

- EDINETからXBRL(ZIP)のダウンロードは実装済みだが、解析（パース）機能が未実装
- 財務データの構造化ができないため、LLM分析や財務指標計算の入力データが不足
- PDF解析では表の抽出精度に限界があり、XBRLからの正確な数値取得が必要

### 解決したいこと

- XBRLから財務三表の主要項目を正確に自動抽出する
- 連結/単体、当期/前期を判別してデータを構造化する
- 日本基準・IFRS両方の企業に対応する
- 将来の財務指標計算（ROE、ROA等）の入力データを整備する

## 解決策

### アプローチ: BeautifulSoup自前実装（確定）

当初はedinet-mcpライブラリを第1候補としていたが、PoC検証の結果**不採用**と判断し、BeautifulSoup自前実装をメイン戦略として採用した。

**採用: BeautifulSoup + lxml自前実装**
- `ix:nonFraction` タグからiXBRL数値を直接抽出
- lxml HTMLパーサーによる高速解析
- JGAAP/IFRS両対応の要素名マッピング
- IFRS企業固有タクソノミ要素のフォールバック検索

**不採用: edinet-mcpライブラリ（PoC検証済み）**
- iXBRL非対応（`.xbrl`ファイルのみ解析、`.htm` iXBRLファイルを無視）
- データ未整理（BS 552項目、PL 276項目を返却、フィルタリング不可）
- 会計基準誤検出（トヨタのIFRSをJGAAPと判定）
- 重い依存関係（polars, fastmcp等）
- 詳細: `.steering/20260303-xbrl-financial-data-extraction/edinet-mcp-poc-result.md`

### 代替案と比較

詳細は `docs/research/xbrl-library-comparison.md` を参照。

| ライブラリ | iXBRL | BS/PL/CF自動分類 | メンテナンス | 判定 |
|-----------|-------|-----------------|------------|------|
| edinet-xbrl | 非対応 | なし | 停止(2018) | 不採用 |
| py-xbrl | 対応 | なし | 活発 | GPLv3のため不採用 |
| xbrr | 不明 | あり | 停止(2020) | 不採用 |
| edinet-mcp | 非対応(iXBRL) | あり | 活発 | **PoC検証で不採用** |
| BeautifulSoup自前 | 対応 | 自前実装 | - | **採用** |

## 実装した機能（Phase 1完了）

### 機能1: XBRLパーサー (`parsers/xbrl_parser.py`, 519行)

- EDINETからダウンロードしたXBRL ZIPファイルを受け取り、iXBRLファイル（.htm）を特定・解析
- `ix:nonFraction` タグから財務データ（BS/PL主要項目）を抽出
- 数値のパース（カンマ除去、scale/sign属性処理）
- コンテキスト解析（`CurrentYear`/`Prior1Year`で当期/前期、`NonConsolidated`で連結/単体を判別）
- IFRS企業固有タクソノミ要素のフォールバック検索（`_find_ifrs_fallback()`）
- ZIP自動展開機能（`_safe_extract_zip()`、サイズ上限100MB、エントリ上限1000）
- パストラバーサル対策（`Path.resolve()`によるパス正規化）

### 機能2: 要素名マッピング (`parsers/xbrl_taxonomy.py`)

- 日本基準（jppfs_cor）の要素名定義（BS 3項目、PL 4項目）
- IFRS（ifrs-full）の要素名定義（BS 3項目、PL 4項目）
- 1つの勘定科目に対する複数要素名候補のフォールバック
- 各要素への日本語ラベル紐付け（`ELEMENT_LABELS`）
- `AccountingStandard` enum（JGAAP, IFRS）で会計基準を区別

### 機能3: 財務データスキーマ (`schemas/xbrl_schemas.py`)

- `FinancialItem`: 財務項目（label, key, value(Decimal), element_name）
- `FinancialStatementData`: 財務諸表データ（statement_type, items, is_consolidated, fiscal_year, accounting_standard）
- `XBRLParseResult`: 解析結果（doc_id, company_name, statements, strategy_used, warnings）
- 内部ドメインモデルとしてdataclassを使用、Decimal型で財務数値の精度を保持

### 機能4: CLIコマンド (`cli/commands/xbrl.py`)

- `cra xbrl --doc-id S100XXXX` でXBRL解析結果をテーブル表示
- `cra xbrl --file /path/to/xbrl` でローカルファイル指定も可能
- 金額の自動スケーリング表示（兆円/億円/万円）
- 既存の `cra download` で取得したXBRLを解析

## 受け入れ条件

### Phase 1: 小さなPoC（完了）
- [x] edinet-mcpライブラリの実用性を検証し、採用/フォールバックの判断を記録する → 不採用と判断、BS4メイン
- [x] 日本基準1社（トヨタ7203）でBS主要項目（総資産、純資産、負債合計）を抽出できる
- [x] 日本基準1社（トヨタ7203）でPL主要項目（売上高、営業利益、経常利益、当期純利益）を抽出できる
- [x] 連結/単体の区別ができる
- [x] 当期/前期のデータを取得できる
- [x] 抽出値が決算短信と一致する（誤差1%以内）
- [x] `cra xbrl --doc-id S100XXXX` コマンドで解析結果をテーブル表示できる
- [x] ユニットテストが10件以上（実績: 95件）、すべてパスする
- [x] `uv run ruff check src/` でエラーが0件
- [x] `uv run mypy src/` でエラーが0件（新規ファイル分）

### Phase 2: CF対応・複数社検証（完了）
- [x] CF主要項目（営業CF、投資CF、財務CF）の抽出
- [x] JGAAP企業での動作確認: セブン&アイ(3382)、三菱UFJ(8306)、キーエンス(6861)
- [x] IFRS企業2社での検証: トヨタ(7203)、NTT(9432)
- [x] 全5社でBS/PL/CF抽出成功（銀行のMUFGは売上高・営業利益が存在しないため部分欠損は想定通り）
- [x] JGAAP投資CF要素名の差異を発見・修正（`InvestmentActivities` フォールバック候補追加）
- [x] ユニットテスト136件（パーサー関連）全PASS

### Phase 3: ラベル自動取得・財務項目拡充（将来）
- [ ] XBRLラベルリンクベースから日本語ラベルを自動取得する
  - IFRS企業は企業固有タクソノミで独自の要素名を使用するため、手動ラベルマッピングではスケールしない
  - タクソノミファイル内のラベルリンクを解析し、要素名→日本語ラベルの自動変換を実装
- [ ] 財務項目の取得内容を拡充する（詳細項目の追加）
- [ ] 現在の `FALLBACK_ELEMENT_LABELS` / `ELEMENT_NAME_LABELS` の手動マッピングを廃止

### Phase 4: PRDフェーズ4完了基準（将来）
- [ ] 10社×3期（計30書類）のテストデータセットで検証
- [ ] データ取得・解析成功率95%以上

## スコープ外

- 財務指標の計算（ROE、ROA等） → PRD「4. 財務指標の計算」で別途対応
- データベースへの保存 → PRD「5. データベース化」で別途対応
- TDnetのXBRL対応
- 非財務データの抽出（テキスト情報）

## 技術的考慮事項

### 影響範囲（実績）

| ファイル | 種別 | 行数 |
|---------|------|------|
| `parsers/xbrl_parser.py` | 新規 | 519行 |
| `parsers/xbrl_taxonomy.py` | 新規 | 28行（定数定義） |
| `schemas/xbrl_schemas.py` | 新規 | 23行 |
| `cli/commands/xbrl.py` | 新規 | 96行 |
| `cli/main.py` | 変更 | サブコマンド追加 |
| `parsers/__init__.py` | 変更 | エクスポート追加 |
| テスト（3ファイル） | 新規 | 95テストケース |

### 実装時の技術的発見

- **lxml属性名小文字化**: lxmlのHTMLパーサーはHTML仕様に準拠し属性名を小文字化する（`contextRef` → `contextref`）。iXBRLはHTMLのため、この挙動への対応が必要
- **IFRS企業固有タクソノミ**: IFRS企業は標準要素名（`ifrs-full:Revenue`）だけでなく、企業固有タクソノミで拡張した要素（`jpcrp030000-asr_E02144-000:TotalNetRevenuesIFRS`）を使用する場合がある。フォールバック検索で対応
- **EDINETコンテキストパターン**: `CurrentYear`/`Prior1Year`で期、`Instant`/`Duration`でBS/PLを区別、`NonConsolidated`で単体を識別
- **Decimal型**: float丸め誤差を回避し、財務データの精度を保持

### リスクと対策（実績）

- **リスク1**: edinet-mcpライブラリが実用的でない → **結果**: PoC検証で不採用確定、BeautifulSoup自前実装で解決
- **リスク2**: 企業ごとの要素名の差異 → **結果**: IFRS企業固有要素のフォールバック検索で対応済み
- **リスク3**: iXBRLの構造が企業・年度で異なる → **対策**: トヨタ(7203, IFRS)で確認済み、JGAAP企業は Phase 2で検証予定

### Phase 2以降の改善提案（低優先度）

- `_parse_with_beautifulsoup`の`except Exception`を具体的な例外型に限定化
- `statement_type`/`fiscal_year`のリテラル文字列をEnum/Literal型に変更
- `_find_ifrs_fallback`内のフォールバックパターン辞書をモジュールレベル定数に移動
- タクソノミマッピングの外部定義化（YAML等）の検討

## 品質検証結果

| 検証項目 | 結果 |
|----------|------|
| ruff check | PASS（エラー0件） |
| mypy | PASS（4ファイル、エラー0件） |
| テスト | PASS（95テスト全PASS、1.91秒） |
| カバレッジ | 91% |
| セキュリティ | PASS（高0件/中0件） |
| 受け入れテスト | PASS（10/10条件充足） |

## 参考ドキュメント

- `docs/research/xbrl-specification.md` - EDINET XBRL仕様の詳細調査
- `docs/research/xbrl-library-comparison.md` - XBRLライブラリ比較調査
- `docs/core/product-requirements.md` - PRD（機能要件3、フェーズ4）
- `.steering/20260303-xbrl-financial-data-extraction/` - ステアリングドキュメント一式
  - `edinet-mcp-poc-result.md` - edinet-mcp PoC検証結果
  - `validation-report.md` - コード検証レポート（第3回、総合PASS）
  - `acceptance-test-report.md` - 受け入れテストレポート（10/10 PASS）
