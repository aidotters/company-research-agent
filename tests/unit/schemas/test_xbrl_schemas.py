"""Tests for XBRL schemas."""

from decimal import Decimal

from company_research_agent.schemas.xbrl_schemas import (
    FinancialItem,
    FinancialStatementData,
    XBRLParseResult,
)


class TestFinancialItem:
    """Tests for FinancialItem dataclass."""

    def test_create_with_value(self) -> None:
        """FinancialItem should be created with a Decimal value."""
        item = FinancialItem(
            label="総資産",
            key="total_assets",
            value=Decimal("93601350000000"),
            element_name="jpigp_cor:AssetsIFRS",
        )
        assert item.label == "総資産"
        assert item.key == "total_assets"
        assert item.value == Decimal("93601350000000")
        assert item.element_name == "jpigp_cor:AssetsIFRS"

    def test_create_with_none_value(self) -> None:
        """FinancialItem should accept None value for missing data."""
        item = FinancialItem(
            label="経常利益",
            key="ordinary_income",
            value=None,
            element_name="",
        )
        assert item.value is None
        assert item.element_name == ""

    def test_create_with_negative_value(self) -> None:
        """FinancialItem should handle negative values."""
        item = FinancialItem(
            label="当期純利益",
            key="net_income",
            value=Decimal("-1000000000"),
            element_name="jppfs_cor:ProfitLoss",
        )
        assert item.value == Decimal("-1000000000")


class TestFinancialStatementData:
    """Tests for FinancialStatementData dataclass."""

    def test_create_bs(self) -> None:
        """FinancialStatementData should be created for BS."""
        items = [
            FinancialItem("総資産", "total_assets", Decimal("100"), "jppfs_cor:Assets"),
            FinancialItem("純資産", "net_assets", Decimal("40"), "jppfs_cor:NetAssets"),
            FinancialItem("負債合計", "total_liabilities", Decimal("60"), "jppfs_cor:Liabilities"),
        ]
        stmt = FinancialStatementData(
            statement_type="bs",
            items=items,
            is_consolidated=True,
            fiscal_year="CurrentYear",
            accounting_standard="jgaap",
        )
        assert stmt.statement_type == "bs"
        assert len(stmt.items) == 3
        assert stmt.is_consolidated is True
        assert stmt.fiscal_year == "CurrentYear"
        assert stmt.accounting_standard == "jgaap"

    def test_create_pl(self) -> None:
        """FinancialStatementData should be created for PL."""
        stmt = FinancialStatementData(
            statement_type="pl",
            items=[],
            is_consolidated=False,
            fiscal_year="Prior1Year",
            accounting_standard="ifrs",
        )
        assert stmt.statement_type == "pl"
        assert stmt.is_consolidated is False
        assert stmt.fiscal_year == "Prior1Year"


class TestXBRLParseResult:
    """Tests for XBRLParseResult dataclass."""

    def test_create_result(self) -> None:
        """XBRLParseResult should be created with all fields."""
        result = XBRLParseResult(
            doc_id="S100VWVY",
            company_name="トヨタ自動車株式会社",
            statements=[],
            strategy_used="beautifulsoup",
        )
        assert result.doc_id == "S100VWVY"
        assert result.company_name == "トヨタ自動車株式会社"
        assert result.statements == []
        assert result.strategy_used == "beautifulsoup"
        assert result.warnings == []

    def test_create_result_with_warnings(self) -> None:
        """XBRLParseResult should hold warning messages."""
        result = XBRLParseResult(
            doc_id="S100TEST",
            company_name=None,
            statements=[],
            strategy_used="beautifulsoup",
            warnings=["経常利益(ordinary_income)が見つかりません"],
        )
        assert result.company_name is None
        assert len(result.warnings) == 1
