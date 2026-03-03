"""XBRL financial data schemas."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class FinancialItem:
    """財務項目.

    Attributes:
        label: 日本語ラベル（例: "総資産"）.
        key: 内部キー（例: "total_assets"）.
        value: 金額（円）、取得失敗時はNone.
        element_name: 取得元のXBRL要素名.
    """

    label: str
    key: str
    value: Decimal | None
    element_name: str


@dataclass
class FinancialStatementData:
    """財務諸表データ.

    Attributes:
        statement_type: 財務諸表の種類 ("bs" | "pl" | "cf").
        items: 財務項目のリスト.
        is_consolidated: 連結かどうか.
        fiscal_year: 会計年度区分 ("CurrentYear" | "PriorYear").
        accounting_standard: 会計基準 ("jgaap" | "ifrs").
    """

    statement_type: str
    items: list[FinancialItem]
    is_consolidated: bool
    fiscal_year: str
    accounting_standard: str


@dataclass
class XBRLParseResult:
    """XBRL解析結果.

    Attributes:
        doc_id: EDINET書類ID.
        company_name: 企業名.
        statements: 財務諸表データのリスト.
        strategy_used: 使用した解析戦略 ("edinet_mcp" | "beautifulsoup").
        warnings: 解析中の警告メッセージ.
    """

    doc_id: str
    company_name: str | None
    statements: list[FinancialStatementData]
    strategy_used: str
    warnings: list[str] = field(default_factory=list)
