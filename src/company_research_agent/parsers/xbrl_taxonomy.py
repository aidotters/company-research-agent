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
        "jppfs_cor:OperatingRevenue1",  # 小売業等の営業収益（トップライン）
        "jppfs_cor:NetSales",  # 製造業等の売上高
        "jppfs_cor:OrdinaryIncomeBNK",  # 銀行業の経常収益（トップライン）
        "jppfs_cor:Revenue",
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

# CF要素名（優先順）
CF_ELEMENTS_JGAAP: dict[str, list[str]] = {
    "operating_cf": [
        "jppfs_cor:NetCashProvidedByUsedInOperatingActivities",
    ],
    "investing_cf": [
        "jppfs_cor:NetCashProvidedByUsedInInvestingActivities",
        "jppfs_cor:NetCashProvidedByUsedInInvestmentActivities",
    ],
    "financing_cf": [
        "jppfs_cor:NetCashProvidedByUsedInFinancingActivities",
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

CF_ELEMENTS_IFRS: dict[str, list[str]] = {
    "operating_cf": [
        "jpigp_cor:CashFlowsFromUsedInOperatingActivitiesIFRS",
        "jpigp_cor:NetCashProvidedByUsedInOperatingActivitiesIFRS",
    ],
    "investing_cf": [
        "jpigp_cor:CashFlowsFromUsedInInvestingActivitiesIFRS",
        "jpigp_cor:NetCashProvidedByUsedInInvestingActivitiesIFRS",
    ],
    "financing_cf": [
        "jpigp_cor:CashFlowsFromUsedInFinancingActivitiesIFRS",
        "jpigp_cor:NetCashProvidedByUsedInFinancingActivitiesIFRS",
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
    "operating_cf": "営業CF",
    "investing_cf": "投資CF",
    "financing_cf": "財務CF",
}

# IFRS固有のラベル上書き
ELEMENT_LABELS_IFRS: dict[str, str] = {
    "net_assets": "資本合計",
    "ordinary_income": "税引前利益",
}

# 要素名に基づくラベル上書き（業種別のトップライン表記対応）
ELEMENT_NAME_LABELS: dict[str, str] = {
    "jppfs_cor:OperatingRevenue1": "営業収益",
    "jppfs_cor:OrdinaryIncomeBNK": "経常収益",
}

# フォールバックで見つかった企業固有要素のラベル上書き
# キー: 要素名のローカル部分（プレフィックスなし）
FALLBACK_ELEMENT_LABELS: dict[str, str] = {
    "TotalNetRevenuesIFRS": "営業収益",
    "SalesAndFinancialServicesRevenueIFRS": "売上高及び金融ビジネス収入",
    "OperatingRevenuesIFRS": "営業収益",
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
        statement_type: 財務諸表の種類 ("bs" | "pl" | "cf").
        standard: 会計基準.

    Returns:
        要素名マッピング辞書.
    """
    if standard == AccountingStandard.IFRS:
        if statement_type == "bs":
            return BS_ELEMENTS_IFRS
        elif statement_type == "pl":
            return PL_ELEMENTS_IFRS
        elif statement_type == "cf":
            return CF_ELEMENTS_IFRS
    elif standard == AccountingStandard.JGAAP:
        if statement_type == "bs":
            return BS_ELEMENTS_JGAAP
        elif statement_type == "pl":
            return PL_ELEMENTS_JGAAP
        elif statement_type == "cf":
            return CF_ELEMENTS_JGAAP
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
