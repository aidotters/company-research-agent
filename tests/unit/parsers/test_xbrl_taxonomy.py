"""Tests for XBRL taxonomy element name mappings."""

from company_research_agent.parsers.xbrl_taxonomy import (
    BS_ELEMENTS_IFRS,
    BS_ELEMENTS_JGAAP,
    CF_ELEMENTS_IFRS,
    CF_ELEMENTS_JGAAP,
    ELEMENT_LABELS,
    PL_ELEMENTS_IFRS,
    PL_ELEMENTS_JGAAP,
    AccountingStandard,
    get_elements_for_standard,
    get_label,
)


class TestAccountingStandard:
    """Tests for AccountingStandard enum."""

    def test_jgaap_value(self) -> None:
        """JGAAP should have value 'jgaap'."""
        assert AccountingStandard.JGAAP.value == "jgaap"

    def test_ifrs_value(self) -> None:
        """IFRS should have value 'ifrs'."""
        assert AccountingStandard.IFRS.value == "ifrs"


class TestBSElementsJGAAP:
    """Tests for JGAAP BS element mappings."""

    def test_has_total_assets(self) -> None:
        """BS should have total_assets mapping."""
        assert "total_assets" in BS_ELEMENTS_JGAAP
        assert "jppfs_cor:Assets" in BS_ELEMENTS_JGAAP["total_assets"]

    def test_has_net_assets(self) -> None:
        """BS should have net_assets mapping."""
        assert "net_assets" in BS_ELEMENTS_JGAAP
        assert "jppfs_cor:NetAssets" in BS_ELEMENTS_JGAAP["net_assets"]

    def test_has_total_liabilities(self) -> None:
        """BS should have total_liabilities mapping."""
        assert "total_liabilities" in BS_ELEMENTS_JGAAP
        assert "jppfs_cor:Liabilities" in BS_ELEMENTS_JGAAP["total_liabilities"]

    def test_all_elements_have_candidates(self) -> None:
        """All BS elements should have at least one candidate."""
        for key, candidates in BS_ELEMENTS_JGAAP.items():
            assert len(candidates) >= 1, f"{key} has no candidates"


class TestPLElementsJGAAP:
    """Tests for JGAAP PL element mappings."""

    def test_has_all_required_elements(self) -> None:
        """PL should have all 4 required elements."""
        required = ["revenue", "operating_income", "ordinary_income", "net_income"]
        for key in required:
            assert key in PL_ELEMENTS_JGAAP, f"Missing PL element: {key}"

    def test_revenue_has_fallback_candidates(self) -> None:
        """Revenue should have multiple element candidates for fallback."""
        assert len(PL_ELEMENTS_JGAAP["revenue"]) >= 2


class TestCFElementsJGAAP:
    """Tests for JGAAP CF element mappings."""

    def test_has_operating_cf(self) -> None:
        """CF should have operating_cf mapping."""
        assert "operating_cf" in CF_ELEMENTS_JGAAP
        assert (
            "jppfs_cor:NetCashProvidedByUsedInOperatingActivities"
            in CF_ELEMENTS_JGAAP["operating_cf"]
        )

    def test_has_investing_cf(self) -> None:
        """CF should have investing_cf mapping."""
        assert "investing_cf" in CF_ELEMENTS_JGAAP
        assert (
            "jppfs_cor:NetCashProvidedByUsedInInvestingActivities"
            in CF_ELEMENTS_JGAAP["investing_cf"]
        )

    def test_has_financing_cf(self) -> None:
        """CF should have financing_cf mapping."""
        assert "financing_cf" in CF_ELEMENTS_JGAAP
        assert (
            "jppfs_cor:NetCashProvidedByUsedInFinancingActivities"
            in CF_ELEMENTS_JGAAP["financing_cf"]
        )

    def test_all_elements_have_candidates(self) -> None:
        """All CF elements should have at least one candidate."""
        for key, candidates in CF_ELEMENTS_JGAAP.items():
            assert len(candidates) >= 1, f"{key} has no candidates"


class TestCFElementsIFRS:
    """Tests for IFRS CF element mappings."""

    def test_has_all_cf_elements(self) -> None:
        """IFRS CF should have all 3 required elements."""
        required = ["operating_cf", "investing_cf", "financing_cf"]
        for key in required:
            assert key in CF_ELEMENTS_IFRS, f"Missing IFRS CF element: {key}"

    def test_ifrs_cf_elements_contain_ifrs_keyword(self) -> None:
        """IFRS CF element names should contain IFRS-related namespace."""
        for key, candidates in CF_ELEMENTS_IFRS.items():
            for candidate in candidates:
                assert "jpigp_cor:" in candidate, (
                    f"{key}: {candidate} doesn't contain IFRS namespace"
                )


class TestIFRSElements:
    """Tests for IFRS element mappings."""

    def test_bs_ifrs_has_required_elements(self) -> None:
        """IFRS BS should have total_assets, net_assets, total_liabilities."""
        assert "total_assets" in BS_ELEMENTS_IFRS
        assert "net_assets" in BS_ELEMENTS_IFRS
        assert "total_liabilities" in BS_ELEMENTS_IFRS

    def test_pl_ifrs_has_required_elements(self) -> None:
        """IFRS PL should have all 4 required elements."""
        required = ["revenue", "operating_income", "ordinary_income", "net_income"]
        for key in required:
            assert key in PL_ELEMENTS_IFRS, f"Missing IFRS PL element: {key}"

    def test_ifrs_elements_contain_ifrs_keyword(self) -> None:
        """IFRS element names should contain IFRS-related namespace."""
        for elements in [BS_ELEMENTS_IFRS, PL_ELEMENTS_IFRS]:
            for key, candidates in elements.items():
                for candidate in candidates:
                    assert "jpigp_cor:" in candidate, (
                        f"{key}: {candidate} doesn't contain IFRS namespace"
                    )


class TestElementLabels:
    """Tests for element label mappings."""

    def test_all_keys_have_labels(self) -> None:
        """All element keys should have Japanese labels."""
        all_keys = (
            set(BS_ELEMENTS_JGAAP.keys())
            | set(PL_ELEMENTS_JGAAP.keys())
            | set(CF_ELEMENTS_JGAAP.keys())
        )
        for key in all_keys:
            assert key in ELEMENT_LABELS, f"Missing label for: {key}"

    def test_labels_are_japanese(self) -> None:
        """Labels should be in Japanese."""
        for key, label in ELEMENT_LABELS.items():
            # Check that label contains at least one CJK character
            has_cjk = any("\u4e00" <= c <= "\u9fff" for c in label)
            assert has_cjk, f"Label for {key} is not Japanese: {label}"


class TestGetElementsForStandard:
    """Tests for get_elements_for_standard function."""

    def test_jgaap_bs(self) -> None:
        """Should return JGAAP BS elements."""
        result = get_elements_for_standard("bs", AccountingStandard.JGAAP)
        assert result == BS_ELEMENTS_JGAAP

    def test_jgaap_pl(self) -> None:
        """Should return JGAAP PL elements."""
        result = get_elements_for_standard("pl", AccountingStandard.JGAAP)
        assert result == PL_ELEMENTS_JGAAP

    def test_ifrs_bs(self) -> None:
        """Should return IFRS BS elements."""
        result = get_elements_for_standard("bs", AccountingStandard.IFRS)
        assert result == BS_ELEMENTS_IFRS

    def test_ifrs_pl(self) -> None:
        """Should return IFRS PL elements."""
        result = get_elements_for_standard("pl", AccountingStandard.IFRS)
        assert result == PL_ELEMENTS_IFRS

    def test_jgaap_cf(self) -> None:
        """Should return JGAAP CF elements."""
        result = get_elements_for_standard("cf", AccountingStandard.JGAAP)
        assert result == CF_ELEMENTS_JGAAP

    def test_ifrs_cf(self) -> None:
        """Should return IFRS CF elements."""
        result = get_elements_for_standard("cf", AccountingStandard.IFRS)
        assert result == CF_ELEMENTS_IFRS

    def test_unknown_type_returns_empty(self) -> None:
        """Should return empty dict for unknown statement type."""
        result = get_elements_for_standard("xx", AccountingStandard.JGAAP)
        assert result == {}

    def test_default_standard_is_jgaap(self) -> None:
        """Default standard should be JGAAP."""
        result = get_elements_for_standard("bs")
        assert result == BS_ELEMENTS_JGAAP


class TestGetLabel:
    """Tests for get_label function."""

    def test_jgaap_label(self) -> None:
        """Should return JGAAP label."""
        assert get_label("total_assets") == "総資産"
        assert get_label("net_assets") == "純資産"

    def test_ifrs_label_override(self) -> None:
        """IFRS should override specific labels."""
        assert get_label("net_assets", AccountingStandard.IFRS) == "資本合計"
        assert get_label("ordinary_income", AccountingStandard.IFRS) == "税引前利益"

    def test_ifrs_label_fallback(self) -> None:
        """IFRS should fall back to default labels for non-overridden keys."""
        assert get_label("total_assets", AccountingStandard.IFRS) == "総資産"

    def test_unknown_key_returns_key(self) -> None:
        """Unknown key should return the key itself."""
        assert get_label("unknown_key") == "unknown_key"
