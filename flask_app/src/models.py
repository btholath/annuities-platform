"""
models.py — Annuity Data Models
================================
Loads and wraps the annuities.csv dataset produced by
data/generate_data.py in the mcp-annuities-server project.

All numeric CSV values arrive as strings; this module converts
them to the correct Python types so templates and API views
never have to cast manually.
"""
import csv
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AnnuityContract:
    """One row of annuities.csv with typed fields."""
    client_id: str
    date_of_birth: str
    age: int
    product_type: str
    premium_amount: float
    crediting_rate_pct: float
    term_years: int
    monthly_payment: float
    surrender_charge_pct: float
    rider: str
    risk_profile: str
    state: str
    payment_frequency: str
    contract_start_date: str
    current_account_value: float

    # ── Derived properties ────────────────────────────────────────────────

    @property
    def growth_pct(self) -> float:
        """Percentage growth from premium to current account value."""
        if self.premium_amount == 0:
            return 0.0
        return round((self.current_account_value - self.premium_amount) / self.premium_amount * 100, 2)

    @property
    def risk_color(self) -> str:
        """Bootstrap-style colour class for risk profile badge."""
        return {"Conservative": "success", "Moderate": "warning", "Aggressive": "danger"}.get(
            self.risk_profile, "secondary"
        )

    @property
    def surrender_risk_level(self) -> str:
        """Human-readable surrender risk label."""
        if self.surrender_charge_pct > 7:
            return "High"
        elif self.surrender_charge_pct > 3:
            return "Medium"
        return "Low"

    def __repr__(self):
        return f"<AnnuityContract {self.client_id} | {self.product_type} | {self.risk_profile}>"

    @classmethod
    def from_csv_row(cls, row: dict) -> "AnnuityContract":
        """Build a typed AnnuityContract from a csv.DictReader row (all strings)."""
        return cls(
            client_id=row["client_id"],
            date_of_birth=row["date_of_birth"],
            age=int(row["age"]),
            product_type=row["product_type"],
            premium_amount=float(row["premium_amount"]),
            crediting_rate_pct=float(row["crediting_rate_pct"]),
            term_years=int(row["term_years"]),
            monthly_payment=float(row["monthly_payment"]),
            surrender_charge_pct=float(row["surrender_charge_pct"]),
            rider=row["rider"],
            risk_profile=row["risk_profile"],
            state=row["state"],
            payment_frequency=row["payment_frequency"],
            contract_start_date=row["contract_start_date"],
            current_account_value=float(row["current_account_value"]),
        )


@dataclass
class PortfolioSummary:
    """Aggregate statistics across all contracts."""
    total_contracts: int = 0
    total_premium: float = 0.0
    total_account_value: float = 0.0
    avg_premium: float = 0.0
    avg_rate: float = 0.0
    by_product: dict = field(default_factory=dict)
    by_risk: dict = field(default_factory=dict)
    by_state: dict = field(default_factory=dict)
    by_rider: dict = field(default_factory=dict)

    @property
    def total_growth_pct(self) -> float:
        if self.total_premium == 0:
            return 0.0
        return round((self.total_account_value - self.total_premium) / self.total_premium * 100, 2)


# ── Data Layer ────────────────────────────────────────────────────────────────

_cache: dict[str, list] = {}

def load_contracts(data_file: str) -> list[AnnuityContract]:
    """Load and cache all contracts from the CSV file."""
    if data_file in _cache:
        return _cache[data_file]

    if not os.path.exists(data_file):
        return []

    contracts = []
    with open(data_file, newline="") as f:
        for row in csv.DictReader(f):
            try:
                contracts.append(AnnuityContract.from_csv_row(row))
            except (ValueError, KeyError):
                continue

    _cache[data_file] = contracts
    return contracts


def get_contract(data_file: str, client_id: str) -> Optional[AnnuityContract]:
    """Look up a single contract by client_id."""
    return next(
        (c for c in load_contracts(data_file) if c.client_id == client_id),
        None
    )


def filter_contracts(
    data_file: str,
    product_type: str = "",
    risk_profile: str = "",
    state: str = "",
    rider: str = "",
    min_premium: float = 0,
    max_premium: float = 9_999_999,
    search: str = "",
) -> list[AnnuityContract]:
    """Filter contracts by any combination of criteria."""
    results = load_contracts(data_file)

    if product_type:
        results = [c for c in results if c.product_type == product_type]
    if risk_profile:
        results = [c for c in results if c.risk_profile == risk_profile]
    if state:
        results = [c for c in results if c.state == state]
    if rider:
        results = [c for c in results if c.rider == rider]
    if min_premium:
        results = [c for c in results if c.premium_amount >= min_premium]
    if max_premium < 9_999_999:
        results = [c for c in results if c.premium_amount <= max_premium]
    if search:
        s = search.lower()
        results = [
            c for c in results
            if s in c.client_id.lower() or s in c.product_type.lower() or s in c.state.lower()
        ]
    return results


def build_portfolio_summary(contracts: list[AnnuityContract]) -> PortfolioSummary:
    """Compute aggregate stats for a list of contracts."""
    if not contracts:
        return PortfolioSummary()

    summary = PortfolioSummary(total_contracts=len(contracts))

    for c in contracts:
        summary.total_premium += c.premium_amount
        summary.total_account_value += c.current_account_value

        # by_product
        bucket = summary.by_product.setdefault(c.product_type, {"count": 0, "premium": 0.0})
        bucket["count"] += 1
        bucket["premium"] += c.premium_amount

        # by_risk
        bucket = summary.by_risk.setdefault(c.risk_profile, {"count": 0, "premium": 0.0})
        bucket["count"] += 1
        bucket["premium"] += c.premium_amount

        # by_state
        bucket = summary.by_state.setdefault(c.state, {"count": 0})
        bucket["count"] += 1

        # by_rider
        bucket = summary.by_rider.setdefault(c.rider, {"count": 0})
        bucket["count"] += 1

    summary.avg_premium = round(summary.total_premium / len(contracts), 2)
    summary.avg_rate = round(
        sum(c.crediting_rate_pct for c in contracts) / len(contracts), 2
    )
    summary.total_premium = round(summary.total_premium, 2)
    summary.total_account_value = round(summary.total_account_value, 2)

    return summary


def get_filter_options(data_file: str) -> dict:
    """Return unique values for each filterable field."""
    contracts = load_contracts(data_file)
    return {
        "product_types": sorted({c.product_type for c in contracts}),
        "risk_profiles": ["Conservative", "Moderate", "Aggressive"],
        "states": sorted({c.state for c in contracts}),
        "riders": sorted({c.rider for c in contracts}),
    }
