"""Pure risk metric functions for tokenized RWA pool analysis."""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import NormalDist, fmean, pstdev

DEFAULT_BASE_HAIRCUT = 0.02
DEFAULT_ALPHA = 0.30
DEFAULT_BETA = 0.015


@dataclass(frozen=True)
class PoolSnapshot:
    """Normalized pool state used by the metric engine."""

    label: str
    asset: str
    nav: float
    total_supply: float
    available_liquidity: float
    total_liquidity: float
    duration_years: float
    daily_nav_returns: tuple[float, ...] = ()
    holder_balances: tuple[float, ...] = ()
    var_observation_count: int = 0
    var_min_observations: int = 20
    mint_24h: float | None = None
    burn_24h: float | None = None
    liquidity_ratio_history: tuple[float, ...] = ()
    source_notes: str = ""


@dataclass(frozen=True)
class PoolMetrics:
    """Computed metrics for one pool snapshot."""

    label: str
    asset: str
    nav: float
    mint_24h: float | None
    burn_24h: float | None
    liquidity_ratio: float
    dynamic_haircut: float
    var_1d: float | None
    var_status: str
    hhi_liquidity: float | None
    duration_years: float
    source_notes: str


def clamp_ratio(value: float) -> float:
    """Clamp a finite ratio into [0, 1]."""

    if value < 0:
        return 0.0
    if value > 1:
        return 1.0
    return value


def liquidity_ratio(available_liquidity: float, total_liquidity: float) -> float:
    """Return immediate redemption liquidity ratio.

    Inputs are denominated in the same asset unit. A pool with no stated total
    liquidity is treated as having zero immediate liquidity because there is no
    defensible denominator for redemption capacity.
    """

    if total_liquidity <= 0:
        return 0.0
    return clamp_ratio(available_liquidity / total_liquidity)


def dynamic_haircut(
    available_liquidity: float,
    total_liquidity: float,
    duration_weighted_years: float,
    *,
    base_haircut: float = DEFAULT_BASE_HAIRCUT,
    alpha: float = DEFAULT_ALPHA,
    beta: float = DEFAULT_BETA,
) -> float:
    """Compute dynamic haircut.

    Formula:
        H_t = H_base + alpha * (1 - L_available / L_total)
        + beta * duration_weighted

    Liquidity inputs must be in the same asset unit. ``duration_weighted`` is
    weighted-average maturity in years. ``H_base``, ``alpha``, and ``beta`` are
    illustrative defaults, not parameters calibrated against observed RWA
    default or loss data.
    """

    ratio = liquidity_ratio(available_liquidity, total_liquidity)
    duration = max(duration_weighted_years, 0.0)
    haircut = base_haircut + alpha * (1.0 - ratio) + beta * duration
    return max(haircut, 0.0)


def parametric_var_1d(
    daily_nav_returns: list[float] | tuple[float, ...],
    *,
    confidence: float = 0.95,
    dt_days: float = 1.0,
) -> float | None:
    """Compute one-day parametric VaR from a return series.

    Formula:
        VaR_gamma = mu_dNAV - z_gamma * sigma_dNAV * sqrt(dt)

    Inputs are daily NAV returns as decimal returns, e.g. ``-0.002`` for -20 bps.
    The function accepts real or synthetic history. Phase 1 live mode does not
    estimate history from chain data; callers must provide a return series from
    fixtures or future storage.
    """

    if len(daily_nav_returns) == 0:
        return None
    if not 0.5 < confidence < 1.0:
        raise ValueError("confidence must be between 0.5 and 1.0")
    if dt_days <= 0:
        raise ValueError("dt_days must be positive")

    mu = fmean(daily_nav_returns)
    sigma = pstdev(daily_nav_returns) if len(daily_nav_returns) > 1 else 0.0
    z_score = NormalDist().inv_cdf(confidence)
    return mu - z_score * sigma * sqrt(dt_days)


def hhi_liquidity_concentration(
    holder_balances: list[float] | tuple[float, ...],
) -> float:
    """Compute LP liquidity concentration using HHI.

    Formula:
        HHI_L = sum((S_i / S_total)^2)

    Inputs are holder or LP balances in the same unit. Real live holder balances
    require an indexer, subgraph, or event scan; the Phase 1 RPC adapter does not
    provide live holder enumeration.
    """

    positive_balances = [balance for balance in holder_balances if balance > 0]
    total = sum(positive_balances)
    if total <= 0:
        return 0.0
    return sum((balance / total) ** 2 for balance in positive_balances)


def compute_pool_metrics(snapshot: PoolSnapshot) -> PoolMetrics:
    """Compute all available metrics for a normalized snapshot."""

    ratio = liquidity_ratio(snapshot.available_liquidity, snapshot.total_liquidity)
    var = parametric_var_1d(snapshot.daily_nav_returns)
    var_status = (
        "ok"
        if var is not None
        else (
            "insufficient history "
            f"({snapshot.var_observation_count}/{snapshot.var_min_observations})"
        )
    )
    hhi = (
        hhi_liquidity_concentration(snapshot.holder_balances)
        if snapshot.holder_balances
        else None
    )
    return PoolMetrics(
        label=snapshot.label,
        asset=snapshot.asset,
        nav=snapshot.nav,
        mint_24h=snapshot.mint_24h,
        burn_24h=snapshot.burn_24h,
        liquidity_ratio=ratio,
        dynamic_haircut=dynamic_haircut(
            snapshot.available_liquidity,
            snapshot.total_liquidity,
            snapshot.duration_years,
        ),
        var_1d=var,
        var_status=var_status,
        hhi_liquidity=hhi,
        duration_years=snapshot.duration_years,
        source_notes=snapshot.source_notes,
    )


def compute_metric_table(snapshots: list[PoolSnapshot]) -> list[PoolMetrics]:
    """Compute metrics for multiple snapshots."""

    return [compute_pool_metrics(snapshot) for snapshot in snapshots]
