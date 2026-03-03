"""XBRL taxonomy element name mappings."""

from __future__ import annotations

from enum import Enum


class AccountingStandard(str, Enum):
    """会計基準."""

    JGAAP = "jgaap"
    IFRS = "ifrs"


# =============================================================================
# 日本基準 (JGAAP) 要素名マッピング
# =============================================================================

# BS要素名（優先順）
BS_ELEMENTS_JGAAP: dict[str, list[str]] = {
    "total_assets": [
        "jppfs_cor:Assets",
    ],
    "net_assets": [
        "jppfs_cor:NetAssets",
    ],
    "total_liabilities": [
        "jppfs_cor:Liabilities",
    ],
}

# PL要素名（優先順）
PL_ELEMENTS_JGAAP: dict[str, list[str]] = {
    "revenue": [
        "jppfs_cor:NetSales",
        "jppfs_cor:Revenue",
        "jppfs_cor:OperatingRevenue1",
    ],
    "operating_income": [
        "jppfs_cor:OperatingIncome",
    ],
    "ordinary_income": [
        "jppfs_cor:OrdinaryIncome",
    ],
    "net_income": [
        "jppfs_cor:ProfitLossAttributableToOwnersOfParent",
        "jppfs_cor:ProfitLoss",
    ],
}

# =============================================================================
# IFRS 要素名マッピング
# =============================================================================

BS_ELEMENTS_IFRS: dict[str, list[str]] = {
    "total_assets": [
        "jpigp_cor:AssetsIFRS",
    ],
    "net_assets": [
        "jpigp_cor:EquityIFRS",
        "jpigp_cor:EquityAttributableToOwnersOfParentIFRS",
    ],
    "total_liabilities": [
        "jpigp_cor:LiabilitiesIFRS",
    ],
}

PL_ELEMENTS_IFRS: dict[str, list[str]] = {
    "revenue": [
        "jpigp_cor:RevenueIFRS",
    ],
    "operating_income": [
        "jpigp_cor:OperatingProfitLossIFRS",
    ],
    "ordinary_income": [
        # IFRSには経常利益の概念がないため、税引前利益で代替
        "jpigp_cor:ProfitLossBeforeTaxIFRS",
    ],
    "net_income": [
        "jpigp_cor:ProfitLossAttributableToOwnersOfParentIFRS",
        "jpigp_cor:ProfitLossIFRS",
    ],
}

# =============================================================================
# 日本語ラベル
# =============================================================================

ELEMENT_LABELS: dict[str, str] = {
    "total_assets": "総資産",
    "net_assets": "純資産",
    "total_liabilities": "負債合計",
    "revenue": "売上高",
    "operating_income": "営業利益",
    "ordinary_income": "経常利益",
    "net_income": "当期純利益",
}

# IFRS固有のラベル上書き
ELEMENT_LABELS_IFRS: dict[str, str] = {
    "net_assets": "資本合計",
    "ordinary_income": "税引前利益",
}

# =============================================================================
# 会計基準検出用のキーワード
# =============================================================================

IFRS_NAMESPACE_KEYWORDS: list[str] = [
    "jpigp_cor:",
    "ifrs-full:",
]


def get_elements_for_standard(
    statement_type: str,
    standard: AccountingStandard = AccountingStandard.JGAAP,
) -> dict[str, list[str]]:
    """指定された会計基準・財務諸表種別の要素名マッピングを返す.

    Args:
        statement_type: 財務諸表の種類 ("bs" | "pl").
        standard: 会計基準.

    Returns:
        要素名マッピング辞書.
    """
    if standard == AccountingStandard.IFRS:
        if statement_type == "bs":
            return BS_ELEMENTS_IFRS
        elif statement_type == "pl":
            return PL_ELEMENTS_IFRS
    elif standard == AccountingStandard.JGAAP:
        if statement_type == "bs":
            return BS_ELEMENTS_JGAAP
        elif statement_type == "pl":
            return PL_ELEMENTS_JGAAP
    return {}


def get_label(key: str, standard: AccountingStandard = AccountingStandard.JGAAP) -> str:
    """財務項目キーの日本語ラベルを返す.

    Args:
        key: 内部キー（例: "total_assets"）.
        standard: 会計基準.

    Returns:
        日本語ラベル.
    """
    if standard == AccountingStandard.IFRS and key in ELEMENT_LABELS_IFRS:
        return ELEMENT_LABELS_IFRS[key]
    return ELEMENT_LABELS.get(key, key)
