from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyze import (
    build_candidate,
    chronological_split,
    forecast_metrics,
    make_lagged,
)


class SequenceTests(unittest.TestCase):
    def test_chronological_split_keeps_order(self):
        frame = pd.DataFrame({"value": range(20)})
        train, test = chronological_split(frame)
        self.assertLess(train.index.max(), test.index.min())
        self.assertEqual(len(train) + len(test), 20)

    def test_lags_use_past_to_predict_next(self):
        # This sequence checks shifting only. Course evidence comes from the
        # downloaded household measurements.
        frame = pd.DataFrame(
            {
                "timestamp": pd.date_range("2026-01-01", periods=30, freq="h"),
                "global_active_power": list(range(30)),
            }
        )
        lagged = make_lagged(frame)
        first = lagged.iloc[0]
        self.assertEqual(first["lag_24"], 0)
        self.assertEqual(first["lag_1"], 23)
        self.assertEqual(first["target_next"], 25)
        self.assertEqual(first["hour_of_day"], 0)

    def test_chronological_split_respects_fraction(self):
        frame = pd.DataFrame({"value": range(100)})
        train, test = chronological_split(frame, test_fraction=0.25)
        self.assertEqual(len(train), 75)
        self.assertEqual(len(test), 25)
        self.assertLess(train.index.max(), test.index.min())

    def test_build_candidate_is_deterministic(self):
        model = build_candidate()
        model2 = build_candidate()
        features = ["lag_1", "lag_2", "hour_of_day"]
        X = pd.DataFrame(
            {
                "lag_1": [1.0, 2.0, 3.0, 4.0, 5.0],
                "lag_2": [2.0, 3.0, 4.0, 5.0, 6.0],
                "hour_of_day": [8, 9, 10, 11, 12],
            }
        )
        y = pd.Series([2.0, 3.0, 4.0, 5.0, 6.0])
        model.fit(X, y)
        model2.fit(X, y)
        np.testing.assert_allclose(
            model.predict(X), model2.predict(X), rtol=1e-12, atol=1e-12
        )

    def test_forecast_metrics_mae(self):
        actual = pd.Series([1.0, 2.0, 3.0])
        predicted = np.array([1.0, 3.0, 3.0])
        metrics = forecast_metrics(actual, predicted)
        self.assertAlmostEqual(metrics["mae_kw"], 1.0 / 3.0)
        self.assertAlmostEqual(metrics["rmse_kw"], (1.0 / 3.0) ** 0.5)


if __name__ == "__main__":
    unittest.main()
