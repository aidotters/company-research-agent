# APIリファレンス (API Reference)

本ドキュメントは、主要なクラス・関数のAPIリファレンスを提供する。

---

## parsers - 解析処理

### XBRLParser

**モジュール**: `company_research_agent.parsers.xbrl_parser`

EDINETからダウンロードしたXBRL ZIPファイル（iXBRL形式）を解析し、財務三表（BS/PL）の主要項目を抽出する。BeautifulSoupによるiXBRL解析を行い、日本基準（JGAAP）とIFRSの両方に対応する。

```python
from company_research_agent.parsers.xbrl_parser import XBRLParser

parser = XBRLParser()
result = parser.parse(Path("data/downloads/xbrl/S100VWVY.zip"))
```

#### `XBRLParser.parse(xbrl_path, doc_id="")`

XBRLファイルを解析し、財務データを返す。

| パラメータ | 型 | 説明 |
|-----------|------|------|
| `xbrl_path` | `Path` | XBRL ZIPファイルまたは展開済みディレクトリのパス |
| `doc_id` | `str` | EDINET書類ID（省略時はファイル名から推定） |

**戻り値**: `XBRLParseResult`

**例外**:
- `XBRLParseError`: 解析に失敗した場合
- `FileNotFoundError`: ファイルが見つからない場合

**解析フロー**:
1. ZIPファイルの場合は自動展開
2. `XBRL/PublicDoc/` ディレクトリからiXBRLファイル（`.htm`）を検索
3. `ix:nonFraction` タグから数値ファクトを収集
4. 会計基準（JGAAP/IFRS）を自動判定
5. 当期・前期のBS/PLデータを構築

---

### xbrl_taxonomy - 会計基準別要素名マッピング

**モジュール**: `company_research_agent.parsers.xbrl_taxonomy`

XBRL要素名と内部キーのマッピングを会計基準別に定義する。

#### `AccountingStandard` (Enum)

| 値 | 説明 |
|------|------|
| `JGAAP` | 日本基準 |
| `IFRS` | 国際財務報告基準 |

#### `get_elements_for_standard(statement_type, standard)`

指定された会計基準・財務諸表種別の要素名マッピングを返す。

| パラメータ | 型 | 説明 |
|-----------|------|------|
| `statement_type` | `str` | 財務諸表の種類（`"bs"` / `"pl"`） |
| `standard` | `AccountingStandard` | 会計基準（デフォルト: `JGAAP`） |

**戻り値**: `dict[str, list[str]]` - 内部キーから要素名候補リストへのマッピング

#### `get_label(key, standard)`

財務項目キーの日本語ラベルを返す。

| パラメータ | 型 | 説明 |
|-----------|------|------|
| `key` | `str` | 内部キー（例: `"total_assets"`） |
| `standard` | `AccountingStandard` | 会計基準 |

**戻り値**: `str` - 日本語ラベル（例: `"総資産"`）

---

## schemas - XBRLスキーマ

**モジュール**: `company_research_agent.schemas.xbrl_schemas`

### FinancialItem (dataclass)

個別の財務項目を表す。

| フィールド | 型 | 説明 |
|-----------|------|------|
| `label` | `str` | 日本語ラベル（例: `"総資産"`） |
| `key` | `str` | 内部キー（例: `"total_assets"`） |
| `value` | `Decimal \| None` | 金額（円）、取得失敗時は`None` |
| `element_name` | `str` | 取得元のXBRL要素名 |

### FinancialStatementData (dataclass)

1つの財務諸表（特定の期間・種別）のデータ。

| フィールド | 型 | 説明 |
|-----------|------|------|
| `statement_type` | `str` | 財務諸表の種類（`"bs"` / `"pl"` / `"cf"`） |
| `items` | `list[FinancialItem]` | 財務項目のリスト |
| `is_consolidated` | `bool` | 連結かどうか |
| `fiscal_year` | `str` | 会計年度区分（`"CurrentYear"` / `"PriorYear"`） |
| `accounting_standard` | `str` | 会計基準（`"jgaap"` / `"ifrs"`） |

### XBRLParseResult (dataclass)

XBRL解析の全体結果。

| フィールド | 型 | 説明 |
|-----------|------|------|
| `doc_id` | `str` | EDINET書類ID |
| `company_name` | `str \| None` | 企業名 |
| `statements` | `list[FinancialStatementData]` | 財務諸表データのリスト |
| `strategy_used` | `str` | 使用した解析戦略（`"beautifulsoup"`） |
| `warnings` | `list[str]` | 解析中の警告メッセージ |

---

## core - 例外クラス

### XBRLParseError

**モジュール**: `company_research_agent.core.exceptions`

XBRL解析に失敗した場合に送出される例外。

| フィールド | 型 | 説明 |
|-----------|------|------|
| `message` | `str` | エラーメッセージ |
| `xbrl_path` | `str` | 対象XBRLファイルのパス |
| `element_name` | `str \| None` | エラーの原因となったXBRL要素名 |

```python
from company_research_agent.core.exceptions import XBRLParseError

try:
    result = parser.parse(path)
except XBRLParseError as e:
    print(f"解析失敗: {e}")
```

---

## cli - CLIコマンド

### cmd_xbrl

**モジュール**: `company_research_agent.cli.commands.xbrl`

XBRLファイルから財務データを抽出し、テーブル形式で表示するCLIコマンド。

```bash
# 書類IDを指定（ダウンロード済みZIPから自動検索）
cra xbrl --doc-id S100VWVY

# ファイルパスを直接指定
cra xbrl --file path/to/xbrl.zip
```

**出力内容**:
- 企業名、書類ID、解析戦略
- 当期/前期のBS（貸借対照表）とPL（損益計算書）
- 各項目の金額（億円/万円の自動フォーマット）とXBRL要素名
- 未取得項目に関する警告

---

**作成日**: 2026年3月3日
**バージョン**: 1.0
**ステータス**: XBRL財務データ抽出機能
