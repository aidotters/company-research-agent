"""Tests for XBRL _format_value with unit option."""

from __future__ import annotations

from decimal import Decimal

import pytest

from company_research_agent.cli.commands.xbrl import _format_value


class TestFormatValueAuto:
    """unit='auto' (デフォルト) の自動スケーリングテスト."""

    def test_none_value(self) -> None:
        assert _format_value(None) == "(未取得)"

    def test_trillion(self) -> None:
        assert _format_value(93_601_350_000_000) == "93.6兆円"

    def test_billion(self) -> None:
        assert _format_value(12_345_678_900) == "123億円"

    def test_ten_thousand(self) -> None:
        assert _format_value(5_000_000) == "500万円"

    def test_small_value(self) -> None:
        assert _format_value(9_999) == "9,999円"

    def test_zero(self) -> None:
        assert _format_value(0) == "0円"

    def test_negative_trillion(self) -> None:
        assert _format_value(-2_000_000_000_000) == "-2.0兆円"

    def test_decimal_value(self) -> None:
        assert _format_value(Decimal("100000000")) == "1億円"


class TestFormatValueYen:
    """unit='yen' のテスト."""

    def test_large_value(self) -> None:
        assert _format_value(93_601_350_000_000, unit="yen") == "93,601,350,000,000円"

    def test_small_value(self) -> None:
        assert _format_value(1_234, unit="yen") == "1,234円"

    def test_zero(self) -> None:
        assert _format_value(0, unit="yen") == "0円"

    def test_negative(self) -> None:
        assert _format_value(-5_000, unit="yen") == "-5,000円"


class TestFormatValueMan:
    """unit='man' (万円) のテスト."""

    def test_large_value(self) -> None:
        assert _format_value(93_601_350_000_000, unit="man") == "9,360,135,000万円"

    def test_exact(self) -> None:
        assert _format_value(50_000, unit="man") == "5万円"

    def test_truncation(self) -> None:
        # 端数は切り捨て
        assert _format_value(15_999, unit="man") == "1万円"


class TestFormatValueOku:
    """unit='oku' (億円) のテスト."""

    def test_large_value(self) -> None:
        assert _format_value(93_601_350_000_000, unit="oku") == "936,013億円"

    def test_exact(self) -> None:
        assert _format_value(500_000_000, unit="oku") == "5億円"

    def test_truncation(self) -> None:
        assert _format_value(199_999_999, unit="oku") == "1億円"


class TestFormatValueHyakuman:
    """unit='hyakuman' (百万円) のテスト."""

    def test_large_value(self) -> None:
        assert _format_value(93_601_350_000_000, unit="hyakuman") == "93,601,350百万円"

    def test_exact(self) -> None:
        assert _format_value(5_000_000, unit="hyakuman") == "5百万円"

    def test_truncation(self) -> None:
        assert _format_value(1_999_999, unit="hyakuman") == "1百万円"


class TestFormatValueNone:
    """None値は全unitで同じ結果."""

    @pytest.mark.parametrize("unit", ["auto", "yen", "man", "oku", "hyakuman"])
    def test_none_returns_placeholder(self, unit: str) -> None:
        assert _format_value(None, unit=unit) == "(未取得)"
