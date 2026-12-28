"""Evaluate chronological, non-overlapping blocks of at most 72 hours."""

from datetime import datetime, timedelta

import numpy as np
from numpy.typing import NDArray

from ..config import HOURS, SECTORS, WEEK, Domain
from ..models.seasonal import Float, fit


def reliability(prob: Float, events: NDArray[np.bool_]) -> list[dict[str, float | int]]:
    bins = []
    index = np.minimum(9, np.floor(prob * 10).astype(int))
    for k in range(10):
        mask = index == k
        if np.any(mask):
            bins.append(
                {
                    "bin": k,
                    "n": int(mask.sum()),
                    "predicted": float(prob[mask].mean()),
                    "observed": float(events[mask].mean()),
                }
            )
    return bins


def evaluate(
    observed: dict[datetime, Float], domain: Domain, origin: datetime, strength: float
) -> dict[str, object]:
    start = origin - timedelta(hours=2 * WEEK)
    caps = np.array([s.capacity for s in SECTORS[domain]])
    rows: list[Float] = []
    for offset in range(0, 2 * WEEK, HOURS):
        cut = start + timedelta(hours=offset)
        model = fit(observed, domain, cut, strength)
        count = min(HOURS, 2 * WEEK - offset)
        pred = model.predict(count)
        for step in range(count):
            ts = cut + timedelta(hours=step)
            if ts not in observed:
                continue
            actual = observed[ts]
            # The previous week predates the block and is known at issue time.
            previous = observed.get(ts - timedelta(hours=WEEK))
            if previous is None:
                continue
            rows.append(
                np.column_stack(
                    [
                        actual,
                        pred.mean[step],
                        pred.lower[step],
                        pred.upper[step],
                        pred.busy[step],
                        caps,
                        previous,
                    ]
                )
            )
    if not rows:
        raise ValueError(f"No paired evaluation hours for {domain}.")
    y, m, lo, hi, p, limit, baseline = np.vstack(rows).T
    event = y >= limit
    bins = reliability(p, event)
    ece = sum(b["n"] * abs(b["predicted"] - b["observed"]) for b in bins) / len(y)
    return {
        "n": len(y),
        "mae": round(float(np.mean(abs(y - m))), 3),
        "baselineMae": round(float(np.mean(abs(y - baseline))), 3),
        "coverage": round(float(np.mean((y >= lo) & (y <= hi))), 5),
        "brier": round(float(np.mean((p - event) ** 2)), 5),
        "eventRate": round(float(event.mean()), 5),
        "ece": round(float(ece), 5),
        "bins": [{k: round(v, 5) for k, v in row.items()} for row in bins],
    }
