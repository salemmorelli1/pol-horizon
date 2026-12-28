"""Rebuild the demo in CI and compare the published numbers against the model."""

import json

import numpy as np
import pytest

from pol_horizon.cli import main
from pol_horizon.config import DOMAINS
from pol_horizon.snapshot import build, packaged


def test_rebuild_frozen_forecasts():
    saved = packaged()
    fresh = build()
    assert fresh["rows"] == saved["rows"] == 47040
    assert fresh["origin"] == saved["origin"] == "2026-12-21T00:00:00Z"
    for name in DOMAINS:
        copy = saved["domains"][name]
        domain = fresh["domains"][name]
        assert len(domain["sectors"]) == 7
        assert domain["minExposure"] == domain["maxExposure"] == 20
        for s, c in zip(domain["sectors"], copy["sectors"], strict=True):
            assert s["code"] == c["code"]
            assert len(s["ring"]) == 6
            np.testing.assert_allclose(s["center"], c["center"], atol=0.01)
            np.testing.assert_allclose(s["series"], c["series"], atol=0.00001)
        series = np.array([sector["series"] for sector in domain["sectors"]])
        assert series.shape == (7, 72, 5)
        assert np.isfinite(series).all()
        assert (series[:, :, 1] <= series[:, :, 2]).all()
        assert (series[:, :, 3:] >= 0).all() and (series[:, :, 3:] <= 1).all()
        np.testing.assert_allclose(series[:, :, 4].sum(axis=0), 1, atol=0.00004)
        np.testing.assert_allclose(
            series[:, :, 0].sum(axis=0), np.array(domain["total"])[:, 0], atol=0.041
        )
        np.testing.assert_allclose(domain["total"], copy["total"])
        v = domain["validation"]
        assert v["n"] == 2352
        assert v["mae"] < v["baselineMae"]
        for metric in ("mae", "coverage", "brier", "baselineMae", "ece", "eventRate"):
            assert v[metric] == pytest.approx(copy["validation"][metric], abs=1e-5)
        assert sum(b["n"] for b in v["bins"]) == v["n"]


def test_cli_generation_and_duckdb_replay(tmp_path, capsys):
    file = tmp_path / "counts.csv"
    main(["generate", "--output", str(file)])
    capsys.readouterr()
    main(["evaluate", "--input", str(file)])
    output = json.loads(capsys.readouterr().out)
    assert output["source"] == "Local aggregates"
    assert (
        output["domains"]["maritime"]["mae"]
        == packaged()["domains"]["maritime"]["validation"]["mae"]
    )
    with pytest.raises(SystemExit) as exc:
        main(["generate", "--output", str(file)])
    assert exc.value.code == 2
