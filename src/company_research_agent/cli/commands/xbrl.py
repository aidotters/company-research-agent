"""XBRL command implementation - XBRL financial data extraction."""

from __future__ import annotations

import argparse
from decimal import Decimal
from pathlib import Path

from company_research_agent.cli.config import get_download_dir
from company_research_agent.cli.output import (
    print_error,
    print_header,
    print_info,
    print_success,
    print_warning,
)
from company_research_agent.core.exceptions import XBRLParseError
from company_research_agent.parsers.xbrl_parser import XBRLParser
from company_research_agent.schemas.xbrl_schemas import FinancialStatementData


def _format_value(value: int | float | Decimal | None, unit: str = "auto") -> str:
    """金額を見やすくフォーマットする.

    Args:
        value: 金額（円単位）.
        unit: 表示単位 (auto/yen/man/oku/hyakuman).

    Returns:
        フォーマット済み文字列.
    """
    if value is None:
        return "(未取得)"
    v = int(value)

    if unit == "yen":
        return f"{v:,}円"
    elif unit == "man":
        return f"{v // 10_000:,}万円"
    elif unit == "oku":
        return f"{v // 100_000_000:,}億円"
    elif unit == "hyakuman":
        return f"{v // 1_000_000:,}百万円"

    # auto: 自動スケーリング
    if abs(v) >= 1_000_000_000_000:
        return f"{v / 1_000_000_000_000:,.1f}兆円"
    elif abs(v) >= 100_000_000:
        return f"{v / 100_000_000:,.0f}億円"
    elif abs(v) >= 10_000:
        return f"{v / 10_000:,.0f}万円"
    return f"{v:,}円"


def _print_statement_table(stmt: FinancialStatementData, unit: str = "auto") -> None:
    """財務諸表をテーブル形式で表示する.

    Args:
        stmt: 財務諸表データ.
        unit: 表示単位 (auto/yen/man/oku/hyakuman).
    """
    type_label = {"bs": "貸借対照表(BS)", "pl": "損益計算書(PL)", "cf": "CF計算書"}
    year_label = {"CurrentYear": "当期", "Prior1Year": "前期"}

    header = type_label.get(stmt.statement_type, stmt.statement_type)
    year = year_label.get(stmt.fiscal_year, stmt.fiscal_year)
    std = "IFRS" if stmt.accounting_standard == "ifrs" else "日本基準"
    scope = "連結" if stmt.is_consolidated else "単体"

    print(f"\n  [{header}] {year} / {scope} / {std}")
    print(f"  {'─' * 50}")
    print(f"  {'項目':<12} {'金額':>20} {'要素名'}")
    print(f"  {'─' * 50}")

    for item in stmt.items:
        value_str = _format_value(item.value, unit=unit)
        elem = item.element_name.split(":")[-1] if ":" in item.element_name else item.element_name
        # 要素名が長い場合は切り詰め
        if len(elem) > 30:
            elem = elem[:27] + "..."
        print(f"  {item.label:<12} {value_str:>20}  {elem}")


async def cmd_xbrl(args: argparse.Namespace) -> int:
    """XBRL解析コマンド.

    Returns:
        終了コード (0: 成功, 1: エラー)
    """
    print_header("XBRL財務データ抽出")

    doc_id: str | None = getattr(args, "doc_id", None)
    file_path: str | None = getattr(args, "file", None)

    if not doc_id and not file_path:
        print_error("--doc-id または --file を指定してください")
        return 1

    # XBRLファイルのパスを解決
    xbrl_path: Path | None = None

    if file_path:
        xbrl_path = Path(file_path)
        if not xbrl_path.exists():
            print_error(f"ファイルが見つかりません: {file_path}")
            return 1
    elif doc_id:
        # ダウンロードディレクトリからZIPを検索
        download_dir = get_download_dir()
        matches = list(download_dir.glob(f"**/{doc_id}.zip"))
        if not matches:
            print_error(f"XBRLファイルが見つかりません: {doc_id}")
            print_info("先に 'cra download --format xbrl' でダウンロードしてください")
            return 1
        xbrl_path = matches[0]
        print_info(f"ファイル: {xbrl_path}")

    if xbrl_path is None:
        print_error("XBRLファイルのパスを解決できません")
        return 1

    try:
        parser = XBRLParser()
        result = parser.parse(xbrl_path, doc_id=doc_id or "")

        # 結果表示
        if result.company_name:
            print(f"\n  企業名: {result.company_name}")
        print(f"  書類ID: {result.doc_id}")
        print(f"  解析戦略: {result.strategy_used}")

        unit: str = getattr(args, "unit", "auto")
        for stmt in result.statements:
            _print_statement_table(stmt, unit=unit)

        if result.warnings:
            print()
            for w in result.warnings:
                print_warning(w)

        print()
        print_success(f"解析完了 ({len(result.statements)}件の財務諸表を抽出)")
        return 0

    except XBRLParseError as e:
        print_error(f"XBRL解析エラー: {e}")
        return 1
    except FileNotFoundError as e:
        print_error(f"ファイルエラー: {e}")
        return 1
    except Exception as e:
        print_error(f"予期しないエラー: {e}")
        return 1
