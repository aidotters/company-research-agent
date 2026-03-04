"""Tests for XBRL parser."""

from decimal import Decimal
from pathlib import Path
from textwrap import dedent

import pytest

from company_research_agent.core.exceptions import XBRLParseError
from company_research_agent.parsers.xbrl_parser import XBRLParser

# =============================================================================
# iXBRLテストデータ
# =============================================================================

SAMPLE_IXBRL_JGAAP = dedent("""\
    <html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL"
          xmlns:xbrli="http://www.xbrl.org/2003/instance">
    <body>
    <ix:nonnumeric name="jpdei_cor:FilerNameInJapaneseDEI"
        contextRef="FilingDateInstant">テスト株式会社</ix:nonnumeric>

    <!-- BS items -->
    <ix:nonFraction name="jppfs_cor:Assets"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="0"
        scale="0">1,000,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:NetAssets"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="0"
        scale="0">400,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:Liabilities"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="0"
        scale="0">600,000,000</ix:nonFraction>

    <!-- PL items -->
    <ix:nonFraction name="jppfs_cor:NetSales"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
        scale="0">5,000,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:OperatingIncome"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
        scale="0">500,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:OrdinaryIncome"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
        scale="0">480,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:ProfitLossAttributableToOwnersOfParent"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
        scale="0">300,000,000</ix:nonFraction>

    <!-- Prior year BS -->
    <ix:nonFraction name="jppfs_cor:Assets"
        contextRef="Prior1YearInstant" unitRef="JPY" decimals="0"
        scale="0">900,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:NetAssets"
        contextRef="Prior1YearInstant" unitRef="JPY" decimals="0"
        scale="0">350,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:Liabilities"
        contextRef="Prior1YearInstant" unitRef="JPY" decimals="0"
        scale="0">550,000,000</ix:nonFraction>

    <!-- CF items -->
    <ix:nonFraction name="jppfs_cor:NetCashProvidedByUsedInOperatingActivities"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
        scale="0">800,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:NetCashProvidedByUsedInInvestingActivities"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
        scale="0" sign="-">200,000,000</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:NetCashProvidedByUsedInFinancingActivities"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
        scale="0" sign="-">100,000,000</ix:nonFraction>

    <!-- Non-consolidated data (should be excluded) -->
    <ix:nonFraction name="jppfs_cor:Assets"
        contextRef="CurrentYearInstant_NonConsolidatedMember" unitRef="JPY"
        decimals="0" scale="0">500,000,000</ix:nonFraction>

    <!-- Segment data (should be excluded) -->
    <ix:nonFraction name="jppfs_cor:Assets"
        contextRef="CurrentYearInstant_SomeSegmentMember" unitRef="JPY"
        decimals="0" scale="0">200,000,000</ix:nonFraction>
    </body>
    </html>
""")

SAMPLE_IXBRL_IFRS = dedent("""\
    <html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL">
    <body>
    <ix:nonnumeric name="jpdei_cor:FilerNameInJapaneseDEI"
        contextRef="FilingDateInstant">IFRS株式会社</ix:nonnumeric>

    <ix:nonFraction name="jpigp_cor:AssetsIFRS"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="-6"
        scale="6">93,601</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:EquityIFRS"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="-6"
        scale="6">36,879</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:LiabilitiesIFRS"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="-6"
        scale="6">56,722</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:RevenueIFRS"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="-6"
        scale="6">48,037</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:OperatingProfitLossIFRS"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="-6"
        scale="6">4,796</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:ProfitLossBeforeTaxIFRS"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="-6"
        scale="6">6,415</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:ProfitLossAttributableToOwnersOfParentIFRS"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="-6"
        scale="6">4,765</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:CashFlowsFromUsedInOperatingActivitiesIFRS"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="-6"
        scale="6">5,200</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:CashFlowsFromUsedInInvestingActivitiesIFRS"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="-6"
        scale="6" sign="-">3,100</ix:nonFraction>

    <ix:nonFraction name="jpigp_cor:CashFlowsFromUsedInFinancingActivitiesIFRS"
        contextRef="CurrentYearDuration" unitRef="JPY" decimals="-6"
        scale="6" sign="-">1,800</ix:nonFraction>
    </body>
    </html>
""")

SAMPLE_IXBRL_SCALE = dedent("""\
    <html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL">
    <body>
    <ix:nonFraction name="jppfs_cor:Assets"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="-6"
        scale="6">1,234</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:NetAssets"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="-6"
        scale="6" sign="-">500</ix:nonFraction>

    <ix:nonFraction name="jppfs_cor:Liabilities"
        contextRef="CurrentYearInstant" unitRef="JPY" decimals="0"
        scale="0">1,734,000,000</ix:nonFraction>
    </body>
    </html>
""")

SAMPLE_IXBRL_EMPTY = dedent("""\
    <html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL">
    <body>
    <p>No financial data here</p>
    </body>
    </html>
""")


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def parser() -> XBRLParser:
    """Create XBRLParser instance."""
    return XBRLParser()


@pytest.fixture
def jgaap_ixbrl_dir(tmp_path: Path) -> Path:
    """Create a temp directory with JGAAP iXBRL file."""
    doc_dir = tmp_path / "XBRL" / "PublicDoc"
    doc_dir.mkdir(parents=True)
    ixbrl_file = doc_dir / "0105010_honbun_test_ixbrl.htm"
    ixbrl_file.write_text(SAMPLE_IXBRL_JGAAP, encoding="utf-8")
    return tmp_path


@pytest.fixture
def ifrs_ixbrl_dir(tmp_path: Path) -> Path:
    """Create a temp directory with IFRS iXBRL file."""
    doc_dir = tmp_path / "XBRL" / "PublicDoc"
    doc_dir.mkdir(parents=True)
    ixbrl_file = doc_dir / "0105010_honbun_test_ixbrl.htm"
    ixbrl_file.write_text(SAMPLE_IXBRL_IFRS, encoding="utf-8")
    return tmp_path


@pytest.fixture
def scale_ixbrl_dir(tmp_path: Path) -> Path:
    """Create a temp directory with scale/sign test data."""
    doc_dir = tmp_path / "XBRL" / "PublicDoc"
    doc_dir.mkdir(parents=True)
    ixbrl_file = doc_dir / "0105010_honbun_test_ixbrl.htm"
    ixbrl_file.write_text(SAMPLE_IXBRL_SCALE, encoding="utf-8")
    return tmp_path


@pytest.fixture
def empty_ixbrl_dir(tmp_path: Path) -> Path:
    """Create a temp directory with empty iXBRL file."""
    doc_dir = tmp_path / "XBRL" / "PublicDoc"
    doc_dir.mkdir(parents=True)
    ixbrl_file = doc_dir / "0105010_honbun_test_ixbrl.htm"
    ixbrl_file.write_text(SAMPLE_IXBRL_EMPTY, encoding="utf-8")
    return tmp_path


# =============================================================================
# Tests: iXBRLファイル特定
# =============================================================================


class TestFindIxbrlFiles:
    """Tests for iXBRL file discovery."""

    def test_find_ixbrl_files_in_public_doc(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should find _ixbrl.htm files in PublicDoc directory."""
        doc_dir = tmp_path / "XBRL" / "PublicDoc"
        doc_dir.mkdir(parents=True)
        (doc_dir / "test_ixbrl.htm").write_text("<html></html>")
        (doc_dir / "other.xml").write_text("<xml></xml>")

        files = parser._find_ixbrl_files(doc_dir)
        assert len(files) == 1
        assert files[0].name == "test_ixbrl.htm"

    def test_find_no_ixbrl_files(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should return empty list when no iXBRL files exist."""
        files = parser._find_ixbrl_files(tmp_path)
        assert files == []

    def test_find_ixbrl_fallback_to_htm(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should fall back to .htm files when _ixbrl.htm not found."""
        (tmp_path / "report.htm").write_text("<html></html>")
        files = parser._find_ixbrl_files(tmp_path)
        assert len(files) == 1


# =============================================================================
# Tests: JGAAP解析
# =============================================================================


class TestParseJGAAP:
    """Tests for JGAAP XBRL parsing."""

    def test_parse_bs_current_year(self, parser: XBRLParser, jgaap_ixbrl_dir: Path) -> None:
        """Should extract BS items for current year."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")

        bs_current = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "CurrentYear"
        ]
        assert len(bs_current) == 1

        stmt = bs_current[0]
        items = {item.key: item for item in stmt.items}
        assert items["total_assets"].value == Decimal("1000000000")
        assert items["net_assets"].value == Decimal("400000000")
        assert items["total_liabilities"].value == Decimal("600000000")

    def test_parse_pl_current_year(self, parser: XBRLParser, jgaap_ixbrl_dir: Path) -> None:
        """Should extract PL items for current year."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")

        pl_current = [
            s
            for s in result.statements
            if s.statement_type == "pl" and s.fiscal_year == "CurrentYear"
        ]
        assert len(pl_current) == 1

        stmt = pl_current[0]
        items = {item.key: item for item in stmt.items}
        assert items["revenue"].value == Decimal("5000000000")
        assert items["operating_income"].value == Decimal("500000000")
        assert items["ordinary_income"].value == Decimal("480000000")
        assert items["net_income"].value == Decimal("300000000")

    def test_parse_prior_year(self, parser: XBRLParser, jgaap_ixbrl_dir: Path) -> None:
        """Should extract prior year BS data."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")

        bs_prior = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "Prior1Year"
        ]
        assert len(bs_prior) == 1

        stmt = bs_prior[0]
        items = {item.key: item for item in stmt.items}
        assert items["total_assets"].value == Decimal("900000000")

    def test_excludes_non_consolidated(self, parser: XBRLParser, jgaap_ixbrl_dir: Path) -> None:
        """Should exclude non-consolidated data."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")

        bs_current = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "CurrentYear"
        ]
        items = {item.key: item for item in bs_current[0].items}
        # Should be 1,000,000,000 (consolidated), not 500,000,000 (non-consolidated)
        assert items["total_assets"].value == Decimal("1000000000")

    def test_excludes_segment_data(self, parser: XBRLParser, jgaap_ixbrl_dir: Path) -> None:
        """Should exclude segment-level data."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")

        bs_current = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "CurrentYear"
        ]
        items = {item.key: item for item in bs_current[0].items}
        # Should not pick up the 200,000,000 segment value
        assert items["total_assets"].value == Decimal("1000000000")

    def test_company_name_extraction(self, parser: XBRLParser, jgaap_ixbrl_dir: Path) -> None:
        """Should extract company name from DEI."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")
        assert result.company_name == "テスト株式会社"

    def test_parse_cf_current_year(self, parser: XBRLParser, jgaap_ixbrl_dir: Path) -> None:
        """Should extract CF items for current year."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")

        cf_current = [
            s
            for s in result.statements
            if s.statement_type == "cf" and s.fiscal_year == "CurrentYear"
        ]
        assert len(cf_current) == 1

        stmt = cf_current[0]
        items = {item.key: item for item in stmt.items}
        assert items["operating_cf"].value == Decimal("800000000")
        assert items["investing_cf"].value == Decimal("-200000000")
        assert items["financing_cf"].value == Decimal("-100000000")

    def test_accounting_standard_detection_jgaap(
        self, parser: XBRLParser, jgaap_ixbrl_dir: Path
    ) -> None:
        """Should detect JGAAP accounting standard."""
        result = parser.parse(jgaap_ixbrl_dir, doc_id="TEST001")
        bs = [s for s in result.statements if s.statement_type == "bs"][0]
        assert bs.accounting_standard == "jgaap"


# =============================================================================
# Tests: IFRS解析
# =============================================================================


class TestParseIFRS:
    """Tests for IFRS XBRL parsing."""

    def test_parse_ifrs_bs(self, parser: XBRLParser, ifrs_ixbrl_dir: Path) -> None:
        """Should extract IFRS BS items with scale."""
        result = parser.parse(ifrs_ixbrl_dir, doc_id="TEST002")

        bs = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "CurrentYear"
        ]
        assert len(bs) == 1

        items = {item.key: item for item in bs[0].items}
        # 93,601 * 10^6 = 93,601,000,000
        assert items["total_assets"].value == Decimal("93601000000")

    def test_parse_ifrs_pl(self, parser: XBRLParser, ifrs_ixbrl_dir: Path) -> None:
        """Should extract IFRS PL items."""
        result = parser.parse(ifrs_ixbrl_dir, doc_id="TEST002")

        pl = [
            s
            for s in result.statements
            if s.statement_type == "pl" and s.fiscal_year == "CurrentYear"
        ]
        assert len(pl) == 1

        items = {item.key: item for item in pl[0].items}
        assert items["revenue"].value == Decimal("48037000000")
        assert items["operating_income"].value == Decimal("4796000000")

    def test_parse_ifrs_cf(self, parser: XBRLParser, ifrs_ixbrl_dir: Path) -> None:
        """Should extract IFRS CF items with scale."""
        result = parser.parse(ifrs_ixbrl_dir, doc_id="TEST002")

        cf = [
            s
            for s in result.statements
            if s.statement_type == "cf" and s.fiscal_year == "CurrentYear"
        ]
        assert len(cf) == 1

        items = {item.key: item for item in cf[0].items}
        # 5,200 * 10^6 = 5,200,000,000
        assert items["operating_cf"].value == Decimal("5200000000")
        # -3,100 * 10^6 = -3,100,000,000
        assert items["investing_cf"].value == Decimal("-3100000000")
        # -1,800 * 10^6 = -1,800,000,000
        assert items["financing_cf"].value == Decimal("-1800000000")

    def test_accounting_standard_detection_ifrs(
        self, parser: XBRLParser, ifrs_ixbrl_dir: Path
    ) -> None:
        """Should detect IFRS accounting standard."""
        result = parser.parse(ifrs_ixbrl_dir, doc_id="TEST002")
        assert result.company_name == "IFRS株式会社"
        bs = [s for s in result.statements if s.statement_type == "bs"][0]
        assert bs.accounting_standard == "ifrs"


# =============================================================================
# Tests: 数値パース（scale/sign処理）
# =============================================================================


class TestNumericParsing:
    """Tests for numeric value parsing."""

    def test_scale_attribute(self, parser: XBRLParser, scale_ixbrl_dir: Path) -> None:
        """Should apply scale attribute correctly."""
        result = parser.parse(scale_ixbrl_dir, doc_id="TEST003")

        bs = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "CurrentYear"
        ]
        assert len(bs) == 1

        items = {item.key: item for item in bs[0].items}
        # 1,234 * 10^6 = 1,234,000,000
        assert items["total_assets"].value == Decimal("1234000000")

    def test_sign_attribute(self, parser: XBRLParser, scale_ixbrl_dir: Path) -> None:
        """Should apply sign='-' attribute correctly."""
        result = parser.parse(scale_ixbrl_dir, doc_id="TEST003")

        bs = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "CurrentYear"
        ]
        items = {item.key: item for item in bs[0].items}
        # 500 * 10^6 * -1 = -500,000,000
        assert items["net_assets"].value == Decimal("-500000000")

    def test_no_scale(self, parser: XBRLParser, scale_ixbrl_dir: Path) -> None:
        """Should handle scale=0 (no scaling)."""
        result = parser.parse(scale_ixbrl_dir, doc_id="TEST003")

        bs = [
            s
            for s in result.statements
            if s.statement_type == "bs" and s.fiscal_year == "CurrentYear"
        ]
        items = {item.key: item for item in bs[0].items}
        assert items["total_liabilities"].value == Decimal("1734000000")


# =============================================================================
# Tests: エラーケース
# =============================================================================


class TestErrorCases:
    """Tests for error handling."""

    def test_file_not_found(self, parser: XBRLParser) -> None:
        """Should raise FileNotFoundError for non-existent path."""
        with pytest.raises(FileNotFoundError):
            parser.parse(Path("/non/existent/path.zip"))

    def test_no_ixbrl_files(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should raise XBRLParseError when no iXBRL files found."""
        # Create directory structure without .htm files
        doc_dir = tmp_path / "XBRL" / "PublicDoc"
        doc_dir.mkdir(parents=True)
        (doc_dir / "data.xml").write_text("<xml></xml>")

        with pytest.raises(XBRLParseError, match="iXBRLファイル"):
            parser.parse(tmp_path, doc_id="TEST_EMPTY")

    def test_empty_financial_data(self, parser: XBRLParser, empty_ixbrl_dir: Path) -> None:
        """Should raise XBRLParseError when no financial data found."""
        with pytest.raises(XBRLParseError, match="財務データが見つかりません"):
            parser.parse(empty_ixbrl_dir, doc_id="TEST_NO_DATA")

    def test_unsupported_file_format(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should raise XBRLParseError for unsupported file format."""
        bad_file = tmp_path / "data.txt"
        bad_file.write_text("not xbrl")

        with pytest.raises(XBRLParseError, match="サポートされていないファイル形式"):
            parser.parse(bad_file, doc_id="TEST_BAD")


# =============================================================================
# Tests: ZIP展開
# =============================================================================


class TestZipExtraction:
    """Tests for ZIP file handling."""

    def test_parse_from_zip(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should extract and parse ZIP file."""
        import zipfile

        # Create a ZIP with iXBRL content
        zip_path = tmp_path / "S100TEST.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("XBRL/PublicDoc/test_ixbrl.htm", SAMPLE_IXBRL_JGAAP)

        result = parser.parse(zip_path, doc_id="S100TEST")
        assert result.doc_id == "S100TEST"
        assert result.company_name == "テスト株式会社"
        assert len(result.statements) > 0

    def test_invalid_zip(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should raise XBRLParseError for invalid ZIP file."""
        bad_zip = tmp_path / "bad.zip"
        bad_zip.write_text("not a zip file")

        with pytest.raises(XBRLParseError, match="ZIPファイルの展開に失敗"):
            parser.parse(bad_zip, doc_id="BAD_ZIP")


# =============================================================================
# Tests: フォールバックロジック
# =============================================================================


class TestFallbackLogic:
    """Tests for element name fallback."""

    def test_revenue_fallback(self, parser: XBRLParser, tmp_path: Path) -> None:
        """Should use fallback element names for revenue."""
        # Use OperatingRevenue1 instead of NetSales
        ixbrl = dedent("""\
            <html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL">
            <body>
            <ix:nonFraction name="jppfs_cor:Assets"
                contextRef="CurrentYearInstant" unitRef="JPY" decimals="0"
                scale="0">100</ix:nonFraction>
            <ix:nonFraction name="jppfs_cor:NetAssets"
                contextRef="CurrentYearInstant" unitRef="JPY" decimals="0"
                scale="0">40</ix:nonFraction>
            <ix:nonFraction name="jppfs_cor:Liabilities"
                contextRef="CurrentYearInstant" unitRef="JPY" decimals="0"
                scale="0">60</ix:nonFraction>
            <ix:nonFraction name="jppfs_cor:OperatingRevenue1"
                contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
                scale="0">999</ix:nonFraction>
            <ix:nonFraction name="jppfs_cor:OperatingIncome"
                contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
                scale="0">10</ix:nonFraction>
            <ix:nonFraction name="jppfs_cor:OrdinaryIncome"
                contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
                scale="0">9</ix:nonFraction>
            <ix:nonFraction name="jppfs_cor:ProfitLoss"
                contextRef="CurrentYearDuration" unitRef="JPY" decimals="0"
                scale="0">5</ix:nonFraction>
            </body>
            </html>
        """)
        doc_dir = tmp_path / "XBRL" / "PublicDoc"
        doc_dir.mkdir(parents=True)
        (doc_dir / "test_ixbrl.htm").write_text(ixbrl, encoding="utf-8")

        result = parser.parse(tmp_path, doc_id="FALLBACK_TEST")
        pl = [
            s
            for s in result.statements
            if s.statement_type == "pl" and s.fiscal_year == "CurrentYear"
        ]
        items = {item.key: item for item in pl[0].items}
        assert items["revenue"].value == Decimal("999")
        assert items["revenue"].element_name == "jppfs_cor:OperatingRevenue1"
        # ProfitLoss is fallback for net_income
        assert items["net_income"].value == Decimal("5")
        assert items["net_income"].element_name == "jppfs_cor:ProfitLoss"


# =============================================================================
# Tests: セキュリティ（パストラバーサル、ZIP爆弾対策）
# =============================================================================


class TestZipSecurity:
    """Tests for ZIP extraction security."""

    def test_zip_entry_count_limit(self, parser: XBRLParser, tmp_path: Path) -> None:
        """ZIPエントリ数が上限を超える場合にエラー."""
        import zipfile

        zip_path = tmp_path / "many_entries.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            for i in range(parser.MAX_ZIP_ENTRIES + 1):
                zf.writestr(f"file_{i}.txt", "x")

        with pytest.raises(XBRLParseError, match="ZIPエントリ数が上限を超過"):
            parser.parse(zip_path, doc_id="MANY")

    def test_zip_size_limit(self, parser: XBRLParser, tmp_path: Path) -> None:
        """ZIP展開後サイズが上限を超える場合にエラー."""
        import zipfile

        zip_path = tmp_path / "large.zip"
        # 圧縮率が高い繰り返しデータで大きなファイルを作成
        large_content = "A" * (parser.MAX_ZIP_SIZE_BYTES + 1)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("large_file.txt", large_content)

        with pytest.raises(XBRLParseError, match="ZIP展開後サイズが上限を超過"):
            parser.parse(zip_path, doc_id="LARGE")

    def test_zip_path_traversal(self, parser: XBRLParser, tmp_path: Path) -> None:
        """ZIPにパストラバーサルエントリが含まれる場合にエラー."""
        import zipfile

        zip_path = tmp_path / "traversal.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("../../etc/passwd", "malicious")

        with pytest.raises(XBRLParseError, match="パストラバーサル"):
            parser.parse(zip_path, doc_id="TRAVERSAL")

    def test_path_resolve_applied(self, parser: XBRLParser, tmp_path: Path) -> None:
        """冗長パス（..を含む）でも正常に解析できる."""
        doc_dir = tmp_path / "XBRL" / "PublicDoc"
        doc_dir.mkdir(parents=True)
        ixbrl_file = doc_dir / "test_ixbrl.htm"
        ixbrl_file.write_text(SAMPLE_IXBRL_JGAAP, encoding="utf-8")

        # ..を含む冗長パスを構築して渡す
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        redundant_path = subdir / ".."
        result = parser.parse(redundant_path, doc_id="RESOLVE_TEST")
        assert result.doc_id == "RESOLVE_TEST"
