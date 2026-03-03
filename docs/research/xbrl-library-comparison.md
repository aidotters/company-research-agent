# XBRL解析 Pythonライブラリ比較調査

> 調査日: 2026-03-03
> 目的: EDINET iXBRLから財務三表（BS/PL/CF）を抽出するためのライブラリ選定

## 調査背景

EDINETは2020年3月期以降、インラインXBRL（iXBRL, .htm形式）での提出が標準化されている。従来型XBRL（.xbrl）ではなくiXBRL対応が必須条件となる。

---

## 1. edinet-xbrl

| 項目 | 内容 |
|------|------|
| GitHub | https://github.com/BuffettCode/edinet_xbrl |
| PyPI | https://pypi.org/project/edinet-xbrl/ |
| 最新バージョン | 0.2.0 |
| 最終リリース | 2018年1月28日 |
| ライセンス | Apache License 2.0 |
| スター数 | 136 |
| 対応Python | 3.3〜3.6（公式） |

### 概要

BuffettCode社が開発したEDINET専用ダウンロード＆パーサー。`EdinetXbrlParser.parse_file()` でXBRLファイルを解析し、要素名とcontext_refを指定して個別の勘定科目値を取得する。

### 主要API

```python
from edinet_xbrl.edinet_xbrl_parser import EdinetXbrlParser

xbrl_object = EdinetXbrlParser.parse_file("/path/to/file.xbrl")
data = xbrl_object.get_data_by_context_ref("jppfs_cor:Assets", "CurrentYearInstant")
value = data.get_value()
```

### 評価

| 観点 | 評価 | 備考 |
|------|------|------|
| iXBRL対応 | **非対応** | .xbrlファイルのみ、.htmは解析不可 |
| EDINET対応 | 対応 | EDINET特化設計 |
| BS/PL/CF自動分類 | なし | 要素名を手動指定 |
| メンテナンス | **停止** | 2018年以降更新なし |
| Python 3.12+ | **未保証** | 依存の`python-xbrl`も低調 |
| ZIP対応 | なし | ファイルパスのみ受付 |

### 不採用理由

- iXBRL非対応が致命的（現在のEDINET書類の大半がiXBRL）
- メンテナンス停止、Python 3.12での動作未保証
- ダウンロード機能の依存先（ufocatch.com）が廃止済み

---

## 2. py-xbrl

| 項目 | 内容 |
|------|------|
| GitHub | https://github.com/manusimidt/py-xbrl |
| PyPI | https://pypi.org/project/py-xbrl/ |
| 最終更新 | 2026年2月 |
| ライセンス | **GPLv3** |
| 対応Python | 3.12+ |

### 概要

国際的な汎用XBRLパーサー。iXBRL 1.1に対応し、技術的に最も堅牢な実装。XBRL Certified Softwareに準ずる品質。

### 主要API

```python
from xbrl.cache import HttpCache
from xbrl.instance import XbrlParser

cache = HttpCache('./cache/')
parser = XbrlParser(cache)
inst = parser.parse_instance_url('path/to/ixbrl.htm')

for fact in inst.facts:
    print(fact.concept.name, fact.value, fact.context.period)
```

### 評価

| 観点 | 評価 | 備考 |
|------|------|------|
| iXBRL対応 | **対応** | iXBRL 1.1完全対応 |
| EDINET対応 | 汎用 | EDINETタクソノミは手動対応が必要 |
| BS/PL/CF自動分類 | なし | Factの列挙のみ、分類は自前実装 |
| メンテナンス | **活発** | 2026年2月更新 |
| Python 3.12+ | 対応 | |
| asyncio対応 | なし | 同期API |

### 不採用理由

- **GPLv3ライセンス**: プロジェクトへの組み込みに制約
- 財務三表の自動分類がなく、EDINETタクソノミの知識を前提とした追加実装が必要
- edinet-mcpやBeautifulSoup自前実装で十分カバーできる

---

## 3. xbrr (chakki-works)

| 項目 | 内容 |
|------|------|
| GitHub | https://github.com/chakki-works/xbrr |
| 最終更新 | 2020年頃 |
| ライセンス | MIT |

### 概要

日本の開示書類に特化したXBRL解析ライブラリ。財務三表の自動抽出APIを持つ点が特徴。

### 主要API

```python
import xbrr

# EDINET書類からBS/PL/CFを自動抽出
reader = xbrr.reader.read("path/to/xbrl_dir")
bs = reader.extract(xbrr.AspectType.BS)  # 貸借対照表
pl = reader.extract(xbrr.AspectType.PL)  # 損益計算書
```

### 評価

| 観点 | 評価 | 備考 |
|------|------|------|
| iXBRL対応 | **不明** | 従来型XBRL前提の可能性が高い |
| EDINET対応 | 対応 | EDINET特化 |
| BS/PL/CF自動分類 | **あり** | AspectTypeで指定 |
| メンテナンス | **停止** | 2020年以降更新なし |
| Python 3.12+ | 未保証 | |
| EDINET API v2 | 未対応 | v1前提 |

### 不採用理由

- メンテナンス停止（2020年〜）
- iXBRL対応が不明、EDINET API v2未対応
- Python 3.12+での動作未保証

---

## 4. edinet-mcp

| 項目 | 内容 |
|------|------|
| GitHub | https://github.com/ajtgjmdjp/edinet-mcp |
| 最終更新 | 2026-03-01 |
| ライセンス | Apache-2.0 |

### 概要

EDINET特化の新しいXBRL解析ライブラリ。MCP（Model Context Protocol）サーバー機能も持つが、パース機能は独立して利用可能。iXBRL対応、BS/PL/CF自動分類、J-GAAP/IFRS/US-GAAP自動正規化を備える。

### 特徴

- asyncio完全対応
- Polars標準出力（DataFrameとして取得可能）
- 会計基準（J-GAAP/IFRS/US-GAAP）の自動判別・正規化
- BS/PL/CFの辞書ライクアクセス

### 評価

| 観点 | 評価 | 備考 |
|------|------|------|
| iXBRL対応 | **対応** | |
| EDINET対応 | **EDINET特化** | |
| BS/PL/CF自動分類 | **あり** | |
| J-GAAP/IFRS対応 | **自動正規化** | |
| メンテナンス | **活発** | 2026-03-01更新 |
| Python 3.12+ | 対応 | |
| asyncio対応 | **完全対応** | |
| ライセンス | Apache-2.0 | 商用利用可 |

### 懸念点

- スター数が少なく、新しいプロジェクト
- 出力形式がPolars（本プロジェクトはpandas寄り）
- MCP用途が主目的の可能性があり、ライブラリ単体としてのAPI安定性は未知数
- 実際にEDINETのXBRLで正しく動作するか検証が必要

---

## 5. Arelle

| 項目 | 内容 |
|------|------|
| GitHub | https://github.com/Arelle/Arelle |
| PyPI | https://pypi.org/project/arelle-release/ |
| ライセンス | Apache-2.0 |
| メンテナンス | 活発 |

### 概要

XBRL Certified Softwareを保有するOSS。世界50以上の規制当局が利用する堅牢な実装。iXBRL対応。

### 評価

| 観点 | 評価 | 備考 |
|------|------|------|
| iXBRL対応 | 対応 | 自動変換機能あり |
| 機能の充実度 | 非常に高い | バリデーション、計算リンク等 |
| 学習コスト | **高い** | APIが複雑 |
| EDINET特化 | なし | 汎用のため追加実装が必要 |

### 不採用理由（現時点）

- 学習コストが高く、PoC段階では過剰
- 日本のiXBRLで一部エラーが発生する報告あり
- 将来的な選択肢としては有力

---

## 6. ixbrl-parse (kanedata)

| 項目 | 内容 |
|------|------|
| GitHub | https://github.com/kanedata/ixbrl-parse |
| ライセンス | MIT |

### 概要

iXBRLに特化した軽量パーサー。英国・アイルランドのXBRL向けに開発されているが、汎用的に利用可能。

### 不採用理由

- 日本のEDINETタクソノミへの対応は自前実装が必要
- 英国向け設計のため、EDINETのiXBRL構造との相性が不明

---

## 7. BeautifulSoup + lxml 自前実装

### 概要

汎用XML/HTMLパーサーを使い、iXBRLの `<ix:nonfraction>` タグを直接解析するアプローチ。

### 評価

| 観点 | 評価 | 備考 |
|------|------|------|
| iXBRL対応 | 対応 | `ix:nonfraction` タグを直接処理 |
| 外部依存 | なし | 既存依存に含まれる |
| カスタマイズ性 | 非常に高い | 完全に自由 |
| 実装コスト | 中程度 | ~800行（テスト含む） |
| 保守性 | 高い | 外部ライブラリ変更の影響を受けない |

### 実装パターン

`docs/research/xbrl-specification.md` に詳細な実装パターンが整備済み:
- 数値パース（scale/sign/decimals処理）
- コンテキスト解析（当期/前期、連結/単体）
- 複数要素名候補によるフォールバック
- 財務諸表区分の識別

---

## 総合比較

| ライブラリ | iXBRL | BS/PL/CF自動 | IFRS | async | メンテ | ライセンス | 採用判定 |
|-----------|-------|-------------|------|-------|--------|-----------|---------|
| edinet-xbrl | 非対応 | なし | なし | なし | 停止 | Apache-2.0 | **不採用** |
| py-xbrl | 対応 | なし | 汎用対応 | なし | 活発 | GPLv3 | **不採用** |
| xbrr | 不明 | あり | なし | なし | 停止 | MIT | **不採用** |
| **edinet-mcp** | **対応** | **あり** | **自動** | **対応** | **活発** | Apache-2.0 | **第1候補** |
| Arelle | 対応 | なし | 汎用対応 | なし | 活発 | Apache-2.0 | 将来候補 |
| ixbrl-parse | 対応 | なし | なし | なし | 活発 | MIT | 不採用 |
| **BS4自前** | **対応** | **自前** | **自前** | **-** | **-** | - | **フォールバック** |

## 推奨方針

**ハイブリッド方式を採用:**

1. **第1候補: edinet-mcp** - 小さなPoCで実用性を検証（トヨタ7203でBS/PL抽出）
2. **フォールバック: BeautifulSoup自前実装** - edinet-mcpが使えない場合の代替

### 判断基準

edinet-mcpの採用/不採用は以下の基準で判断:
- トヨタ(7203)の最新有報XBRLでBS/PLの主要項目が正しく取得できるか
- Python 3.12+ 環境でインストール・動作するか
- asyncioベースの本プロジェクトアーキテクチャとの統合が自然にできるか

---

**作成日**: 2026年3月3日
**調査ツール**: Web検索、GitHub、PyPI、技術記事
