"""Tests for cli/commands/xbrl.py - cmd_xbrl function."""

from __future__ import annotations

import argparse
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest

from company_research_agent.cli.commands.xbrl import _print_statement_table, cmd_xbrl
from company_research_agent.core.exceptions import XBRLParseError
from company_research_agent.schemas.xbrl_schemas import (
    FinancialItem,
    FinancialStatementData,
    XBRLParseResult,
)


def _make_args(
    doc_id: str | None = None,
    file: str | None = None,
    unit: str = "auto",
) -> argparse.Namespace:
    """テスト用のargparse.Namespaceを作成."""
    return argparse.Namespace(doc_id=doc_id, file=file, unit=unit)


def _make_parse_result(doc_id: str = "S100TEST") -> XBRLParseResult:
    """テスト用のXBRLParseResultを作成."""
    return XBRLParseResult(
        doc_id=doc_id,
        company_name="テスト株式会社",
        statements=[
            FinancialStatementData(
                statement_type="bs",
                items=[
                    FinancialItem(
                        label="総資産",
                        key="total_assets",
                        value=Decimal("1000000000"),
                        element_name="jppfs_cor:Assets",
                    ),
                ],
                is_consolidated=True,
                fiscal_year="CurrentYear",
                accounting_standard="jgaap",
            ),
        ],
        strategy_used="beautifulsoup",
        warnings=[],
    )


class TestCmdXbrlNoArgs:
    """引数なしでエラーになるケース."""

    @pytest.mark.asyncio
    async def test_no_doc_id_and_no_file(self) -> None:
        """--doc-id も --file も指定なしでエラー."""
        args = _make_args()
        result = await cmd_xbrl(args)
        assert result == 1


class TestCmdXbrlWithFile:
    """--file 指定のテスト."""

    @pytest.mark.asyncio
    async def test_file_not_found(self, tmp_path: Path) -> None:
        """存在しないファイルを指定するとエラー."""
        args = _make_args(file=str(tmp_path / "nonexistent.zip"))
        result = await cmd_xbrl(args)
        assert result == 1

    @pytest.mark.asyncio
    async def test_file_parse_success(self, tmp_path: Path) -> None:
        """ファイル指定で正常に解析できる."""
        zip_file = tmp_path / "test.zip"
        zip_file.touch()

        mock_result = _make_parse_result()
        with patch.object(
            __import__(
                "company_research_agent.parsers.xbrl_parser", fromlist=["XBRLParser"]
            ).XBRLParser,
            "parse",
            return_value=mock_result,
        ):
            args = _make_args(file=str(zip_file))
            result = await cmd_xbrl(args)
            assert result == 0

    @pytest.mark.asyncio
    async def test_file_xbrl_parse_error(self, tmp_path: Path) -> None:
        """XBRLParseErrorが発生した場合にエラーコード1を返す."""
        zip_file = tmp_path / "bad.zip"
        zip_file.touch()

        with patch.object(
            __import__(
                "company_research_agent.parsers.xbrl_parser", fromlist=["XBRLParser"]
            ).XBRLParser,
            "parse",
            side_effect=XBRLParseError(message="テストエラー", xbrl_path=str(zip_file)),
        ):
            args = _make_args(file=str(zip_file))
            result = await cmd_xbrl(args)
            assert result == 1

    @pytest.mark.asyncio
    async def test_file_unexpected_error(self, tmp_path: Path) -> None:
        """予期しないエラーが発生した場合にエラーコード1を返す."""
        zip_file = tmp_path / "error.zip"
        zip_file.touch()

        with patch.object(
            __import__(
                "company_research_agent.parsers.xbrl_parser", fromlist=["XBRLParser"]
            ).XBRLParser,
            "parse",
            side_effect=RuntimeError("unexpected"),
        ):
            args = _make_args(file=str(zip_file))
            result = await cmd_xbrl(args)
            assert result == 1


class TestCmdXbrlWithDocId:
    """--doc-id 指定のテスト."""

    @pytest.mark.asyncio
    async def test_doc_id_not_found(self, tmp_path: Path) -> None:
        """ダウンロードディレクトリにZIPが見つからない."""
        with patch(
            "company_research_agent.cli.commands.xbrl.get_download_dir",
            return_value=tmp_path,
        ):
            args = _make_args(doc_id="S100NONE")
            result = await cmd_xbrl(args)
            assert result == 1

    @pytest.mark.asyncio
    async def test_doc_id_parse_success(self, tmp_path: Path) -> None:
        """doc-id指定で正常に解析できる."""
        # ダウンロードディレクトリにZIPを配置
        zip_file = tmp_path / "S100TEST.zip"
        zip_file.touch()

        mock_result = _make_parse_result()
        with (
            patch(
                "company_research_agent.cli.commands.xbrl.get_download_dir",
                return_value=tmp_path,
            ),
            patch.object(
                __import__(
                    "company_research_agent.parsers.xbrl_parser",
                    fromlist=["XBRLParser"],
                ).XBRLParser,
                "parse",
                return_value=mock_result,
            ),
        ):
            args = _make_args(doc_id="S100TEST")
            result = await cmd_xbrl(args)
            assert result == 0


class TestCmdXbrlWarnings:
    """警告表示のテスト."""

    @pytest.mark.asyncio
    async def test_warnings_displayed(self, tmp_path: Path) -> None:
        """警告がある場合でも正常終了する."""
        zip_file = tmp_path / "test.zip"
        zip_file.touch()

        result_with_warnings = _make_parse_result()
        result_with_warnings.warnings = ["売上高(revenue)が見つかりません"]

        with patch.object(
            __import__(
                "company_research_agent.parsers.xbrl_parser", fromlist=["XBRLParser"]
            ).XBRLParser,
            "parse",
            return_value=result_with_warnings,
        ):
            args = _make_args(file=str(zip_file))
            result = await cmd_xbrl(args)
            assert result == 0


class TestPrintStatementTable:
    """_print_statement_table のテスト."""

    def test_bs_table(self, capsys: pytest.CaptureFixture[str]) -> None:
        """BSテーブルが正しく表示される."""
        stmt = FinancialStatementData(
            statement_type="bs",
            items=[
                FinancialItem(
                    label="総資産",
                    key="total_assets",
                    value=Decimal("100000000"),
                    element_name="jppfs_cor:Assets",
                ),
            ],
            is_consolidated=True,
            fiscal_year="CurrentYear",
            accounting_standard="jgaap",
        )
        _print_statement_table(stmt)
        captured = capsys.readouterr()
        assert "貸借対照表(BS)" in captured.out
        assert "当期" in captured.out
        assert "連結" in captured.out
        assert "日本基準" in captured.out
        assert "総資産" in captured.out

    def test_pl_table_ifrs(self, capsys: pytest.CaptureFixture[str]) -> None:
        """IFRS PLテーブルが正しく表示される."""
        stmt = FinancialStatementData(
            statement_type="pl",
            items=[
                FinancialItem(
                    label="売上収益",
                    key="revenue",
                    value=Decimal("5000000000000"),
                    element_name="ifrs-full:Revenue",
                ),
            ],
            is_consolidated=True,
            fiscal_year="Prior1Year",
            accounting_standard="ifrs",
        )
        _print_statement_table(stmt)
        captured = capsys.readouterr()
        assert "損益計算書(PL)" in captured.out
        assert "前期" in captured.out
        assert "IFRS" in captured.out

    def test_none_value_display(self, capsys: pytest.CaptureFixture[str]) -> None:
        """None値が'(未取得)'と表示される."""
        stmt = FinancialStatementData(
            statement_type="bs",
            items=[
                FinancialItem(
                    label="総資産",
                    key="total_assets",
                    value=None,
                    element_name="",
                ),
            ],
            is_consolidated=False,
            fiscal_year="CurrentYear",
            accounting_standard="jgaap",
        )
        _print_statement_table(stmt)
        captured = capsys.readouterr()
        assert "(未取得)" in captured.out
        assert "単体" in captured.out

    def test_long_element_name_truncation(self, capsys: pytest.CaptureFixture[str]) -> None:
        """長い要素名が切り詰められる（コロン後が30文字超の場合）."""
        stmt = FinancialStatementData(
            statement_type="pl",
            items=[
                FinancialItem(
                    label="売上収益",
                    key="revenue",
                    value=Decimal("1000000"),
                    element_name="ns:AVeryLongElementNameThatExceedsThirtyCharactersLimit",
                ),
            ],
            is_consolidated=True,
            fiscal_year="CurrentYear",
            accounting_standard="ifrs",
        )
        _print_statement_table(stmt)
        captured = capsys.readouterr()
        assert "..." in captured.out
