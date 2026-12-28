"""Empirical Bayes model for weekly hourly counts, with a shared rate for each time slot."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
from numpy.typing import NDArray
from scipy.stats import nbinom

from ..config import HOURS, SECTORS, WEEK, Domain
from ..ingestion.counts import Dataset

Float = NDArray[np.float64]


def hour_of_week(stamp: datetime) -> int:
    if stamp.utcoffset() != timedelta(0) or stamp.minute or stamp.second or stamp.microsecond:
        raise ValueError("A whole UTC hour is required.")
    return stamp.weekday() * 24 + stamp.hour


def complete_hours(dataset: Dataset, domain: Domain) -> dict[datetime, Float]:
    """Keep simultaneous observations for all sectors, preserving a common exposure."""
    keys = [s.code for s in SECTORS[domain]]
    bins: dict[datetime, dict[str, int]] = {}
    for t, d, s, n in dataset.rows:
        if domain == d:
            bins.setdefault(t, {})[s] = n
    return {
        stamp: np.array([obs[k] for k in keys], dtype=float)
        for stamp, obs in bins.items()
        if all(k in obs for k in keys)
    }


@dataclass(frozen=True)
class Forecast:
    mean: Float
    lower: Float
    upper: Float
    busy: Float
    share: Float
    total: Float
    total_low: Float
    total_high: Float


@dataclass(frozen=True)
class Model:
    domain: Domain
    origin: datetime
    shape: Float
    rate: Float
    exposure: Float
    reference: Float

    def predict(self, hours: int = HOURS) -> Forecast:
        if not 1 <= hours <= HOURS:
            raise ValueError("Choose 1 to 72 hours.")
        ix = (hour_of_week(self.origin) + np.arange(hours)) % WEEK
        alpha = self.shape[ix]
        beta = self.rate[ix, None]
        p = beta / (beta + 1)
        cap = np.array([s.capacity for s in SECTORS[self.domain]])
        summed = alpha.sum(axis=1)
        return Forecast(
            mean=alpha / beta,
            lower=nbinom.ppf(0.05, alpha, p),
            upper=nbinom.ppf(0.95, alpha, p),
            busy=nbinom.sf(cap - 1, alpha, p),
            share=alpha / summed[:, None],
            total=summed / beta[:, 0],
            total_low=nbinom.ppf(0.05, summed, p[:, 0]),
            total_high=nbinom.ppf(0.95, summed, p[:, 0]),
        )


def fit(
    observed: dict[datetime, Float], domain: Domain, origin: datetime, strength: float = 3.0
) -> Model:
    """The origin is the first unseen hour. The prior excludes the current weekly slot."""
    hour_of_week(origin)
    if not np.isfinite(strength) or strength <= 0:
        raise ValueError("Prior strength must be positive and finite.")
    n = len(SECTORS[domain])
    raw = np.zeros((WEEK, n), dtype=float)
    times = np.zeros(WEEK, dtype=float)
    for stamp, values in observed.items():
        if stamp >= origin:
            continue
        slot = hour_of_week(stamp)
        if (
            values.shape != (n,)
            or np.any(~np.isfinite(values))
            or np.any(values < 0)
            or np.any(values % 1)
        ):
            raise ValueError("Expected one nonnegative integer per sector.")
        raw[slot] += values
        times[slot] += 1
    if times.sum() == 0:
        raise ValueError(f"No complete training hours for {domain}.")
    # Same UTC hour on the other six weekdays, with a small proper floor.
    sums = np.tile(raw.reshape(7, 24, n).sum(axis=0), (7, 1)) - raw
    nexp = np.tile(times.reshape(7, 24).sum(axis=0), 7) - times
    pooled = (sums + 0.5) / (nexp[:, None] + 0.5)
    # Sparse hour-of-day fallback uses other weekly slots, never future data.
    fallback = (raw.sum(axis=0) - raw + 0.5) / ((times.sum() - times)[:, None] + 0.5)
    prior = np.where(nexp[:, None] > 0, pooled, fallback)
    rate = times + strength
    alpha = raw + prior * strength
    return Model(domain, origin, alpha, rate, times, prior)
