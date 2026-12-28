"""Derive the expected posterior and predictive probabilities independently."""

from datetime import timedelta

import numpy as np
import pytest
from scipy.special import betainc
from scipy.stats import nbinom

from pol_horizon.config import SECTORS, START, WEEK
from pol_horizon.evaluation.benchmark import evaluate, reliability
from pol_horizon.ingestion.counts import Dataset
from pol_horizon.models.seasonal import complete_hours, fit, hour_of_week

MONDAY = START + timedelta(days=7)


def test_posterior_and_predictive_quantiles():
    own = np.arange(7, dtype=float) + 36
    other = np.arange(7, dtype=float) + 20
    observations = {START: own, START + timedelta(days=1): other}
    m = fit(observations, "maritime", MONDAY, strength=2)
    prior = (other + 0.5) / 1.5
    alpha = own + 2 * prior
    np.testing.assert_allclose(m.reference[0], prior)
    np.testing.assert_allclose(m.shape[0], alpha)
    assert m.rate[0] == 3
    f = m.predict()
    np.testing.assert_allclose(f.mean[0], alpha / 3)
    np.testing.assert_allclose(f.share[0], alpha / alpha.sum())
    # P(Y >= c) is the regularized incomplete beta evaluated at 1/(rate+1).
    cap = np.array([s.capacity for s in SECTORS["maritime"]])
    np.testing.assert_allclose(f.busy[0], betainc(cap, alpha, 1 / 4))
    for q, bound in [(0.05, f.lower[0]), (0.95, f.upper[0])]:
        assert np.all(nbinom.cdf(bound, alpha, 0.75) >= q)
        assert np.all(nbinom.cdf(bound - 1, alpha, 0.75) < q)
    assert f.total_high[0] == nbinom.ppf(0.95, alpha.sum(), 0.75)
    assert f.total_low[0] == nbinom.ppf(0.05, alpha.sum(), 0.75)


def test_no_leakage_at_or_after_forecast_origin():
    observations = {START: np.arange(7, dtype=float)}
    before = fit(observations, "aviation", MONDAY)
    observations[MONDAY] = np.full(7, 9000.0)
    observations[MONDAY + timedelta(days=2)] = np.full(7, 100000.0)
    after = fit(observations, "aviation", MONDAY)
    np.testing.assert_array_equal(before.shape, after.shape)
    np.testing.assert_array_equal(before.rate, after.rate)
    np.testing.assert_array_equal(before.predict().busy, after.predict().busy)


def test_week_boundary_and_all_zero_data():
    observations = {START + timedelta(hours=h): np.zeros(7) for h in range(WEEK)}
    model = fit(observations, "maritime", MONDAY + timedelta(hours=167))
    assert hour_of_week(model.origin) == 167
    f = model.predict()
    assert f.mean.shape == (72, 7)
    assert np.all(np.isfinite(f.mean)) and np.all(f.mean > 0)
    np.testing.assert_allclose(f.share.sum(axis=1), 1)
    np.testing.assert_allclose(f.total, f.mean.sum(axis=1))
    np.testing.assert_allclose(f.mean[1], model.shape[0] / model.rate[0])
    for h in (0, 73):
        with pytest.raises(ValueError, match="72"):
            model.predict(h)


def test_incomplete_domain_hour_is_omitted():
    rows = [(START, "maritime", s.code, 0) for s in SECTORS["maritime"]]
    assert not complete_hours(Dataset(rows[:-1]), "maritime")
    assert len(complete_hours(Dataset(rows), "maritime")) == 1
    assert not complete_hours(Dataset(rows), "aviation")


@pytest.mark.parametrize("x", [-1, 0.8, np.inf, np.nan])
def test_reject_bad_counts(x):
    with pytest.raises(ValueError, match="integer"):
        fit({START: np.full(7, x)}, "aviation", MONDAY)


def test_reject_bad_origin_or_empty_history():
    with pytest.raises(ValueError, match="UTC"):
        hour_of_week(START.replace(tzinfo=None))
    with pytest.raises(ValueError, match="No complete"):
        fit({MONDAY: np.ones(7)}, "maritime", MONDAY)
    with pytest.raises(ValueError, match="strength"):
        fit({START: np.ones(7)}, "maritime", MONDAY, 0)


def test_benchmark_uses_same_pairs_and_inclusive_threshold():
    cap = np.array([s.capacity for s in SECTORS["aviation"]], dtype=float)
    hours = {START + timedelta(hours=h): cap.copy() for h in range(4 * WEEK)}
    origin = START + timedelta(weeks=4)
    # This missing hour removes a held-out observation and its use as a baseline a week later.
    del hours[START + timedelta(weeks=2)]
    report = evaluate(hours, "aviation", origin, 3)
    assert report["n"] == (2 * WEEK - 2) * 7
    assert report["eventRate"] == 1
    assert report["baselineMae"] == 0
    assert sum(row["n"] for row in report["bins"]) == report["n"]


def test_reliability_includes_both_endpoints():
    bins = reliability(np.array([0.0, 0.1, 0.95, 1.0]), np.array([False, True, False, True]))
    assert [b["bin"] for b in bins] == [0, 1, 9]
    assert bins[-1]["observed"] == 0.5
