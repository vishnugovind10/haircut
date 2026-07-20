from math import isclose

import pytest

from haircut_cli.engine.risk_math import (
    DEFAULT_ALPHA,
    DEFAULT_BASE_HAIRCUT,
    DEFAULT_BETA,
    PoolSnapshot,
    compute_pool_metrics,
    dynamic_haircut,
    hhi_liquidity_concentration,
    liquidity_ratio,
    parametric_var_1d,
)


def test_liquidity_ratio_clamps_and_handles_zero_denominator():
    assert liquidity_ratio(5, 10) == 0.5
    assert liquidity_ratio(12, 10) == 1.0
    assert liquidity_ratio(-2, 10) == 0.0
    assert liquidity_ratio(10, 0) == 0.0


def test_dynamic_haircut_hand_computed_base_case():
    result = dynamic_haircut(25, 100, 2.0)
    expected = DEFAULT_BASE_HAIRCUT + DEFAULT_ALPHA * 0.75 + DEFAULT_BETA * 2.0
    assert isclose(result, expected)


def test_dynamic_haircut_zero_liquidity_and_negative_duration():
    result = dynamic_haircut(0, 100, -3.0)
    expected = DEFAULT_BASE_HAIRCUT + DEFAULT_ALPHA
    assert isclose(result, expected)


def test_parametric_var_zero_volatility_equals_mean():
    assert parametric_var_1d([0.001, 0.001, 0.001]) == pytest.approx(0.001)


def test_parametric_var_hand_computed_series():
    series = [0.01, -0.01, 0.0]
    result = parametric_var_1d(series, confidence=0.95)
    assert result == pytest.approx(-0.01343017362532446)


def test_parametric_var_empty_series_is_unavailable():
    assert parametric_var_1d([]) is None


def test_parametric_var_rejects_bad_inputs():
    with pytest.raises(ValueError):
        parametric_var_1d([0.01], confidence=1.2)
    with pytest.raises(ValueError):
        parametric_var_1d([0.01], dt_days=0)


def test_hhi_single_holder_is_one():
    assert hhi_liquidity_concentration([100]) == 1.0


def test_hhi_hand_computed_distribution():
    assert hhi_liquidity_concentration([50, 30, 20]) == pytest.approx(0.38)


def test_hhi_ignores_zero_and_negative_balances():
    assert hhi_liquidity_concentration([10, 0, -5, 10]) == pytest.approx(0.5)
    assert hhi_liquidity_concentration([0, -5]) == 0.0


def test_compute_pool_metrics_marks_missing_hhi_as_none():
    metrics = compute_pool_metrics(
        PoolSnapshot(
            label="Pool",
            asset="USDC",
            nav=100,
            total_supply=100,
            available_liquidity=25,
            total_liquidity=100,
            duration_years=1,
            daily_nav_returns=(0.0, 0.0),
        )
    )
    assert metrics.hhi_liquidity is None
    assert metrics.var_1d == 0.0
