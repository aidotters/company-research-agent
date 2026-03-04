"""XBRL/iXBRL parser for extracting financial statement data."""

from __future__ import annotations

import logging
import re
import zipfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

from bs4 import BeautifulSoup, Tag

from company_research_agent.core.exceptions import XBRLParseError
from company_research_agent.parsers.xbrl_taxonomy import (
    ELEMENT_NAME_LABELS,
    FALLBACK_ELEMENT_LABELS,
    IFRS_NAMESPACE_KEYWORDS,
    AccountingStandard,
    get_elements_for_standard,
    get_label,
)
from company_research_agent.schemas.xbrl_schemas import (
    FinancialItem,
    FinancialStatementData,
    XBRLParseResult,
)

logger = logging.getLogger(__name__)


class XBRLParser:
    """XBRL/iXBRL解析パーサー.

    EDINETからダウンロードしたXBRL ZIPファイルを解析し、
    財務三表（BS/PL/CF）の主要項目を抽出する。

    Example:
        parser = XBRLParser()
        result = parser.parse(Path("downloads/.../S100VWVY.zip"))
        for stmt in result.statements:
            for item in stmt.items:
                print(f"{item.label}: {item.value}")
    """

    # ZIP展開時の安全制限
    MAX_ZIP_SIZE_BYTES: int = 100 * 1024 * 1024  # 100MB
    MAX_ZIP_ENTRIES: int = 1000

    def parse(self, xbrl_path: Path, doc_id: str = "") -> XBRLParseResult:
        """XBRLファイルを解析し、財務データを返す.

        Args:
            xbrl_path: XBRL ZIPファイルまたは展開済みディレクトリのパス.
            doc_id: EDINET書類ID.

        Returns:
            XBRL解析結果.

        Raises:
            XBRLParseError: 解析に失敗した場合.
            FileNotFoundError: ファイルが見つからない場合.
        """
        if not xbrl_path.exists():
            raise FileNotFoundError(f"XBRL file not found: {xbrl_path}")

        if not doc_id:
            doc_id = xbrl_path.stem

        doc_dir = self._resolve_doc_dir(xbrl_path)
        ixbrl_files = self._find_ixbrl_files(doc_dir)

        if not ixbrl_files:
            raise XBRLParseError(
                message="iXBRLファイル(.htm)が見つかりません",
                xbrl_path=str(xbrl_path),
            )

        return self._parse_with_beautifulsoup(ixbrl_files, doc_id, str(xbrl_path))

    def _resolve_doc_dir(self, xbrl_path: Path) -> Path:
        """ZIPファイルまたはディレクトリからPublicDocディレクトリを解決する.

        Args:
            xbrl_path: ZIPファイルまたはディレクトリのパス.

        Returns:
            PublicDocディレクトリのパス.

        Raises:
            XBRLParseError: ZIPの展開に失敗した場合.
        """
        # パストラバーサル防止: パスを正規化
        xbrl_path = xbrl_path.resolve()

        if xbrl_path.is_dir():
            # ディレクトリの場合、XBRL/PublicDocを探す
            public_doc = xbrl_path / "XBRL" / "PublicDoc"
            if public_doc.exists():
                return public_doc
            return xbrl_path

        if xbrl_path.suffix.lower() == ".zip":
            extract_dir = xbrl_path.parent / xbrl_path.stem
            if not extract_dir.exists():
                try:
                    self._safe_extract_zip(xbrl_path, extract_dir)
                    logger.info(f"ZIP展開完了: {extract_dir}")
                except zipfile.BadZipFile as e:
                    raise XBRLParseError(
                        message=f"ZIPファイルの展開に失敗: {e}",
                        xbrl_path=str(xbrl_path),
                    ) from e

            public_doc = extract_dir / "XBRL" / "PublicDoc"
            if public_doc.exists():
                return public_doc
            return extract_dir

        raise XBRLParseError(
            message=f"サポートされていないファイル形式: {xbrl_path.suffix}",
            xbrl_path=str(xbrl_path),
        )

    def _safe_extract_zip(self, zip_path: Path, extract_dir: Path) -> None:
        """ZIPファイルをサイズ・エントリ数を検証してから安全に展開する.

        Args:
            zip_path: ZIPファイルのパス.
            extract_dir: 展開先ディレクトリ.

        Raises:
            XBRLParseError: サイズ超過やパストラバーサル検出時.
            zipfile.BadZipFile: 不正なZIPファイル.
        """
        with zipfile.ZipFile(zip_path, "r") as zf:
            entries = zf.infolist()

            # エントリ数チェック
            if len(entries) > self.MAX_ZIP_ENTRIES:
                msg = f"ZIPエントリ数が上限を超過: {len(entries)} > {self.MAX_ZIP_ENTRIES}"
                raise XBRLParseError(message=msg, xbrl_path=str(zip_path))

            # 展開後の合計サイズチェック
            total_size = sum(info.file_size for info in entries)
            if total_size > self.MAX_ZIP_SIZE_BYTES:
                max_mb = self.MAX_ZIP_SIZE_BYTES // (1024 * 1024)
                msg = f"ZIP展開後サイズが上限を超過: {total_size:,} bytes > {max_mb}MB"
                raise XBRLParseError(message=msg, xbrl_path=str(zip_path))

            # パストラバーサルチェック
            extract_dir_resolved = str(extract_dir.resolve()) + "/"
            for info in entries:
                target = (extract_dir / info.filename).resolve()
                if not str(target).startswith(extract_dir_resolved):
                    raise XBRLParseError(
                        message=f"ZIPにパストラバーサルを含むエントリを検出: {info.filename}",
                        xbrl_path=str(zip_path),
                    )

            zf.extractall(extract_dir)

    def _find_ixbrl_files(self, doc_dir: Path) -> list[Path]:
        """ディレクトリからiXBRLファイル(.htm)を検索する.

        Args:
            doc_dir: 検索対象ディレクトリ.

        Returns:
            iXBRLファイルのパスリスト（ソート済み）.
        """
        htm_files = sorted(doc_dir.glob("*_ixbrl.htm"))
        if not htm_files:
            # フォールバック: .htm全体を検索
            htm_files = sorted(doc_dir.glob("*.htm"))
        return htm_files

    def _parse_with_beautifulsoup(
        self,
        ixbrl_files: list[Path],
        doc_id: str,
        xbrl_path_str: str,
    ) -> XBRLParseResult:
        """BeautifulSoupでiXBRLファイルを解析する.

        Args:
            ixbrl_files: iXBRLファイルのリスト.
            doc_id: 書類ID.
            xbrl_path_str: 元ファイルパス（エラー報告用）.

        Returns:
            XBRL解析結果.
        """
        warnings: list[str] = []
        all_facts: list[dict[str, str]] = []
        company_name: str | None = None

        for ixbrl_file in ixbrl_files:
            try:
                content = ixbrl_file.read_text(encoding="utf-8")
                soup = BeautifulSoup(content, "lxml")

                # 企業名を取得（headerファイルから）
                if company_name is None:
                    company_name = self._extract_company_name(soup)

                # ix:nonFraction タグから数値データを収集
                for tag in soup.find_all("ix:nonfraction"):
                    fact = self._extract_fact(tag)
                    if fact:
                        all_facts.append(fact)

            except Exception as e:
                warnings.append(f"ファイル読み込みエラー ({ixbrl_file.name}): {e}")
                logger.warning(f"iXBRLファイル解析エラー: {ixbrl_file.name}: {e}")

        if not all_facts:
            raise XBRLParseError(
                message="財務データが見つかりません",
                xbrl_path=xbrl_path_str,
            )

        # 会計基準を判定
        standard = self._detect_accounting_standard(all_facts)
        logger.info(f"検出した会計基準: {standard.value}")

        # 財務諸表を構築
        statements: list[FinancialStatementData] = []

        for fiscal_year in ["CurrentYear", "Prior1Year"]:
            for stmt_type in ["bs", "pl", "cf"]:
                stmt = self._build_statement(all_facts, stmt_type, fiscal_year, standard, warnings)
                if stmt and any(item.value is not None for item in stmt.items):
                    statements.append(stmt)

        if not statements:
            raise XBRLParseError(
                message="BS/PL/CFの主要項目を抽出できません",
                xbrl_path=xbrl_path_str,
            )

        return XBRLParseResult(
            doc_id=doc_id,
            company_name=company_name,
            statements=statements,
            strategy_used="beautifulsoup",
            warnings=warnings,
        )

    def _extract_fact(self, tag: Tag) -> dict[str, str] | None:
        """ix:nonFractionタグから数値ファクトを抽出する.

        Args:
            tag: BeautifulSoupのTagオブジェクト.

        Returns:
            ファクト辞書。抽出できない場合はNone.
        """
        name = tag.get("name")
        if not name:
            return None

        # lxmlはHTML属性を小文字化するため、contextref/contextRefの両方を試す
        context_ref = tag.get("contextref") or tag.get("contextRef") or ""

        return {
            "name": str(name),
            "contextref": str(context_ref),
            "scale": str(tag.get("scale") or "0"),
            "sign": str(tag.get("sign") or ""),
            "decimals": str(tag.get("decimals") or ""),
            "value_text": tag.get_text(strip=True),
        }

    def _extract_company_name(self, soup: BeautifulSoup) -> str | None:
        """iXBRLから企業名を抽出する.

        Args:
            soup: BeautifulSoupオブジェクト.

        Returns:
            企業名。見つからない場合はNone.
        """
        # DEIの企業名要素を探す
        name_elements = [
            "jpdei_cor:FilerNameInJapaneseDEI",
            "jpdei_cor:CompanyNameInJapaneseDEI",
        ]
        for elem_name in name_elements:
            tag = soup.find("ix:nonnumeric", attrs={"name": elem_name})
            if tag:
                return tag.get_text(strip=True)
        return None

    def _detect_accounting_standard(self, facts: list[dict[str, str]]) -> AccountingStandard:
        """ファクトの要素名から会計基準を自動判定する.

        Args:
            facts: 抽出されたファクトのリスト.

        Returns:
            検出した会計基準.
        """
        for fact in facts:
            name = fact["name"]
            for keyword in IFRS_NAMESPACE_KEYWORDS:
                if keyword in name:
                    return AccountingStandard.IFRS
        return AccountingStandard.JGAAP

    def _build_statement(
        self,
        all_facts: list[dict[str, str]],
        statement_type: str,
        fiscal_year: str,
        standard: AccountingStandard,
        warnings: list[str],
    ) -> FinancialStatementData | None:
        """ファクトリストから財務諸表データを構築する.

        Args:
            all_facts: 全ファクトリスト.
            statement_type: "bs", "pl", or "cf".
            fiscal_year: "CurrentYear" or "Prior1Year".
            standard: 会計基準.
            warnings: 警告リスト（追記される）.

        Returns:
            財務諸表データ。構築できない場合はNone.
        """
        elements = get_elements_for_standard(statement_type, standard)
        if not elements:
            return None

        # コンテキストのパターンを決定
        # BSはInstant（時点）、PLはDuration（期間）
        if statement_type == "bs":
            context_pattern = f"{fiscal_year}Instant"
        else:
            context_pattern = f"{fiscal_year}Duration"

        items: list[FinancialItem] = []

        for key, element_candidates in elements.items():
            item = self._find_financial_item(
                all_facts, key, element_candidates, context_pattern, standard, warnings
            )
            items.append(item)

        return FinancialStatementData(
            statement_type=statement_type,
            items=items,
            is_consolidated=True,  # デフォルトは連結
            fiscal_year=fiscal_year,
            accounting_standard=standard.value,
        )

    def _find_financial_item(
        self,
        all_facts: list[dict[str, str]],
        key: str,
        element_candidates: list[str],
        context_pattern: str,
        standard: AccountingStandard,
        warnings: list[str],
    ) -> FinancialItem:
        """指定された要素名候補からファクトを検索し、FinancialItemを返す.

        Args:
            all_facts: 全ファクトリスト.
            key: 内部キー（例: "total_assets"）.
            element_candidates: 要素名候補リスト.
            context_pattern: コンテキストのパターン文字列.
            standard: 会計基準.
            warnings: 警告リスト.

        Returns:
            FinancialItem.
        """
        label = get_label(key, standard)

        for element_name in element_candidates:
            for fact in all_facts:
                if fact["name"] != element_name:
                    continue

                ctx = fact["contextref"]
                # 連結データを優先（NonConsolidatedを含まないコンテキスト）
                if context_pattern not in ctx:
                    continue
                if "NonConsolidated" in ctx:
                    continue
                # セグメント情報を除外（_xxxMember を含むコンテキスト）
                if re.search(r"_\w+Member$", ctx):
                    continue

                value = self._parse_numeric_value(fact)
                if value is not None:
                    display_label = ELEMENT_NAME_LABELS.get(element_name, label)
                    return FinancialItem(
                        label=display_label,
                        key=key,
                        value=value,
                        element_name=element_name,
                    )

        # IFRS企業で標準要素が見つからない場合、企業固有要素のフォールバック
        if standard == AccountingStandard.IFRS:
            fallback = self._find_ifrs_fallback(all_facts, key, context_pattern)
            if fallback is not None:
                local_name = fallback[1].split(":")[-1] if ":" in fallback[1] else fallback[1]
                fallback_label = FALLBACK_ELEMENT_LABELS.get(local_name, label)
                return FinancialItem(
                    label=fallback_label,
                    key=key,
                    value=fallback[0],
                    element_name=fallback[1],
                )

        warnings.append(f"{label}({key})が見つかりません")
        return FinancialItem(
            label=label,
            key=key,
            value=None,
            element_name="",
        )

    def _find_ifrs_fallback(
        self,
        all_facts: list[dict[str, str]],
        key: str,
        context_pattern: str,
    ) -> tuple[Decimal, str] | None:
        """IFRS企業の企業固有要素からフォールバック取得する.

        Args:
            all_facts: 全ファクトリスト.
            key: 内部キー.
            context_pattern: コンテキストのパターン.

        Returns:
            (value, element_name) のタプル。見つからない場合はNone.
        """
        # IFRS企業固有要素のパターン（企業拡張タクソノミ）
        # 各パターンは要素名の末尾（IFRS接尾辞の直前）に一致する必要がある
        # 例: "RevenueIFRS" の末尾が "RevenueIFRS" にマッチ
        fallback_patterns: dict[str, list[re.Pattern[str]]] = {
            "revenue": [
                re.compile(r"SalesAndFinancialServicesRevenueIFRS$"),
                re.compile(r"TotalNetRevenuesIFRS$"),
                re.compile(r"SalesRevenuesIFRS$"),
                re.compile(r"OperatingRevenuesIFRS$"),
                re.compile(r"NetSalesIFRS$"),
            ],
            "operating_income": [
                re.compile(r"OperatingProfitLossIFRS$"),
                re.compile(r"OperatingIncomeIFRS$"),
            ],
            "net_income": [
                re.compile(r"ProfitLossAttributableToOwnersOfParentIFRS$"),
            ],
            "operating_cf": [
                re.compile(r"CashFlowsFromUsedInOperatingActivitiesIFRS$"),
            ],
            "investing_cf": [
                re.compile(r"CashFlowsFromUsedInInvestingActivitiesIFRS$"),
            ],
            "financing_cf": [
                re.compile(r"CashFlowsFromUsedInFinancingActivitiesIFRS$"),
            ],
        }

        regex_patterns = fallback_patterns.get(key, [])
        for pattern in regex_patterns:
            for fact in all_facts:
                name = fact["name"]
                ctx = fact["contextref"]

                # コロン以降の要素名部分でマッチ
                local_name = name.split(":")[-1] if ":" in name else name
                if not pattern.search(local_name):
                    continue
                if context_pattern not in ctx:
                    continue
                if "NonConsolidated" in ctx:
                    continue
                if re.search(r"_\w+Member$", ctx):
                    continue

                value = self._parse_numeric_value(fact)
                if value is not None:
                    return (value, name)

        return None

    def _parse_numeric_value(self, fact: dict[str, str]) -> Decimal | None:
        """ファクトから数値をパースする.

        scale属性とsign属性を考慮して正確な値を返す。

        Args:
            fact: ファクト辞書.

        Returns:
            パースされた数値（円単位）。パース失敗時はNone.
        """
        value_text = fact["value_text"].replace(",", "").replace(" ", "").strip()

        if not value_text or value_text == "-":
            return None

        try:
            value = Decimal(value_text)
        except InvalidOperation:
            return None

        # scale属性の処理
        scale_str = fact.get("scale", "0")
        try:
            scale = int(scale_str)
            if scale != 0:
                value = value * Decimal(10) ** scale
        except (ValueError, InvalidOperation):
            pass

        # sign属性の処理（負数）
        if fact.get("sign") == "-":
            value = -value

        return value
